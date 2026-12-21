from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QComboBox, QLabel

from model import Faction
from view import SetUpWindow


class SetUpController:
    def __init__(self, factions: list[Faction]) -> None:
        self.factions = factions
        self.view = SetUpWindow(len(self.factions))
        self.view.enter_box.valueChanged.connect(self.on_count_input)
        self.view.faction_selected.connect(self.on_faction_selected)

    def on_count_input(self, count: int) -> None:
        self.view.clear_player_rows()
        for i in range(count):
            self.view.add_player_row(i, self.factions)

    def on_faction_selected(self, thumb: QLabel, combo: QComboBox) -> None:
        fac = Faction.find_by_name(combo.currentText(), self.factions)
        if fac is not None and fac.thumb_path:
            thumb.setPixmap(QPixmap(fac.thumb_path).scaled(60, 60))

    def start(self) -> None:
        self.view.add_player_row(0, self.factions)
        self.view.show()
