from dataclasses import dataclass

from constants import BuildingId, TokenId
from model import Player


@dataclass(frozen=True)
class Move:
    player: Player
    start: int
    goal: int
    count: int


@dataclass(frozen=True)
class Battle:
    player: Player
    clearing: int
    defender: Player


@dataclass(frozen=True)
class Recruit:
    player: Player
    clearing: int
    count: int


@dataclass(frozen=True)
class Build:
    player: Player
    clearing: int
    building: BuildingId


@dataclass(frozen=True)
class PlaceToken:
    player: Player
    clearing: int
    token: TokenId


@dataclass(frozen=True)
class Craft:
    player: Player
    card: str


@dataclass(frozen=True)
class DrawCard:
    player: Player


@dataclass(frozen=True)
class DiscardCard:
    player: Player
    card: str


@dataclass(frozen=True)
class RemoveFromBoard:
    player: Player
    clearing: int
    thing: BuildingId | TokenId | int  # Building/Token/Warriors
