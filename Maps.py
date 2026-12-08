from dataclasses import dataclass

from typing import Literal

Gemeinschaft = Literal["Fuchs", "Maus", "Hase", "Frosch"]


@dataclass(frozen=True)
class ClearingInfo:
    suit: Gemeinschaft
    spots: int
    ruins: int


@dataclass
class Map:
    name: str
    links: dict[int, set[int]]
    river: dict[int, set[int]]
    clearings: dict[int, ClearingInfo]
    forest_links: dict[str, set[int]]
    edge_clearings: set[int]


autumn_map = Map(
    name="autumn",
    links={
        1: {5, 9, 10},
        2: {5, 6, 10},
        3: {6, 7, 11},
        4: {8, 9, 12},
        5: {1, 2},
        6: {2, 3, 11},
        7: {3, 8, 12},
        8: {4, 7},
        9: {1, 4, 12},
        10: {1, 2, 12},
        11: {3, 6, 12},
        12: {4, 7, 9, 10, 11},
    },
    river={4: {7}, 5: {10}, 7: {4, 11}, 10: {5, 11}, 11: {7, 10}},
    clearings={
        1: ClearingInfo("fox", spots=1, ruins=0),
        2: ClearingInfo("mouse", spots=2, ruins=0),
        3: ClearingInfo("rabbit", spots=1, ruins=0),
        4: ClearingInfo("rabbit", spots=1, ruins=0),
        5: ClearingInfo("rabbit", spots=2, ruins=0),
        6: ClearingInfo("fox", spots=2, ruins=1),
        7: ClearingInfo("mouse", spots=2, ruins=0),
        8: ClearingInfo("fox", spots=2, ruins=0),
        9: ClearingInfo("mouse", spots=2, ruins=0),
        10: ClearingInfo("rabbit", spots=2, ruins=1),
        11: ClearingInfo("mouse", spots=3, ruins=1),
        12: ClearingInfo("fox", spots=2, ruins=1),
    },
    forest_links={
        "A": {1, 2, 5, 10},
        "B": {1, 9, 10, 12},
        "C": {2, 6, 10, 11, 12},
        "D": {3, 6, 11},
        "E": {3, 7, 11, 12},
        "F": {4, 7, 8, 12},
        "G": {4, 9, 12},
    },
    edge_clearings={1, 2, 3, 4, 5, 6, 7, 8, 9},
)

available_maps = [autumn_map]

MAPS = {board.name: board for board in available_maps}
