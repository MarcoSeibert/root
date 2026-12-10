import logging
from collections import Counter

import pytest

import main
from constants import ANY_COLOR, ITEM_SUPPLY, FactionId, ItemId, SuitId
from decks import DECKS, card_from_entry, cards_from_entry
from factions.alliance import Alliance
from factions.birds import Birds
from factions.cats import Cats
from factions.vagabond import Vagabond
from game import Game
from maps import MAPS
from model import Card, ClearingState, Deck, Faction, Player, take_from

main.configure_logging(logging.WARNING)  # Tests sollen still bleiben


def silent(_: str) -> None:
    """Verwirft Hinweise an die Spieler, damit die Tests still bleiben."""


class FakeAsk:
    """Injizierte Eingabe: spielt Antworten aus einer Liste ab."""

    def __init__(self, answers: list[str]) -> None:
        self.it = iter(answers)
        self.prompts: list[str] = []

    def __call__(self, prompt: str = "") -> str:
        self.prompts.append(prompt)
        try:
            return next(self.it)
        except StopIteration:
            raise AssertionError(f"Unerwartete Eingabe-Anfrage: {prompt!r}") from None


BIRDS_AFTER_CATS = ["8", "1"]  # Eyrie-Heimat 8 (erfüllt 3 Mindestabstand), Leader builder


def make_game(answers: list[str], cats_seat: int = 1, birds_seat: int = 2):
    factions = Faction.all_from_file()
    cats = Player("Marco", Faction.find_by_name("Cats", factions), cats_seat)
    birds = Player("Mareike", Faction.find_by_name("Birds", factions), birds_seat)
    game = Game([cats, birds], MAPS["autumn"], Deck("Base"), ask=FakeAsk(answers), say=silent)
    game.set_up()
    return game, cats, birds


def make_empty_game(answers: list[str]):
    factions = Faction.all_from_file()
    cats = Player("Marco", Faction.find_by_name("Cats", factions), 1)
    birds = Player("Mareike", Faction.find_by_name("Birds", factions), 2)
    cats.set_start_supply()
    birds.set_start_supply()
    return Game([cats, birds], MAPS["autumn"], Deck("Base"), ask=FakeAsk(answers), say=silent)


def make_solo_game(answers: list[str], faction_name: str):
    factions = Faction.all_from_file()
    player = Player("Solo", Faction.find_by_name(faction_name, factions), 1)
    game = Game([player], MAPS["autumn"], Deck("Base"), ask=FakeAsk(answers), say=silent)
    game.set_up()
    return game, player


def cats_logic(game) -> Cats:
    """Echte Cats-Logik des Spiels; der isinstance-Check engt den Typ für die IDE ein."""
    logic = game.faction_logic[FactionId.CATS]
    assert isinstance(logic, Cats)
    return logic


def birds_logic(game) -> Birds:
    """Echte Birds-Logik des Spiels; der isinstance-Check engt den Typ für die IDE ein."""
    logic = game.faction_logic[FactionId.BIRDS]
    assert isinstance(logic, Birds)
    return logic


def alliance_logic(game) -> Alliance:
    """Echte Alliance-Logik des Spiels; der isinstance-Check engt den Typ für die IDE ein."""
    logic = game.faction_logic[FactionId.ALLIANCE]
    assert isinstance(logic, Alliance)
    return logic


def vagabond_logic(game) -> Vagabond:
    """Echte Vagabond-Logik des Spiels; der isinstance-Check engt den Typ für die IDE ein."""
    logic = game.faction_logic[FactionId.VAGABOND]
    assert isinstance(logic, Vagabond)
    return logic


def test_cats_setup_supply() -> None:
    _, cats, _ = make_game(["1", "5", "10", "1", "5", "10", "1"] + BIRDS_AFTER_CATS)
    assert cats.warriors == 10
    assert cats.buildings == {"Sägemühle": 5, "Werkstatt": 5, "Rekrutierer": 5}
    assert cats.tokens == {"Holz": 8, "Festung": 0}


