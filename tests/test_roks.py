"""Ork Rok (Xenos p.72) and Kroot Warsphere (Xenos p.98): movement and damage."""
from tests.conftest import make_gs, DiceStub
from src.ship_catalog import get_ship_class
from src.models import Ship
from src.movement import get_effective_speed, validate_movement, MoveCommand, command_check_ld


def _rok(name="Ork Rok", faction="orks", **kw):
    d = get_ship_class(faction, name).to_ship_dict(name="r", player=1, ship_id="r")
    d.update(x=60.0, y=60.0, heading=0.0, leadership=7, **kw)
    return Ship.from_dict(d)


def test_both_are_playable_with_the_rok_rules():
    for name, fac in (("Ork Rok", "orks"), ("Kroot Warsphere", "tau_kororvesh")):
        e = get_ship_class(fac, name)
        assert e.playable and "rok_movement" in e.special_rules and e.turn_angle == 0


def test_moves_exactly_ten_straight_never_slowed():
    r = _rok()
    assert get_effective_speed(r, "") == (10, 10)
    assert get_effective_speed(r, "all_ahead_full", 7) == (10, 10)   # AAF: a drift instead
    crippled = _rok(hits_remaining=3)
    assert crippled.is_crippled and crippled.effective_speed == 10
    assert not validate_movement(r, [MoveCommand("forward", 6)], "").valid
    assert not validate_movement(r, [MoveCommand("forward", 5), MoveCommand("turn_left", 20),
                                     MoveCommand("forward", 5)], "").valid
    assert validate_movement(r, [MoveCommand("forward", 10)], "").valid


def test_all_ahead_full_passes_and_rolls_2d6():
    from src.movement import aaf_bonus_dice
    w = _rok("Kroot Warsphere", "tau_kororvesh")
    assert command_check_ld(w, "all_ahead_full")["auto"] == "pass"
    assert aaf_bonus_dice(w) == 2


def test_drift_moves_and_turns_at_ten_or_more():
    from src.roks import drift
    gs = make_gs([_rok()])
    drift(gs, "r", 90.0, 7)
    r = gs.get_ship_by_id("r")
    assert (round(r.x, 6), round(r.y, 6), r.heading) == (60.0, 67.0, 0.0)
    drift(gs, "r", 180.0, 10)
    r = gs.get_ship_by_id("r")
    assert round(r.x, 6) == 50.0 and r.heading == 180.0


def test_crits_are_damage_and_it_breaks_into_four_blast_markers():
    from src.combat import apply_damage, uses_crit_table, resolve_catastrophic
    gs = make_gs([_rok()])
    assert not uses_crit_table(gs.get_ship_by_id("r"))
    dice = DiceStub([6])                      # one hit, its crit check a 6: +1 damage
    apply_damage(gs.get_ship_by_id("r"), 1, dice, gs, ignores_shields=True)
    assert gs.get_ship_by_id("r").hits_remaining == 6 and dice._idx == 1
    r = gs.get_ship_by_id("r")
    r.hits_remaining = 0
    gs.update_ship(r)
    assert resolve_catastrophic(gs.get_ship_by_id("r"), DiceStub([]), gs) == "escort_destroyed"
    assert len(gs.blast_markers) == 4


def test_warsphere_troops_double_to_twenty():
    from src.boarding import troop_rating
    w = _rok("Kroot Warsphere", "tau_kororvesh")
    assert troop_rating(w, grappled=True) == 20          # 10 hits doubled
    w.hits_remaining = 6
    assert troop_rating(w, grappled=True) == 12


def test_ai_picks_a_drift():
    from tests.test_ai_move_candidates import _ai
    from tests.conftest import make_ship
    r = _rok()
    foe = make_ship(id="f", player=2, x=100.0, y=60.0)
    ai, gs = _ai([r, foe])
    d = ai.rok_drift_choice(gs.get_ship_by_id("r"), 8)
    assert 0.0 <= d < 360.0


def test_warsphere_scalable_profile():
    from src.booklet_options import ship_option_errors
    e = get_ship_class("tau_kororvesh", "Kroot Warsphere")
    d = e.to_ship_dict(name="w", player=1, upgrades=["Warsphere: 14 hits",
                                                       "Warsphere: battery range 45cm"])
    assert d["hits_max"] == 14 and d["points_value"] == 145 + 40 + 25
    assert d["weapons"][0]["strength"] == 16 and d["weapons"][0]["range_cm"] == 45
    small = e.to_ship_dict(name="s", player=1, upgrades=["Warsphere: 7 hits"])
    assert small["hits_max"] == 7 and small["weapons"][0]["strength"] == 9
    assert small["points_value"] == 115
    assert ship_option_errors(e, ["Warsphere: 7 hits", "Warsphere: +1 Shield"])
    assert ship_option_errors(e, ["Warsphere: 7 hits", "Warsphere: 12 hits"])
    assert not ship_option_errors(e, ["Warsphere: 12 hits", "Warsphere: +1 Turret"])
