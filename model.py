from __future__ import annotations

import json
import random
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from constants import (
    FACTIONS_FILE,
    ITEM_SUPPLY,
    AnyColor,
    BuildingId,
    FactionId,
    ItemId,
    SuitId,
    TokenId,
)
from maps import ClearingInfo, Map


@dataclass(frozen=True)
class Card:
    """Repräsentiert eine einzelne Karte aus einem Kartenspiel.

    Attributes:
        name: Name der Karte, wie er auf der Karte steht.
        suit: Farbe der Karte.
        crafting_cost: Farbsymbole, die zum Herstellen nötig sind (leer, falls die Karte nicht
            herstellbar ist; ANY_COLOR für ein Fragezeichen-Symbol).
        effect: Effekt-Daten der Karte, wie sie in der JSON-Datei stehen.
    """

    name: str
    suit: SuitId
    crafting_cost: tuple[SuitId | AnyColor, ...] = ()
    effect: dict[str, Any] = field(default_factory=dict, compare=False)


class Deck:
    """Repräsentiert einen Satz von Karten mit Zug- und Ablagestapel.

    Attributes:
        name: Name des Kartenspiels, z.B. "base".
        cards: Noch nicht gezogene Karten.
        discard_pile: Abgelegte Karten; sie werden neu gemischt, sobald der Zugstapel leer ist.
    """

    def __init__(self, name: str, cards: Iterable[Card] = (), seed: int | None = None) -> None:
        """Erzeugt ein Kartenspiel und mischt es einmal durch.

        Args:
            name: Name des Kartenspiels.
            cards: Karten, die das Kartenspiel zu Beginn enthält.
            seed: Startwert des Zufallsgenerators; gleiche Startwerte ergeben gleiche Mischreihen-
                folgen (nützlich für Tests).
        """
        self.name = name
        self.cards: list[Card] = list(cards)
        self.discard_pile: list[Card] = []
        self._random = random.Random(seed)
        self.shuffle()

    def shuffle(self) -> None:
        """Mischt den Zugstapel."""
        self._random.shuffle(self.cards)

    def draw(self) -> Card:
        """Zieht die oberste Karte des Zugstapels.

        Ist der Zugstapel leer, wird der Ablagestapel neu gemischt.

        Returns:
            Die gezogene Karte.

        Raises:
            ValueError: Wenn weder Zieh- noch Ablagestapel Karten enthalten.
        """
        if not self.cards:
            self.cards = self.discard_pile
            self.discard_pile = []
            self.shuffle()
        if not self.cards:
            raise ValueError(f"Kartenspiel {self.name!r} hat keine Karten mehr.")
        return self.cards.pop()

    def discard(self, card: Card) -> None:
        """Legt eine Karte auf den Ablagestapel.

        Args:
            card: Karte, die abgelegt wird.
        """
        self.discard_pile.append(card)


@dataclass
class Faction:
    """Repräsentiert eine Fraktion.

    Attributes:
        id: Fraktions-ID.
        name_deu: Name der Fraktion auf Deutsch.
        name_eng: Name der Fraktion auf Englisch.
        number_of_warriors: Gesamtanzahl der Krieger.
        buildings: Art und Gesamtanzahl der Gebäude.
        tokens: Art und Gesamtanzahl der Plättchen.
        faction_cards: Karten dieser Fraktion, Schlüssel ist der Kartenname.
        thumb_path: Pfad zum Thumbnail
    """

    id: FactionId
    name_deu: str = ""
    name_eng: str = ""
    number_of_warriors: int = 0
    buildings: dict[BuildingId, int] = field(default_factory=dict)
    tokens: dict[TokenId, int] = field(default_factory=dict)
    faction_cards: dict[str, dict] = field(default_factory=dict)
    thumb_path: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> Faction:
        """Erzeugt eine Faction aus den JSON-Daten.

        Nur "id" ist Pflicht. Fehlende oder None-Werte werden durch Standardwerte ersetzt.

        Raises:
            ValueError: Falls ID unbekannt ist.
            KeyError: Falls keine ID gegeben wird.
        """
        return cls(
            id=FactionId(d["id"]),
            name_deu=d.get("name_deu", ""),
            name_eng=d.get("name_eng", ""),
            number_of_warriors=d.get("number_of_warriors", 0),
            buildings={BuildingId(k): v for k, v in (d.get("buildings") or {}).items()},
            tokens={TokenId(k): v for k, v in (d.get("tokens") or {}).items()},
            faction_cards=d.get("faction_cards") or {},
            thumb_path=d.get("thumb_path", ""),
        )

    @classmethod
    def list_from_data(cls, data: dict) -> list[Faction]:
        """Erzeugt aus bereits geladenen JSON-Daten die Liste aller Fraktionen."""
        return [cls.from_dict(f) for f in data["factions"]]

    @classmethod
    def all_from_file(cls, path: str | Path = FACTIONS_FILE) -> list[Faction]:
        """Liest eine JSON-Datei ein und gibt alle darin definierten Fraktionen zurück."""
        with open(path, encoding="utf-8") as file:
            return cls.list_from_data(json.load(file))

    @classmethod
    def find_by_name(cls, name: str, factions_list: list[Faction]) -> Faction:
        """Findet eine Fraktion mithilfe ihres Namens.

        Raises:
            ValueError: Falls die Fraktion nicht gefunden wird.
        """
        faction = next((f for f in factions_list if f.is_faction_matching(name)), None)
        if faction is None:
            raise ValueError(f"Unbekannte Fraktion: {name!r}")
        return faction

    def is_faction_matching(self, name: str) -> bool:
        """Überprüft die Fraktion mithilfe von ID oder deutschem oder englischem Namen."""
        n = name.lower()
        return bool(n) and any(n == s.lower() for s in (self.id, self.name_deu, self.name_eng))