def test_cats_setup_board() -> None:
    game, _, _ = make_game(["1", "5", "10", "1", "5", "10", "1"] + BIRDS_AFTER_CATS)
    by_id = game.board_state.clearings_by_id

    for cid in (1, 5, 10):
        assert by_id[cid].warriors[FactionId.CATS] == 2
    assert by_id[7].warriors[FactionId.CATS] == 1
    total = sum(c.warriors.get(FactionId.CATS, 0) for c in game.board_state.clearings)
    assert total == 15

    assert by_id[1].tokens[FactionId.CATS] == {"Festung": 1}
    assert by_id[5].buildings[FactionId.CATS] == {"Sägemühle": 1}
    assert by_id[10].buildings[FactionId.CATS] == {"Werkstatt": 1}
    assert by_id[1].buildings[FactionId.CATS] == {"Rekrutierer": 1}
    assert by_id[1].free_spots() == 0


def test_birds_setup_after_cats() -> None:
    game, _, birds = make_game(["1", "5", "10", "1", "5", "10", "1", "8", "1"])
    logic = birds_logic(game)
    assert birds.warriors == 14
    assert birds.buildings == {"Nest": 6}
    assert logic.leader == "Handwerker"
    assert logic.vizier_columns == ["rekrutieren", "bewegen"]
    by_id = game.board_state.clearings_by_id
    assert by_id[8].warriors[FactionId.BIRDS] == 6
    assert by_id[8].buildings[FactionId.BIRDS] == {"Nest": 1}
    for e in game.homelands[FactionId.CATS]:
        assert game.board_state.distances_from(e)[8] >= 3


def test_birds_setup_before_cats_rejects_overlap() -> None:
    game, _, _ = make_game(
        ["8", "2", "8", "1", "5", "10", "1", "5", "10", "1"],
        cats_seat=2,
        birds_seat=1,
    )
    assert game.homelands[FactionId.BIRDS] == {8}
    assert game.homelands[FactionId.CATS] == {1, 5, 10}
    assert birds_logic(game).leader == "Charismatiker"


def test_alliance_setup_places_nothing() -> None:
    # Leere Antwortliste: Würde die Allianz etwas fragen, schlüge FakeAsk fehl.
    game, alliance = make_solo_game([], "Alliance")
    assert alliance.warriors == 10
    assert alliance.buildings == {"Fuchsstützpunkt": 1, "Hasenstützpunkt": 1, "Mausstützpunkt": 1}
    assert alliance.tokens == {"Sympathie": 10}
    for clearing in game.board_state.clearings:
        assert not clearing.warriors
        assert not clearing.buildings
        assert not clearing.tokens
    assert game.homelands == {}


def test_vagabond_setup_places_pawn_in_forest() -> None:
    game, vagabond = make_solo_game(["2", "3"], "Vagabund")
    logic = vagabond_logic(game)
    assert logic.character == "Arbiter"
    assert logic.items == ["stiefel", "fackel", "schwert", "schwert"]
    assert vagabond.warriors == 0
    assert vagabond.buildings == {}
    assert vagabond.tokens == {}
    by_id = game.board_state.forests_by_id
    assert by_id["C"].pawns == {FactionId.VAGABOND}
    assert by_id["C"].warriors == {}
    assert all(not f.warriors for f in game.board_state.forests)
    for clearing in game.board_state.clearings:
        assert not clearing.warriors
    assert game.homelands == {}


def test_fake_ask_raises_when_answers_run_out() -> None:
    ask = FakeAsk([])
    with pytest.raises(AssertionError, match="Unerwartete Eingabe-Anfrage"):
        ask("Frage")


def test_ask_int_rejects_invalid_input() -> None:
    game = make_empty_game(["abc", "99", "5"])
    messages: list[str] = []
    game.say = messages.append
    assert game.ask_int("Test", {1, 5, 9}) == 5
    assert messages == ["Wähle eine Nummer aus: [1, 5, 9]", "99 ist nicht gültig."]


def test_ask_int_empty_options_raises() -> None:
    game = make_empty_game([])
    with pytest.raises(ValueError):
        game.ask_int("Test", set())


