class Map:
    def __init__(self, name:str) -> None:
        self.name = name

class Deck:
    def __init__(self, name:str) -> None:
        self.name = name

class Faction:
    def __init__(self, name:str) -> None:
        self.name = name

class Player:
    def __init__(self, name:str, faction:Faction, seat:int) -> None:
        self.name = name
        self.faction = faction
        self.seat = seat

class Game:
    def __init__(self,
                 players:list[Player],
                 chosen_map:Map,
                 chosen_deck:Deck,
                 use_hirelings:bool = False,
                 use_landmarks:bool = False,
                 use_bots:bool = False) -> None:
        self.players = players
        self.chosen_map = chosen_map
        self.chosen_deck = chosen_deck
        self.use_hirelings = use_hirelings
        self.use_landmarks = use_landmarks
        self.use_bots = use_bots