from constants import FactionId
from model import Faction
from selection import FactionSelection
from view import SetUpWindow


class SetUpController:
    def __init__(self, factions: list[Faction]) -> None:
        self.factions = factions
        self.factions_by_id = {f.id: f for f in factions}
        self.selection = FactionSelection([f.id for f in factions])
        self.view = SetUpWindow(len(self.factions))
        self.view.enter_box.valueChanged.connect(self.on_count_input)
        self.view.faction_selected.connect(self.on_faction_selected)

    def on_count_input(self, count: int) -> None:
        old_count = self.selection.count
        self.selection.resize(count)
        self.view.set_player_count(count, self.factions)

        for row in range(old_count, count):
            self.selection.choose(row, self.selection.first_free())
            self.view.set_selection(row, self.selection.chosen(row))
            self._show_thumb(row)
        self._refresh_locks()

    def on_faction_selected(self, row: int, faction_id: str) -> None:
        faction = FactionId(faction_id) if faction_id else None
        if not self.selection.choose(row, faction):
            self.view.set_selection(row, self.selection.chosen(row))  # zurücksetzen
            return
        self._show_thumb(row)
        self._refresh_locks()

    def start(self) -> None:
        self.on_count_input(self.view.enter_box.value())
        self.view.show()

    def _show_thumb(self, row: int) -> None:
        faction_id = self.selection.chosen(row)
        if faction_id is None:
            self.view.clear_thumb(row)
        else:
            self.view.set_thumb(row, self.factions_by_id[faction_id].thumb_path)

    def _refresh_locks(self) -> None:
        for row in range(self.selection.count):
            self.view.set_locked(row, self.selection.locked_for(row))
