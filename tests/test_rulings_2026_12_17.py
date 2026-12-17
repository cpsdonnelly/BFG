"""The owner's answers of 2026-12-03 and rulings of 2026-12-17 (docs/RULINGS.md)."""
from tests.conftest import make_gs, make_ship, DiceStub


# --- C26: Tesla Pylons' +50% rounds up; the split between arcs rounds down ---------

def test_tesla_plus_half_rounds_up_before_the_split():
    from src.necrons import tesla_plan
    from tests.test_necron_relays import _arc_table, ARC20
    two = dict(ARC20, arcs=["front", "left"])          # two arcs: the front and the side target's
    gs = _arc_table(("necron", "tesla_pylons"), weapon=two)
    n = gs.get_ship_by_id("n")
    plan = {t.id: fp for t, fp in tesla_plan(gs, n, two, 1)}
    # 1 + 50% = 1.5, rounded up to 2, then 1 an arc (rounding 1.5 down gave 0 an arc)
    assert plan == {"f": 1, "s": 1}


# --- C47: Emergency Energy Reserves' 15cm floor for every Speed reduction ---------

def test_emergency_reserves_floor_applies_to_thrusters_damaged_too():
    s = make_ship(speed=20, hits_max=8, hits_remaining=8,
                  special_rules=["emergency_energy_reserves"])
    s.critical_damage = [{"crit_type": "thrusters_damaged"}]
    assert s.effective_speed == 15                    # 20 - 10, held at 15
    plain = make_ship(speed=20, hits_max=8, hits_remaining=8)
    plain.critical_damage = [{"crit_type": "thrusters_damaged"}]
    assert plain.effective_speed == 10
    slow = make_ship(speed=10, hits_max=8, hits_remaining=8,
                     special_rules=["emergency_energy_reserves"])
    slow.critical_damage = [{"crit_type": "thrusters_damaged"}]
    assert slow.effective_speed == 10                 # never above its own Speed


# --- C1: a Rok drifting off the table has disengaged ---------------------------

def test_rok_drifting_off_the_table_disengages():
    from src.roks import drift
    from tests.test_roks import _rok
    r = _rok()
    r.x, r.y = 5.0, 60.0
    gs = make_gs([r])
    drift(gs, "r", 180.0, 12)                          # 12cm towards the left edge
    r = gs.get_ship_by_id("r")
    assert r.is_disengaged and r.status == "disengaged"


def test_rok_drift_on_the_table_is_unchanged():
    from src.roks import drift
    from tests.test_roks import _rok
    gs = make_gs([_rok()])
    drift(gs, "r", 90.0, 7)
    r = gs.get_ship_by_id("r")
    assert not r.is_disengaged and round(r.y, 6) == 67.0


# --- C29: Ambush allows Brace for Impact -----------------------------------------

def test_ambush_defender_may_brace_but_no_other_order():
    from src import scenarios as sc
    from tests.test_scenarios_booklet import _gs
    d = make_ship(id="d", player=2, x=90.0, y=60.0, leadership=10)
    a = make_ship(id="a", player=1, x=10.0, y=60.0)
    gs = _gs([a, d], mode="ambush")
    sc.setup_scenario(gs)
    gs.first_player = 1
    d = gs.get_ship_by_id("d")
    for turn in (1, 2):                                # the attacker's first turn and its own
        gs.turn_number = turn
        assert sc.orders_forbidden(gs, d)              # any order: barred
        assert sc.orders_forbidden(gs, d, "lock_on")
        assert sc.orders_forbidden(gs, d, sc.BRACE) is None
    gs.turn_number = 3
    assert sc.orders_forbidden(gs, d) is None


def test_ambush_brace_goes_through_the_command_check():
    from src import scenarios as sc
    from src.movement import attempt_brace
    from tests.test_scenarios_booklet import _gs
    d = make_ship(id="d", player=2, x=90.0, y=60.0, leadership=10)
    a = make_ship(id="a", player=1, x=10.0, y=60.0)
    gs = _gs([a, d], mode="ambush")
    sc.setup_scenario(gs)
    gs.first_player, gs.turn_number = 1, 1
    dice = DiceStub([7])                               # 2D6 total 7, under Ld 10: passed
    res = attempt_brace(gs.get_ship_by_id("d"), gs, dice)
    assert "error" not in res and res.get("passed") and dice._idx == 1


# --- C45: Fleet Defence Turrets measured stem to stem ----------------------------

def test_fleet_defence_turrets_reach_is_stem_to_stem_for_the_ai_too():
    from src.buffs import in_reach
    friend = make_ship(id="n", player=1, x=16.0, y=0.0)
    assert not in_reach("fdt", 15.0, 0.0, 0.0, 2.0, friend)    # 16cm stem to stem
    friend.x = 15.0
    assert in_reach("fdt", 15.0, 0.0, 0.0, 2.0, friend)


