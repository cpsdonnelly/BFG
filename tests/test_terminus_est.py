"""Terminus Est (Imperium p.51): its profile, Hives of Nurgle, Miasma."""
from tests.conftest import make_ship, make_gs
from src.ship_catalog import find_ship_class
from src.models import Ship
from src import hives


def _te(**kw):
    d = find_ship_class("Terminus Est (Death Guard)").to_ship_dict(name="TE", player=1, ship_id="te")
    d.update(dict(x=40.0, y=60.0, heading=0.0), **kw)
    return Ship.from_dict(d)


def test_profile():
    e = find_ship_class("Terminus Est (Death Guard)")
    assert e.playable and e.points_cost == 420
    assert {"ponderous", "miasma", "mark:nurgle", "csm_crew"} <= set(e.special_rules)


def test_hives_place_markers_along_the_path_where_they_hurt_enemies():
    foe = make_ship(id="f", player=2, x=52.0, y=62.0, shields_max=2, hits_max=8,
                    points_value=200)
    gs = make_gs([_te(), foe])
    te = gs.get_ship_by_id("te")
    assert hives.hives(te) == 2
    path = [(40.0, 60.0), (60.0, 60.0)]
    spots = hives.candidates(path)
    best = hives.ai_spots(gs, te, spots, 2)
    assert best and all(abs(x - 52.0) < 4 for x, _y in best)
    hives.after_move(gs, "te", path)
    assert len(gs.blast_markers) == len(best)
    hives.after_move(gs, "te", path)                     # no hives left this turn
    assert len(gs.blast_markers) == len(best) and hives.placed_this_turn(gs, gs.get_ship_by_id("te")) == len(best)
