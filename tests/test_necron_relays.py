"""Necron Power Relays Damaged (Appendix 3, results 2 / 3): a damaged port /
starboard relay stops the ship's lightning arcs and particle whips firing at
targets in that arc until repaired; other weapons are unaffected."""
from tests.conftest import make_ship
from src.combat import check_weapon_in_arc

ARC = {"name": "Lightning Arc", "weapon_type": "battery", "lightning_arc": True,
       "arcs": ["left", "front", "right"], "range_cm": 30, "strength": 6}
WHIP = {"name": "Particle Whip", "weapon_type": "lance", "particle_whip": True,
        "arcs": ["left", "front", "right"], "range_cm": 30, "strength": 2}
GUN = {"name": "Battery", "weapon_type": "battery", "arcs": ["left", "front", "right"],
       "range_cm": 30, "strength": 6}


def _spots(ship):
    """A point in each of the ship's arcs."""
    out = {}
    for x, y in ((20, 0), (-20, 0), (0, 20), (0, -20)):
        out[ship.get_target_arc(ship.x + x, ship.y + y).value] = (ship.x + x, ship.y + y)
    return out


def test_port_relays_block_the_port_arc_only():
    n = make_ship(id="n", heading=0.0, special_rules=["necron"],
                  critical_damage=[{"crit_type": "port_relays"}])
    p = _spots(n)
    for w in (ARC, WHIP):
        assert not check_weapon_in_arc(n, w, *p["left"])
        assert check_weapon_in_arc(n, w, *p["front"]) and check_weapon_in_arc(n, w, *p["right"])
    assert check_weapon_in_arc(n, GUN, *p["left"])          # not a lightning arc / whip


def test_starboard_relays_and_repair():
    n = make_ship(id="n", heading=0.0, special_rules=["necron"],
                  critical_damage=[{"crit_type": "starboard_relays"}])
    p = _spots(n)
    assert not check_weapon_in_arc(n, ARC, *p["right"]) and check_weapon_in_arc(n, ARC, *p["left"])
    n.critical_damage = []                                   # repaired
    assert check_weapon_in_arc(n, ARC, *p["right"])


# ── Escalating Threat: the starting alert level (Xenos p.39) ───────────────
from tests.conftest import make_gs, DiceStub      # noqa: E402
from src.necrons import raise_alert               # noqa: E402


def _table(enemy_class="Murder Class Cruiser", enemy_pts=300):
    nec = make_ship(id="n", player=1, hits_max=8, points_value=250, shields_max=0,
                    special_rules=["necron", "reactive_hull:6"])
    foe = make_ship(id="f", player=2, ship_class=enemy_class, points_value=enemy_pts)
    return make_gs([nec, foe])


def test_starting_alert_counts_a_hostile_special():
    assert raise_alert(_table(enemy_pts=200), 1) == 1                  # smaller enemy
    assert raise_alert(_table(enemy_pts=300), 1) == 3                  # more points: +2
    assert raise_alert(_table("The Planet Killer", 300), 1) == 4       # and +1


def test_a_hit_before_the_first_awakening_starts_from_the_starting_level():
    from src.combat import apply_damage
    gs = _table(enemy_pts=300)                     # starts at 3
    dice = DiceStub([2, 1])                        # reactive hull save fails, no crit
    apply_damage(gs.get_ship_by_id("n"), 1, dice, gs)
    assert gs.necron_alert["1"] == 4 and dice._idx == 2      # 3 + 1, not 1 + 1
