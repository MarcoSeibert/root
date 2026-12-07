import logging

import main

main.configure_logging(logging.WARNING)  # Tests sollen still bleiben


class FakeAsk:
    """Injizierte Eingabe: spielt Antworten aus einer Liste ab."""

    def __init__(self, answers: list[str]) -> None:
        self.it = iter(answers)

    def __call__(self, prompt: str = "") -> str:
        return next(self.it)


BIRDS_AFTER_CATS = ["8", "1"]  # Eyrie-Heimat 8 (erfüllt 2+ Abstand), Leader builder


def make_game(answers: list[str], cats_seat: int = 1, birds_seat: int = 2):
    factions = main.Faction.all_from_file()
    cats = main.Player("Marco", main.Faction.find_by_name("Cats", factions), cats_seat)
    birds = main.Player(
        "Mareike", main.Faction.find_by_name("Birds", factions), birds_seat
    )
    game = main.Game(
        [cats, birds], main.MAPS["autumn"], main.Deck("Base"), ask=FakeAsk(answers)
    )
    game.set_up()
    return game, cats, birds


def make_empty_game(answers: list[str]):
    factions = main.Faction.all_from_file()
    cats = main.Player("Marco", main.Faction.find_by_name("Cats", factions), 1)
    birds = main.Player("Mareike", main.Faction.find_by_name("Birds", factions), 2)
    return main.Game(
        [cats, birds], main.MAPS["autumn"], main.Deck("Base"), ask=FakeAsk(answers)
    )


def test_cats_setup_supply():
    game, cats, _ = make_game(["1", "5", "10", "1", "5", "10", "1"] + BIRDS_AFTER_CATS)
    assert cats.warriors == 10
    assert cats.buildings == {"sawmill": 5, "workshop": 5, "recruiter": 5}
    assert cats.tokens == {"wood": 8, "keep": 0}


def test_cats_setup_board():
    game, cats, _ = make_game(["1", "5", "10", "1", "5", "10", "1"] + BIRDS_AFTER_CATS)
    by_id = game.board_state.clearings_by_id

    for cid in (1, 5, 10):
        assert by_id[cid].warriors[main.FactionId.CATS] == 2
    assert by_id[7].warriors[main.FactionId.CATS] == 1
    total = sum(
        c.warriors.get(main.FactionId.CATS, 0) for c in game.board_state.clearings
    )
    assert total == 15

    assert by_id[1].tokens[main.FactionId.CATS] == {"keep": 1}
    assert by_id[5].buildings[main.FactionId.CATS] == {"sawmill": 1}
    assert by_id[10].buildings[main.FactionId.CATS] == {"workshop": 1}
    assert by_id[1].buildings[main.FactionId.CATS] == {"recruiter": 1}
    assert by_id[1].free_spots() == 0


def test_birds_setup_after_cats():
    game, _, birds = make_game(["1", "5", "10", "1", "5", "10", "1", "8", "1"])
    assert birds.warriors == 14
    assert birds.buildings == {"roost": 6}
    assert birds.leader == "builder"
    assert birds.vizier_columns == ["recruit", "move"]
    by_id = game.board_state.clearings_by_id
    assert by_id[8].warriors[main.FactionId.BIRDS] == 6
    assert by_id[8].buildings[main.FactionId.BIRDS] == {"roost": 1}
    for e in game.homelands[main.FactionId.CATS]:
        assert game.board_state.distances_from(e)[8] >= 3


def test_birds_setup_before_cats_rejects_overlap():
    game, cats, birds = make_game(
        ["8", "2", "8", "1", "5", "10", "1", "5", "10", "1"],
        cats_seat=2,
        birds_seat=1,
    )
    assert game.homelands[main.FactionId.BIRDS] == {8}
    assert game.homelands[main.FactionId.CATS] == {1, 5, 10}
    assert birds.leader == "charismatic"


def test_ask_int_rejects_invalid_input():
    game = make_empty_game(["abc", "99", "5"])
    assert game._ask_int("Test", {1, 5, 9}) == 5


def test_ask_int_empty_options_raises():
    game = make_empty_game([])
    try:
        game._ask_int("Test", set())
        raise AssertionError("ValueError fehlt")
    except ValueError:
        pass


def test_homelands_must_be_connected():
    # 1. Runde: ungültiges Trio [1, 4, 8], 2. Runde: gültiges [1, 5, 10]
    answers = (
        ["1", "4", "8"] + ["1", "5", "10"] + ["1", "5", "10", "1"] + BIRDS_AFTER_CATS
    )
    game, cats, _ = make_game(answers)
    assert cats.warriors == 10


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
    try:
        clearing.remove_ruin()
        raise AssertionError("ValueError fehlt")
    except ValueError:
        pass