# --- B8: a Fortress crippled while charging does not fire -----------------------

def test_fortress_crippled_while_charging_loses_the_shot():
    from src import blackstone as bs
    from tests.test_blackstone_shot import _fort
    target = make_ship(id="t", player=2, x=20.0, y=100.0, hits_max=8, hits_remaining=8)
    gs = make_gs([_fort(), target])
    assert bs.begin_charge(gs, "b")
    gs.__dict__["mds_charge_hook"] = lambda s: False
    bs.turn_start(gs, 1)
    f = gs.get_ship_by_id("b")
    f.hits_remaining = f.hits_max // 2                 # crippled in the enemy's turn
    gs.update_ship(f)
    bs.turn_start(gs, 1)
    f = gs.get_ship_by_id("b")
    assert bs.charge_state(f) is None                  # the charge is lost
    gs.__dict__["mds_fire_hook"] = lambda s: 90.0
    dice = DiceStub([])
    bs.shooting_start(gs, 1, dice)
    assert gs.get_ship_by_id("t").hits_remaining == 8 and dice._idx == 0


def test_fortress_crippled_at_the_firing_stage_does_not_fire():
    from src import blackstone as bs
    from tests.test_blackstone_shot import _fort
    target = make_ship(id="t", player=2, x=20.0, y=100.0, hits_max=8, hits_remaining=8)
    gs = make_gs([_fort(), target])
    bs.begin_charge(gs, "b")
    bs._set(gs, "b", 3)                                # ready to fire this shooting phase
    f = gs.get_ship_by_id("b")
    f.hits_remaining = f.hits_max // 2
    gs.update_ship(f)
    gs.__dict__["mds_fire_hook"] = lambda s: 90.0
    dice = DiceStub([])
    bs.shooting_start(gs, 1, dice)
    assert bs.charge_state(gs.get_ship_by_id("b")) is None
    assert gs.get_ship_by_id("t").hits_remaining == 8 and dice._idx == 0


# --- B1: a single Fortress's charging template where its player chooses -----------

def test_single_fortress_template_goes_where_its_player_chooses():
    from src import blackstone as bs
    from tests.test_blackstone_shot import _fort
    gs = make_gs([_fort()])
    f = gs.get_ship_by_id("b")
    ahead = bs.charging_template(f)
    assert round(ahead[1], 6) == round(f.y, 6) and ahead[0] > f.x      # Auto: straight ahead
    gs.__dict__["mds_template_hook"] = lambda s, bearings: bearings.index(90.0)
    gs.__dict__["mds_charge_hook"] = lambda s: True
    bs.turn_start(gs, 1)
    f = gs.get_ship_by_id("b")
    assert bs.charge_state(f) == 1 and bs.template_bearing(f) == 90.0
    c = bs.charging_template(f)
    assert round(c[0], 6) == round(f.x, 6) and c[1] > f.y              # on the base edge, at 90
    bs._set(gs, "b", None)                             # the charge ends: the template goes too
    assert bs.template_bearing(gs.get_ship_by_id("b")) == f.heading


def test_auto_template_keeps_straight_ahead():
    from src import blackstone as bs
    from tests.test_blackstone_shot import _fort
    gs = make_gs([_fort()])
    gs.__dict__["mds_template_hook"] = lambda s, bearings: None
    gs.__dict__["mds_charge_hook"] = lambda s: True
    bs.turn_start(gs, 1)
    f = gs.get_ship_by_id("b")
    assert bs.template_bearing(f) == f.heading


# --- C28: Domination on another table size: the players choose -------------------

def _dom(w, h, hook=None):
    from src import scenarios as sc
    from tests.test_scenarios_booklet import _gs
    gs = _gs([make_ship(id="a", player=1), make_ship(id="b", player=2)],
             mode="domination", w=w, h=h)
    if hook is not None:
        gs.domination_placement_hook = hook
    sc.setup_scenario(gs, layout=1)
    return gs.scenario_state


def test_domination_on_a_bigger_table_keeps_edge_distances_by_default():
    st = _dom(240.0, 120.0)
    assert st["objective_placement"] == "edges"
    assert st["objectives"][0] == [30.0, 60.0] and st["objectives"][2] == [210.0, 60.0]


def test_domination_positions_scale_when_the_players_choose():
    st = _dom(240.0, 120.0, hook=lambda: "scaled")
    assert st["objective_placement"] == "scaled"
    assert st["objectives"][0] == [40.0, 60.0] and st["objectives"][2] == [200.0, 60.0]


def test_domination_standard_table_never_asks():
    asked = []
    st = _dom(180.0, 120.0, hook=lambda: asked.append(1) or "scaled")
    assert not asked and st["objective_placement"] == "edges"
