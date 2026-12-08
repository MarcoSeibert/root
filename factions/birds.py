from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import logging
from typing import TYPE_CHECKING

from constants import GAME_SETUP

from factions.base import FactionLogic

if TYPE_CHECKING:
    from game import Game


class Birds(FactionLogic):
    """Spiellogik der Baumkronen-Dynastie."""

    def set_up(self, game: Game) -> None:
        """Baut die Vögel auf.

        Ablauf:
            1. Start-Vorrat setzen und Heimatlichtung am Kartenrand wählen. Bevorzugt mit
               Mindestabstand 3 zu allen gegnerischen Heimatlichtungen, sonst zumindest nicht
               angrenzend, sonst freie Wahl.
            2. Dort ein Nest und 6 Krieger platzieren.
            3. Anführer wählen und dessen Wesire in die Spalten legen.

        Raises:
            ValueError: Wenn auf der Heimatlichtung kein Bauplatz frei ist.
        """
        player = self.player
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        player.set_start_supply()
        board = game.board_state

        # Wähle Heimatlichtung
        enemy_ids = game.enemy_homelands(player)
        options = board.homelands_available(enemy_ids, player.faction.id) & board.map.edge_clearings
        if enemy_ids:
            dist_by_enemy = {e: board.distances_from(e) for e in enemy_ids}
            enemy_adjacent: set[int] = set()
            for cid in enemy_ids:
                enemy_adjacent |= board.clearings_by_id[cid].neighbor_ids
            with_distance = {
                cid for cid in options if all(d[cid] >= 3 for d in dist_by_enemy.values())
            }
            if with_distance:
                options = with_distance
            elif options - enemy_adjacent:
                options -= enemy_adjacent
                logger.warning(
                    "Keine Heimatlichtung mit Abstand 3 möglich. Auswahl aus nicht-angrenzend."
                )
            else:
                logger.warning("Keine nicht-angrenze Heimatlichtung möglich. Freie Platzwahl")
        homeland_id = game.ask_int("Heimatlichtung", options)
        game.homelands[player.faction.id] = {homeland_id}
        logger.debug("Heimatlichtung gewählt: %s", homeland_id)

        # Baue Nest und platziere 6 Krieger
        homeland = board.clearings_by_id[homeland_id]
        if homeland.free_spots() < 1:
            raise ValueError(f"Lichtung {homeland_id} hat keinen freien Bauplatz.")
        homeland.add_building(player.faction.id, "Nest")
        homeland.add_warriors(player.faction.id, 6)
        logger.debug("Nest gebaut, %d Krieger noch im Vorrat.", player.warriors)

        # Wähle Anführer
        leaders = list(player.faction.faction_cards)
        logger.debug("Verfügbare Anführer: %s", leaders)
        index = game.ask_int("Anführer", set(range(1, len(leaders) + 1)))
        player.leader = leaders[index - 1]
        logger.debug("Anführer gewählt: %s", player.leader)

        # Wesire in die Leader-Spalten
        player.vizier_columns = list(player.faction.faction_cards[player.leader]["Wesir"])
        logger.debug("Wesire in Spalten: %s", player.vizier_columns)

        logger.debug(
            "Set-up fertig: %d Krieger, %s Gebäude im Vorrat. %s Anführer aktiv.",
            player.warriors,
            player.buildings,
            player.leader,
        )