def test_homeland_options_limited_to_neighbors() -> None:
    ask = FakeAsk(["1", "4", "8", "1", "5", "10"])
    game = make_empty_game([])
    game.ask = ask
    assert cats_logic(game).ask_homelands(game) == [1, 5, 10]

    prompts = ask.prompts
    # Lichtung 1: alle Lichtungen mit freiem Bauplatz
    assert prompts[0].endswith(f"{list(range(1, 13))}: ")
    # Lichtung 2: nur Nachbarn von 1; "4", "8" und "1" werden abgelehnt
    assert prompts[1].endswith("[5, 9, 10]: ")
    assert len(prompts) == 6
    # Lichtung 3: Nachbarn von 1 oder 5, ohne bereits gewählte
    assert prompts[-1].endswith("[2, 9, 10]: ")


def fill_clearing(game, cid: int) -> None:
    """Belegt alle freien Bauplätze einer Lichtung."""
    clearing = game.board_state.clearings_by_id[cid]
    while clearing.free_spots() > 0:
        clearing.add_building(FactionId.LIZARDS, "Mausgarten", from_supply=False)


def test_homeland_options_exclude_dead_ends() -> None:
    # 3, 4 und 12 sind voll. Wer mit 8 oder 7 beginnt, fände keine dritte Lichtung mehr.
    ask = FakeAsk(["1", "5", "10"])
    game = make_empty_game([])
    game.ask = ask
    for cid in (3, 4, 12):
        fill_clearing(game, cid)

    assert cats_logic(game).ask_homelands(game) == [1, 5, 10]
    assert ask.prompts[0].endswith("[1, 2, 5, 6, 9, 10, 11]: ")


def test_no_possible_homelands_raises() -> None:
    game = make_empty_game([])
    for cid in game.board_state.clearings_by_id:
        fill_clearing(game, cid)
    logic = cats_logic(game)
    with pytest.raises(ValueError):
        logic.ask_homelands(game)


def test_ruins_block_building_slots() -> None:
    game, _, _ = make_game(["1", "5", "10", "1", "5", "10", "1", "8", "1"])
    by_id = game.board_state.clearings_by_id
    assert by_id[6].remaining_ruins == 1
    assert by_id[6].free_spots() == 1
    assert by_id[10].free_spots() == 0  # 2 Slots - 1 Ruine - 1 Werkstatt
    assert by_id[11].free_spots() == 2  # 3 Slots - 1 Ruine
    assert by_id[1].free_spots() == 0  # 1 Slot - Rekrutierer


def test_remove_ruin_frees_spot() -> None:
    game, _, _ = make_game(["1", "5", "10", "1", "5", "10", "1", "8", "1"])
    clearing = game.board_state.clearings_by_id[6]
    clearing.remove_ruin()
    assert clearing.remaining_ruins == 0
    assert clearing.free_spots() == 2  # Vagabund-Effekt: +1 Platz
    with pytest.raises(ValueError):
        clearing.remove_ruin()


# ---------- Herrschaft (get_ruler) ----------


def clearing_nr(game, cid: int = 3) -> ClearingState:
    """Liefert eine frische Lichtung aus einem leeren Spiel (ohne Aufbau)."""
    return game.board_state.clearings_by_id[cid]


def test_empty_clearing_has_no_ruler() -> None:
    game = make_empty_game([])
    assert clearing_nr(game).get_ruler() is None


def test_stale_zero_warriors_do_not_rule() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 2)
    clearing.remove_warriors(FactionId.CATS, 2)
    assert clearing.get_ruler() is None


def test_strongest_faction_rules() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 3)
    clearing.add_warriors(FactionId.BIRDS, 1)
    assert clearing.get_ruler() == FactionId.CATS


def test_buildings_count_for_ruling() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 4)
    clearing.add_warriors(FactionId.BIRDS, 2)
    clearing.add_building(FactionId.BIRDS, "Nest", 3)  # 2 Krieger + 3 Nester = 5 > 4
    assert clearing.get_ruler() == FactionId.BIRDS


def test_tokens_do_not_count_for_ruling() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.tokens[FactionId.CATS] = {"Holz": 5}
    clearing.add_warriors(FactionId.BIRDS, 1)
    assert clearing.get_ruler() == FactionId.BIRDS


