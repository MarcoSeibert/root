from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import ClassVar, Literal

from Maps import MAPS, Map

CLEARING_DATA = {"id": "%s"}

with open("Factions.json") as file:
    FACTIONS = json.load(file)


class Deck:
    def __init__(self, name: str) -> None:
        self.name = name


class FactionId(enum.StrEnum):
    CATS = "cats"
    BIRDS = "birds"


@dataclass
class Faction:
    id: FactionId
    name_deu: str = ""
    name_eng: str = ""
    number_of_warriors: int = 0
    buildings: dict[str, int] = field(default_factory=dict)
    tokens: dict[str, int] = field(default_factory=dict)
    other_pieces: dict[str, int] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> Faction:
        return cls(
            id=FactionId(d["id"]),
            name_deu=d.get("name_deu", ""),
            name_eng=d.get("name_eng", ""),
            number_of_warriors=d.get("number_of_warriors", 0),
            buildings=d.get("buildings") or {},
            tokens=d.get("tokens") or {},
            other_pieces=d.get("other_pieces") or {},
        )

    @classmethod
    def list_from_data(cls, data: dict) -> list[Faction]:
        return [cls.from_dict(f) for f in data["factions"]]

    @classmethod
    def all_from_file(cls, path: str = "Factions.json") -> list[Faction]:
        with open(path) as file:
            return cls.list_from_data(json.load(file))

    @classmethod
    def find_by_name(cls, name: str, fs: list[Faction]) -> Faction:
        faction = next((f for f in fs if f.is_faction_matching(name)), None)
        if faction is None:
            raise ValueError(f"Unbekannte Fraktion: {name!r}")
        return faction

    def is_faction_matching(self, name: str) -> bool:
        n = name.lower()
        return bool(n) and any(
            n == s.lower() for s in (self.id, self.name_deu, self.name_eng)
        )


@dataclass
class Player:
    name: str
    faction: Faction
    seat: int
    score: int = 0
    warriors: int = 0
    buildings: dict[str, int] = field(default_factory=dict)
    tokens: dict[str, int] = field(default_factory=dict)
    other_pieces: dict[str, int] = field(default_factory=dict)

    def set_start_supply(self) -> None:
        self.warriors = self.faction.number_of_warriors
        self.buildings = dict(self.faction.buildings)
        self.tokens = dict(self.faction.tokens)
        self.other_pieces = dict(self.faction.other_pieces)


@dataclass
class ClearingState:
    id: int
    board: BoardState
    warriors: dict[FactionId, int] = field(default_factory=dict)
    tokens: dict[FactionId, dict[str, int]] = field(default_factory=dict)
    buildings: dict[FactionId, dict[str, int]] = field(default_factory=dict)
    ruin_items: dict[str, int] = field(default_factory=dict)
    other_pieces: dict[FactionId, dict[str, int]] = field(default_factory=dict)

    @property
    def map_info(self) -> dict:
        return self.board.map.clearings[self.id]

    @property
    def suit(self) -> str:
        return self.map_info["type"]

    @property
    def spots(self) -> int:
        return self.map_info["spots"]

    @property
    def ruins(self) -> int:
        return self.map_info["ruins"]

    @property
    def neighbor_ids(self) -> set[int]:
        return self.board.map.links[self.id]

    @property
    def river_neighbor_ids(self) -> set[int]:
        return self.board.map.river.get(self.id, set())

    def add_warriors(self, faction: FactionId, amount: int) -> None:
        self.warriors[faction] = self.warriors.get(faction, 0) + amount

    def remove_warriors(self, faction: FactionId, amount: int) -> int:
        current = self.warriors.get(faction, 0)
        removed = min(current, amount)
        self.warriors[faction] = current - removed
        return removed

    def add_building(self, faction: FactionId, building: str, amount: int = 1) -> None:
        slot = self.buildings.setdefault(faction, {})
        slot[building] = slot.get(building, 0) + amount

    def free_spots(self) -> int:
        return self.spots - sum(sum(b.values()) for b in self.buildings.values())


@dataclass
class ForestState:
    id: str
    board: BoardState
    warriors: dict[FactionId, int] = field(default_factory=dict)

    @property
    def adjacent_clearing_ids(self) -> set[int]:
        return self.board.map.forest_links[self.id]

    def add_warriors(self, faction: FactionId, amount: int) -> None:
        self.warriors[faction] = self.warriors.get(faction, 0) + amount

    def remove_warriors(self, faction: FactionId, amount: int) -> int:
        current = self.warriors.get(faction, 0)
        removed = min(current, amount)
        self.warriors[faction] = current - removed
        return removed


class BoardState:
    def __init__(self, root_map: Map) -> None:
        self.map = root_map
        self.clearings = [
            ClearingState(id=cid, board=self) for cid in root_map.clearings
        ]
        self.clearings_by_id = {c.id: c for c in self.clearings}

        self.forests = [
            ForestState(id=fid, board=self) for fid in root_map.forest_links
        ]
        self.forests_by_id = {f.id: f for f in self.forests}


class Game:
    def __init__(
        self,
        players: list[Player],
        chosen_map: Map,
        chosen_deck: Deck,
        use_hirelings: bool = False,
        use_landmarks: bool = False,
        use_bots: bool = False,
    ) -> None:
        self.players = sorted(players, key=lambda p: p.seat)
        self.chosen_map = chosen_map
        self.chosen_deck = chosen_deck
        self.use_hirelings = use_hirelings
        self.use_landmarks = use_landmarks
        self.use_bots = use_bots

        self.board_state = BoardState(chosen_map)

    def set_up(self) -> None:
        for player in self.players:
            if player.faction.id == "cats":
                pass


def load_all_faction_data(data: dict) -> list[Faction]:
    return [Faction.from_dict(f) for f in data["factions"]]


def find_faction_by_name(name: str) -> Faction:
    faction = next((f for f in _factions if f.is_faction_matching(name)), None)
    if faction is None:
        raise ValueError(f"Unbekannte Fraktion: {name!r}")
    return faction


_factions = load_all_faction_data(FACTIONS)


f1 = find_faction_by_name("Cats")  # User input
f2 = find_faction_by_name("Birds")  # User input
p1 = Player("Marco", f1, 1)  # User input
p2 = Player("Mareike", f2, 2)  # User input
m = MAPS["autumn"]  # User input
deck = Deck("Base")  # User input
g = Game([p1, p2], m, deck)
g.set_up()
print(g.boardstate.clearings_by_id[1].river_neighbor_ids)
if __name__ == "__main__":
    configure_logging(logging.DEBUG)
    factions = Faction.all_from_file()
    f1 = Faction.find_by_name("Cats", factions)  # User input
    f2 = Faction.find_by_name("Birds", factions)  # User input
    p1 = Player("Marco", f1, 1)  # User input
    p2 = Player("Mareike", f2, 2)  # User input
    g = Game([p1, p2], MAPS["autumn"], Deck("Base"))
    g.set_up()