@dataclass
class Player:
    """Repräsentiert einen Spieler.

    Attributes:
        name: Name des Spielers.
        faction: Gewählte Fraktion des Spielers.
        seat: Sitzreihenfolge des Spielers.
        score: Aktuelle Punktzahl des Spielers.
        warriors: Anzahl der Krieger im Vorrat.
        buildings: Art und Anzahl der Gebäude im Vorrat.
        tokens: Art und Anzahl der Plättchen im Vorrat.
    """

    name: str
    faction: Faction
    seat: int
    score: int = 0
    warriors: int = 0
    buildings: dict[BuildingId, int] = field(default_factory=dict)
    tokens: dict[TokenId, int] = field(default_factory=dict)

    def set_start_supply(self) -> None:
        """Setzt den Vorrat des Spielers anhand der Fraktionswerte."""
        self.warriors = self.faction.number_of_warriors
        self.buildings = dict(self.faction.buildings)
        self.tokens = dict(self.faction.tokens)


@dataclass
class ClearingState:
    """Zeigt den veränderlichen Zustand der Lichtung im Spiel, im Gegensatz zu ClearingInfo für
    die statischen Kartendaten.

    Attributes:
        id: Numerische ID der Lichtung.
        board: Zustand des Spielbretts, zu dem diese Lichtung gehört.
        remaining_ruins: Anzahl der verbliebenen Ruinen.
        warriors: Anzahl der Krieger je Fraktion.
        tokens: Anzahl der Plättchen je Fraktion.
        buildings: Anzahl der Gebäude je Fraktion.
        ruin_items: Gegenstände, die unter den Ruinen vergraben sind.
        pawns: Anzahl der Spielfiguren je Fraktion.
    """

    id: int
    board: BoardState
    remaining_ruins: int = 0
    warriors: dict[FactionId, int] = field(default_factory=dict)
    tokens: dict[FactionId, dict[TokenId, int]] = field(default_factory=dict)
    buildings: dict[FactionId, dict[BuildingId, int]] = field(default_factory=dict)
    ruin_items: dict[ItemId, int] = field(default_factory=dict)
    pawns: set[FactionId] = field(default_factory=set)

    @property
    def map_info(self) -> ClearingInfo:
        """Statische Daten der Lichtung."""
        return self.board.map.clearings[self.id]

    @property
    def suit(self) -> SuitId:
        """Gemeinschaft (Farbe) der Lichtung."""
        return self.map_info.suit

    @property
    def spots(self) -> int:
        """Anzahl der Bauplätze der Lichtung."""
        return self.map_info.spots

    @property
    def initial_ruins(self) -> int:
        """Anzahl der Ruinen zu Spielbeginn."""
        return self.map_info.ruins

    @property
    def neighbor_ids(self) -> set[int]:
        """IDs aller über Wege direkt verbundenen Lichtungen."""
        return self.board.map.links[self.id]

    @property
    def river_neighbor_ids(self) -> set[int]:
        """IDs aller über den Fluss erreichbaren Nachbarlichtungen.

        Leer, wenn die Lichtung nicht am Fluss liegt.
        """
        return self.board.map.river.get(self.id, set())


@dataclass
class ForestState:
    """Repräsentiert den veränderlichen Zustand eines Waldes.

    Attributes:
        id: ID des Waldes.
        board: Zustand des Spielbretts, zu dem diese Lichtung gehört.
        warriors: Anzahl der Krieger je Fraktion.
        pawns: Anzahl der Spielfiguren je Fraktion.
    """

    id: str
    board: BoardState
    warriors: dict[FactionId, int] = field(default_factory=dict)
    pawns: set[FactionId] = field(default_factory=set)

    @property
    def adjacent_clearing_ids(self) -> set[int]:
        """IDs aller angrenzenden Lichtungen."""
        return self.board.map.forest_links[self.id]


class BoardState:
    """Repräsentiert den veränderlichen Zustand des Spielbretts."""

    def __init__(self, root_map: Map) -> None:
        """Erzeugt ein Spielbrett mit leerem Anfangszustand für die gegebene Karte.

        Für jede Lichtung und jeden Wald der Karte wird ein eigenes Zustandsobjekt angelegt.
        Die Ruinen der Lichtungen werden mit den Werten der Karte initialisiert, alle übrigen
        Bestände (Krieger, Plättchen, Gebäude) sind zunächst leer.
        """
        self.map = root_map
        self.clearings = [
            ClearingState(id=cid, board=self, remaining_ruins=info.ruins)
            for cid, info in root_map.clearings.items()
        ]
        self.clearings_by_id = {c.id: c for c in self.clearings}

        self.forests = [ForestState(id=fid, board=self) for fid in root_map.forest_links]
        self.forests_by_id = {f.id: f for f in self.forests}

        self.supplies: dict[FactionId, Player] = {}
        self.item_supply: dict[ItemId, int] = dict(ITEM_SUPPLY)


class Game:
    # TODO (elsewhere)
    def __init__(self, board_state: BoardState) -> None:
        self.board_state = board_state
