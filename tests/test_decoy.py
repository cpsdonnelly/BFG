"""The Decoy / Mimic Drive sub-plot (src/decoy.py)."""
import pytest

from src import decoy as dc
from src import subplots as sp_mod
from tests.conftest import DiceStub, make_gs, make_ship


def _gs():
    own = make_ship(id="a", player=1, faction="imperial_navy_gothic", points_value=180,
                    x=50.0, y=60.0)
    foe = make_ship(id="b", player=2, faction="imperial_navy_gothic", points_value=180,
                    ship_type="cruiser", x=80.0, y=60.0, heading=180.0,
                    weapons=[{"name": "Prow Lance", "weapon_type": "lance", "range_cm": 30,
                              "strength": 2, "arcs": ["front"]}])
    gs = make_gs([own, foe])
    gs.table_width, gs.table_height = 180.0, 120.0
    sp = sp_mod.make("ploys", 5)
    sp_mod.apply_setup(gs, 1, sp, DiceStub([]))
    d = gs.get_ship_by_id("decoy_1")
    d.x, d.y, d.heading = 70.0, 60.0, 0.0
    gs.update_ship(d)
    return gs


def test_the_decoy_is_a_transport_worth_nothing_shown_as_a_cruiser():
    gs = _gs()
    real = gs.get_ship_by_id("decoy_1")
    assert real.hits_max == 1 and real.points_value == 0 and real.speed == 15
    assert not any(r.startswith("transport") for r in real.special_rules)
    cls = dc.disguise_class(real)
    assert cls and real.name == cls and real.squadron_id == ""
    with dc.view(2):                                   # the enemy's view
        seen = gs.get_ship_by_id("decoy_1")
        assert seen.ship_class == cls and seen.hits_max > 1 and seen.points_value > 0
        assert "decoy" not in seen.special_rules
        assert next(s for s in gs.get_ships() if s.id == "decoy_1").ship_class == cls
        assert any(s.id == "decoy_1" and s.ship_class == cls for s in gs.player_ships(1))
        with pytest.raises(RuntimeError):
            gs.update_ship(seen)                       # a disguise never written back
        with dc.true_view():
            assert gs.get_ship_by_id("decoy_1").hits_max == 1
    with dc.view(1):                                   # its owner knows
        assert gs.get_ship_by_id("decoy_1").hits_max == 1
    assert sp_mod.objective_met(gs, 1, won=False) is False


def test_a_capital_ship_firing_at_it_reveals_it_and_meets_the_objective():
    from src import actions
    gs = _gs()
    dice = DiceStub([6, 6])                            # two lance hits on its 1 hit
    with dc.view(2):                                   # fired from inside the AI's view
        actions.fire_weapons(gs, dice, "b", "decoy_1", [0], False)
    assert dice._idx == 2
    d = gs.get_ship_by_id("decoy_1")
    assert dc.REVEALED in d.special_rules
    assert d.is_destroyed                              # resolved on its 1 real hit
    assert sp_mod.objective_met(gs, 1, won=False) is True
    with dc.view(2):
        assert gs.get_ship_by_id("decoy_1").hits_max == 1   # no longer disguised


def test_ai_methods_run_in_their_players_view():
    class _AI:
        def __init__(self, player):
            self.player = player

        def look(self, gs):
            return gs.get_ship_by_id("decoy_1").hits_max
    dc.ai_views(_AI)
    gs = _gs()
    assert _AI(2).look(gs) > 1 and _AI(1).look(gs) == 1
    assert dc.viewer() is None