def test_tie_without_tie_break_faction_rules_nobody() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 2)
    clearing.add_warriors(FactionId.LIZARDS, 2, from_supply=False)
    assert clearing.get_ruler() is None


def test_birds_win_ties() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 2)
    clearing.add_warriors(FactionId.BIRDS, 2)
    assert clearing.get_ruler() == FactionId.BIRDS


def test_lizard_garden_beats_more_pieces() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 10)
    clearing.add_building(FactionId.LIZARDS, "Mausgarten", from_supply=False)
    assert clearing.get_ruler() == FactionId.LIZARDS


def test_lizard_garden_beats_bird_tie_break() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.BIRDS, 10)
    clearing.add_building(FactionId.LIZARDS, "Mausgarten", from_supply=False)
    assert clearing.get_ruler() == FactionId.LIZARDS


# ---------- Plättchen (add_token / remove_token) ----------


def test_add_token_places_token() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_token(FactionId.CATS, "Holz")
    assert clearing.tokens[FactionId.CATS] == {"Holz": 1}
    clearing.add_token(FactionId.CATS, "Holz", 2)
    assert clearing.tokens[FactionId.CATS] == {"Holz": 3}
    clearing.add_token(FactionId.CATS, "Festung")
    assert clearing.tokens[FactionId.CATS] == {"Holz": 3, "Festung": 1}


def test_remove_token_returns_removed_amount() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_token(FactionId.CATS, "Holz", 2)
    assert clearing.remove_token(FactionId.CATS, "Holz") == 1
    assert clearing.remove_token(FactionId.CATS, "Holz", 5) == 1  # nur 1 da
    assert clearing.remove_token(FactionId.BIRDS, "Holz", 3) == 0  # gar nicht da


def test_tokens_do_not_block_building_spots() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game, 2)  # 2 Bauplätze
    clearing.add_token(FactionId.CATS, "Holz", 8)
    assert clearing.free_spots() == 2


# ---------- Rückgabe in den Vorrat (to_supply) ----------


def test_removed_warriors_return_to_supply() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    cats.warriors = 5
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 3)
    assert cats.warriors == 2
    assert clearing.remove_warriors(FactionId.CATS, 3) == 3
    assert cats.warriors == 5
    assert FactionId.CATS not in clearing.warriors  # kein 0-Eintrag


def test_removed_warriors_without_supply_stay_lost() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    cats.warriors = 5
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 3)
    assert clearing.remove_warriors(FactionId.CATS, 2, to_supply=False) == 2
    assert cats.warriors == 2  # nichts zurück
    assert clearing.warriors[FactionId.CATS] == 1


def test_removed_buildings_return_to_supply() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    cats.buildings = {"Sägemühle": 5}
    clearing = clearing_nr(game)
    clearing.add_building(FactionId.CATS, "Sägemühle", 2)
    assert cats.buildings == {"Sägemühle": 3}
    assert clearing.remove_building(FactionId.CATS, "Sägemühle") == 1
    assert cats.buildings == {"Sägemühle": 4}
    assert clearing.buildings[FactionId.CATS] == {"Sägemühle": 1}
    assert clearing.remove_building(FactionId.CATS, "Sägemühle", 5) == 1
    assert FactionId.CATS not in clearing.buildings  # leeres Fraktions-Dict weg


def test_removed_tokens_return_to_supply() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    cats.tokens = {"Holz": 2}
    clearing = clearing_nr(game)
    clearing.add_token(FactionId.CATS, "Holz", 2)
    assert cats.tokens == {"Holz": 0}
    assert clearing.remove_token(FactionId.CATS, "Holz") == 1
    assert cats.tokens == {"Holz": 1}
    assert clearing.tokens[FactionId.CATS] == {"Holz": 1}
    assert clearing.remove_token(FactionId.CATS, "Holz") == 1
    assert FactionId.CATS not in clearing.tokens


