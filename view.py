from dataclasses import dataclass
from typing import cast

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap, QStandardItemModel
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from constants import FactionId
from model import Faction


@dataclass
class PlayerRow:
    widget: QWidget
    thumb: QLabel
    name: QLineEdit
    faction: QComboBox


class SetUpWindow(QMainWindow):
    faction_selected = Signal(int, str)

    def __init__(self, nr_of_factions: int) -> None:
        super().__init__()

        self.setWindowTitle("Root Set-up")
        self.setFixedSize(QSize(500, 550))

        layout = QVBoxLayout()

        title = QLabel("Root")
        layout.addWidget(title)
        font = title.font()
        font.setPointSize(25)
        title.setFont(font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        prompt = QLabel("Wie viele Spieler?")
        layout.addWidget(prompt)
        font = prompt.font()
        font.setPointSize(15)
        prompt.setFont(font)
        prompt.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        self.enter_box = QSpinBox()
        layout.addWidget(self.enter_box)
        font = self.enter_box.font()
        font.setPointSize(15)
        self.enter_box.setFont(font)
        self.enter_box.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.enter_box.setRange(1, nr_of_factions)

        self.players_widget = QWidget()
        self.players_layout = QVBoxLayout(self.players_widget)
        layout.addWidget(self.players_widget)
        layout.addStretch(1)

        self.start_button = QPushButton("Start!")
        layout.addWidget(self.start_button)

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)
        self._rows: list[PlayerRow] = []

    def set_player_count(self, count: int, faction_list: list[Faction]) -> None:
        while len(self._rows) < count:
            self.add_player_row(len(self._rows), faction_list)
        while len(self._rows) > count:
            self.remove_last_player_row()

    def add_player_row(self, index: int, faction_list: list[Faction]) -> None:
        widget = QWidget()
        row_layout = QHBoxLayout(widget)

        thumb = QLabel()
        thumb.setFixedSize(60, 60)

        name = QLineEdit()
        name.setPlaceholderText(f"Spieler {index + 1} – Name")

        faction = QComboBox()
        faction.addItem("", None)
        for fac in faction_list:
            faction.addItem(fac.name_deu, fac.id)
        faction.currentIndexChanged.connect(lambda _, i=index: self._on_combo_changed(i))

        row_layout.addWidget(thumb)
        row_layout.addWidget(name)
        row_layout.addWidget(faction)

        self.players_layout.addWidget(widget)
        self._rows.append(PlayerRow(widget, thumb, name, faction))

    def set_selection(self, index: int, faction: FactionId | None) -> None:
        """Zeigt die Fraktion in der Zeile an, ohne ein Signal zu senden."""
        combo = self._rows[index].faction
        combo.blockSignals(True)
        combo.setCurrentIndex(0 if faction is None else combo.findData(faction))
        combo.blockSignals(False)

    def set_locked(self, index: int, locked: set[FactionId]) -> None:
        """Sperrt die angegebenen Fraktionen in der Auswahl der Zeile (der leere Eintrag nie)."""
        combo = self._rows[index].faction
        model = cast(QStandardItemModel, combo.model())
        for i in range(combo.count()):
            model.item(i).setEnabled(combo.itemData(i) not in locked)

    def set_thumb(self, index: int, path: str) -> None:
        """Zeigt das Bild unter ``path`` in der Zeile an (leer, falls nicht ladbar)."""
        thumb = self._rows[index].thumb
        pixmap = QPixmap(path)
        if pixmap.isNull():
            thumb.clear()
            return
        thumb.setPixmap(
            pixmap.scaled(
                60,
                60,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def clear_thumb(self, index: int) -> None:
        self._rows[index].thumb.clear()

    def remove_last_player_row(self) -> None:
        row = self._rows.pop()
        self.players_layout.removeWidget(row.widget)
        row.widget.hide()
        row.widget.deleteLater()

    def _on_combo_changed(self, index: int) -> None:
        data = self._rows[index].faction.currentData()
        self.faction_selected.emit(index, "" if data is None else str(data))
