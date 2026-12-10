from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import json
import random
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from constants import (
    AUTOMATIC_RULER,
    FACTIONS_FILE,
    HOMELAND_NEEDS_BUILDING_SPOT,
    TIE_BREAK_FACTION,
    AnyColor,
    FactionId,
    SuitId,
)
from maps import ClearingInfo, Map


def take_from(container: dict, key: str, amount: int) -> int:
    """Entfernt bis zu `amount` aus `container[key]` und räumt Einträge mit Wert 0 ab.

    Fehlt der Schlüssel, wird 0 entfernt. Einträge, die dadurch auf 0 fallen oder bereits 0
    sind, werden gelöscht.

    Args:
        container: Dict mit ganzzahligen Werten.
        key: Schlüssel, aus dem entnommen wird.
        amount: Gewünschte Entnahme.

    Returns:
        Anzahl der tatsächlich entfernten Einträge (höchstens `amount`).
    """
    if amount < 0:
        raise ValueError(f"Menge darf nicht negativ sein: {amount}")
    if key not in container:
        return 0
    current = container[key]
    removed = min(current, amount)
    if removed == current:
        del container[key]
    else:
        container[key] = current - removed
    return removed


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
    """

    id: FactionId
    name_deu: str = ""
    name_eng: str = ""
    number_of_warriors: int = 0
    buildings: dict[str, int] = field(default_factory=dict)
    tokens: dict[str, int] = field(default_factory=dict)
    faction_cards: dict[str, dict] = field(default_factory=dict)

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
            buildings=d.get("buildings") or {},
            tokens=d.get("tokens") or {},
            faction_cards=d.get("faction_cards") or {},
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
    buildings: dict[str, int] = field(default_factory=dict)
    tokens: dict[str, int] = field(default_factory=dict)

    def set_start_supply(self) -> None:
        """Setzt den Vorrat des Spielers anhand der Fraktionswerte."""
        self.warriors = self.faction.number_of_warriors
        self.buildings = dict(self.faction.buildings)
        self.tokens = dict(self.faction.tokens)

    def take_warriors(self, amount: int) -> None:
        """Nimmt Krieger aus dem Vorrat.

        Raises:
            ValueError: Bei negativer Menge
            ValueError: Falls nicht genug Krieger im Vorrat sind.
        """
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        elif amount > self.warriors:
            raise ValueError(
                f"{self.name}: Nur {self.warriors} Krieger im Vorrat, {amount} benötigt."
            )
        self.warriors -= amount

    def take_building(self, building: str, amount: int = 1) -> None:
        """Nimmt Gebäude des Typs building aus dem Vorrat.

        Raises:
            ValueError: Bei negativer Menge
            ValueError: Falls nicht genug Gebäude dieses Typs im Vorrat sind.
        """
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        available = self.buildings.get(building, 0)
        if amount > available:
            raise ValueError(
                f"{self.name}: Nur {available} x {building} im Vorrat, {amount} benötigt."
            )
        self.buildings[building] = available - amount

    def take_token(self, token: str, amount: int = 1) -> None:
        """Nimmt Plättchen des Typs token aus dem Vorrat.

        Raises:
            ValueError: Bei negativer Menge
            ValueError: Falls nicht genug Plättchen dieses Typs im Vorrat sind.
        """
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        available = self.tokens.get(token, 0)
        if amount > available:
            raise ValueError(
                f"{self.name}: Nur {available} x {token} im Vorrat, {amount} benötigt."
            )
        self.tokens[token] = available - amount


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
    tokens: dict[FactionId, dict[str, int]] = field(default_factory=dict)
    buildings: dict[FactionId, dict[str, int]] = field(default_factory=dict)
    ruin_items: dict[str, int] = field(default_factory=dict)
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

    def add_warriors(self, faction: FactionId, amount: int, *, from_supply: bool = True) -> None:
        """Fügt eine Anzahl von Kriegern einer Fraktion zur Lichtung hinzu.

        Die Krieger kommen standardmäßig aus dem Vorrat der Fraktion. Mit `from_supply=False`
        werden sie stattdessen neu ins Spiel gebracht, ohne den Vorrat zu verändern.

        Raises:
            ValueError: Bei negativer Menge
            ValueError: Falls der Vorrat nicht ausreicht.
        """
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        elif from_supply:
            self.board.supplies[faction].take_warriors(amount)
        self.warriors[faction] = self.warriors.get(faction, 0) + amount

    def add_building(
        self, faction: FactionId, building: str, amount: int = 1, *, from_supply: bool = True
    ) -> None:
        """Fügt amount Gebäude des Typs building der Fraktion hinzu.

        Die Gebäude kommen standardmäßig aus dem Vorrat der Fraktion. Mit `from_supply=False`
        werden sie stattdessen neu ins Spiel gebracht, ohne den Vorrat zu verändern.

        Raises:
            ValueError: Bei negativer Menge
            ValueError: Falls der Vorrat nicht ausreicht.
        """
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        elif from_supply:
            self.board.supplies[faction].take_building(building, amount)
        slot = self.buildings.setdefault(faction, {})
        slot[building] = slot.get(building, 0) + amount

    def add_token(
        self, faction: FactionId, token: str, amount: int = 1, *, from_supply: bool = True
    ) -> None:
        """Fügt amount Plättchen des Typs token der Fraktion hinzu.

        Die Plättchen kommen standardmäßig aus dem Vorrat der Fraktion. Mit `from_supply=False`
        werden sie stattdessen neu ins Spiel gebracht, ohne den Vorrat zu verändern.

        Raises:
            ValueError: Bei negativer Menge
            ValueError: Falls der Vorrat nicht ausreicht.
        """
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        elif from_supply:
            self.board.supplies[faction].take_token(token, amount)
        slot = self.tokens.setdefault(faction, {})
        slot[token] = slot.get(token, 0) + amount

    def remove_warriors(self, faction: FactionId, amount: int, *, to_supply: bool = True) -> int:
        """Entfernt Krieger einer Fraktion von der Lichtung.

        Die Krieger gehen standardmäßig zurück in den Vorrat der Fraktion. Mit `to_supply=False`
        werden sie stattdessen aus dem Spiel entfernt (für künftige Effekte, die dies verlangen).

        Raises:
            ValueError: Bei negativer Menge

        Returns:
            Anzahl der tatsächlich entfernten Krieger (höchstens `amount`)."""
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        removed = take_from(self.warriors, faction, amount)
        if to_supply and removed:
            self.board.supplies[faction].warriors += removed
        return removed

    def remove_building(
        self, faction: FactionId, building: str, amount: int = 1, *, to_supply: bool = True
    ) -> int:
        """Entfernt amount Gebäude des Typs building der Fraktion von der Lichtung.

        Die Gebäude gehen standardmäßig zurück in den Vorrat der Fraktion. Mit `to_supply=False`
        werden sie stattdessen aus dem Spiel entfernt.

        Raises:
            ValueError: Bei negativer Menge

        Returns:
            Anzahl der tatsächlich entfernten Gebäude (höchstens `amount`)."""
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        slot = self.buildings.get(faction)
        if slot is None:
            return 0
        removed = take_from(slot, building, amount)
        if not slot:
            del self.buildings[faction]
        if to_supply and removed:
            supply = self.board.supplies[faction].buildings
            supply[building] = supply.get(building, 0) + removed
        return removed

    def remove_token(
        self, faction: FactionId, token: str, amount: int = 1, *, to_supply: bool = True
    ) -> int:
        """Entfernt amount Plättchen des Typs token der Fraktion von der Lichtung.

        Die Plättchen gehen standardmäßig zurück in den Vorrat der Fraktion. Mit
        `to_supply=False` werden sie stattdessen aus dem Spiel entfernt.

        Raises:
            ValueError: Bei negativer Menge

        Returns:
            Anzahl der tatsächlich entfernten Plättchen (höchstens `amount`)."""
        if amount < 0:
            raise ValueError(f"Menge darf nicht negativ sein: {amount}")
        slot = self.tokens.get(faction)
        if slot is None:
            return 0
        removed = take_from(slot, token, amount)
        if not slot:
            del self.tokens[faction]
        if to_supply and removed:
            supply = self.board.supplies[faction].tokens
            supply[token] = supply.get(token, 0) + removed
        return removed

    def place_pawn(self, faction: FactionId) -> None:
        """Setzt die Spielfigur einer Fraktion in diese Lichtung.

        Spielfiguren sind keine Krieger: Sie kommen aus keinem Vorrat, zählen nicht für die
        Herrschaft, belegen keinen Bauplatz und verlassen das Spiel nie.
        """
        self.pawns.add(faction)

    def remove_pawn(self, faction: FactionId) -> None:
        """Nimmt die Spielfigur einer Fraktion aus dieser Lichtung, etwa zum Weiterziehen.

        Raises:
            KeyError: Falls die Fraktion hier keine Spielfigur hat.
        """
        self.pawns.remove(faction)

    def free_spots(self) -> int:
        """Zählt die freien Bauplätze der Lichtung."""
        return (
            self.spots
            - self.remaining_ruins
            - sum(sum(b.values()) for b in self.buildings.values())
        )

    def remove_ruin(self) -> None:
        """Entfernt eine Ruine von der Lichtung.

        Raises:
            ValueError: Falls keine Ruine vorhanden ist.
        """
        if self.remaining_ruins <= 0:
            raise ValueError(f"Es gibt keine Ruine auf Lichtung {self.id}.")
        self.remaining_ruins -= 1

    def get_ruler(self) -> FactionId | None:
        """Findet den Herrscher der Lichtung.

        Es zählen Krieger und Gebäude. Die Fraktion AUTOMATIC_RULER herrscht immer, sobald sie ein
        Gebäude hier hat. Sonst gewinnt die stärkste Fraktion; bei Gleichstand herrscht
        TIE_BREAK_FACTION, falls sie daran beteiligt ist.

        Returns:
            Fraktion, die die Lichtung beherrscht, oder None, wenn niemand herrscht (leere Lichtung
            oder unentschiedener Gleichstand).
        """
        if sum(self.buildings.get(AUTOMATIC_RULER, {}).values()) > 0:
            return AUTOMATIC_RULER

        strength: dict[FactionId, int] = dict(self.warriors)
        for faction, buildings in self.buildings.items():
            strength[faction] = strength.get(faction, 0) + sum(buildings.values())

        strength = {fid: n for fid, n in strength.items() if n > 0}
        if not strength:
            return None

        best = max(strength.values())
        leaders = {fid for fid, n in strength.items() if n == best}
        if len(leaders) == 1:
            return next(iter(leaders))
        return TIE_BREAK_FACTION if TIE_BREAK_FACTION in leaders else None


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

    def add_warriors(self, faction: FactionId, amount: int, *, from_supply: bool = True) -> None:
        """Fügt eine Anzahl von Kriegern einer Fraktion zum Wald hinzu.

        Die Krieger kommen standardmäßig aus dem Vorrat der Fraktion. Mit `from_supply=False`
        werden sie stattdessen neu ins Spiel gebracht, ohne den Vorrat zu verändern.

        Raises:
            ValueError: Falls der Vorrat nicht ausreicht.
        """
        if from_supply:
            self.board.supplies[faction].take_warriors(amount)
        self.warriors[faction] = self.warriors.get(faction, 0) + amount

    def remove_warriors(self, faction: FactionId, amount: int, *, to_supply: bool = True) -> int:
        """Entfernt Krieger einer Fraktion aus dem Wald.

        Die Krieger gehen standardmäßig zurück in den Vorrat der Fraktion. Mit `to_supply=False`
        werden sie stattdessen aus dem Spiel entfernt (für künftige Effekte, die dies verlangen).

        Returns:
            Anzahl der tatsächlich entfernten Krieger (höchstens `amount`)."""
        removed = take_from(self.warriors, faction, amount)
        if to_supply and removed:
            self.board.supplies[faction].warriors += removed
        return removed

    def place_pawn(self, faction: FactionId) -> None:
        """Setzt die Spielfigur einer Fraktion in diesen Wald.

        Spielfiguren sind keine Krieger: Sie kommen aus keinem Vorrat, zählen nicht für die
        Herrschaft und verlassen das Spiel nie.
        """
        self.pawns.add(faction)

    def remove_pawn(self, faction: FactionId) -> None:
        """Nimmt die Spielfigur einer Fraktion aus diesem Wald, etwa zum Weiterziehen.

        Raises:
            KeyError: Falls die Fraktion hier keine Spielfigur hat.
        """
        self.pawns.remove(faction)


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
        self.item_supply: list[str] = [
            "sack",
            "sack",
            "stiefel",
            "stiefel",
            "armbrust",
            "hammer",
            "schwert",
            "schwert",
            "teekanne",
            "teekanne",
            "münzen",
            "münzen",
        ]

    def distances_from(self, start: int) -> dict[int, int]:
        """Berechnet die Entfernung von einer Lichtung zu allen erreichbaren Lichtungen.

        Die Entfernung ist die Mindestanzahl an Schritten über die Wege der Karte (Breitensuche).
        Flussverbindungen werden nicht berücksichtigt.
        """
        dist = {start: 0}
        queue = deque([start])
        while queue:
            cid = queue.popleft()
            for nb in self.map.links.get(cid, ()):
                if nb not in dist:
                    dist[nb] = dist[cid] + 1
                    queue.append(nb)
        return dist

    def homelands_available(self, enemy_homelands: set[int], faction: FactionId) -> set[int]:
        """Findet die IDs der möglichen Heimatlichtungen.

        Nur Fraktionen aus HOMELAND_NEEDS_BUILDING_SPOT müssen einen freien Bauplatz finden.
        """
        available = set(self.clearings_by_id) - enemy_homelands
        if faction not in HOMELAND_NEEDS_BUILDING_SPOT:
            return available
        return {cid for cid in available if self.clearings_by_id[cid].free_spots() >= 1}
