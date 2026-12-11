"""Tests for src/combat.py — pure helper functions."""
from tests.conftest import make_ship
from src.combat import check_weapon_in_arc, check_weapon_in_range


# ── check_weapon_in_arc ───────────────────────────────────────────────────────

def _ship(heading=0):
    return make_ship(x=0, y=0, heading=heading)


def test_front_arc_weapon_on_target_ahead():
    s = _ship(heading=0)  # heading east
    weapon = {"arcs": ["front"], "range_cm": 60}
    # Target due east of ship → front arc
    assert check_weapon_in_arc(s, weapon, 30, 0)


def test_front_arc_weapon_misses_target_abeam():
    s = _ship(heading=0)
    weapon = {"arcs": ["front"], "range_cm": 60}
    # Target due north → left arc, not front
    assert not check_weapon_in_arc(s, weapon, 0, 30)


def test_port_weapon_on_target_to_port():
    s = _ship(heading=0)  # heading east; north = port
    weapon = {"arcs": ["left"], "range_cm": 45}
    assert check_weapon_in_arc(s, weapon, 0, 30)


def test_port_weapon_misses_starboard_target():
    s = _ship(heading=0)
    weapon = {"arcs": ["left"], "range_cm": 45}
    # Target south of ship → right (starboard) arc
    assert not check_weapon_in_arc(s, weapon, 0, -30)


def test_multi_arc_weapon_hits_either_arc():
    s = _ship(heading=0)
    weapon = {"arcs": ["left", "front", "right"], "range_cm": 60}
    assert check_weapon_in_arc(s, weapon, 30, 0)    # front
    assert check_weapon_in_arc(s, weapon, 0, 30)    # left
    assert check_weapon_in_arc(s, weapon, 0, -30)   # right


def test_multi_arc_weapon_misses_rear():
    s = _ship(heading=0)
    weapon = {"arcs": ["left", "front", "right"], "range_cm": 60}
    assert not check_weapon_in_arc(s, weapon, -30, 0)  # rear


def test_empty_arcs_means_no_restriction():
    # Launch bays and torpedoes often have no arc restriction
    s = _ship()
    weapon = {"arcs": [], "range_cm": 30}
    assert check_weapon_in_arc(s, weapon, 0, 30)
    assert check_weapon_in_arc(s, weapon, -30, 0)


def test_arc_check_respects_ship_heading():
    # Ship heading north (90°), target is east → right (starboard) arc
    s = _ship(heading=90)
    weapon = {"arcs": ["right"], "range_cm": 60}
    assert check_weapon_in_arc(s, weapon, 30, 0)


# ── check_weapon_in_range ─────────────────────────────────────────────────────

def test_target_within_range():
    s = make_ship(x=0, y=0)
    weapon = {"range_cm": 45}
    assert check_weapon_in_range(s, weapon, 30, 0)


def test_target_at_exact_range():
    s = make_ship(x=0, y=0)
    weapon = {"range_cm": 30}
    assert check_weapon_in_range(s, weapon, 30, 0)


def test_target_beyond_range():
    s = make_ship(x=0, y=0)
    weapon = {"range_cm": 30}
    assert not check_weapon_in_range(s, weapon, 40, 0)


def test_zero_range_means_no_restriction():
    # Torpedoes/launch bays stored with range_cm=0 have no direct-fire range check
    s = make_ship(x=0, y=0)
    weapon = {"range_cm": 0}
    assert check_weapon_in_range(s, weapon, 200, 0)


def test_range_measured_from_ship_position():
    # Ship at (50, 50); target at (80, 50); distance = 30
    s = make_ship(x=50, y=50)
    weapon = {"range_cm": 30}
    assert check_weapon_in_range(s, weapon, 80, 50)
    assert not check_weapon_in_range(s, weapon, 81, 50)


def test_crit_table_dispatch_keeps_special_table_priority():
    from src.tables import TORMENTOR_CRITICAL_HITS, crit_table_for
    ship = make_ship(special_rules=["station_quadrant_crits", "tormentor_crits"])
    assert crit_table_for(ship) is TORMENTOR_CRITICAL_HITS


def test_critical_tables_carry_leadership_loss_effects():
    from src.combat import apply_crit_effects
    from src.tables import (DARK_ELDAR_CRITICAL_HITS, ELDAR_CRITICAL_HITS,
                            TORMENTOR_CRITICAL_HITS)
    from tests.conftest import make_gs

    for table in (ELDAR_CRITICAL_HITS, DARK_ELDAR_CRITICAL_HITS, TORMENTOR_CRITICAL_HITS):
        ship = make_ship(leadership=8)
        apply_crit_effects(ship, table[2], make_gs([ship]))
        assert table[2]["ld_loss"] == 1
        assert ship.leadership == 7


def test_critical_tables_carry_removed_rule_effects():
    from src.combat import apply_crit_effects
    from src.tables import (DARK_ELDAR_CRITICAL_HITS, ELDAR_CRITICAL_HITS,
                            TORMENTOR_CRITICAL_HITS)
    from tests.conftest import make_gs

    for table, rule in ((ELDAR_CRITICAL_HITS, "holofield"),
                        (DARK_ELDAR_CRITICAL_HITS, "shadowfield"),
                        (TORMENTOR_CRITICAL_HITS, "shadowfield")):
        ship = make_ship(special_rules=[rule])
        entry = table[10]
        apply_crit_effects(ship, entry, make_gs([ship]))
        assert entry["remove_special_rule"] == rule
        assert rule not in ship.special_rules


def test_critical_tables_carry_commander_loss_effects():
    from src.combat import apply_crit_effects
    from src.tables import (CRITICAL_HITS, DARK_ELDAR_CRITICAL_HITS, ELDAR_CRITICAL_HITS,
                            NECRON_CRITICAL_HITS, TORMENTOR_CRITICAL_HITS,
                            TYRANID_CRITICAL_HITS)
    from tests.conftest import make_gs

    tables = (CRITICAL_HITS, DARK_ELDAR_CRITICAL_HITS, ELDAR_CRITICAL_HITS,
              NECRON_CRITICAL_HITS, TORMENTOR_CRITICAL_HITS, TYRANID_CRITICAL_HITS)
    for table in tables:
        ship = make_ship()
        entry = table[9]
        apply_crit_effects(ship, entry, make_gs([ship]))
        assert entry["commander_slain"]
        assert "commander_slain" in ship.special_rules


def test_bridge_smashed_effects_are_table_data():
    from src.combat import apply_crit_effects
    from src.tables import CRITICAL_HITS, TORMENTOR_CRITICAL_HITS
    from tests.conftest import make_gs

    for table in (CRITICAL_HITS, TORMENTOR_CRITICAL_HITS):
        entry = table[9]
        ordinary = make_ship(leadership=8)
        assert not apply_crit_effects(ordinary, entry, make_gs([ordinary]))
        assert ordinary.leadership == 5

        demiurg = make_ship(hits_remaining=2, leadership=8,
                            special_rules=["demiurg_commerce"])
        assert not apply_crit_effects(demiurg, entry, make_gs([demiurg]))
        assert demiurg.hits_remaining == 1 and demiurg.leadership == 8
