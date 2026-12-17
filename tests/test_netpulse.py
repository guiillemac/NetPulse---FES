import os
import sqlite3
import tempfile
import unittest

from core.monitor_engine import MonitorEngine
from database.db_manager import DatabaseManager
from utils.validators import (
    validar_enter_positiu,
    validar_host,
    validar_ports,
)


class FakeProber:
    """Simulador senzill de sondejos per provar la lògica sense xarxa real."""

    def __init__(self, ping_ok=True, rtt_ms=10.0, ports_ok=None):
        self.ping_ok = ping_ok
        self.rtt_ms = rtt_ms
        self.ports_ok = ports_ok if ports_ok is not None else {}

    def fer_ping(self, host):
        return self.ping_ok, (self.rtt_ms if self.ping_ok else None)

    def comprovar_port_tcp(self, host, port):
        return self.ports_ok.get(port, True)


class TestNetPulse(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self.db_path = tmp.name
        self.db = DatabaseManager(self.db_path)

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    # --- Proves de validació d'entrades ---
    def test_validar_host_valids(self):
        self.assertEqual(validar_host("8.8.8.8"), "8.8.8.8")
        self.assertEqual(validar_host("192.168.1.1"), "192.168.1.1")
        self.assertEqual(validar_host("router.local"), "router.local")

    def test_validar_host_invalids(self):
        for invalid in ["", "999.999.1.1", "192.168.1", "ip amb espais"]:
            with self.assertRaises(ValueError):
                validar_host(invalid)

    def test_validar_ports(self):
        self.assertEqual(validar_ports(""), [])
        self.assertEqual(validar_ports("80, 443, 80, 22"), [80, 443, 22])
        for invalid in ["0", "70000", "-5", "http"]:
            with self.assertRaises(ValueError):
                validar_ports(invalid)

    def test_validar_enter_positiu(self):
        self.assertEqual(validar_enter_positiu("15", "interval"), 15)
        for invalid in ["0", "-3", "abc"]:
            with self.assertRaises(ValueError):
                validar_enter_positiu(invalid, "interval")

    # --- Proves de classificació i tolerància ---
    def test_tolerancia_fallades_consecutives(self):
        node_id = self.db.afegir_node("Router", "192.168.1.1", [])
        prober = FakeProber(ping_ok=True, rtt_ms=12.0)
        motor = MonitorEngine(self.db, prober, max_fallades=3)

        node = self.db.obtenir_node_per_id(node_id)
        node, _ = motor.avaluar_node(node)
        self.assertEqual(node.estat, "Online")

        # 1a i 2a fallada: no ha de passar encara a Offline
        prober.ping_ok = False
        node, _ = motor.avaluar_node(node)
        self.assertEqual(node.estat, "Online")
        self.assertEqual(node.fallades_consecutives, 1)

        node, _ = motor.avaluar_node(node)
        self.assertEqual(node.estat, "Online")
        self.assertEqual(node.fallades_consecutives, 2)

        # 3a fallada consecutiva: ara sí passa a Offline
        node, _ = motor.avaluar_node(node)
        self.assertEqual(node.estat, "Offline")
        self.assertEqual(node.fallades_consecutives, 3)

        # Recuperació: torna a Online i reinicia el comptador
        prober.ping_ok = True
        prober.rtt_ms = 8.0
        node, _ = motor.avaluar_node(node)
        self.assertEqual(node.estat, "Online")
        self.assertEqual(node.fallades_consecutives, 0)

    def test_degradat_per_latencia_alta(self):
        node_id = self.db.afegir_node("Servidor", "10.0.0.10", [])
        prober = FakeProber(ping_ok=True, rtt_ms=180.0)
        motor = MonitorEngine(self.db, prober, llindar_latencia_ms=100.0)

        node = self.db.obtenir_node_per_id(node_id)
        node, _ = motor.avaluar_node(node)
        self.assertEqual(node.estat, "Degradat")

    def test_degradat_per_servei_tcp_caigut(self):
        node_id = self.db.afegir_node("Web", "10.0.0.20", [80, 443])
        prober = FakeProber(ping_ok=True, rtt_ms=10.0, ports_ok={80: True, 443: False})
        motor = MonitorEngine(self.db, prober)

        node = self.db.obtenir_node_per_id(node_id)
        node, _ = motor.avaluar_node(node)
        self.assertEqual(node.estat, "Degradat")
        self.assertTrue(node.ports_estat[80])
        self.assertFalse(node.ports_estat[443])

    # --- Proves de disponibilitat i purga ---
    def test_disponibilitat_i_purga(self):
        node_id = self.db.afegir_node("NAS", "192.168.1.50", [])
        self.db.guardar_metrica(node_id, 10.0, "Online")
        self.db.guardar_metrica(node_id, 12.0, "Online")
        self.db.guardar_metrica(node_id, 140.0, "Degradat")
        self.db.guardar_metrica(node_id, None, "Offline")

        # 3 de 4 mostres operatives = 75.0%
        self.assertAlmostEqual(self.db.calcular_disponibilitat(node_id), 75.0)

        # Inserim una mostra antiga (> 24h) i comprovem que la purga l'elimina
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT INTO metriques_rtt (node_id, timestamp, rtt_ms, estat) VALUES (?, ?, ?, ?)",
            (node_id, "2020-01-01 00:00:00", 5.0, "Online"),
        )
        conn.commit()
        conn.close()

        esborrades = self.db.purgar_metriques_antigues(hores=24)
        self.assertEqual(esborrades, 1)


if __name__ == "__main__":
    unittest.main()