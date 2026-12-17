import platform
import re
import socket
import subprocess

# Captura la latència en sortides en anglès, castellà i català (ex. time=12ms, tiempo<1ms)
PATRO_RTT = re.compile(r"(?:time|tiempo|temps)\s*[=<]\s*([\d.,]+)\s*ms", re.IGNORECASE)


class NetworkProber:
    """Realitza comprovacions de connectivitat ICMP (ping) i ports TCP."""

    def __init__(self, timeout_s=2.0):
        self.timeout_s = timeout_s

    def fer_ping(self, host):
        """Envia un ping ICMP al host. Retorna (True, rtt_ms) o (False, None)."""
        sistema = platform.system().lower()
        timeout_ms = str(int(self.timeout_s * 1000))

        if sistema == "windows":
            comanda = ["ping", "-n", "1", "-w", timeout_ms, host]
        elif sistema == "darwin":  # macOS
            comanda = ["ping", "-c", "1", "-W", timeout_ms, host]
        else:  # Linux
            comanda = ["ping", "-c", "1", "-W", str(max(1, round(self.timeout_s))), host]

        try:
            resultat = subprocess.run(
                comanda,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=self.timeout_s + 2,
            )
        except (subprocess.TimeoutExpired, OSError):
            return False, None

        if resultat.returncode != 0:
            return False, None

        coincidencia = PATRO_RTT.search(resultat.stdout)
        if not coincidencia:
            # Evita falsos positius en Windows quan retorna codi 0 però sense resposta real
            return False, None

        rtt_ms = float(coincidencia.group(1).replace(",", "."))
        return True, rtt_ms

    def comprovar_port_tcp(self, host, port):
        """Intenta obrir una connexió TCP al port indicat. Retorna True o False."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(self.timeout_s)
                codi = sock.connect_ex((host, port))
                return codi == 0
        except OSError:
            return False