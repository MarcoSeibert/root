import logging

import pytest

import main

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
    factions = main.Faction.all_from_file()
    cats = main.Player("Marco", main.Faction.find_by_name("Cats", factions), cats_seat)
    birds = main.Player("Mareike", main.Faction.find_by_name("Birds", factions), birds_seat)
    game = main.Game(
        [cats, birds], main.MAPS["autumn"], main.Deck("Base"), ask=FakeAsk(answers), say=silent
    )
    game.set_up()
    return game, cats, birds


def make_empty_game(answers: list[str]):
    factions = main.Faction.all_from_file()
    cats = main.Player("Marco", main.Faction.find_by_name("Cats", factions), 1)
    birds = main.Player("Mareike", main.Faction.find_by_name("Birds", factions), 2)
    return main.Game(
        [cats, birds], main.MAPS["autumn"], main.Deck("Base"), ask=FakeAsk(answers), say=silent
    )


def test_cats_setup_supply():
    _, cats, _ = make_game(["1", "5", "10", "1", "5", "10", "1"] + BIRDS_AFTER_CATS)
    assert cats.warriors == 10
    assert cats.buildings == {"Sägemühle": 5, "Werkstatt": 5, "Rekrutierer": 5}
    assert cats.tokens == {"Holz": 8, "Festung": 0}


def test_cats_setup_board():
    game, _, _ = make_game(["1", "5", "10", "1", "5", "10", "1"] + BIRDS_AFTER_CATS)
    by_id = game.board_state.clearings_by_id

    for cid in (1, 5, 10):
        assert by_id[cid].warriors[main.FactionId.CATS] == 2
    assert by_id[7].warriors[main.FactionId.CATS] == 1
    total = sum(c.warriors.get(main.FactionId.CATS, 0) for c in game.board_state.clearings)
    assert total == 15

    assert by_id[1].tokens[main.FactionId.CATS] == {"Festung": 1}
    assert by_id[5].buildings[main.FactionId.CATS] == {"Sägemühle": 1}
    assert by_id[10].buildings[main.FactionId.CATS] == {"Werkstatt": 1}
    assert by_id[1].buildings[main.FactionId.CATS] == {"Rekrutierer": 1}
    assert by_id[1].free_spots() == 0


def test_birds_setup_after_cats():
    game, _, birds = make_game(["1", "5", "10", "1", "5", "10", "1", "8", "1"])
    assert birds.warriors == 14
    assert birds.buildings == {"Nest": 6}
    assert birds.leader == "Handwerker"
    assert birds.vizier_columns == ["Rekrutieren", "Bewegen"]
    by_id = game.board_state.clearings_by_id
    assert by_id[8].warriors[main.FactionId.BIRDS] == 6
    assert by_id[8].buildings[main.FactionId.BIRDS] == {"Nest": 1}
    for e in game.homelands[main.FactionId.CATS]:
        assert game.board_state.distances_from(e)[8] >= 3


def test_birds_setup_before_cats_rejects_overlap():
    game, _, birds = make_game(
        ["8", "2", "8", "1", "5", "10", "1", "5", "10", "1"],
        cats_seat=2,
        birds_seat=1,
    )
    assert game.homelands[main.FactionId.BIRDS] == {8}
    assert game.homelands[main.FactionId.CATS] == {1, 5, 10}
    assert birds.leader == "Charismatiker"


def test_fake_ask_raises_when_answers_run_out():
    ask = FakeAsk([])
    with pytest.raises(AssertionError, match="Unerwartete Eingabe-Anfrage"):
        ask("Frage")


def test_ask_int_rejects_invalid_input():
    game = make_empty_game(["abc", "99", "5"])
    messages: list[str] = []
    game.say = messages.append
    assert game._ask_int("Test", {1, 5, 9}) == 5
    assert messages == ["Wähle eine Nummer aus: [1, 5, 9]", "99 ist nicht gültig."]


def test_ask_int_empty_options_raises():
    game = make_empty_game([])
    with pytest.raises(ValueError):
        game._ask_int("Test", set())


def test_homeland_options_limited_to_neighbors():
    ask = FakeAsk(["1", "4", "8", "1", "5", "10"])
    game = make_empty_game([])
    game.ask = ask
    cats = game.players[0]
    assert game._ask_cat_homelands(cats) == [1, 5, 10]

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
        clearing.add_building(main.FactionId.LIZARDS, "Mausgarten")


