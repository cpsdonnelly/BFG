"""The Activated Blackstone Fortress's Super Mega-Death Shot (Rulebook p.69)."""
from tests.conftest import make_gs, make_ship, DiceStub
from src.ship_catalog import find_ship_class
from src.models import Ship
from src import blackstone as bs


def _fort(**kw):
    d = find_ship_class("Activated Blackstone Fortress").to_ship_dict(
        name="Fortress", player=1, ship_id="b")
    d.update(dict(x=20.0, y=60.0, heading=0.0), **kw)
    return Ship.from_dict(d)


def test_charge_two_turns_then_fire_in_the_direction_chosen_then():
    centre = make_ship(id="c", player=2, x=20.0, y=100.0, hits_max=8, hits_remaining=8)
    side = make_ship(id="s", player=2, x=22.0, y=80.0, hits_max=8, hits_remaining=8,
                     shields_max=2)
    clear = make_ship(id="x", player=2, x=60.0, y=60.0, hits_max=8, hits_remaining=8)
    gs = make_gs([_fort(), centre, side, clear])
    assert bs.begin_charge(gs, "b")
    f = gs.get_ship_by_id("b")
    assert bs.held(f) and bs.charge_state(f) == 1
    from src.movement import get_effective_speed
    from src.combat import weapon_disabled_by_crit
    assert get_effective_speed(f, "") == (0, 0) and weapon_disabled_by_crit(f, f.weapons[0])
    gs.__dict__["mds_charge_hook"] = lambda s: False
    bs.turn_start(gs, 1)
    assert bs.charge_state(gs.get_ship_by_id("b")) == 2
    bs.turn_start(gs, 1)
    assert bs.charge_state(gs.get_ship_by_id("b")) == 3
    gs.__dict__["mds_fire_hook"] = lambda s: 90.0             # straight up the y axis
    dice = DiceStub([4, 5, 6, 1, 2, 3, 4, 1] + [1] * 4)        # 4 hits past shields, 4 crit checks
    bs.shooting_start(gs, 1, dice)
    assert gs.get_ship_by_id("c").status == "destroyed"
    assert gs.get_ship_by_id("s").hits_remaining == 4
    assert gs.get_ship_by_id("x").hits_remaining == 8
    assert dice._idx == 12
    f = gs.get_ship_by_id("b")
    assert bs.charge_state(f) is None
    assert bs.held(f) and weapon_disabled_by_crit(f, f.weapons[0])   # no cannons as well


def test_ai_fires_along_the_best_line_now():
    ships = [_fort()] + [make_ship(id=f"t{i}", player=2, x=20.0, y=70.0 + 12 * i, hits_max=8,
                                   hits_remaining=8, points_value=200) for i in range(3)]
    gs = make_gs(ships)
    assert bs.ai_fire_direction(gs, gs.get_ship_by_id("b")) == 90.0
    assert bs.ai_charge_choice(gs, gs.get_ship_by_id("b"))


def test_crippled_fortress_cannot_begin():
    gs = make_gs([_fort(hits_remaining=8)])
    assert gs.get_ship_by_id("b").is_crippled
    assert not bs.begin_charge(gs, "b")


def test_charging_template_sits_on_the_fortress():
    near = make_ship(id="e", player=2, ship_type="escort", x=26.5, y=60.0, hits_max=1,
                     hits_remaining=1)
    far = make_ship(id="f", player=2, ship_type="escort", x=60.0, y=60.0, hits_max=1,
                    hits_remaining=1)
    gs = make_gs([_fort(), near, far])
    gs.ordnance.append({"id": "o1", "x": 24.0, "y": 60.5, "owner_player": 2})
    gs.ordnance.append({"id": "o2", "x": 50.0, "y": 60.0, "owner_player": 2})
    bs.begin_charge(gs, "b")
    assert bs.charging_template(gs.get_ship_by_id("b")) == (23.0, 60.0)
    bs.sweep(gs)
    assert gs.get_ship_by_id("e").status == "destroyed"
    assert gs.get_ship_by_id("f").status == "active"
    assert [o["id"] for o in gs.ordnance] == ["o2"]
    # ordnance crossing it anywhere along its move
    assert bs.ordnance_path_hit(gs, (23.0, 40.0), (23.0, 80.0), 0.5) == "Fortress"
    assert bs.ordnance_path_hit(gs, (40.0, 40.0), (40.0, 80.0), 0.5) is None


