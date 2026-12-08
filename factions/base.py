from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

from typing import TYPE_CHECKING

from model import Player

if TYPE_CHECKING:
    from game import Game


class FactionLogic:
    """Basisklasse für Fraktionslogik: gleiche Phasen-Hooks für alle Fraktionen.

    Jede Fraktion implementiert dieselben Phasen mit eigenem Inhalt. Nicht zutreffende
    Phasen bleiben leer; nur der Aufbau ist Pflicht.

    Attributes:
        player: Spieler, zu dem diese Fraktionslogik gehört.
    """

    def __init__(self, player: Player) -> None:
        self.player = player

    def set_up(self, game: Game) -> None:
        """Baut die Fraktion auf. Muss von jeder Fraktion implementiert werden."""
        raise NotImplementedError

    def birdsong(self, game: Game) -> None:
        """Morgenröte-Phase; Standard: nichts zu tun."""

    def daylight(self, game: Game) -> None:
        """Tageslicht-Phase; Standard: nichts zu tun."""

    def evening(self, game: Game) -> None:
        """Abend-Phase; Standard: nichts zu tun."""
