from constants import TokenId
from factions.base import FactionLogic


class Alliance(FactionLogic):
    """Spiellogik der Waldland-Allianz."""

    crafting_tokens = (TokenId.SYMPATHIE,)
