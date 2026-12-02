"""The Dark Eldar Mimic Engine (Xenos p.4): until the end of the first game turn a
Dark Eldar ship more than 30cm from every enemy can't be targeted; attacking,
turrets or launching reveal it; no effect against Necrons or Tyranids."""
from src.dark_eldar import mimic_hidden, mimic_reveal
from tests.conftest import make_ship, make_gs


def _gs(dist=40.0, enemy_rules=None):
    de = make_ship(id="d", player=2, x=0.0, y=0.0, special_rules=["dark_eldar"])
    foe = make_ship(id="f", player=1, x=dist, y=0.0, special_rules=enemy_rules or [])
    return make_gs([de, foe])


def test_hidden_far_from_enemies_in_the_first_game_turn():
    gs = _gs()
    gs.turn_number = 1
    assert mimic_hidden(gs, gs.get_ship_by_id("d"), 1)
    gs.turn_number = 2
    assert mimic_hidden(gs, gs.get_ship_by_id("d"), 1)    # still game turn 1 (IGOUGO)
    gs.turn_number = 3
    assert not mimic_hidden(gs, gs.get_ship_by_id("d"), 1)


def test_close_revealed_or_against_necrons_it_doesnt_hide():
    gs = _gs(dist=25.0)
    gs.turn_number = 1
    assert not mimic_hidden(gs, gs.get_ship_by_id("d"), 1)
    gs = _gs()
    gs.turn_number = 1
    mimic_reveal(gs, "d")
    assert not mimic_hidden(gs, gs.get_ship_by_id("d"), 1)
    gs = _gs(enemy_rules=["tyranid"])
    gs.turn_number = 1
    assert not mimic_hidden(gs, gs.get_ship_by_id("d"), 1)


def test_launching_reveals_it():
    gs = _gs()
    d = gs.get_ship_by_id("d")
    d.mark_launched("craft")
    assert "mimic_revealed" in d.special_rules


def test_a_human_launch_at_a_hidden_ship_is_barred_unless_another_enemy_is_first():
    from src.dark_eldar import mimic_launch_blocked
    gs = _gs(dist=40.0)
    gs.turn_number = 1
    foe = gs.get_ship_by_id("f")
    de = gs.get_ship_by_id("d")
    import math
    at = math.degrees(math.atan2(de.y - foe.y, de.x - foe.x))
    assert mimic_launch_blocked(gs, foe, at) == de.name
    assert mimic_launch_blocked(gs, foe, at + 90) is None        # nothing on that path
    gs.turn_number = 3
    assert mimic_launch_blocked(gs, foe, at) is None             # after game turn 1


def test_another_enemy_first_within_30cm_allows_the_launch():
    # booklet update 63 (C1): "a different enemy target within 30cm" of the
    # launching ship, met first on the path
    from src.dark_eldar import mimic_launch_blocked
    de = make_ship(id="d", player=2, x=0.0, y=0.0, special_rules=["dark_eldar"])
    near = make_ship(id="s", player=2, x=75.0, y=0.0)            # no mimic engine
    foe = make_ship(id="f", player=1, x=100.0, y=0.0, heading=180.0)
    gs = make_gs([de, near, foe])
    gs.turn_number = 1
    assert mimic_launch_blocked(gs, gs.get_ship_by_id("f"), 180.0) is None
    far = make_ship(id="s", player=2, x=50.0, y=0.0)             # met first, but 50cm off
    gs = make_gs([de, far, foe])
    gs.turn_number = 1
    assert mimic_launch_blocked(gs, gs.get_ship_by_id("f"), 180.0) == de.name
