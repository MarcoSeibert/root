from dataclasses import dataclass

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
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

from model import Faction


@dataclass
class PlayerRow:
    thumb: QLabel
    name: QLineEdit
    faction: QComboBox
    items: list[QStandardItem]


class SetUpWindow(QMainWindow):
    faction_selected = Signal(QLabel, QComboBox)

    def __init__(self, nr_of_factions: int) -> None:
        super().__init__()
        self._rows: list[PlayerRow] = []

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

    def add_player_row(self, index: int, faction_list: list[Faction]) -> None:
        row = QWidget()
        row_layout = QHBoxLayout(row)

        thumb = QLabel()

        name = QLineEdit()
        thumb.setFixedSize(60, 60)
        name.setPlaceholderText(f"Spieler {index + 1} – Name")

        faction = QComboBox()
        faction.currentIndexChanged.connect(
            lambda _, t=thumb, c=faction: self.faction_selected.emit(t, c)
        )
        model = QStandardItemModel()
        items = [QStandardItem("")]
        items += [QStandardItem(fac.name_deu) for fac in faction_list]
        for item in items:
            model.appendRow(item)
        faction.setModel(model)

        row_layout.addWidget(thumb)
        row_layout.addWidget(name)
        row_layout.addWidget(faction)

        self.players_layout.addWidget(row)
        self._rows.append(PlayerRow(thumb, name, faction, items))

    def rows(self) -> list[PlayerRow]:
        return list(self._rows)

    def clear_player_rows(self) -> None:
        while (item := self.players_layout.takeAt(0)) is not None:
            if (w := item.widget()) is not None:
                w.deleteLater()
        self._rows.clear()
