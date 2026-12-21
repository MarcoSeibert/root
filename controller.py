from model import Faction
from view import SetUpWindow


class SetUpController:
    def __init__(self, factions: list[Faction]) -> None:
        self.factions = factions
        self.view = SetUpWindow()

        self.view.enter_box.textChanged.connect(self.on_count_input)

    def on_count_input(self) -> None:
        count = self.view.get_player_count()
        if count is None:
            return
        count = min(count, len(self.factions))
        self.view.clear_player_rows()
        for i in range(count):
            self.view.add_player_row(i, self.factions)

    def start(self) -> None:
        self.view.show()
