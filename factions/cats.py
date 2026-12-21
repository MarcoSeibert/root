from constants import BuildingId
from factions.base import FactionLogic


class Cats(FactionLogic):
    """Spiellogik der Marquise de Katz."""

    crafting_buildings = (BuildingId.WERKSTATT,)
