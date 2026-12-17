# NetPulse

**NetPulse** és una aplicació interactiva de terminal (CLI) desenvolupada en Python 3 per al monitoratge actiu de disponibilitat i latència de dispositius en xarxes locals (LAN).

Projecte de l'assignatura **Fonaments d'Enginyeria de Software (FES)** — Grau en Enginyeria de Sistemes de Telecomunicació i Electrònica (UAB, curs 2026-2027).

## Equip
* Roger Faro (1798345)
* Guillem Aguilera (1800393)

## Estat actual (Lliurament 3 — Versió Beta)
Flux principal funcional implementat amb llibreries estàndard de Python (sense dependències externes):
* Gestió completa de nodes (alta, llistat, edició i eliminació).
* Validació d'entrades (IPv4/domini, rang de ports TCP i paràmetres numèrics).
* Sondeig dual: connectivitat ICMP (*ping*) multiplataforma i comprovació de ports TCP amb *sockets*.
* Classificació d'estats (`Online`, `Degradat`, `Offline`) amb tolerància a *N* fallades consecutives.
* Persistència local en SQLite (`netpulse.db`), càlcul de disponibilitat (24h), registre d'incidències i purga de dades antigues.
* Proves unitàries automatitzades amb `unittest`.

## Estructura del projecte
```text
netpulse-fes/
├── models/          # Classe Node
├── utils/           # Validació d'entrades
├── database/        # Persistència SQLite i purga de 24h
├── network/         # Sondeig ICMP i ports TCP
├── core/            # Motor d'avaluació i classificació
├── ui/              # Menú interactiu de terminal (CLI)
├── tests/           # Proves unitàries
└── main.py          # Punt d'entrada