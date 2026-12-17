from core.monitor_engine import MonitorEngine
from database.db_manager import DatabaseManager
from network.prober import NetworkProber
from ui.cli import ConsoleUI


def main():
    db = DatabaseManager("netpulse.db")
    prober = NetworkProber(timeout_s=2.0)
    motor = MonitorEngine(
        db_manager=db,
        prober=prober,
        interval_segons=15,
        llindar_latencia_ms=100.0,
        max_fallades=3,
    )
    interficie = ConsoleUI(db_manager=db, motor=motor)
    interficie.executar()


if __name__ == "__main__":
    main()