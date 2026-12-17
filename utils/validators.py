import ipaddress
import re

# Expressió regular bàsica per validar noms de domini o hostnames locals
PATRO_HOSTNAME = re.compile(
    r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*$"
)


def validar_alies(alies):
    """Comprova que l'àlies no estigui buit i no sigui massa llarg."""
    text = alies.strip()
    if not text:
        raise ValueError("L'àlies no pot estar buit.")
    if len(text) > 40:
        raise ValueError("L'àlies no pot superar els 40 caràcters.")
    return text


def validar_host(host):
    """Valida que l'adreça sigui una IPv4 vàlida o un nom de domini correcte."""
    text = host.strip()
    if not text:
        raise ValueError("L'adreça IP o nom de domini no pot estar buit.")

    # Si tot són números i punts, ha de ser una IPv4 vàlida (evita '999.999.1.1')
    parts = text.split(".")
    if all(part.isdigit() for part in parts):
        try:
            ipaddress.IPv4Address(text)
            return text
        except ValueError:
            raise ValueError(f"L'adreça IPv4 '{text}' no és vàlida.")

    if not PATRO_HOSTNAME.match(text):
        raise ValueError(f"El nom de domini '{text}' no és vàlid.")

    return text


def validar_ports(ports_text):
    """Converteix un text com '80, 443' en una llista de ports TCP vàlids (1-65535)."""
    text = ports_text.strip()
    if not text:
        return []

    ports = []
    for part in text.split(","):
        tros = part.strip()
        if not tros:
            continue
        try:
            port = int(tros)
        except ValueError:
            raise ValueError(f"El port '{tros}' no és un número enter.")
        if port < 1 or port > 65535:
            raise ValueError(f"El port {port} ha d'estar entre 1 i 65535.")
        if port not in ports:
            ports.append(port)

    return ports


def validar_enter_positiu(valor_text, nom_camp):
    """Valida que un text representi un enter més gran o igual a 1."""
    try:
        valor = int(valor_text.strip())
    except ValueError:
        raise ValueError(f"El camp '{nom_camp}' ha de ser un número enter.")
    if valor < 1:
        raise ValueError(f"El camp '{nom_camp}' ha de ser com a mínim 1.")
    return valor


def validar_float_positiu(valor_text, nom_camp):
    """Valida que un text representi un número positiu (accepta punt o coma)."""
    try:
        valor = float(valor_text.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"El camp '{nom_camp}' ha de ser un número.")
    if valor <= 0:
        raise ValueError(f"El camp '{nom_camp}' ha de ser major que 0.")
    return valor