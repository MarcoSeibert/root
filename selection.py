from collections.abc import Sequence

from constants import FactionId


class FactionSelection:
    def __init__(self, available: Sequence[FactionId]) -> None:
        self._available = list(available)
        self._chosen: list[FactionId | None] = []

    @property
    def count(self) -> int:
        return len(self._chosen)

    def resize(self, count: int) -> None:
        del self._chosen[count:]
        self._chosen += [None] * (count - len(self._chosen))

    def chosen(self, row: int) -> FactionId | None:
        return self._chosen[row]

    def locked_for(self, row: int) -> set[FactionId]:
        return {f for i, f in enumerate(self._chosen) if f is not None and i != row}

    def choose(self, row: int, faction: FactionId | None) -> bool:
        if faction is not None and faction in self.locked_for(row):
            return False
        self._chosen[row] = faction
        return True

    def first_free(self) -> FactionId | None:
        taken = set(self._chosen)
        return next((f for f in self._available if f not in taken), None)

    def is_complete(self) -> bool:
        return bool(self._chosen) and all(f is not None for f in self._chosen)
