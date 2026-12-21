from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from model import Faction


class SetUpWindow(QMainWindow):
    player_count = Signal(int)

    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("Root Set-up")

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

        self.enter_box = QLineEdit()
        layout.addWidget(self.enter_box)
        font = self.enter_box.font()
        font.setPointSize(15)
        self.enter_box.setFont(font)
        self.enter_box.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.enter_box.setMaxLength(1)

        self.players_widget = QWidget()
        self.players_layout = QVBoxLayout(self.players_widget)
        layout.addWidget(self.players_widget)

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

    def get_player_count(self) -> int | None:
        text = self.enter_box.text().strip()
        if text.isdigit():
            return int(text)
        return None

    def add_player_row(self, index: int, faction_list: list[Faction]) -> None:
        row = QWidget()
        row_layout = QHBoxLayout()
        name = QLineEdit()
        name.setPlaceholderText(f"Spieler {index + 1} – Name")
        faction = QComboBox()
        for fac in faction_list:
            faction.addItem(fac.name_deu)
        row_layout.addWidget(name)
        row_layout.addWidget(faction)
        self.players_layout.addWidget(row)

    def clear_player_rows(self) -> None:
        while (item := self.players_layout.takeAt(0)) is not None:
            if (w := item.widget()) is not None:
                w.deleteLater()
