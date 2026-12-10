from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import logging
from typing import TYPE_CHECKING

from constants import CAT_HOMELAND_COUNT, GAME_SETUP
from factions.base import FactionLogic

if TYPE_CHECKING:
    from game import Game


class Cats(FactionLogic):
    """Spiellogik der Marquise de Katz."""

    crafting_stations = ("Werkstatt",)

    @staticmethod
    def _homeland_candidates(game: Game, chosen: list[int], available: set[int]) -> set[int]:
        """Findet die Lichtungen, die als nächste Heimatlichtung infrage kommen.

        Die erste Heimatlichtung ist frei wählbar, jede weitere muss an eine bereits gewählte
        angrenzen.

        Args:
            game: Partie, auf deren Brett gewählt wird.
            chosen: Bereits gewählte Heimatlichtungen.
            available: IDs aller grundsätzlich möglichen Heimatlichtungen.

        Returns:
            IDs der möglichen nächsten Heimatlichtungen.
        """
        options = available - set(chosen)
        if chosen:
            adjacent: set[int] = set()
            for cid in chosen:
                adjacent |= game.board_state.clearings_by_id[cid].neighbor_ids
            options &= adjacent
        return options

    def _can_complete_homelands(self, game: Game, chosen: list[int], available: set[int]) -> bool:
        """Prüft, ob sich `chosen` zu allen Heimatlichtungen ergänzen lässt.

        Args:
            game: Partie, auf deren Brett gewählt wird.
            chosen: Bereits gewählte Heimatlichtungen.
            available: IDs aller grundsätzlich möglichen Heimatlichtungen.

        Returns:
            True, wenn eine Folge gültiger Wahlen bis `CAT_HOMELAND_COUNT` existiert.
        """
        if len(chosen) == CAT_HOMELAND_COUNT:
            return True
        return any(
            self._can_complete_homelands(game, chosen + [cid], available)
            for cid in self._homeland_candidates(game, chosen, available)
        )

    def ask_homelands(self, game: Game) -> list[int]:
        """Lässt den Spieler drei zusammenhängende Heimatlichtungen wählen.

        Bereits gewählte und von anderen Fraktionen belegte Lichtungen stehen nicht zur Auswahl.
        Jede weitere Lichtung muss an eine bereits gewählte angrenzen. Angeboten werden nur
        Lichtungen, mit denen sich die Auswahl noch vollenden lässt, sodass es keine Sackgassen
        gibt.

        Args:
            game: Partie, auf deren Brett gewählt wird.

        Returns:
            IDs der drei gewählten Lichtungen.

        Raises:
            ValueError: Wenn sich keine drei zusammenhängenden Heimatlichtungen finden lassen.
        """
        available = game.board_state.homelands_available(
            game.enemy_homelands(self.player), self.player.faction.id
        )
        chosen: list[int] = []
        for i in range(1, CAT_HOMELAND_COUNT + 1):
            options = {
                cid
                for cid in self._homeland_candidates(game, chosen, available)
                if self._can_complete_homelands(game, chosen + [cid], available)
            }
            if not options:
                raise ValueError(
                    f"Keine {CAT_HOMELAND_COUNT} zusammenhängenden Heimatlichtungen verfügbar."
                )
            chosen.append(game.ask_int(f"Heimatlichtung {i}", options))
        return chosen

    def set_up(self, game: Game) -> None:
        """Baut die Katzen auf.

        Ablauf:
            1. Start-Vorrat setzen und drei Heimatlichtungen wählen.
            2. Krieger verteilen: 2 je Heimatlichtung, 1 auf jede andere.
            3. Festung auf einer Heimatlichtung platzieren, bevorzugt nicht angrenzend an
               gegnerische Heimatlichtungen.
            4. Je ein Gebäude pro Gebäudetyp auf verschiedenen Heimatlichtungen bauen.

        Raises:
            ValueError: Wenn auf einer Lichtung kein Bauplatz frei ist.
        """
        player = self.player
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        logger.debug("Set-up für Katzen gestartet.")
        player.set_start_supply()
        board = game.board_state

        # Wähle drei benachbarte Heimatlichtungen
        homelands = self.ask_homelands(game)
        game.homelands[player.faction.id] = set(homelands)
        logger.debug("Heimatlichtungen gewählt: %s", homelands)

        # Platziere Krieger
        for clearing in board.clearings:
            amount = 2 if clearing.id in homelands else 1
            clearing.add_warriors(player.faction.id, amount)
        logger.debug("Krieger platziert, %d Krieger noch im Vorrat.", player.warriors)

        # Platziere Festung
        keep_options = set(homelands)
        enemy_ids = game.enemy_homelands(player)
        if enemy_ids:
            enemy_adjacent: set[int] = set()
            for cid in enemy_ids:
                enemy_adjacent |= board.clearings_by_id[cid].neighbor_ids
            if keep_options - enemy_adjacent:
                keep_options -= enemy_adjacent
            else:
                logger.warning(
                    "Kein Platz für die Festung ohne angrenzende, gegnerische Heimatlichtung."
                    "Freie Platzwahl."
                )
        keep_id = game.ask_int("Lichtung für die Festung", keep_options)
        keep = board.clearings_by_id[keep_id]
        keep.add_token(player.faction.id, "Festung")
        logger.debug("Festung auf Lichtung %s", keep_id)

        # Platziere Gebäude
        used: set[int] = set()
        for building in player.faction.buildings:
            options = set(homelands) - used
            cid = game.ask_int(f"Wo soll {building} gebaut werden?", options)
            target = board.clearings_by_id[cid]
            if target.free_spots() < 1:
                raise ValueError(f"Lichtung {cid} hat keinen freien Bauplatz.")
            target.add_building(player.faction.id, building)
            used.add(cid)
            logger.debug("%s auf Lichtung %s gebaut.", building, cid)

        logger.debug(
            "Set-up fertig: %d Krieger, %s Gebäude, %s Plättchen im Vorrat.",
            player.warriors,
            player.buildings,
            player.tokens,
        )
