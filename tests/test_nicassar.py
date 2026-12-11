"""Nicassar (Xenos p.95): the Caravan's movement and Distributed Systems, the
Rig as a stationary defence, Natural Spacefarers."""
from tests.conftest import make_gs, DiceStub
from src.ship_catalog import get_ship_class
from src.models import Ship
from src.movement import get_effective_speed, validate_movement, MoveCommand


def _caravan(**kw):
    d = get_ship_class("tau_kororvesh", "Nicassar Caravan").to_ship_dict(
        name="c", player=1, ship_id="c")
    d.update(dict(x=60.0, y=60.0, heading=0.0, leadership=7), **kw)
    return Ship.from_dict(d)


def test_the_three_nicassar_units_are_playable():
    for n in ("Nicassar Caravan", "Nicassar Rig", "Nicassar Dhow"):
        e = get_ship_class("tau_kororvesh", n)
        assert e.playable, (n, e.unsupported)
        assert "ld_bonus:1:10" in e.special_rules          # Natural Spacefarers
    assert "immobile" in get_ship_class("tau_kororvesh", "Nicassar Rig").special_rules


def test_caravan_moves_exactly_ten_in_any_direction():
    c = _caravan()
    assert get_effective_speed(c, "") == (10, 10)
    crippled = _caravan(hits_remaining=2)
    assert crippled.is_crippled and crippled.effective_speed == 10
    assert get_effective_speed(c, "", blast_slowdown=True) == (10, 10)
    assert validate_movement(c, [MoveCommand("forward", 10)], "").valid
    assert not validate_movement(c, [MoveCommand("forward", 7)], "").valid
    r = validate_movement(c, [MoveCommand("turn_left", 135), MoveCommand("forward", 10)], "")
    assert r.valid and round(r.final_heading) == 135
    r = validate_movement(c, [MoveCommand("turn_right", 180), MoveCommand("forward", 10)],
                          "lock_on")
    assert r.valid and round(r.final_x, 6) == 50.0
    # a turn after it has moved is not its direction: straight only
    after_move_turn = validate_movement(
        c, [MoveCommand("forward", 5), MoveCommand("turn_left", 30),
            MoveCommand("forward", 5)], "")
    assert not after_move_turn.valid
    assert after_move_turn.errors == [
        "c chooses its direction before it moves, then moves straight"]


def test_caravan_order_limits():
    from src.turn_controller import TurnController
    from src.roks import forbidden_orders
    c = _caravan()
    gs = make_gs([c])
    gs.current_phase = "movement"
    tc = TurnController(gs, DiceStub([]))
    for order in ("all_ahead_full", "burn_retros", "come_to_new_heading"):
        assert order in forbidden_orders(c)
        res = tc.issue_special_order(gs.get_ship_by_id("c"), order)
        assert not res["success"] and "Caravan" in res["error"]


def test_caravan_crits_are_damage_and_it_breaks_into_four_blast_markers():
    from src.combat import apply_damage, uses_crit_table, resolve_catastrophic
    gs = make_gs([_caravan()])
    assert not uses_crit_table(gs.get_ship_by_id("c"))
    dice = DiceStub([6])                      # one hit, its crit check a 6: +1 damage
    apply_damage(gs.get_ship_by_id("c"), 1, dice, gs, ignores_shields=True)
    assert gs.get_ship_by_id("c").hits_remaining == 6 and dice._idx == 1
    c = gs.get_ship_by_id("c")
    c.hits_remaining = 0
    gs.update_ship(c)
    assert resolve_catastrophic(gs.get_ship_by_id("c"), DiceStub([]), gs) == "escort_destroyed"
    assert len(gs.blast_markers) == 4


def test_ai_moves_the_caravan_legally_towards_a_target():
    from tests.test_ai_move_candidates import _ai
    from tests.conftest import make_ship
    c = _caravan(heading=0.0)
    foe = make_ship(id="f", player=2, x=60.0, y=110.0)
    ai, gs = _ai([c, foe])
    ship = gs.get_ship_by_id("c")
    cands = ai._move_candidates(ship, gs.get_ship_by_id("f"), "", 0)
    assert cands and all(d == 10 for _t, d, _a, _s in cands)
    assert all(a in (None, 0.0) for _t, _d, a, _s in cands)
    cmds = ai._plan_move_toward(ship, gs.get_ship_by_id("f"), "", 0)
    r = validate_movement(ship, cmds, "")
    assert r.valid and abs(sum(c.value for c in cmds if c.action == "forward") - 10) < 1e-6


