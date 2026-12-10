from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import logging
from typing import TYPE_CHECKING

from constants import GAME_SETUP, SuitId
from factions.base import FactionLogic
from model import Player

if TYPE_CHECKING:
    from game import Game


class Vagabond(FactionLogic):
    """Spiellogik des Vagabunden.

    Quests, Ruinen-Schätze und Beziehungen zu den Fraktionen folgen in
    späteren Ausbaustufen.

    Attributes:
        character: Name des gewählten Charakters (leer, bis er im Set-up gewählt wird).
        items: Gegenstände im Rucksack des Vagabunden.
    """

    def __init__(self, player: Player) -> None:
        """Erzeugt die Vagabund-Logik mit noch ungewähltem Charakter und leerem Rucksack."""
        self.character = ""
        self.items: list[str] = []
        super().__init__(player)

    def set_up(self, game: Game) -> None:
        """Baut den Vagabunden auf.

        Ablauf:
            1. Charakter wählen und dessen Startausrüstung in den Rucksack legen.
            2. Wald wählen und die Figur dort platzieren.
        """
        player = self.player
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        player.set_start_supply()

        # Wähle Charakter
        characters = list(player.faction.faction_cards["Charakterkarten"])
        logger.debug("Verfügbare Charaktere: %s", characters)
        index = game.ask_int("Charakter", set(range(1, len(characters) + 1)))
        self.character = characters[index - 1]
        self.items = list(
            player.faction.faction_cards["Charakterkarten"][self.character]["Ausrüstung"]
        )
        logger.debug("Charakter gewählt: %s mit Ausrüstung %s", self.character, self.items)

        # Wähle Wald und platziere die Figur
        forest_ids = sorted(game.board_state.forests_by_id)
        logger.debug("Verfügbare Wälder: %s", forest_ids)
        index = game.ask_int("Wald", set(range(1, len(forest_ids) + 1)))
        forest = game.board_state.forests_by_id[forest_ids[index - 1]]
        forest.place_pawn(player.faction.id)
        logger.debug("Figur im Wald %s platziert.", forest.id)

    def crafting_symbols(self, game: Game) -> dict[SuitId, int]:
        """Der Vagabund stellt mit Hämmern auf seiner aktuellen Lichtung her.

        Jede hergestellte Karte erschöpft einen Hammer; alle Kosten-Symbole der Karte
        müssen der Farbe der aktuellen Lichtung entsprechen. Noch nicht umgesetzt, weil
        Bewegung und erschöpfte Gegenstände noch fehlen.

        Raises:
            NotImplementedError: Bis Bewegung und Gegenstands-Erschöpfung existieren.
        """
        raise NotImplementedError(
            "Vagabund stellt her, sobald Bewegung und Erschöpfung existieren."
        )
