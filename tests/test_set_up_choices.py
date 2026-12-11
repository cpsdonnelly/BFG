"""Escalating Engagement's divisions chosen by a human at set-up (To do 7)."""
from src import escalating as ee
from src import scenarios as sc
from src.game_flow import GameFlow
import math
from tests.conftest import DiceStub
from tests.test_scenarios_booklet import _ee_gs


class _Prompt:
    """Answers each prompt with the next scripted value (its options are checked)."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.asked = []

    def choose(self, title, text, options, best):
        self.asked.append([v for _l, v in options])
        assert self.answers, "more prompts than answers"
        ans = self.answers.pop(0)
        assert ans in [v for _l, v in options], (ans, [v for _l, v in options])
        return ans


class _Ctx:
    def __init__(self, gs, prompt, ai=()):
        self.gs, self.prompt, self._ai = gs, prompt, set(ai)

    def is_ai_controlled(self, player, ship=None):
        return player in self._ai


def _flow(gs, prompt, ai=()):
    flow = GameFlow.__new__(GameFlow)       # the hook needs only its context
    flow.ctx = _Ctx(gs, prompt, ai)
    return flow


def test_division_errors_want_every_unit_once_and_one_to_five_divisions():
    gs = _ee_gs()                           # player 1: a0 (300), a1 (200), a2 (150)
    assert ee.division_errors(gs, 1, [["a0"], ["a1"], ["a2"]]) == []
    assert ee.division_errors(gs, 1, [["a0", "a1", "a2"]]) == []
    assert ee.division_errors(gs, 1, [["a0"], ["a1"]])              # a2 missing
    assert ee.division_errors(gs, 1, [["a0", "a0"], ["a1"], ["a2"]])  # a0 twice
    assert ee.division_errors(gs, 1, [["a0"], [], ["a1", "a2"]])     # an empty division
    assert ee.division_errors(gs, 1, [[k] for k in ("a0", "a1", "a2")] + [[]] * 3)


def test_a_human_split_is_kept_and_stored():
    gs = _ee_gs()
    gs.division_choice_hook = lambda p, auto: [["a0", "a2"], ["a1"]]
    ee.choose_divisions(gs, 1)
    assert gs.scenario_state["divisions"]["1"] == [["a0", "a2"], ["a1"]]


def test_a_split_breaking_the_rules_falls_back_to_auto():
    gs = _ee_gs()
    gs.division_choice_hook = lambda p, auto: [["a0"]]        # two units missing
    ee.choose_divisions(gs, 1)
    assert gs.scenario_state["divisions"]["1"] == ee.auto_divisions(_ee_gs(), 1)


def test_no_hook_is_the_automatic_split():
    gs = _ee_gs()
    ee.choose_divisions(gs, 1)
    assert gs.scenario_state["divisions"]["1"] == [["a0"], ["a1"], ["a2"]]


def test_the_prompt_auto_gives_the_ai_split():
    gs = _ee_gs()
    prompt = _Prompt(["auto"])
    flow = _flow(gs, prompt)
    auto = ee.auto_divisions(gs, 1)
    assert flow._division_choice_hook(1, auto) == auto
    assert len(prompt.asked) == 1           # one question only


def test_the_prompt_by_hand_asks_each_unit_in_turn():
    gs = _ee_gs()
    # two divisions; the dearest unit a0 to division 2, then a1 to 1, a2 to 2
    prompt = _Prompt([2, 1, 0, 1])
    flow = _flow(gs, prompt)
    divs = flow._division_choice_hook(1, ee.auto_divisions(gs, 1))
    assert divs == [["a1"], ["a0", "a2"]]
    assert ee.division_errors(gs, 1, divs) == []
    assert len(prompt.asked) == 4           # the count, then one per unit


def test_the_ai_is_never_asked():
    gs = _ee_gs()
    prompt = _Prompt([])
    flow = _flow(gs, prompt, ai={1})
    auto = ee.auto_divisions(gs, 1)
    assert flow._division_choice_hook(1, auto) == auto
    assert prompt.asked == []


def test_set_up_asks_both_players_then_places_as_before():
    from tests.conftest import DiceStub
    gs = _ee_gs()
    seen = []
    gs.division_choice_hook = lambda p, auto: seen.append(p) or auto
    dice = DiceStub([2, 4, 1, 3, 5, 3, 3])
    sc.setup_scenario(gs, dice)
    assert seen == [1, 2] and dice._idx == 7


# --- Navigate the Storm's warp rifts (To do 7) ---------------------------------

def _storm_gs():
    from tests.test_scenarios_booklet import _gs
    from tests.conftest import make_ship
    ships = [make_ship(id="d0", player=1, points_value=200, speed=20),
             make_ship(id="a0", player=2, points_value=200, speed=20)]
    gs = _gs(ships, mode="navigate_storm", w=180.0, h=120.0)
    gs.scenario_attacker = 2
    return gs


def test_candidate_spots_are_legal_distinct_and_best_first():
    from src import navigate_storm as ns
    gs = _storm_gs()
    spots = ns.candidate_spots(gs, 1, 2, 10.0, 10.0)
    assert spots and len(spots) <= ns.RIFT_OPTIONS
    assert spots[0] == ns.rift_spot(gs, 1, 2, 10.0, 10.0)
    for i, (x, y) in enumerate(spots):
        for px, py in spots[:i]:
            assert max(abs(x - px) - 10.0, abs(y - py) - 10.0) >= ns.RIFT_GAP


def test_a_human_picks_a_candidate_and_a_bad_answer_is_auto():
    from src import navigate_storm as ns
    gs = _storm_gs()
    spots = ns.candidate_spots(gs, 1, 2, 10.0, 10.0)
    gs.rift_choice_hook = lambda p, s: 2
    assert ns.choose_spot(gs, 1, 2, 10.0, 10.0) == spots[2]
    gs.rift_choice_hook = lambda p, s: 99            # not one of the spots
    assert ns.choose_spot(gs, 1, 2, 10.0, 10.0) == spots[0]
    gs.rift_choice_hook = lambda p, s: None          # Auto
    assert ns.choose_spot(gs, 1, 2, 10.0, 10.0) == spots[0]


def test_the_rift_prompt_offers_the_spots_and_auto():
    gs = _storm_gs()
    from src import navigate_storm as ns
    spots = ns.candidate_spots(gs, 1, 2, 10.0, 10.0)
    prompt = _Prompt([1])
    flow = _flow(gs, prompt)
    assert flow._rift_choice_hook(1, spots) == 1
    assert prompt.asked == [["auto"] + list(range(len(spots)))]
    prompt = _Prompt(["auto"])
    assert _flow(gs, prompt)._rift_choice_hook(1, spots) is None
    assert _flow(gs, _Prompt([]), ai={1})._rift_choice_hook(1, spots) is None


# --- Destroy the Docks' satellites (To do 7) ----------------------------------

def test_satellites_follow_the_human_choice_and_fall_back_to_auto():
    from src import destroy_docks as dd
    from tests.test_scenarios_booklet import _docks_gs
    from src import scenarios as sc
    gs = _docks_gs()
    gs.satellite_choice_hook = lambda p, grp, k, auto, types: (
        "Orbital Torpedo Launcher" if grp == "outer" else "not a satellite")
    sc.setup_scenario(gs)
    names = [s.name for s in gs.get_ships() if s.id.startswith("docks_outer_")]
    inner = [s.name for s in gs.get_ships() if s.id.startswith("docks_inner_")]
    assert names == ["Orbital Torpedo Launcher"] * 4
    assert inner == list(dd.SATELLITES)          # a bad answer is the auto mix


def test_the_satellite_prompt_offers_the_types_and_auto():
    from src import destroy_docks as dd
    from tests.test_scenarios_booklet import _docks_gs
    gs = _docks_gs()
    prompt = _Prompt([dd.SATELLITE_TYPES[2]])
    flow = _flow(gs, prompt)
    got = flow._satellite_choice_hook(2, "inner", 0, "Auto-type", dd.SATELLITE_TYPES)
    assert got == dd.SATELLITE_TYPES[2]
    assert prompt.asked == [["Auto-type"] + list(dd.SATELLITE_TYPES)]
    assert _flow(gs, _Prompt([]), ai={2})._satellite_choice_hook(
        2, "inner", 0, "Auto-type", dd.SATELLITE_TYPES) == "Auto-type"


# --- Escalating Engagement's starting marker (To do 7) ------------------------

def test_start_candidates_are_legal_and_spread_out():
    from src import escalating as ee
    gs = _ee_gs()
    spots = ee._start_spots(gs, 1, None)
    cands = ee.start_candidates(spots)
    assert len(cands) == ee.START_CHOICES
    assert len(set(cands)) == len(cands)
    for x, y in cands:
        assert (x, y) in spots and 30 <= x <= gs.table_width - 30
    # spread: the closest pair is farther apart than a 5cm grid step
    d = min(math.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(cands)
            for b in cands[:i]) if len(cands) > 1 else 0
    assert d >= 20.0


def test_a_human_places_the_starting_marker_and_no_dice_are_rolled():
    from src import escalating as ee
    gs = _ee_gs()
    gs.marker_choice_hook = lambda p, cands: 0 if p == 1 else 2
    # starting division D6s (p1: 2; p2: 4 re-rolled, then 1), roll-off 3 v 5; no marker dice
    dice = DiceStub([2, 4, 1, 3, 5])
    sc.setup_scenario(gs, dice)
    assert dice._idx == 5
    cands = ee.start_candidates(ee._start_spots(gs, 1, None))
    assert gs.scenario_state["start"]["1"] == [round(cands[0][0], 3), round(cands[0][1], 3)]


def test_auto_rolls_the_marker_as_before():
    gs = _ee_gs()
    gs.marker_choice_hook = lambda p, cands: None
    dice = DiceStub([2, 4, 1, 3, 5, 3, 3])
    sc.setup_scenario(gs, dice)
    assert dice._idx == 7


def test_the_marker_prompt_offers_auto_then_the_spots():
    from src import escalating as ee
    gs = _ee_gs()
    cands = ee.start_candidates(ee._start_spots(gs, 1, None))
    prompt = _Prompt([0])
    assert _flow(gs, prompt)._marker_choice_hook(1, cands) == 0
    assert prompt.asked == [["auto"] + list(range(len(cands)))]
    assert _flow(gs, _Prompt(["auto"]))._marker_choice_hook(1, cands) is None
    assert _flow(gs, _Prompt([]), ai={1})._marker_choice_hook(1, cands) is None
