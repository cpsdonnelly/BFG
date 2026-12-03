"""High orbit free turns (core s.41): a free turn towards the planet's centre
(up to 45 degrees, or until facing it) when a ship begins and/or ends its move
in a gravity well; no minimum distance, even on Lock On or All Ahead Full."""
from tests.conftest import make_ship, make_gs, make_phenomenon
from src.movement import validate_movement, MoveCommand


def _setup(**kw):
    # planet at (100, 60), gravity well 25cm: a ship at (80, 60) is in it; the
    # centre lies straight along +x, i.e. 90 deg to the right of a ship heading
    # 90 (north)
    s = make_ship(id="s", x=80.0, y=60.0, heading=90.0, speed=20, turn_angle=45, **kw)
    gs = make_gs([s])
    gs.add_phenomenon(make_phenomenon("planet_small", x=100.0, y=60.0))
    return gs, gs.get_ship_by_id("s")


def test_start_turn_towards_the_centre_is_free():
    gs, s = _setup()
    r = validate_movement(s, [MoveCommand("turn_right", 45), MoveCommand("forward", 20)], "")
    assert r.valid and r.turns_used == 0 and round(r.final_heading) == 45
    away = validate_movement(s, [MoveCommand("turn_left", 45), MoveCommand("forward", 20)], "")
    assert not away.valid                                   # not towards the centre: no free turn
    too_far = validate_movement(s, [MoveCommand("turn_right", 60), MoveCommand("forward", 20)], "")
    assert not too_far.valid


def test_free_turn_even_on_lock_on_and_at_the_end():
    gs, s = _setup()
    r = validate_movement(s, [MoveCommand("turn_right", 30), MoveCommand("forward", 12)],
                          "lock_on")
    assert r.valid and round(r.final_heading) == 60
    # ends in the well (moved 10cm north to (80, 70)): a turn towards the centre
    end = validate_movement(s, [MoveCommand("forward", 10), MoveCommand("turn_right", 45)], "lock_on")
    assert end.valid and round(end.final_heading) == 45


def test_outside_a_gravity_well_no_free_turn():
    s = make_ship(id="s", x=20.0, y=60.0, heading=90.0, speed=20, turn_angle=45)
    make_gs([s])
    r = validate_movement(s, [MoveCommand("turn_right", 45), MoveCommand("forward", 20)], "")
    assert not r.valid
