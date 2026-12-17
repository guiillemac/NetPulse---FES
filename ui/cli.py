from datetime import datetime
import time

from utils.validators import (
    validar_alies,
    validar_enter_positiu,
    validar_float_positiu,
    validar_host,
    validar_ports,
)


class ConsoleUI:
    """Interfície interactiva de terminal (CLI) per a NetPulse."""

    def __init__(self, db_manager, motor):
        self.db = db_manager
        self.motor = motor

    def executar(self):
        """Bucle principal del menú."""
        while True:
            self._mostrar_menu()
            opcio = input("Escull una opció: ").strip()

            try:
                if opcio == "1":
                    self._afegir_node()
                elif opcio == "2":
                    self._llistar_nodes()
                elif opcio == "3":
                    self._editar_node()
                elif opcio == "4":
                    self._eliminar_node()
                elif opcio == "5":
                    self._sondeig_unic()
                elif opcio == "6":
                    self._monitoratge_continu()
                elif opcio == "7":
                    self._mostrar_historial()
                elif opcio == "8":
                    self._configurar_parametres()
                elif opcio == "0":
                    print("Sortint de NetPulse. Fins aviat!")
                    break
                else:
                    print("Opció no vàlida. Introdueix un número del 0 al 8.")
            except KeyboardInterrupt:
                print("\nOperació cancel·lada per l'usuari.")

    def _mostrar_menu(self):
        print("\n" + "=" * 58)
        print("  NETPULSE - Monitor de disponibilitat de xarxa (Beta)")
        print("=" * 58)
        print(
            f"  Config: interval={self.motor.interval_segons}s | "
            f"llindar={self.motor.llindar_latencia_ms:.0f}ms | "
            f"N fallades={self.motor.max_fallades}"
        )
        print("-" * 58)
        print("  1. Afegir node")
        print("  2. Llistar nodes")
        print("  3. Editar node")
        print("  4. Eliminar node")
        print("  5. Executar un sondeig ara")
        print("  6. Monitoratge continu (Ctrl+C per aturar)")
        print("  7. Veure historial d'incidències")
        print("  8. Configurar paràmetres de sondeig")
        print("  0. Sortir")
        print("-" * 58)

    def _afegir_node(self):
        try:
            alies = validar_alies(input("Àlies descriptiu (ex. Google DNS): "))
            ip = validar_host(input("Adreça IPv4 o domini (ex. 8.8.8.8): "))
            ports = validar_ports(
                input("Ports TCP separats per comes (opcional, ex. 80,443): ")
            )
        except ValueError as error:
            print(f"[Error] {error}")
            return

        node_id = self.db.afegir_node(alies, ip, ports)
        print(f"Node afegit correctament amb ID {node_id}.")

    def _llistar_nodes(self):
        nodes = self.db.obtenir_nodes()
        if not nodes:
            print("Encara no hi ha cap node registrat.")
            return
        self._mostrar_taula_nodes(nodes)

    def _editar_node(self):
        nodes = self.db.obtenir_nodes()
        if not nodes:
            print("No hi ha nodes per editar.")
            return
        self._mostrar_taula_nodes(nodes)

        try:
            node_id = validar_enter_positiu(input("ID del node a editar: "), "ID")
            node = self.db.obtenir_node_per_id(node_id)
            if not node:
                print(f"No existeix cap node amb ID {node_id}.")
                return

            print("Prem Enter per mantenir el valor actual.")
            nou_alies = input(f"Nou àlies [{node.alies}]: ").strip() or node.alies
            nova_ip = input(f"Nova IP/domini [{node.ip}]: ").strip() or node.ip
            ports_actuals = node.ports_a_text()
            nous_ports_txt = input(
                f"Nous ports TCP [{ports_actuals or 'cap'}]: "
            ).strip()
            nous_ports = (
                validar_ports(nous_ports_txt)
                if nous_ports_txt != ""
                else node.ports_tcp
            )

            alies_valid = validar_alies(nou_alies)
            ip_valida = validar_host(nova_ip)
        except ValueError as error:
            print(f"[Error] {error}")
            return

        self.db.actualitzar_node(node_id, alies_valid, ip_valida, nous_ports)
        print(f"Node {node_id} actualitzat correctament.")

    def _eliminar_node(self):
        nodes = self.db.obtenir_nodes()
        if not nodes:
            print("No hi ha nodes per eliminar.")
            return
        self._mostrar_taula_nodes(nodes)

        try:
            node_id = validar_enter_positiu(input("ID del node a eliminar: "), "ID")
        except ValueError as error:
            print(f"[Error] {error}")
            return

        if self.db.eliminar_node(node_id):
            print(f"Node {node_id} eliminat.")
        else:
            print(f"No existeix cap node amb ID {node_id}.")

    def _sondeig_unic(self):
        nodes = self.db.obtenir_nodes()
        if not nodes:
            print("Primer has d'afegir almenys un node (opció 1).")
            return

        print("\nExecutant sondeig...")
        resultats = self.motor.executar_cicle()
        self._mostrar_resultats_cicle(resultats)

    def _monitoratge_continu(self):
        nodes = self.db.obtenir_nodes()
        if not nodes:
            print("Primer has d'afegir almenys un node (opció 1).")
            return

        print(
            f"\nIniciant monitoratge cada {self.motor.interval_segons} s. "
            "Prem Ctrl+C per tornar al menú."
        )
        try:
            while True:
                resultats = self.motor.executar_cicle()
                self._mostrar_resultats_cicle(resultats)
                time.sleep(self.motor.interval_segons)
        except KeyboardInterrupt:
            print("\nMonitoratge continu aturat.")

    def _mostrar_resultats_cicle(self, resultats):
        hora = datetime.now().strftime("%H:%M:%S")
        print(f"\n[{hora}] Resultats del cicle:")
        nodes = [node for node, _ in resultats]
        self._mostrar_taula_nodes(nodes)

        # Comptador ràpid i avís destacat si algun node està Offline
        offline = [n for n in nodes if n.estat == "Offline"]
        degradats = [n for n in nodes if n.estat == "Degradat"]
        online = [n for n in nodes if n.estat == "Online"]
        print(
            f"Resum -> Online: {len(online)} | "
            f"Degradats: {len(degradats)} | Offline: {len(offline)}"
        )

        if offline:
            noms = ", ".join(f"{n.alies} ({n.ip})" for n in offline)
            print(f"!!! ALERTA OFFLINE: {noms} !!!")

        for node, detall in resultats:
            print(f"  - {node.alies}: {detall}")

    def _mostrar_taula_nodes(self, nodes):
        print(
            f"\n{'ID':<4} {'ÀLIES':<18} {'IP/DOMINI':<16} "
            f"{'ESTAT':<12} {'RTT':<10} {'DISP(24h)':<10} {'PORTS TCP'}"
        )
        print("-" * 88)
        for node in nodes:
            rtt = (
                f"{node.ultima_latencia:.1f} ms"
                if node.ultima_latencia is not None
                else "-"
            )
            disp = self.db.calcular_disponibilitat(node.id)
            disp_txt = f"{disp:.1f}%" if disp is not None else "-"
            if node.ports_estat:
                ports_txt = ", ".join(
                    f"{p}:{'OK' if ok else 'FAIL'}"
                    for p, ok in node.ports_estat.items()
                )
            else:
                ports_txt = node.ports_a_text() or "-"

            print(
                f"{node.id:<4} {node.alies[:17]:<18} {node.ip[:15]:<16} "
                f"{node.estat:<12} {rtt:<10} {disp_txt:<10} {ports_txt}"
            )

    def _mostrar_historial(self):
        registres = self.db.obtenir_historial(limit=20)
        if not registres:
            print("Encara no hi ha canvis d'estat registrats.")
            return

        print("\nDarrers canvis d'estat (màxim 20):")
        print("-" * 88)
        for reg in registres:
            print(
                f"[{reg['timestamp']}] {reg['alies']} ({reg['ip']}): "
                f"{reg['estat_anterior']} -> {reg['estat_nou']} | {reg['detall']}"
            )

    def _configurar_parametres(self):
        try:
            interval = validar_enter_positiu(
                input(f"Nou interval en segons [{self.motor.interval_segons}]: "),
                "interval",
            )
            llindar = validar_float_positiu(
                input(
                    f"Nou llindar de latència en ms [{self.motor.llindar_latencia_ms}]: "
                ),
                "llindar de latència",
            )
            fallades = validar_enter_positiu(
                input(f"Fallades consecutives (N) [{self.motor.max_fallades}]: "),
                "N fallades",
            )
        except ValueError as error:
            print(f"[Error] {error}")
            return

        self.motor.interval_segons = interval
        self.motor.llindar_latencia_ms = llindar
        self.motor.max_fallades = fallades
        print("Paràmetres actualitzats correctament.")