from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import logging
import sys

from decks import DECKS
from game import Game
from maps import MAPS
from model import (
    Deck,
    Faction,
    Player,
)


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
    factions = Faction.all_from_file()
    f1 = Faction.find_by_name("Cats", factions)  # User input
    f2 = Faction.find_by_name("Birds", factions)  # User input
    p1 = Player("Marco", f1, 1)  # User input
    p2 = Player("Mareike", f2, 2)  # User input
    g = Game([p1, p2], MAPS["autumn"], Deck("base", DECKS["base"]))
    g.set_up()
