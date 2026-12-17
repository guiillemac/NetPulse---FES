from datetime import datetime, timedelta
import sqlite3

from models.node import Node


class DatabaseManager:
    """Gestiona tota la persistència local mitjançant SQLite."""

    def __init__(self, db_path="netpulse.db"):
        self.db_path = db_path
        self._crear_taules()

    def _connectar(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _crear_taules(self):
        conn = self._connectar()
        try:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS nodes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        alies TEXT NOT NULL,
                        ip TEXT NOT NULL,
                        ports_tcp TEXT DEFAULT '',
                        estat_actual TEXT DEFAULT 'Desconegut',
                        fallades_consecutives INTEGER DEFAULT 0,
                        ultima_latencia REAL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS metriques_rtt (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        node_id INTEGER NOT NULL,
                        timestamp TEXT NOT NULL,
                        rtt_ms REAL,
                        estat TEXT NOT NULL,
                        FOREIGN KEY (node_id) REFERENCES nodes(id) ON DELETE CASCADE
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS historial_estats (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        node_id INTEGER NOT NULL,
                        timestamp TEXT NOT NULL,
                        estat_anterior TEXT NOT NULL,
                        estat_nou TEXT NOT NULL,
                        detall TEXT DEFAULT '',
                        FOREIGN KEY (node_id) REFERENCES nodes(id) ON DELETE CASCADE
                    )
                    """
                )
        finally:
            conn.close()

    def _ara(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def afegir_node(self, alies, ip, ports_tcp=None):
        """Insereix un nou node i retorna el seu id."""
        ports_text = ",".join(str(p) for p in (ports_tcp or []))
        conn = self._connectar()
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO nodes (alies, ip, ports_tcp) VALUES (?, ?, ?)",
                    (alies, ip, ports_text),
                )
                return cursor.lastrowid
        finally:
            conn.close()

    def obtenir_nodes(self):
        """Retorna la llista de tots els nodes guardats com a objectes Node."""
        conn = self._connectar()
        try:
            files = conn.execute("SELECT * FROM nodes ORDER BY id").fetchall()
            nodes = []
            for fila in files:
                ports = []
                if fila["ports_tcp"]:
                    ports = [int(p) for p in fila["ports_tcp"].split(",") if p.strip()]
                nodes.append(
                    Node(
                        node_id=fila["id"],
                        alies=fila["alies"],
                        ip=fila["ip"],
                        ports_tcp=ports,
                        estat=fila["estat_actual"],
                        fallades_consecutives=fila["fallades_consecutives"],
                        ultima_latencia=fila["ultima_latencia"],
                    )
                )
            return nodes
        finally:
            conn.close()

    def obtenir_node_per_id(self, node_id):
        """Retorna un únic Node o None si no existeix."""
        for node in self.obtenir_nodes():
            if node.id == node_id:
                return node
        return None

    def actualitzar_node(self, node_id, alies, ip, ports_tcp):
        """Actualitza la configuració d'un node i reinicia el seu estat."""
        ports_text = ",".join(str(p) for p in ports_tcp)
        conn = self._connectar()
        try:
            with conn:
                cursor = conn.execute(
                    """
                    UPDATE nodes
                    SET alies = ?, ip = ?, ports_tcp = ?,
                        estat_actual = 'Desconegut', fallades_consecutives = 0,
                        ultima_latencia = NULL
                    WHERE id = ?
                    """,
                    (alies, ip, ports_text, node_id),
                )
                return cursor.rowcount > 0
        finally:
            conn.close()

    def eliminar_node(self, node_id):
        """Elimina un node i les seves mètriques associades."""
        conn = self._connectar()
        try:
            with conn:
                cursor = conn.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
                return cursor.rowcount > 0
        finally:
            conn.close()

    def actualitzar_estat_node(self, node):
        """Guarda l'estat actual, comptador de fallades i darrera latència."""
        conn = self._connectar()
        try:
            with conn:
                conn.execute(
                    """
                    UPDATE nodes
                    SET estat_actual = ?, fallades_consecutives = ?, ultima_latencia = ?
                    WHERE id = ?
                    """,
                    (node.estat, node.fallades_consecutives, node.ultima_latencia, node.id),
                )
        finally:
            conn.close()

    def guardar_metrica(self, node_id, rtt_ms, estat):
        """Afegeix una mostra de latència i estat a la taula metriques_rtt."""
        conn = self._connectar()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO metriques_rtt (node_id, timestamp, rtt_ms, estat)
                    VALUES (?, ?, ?, ?)
                    """,
                    (node_id, self._ara(), rtt_ms, estat),
                )
        finally:
            conn.close()

    def guardar_canvi_estat(self, node_id, estat_anterior, estat_nou, detall=""):
        """Registra una transició d'estat a historial_estats."""
        conn = self._connectar()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO historial_estats
                        (node_id, timestamp, estat_anterior, estat_nou, detall)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (node_id, self._ara(), estat_anterior, estat_nou, detall),
                )
        finally:
            conn.close()

    def obtenir_historial(self, limit=20):
        """Retorna els darrers canvis d'estat ordenats del més recent al més antic."""
        conn = self._connectar()
        try:
            return conn.execute(
                """
                SELECT h.timestamp, n.alies, n.ip, h.estat_anterior, h.estat_nou, h.detall
                FROM historial_estats h
                JOIN nodes n ON h.node_id = n.id
                ORDER BY h.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        finally:
            conn.close()

    def calcular_disponibilitat(self, node_id, hores=24):
        """Calcula el percentatge de disponibilitat d'un node en les darreres hores."""
        limit = (datetime.now() - timedelta(hours=hores)).strftime("%Y-%m-%d %H:%M:%S")
        conn = self._connectar()
        try:
            files = conn.execute(
                """
                SELECT estat FROM metriques_rtt
                WHERE node_id = ? AND timestamp >= ? AND estat != 'Desconegut'
                """,
                (node_id, limit),
            ).fetchall()
            total = len(files)
            if total == 0:
                return None
            offline = sum(1 for f in files if f["estat"] == "Offline")
            return ((total - offline) / total) * 100
        finally:
            conn.close()

    def purgar_metriques_antigues(self, hores=24):
        """Elimina les mètriques amb més antiguitat que les hores indicades."""
        limit = (datetime.now() - timedelta(hours=hores)).strftime("%Y-%m-%d %H:%M:%S")
        conn = self._connectar()
        try:
            with conn:
                cursor = conn.execute(
                    "DELETE FROM metriques_rtt WHERE timestamp < ?", (limit,)
                )
                return cursor.rowcount
        finally:
            conn.close()