def test_homeland_options_exclude_dead_ends():
    # 3, 4 und 12 sind voll. Wer mit 8 oder 7 beginnt, fände keine dritte Lichtung mehr.
    ask = FakeAsk(["1", "5", "10"])
    game = make_empty_game([])
    game.ask = ask
    for cid in (3, 4, 12):
        fill_clearing(game, cid)

    assert game._ask_cat_homelands(game.players[0]) == [1, 5, 10]
    assert ask.prompts[0].endswith("[1, 2, 5, 6, 9, 10, 11]: ")


def test_no_possible_homelands_raises():
    game = make_empty_game([])
    for cid in game.board_state.clearings_by_id:
        fill_clearing(game, cid)
    with pytest.raises(ValueError):
        game._ask_cat_homelands(game.players[0])


def test_ruins_block_building_slots():
    game, _, _ = make_game(["1", "5", "10", "1", "5", "10", "1", "8", "1"])
    by_id = game.board_state.clearings_by_id
    assert by_id[6].remaining_ruins == 1
    assert by_id[6].free_spots() == 1
    assert by_id[10].free_spots() == 0  # 2 Slots - 1 Ruine - 1 Werkstatt
    assert by_id[11].free_spots() == 2  # 3 Slots - 1 Ruine
    assert by_id[1].free_spots() == 0  # 1 Slot - Rekrutierer


def test_remove_ruin_frees_spot():
    game, _, _ = make_game(["1", "5", "10", "1", "5", "10", "1", "8", "1"])
    clearing = game.board_state.clearings_by_id[6]
    clearing.remove_ruin()
    assert clearing.remaining_ruins == 0
    assert clearing.free_spots() == 2  # Vagabund-Effekt: +1 Platz
    with pytest.raises(ValueError):
        clearing.remove_ruin()


# ---------- Herrschaft (get_ruler) ----------


def clearing_nr(game, cid: int = 3):
    """Liefert eine frische Lichtung aus einem leeren Spiel (ohne Aufbau)."""
    return game.board_state.clearings_by_id[cid]


def test_empty_clearing_has_no_ruler():
    game = make_empty_game([])
    assert clearing_nr(game).get_ruler() is None


def test_stale_zero_warriors_do_not_rule():
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(main.FactionId.CATS, 2)
    clearing.remove_warriors(main.FactionId.CATS, 2)
    assert clearing.get_ruler() is None


def test_strongest_faction_rules():
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(main.FactionId.CATS, 3)
    clearing.add_warriors(main.FactionId.BIRDS, 1)
    assert clearing.get_ruler() == main.FactionId.CATS


def test_buildings_count_for_ruling():
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(main.FactionId.CATS, 4)
    clearing.add_warriors(main.FactionId.BIRDS, 2)
    clearing.add_building(main.FactionId.BIRDS, "Nest", 3)  # 2 Krieger + 3 Nester = 5 > 4
    assert clearing.get_ruler() == main.FactionId.BIRDS


def test_tokens_do_not_count_for_ruling():
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.tokens[main.FactionId.CATS] = {"Holz": 5}
    clearing.add_warriors(main.FactionId.BIRDS, 1)
    assert clearing.get_ruler() == main.FactionId.BIRDS


def test_tie_without_tie_break_faction_rules_nobody():
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(main.FactionId.CATS, 2)
    clearing.add_warriors(main.FactionId.LIZARDS, 2)
    assert clearing.get_ruler() is None


def test_birds_win_ties():
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(main.FactionId.CATS, 2)
    clearing.add_warriors(main.FactionId.BIRDS, 2)
    assert clearing.get_ruler() == main.FactionId.BIRDS


def test_lizard_garden_beats_more_pieces():
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(main.FactionId.CATS, 10)
    clearing.add_building(main.FactionId.LIZARDS, "Mausgarten")
    assert clearing.get_ruler() == main.FactionId.LIZARDS


def test_lizard_garden_beats_bird_tie_break():
    game = make_empty_game([])
    clearing = clearing_nr(game)
    clearing.add_warriors(main.FactionId.BIRDS, 10)
    clearing.add_building(main.FactionId.LIZARDS, "Mausgarten")
    assert clearing.get_ruler() == main.FactionId.LIZARDS
