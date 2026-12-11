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


# --- Destroy the Docks' asteroid fields (To do 7) -----------------------------

def _docks_set_up():
    """The Destroy the Docks game after its automatic set-up (the planet is placed)."""
    from src import scenarios as sc
    from tests.test_scenarios_booklet import _docks_gs
    gs = _docks_gs()
    sc.setup_scenario(gs)
    return gs


def test_field_spots_are_outside_the_well_and_apart():
    from src import destroy_docks as dd
    gs = _docks_set_up()
    pl = dd.planet(gs)
    spots = dd.field_spots(gs, [])
    assert 1 <= len(spots) <= dd.FIELD_OPTIONS
    for x, y in spots:
        assert math.hypot(x - pl.x, y - pl.y) - 7.5 > pl.gravity_well_radius
    spots2 = dd.field_spots(gs, [spots[0]])
    assert all(math.hypot(x - spots[0][0], y - spots[0][1]) >= 20.0 for x, y in spots2)


def test_a_human_places_both_fields_and_auto_keeps_the_old_positions():
    from src import destroy_docks as dd
    from src import scenarios as sc
    from tests.test_scenarios_booklet import _docks_gs
    seen = []
    ref = _docks_set_up()
    first_spots = dd.field_spots(ref, [])    # what the attacker is offered first

    def pick(p, spots):
        seen.append(p)
        return 1 if p == 1 else None         # the attacker picks the second spot, the defender Auto
    gs = _docks_gs()
    gs.field_choice_hook = pick
    sc.setup_scenario(gs)
    assert seen == [1, 2]                    # the attacker places first
    fields = {p.id: (p.x, p.y) for p in gs.get_phenomena() if p.phenomenon_type == "asteroid_field"}
    assert fields["docks_asteroids_0"] == first_spots[1]
    w, h = gs.table_width, gs.table_height
    well = dd.planet(gs).gravity_well_radius
    assert fields["docks_asteroids_1"] == (max(8.0, w / 2.0 - well - 9.0), h / 2.0)


def test_the_field_prompt_offers_auto_and_the_spots():
    from src import destroy_docks as dd
    gs = _docks_set_up()
    spots = dd.field_spots(gs, [])
    prompt = _Prompt([0])
    assert _flow(gs, prompt)._field_choice_hook(1, spots) == 0
    assert prompt.asked == [["auto"] + list(range(len(spots)))]
    assert _flow(gs, _Prompt(["auto"]))._field_choice_hook(1, spots) is None


# --- The Convoy's contact markers and entry point (To do 7) ----------------------

def _cn_set_up(hooks=None):
    from src import scenarios as sc
    from tests.test_scenarios_booklet import _cn_gs
    from tests.conftest import DiceStub
    gs = _cn_gs()
    for k, v in (hooks or {}).items():
        setattr(gs, k, v)
    dice = DiceStub([2, 6, 4, 1, 5])          # the same rolls as the booklet test
    sc.setup_scenario(gs, dice)
    return gs, dice


def test_convoy_marker_spots_are_legal_and_spread():
    from src import convoy_narrative as cn
    gs, _ = _cn_set_up()
    spots = cn.marker_candidates(gs, [])
    assert 1 <= len(spots) <= cn.CHOICE_OPTIONS
    for x, y in spots:
        assert cn.MARKER_GAP <= x <= gs.table_width - cn.MARKER_GAP
        assert cn.MARKER_GAP <= y <= gs.table_height - cn.MARKER_GAP
    near = cn.marker_candidates(gs, [spots[0]])
    assert all(((x - spots[0][0]) ** 2 + (y - spots[0][1]) ** 2) ** 0.5 >= cn.MARKER_GAP
               for x, y in near)


def test_the_attacker_places_its_markers_and_auto_keeps_the_grid():
    from src import convoy_narrative as cn
    seen = []

    def pick(p, spots):
        seen.append(p)
        return 0 if len(seen) % 2 else None      # every other marker Auto
    gs, _ = _cn_set_up({"convoy_marker_hook": pick})
    assert seen and all(p == gs.scenario_attacker for p in seen)
    markers = gs.scenario_state["markers"]
    assert len(markers) == len(seen)
    assert (markers[0]["x"], markers[0]["y"]) == cn.marker_candidates(gs, [])[0]
    grid = cn.marker_spots(gs, len(markers))
    assert (markers[1]["x"], markers[1]["y"]) == grid[1]


def test_the_defender_chooses_the_entry_point():
    gs, _ = _cn_set_up({"convoy_entry_hook": lambda p, ys: 0})
    h = gs.table_height
    assert gs.scenario_state["entry_y"] == 45.0      # the first of the heights
    gs2, _ = _cn_set_up({"convoy_entry_hook": lambda p, ys: None})
    assert gs2.scenario_state["entry_y"] == h / 2.0


