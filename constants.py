import enum
from pathlib import Path

# ---------------------------------------------------------------------------
# Dateien
# ---------------------------------------------------------------------------

FACTIONS_FILE = Path(__file__).with_name("factions.json")

# ---------------------------------------------------------------------------
# Fraktionen
# ---------------------------------------------------------------------------


class FactionId(enum.StrEnum):
    """Zählt alle Fraktionen auf."""

    CATS = "cats"
    BIRDS = "birds"
    ALLIANCE = "alliance"
    VAGABOND = "vagabond"
    LIZARDS = "lizards"


# ---------------------------------------------------------------------------
# Kartenfarben
# ---------------------------------------------------------------------------


class SuitId(enum.StrEnum):
    """Zählt alle Kartenfarben auf."""

    FUCHS = "fuchs"
    HASE = "hase"
    MAUS = "maus"
    VOGEL = "vogel"
    FROSCH = "frosch"


class AnyColor:
    """Platzhalter für das Fragezeichen-Symbol: Kostenfarbe frei wählbar.

    "any" ist keine Farbe, sondern ein Joker, deshalb kein Mitglied von SuitId.
    Es existiert genau eine Instanz: ANY_COLOR.
    """

    def __repr__(self) -> str:
        return "ANY_COLOR"


ANY_COLOR = AnyColor()


# ---------------------------------------------------------------------------
# Gegenstände
# ---------------------------------------------------------------------------


class ItemId(enum.StrEnum):
    """Zählt alle Gegenstände auf."""

    SACK = "sack"
    STIEFEL = "stiefel"
    ARMBRUST = "armbrust"
    HAMMER = "hammer"
    SCHWERT = "schwert"
    TEEKANNE = "teekanne"
    MUENZEN = "münzen"
    FACKEL = "fackel"


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

# Name des Setup-Loggers
GAME_SETUP = "game.setup"

# ---------------------------------------------------------------------------
# Spielkonstanten
# ---------------------------------------------------------------------------

# Anzahl der Heimatlichtungen der Katzen
CAT_HOMELAND_COUNT = 3

# Fraktionen, deren Aufbau ein Gebäude auf der Heimatlichtung platziert
HOMELAND_NEEDS_BUILDING_SPOT: frozenset[FactionId] = frozenset({FactionId.CATS, FactionId.BIRDS})

# Zusammensetzung des gemeinsamen Gegenstandsvorrats. Hergestellte Gegenstände
# wandern zu den Fraktionen und kehren nie in den Vorrat zurück.
ITEM_SUPPLY: dict[ItemId, int] = {
    ItemId.SACK: 2,
    ItemId.STIEFEL: 2,
    ItemId.ARMBRUST: 1,
    ItemId.HAMMER: 1,
    ItemId.SCHWERT: 2,
    ItemId.TEEKANNE: 2,
    ItemId.MUENZEN: 2,
}
# ---------------------------------------------------------------------------
# Herrschaftsregeln
# ---------------------------------------------------------------------------

# Herrscht immer
AUTOMATIC_RULER = FactionId.LIZARDS
# Herrscht bei Gleichstand
TIE_BREAK_FACTION = FactionId.BIRDS
