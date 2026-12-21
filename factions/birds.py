from constants import BuildingId
from factions.base import FactionLogic


class Birds(FactionLogic):
    """Spiellogik der Baumkronen-Dynastie."""

    crafting_buildings = (BuildingId.NEST,)
