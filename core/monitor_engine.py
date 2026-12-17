class MonitorEngine:
    """Coordina el sondeig dels nodes i aplica la classificació d'estats."""

    def __init__(
        self,
        db_manager,
        prober,
        interval_segons=15,
        llindar_latencia_ms=100.0,
        max_fallades=3,
    ):
        self.db = db_manager
        self.prober = prober
        self.interval_segons = interval_segons
        self.llindar_latencia_ms = llindar_latencia_ms
        self.max_fallades = max_fallades

    def avaluar_node(self, node):
        """Executa un sondeig complet sobre un node i actualitza el seu estat."""
        ping_ok, rtt_ms = self.prober.fer_ping(node.ip)
        estat_anterior = node.estat

        if not ping_ok:
            node.fallades_consecutives += 1
            node.ultima_latencia = None
            node.ports_estat = {port: False for port in node.ports_tcp}

            if node.fallades_consecutives >= self.max_fallades:
                nou_estat = "Offline"
                detall = (
                    f"Sense resposta ICMP ({node.fallades_consecutives} fallades consecutives)"
                )
            else:
                nou_estat = estat_anterior
                detall = (
                    f"Pèrdua puntual ({node.fallades_consecutives}/{self.max_fallades})"
                )
        else:
            node.fallades_consecutives = 0
            node.ultima_latencia = rtt_ms
            node.ports_estat = {}

            for port in node.ports_tcp:
                node.ports_estat[port] = self.prober.comprovar_port_tcp(node.ip, port)

            ports_caiguts = [str(p) for p, ok in node.ports_estat.items() if not ok]

            if ports_caiguts:
                nou_estat = "Degradat"
                detall = f"Servei TCP caigut als ports: {', '.join(ports_caiguts)}"
            elif rtt_ms > self.llindar_latencia_ms:
                nou_estat = "Degradat"
                detall = (
                    f"Latència alta ({rtt_ms:.1f} ms > {self.llindar_latencia_ms:.1f} ms)"
                )
            else:
                nou_estat = "Online"
                detall = f"Resposta normal ({rtt_ms:.1f} ms)"

        if nou_estat != estat_anterior:
            self.db.guardar_canvi_estat(node.id, estat_anterior, nou_estat, detall)

        node.estat = nou_estat
        self.db.actualitzar_estat_node(node)
        self.db.guardar_metrica(node.id, rtt_ms, nou_estat)
        return node, detall

    def executar_cicle(self):
        """Sondeja tots els nodes registrats i purga mètriques de més de 24 hores."""
        nodes = self.db.obtenir_nodes()
        resultats = []

        for node in nodes:
            resultats.append(self.avaluar_node(node))

        self.db.purgar_metriques_antigues(hores=24)
        return resultats