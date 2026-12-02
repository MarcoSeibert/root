import json
from dataclasses import dataclass, field

from Maps import MAPS, Map

with open("Factions.json") as file:
    FACTIONS = json.load(file)


class Deck:
    def __init__(self, name: str) -> None:
        self.name = name


@dataclass
class Faction:
    id: str
    name_deu: str = ""
    name_eng: str = ""
    number_of_warriors: int = 0
    buildings: dict = field(default_factory=dict)
    tokens: dict = field(default_factory=dict)
    other_pieces: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "Faction":
        return cls(
            id=d["id"],
            name_deu=d.get("name_deu", ""),
            name_eng=d.get("name_eng", ""),
            number_of_warriors=d.get("number_of_warriors", 0),
            buildings=d.get("buildings") or {},
            tokens=d.get("tokens") or {},
            other_pieces=d.get("other_pieces") or {},
        )

    def is_faction_matching(self, name: str) -> bool:
        n = name.lower()
        return bool(n) and any(
            n == s.lower() for s in (self.id, self.name_deu, self.name_eng)
        )


class Player:
    def __init__(self, name: str, faction: Faction, seat: int) -> None:
        self.name = name
        self.faction = faction
        self.seat = seat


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
        self.players = players
        self.chosen_map = chosen_map
        self.chosen_deck = chosen_deck
        self.use_hirelings = use_hirelings
        self.use_landmarks = use_landmarks
        self.use_bots = use_bots


def load_all_faction_data(data: dict) -> list[Faction]:
    return [Faction.from_dict(f) for f in data["factions"]]


def find_faction_by_name(name: str) -> Faction:
    faction = next((f for f in _factions if f.is_faction_matching(name)), None)
    if faction is None:
        raise ValueError(f"Unbekannte Fraktion: {name!r}")
    return faction


_factions = load_all_faction_data(FACTIONS)


f1 = find_faction_by_name("Cats")
f2 = find_faction_by_name("Birds")
p1 = Player("Marco", f1, 1)
p2 = Player("Mareike", f2, 2)
m = MAPS["autumn"]
deck = Deck("Base")
g = Game([p1, p2], m, deck)
