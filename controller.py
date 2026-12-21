from PySide6.QtCore import Qt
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
        name = combo.currentText()
        if not name:
            thumb.clear()
        else:
            try:
                fac = Faction.find_by_name(combo.currentText(), self.factions)
            except ValueError:
                return
            if fac.thumb_path:
                pixmap = QPixmap(fac.thumb_path).scaled(
                    60,
                    60,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                thumb.setPixmap(pixmap)
        self._update_faction_availability()

    def start(self) -> None:
        self.on_count_input(self.view.enter_box.value())
        self.view.show()

    def _update_faction_availability(self) -> None:
        taken = {r.faction.currentText() for r in self.view.rows() if r.faction.currentText()}
        for r in self.view.rows():
            own = r.faction.currentText()
            for item in r.items:
                text = item.text()
                available = (not text) or text == own or text not in taken
                item.setEnabled(available)
