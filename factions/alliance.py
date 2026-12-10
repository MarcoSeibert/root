from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import logging
from typing import TYPE_CHECKING

from constants import GAME_SETUP
from factions.base import FactionLogic

if TYPE_CHECKING:
    from game import Game


class Alliance(FactionLogic):
    """Spiellogik der Waldland-Allianz."""

    crafting_stations = ("Sympathie",)

    def set_up(self, game: Game) -> None:
        """Baut die Allianz auf.

        Ablauf:
            1. Lege drei Karten auf den Unterstützerstapel
        """
        player = self.player
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        player.set_start_supply()

        # TODO ziehe 3 Karten. Kann erst implementiert werden, wenn es Decks gibt

        logger.debug(
            "Set-up fertig: %d Krieger, %s Gebäude, %s Plättchen im Vorrat.",
            player.warriors,
            player.buildings,
            player.tokens,
        )