def test_removed_forest_warriors_return_to_supply() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    cats.warriors = 5
    forest = game.board_state.forests_by_id["A"]
    forest.add_warriors(FactionId.CATS, 2)
    assert cats.warriors == 3
    assert forest.remove_warriors(FactionId.CATS, 2) == 2
    assert cats.warriors == 5


def test_remove_methods_clean_stale_zero_entries() -> None:
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.warriors[FactionId.CATS] = 0  # alten 0-Eintrag simulieren
    clearing.remove_warriors(FactionId.CATS, 1)
    assert clearing.warriors == {}


def test_remove_of_absent_faction_is_noop() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    cats.warriors = 5
    cats.buildings = {"Sägemühle": 5}
    cats.tokens = {"Holz": 5}
    clearing = clearing_nr(game)
    birds = FactionId.BIRDS
    assert clearing.remove_warriors(birds, 2) == 0
    assert clearing.remove_building(birds, "Nest") == 0
    assert clearing.remove_token(birds, "Holz") == 0
    assert clearing.warriors == {}
    assert clearing.buildings == {}
    assert clearing.tokens == {}
    assert cats.warriors == 5
    assert cats.buildings == {"Sägemühle": 5}
    assert cats.tokens == {"Holz": 5}


# ---------- Entnahme aus dem Vorrat (from_supply) ----------


def test_added_pieces_come_from_supply() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 3)
    clearing.add_building(FactionId.CATS, "Werkstatt", 2)
    clearing.add_token(FactionId.CATS, "Holz", 4)
    assert cats.warriors == 22
    assert cats.buildings["Werkstatt"] == 4
    assert cats.tokens["Holz"] == 4


def test_added_forest_warriors_come_from_supply() -> None:
    game = make_empty_game([])
    game.board_state.forests_by_id["A"].add_warriors(FactionId.BIRDS, 4)
    assert game.players[1].warriors == 16


def test_add_then_remove_restores_supply() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 3)
    clearing.remove_warriors(FactionId.CATS, 3)
    assert cats.warriors == 25


def test_add_without_from_supply_keeps_supply() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    clearing = clearing_nr(game)
    clearing.add_warriors(FactionId.CATS, 3, from_supply=False)
    clearing.add_building(FactionId.CATS, "Werkstatt", from_supply=False)
    clearing.add_token(FactionId.CATS, "Holz", from_supply=False)
    assert cats.warriors == 25
    assert cats.buildings["Werkstatt"] == 6
    assert cats.tokens["Holz"] == 8


def test_add_fails_when_supply_too_small() -> None:
    game = make_empty_game([])
    cats = game.players[0]
    cats.warriors = 2
    clearing = clearing_nr(game)
    with pytest.raises(ValueError):
        clearing.add_warriors(FactionId.CATS, 3)
    with pytest.raises(ValueError):
        clearing.add_building(FactionId.CATS, "Werkstatt", 7)
    with pytest.raises(ValueError):
        clearing.add_token(FactionId.CATS, "Festung", 2)
    assert clearing.warriors == {}  # nichts wurde platziert
    assert cats.warriors == 2  # Vorrat unverändert


def test_forest_pawns_are_not_warriors() -> None:
    game = make_empty_game([])
    forest = game.board_state.forests_by_id["A"]
    forest.place_pawn(FactionId.VAGABOND)
    assert forest.pawns == {FactionId.VAGABOND}
    assert forest.warriors == {}


def test_remove_absent_pawn_raises() -> None:
    game = make_empty_game([])
    forest = game.board_state.forests_by_id["A"]
    with pytest.raises(KeyError):
        forest.remove_pawn(FactionId.VAGABOND)


def test_clearing_pawn_does_not_rule() -> None:
    game = make_empty_game([])
    clearing = game.board_state.clearings_by_id[2]
    clearing.place_pawn(FactionId.VAGABOND)
    assert clearing.get_ruler() is None


def test_clearing_pawn_does_not_block_building_spots() -> None:
    game = make_empty_game([])
    clearing = game.board_state.clearings_by_id[2]
    clearing.place_pawn(FactionId.VAGABOND)
    assert clearing.free_spots() == 2


