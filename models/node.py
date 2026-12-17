class Node:
    "Representa un dispositiu de xarxa monitorat per NetPulse."

    def __init__(
        self,
        node_id,
        alies,
        ip,
        ports_tcp=None,
        estat="Desconegut",
        fallades_consecutives=0,
        ultima_latencia=None,
    ):
        self.id = node_id
        self.alies = alies
        self.ip = ip
        self.ports_tcp = ports_tcp if ports_tcp is not None else []
        self.estat = estat
        self.fallades_consecutives = fallades_consecutives
        self.ultima_latencia = ultima_latencia
        self.ports_estat = {}

    def ports_a_text(self):
        "Converteix la llista de ports TCP a text separat per comes."
        return ",".join(str(p) for p in self.ports_tcp)

    def to_dict(self):
        "Retorna les dades del node en format diccionari."
        return {
            "id": self.id,
            "alies": self.alies,
            "ip": self.ip,
            "ports_tcp": self.ports_tcp,
            "estat": self.estat,
            "fallades_consecutives": self.fallades_consecutives,
            "ultima_latencia": self.ultima_latencia,
        }