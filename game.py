from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import logging
from collections.abc import Callable

from constants import GAME_SETUP, FactionId
from factions import FACTION_LOGIC
from factions.base import FactionLogic
from maps import Map
from model import BoardState, Deck, Player


class Game:
    """Steuert Aufbau und Ablauf einer Partie.

    Hält die Spieler, die gewählte Karte und das Deck sowie den Spielbrett-Zustand.
    Eingaben der Spieler laufen über `ask`, sodass sich die Abfrage in Tests durch eine eigene
    Funktion ersetzen lässt.

    Attributes:
        logger: Logger der Klasse.
        players: Alle Spieler, sortiert nach Sitzplatz.
        chosen_map: Gewählte Karte.
        chosen_deck: Gewählter Kartensatz.
        use_hirelings: Ob Heuerlinge verwendet werden.
        use_landmarks: Ob Wahrzeichen verwendet werden.
        use_bots: Ob Bots verwendet werden.
        ask: Funktion zur Abfrage von Eingaben (Standard: `input`).
        say: Funktion zur Ausgabe von Hinweisen an die Spieler (Standard: `print`).
        board_state: Veränderlicher Zustand des Spielbretts.
        homelands: Heimatlichtungen (IDs) je Fraktion; wird beim Aufbau gefüllt.
        faction_logic: Logik-Instanz je Fraktion.
    """

    logger = logging.getLogger("game")

    def __init__(
        self,
        players: list[Player],
        chosen_map: Map,
        chosen_deck: Deck,
        use_hirelings: bool = False,
        use_landmarks: bool = False,
        use_bots: bool = False,
        ask: Callable[[str], str] = input,
        say: Callable[[str], None] = print,
    ) -> None:
        """Erzeugt eine Partie mit leerem Spielbrett.

        Die Spieler werden nach Sitzplatz sortiert. Für jeden Spieler wird eine Logik-Instanz
        seiner Fraktion erzeugt; der eigentliche Aufbau erfolgt erst in `set_up`.

        Args:
            players: Teilnehmende Spieler.
            chosen_map: Gewählte Karte.
            chosen_deck: Gewählter Kartensatz.
            use_hirelings: Heuerlinge verwenden.
            use_landmarks: Wahrzeichen verwenden.
            use_bots: Bots verwenden.
            ask: Funktion, die einen Prompt entgegennimmt und die Eingabe als String zurückgibt.
            say: Funktion, die einen Hinweistext an die Spieler ausgibt.
        """
        self.players = sorted(players, key=lambda p: p.seat)
        self.chosen_map = chosen_map
        self.chosen_deck = chosen_deck
        self.use_hirelings = use_hirelings
        self.use_landmarks = use_landmarks
        self.use_bots = use_bots
        self.ask = ask
        self.say = say

        self.board_state = BoardState(chosen_map)
        self.homelands: dict[FactionId, set[int]] = {}
        for player in self.players:
            self.board_state.supplies[player.faction.id] = player

        self.faction_logic: dict[FactionId, FactionLogic] = {
            p.faction.id: FACTION_LOGIC[p.faction.id](p) for p in self.players
        }

        self.logger.info("Spielstart.")

    def set_up(self) -> None:
        """Führt den Aufbau für alle Spieler in Sitzplatz-Reihenfolge durch.

        Raises:
            KeyError: Wenn für die Fraktion eines Spielers keine Logik registriert ist.
        """
        setup_logger = logging.getLogger(GAME_SETUP)
        for player in self.players:
            setup_logger.info(
                "Set-up für Spieler %s als '%s'.", player.name, player.faction.name_deu
            )
            self.faction_logic[player.faction.id].set_up(self)
            setup_logger.info("Set-up für %s abgeschlossen.", player.name)

    def ask_int(self, prompt: str, valid: set[int]) -> int:
        """Fragt so lange nach einer Zahl, bis eine gültige eingegeben wurde.

        Args:
            prompt: Angezeigte Frage.
            valid: Menge der erlaubten Werte.

        Returns:
            Die eingegebene, gültige Zahl.

        Raises:
            ValueError: Wenn `valid` leer ist.
        """
        if not valid:
            raise ValueError(f"Keine gültigen Optionen für {prompt!r}.")
        while True:
            raw = self.ask(f"{prompt} {sorted(valid)}: ").strip()
            try:
                value = int(raw)
            except ValueError:
                self.say(f"Wähle eine Nummer aus: {sorted(valid)}")
                continue
            if value in valid:
                return value
            self.say(f"{value} ist nicht gültig.")

    def enemy_homelands(self, player: Player) -> set[int]:
        """Sammelt die Heimatlichtungen aller anderen Fraktionen.

        Args:
            player: Spieler, dessen eigene Fraktion ausgenommen wird.

        Returns:
            IDs aller gegnerischen Heimatlichtungen.
        """
        enemy: set[int] = set()
        for fid, ids in self.homelands.items():
            if fid != player.faction.id:
                enemy |= ids
        return enemy
