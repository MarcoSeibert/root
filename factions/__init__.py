"""Fraktionslogik: pro Fraktion eine Klasse mit einheitlichen Phasen-Hooks."""

from constants import FactionId

from factions.alliance import Alliance
from factions.base import FactionLogic
from factions.birds import Birds
from factions.cats import Cats
from factions.vagabond import Vagabond

# Registry: Fraktions-ID → Logik-Klasse. Neue Fraktion = neue Datei + eine Zeile hier.
FACTION_LOGIC: dict[FactionId, type[FactionLogic]] = {
    FactionId.CATS: Cats,
    FactionId.BIRDS: Birds,
    FactionId.ALLIANCE: Alliance,
    FactionId.VAGABOND: Vagabond,
}
