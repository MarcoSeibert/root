import enum
from pathlib import Path

# ---------------------------------------------------------------------------
# Dateien
# ---------------------------------------------------------------------------

FACTIONS_FILE = Path(__file__).with_name("factions.json")

# ---------------------------------------------------------------------------
# Aufzählungen
# ---------------------------------------------------------------------------


class FactionId(enum.StrEnum):
    """Zählt alle Fraktionen auf."""

    CATS = "cats"
    BIRDS = "birds"
    ALLIANCE = "alliance"
    VAGABOND = "vagabond"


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


class BuildingId(enum.StrEnum):
    """Zählt alle Gebäude auf."""

    SAEGEMUEHLE = "sägemühle"
    REKRUTIERER = "rekrutierer"
    WERKSTATT = "werkstatt"
    NEST = "nest"
    MAUSSTUETZPUNKT = "mausstützpunkt"
    FUCHSSTUETZPUNKT = "fuchsstützpunkt"
    HASENSTUETZPUNKT = "hasenstützpunkt"
    MAUSGARTEN = "mausgarten"
    FUCHSGARTEN = "fuchsgarten"
    HASENGARTEN = "hasengarten"


class TokenId(enum.StrEnum):
    """Zählt alle Plättchen auf."""

    FESTUNG = "festung"
    HOLZ = "holz"
    SYMPATHIE = "sympathie"


# ---------------------------------------------------------------------------
# Spielkonstanten
# ---------------------------------------------------------------------------

ITEM_SUPPLY: dict[ItemId, int] = {
    ItemId.SACK: 2,
    ItemId.STIEFEL: 2,
    ItemId.ARMBRUST: 1,
    ItemId.HAMMER: 1,
    ItemId.SCHWERT: 2,
    ItemId.TEEKANNE: 2,
    ItemId.MUENZEN: 2,
}
