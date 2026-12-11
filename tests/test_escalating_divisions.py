"""Escalating Engagement's divisions chosen by a human at set-up (To do 7)."""
from src import escalating as ee
from src import scenarios as sc
from src.game_flow import GameFlow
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
