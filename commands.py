from dataclasses import dataclass

from constants import BuildingId, FactionId, TokenId


@dataclass(frozen=True)
class Move:
    player: FactionId
    start: int
    goal: int
    count: int


@dataclass(frozen=True)
class Battle:
    player: FactionId
    clearing: int
    defender: FactionId


@dataclass(frozen=True)
class Recruit:
    player: FactionId
    clearing: int
    count: int


@dataclass(frozen=True)
class Build:
    player: FactionId
    clearing: int
    building: BuildingId


@dataclass(frozen=True)
class PlaceToken:
    player: FactionId
    clearing: int
    token: TokenId


@dataclass(frozen=True)
class Craft:
    player: FactionId
    card: str


@dataclass(frozen=True)
class DrawCard:
    player: FactionId


@dataclass(frozen=True)
class DiscardCard:
    player: FactionId
    card: str


@dataclass(frozen=True)
class RemoveWarriorFromBoard:
    player: FactionId
    clearing: int
    amount: int


@dataclass(frozen=True)
class RemoveBuildingFromBoard:
    player: FactionId
    clearing: int
    thing: BuildingId


@dataclass(frozen=True)
class RemoveTokenFromBoard:
    player: FactionId
    clearing: int
    thing: TokenId
