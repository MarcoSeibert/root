from constants import FactionId
from model import Faction
from view import SetUpWindow


class SetUpController:
    def __init__(self, factions: list[Faction]) -> None:
        self.factions = factions
        self.factions_by_id = {f.id: f for f in factions}
        self.view = SetUpWindow(len(self.factions))
        self.view.enter_box.valueChanged.connect(self.on_count_input)
        self.view.faction_selected.connect(self.on_faction_selected)

    def on_count_input(self, count: int) -> None:
        self.view.set_player_count(count, self.factions)

    def on_faction_selected(self, row: int, faction_id: str) -> None:
        if not faction_id:
            self.view.clear_thumb(row)
            return
        faction = self.factions_by_id[FactionId(faction_id)]
        self.view.set_thumb(row, faction.thumb_path)

    def start(self) -> None:
        self.on_count_input(self.view.enter_box.value())
        self.view.show()