def make_deck(seed: int = 0) -> Deck:
    cards = [
        Card("Karte A", SuitId.FUCHS),
        Card("Karte B", SuitId.HASE),
        Card("Karte C", SuitId.MAUS),
    ]
    return Deck("test", cards, seed=seed)


def test_deck_draw_returns_every_card_exactly_once() -> None:
    deck = make_deck()
    drawn = [deck.draw() for _ in range(3)]
    assert {card.name for card in drawn} == {"Karte A", "Karte B", "Karte C"}


def test_deck_draw_from_empty_deck_raises() -> None:
    deck = make_deck()
    for _ in range(3):
        deck.draw()
    with pytest.raises(ValueError, match="keine Karten"):
        deck.draw()


def test_deck_discard_card_goes_to_discard_pile() -> None:
    deck = make_deck()
    drawn = [deck.draw() for _ in range(3)]
    deck.discard(drawn[0])
    assert deck.discard_pile == [drawn[0]]
    assert deck.cards == []


def test_deck_reshuffles_discard_pile_when_empty() -> None:
    deck = make_deck()
    drawn = [deck.draw() for _ in range(3)]
    for card in drawn[:2]:
        deck.discard(card)
    redrawn = [deck.draw() for _ in range(2)]
    assert sorted(card.name for card in redrawn) == sorted(card.name for card in drawn[:2])


def test_deck_same_seed_draws_same_order() -> None:
    deck_a = make_deck(seed=42)
    deck_b = make_deck(seed=42)
    order_a = [deck_a.draw().name for _ in range(3)]
    order_b = [deck_b.draw().name for _ in range(3)]
    assert order_a == order_b


def test_cards_with_same_name_and_suit_are_equal() -> None:
    card_a = Card("Waldland-Tee", SuitId.FUCHS)
    card_b = Card("Waldland-Tee", SuitId.FUCHS)
    maus_karte = Card("Waldland-Tee", SuitId.MAUS)
    assert card_a == card_b
    assert card_a != maus_karte


def test_equal_cards_are_hashable_and_merge_in_sets() -> None:
    card_a = Card("Waldland-Tee", SuitId.FUCHS)
    card_b = Card("Waldland-Tee", SuitId.FUCHS)
    maus_karte = Card("Waldland-Tee", SuitId.MAUS)
    assert hash(card_a) == hash(card_b)
    assert len({card_a, card_b, maus_karte}) == 2


def test_decks_registry_contains_base_with_54_cards() -> None:
    cards = DECKS["base"]
    assert len(cards) == 54


def test_base_deck_suit_counts_match_root() -> None:
    counts = Counter(card.suit for card in DECKS["base"])
    assert counts == {SuitId.FUCHS: 14, SuitId.VOGEL: 14, SuitId.HASE: 13, SuitId.MAUS: 13}


def test_base_deck_names_unique_per_suit() -> None:
    pairs = {(card.name, card.suit) for card in DECKS["base"]}
    assert len(pairs) == 42


def test_base_deck_special_cards_have_no_crafting_cost() -> None:
    special = [card for card in DECKS["base"] if card.effect["type"] in ("dominance", "ambush")]
    assert len(special) == 9
    assert all(card.crafting_cost == () for card in special)


def test_card_from_entry_translates_suit_and_any_cost() -> None:
    entry = {
        "name": "Königliches Privileg",
        "suit": "vogel",
        "count": 1,
        "crafting_cost": ["any", "any", "any", "any"],
        "effect": {"type": "persistent", "ability": "koenigliches_privileg"},
    }
    card = card_from_entry(entry)
    assert card.suit is SuitId.VOGEL
    assert card.crafting_cost == (ANY_COLOR, ANY_COLOR, ANY_COLOR, ANY_COLOR)
    assert card.effect == {"type": "persistent", "ability": "koenigliches_privileg"}


def test_card_from_entry_without_cost_gives_empty_tuple() -> None:
    entry = {
        "name": "Dominanz",
        "suit": "fuchs",
        "count": 1,
        "crafting_cost": None,
        "effect": {"type": "dominance"},
    }
    card = card_from_entry(entry)
    assert card.crafting_cost == ()


