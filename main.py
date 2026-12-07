from __future__ import annotations

import enum
import json
import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass, field

from Constants import GAME_SETUP
from Maps import MAPS, Map


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stdout,
    )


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
    logger = logging.getLogger("game")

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
        setup_logger = logging.getLogger(GAME_SETUP)
        set_ups: dict[FactionId, Callable[[Player], None]] = {
            FactionId.CATS: self._set_up_cats,
            FactionId.BIRDS: self._set_up_birds,
        }
        for player in self.players:
            setup_logger.info(
                "Setting up player %s as %s", player.name, player.faction.name_eng
            )
            set_ups[player.faction.id](player)

    @staticmethod
    def _ask_int(prompt: str, valid: set[int]) -> int:
        while True:
            raw = input(f"{prompt} {sorted(valid)}: ").strip()
            try:
                value = int(raw)
            except ValueError:
                print(f"Choose a number from: {sorted(valid)}")
                continue
            if value in valid:
                return value
            print(f"{value} is not valid.")

    def _is_connected_trio(self, ids: list[int]) -> bool:
        by_id = self.board_state.clearings_by_id
        for cid in ids:
            others = set(ids) - {cid}
            if not by_id[cid].neighbor_ids & others:
                return False
        return True

    def _ask_homelands(self) -> list[int]:
        all_ids = set(self.board_state.clearings_by_id)
        while True:
            chosen: list[int] = []
            for i in (1, 2, 3):
                options = all_ids - set(chosen)
                cid = self._ask_int(f"Homeland {i}:", set(options))
                chosen.append(cid)
            if self._is_connected_trio(chosen):
                return chosen
            print("Invalid: each homeland must be adjacent to one other.")

    def _set_up_cats(self, player: Player) -> None:
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        logger.debug("Setting up cats")
        player.set_start_supply()
        board = self.board_state

        homelands = self._ask_homelands()
        logger.debug("Homelands chosen: %s", homelands)

        for clearing in board.clearings:
            amount = 2 if clearing.id in homelands else 1
            clearing.add_warriors(player.faction.id, amount)
            player.warriors -= amount
        logger.debug("Troops deployed, %d warriors left in supply", player.warriors)

        keep_id = self._ask_int("Keep-Clearing:", set(homelands))
        keep = board.clearings_by_id[keep_id]
        player.tokens["keep"] -= 1
        keep.tokens.setdefault(player.faction.id, {})["keep"] = 1
        logger.debug("Keep on clearing %s", keep_id)

        used: set[int] = set()
        for building in ("sawmill", "workshop", "recruiter"):
            options = set(homelands) - used
            cid = self._ask_int(f"Where to build: {building}?", options)
            target = board.clearings_by_id[cid]
            if target.free_spots() < 1:
                raise ValueError(f"Clearing {cid} has no free spots.")
            target.add_building(player.faction.id, building)
            player.buildings[building] -= 1
            used.add(cid)
            logger.debug("%s built on clearing %s", building, cid)

        logger.info(
            "Setup done: %d warriors, %s buildings, %s token in supply",
            player.warriors,
            player.buildings,
            player.tokens,
        )

    def _set_up_birds(self, player: Player) -> None:
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        logger.debug("Setting up birds")

        x = self.board_state
        print(x.map.name)  # just for code smells


if __name__ == "__main__":
    configure_logging(logging.DEBUG)
    factions = Faction.all_from_file()
    f1 = Faction.find_by_name("Cats", factions)  # User input
    f2 = Faction.find_by_name("Birds", factions)  # User input
    p1 = Player("Marco", f1, 1)  # User input
    p2 = Player("Mareike", f2, 2)  # User input
    g = Game([p1, p2], MAPS["autumn"], Deck("Base"))
    g.set_up()
