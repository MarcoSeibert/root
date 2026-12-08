import enum
from pathlib import Path

FACTIONS_FILE = Path(__file__).with_name("Factions.json")

# Name des Setup-Loggers
GAME_SETUP = "game.setup"


class FactionId(enum.StrEnum):
    """Zählt alle Fraktionen auf."""

    CATS = "cats"
    BIRDS = "birds"
    LIZARDS = "lizards"


# Anzahl der Heimatlichtungen der Katzen
CAT_HOMELAND_COUNT = 3

# Fraktionen, deren Aufbau ein Gebäude auf der Heimatlichtung platziert
HOMELAND_NEEDS_BUILDING_SPOT: frozenset[FactionId] = frozenset({FactionId.CATS, FactionId.BIRDS})

# Herrschaftssonderfälle
# Herrschen immer
AUTOMATIC_RULER = FactionId.LIZARDS
# Herrschen bei Gleichstand
TIE_BREAK_FACTION = FactionId.BIRDS
