from __future__ import annotations

from dataclasses import dataclass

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
        crafting_pieces: Namen der Gebäude und Plättchen, mit denen die Fraktion nach der
            Grundregel herstellt. Leer, wenn die Fraktion eine eigene Zählweise hat (Vagabund).
    """

    crafting_pieces: tuple[str, ...] = ()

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
            count = sum(
                clearing.buildings.get(faction, {}).get(station, 0)
                + clearing.tokens.get(faction, {}).get(station, 0)
                for station in self.crafting_pieces
            )
            if count:
                symbols[clearing.suit] = symbols.get(clearing.suit, 0) + count
        return symbols

    @dataclass(frozen=True)
    class Move:
        player: Player
        start: int
        goal: int
        count: int

    @dataclass(frozen=True)
    class Battle:
        player: Player
        clearing: int
        defender: Player

    @dataclass(frozen=True)
    class Recruit:
        player: Player
        clearing: int
        count: int

    @dataclass(frozen=True)
    class Build:
        player: Player
        clearing: int
        building: BuildingId

    @dataclass(frozen=True)
    class PlaceToken:
        player: Player
        clearing: int
        token: TokenId

    @dataclass(frozen=True)
    class Craft:
        player: Player
        card: str

    @dataclass(frozen=True)
    class DrawCard:
        player: Player

    @dataclass(frozen=True)
    class DiscardCard:
        player: Player
        card: str

    @dataclass(frozen=True)
    class RemoveFromBoard:
        player: Player
        clearing: int
        thing: BuildingId | TokenId | int  # Building/Token/Warriors
