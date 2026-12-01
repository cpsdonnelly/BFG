"""Living Barrier (Xenos p.108): a Tyranid capital ship behind the base of a ship
with the rule within 15cm may be fired on only after a passed target priority
test at -1 Ld."""
from src.movement import command_check_ld
from src.tyranids import living_barrier
from tests.conftest import make_ship, make_gs


def _scene(drone_y=0.0, drone_x=10.0):
    hive = make_ship(id="h", player=2, x=20.0, y=0.0, special_rules=["tyranid"],
                     ship_type="cruiser")
    drone = make_ship(id="d", player=2, x=drone_x, y=drone_y, ship_type="escort",
                      special_rules=["tyranid", "living_barrier"])
    shooter = make_ship(id="s", player=1, x=-20.0, y=0.0, leadership=8)
    return make_gs([hive, drone, shooter])


def test_a_drone_between_shooter_and_hive_ship_shields_it():
    gs = _scene()
    s, h = gs.get_ship_by_id("s"), gs.get_ship_by_id("h")
    assert living_barrier(gs, s, h)
    # off the line of fire, or more than 15cm from the target: no barrier
    gs2 = _scene(drone_y=12.0)
    assert not living_barrier(gs2, gs2.get_ship_by_id("s"), gs2.get_ship_by_id("h"))
    gs3 = _scene(drone_x=-10.0)                  # 30cm from the hive ship
    assert not living_barrier(gs3, gs3.get_ship_by_id("s"), gs3.get_ship_by_id("h"))
    # escorts aren't protected, only capital ships
    assert not living_barrier(gs, s, gs.get_ship_by_id("d"))


def test_the_test_is_taken_at_minus_one():
    gs = _scene()
    s = gs.get_ship_by_id("s")
    base = command_check_ld(s, "target_priority", gs)["needed"]
    assert command_check_ld(s, "target_priority", gs, ld_mod=-1)["needed"] == base - 1


def test_a_spore_cloud_in_contact_counts_as_a_blast_marker():
    """Xenos p.103: an enemy ship in contact with a Tyranid vessel's base
    treats the whole base as a blast marker (shields, Ld, speed, shooting)."""
    from src.geometry import count_blast_markers_touching, current_shields
    from src.optional_rules import set_ship_source
    hive = make_ship(id="h", player=2, x=0.0, y=0.0, special_rules=["tyranid", "spore_cloud"])
    near = make_ship(id="n", player=1, x=hive.base_radius * 2 - 0.1, y=0.0, shields_max=2)
    far = make_ship(id="f", player=1, x=30.0, y=0.0, shields_max=2)
    gs = make_gs([hive, near, far])
    set_ship_source(gs.get_ships)
    try:
        n, f = gs.get_ship_by_id("n"), gs.get_ship_by_id("f")
        assert count_blast_markers_touching(n, []) == 1
        assert current_shields(n, []) == 1
        assert count_blast_markers_touching(f, []) == 0
        # the Tyranid ship itself isn't affected by its own cloud
        assert count_blast_markers_touching(gs.get_ship_by_id("h"), []) == 0
    finally:
        set_ship_source(None)
