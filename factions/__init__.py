"""Fraktionslogik: pro Fraktion eine Klasse mit einheitlichen Phasen-Hooks."""

from constants import FactionId

from factions.base import FactionLogic
from factions.birds import Birds
from factions.cats import Cats

# Registry: Fraktions-ID → Logik-Klasse. Neue Fraktion = neue Datei + eine Zeile hier.
FACTION_LOGIC: dict[FactionId, type[FactionLogic]] = {
    FactionId.CATS: Cats,
    FactionId.BIRDS: Birds,
}