def test_disruption():
    cap = make_ship(id="k", player=2, x=25.5, y=61.0, hits_max=8, hits_remaining=8,
                    shields_max=2)
    gs = make_gs([_fort(), cap])
    bs.begin_charge(gs, "b")
    gs.__dict__["mds_disrupt_hook"] = lambda s: True
    # 8 unbraceable shots: 4 hits past shields (4 crit checks), then the fortress's D6 = 3
    # hits, all on its 6 shields
    dice = DiceStub([4, 4, 4, 4, 1, 1, 1, 1] + [1] * 4 + [3])
    bs.after_move(gs, dice, "k")
    assert gs.get_ship_by_id("k").hits_remaining == 4
    f = gs.get_ship_by_id("b")
    assert bs.charge_state(f) is None and bs.STUNNED_NEXT in f.special_rules
    assert f.hits_remaining == 16 and dice._idx == 13
    gs.__dict__["mds_charge_hook"] = lambda s: True
    bs.turn_start(gs, 1)                     # its next turn: stunned, can't begin
    f = gs.get_ship_by_id("b")
    assert bs.held(f) and bs.charge_state(f) is None
    bs.turn_start(gs, 1)                     # the turn after: free, may charge again
    assert bs.charge_state(gs.get_ship_by_id("b")) == 1


def test_template_is_a_move_hazard_for_escorts():
    from src.ai_hazards import move_hazard_vp
    esc = make_ship(id="e", player=2, ship_type="escort", x=40.0, y=90.0, hits_max=1,
                    hits_remaining=1, points_value=40)
    gs = make_gs([_fort(), esc])
    bs.begin_charge(gs, "b")
    e = gs.get_ship_by_id("e")
    assert move_hazard_vp(e, (25.0, 61.0), [(40.0, 90.0), (25.0, 61.0)], gs)["vp"] > 0
    assert bs.hazard_vp(e, 40.0, 90.0, gs) == 0.0


def test_disengage_passes_and_engine_crit_does_not_stop_its_direction():
    from src.disengage import attempt_disengage
    from src.movement import get_max_turns
    f = _fort()
    f.critical_damage = [{"crit_type": "engine_room"}]
    assert get_max_turns("", f) == 1
    gs = make_gs([f])
    dice = DiceStub([])
    res = attempt_disengage(gs.get_ship_by_id("b"), dice, gs)
    assert res["success"] and dice._idx == 0


def test_shot_on_the_planet_from_low_orbit():
    from src import blackstone as bs, low_orbit
    f = make_ship(id="f", player=1, x=60.0, y=low_orbit.planet_edge_y() - 40.0,
                  special_rules=["in_low_orbit", "exterminator"])
    gs = make_gs([f])
    gs.scenario_mode = "exterminatus"
    out = bs.fire(gs, DiceStub([2]), "f", 90.0)
    assert out.get("planet") and gs.scenario_state["planet_destroyed"]
    gs2 = make_gs([make_ship(id="f", player=1, x=60.0, y=low_orbit.planet_edge_y() - 40.0,
                             special_rules=["in_low_orbit"])])
    gs2.scenario_mode = "exterminatus"
    bs.fire(gs2, DiceStub([1]), "f", 90.0)                    # a 1: the planet survives
    assert not (gs2.scenario_state or {}).get("planet_destroyed")


def test_combined_shot():
    from src import blackstone as bs
    a = make_ship(id="a", player=1, x=50.0, y=50.0, special_rules=["mds:3"])
    b = make_ship(id="b", player=1, x=50.0 + 2 * a.base_radius + 1.0, y=50.0,
                  special_rules=["mds:3"])
    gs = make_gs([a, b])
    group = [gs.get_ship_by_id("a"), gs.get_ship_by_id("b")]
    pt = bs.combine_point(group)
    TR, _ = bs._radii()
    assert pt is not None and all(TR < ((pt[0] - f.x) ** 2 + (pt[1] - f.y) ** 2) ** 0.5
                                  <= TR + f.base_radius for f in group)
    _TR, CR = bs._radii()
    far = make_ship(id="e", player=2, x=pt[0] + CR + 0.5, y=pt[1] + 150.0, hits_max=20)
    gs = make_gs([a, b, far])
    dice = DiceStub([4] * 16 + [1] * 16)          # 16 lances 150cm out; 16 crit checks
    out = bs.fire_combined(gs, dice, ["a", "b"], 90.0, pt)
    assert dice._idx == 32 and out["hits"]["e"] == 16
    assert all(bs.charge_state(gs.get_ship_by_id(i)) is None for i in "ab")