def test_convoy_prompts_offer_auto_first():
    from src import convoy_narrative as cn
    gs, _ = _cn_set_up()
    spots = cn.marker_candidates(gs, [])
    prompt = _Prompt([0])
    assert _flow(gs, prompt)._convoy_marker_hook(1, spots) == 0
    assert prompt.asked == [["auto"] + list(range(len(spots)))]
    assert _flow(gs, _Prompt(["auto"]))._convoy_entry_hook(2, [45.0, 60.0]) is None
    assert _flow(gs, _Prompt([]), ai={2})._convoy_entry_hook(2, [45.0]) is None


# --- Surprise Attack's full-alert units (To do 7) --------------------------------

def _surprise_gs(hook=None):
    from src import scenarios as sc
    from tests.test_scenarios_booklet import _gs
    from tests.conftest import make_ship, DiceStub
    d = [make_ship(id=f"d{i}", player=2, points_value=p, leadership=7)
         for i, p in enumerate((300, 200, 100))]
    att = make_ship(id="a", player=1, x=5.0, y=60.0)
    gs = _gs(d + [att], mode="surprise_attack")
    if hook is not None:
        gs.alert_choice_hook = hook
    sc.setup_scenario(gs, DiceStub([3]))          # D3 = 2 units on full alert
    return gs


def test_surprise_attack_auto_keeps_the_dearest_units():
    gs = _surprise_gs()
    assert gs.scenario_state["standby"] == ["d2"]


def test_a_human_defender_chooses_the_alert_units():
    seen = []

    def pick(p, options):
        seen.append((p, [k for k, _v in options]))
        return len(options) - 1 if len(seen) == 1 else None   # the cheapest first, then Auto
    gs = _surprise_gs(pick)
    assert seen[0] == (2, ["d0", "d1", "d2"])
    assert gs.scenario_state["standby"] == ["d1"]           # d2 and d0 on alert; d1 standby


def test_without_a_hook_the_two_dearest_units_are_alerted_once_each():
    from src import scenarios as sc
    picked = sc.alert_units(_surprise_gs(), 2, {"x": 100, "y": 300, "z": 200}, 2)
    assert sorted(picked) == ["y", "z"] and len(picked) == 2


# --- Planetary Assault's patrols placed by the attacker (To do 7) ---------------

def _pa_set_up(hook=None):
    from src import scenarios as sc
    from tests.test_low_orbit import _gs
    from tests.conftest import make_ship, DiceStub
    gs = _gs([make_ship(id="a", player=1, points_value=300),
              make_ship(id="d1", player=2, points_value=300),
              make_ship(id="d2", player=2, points_value=100),
              make_ship(id="d3", player=2, points_value=90)], mode="planetary_assault")
    if hook is not None:
        gs.patrol_anchor_hook = hook
    dice = DiceStub([2, 3, 4])            # planet size; d2 on 3 (by the attacker), d3 on 4
    sc.setup_scenario(gs, dice)
    return gs


def test_the_attacker_places_a_patrol_group_and_its_members_stay_legal():
    from src import planet_scenarios as ps
    seen = []

    def pick(p, spots):
        seen.append((p, len(spots)))
        return 0
    gs = _pa_set_up(pick)
    assert seen == [(1, seen[0][1])]        # the attacker chooses, once, for d2's group
    anchor = gs.scenario_state["patrol_anchor"]["d2"]
    s2 = gs.get_ship_by_id("d2")
    pos = ps.auto_positions(gs, [s2], [])
    assert pos[0] == (anchor[0], anchor[1])
    assert ps.placement_errors(gs, [s2], pos) == []


def test_the_patrol_spots_avoid_the_edges_and_phenomena():
    from src import planet_scenarios as ps
    gs = _pa_set_up()
    spots = ps.patrol_anchor_spots(gs, 2, [])
    assert 1 <= len(spots) <= ps.PATROL_OPTIONS
    for x, y in spots:
        assert ps._patrol_legal(gs, [(x + dx, y + dy) for dx, dy in ps.patrol_offsets(2)])


def test_auto_keeps_the_automatic_column():
    from src import planet_scenarios as ps
    gs = _pa_set_up(lambda p, spots: None)
    assert "d2" not in (gs.scenario_state.get("patrol_anchor") or {})
    s2 = gs.get_ship_by_id("d2")
    assert ps.auto_positions(gs, [s2], [])[0][0] == gs.table_width - 31.0


def test_the_patrol_prompt_offers_auto_then_the_spots():
    from src import planet_scenarios as ps
    gs = _pa_set_up()
    spots = ps.patrol_anchor_spots(gs, 1, [])
    prompt = _Prompt([0])
    assert _flow(gs, prompt)._patrol_anchor_hook(1, spots) == 0
    assert prompt.asked == [["auto"] + list(range(len(spots)))]
    assert _flow(gs, _Prompt(["auto"]))._patrol_anchor_hook(1, spots) is None
    assert _flow(gs, _Prompt([]), ai={1})._patrol_anchor_hook(1, spots) is None


