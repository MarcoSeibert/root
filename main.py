import logging
import sys

from PySide6.QtWidgets import (
    QApplication,
)

from controller import SetUpController
from model import Faction


def configure_logging(level: int = logging.INFO) -> None:
    """Konfiguriert den Logger."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stdout,
    )


if __name__ == "__main__":
    configure_logging(logging.DEBUG)

    app = QApplication([])

    factions = Faction.all_from_file()
    controller = SetUpController(factions)
    controller.start()

    sys.exit(app.exec())