# ── Activated Blackstone Fortress (Rulebook p.69) ──────────────────────────────

def _blackstone(**kw):
    from src.ship_catalog import find_ship_class
    d = find_ship_class("Activated Blackstone Fortress").to_ship_dict(
        name="b", player=1, ship_id="b")
    d.update(dict(x=60.0, y=60.0, heading=0.0), **kw)
    return Ship.from_dict(d)


def test_blackstone_moves_up_to_ten_in_any_direction():
    b = _blackstone()
    assert find_playable("Activated Blackstone Fortress")
    assert get_effective_speed(b, "") == (0, 10)
    r = validate_movement(b, [MoveCommand("turn_right", 90), MoveCommand("forward", 4)], "")
    assert r.valid and round(r.final_y, 6) == 56.0
    assert not validate_movement(b, [MoveCommand("forward", 11)], "").valid
    assert not validate_movement(b, [MoveCommand("forward", 2), MoveCommand("turn_left", 45),
                                     MoveCommand("forward", 2)], "").valid


def find_playable(name):
    from src.ship_catalog import find_ship_class
    return find_ship_class(name).playable


def test_blackstone_takes_no_orders_and_passes_other_tests():
    from src.scenarios import orders_forbidden
    from src.movement import command_check_ld, attempt_brace
    gs = make_gs([_blackstone()])
    b = gs.get_ship_by_id("b")
    assert orders_forbidden(gs, b)
    assert not attempt_brace(b, gs, DiceStub([]))["passed"]
    assert command_check_ld(b, "target_priority", gs)["auto"] == "pass"


def test_warp_cannons_ignore_shields_and_reactive_hulls_not_brace():
    from tests.conftest import make_ship
    from src.combat import resolve_lances, apply_damage, lance_expected
    b = _blackstone()
    t = make_ship(id="t", player=2, x=100.0, y=60.0, shields_max=4, hits_max=12,
                  hits_remaining=12, special_rules=["necron", "reactive_hull:4"])
    gs = make_gs([b, t])
    w = gs.get_ship_by_id("b").weapons[0]
    dice = DiceStub([4, 5, 6, 1, 2, 3, 4, 4])            # 8 dice: 5 hits on 4+
    sr = resolve_lances(gs.get_ship_by_id("b"), gs.get_ship_by_id("t"), w, dice, gs=gs)
    assert sr.hits == 5 and sr.bypass_hits == 5 and dice._idx == 8
    crit = DiceStub([1, 1, 1, 1, 1])                     # crit checks only: no reactive hull roll
    s = apply_damage(gs.get_ship_by_id("t"), sr.hits, crit, gs, attacker_key="b",
                     bypass_hits=sr.bypass_hits)
    assert s["shield_hits"] == 0 and s["hull_hits"] == 5 and crit._idx == 5
    braced = DiceStub([4, 4, 1, 1, 1, 1, 1, 1])          # Brace still saves (4+), then 3 crit checks
    s = apply_damage(gs.get_ship_by_id("t"), 5, braced, gs, target_braced=True, attacker_key="b",
                     bypass_hits=5)
    assert s["brace_saves"] == 2 and s["hull_hits"] == 3 and braced._idx == 8
    hits, bypass = lance_expected(gs.get_ship_by_id("b"), w, gs.get_ship_by_id("t"))
    assert abs(hits - 4.0) < 1e-9 and hits == bypass


def test_no_crew_boards_with_zero():
    from tests.conftest import make_ship
    from src.boarding import resolve_boarding
    b = _blackstone()
    a = make_ship(id="a", player=2, x=66.0, y=60.0)
    gs = make_gs([b, a])
    dice = DiceStub([3] + [1] * 20)                      # the attacker's die only
    resolve_boarding([gs.get_ship_by_id("a")], gs.get_ship_by_id("b"), dice, gs)
    line = next(m for m in gs.log if "Defender:" in str(m))
    assert "Attacker: 3+" in str(line) and "Defender: 0+" in str(line)