def test_craftworld_patrols_use_the_attacker_chosen_spot():
    from src import craftworld as cw
    from src import scenarios as sc
    from tests.test_campaign_scenarios import _cw_gs
    from tests.conftest import DiceStub
    gs = _cw_gs()
    gs.scenario_attacker = 2
    gs.patrol_anchor_hook = lambda p, spots: 0
    sc.setup_scenario(gs, DiceStub([2]))       # the one patrol: placed by the attacker
    anchors = gs.scenario_state["patrol_anchor"]
    assert list(anchors) == ["e0"]
    e0 = [s for s in gs.get_ships() if s.id == "e0"][0]
    pos = cw.auto_positions(gs, [e0], [])
    assert pos[0] == tuple(anchors["e0"])


# --- The defender's facing of patrols (To do 7) ---------------------------------

def test_the_defender_faces_each_patrol_and_the_facing_is_kept():
    from src import planet_scenarios as ps
    from src import scenarios as sc
    from tests.test_low_orbit import _gs
    from tests.conftest import make_ship, DiceStub
    seen = []
    gs = _gs([make_ship(id="a", player=1, points_value=300),
              make_ship(id="d1", player=2, points_value=300),
              make_ship(id="d2", player=2, points_value=100),
              make_ship(id="d3", player=2, points_value=90)], mode="planetary_assault")
    gs.patrol_facing_hook = lambda p, headings: seen.append((p, len(headings))) or 2
    sc.setup_scenario(gs, DiceStub([2, 3, 4]))
    facing = gs.scenario_state["patrol_facing"]
    assert set(facing) == {"d2", "d3"}       # d1 is on alert; the patrols face a direction
    assert all(v == 90.0 for v in facing.values())
    assert seen == [(2, len(ps.PATROL_FACINGS))] * 2


def test_a_placed_patrol_takes_its_set_up_facing():
    from src import deployment as dep
    from src import scenarios as sc
    from tests.conftest import make_ship
    d2 = make_ship(id="d2", player=2, points_value=100, speed=20)
    gs = _pa_set_up()
    gs.scenario_state["patrol_facing"] = {"d2": 90.0}
    zones = dep.get_default_zones(gs.table_width, gs.table_height)
    state = dep.DeploymentState([], [d2], zones, mode="sequential")
    state.active_player = 2
    state.facing_of = lambda g: sc.group_facing(gs, g)
    z = {zz.player: zz for zz in zones}[2]
    ok, errors = state.place_group([((z.x_min + z.x_max) / 2.0, (z.y_min + z.y_max) / 2.0)], [0.0])
    assert ok, errors
    assert state.placed_ships[0].heading == 90.0      # not the 0 the caller passed


def test_without_a_facing_the_caller_heading_stands():
    from src import deployment as dep
    from tests.conftest import make_ship
    d2 = make_ship(id="d2", player=2, points_value=100, speed=20)
    zones = dep.get_default_zones(180.0, 120.0)
    state = dep.DeploymentState([], [d2], zones, mode="sequential")
    state.active_player = 2
    z = {zz.player: zz for zz in zones}[2]
    ok, _ = state.place_group([((z.x_min + z.x_max) / 2.0, (z.y_min + z.y_max) / 2.0)], [45.0])
    assert ok and state.placed_ships[0].heading == 45.0


# --- The Bait's reinforcements on a long edge after turn 1 (To do 7) ---------------

def _bait_gs():
    from src import scenarios as sc
    from tests.test_scenarios_booklet import _gs
    from tests.conftest import make_ship
    flee = make_ship(id="fl", player=2, points_value=180)
    big = make_ship(id="bg", player=2, points_value=365)
    att = make_ship(id="at", player=1, points_value=200, x=10.0, y=60.0)
    gs = _gs([flee, big, att], mode="the_bait")
    sc.setup_scenario(gs)
    return gs


def test_the_bait_turn_one_has_no_long_edge_option():
    from src import scenarios as sc
    gs = _bait_gs()
    gs.turn_number = 1
    assert sc.bait_long_edge_options(gs) == [(None, 0.0)]


def test_a_later_turn_lets_the_reinforcements_enter_on_a_long_edge():
    from src import scenarios as sc
    gs = _bait_gs()
    gs.turn_number = 3                              # the second game turn (igougo)
    opts = sc.bait_long_edge_options(gs)
    assert opts[0] == (None, 0.0) and ("top", 30.0) in opts and ("bottom", 0.0) in opts
    gs.bait_arrival_hook = lambda p, options: options.index(("top", 30.0))
    came = sc.arrivals(gs, 2, None, None)
    assert came                                     # the reserve units arrive
    arrived = [s for s in gs.get_ships() if s.id == "bg"]
    assert arrived[0].y > gs.table_height - 5.0 and arrived[0].heading == 270.0
    assert arrived[0].x <= gs.table_width - 30.0 + 1e-6   # 30cm from the short (right) edge


def test_the_bait_arrival_auto_keeps_the_short_edge():
    from src import scenarios as sc
    gs = _bait_gs()
    gs.turn_number = 3
    gs.bait_arrival_hook = lambda p, options: 0
    sc.arrivals(gs, 2, None, None)
    arrived = [s for s in gs.get_ships() if s.id == "bg"]
    assert arrived[0].x > gs.table_width - 10.0 and arrived[0].heading == 180.0