def test_card_from_entry_with_unknown_suit_raises() -> None:
    entry = {
        "name": "Fälschung",
        "suit": "lila",
        "count": 1,
        "crafting_cost": None,
        "effect": {"type": "dominance"},
    }
    with pytest.raises(ValueError, match="lila"):
        card_from_entry(entry)


def test_cards_from_entry_expands_count() -> None:
    entry = {
        "name": "Steuereintreiber",
        "suit": "fuchs",
        "count": 3,
        "crafting_cost": ["fuchs", "hase", "maus"],
        "effect": {"type": "persistent", "ability": "steuereintreiber"},
    }
    cards = cards_from_entry(entry)
    assert len(cards) == 3
    assert all(card.name == "Steuereintreiber" for card in cards)


def test_base_deck_loads_into_a_playable_deck() -> None:
    deck = Deck("base", DECKS["base"], seed=7)
    drawn = [deck.draw() for _ in range(54)]
    names = Counter(card.name for card in drawn)
    assert len(deck.cards) == 0
    assert names["Steuereintreiber"] == 3


def test_item_supply_matches_root() -> None:
    game = make_empty_game([])
    assert game.board_state.item_supply == {
        ItemId.SACK: 2,
        ItemId.STIEFEL: 2,
        ItemId.ARMBRUST: 1,
        ItemId.HAMMER: 1,
        ItemId.SCHWERT: 2,
        ItemId.TEEKANNE: 2,
        ItemId.MUENZEN: 2,
    }


def test_each_board_gets_its_own_item_supply() -> None:
    game_a = make_empty_game([])
    game_b = make_empty_game([])
    take_from(game_a.board_state.item_supply, ItemId.SACK, 2)
    assert ItemId.SACK not in game_a.board_state.item_supply
    assert game_b.board_state.item_supply[ItemId.SACK] == 2


def test_base_deck_item_effects_use_known_items() -> None:
    items = {card.effect["item"] for card in DECKS["base"] if card.effect["type"] == "item"}
    expected = {
        ItemId.SACK,
        ItemId.STIEFEL,
        ItemId.ARMBRUST,
        ItemId.HAMMER,
        ItemId.SCHWERT,
        ItemId.TEEKANNE,
        ItemId.MUENZEN,
    }
    assert items == expected


def test_torch_is_not_in_the_shared_item_supply() -> None:
    assert ItemId.FACKEL not in ITEM_SUPPLY


def test_cats_crafting_symbols_after_setup() -> None:
    game, _, _ = make_game(["1", "5", "10", "1", "5", "10", "1"] + BIRDS_AFTER_CATS)
    assert cats_logic(game).crafting_symbols(game) == {SuitId.HASE: 1}


def test_birds_crafting_symbols_after_setup() -> None:
    game, _, _ = make_game(["1", "5", "10", "1", "5", "10", "1"] + BIRDS_AFTER_CATS)
    assert birds_logic(game).crafting_symbols(game) == {SuitId.FUCHS: 1}


def test_alliance_crafting_symbols_empty_after_setup() -> None:
    game, _ = make_solo_game([], "Alliance")
    assert alliance_logic(game).crafting_symbols(game) == {}


def test_alliance_crafts_with_sympathy_tokens() -> None:
    game, _ = make_solo_game([], "Alliance")
    clearing = game.board_state.clearings_by_id[3]
    clearing.add_token(FactionId.ALLIANCE, "Sympathie", from_supply=False)
    assert alliance_logic(game).crafting_symbols(game) == {SuitId.HASE: 1}


def test_crafting_stations_stack_per_clearing() -> None:
    game = make_empty_game([])
    clearing = game.board_state.clearings_by_id[8]
    clearing.add_building(FactionId.CATS, "Werkstatt", 2, from_supply=False)
    assert cats_logic(game).crafting_symbols(game) == {SuitId.FUCHS: 2}


def test_vagabond_crafting_symbols_not_implemented_yet() -> None:
    game, _ = make_solo_game(["2", "3"], "Vagabond")
    with pytest.raises(NotImplementedError):
        vagabond_logic(game).crafting_symbols(game)
