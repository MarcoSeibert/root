from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import json
from pathlib import Path

from constants import ANY_COLOR, AnyColor, SuitId
from model import Card

DECKS_DIR = Path(__file__).with_name("decks")

SHARED_DECK_FILES: list[str] = ["base.json"]


def cost_symbol(symbol: str) -> SuitId | AnyColor:
    """Übersetzt ein Kosten-Symbol aus einer Deck-Datei.

    Args:
        symbol: Symbol aus crafting_cost, z.B. "fuchs" oder "any".

    Returns:
        Passende Farbe oder ANY_COLOR bei "any".

    Raises:
        ValueError: Wenn das Symbol weder eine Farbe noch "any" ist.
    """
    if symbol == "any":
        return ANY_COLOR
    return SuitId(symbol)


def card_from_entry(entry: dict) -> Card:
    """Erzeugt aus einem JSON-Eintrag eine einzelne Karte.

    Args:
        entry: Ein Eintrag aus shared_deck mit name, suit, count, crafting_cost und effect.

    Returns:
        Karte mit aufgelöster Farbe, Kosten und Effekt.
    """
    costs = entry["crafting_cost"] or ()
    return Card(
        name=entry["name"],
        suit=SuitId(entry["suit"]),
        crafting_cost=tuple(cost_symbol(symbol) for symbol in costs),
        effect=dict(entry["effect"]),
    )


def cards_from_entry(entry: dict) -> list[Card]:
    """Expandiert einen JSON-Eintrag zu so vielen Karten, wie count angibt.

    Jede Kopie ist ein eigenes Card-Objekt.
    """
    return [card_from_entry(entry) for _ in range(entry["count"])]


def load_cards(data: dict) -> list[Card]:
    """Erzeugt aus geladenen JSON-Daten die komplette Kartenliste eines Kartenspiels."""
    return [card for entry in data["shared_deck"] for card in cards_from_entry(entry)]


def load_deck_file(path: str | Path) -> tuple[str, list[Card]]:
    """Liest eine Deck-Datei ein und gibt ihren Namen samt Karten zurück.

    Raises:
        KeyError: Falls die Datei keinen Namen hat.
        ValueError: Falls eine Farbe oder ein Kosten-Symbol unbekannt ist.
    """
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    return data["name"], load_cards(data)


DECKS: dict[str, list[Card]] = dict(
    load_deck_file(DECKS_DIR / file_name) for file_name in SHARED_DECK_FILES
)
