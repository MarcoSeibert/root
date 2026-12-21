from __future__ import annotations

from constants import BuildingId, SuitId, TokenId
from model import BoardState, Player


class Game:
    # TODO (elsewhere)
    def __init__(self, board_state: BoardState) -> None:
        self.board_state = board_state


class FactionLogic:
    """Basisklasse für Fraktionslogik: gleiche Phasen-Hooks für alle Fraktionen.

    Jede Fraktion implementiert dieselben Phasen mit eigenem Inhalt. Nicht zutreffende
    Phasen bleiben leer; nur der Aufbau ist Pflicht.

    Attributes:
        player: Spieler, zu dem diese Fraktionslogik gehört.
        crafting_buildings: Namen der Gebäude, mit denen die Fraktion herstellt
        crafting_tokens: Namen der Plättchen, mit denen die Fraktion herstellt
    """

    crafting_buildings: tuple[BuildingId, ...] = ()
    crafting_tokens: tuple[TokenId, ...] = ()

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

    def crafting_symbols(self, game: Game) -> dict[SuitId, int]:
        """Zählt die derzeit verfügbaren Kosten-Symbole je Kartenfarbe.

        Jede Herstellungs-Station deckt nach der Grundregel genau ein Symbol in der Farbe
        ihrer Lichtung ab. Fraktionen mit eigener Zählweise überschreiben diese Methode
        (Echsen-Kult, Vagabund).

        Returns:
            Anzahl verfügbarer Symbole je Kartenfarbe.
        """
        faction = self.player.faction.id
        symbols: dict[SuitId, int] = {}
        for clearing in game.board_state.clearings:
            buildings = clearing.buildings.get(faction, {})
            tokens = clearing.tokens.get(faction, {})
            count = sum(buildings.get(b, 0) for b in self.crafting_buildings) + sum(
                tokens.get(t, 0) for t in self.crafting_tokens
            )
            if count:
                symbols[clearing.suit] = symbols.get(clearing.suit, 0) + count
        return symbols
