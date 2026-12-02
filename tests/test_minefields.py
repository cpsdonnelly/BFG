"""Minefields (Rulebook p.67; owner rulings 2026-12-02): an asteroid field
that, in its owner's ordnance phase, detects enemy ships on a 5+ (inside: hit
by a mine at once, a normal mine attack; within 30cm of an edge: a mine placed
touching the edge nearest the ship, moving that same phase); +1 vs All Ahead
Full, -1 vs escorts / Burn Retros / while a blast marker touches it; no
detection of a negative energy veil; D6 blast markers cleared each end phase."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.models import Phenomenon, BlastMarker
from src import minefields as mf


def _field(owner=1, kind="mine", x=50.0, y=50.0):
    return Phenomenon(id="mf1", phenomenon_type="asteroid_field", x=x, y=y, width=10.0,
                      height=10.0, special_rules=["minefield", f"mf_owner:{owner}",
                                                   f"mf_kind:{kind}"])


def _gs(*ships, field=None):
    gs = make_gs(list(ships))
    gs.add_phenomenon(field or _field())
    return gs


def test_outside_detected_places_a_mine_at_the_nearest_edge():
    foe = make_ship(id="e", player=2, x=50.0, y=75.0)             # 20cm above the top edge
    gs = _gs(foe)
    dice = DiceStub([5])
    mf.ordnance_phase(gs, dice, 1)
    assert dice._idx == 1 and len(gs.ordnance) == 1
    m = gs.ordnance[0]
    assert m["owner_player"] == 1 and abs(m["x"] - 50.0) < 1e-6 and abs(m["y"] - 56.0) < 1e-6
    far = make_ship(id="e", player=2, x=50.0, y=90.0)             # 35cm away: not rolled
    gs = _gs(far)
    dice = DiceStub([])
    mf.ordnance_phase(gs, dice, 1)
    assert dice._idx == 0 and gs.ordnance == []


def test_modifiers_and_the_veil():
    esc = make_ship(id="e", player=2, x=50.0, y=70.0, ship_type="escort",
                    special_order="burn_retros")
    gs = _gs(esc)
    mf.ordnance_phase(gs, DiceStub([6]), 1)                       # 6 - 2 = 4: missed
    assert gs.ordnance == []
    aaf = make_ship(id="a", player=2, x=50.0, y=70.0, special_order="all_ahead_full")
    gs = _gs(aaf)
    gs.add_blast_marker(BlastMarker(id="b", x=55.5, y=50.0))      # touching: -1
    mf.ordnance_phase(gs, DiceStub([5]), 1)                       # 5 + 1 - 1 = 5: detected
    assert len(gs.ordnance) == 1
    veil = make_ship(id="v", player=2, x=50.0, y=50.0, special_rules=["negative_energy_veil"])
    gs = _gs(veil)
    dice = DiceStub([])
    mf.ordnance_phase(gs, dice, 1)
    assert dice._idx == 0


def test_inside_is_hit_by_a_mine_with_turrets():
    foe = make_ship(id="e", player=2, x=52.0, y=50.0, turrets=1, hits_max=8, hits_remaining=8,
                    armor_prow="5+", armor_side="5+", shields_max=2)
    gs = _gs(foe)
    # detection 5; the turret's 4 cuts the mine to 4D6; 5, 6, 1, 2: two hits past
    # the shields (mines ignore them); the damage's two crit rolls
    dice = DiceStub([5, 4, 5, 6, 1, 2, 1, 1])
    mf.ordnance_phase(gs, dice, 1)
    assert gs.get_ship_by_id("e").hits_remaining == 6 and gs.ordnance == []
    assert dice._idx == 8


def test_end_phase_clears_markers_touching_it():
    gs = _gs(make_ship(id="e", player=2, x=100.0, y=100.0))
    for i in range(3):
        gs.add_blast_marker(BlastMarker(id=f"b{i}", x=55.5, y=46.0 + 4 * i))
    dice = DiceStub([2])
    mf.end_phase_markers(gs, dice)
    assert len(gs.blast_markers) == 1 and dice._idx == 1


def _unit(cls, player=1, sid="u"):
    from src.ship_catalog import find_ship_class
    e = find_ship_class(cls)
    from src.models import Ship
    d = e.to_ship_dict(cls, player, ship_id=sid)
    return Ship.from_dict(d)


def test_minefield_placed_near_a_feature_outside_wells():
    gs = make_gs([_unit("Minefield"), make_ship(id="e", player=2, x=60.0, y=110.0)])
    gs.scenario_mode = "surprise_attack"
    gs.scenario_attacker = 2
    gs.add_phenomenon(Phenomenon(id="scenario_planet", phenomenon_type="planet_medium",
                                 x=60.0, y=60.0, width=10.0, height=10.0, radius=5.0))
    dice = DiceStub([2, 3])                                   # 10 x 15cm
    mf.deploy_mine_units(gs, dice)
    assert dice._idx == 2 and gs.get_ship_by_id("u") is None
    f = mf.minefields(gs)[0]
    assert (f.width, f.height) == (10.0, 15.0) and mf.owner_of(f) == 1
    # an edge within 15cm of the planet (a gravity well is allowed, owner), not
    # on the planet, between it and the attacker's zone
    pl = next(p for p in gs.get_phenomena() if p.id == "scenario_planet")
    from src.minefields import _rect_circle_gap
    gap = _rect_circle_gap(f.x, f.y, 5.0, 7.5, pl.x, pl.y, pl.radius)
    assert 0 <= gap <= 15.0
    assert mf.spot_ok(gs, 60.0, 47.0, 10.0, 15.0) is False     # over the planet
    assert mf.spot_ok(gs, 60.0, 46.0, 4.0, 4.0)                # in the well: allowed
    # between the planet and the attacker's zone (Surprise Attack: the bottom edge)
    assert f.y < pl.y and abs(f.x - pl.x) <= 10.0


def test_orbital_mines_laid_in_the_well_and_scored_when_removed():
    from src.victory_points import calculate_victory_points
    gs = make_gs([_unit("Orbital Mine", sid="o1"), _unit("Orbital Mine", sid="o2"),
                  make_ship(id="e", player=2, x=60.0, y=110.0)])
    gs.add_phenomenon(Phenomenon(id="p", phenomenon_type="planet_medium", x=60.0, y=60.0,
                                 width=10.0, height=10.0, radius=5.0))
    mf.deploy_mine_units(gs, DiceStub([]))
    assert len(gs.ordnance) == 2 and gs.orbital_mines_laid == {"1": {"n": 2, "vp": 10}}
    for o in gs.ordnance:
        assert 5.0 < ((o["x"] - 60.0) ** 2 + (o["y"] - 60.0) ** 2) ** 0.5 <= 20.0
        # owner: between the objective (none here: its own zone, the bottom) and
        # the enemy's zone (the top), so on that line through the planet's well
        assert abs(o["x"] - 60.0) <= 1e-6
    a, b = gs.ordnance
    assert abs(a["y"] - b["y"]) >= 4.0
    gs.ordnance = gs.ordnance[:1]                              # one removed
    assert calculate_victory_points(gs)[2]["total"] >= 5
    assert mf.orbital_mine_vp(gs, 2) == 5


def test_ai_prices_ending_in_or_near_an_enemy_minefield():
    from src.ai_hazards import minefield_risk_vp
    cru = make_ship(id="c", player=2, x=100.0, y=100.0, hits_max=8, hits_remaining=8,
                    points_value=180, armor_prow="5+", armor_side="5+")
    gs = _gs(cru)
    inside = minefield_risk_vp(cru, 52.0, 50.0, gs)
    near = minefield_risk_vp(cru, 50.0, 62.0, gs)           # 7cm off the edge: in reach
    far_off = minefield_risk_vp(cru, 50.0, 75.0, gs)        # detected, but the mine falls short
    away = minefield_risk_vp(cru, 50.0, 95.0, gs)           # beyond 30cm
    assert inside > 0 and near > 0 and far_off == 0.0 and away == 0.0
    own = _gs(make_ship(id="c", player=1, x=100.0, y=100.0))
    assert minefield_risk_vp(own.get_ship_by_id("c"), 52.0, 50.0, own) == 0.0


def test_high_orbit_defences_between_the_objective_and_the_enemy():
    # owner: stations and platforms in the planet's gravity well, between the
    # objective (the planet) and the enemy's deployment zone
    from src.scenarios import fixed_placements
    st = _unit("Space Station", player=1, sid="st")
    pf = _unit("Orbital Weapons Platform", player=1, sid="pf")
    gs = make_gs([st, pf, make_ship(id="e", player=2, x=60.0, y=110.0)])
    gs.scenario_mode, gs.scenario_attacker = "planetary_assault", 2
    gs.add_phenomenon(Phenomenon(id="assault_planet", phenomenon_type="planet_medium",
                                 x=60.0, y=60.0, width=10.0, height=10.0, radius=5.0))
    fp = fixed_placements(gs)
    assert set(fp) >= {"st", "pf"}
    enemy = mf._zone_centre(gs, 2)
    pl = next(p for p in gs.get_phenomena() if p.id == "assault_planet")
    for sid in ("st", "pf"):
        x, y, _h = fp[sid]
        d = ((x - 60.0) ** 2 + (y - 60.0) ** 2) ** 0.5
        assert 5.0 < d <= pl.gravity_well_radius
        # on the enemy's side of the planet
        assert (x - 60.0) * (enemy[0] - 60.0) + (y - 60.0) * (enemy[1] - 60.0) > 0
    # the scenarios with their own placement keep it
    gs.scenario_mode = "line_breaker"
    assert "st" not in fixed_placements(gs)


def test_orbital_defence_spores_as_antibodies():
    # Xenos p.117: +5pts each to function as Tyranid Antibodies (15cm multi-role
    # fighter / assault boat) instead of phage mines, deployed like orbital mines;
    # outside the hive fleet's launch limit; worth its 10pts when removed (reading)
    from src.ship_catalog import find_ship_class
    from src.ordnance import fleet_craft_slots, ai_craft_to_recall
    e = find_ship_class("Orbital Defence Spores")
    assert [u.name for u in e.upgrades_available] == ["Antibodies"]
    spore = _unit("Orbital Defence Spores", player=2, sid="s1")
    anti = _unit("Orbital Defence Spores", player=2, sid="s2")
    anti.upgrades = ["Antibodies"]
    anti.special_rules = list(anti.special_rules) + ["ods_antibodies"]
    anti.points_value = 10
    gs = make_gs([spore, anti, make_ship(id="e", player=1, x=60.0, y=10.0)])
    gs.add_phenomenon(Phenomenon(id="p", phenomenon_type="planet_medium", x=60.0, y=60.0,
                                 width=10.0, height=10.0, radius=5.0))
    mf.deploy_mine_units(gs, DiceStub([]))
    kinds = sorted((o["ordnance_type"], tuple(sorted(o["special_rules"]))) for o in gs.ordnance)
    mine = next(o for o in gs.ordnance if o["ordnance_type"] == "mine_field")
    craft = next(o for o in gs.ordnance if o["ordnance_type"] != "mine_field")
    assert "phage" in mine["special_rules"] and craft["speed"] == 15
    assert {"antibody", "tyranid", "no_launch_limit"} <= set(craft["special_rules"])
    assert fleet_craft_slots(gs, 2) == 0 and ai_craft_to_recall(gs, 2, 5) == []
    assert len(kinds) == 2
    gs.ordnance = [mine]                                   # the antibodies are gone
    assert mf.orbital_mine_vp(gs, 1) == 10


def test_ai_deploys_out_of_reach_of_enemy_mines():
    from src.deployment import deployment_state
    from src.ai_deployment import ai_deploy_all
    from src.models import OrdnanceMarker
    me = make_ship(id="m", player=1, x=0.0, y=0.0, hits_max=8, hits_remaining=8,
                   points_value=180)
    foe = make_ship(id="f", player=2, x=0.0, y=0.0, hits_max=8, hits_remaining=8,
                    points_value=180)
    gs = make_gs([me, foe])
    # an enemy orbital mine right where player 1 would otherwise deploy (its
    # zone's centre, the bottom 30cm)
    gs.add_ordnance(OrdnanceMarker(id="om", ordnance_type="mine_field", owner_player=2,
                                   launched_by="", x=gs.table_width / 2.0, y=15.0, strength=1,
                                   speed=10, special_rules=["orbital_mine_vp"]))
    assert ai_deploy_all(gs, deployment_state(gs)) == []
    m = gs.get_ship_by_id("m")
    assert ((m.x - gs.table_width / 2.0) ** 2 + (m.y - 15.0) ** 2) ** 0.5 - m.base_radius > 10.0
