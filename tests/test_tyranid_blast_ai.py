"""The AI's value of a Tyranid bio-ship's death (To do 19; Xenos p.107):
a biological eruption is a gunnery attack at firepower = its starting hits
that shields stop; a bio-plasma detonation is half its starting hits as 4+
shots (a 6 beyond 15cm) that shields don't stop; neither sweeps ordnance."""
import pytest

from tests.conftest import make_ship, make_gs
from src.ai_hazards import (blast_hull_pmf, blast_kinds, death_explosion_vp, hulk_shot_vp,
                            ship_blast_pmf)
from src.tables import get_gunnery_column, lookup_gunnery_dice


def test_blast_kinds_by_table():
    hive = make_ship(id="t", player=2, special_rules=["tyranid"])
    assert blast_kinds(hive) == [(5 / 36, "eruption"), (1 / 36, "detonation")]
    imp = make_ship(id="i", player=2)
    assert blast_kinds(imp) == [(9 / 36, "plasma"), (1 / 36, "warp")]


def test_detonation_ignores_shields_and_needs_a_six_beyond_15cm():
    near = blast_hull_pmf("detonation", 12, 10.0, shields=3)
    far = blast_hull_pmf("detonation", 12, 16.0, shields=3)
    assert len(near) == 7                      # 6 shots, no shields taken off
    assert sum(k * q for k, q in enumerate(near)) == pytest.approx(3.0)
    assert sum(k * q for k, q in enumerate(far)) == pytest.approx(1.0)


def test_eruption_is_a_gunnery_attack_past_the_shields():
    n = lookup_gunnery_dice(12, get_gunnery_column("capital", "abeam"))
    pmf = blast_hull_pmf("eruption", 12, 5.0, shields=0, ttype="capital", aspect="abeam",
                         armour=5)
    assert sum(k * q for k, q in enumerate(pmf)) == pytest.approx(n / 3)
    shielded = blast_hull_pmf("eruption", 12, 5.0, shields=2, ttype="capital",
                              aspect="abeam", armour=5)
    assert sum(shielded) == pytest.approx(1.0) and len(shielded) == max(0, n - 2) + 1


def test_ship_blast_reads_the_target_aspect_and_armour():
    # the blast is off the target's prow: closing, prow Armour
    tgt = make_ship(id="e", player=1, x=0.0, y=0.0, heading=0.0, armor_prow="6+",
                    armor_side="4+", shields_max=0)
    pmf = ship_blast_pmf("eruption", 8, (10.0, 0.0), tgt, 0)
    n = lookup_gunnery_dice(8, get_gunnery_column("capital", "closing"))
    assert sum(k * q for k, q in enumerate(pmf)) == pytest.approx(n / 6)


def test_tyranid_death_value_and_hulk():
    hive = make_ship(id="t", player=2, x=6.0, y=0.0, hits_max=12, hits_remaining=1,
                     special_rules=["tyranid"], points_value=300)
    ours = make_ship(id="o", player=1, x=0.0, y=0.0, shields_max=4, points_value=200)
    gs = make_gs([hive, ours])
    assert death_explosion_vp(hive, gs, 1) < 0          # it hurts us next to it
    h = make_ship(id="h", player=2, x=20.0, y=0.0, hits_max=12, hits_remaining=0,
                  status="drifting_hulk", special_rules=["tyranid"], shields_max=0)
    e = make_ship(id="e", player=2, x=24.0, y=3.0, shields_max=1, points_value=180)
    assert hulk_shot_vp(h, make_gs([h, e]), 1) > 0
