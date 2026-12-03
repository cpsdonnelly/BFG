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


# ── Power conservation, reinforcements, Without a Trace (Xenos p.39) ───────
def _nec(**kw):
    base = dict(id="n", player=1, hits_max=8, points_value=275, shields_max=0,
                special_rules=["necron", "reactive_hull:5"])
    base.update(kw)
    return make_ship(**base)


def test_conserving_ship_phases_out_instead_of_becoming_a_hulk():
    from src.combat import resolve_catastrophic
    gs = make_gs([_nec(hits_remaining=0), _nec(id="a", hits_remaining=0,
                                               special_rules=["necron", "necron_awake"])])
    dice = DiceStub([5, 5])                   # 2D6 5: drifting hulk, twice
    assert resolve_catastrophic(gs.get_ship_by_id("n"), dice, gs) == "phased_out"
    assert gs.get_ship_by_id("n").status == "destroyed"
    assert resolve_catastrophic(gs.get_ship_by_id("a"), dice, gs) == "drifting_hulk"
    assert dice._idx == 2


def test_reinforcements_after_the_first_game_turn_arrive_awake():
    from src.scenarios import place_arrival_at
    gs = make_gs([_nec(id="r1"), _nec(id="r2"), _nec(id="e", ship_type="escort")])
    gs.turn_number = 2                        # player 2's first turn: still game turn 1
    place_arrival_at(gs, [gs.get_ship_by_id("r1")], "left")
    assert "necron_awake" not in gs.get_ship_by_id("r1").special_rules
    gs.turn_number = 3
    place_arrival_at(gs, [gs.get_ship_by_id("r2"), gs.get_ship_by_id("e")], "left")
    assert "necron_awake" in gs.get_ship_by_id("r2").special_rules
    assert "necron_awake" not in gs.get_ship_by_id("e").special_rules   # escorts never


def test_necrons_may_target_their_own_hulks_and_it_raises_no_alert():
    from src.necrons import own_hulks_for
    from src.combat import apply_damage
    hulk = _nec(id="h", status="drifting_hulk", hits_remaining=0,
                special_rules=["necron", "reactive_hull:5", "necron_awake"])
    gs = make_gs([_nec(id="s", special_rules=["necron", "necron_awake"]), hulk,
                  make_ship(id="x", player=2)])
    assert [s.id for s in own_hulks_for(gs, gs.get_ship_by_id("s"))] == ["h"]
    assert own_hulks_for(gs, gs.get_ship_by_id("x")) == []
    gs.necron_alert = {"1": 2}
    # a hit on the hulk: its reactive hull save fails (1), it rolls on the
    # Catastrophic Damage table again (2D6 5: still a drifting hulk)
    dice = DiceStub([1, 5])
    apply_damage(gs.get_ship_by_id("h"), 1, dice, gs, attacker_key="s")
    assert gs.necron_alert["1"] == 2 and dice._idx == 2


def test_lightning_arc_closest_in_each_arc_needs_no_priority_test():
    """Xenos p.40: a multi-arc lightning arc may split its fire between its
    arcs with no target priority test, at the closest valid target in each."""
    from src.necrons import lightning_arc_free
    n = make_ship(id="n", player=1, x=50.0, y=50.0, heading=0.0, special_rules=["necron"])
    probe = {}
    for name, (dx, dy) in {"a": (25, 0), "b": (0, 15), "c": (0, 28)}.items():
        probe[name] = make_ship(id=name, player=2, x=50.0 + dx, y=50.0 + dy)
    gs = make_gs([n] + list(probe.values()))
    ship = gs.get_ship_by_id("n")
    arc_of = {k: ship.get_target_arc(v.x, v.y).value for k, v in probe.items()}
    assert arc_of["a"] == "front" and arc_of["b"] == arc_of["c"] != "front"
    t = {k: gs.get_ship_by_id(k) for k in probe}
    assert lightning_arc_free(gs, ship, ARC, t["a"])          # closest in the front arc
    assert lightning_arc_free(gs, ship, ARC, t["b"])          # closest in its side arc
    assert not lightning_arc_free(gs, ship, ARC, t["c"])      # not the closest there
    assert not lightning_arc_free(gs, ship, GUN, t["a"])      # only lightning arcs


# ── Splitting a lightning arc: Tesla Pylons and the AI's split ─────────────
ARC20 = dict(ARC, strength=20)


def _arc_table(rules=("necron",), weapon=ARC20):
    n = make_ship(id="n", player=1, x=60.0, y=60.0, heading=0.0, hits_max=8,
                  special_rules=list(rules), weapons=[dict(weapon)])
    front = make_ship(id="f", player=2, x=80.0, y=60.0, hits_max=6, hits_remaining=2,
                      shields_max=1, points_value=150)
    side = make_ship(id="s", player=2, x=60.0, y=78.0, hits_max=6, hits_remaining=2,
                     shields_max=1, points_value=150)
    return make_gs([n, front, side])


def test_tesla_pylons_split_equally_and_lose_an_empty_arc():
    from src.necrons import tesla_plan, tesla_pylons
    gs = _arc_table(("necron", "tesla_pylons"))
    n = gs.get_ship_by_id("n")
    assert tesla_pylons(n, ARC20) and not tesla_pylons(n, GUN)
    plan = {t.id: fp for t, fp in tesla_plan(gs, n, ARC20, 20)}
    assert plan == {"f": 10, "s": 10}         # 20 + 50% = 30, 10 an arc; the empty arc's lost


def test_fire_split_fires_one_attack_per_share(monkeypatch):
    from src import actions
    calls = []
    monkeypatch.setattr(actions, "fire_weapons",
                        lambda gs, dice, sid, tid, w, lock, **k: calls.append((tid, k["pools"])))
    gs = _arc_table()
    actions.fire_split(gs, DiceStub([]), "n", 0, [("f", 12), ("s", 8)], False)
    assert calls == [("f", [12]), ("s", [8])]


def test_ai_splits_a_lightning_arc_when_two_arcs_each_hold_a_kill():
    from tests.test_ai_move_candidates import _ai
    gs0 = _arc_table()
    ai, gs = _ai(gs0.get_ships())
    plan = ai._lightning_plan(gs.get_ship_by_id("n"), ARC20, 0)
    assert plan and {t.id for t, _fp in plan} == {"f", "s"}
    assert sum(fp for _t, fp in plan) == 20


def test_tesla_share_in_estimates():
    from src.necrons import tesla_share_weapon
    t = make_ship(id="t", special_rules=["necron", "tesla_pylons"])
    assert tesla_share_weapon(t, ARC20)["strength"] == 10       # 30 over three arcs
    assert tesla_share_weapon(t, GUN) is GUN
    assert tesla_share_weapon(make_ship(id="p"), ARC20) is ARC20


def test_ai_shoots_its_own_hulk_sitting_among_enemies():
    """Xenos p.39: a Necron ship may fire on its own hulk after a passed target
    priority test; worth it when the hulk's Catastrophic re-roll is likely to
    blow up among enemy ships (ai_hazards.hulk_shot_vp) and nothing better is
    in reach."""
    from tests.test_ai_move_candidates import _ai
    gun = dict(GUN, range_cm=27)
    me = _nec(id="me", x=60.0, y=60.0, heading=0.0, weapons=[gun],
              special_rules=["necron", "necron_awake"])
    hulk = _nec(id="h", x=85.0, y=60.0, status="drifting_hulk", hits_remaining=0, hits_max=12,
                special_rules=["necron", "reactive_hull:4", "necron_awake"])
    foes = [make_ship(id=f"e{i}", player=2, x=92.0, y=56.0 + 8 * i, hits_max=6, hits_remaining=2,
                      points_value=180) for i in range(2)]
    ai, gs = _ai([me, hulk] + foes)
    assert ai._hulk_shot(gs.get_ship_by_id("me"), gun).id == "h"


def test_only_necrons_and_mechanicus_fire_on_their_own_hulks():
    """Necrons (Xenos p.39) and Mechanicus (Sacred Technology): friendly hulks
    of their own kind only; no other faction."""
    from src.necrons import own_hulks_for
    mech = make_ship(id="m", player=1, faction="adeptus_mechanicus")
    mhulk = make_ship(id="mh", player=1, faction="adeptus_mechanicus", status="drifting_hulk",
                      hits_remaining=0)
    navy = make_ship(id="n", player=1)
    nhulk = make_ship(id="nh", player=1, status="drifting_hulk", hits_remaining=0)
    gs = make_gs([mech, mhulk, navy, nhulk])
    assert [s.id for s in own_hulks_for(gs, gs.get_ship_by_id("m"))] == ["mh"]
    assert own_hulks_for(gs, gs.get_ship_by_id("n")) == []      # not by non-Mechanicus


def test_leaving_moves_the_enemys_guns_onto_the_rest_of_the_fleet():
    """disengage_gain: the guns that would fire at a ship that leaves pick
    other targets (ai_hazards.shifted_fire_loss); alone, nothing shifts."""
    from src.ai_hazards import shifted_fire_loss, disengage_gain
    big = dict(GUN, strength=12, range_cm=45, arcs=["front", "left", "right", "rear"])
    foe = make_ship(id="foe", player=2, x=60.0, y=60.0, weapons=[big])
    me = make_ship(id="me", player=1, x=80.0, y=60.0, hits_max=4, points_value=150)
    mate = make_ship(id="mate", player=1, x=60.0, y=82.0, hits_max=4, points_value=150)
    alone = make_gs([foe, me])
    pair = make_gs([foe, me, mate])
    assert shifted_fire_loss(alone.get_ship_by_id("me"), alone) == 0.0
    shift = shifted_fire_loss(pair.get_ship_by_id("me"), pair)
    assert shift > 0.0
    g_alone = disengage_gain(alone.get_ship_by_id("me"), alone, 12, 0.0)
    g_pair = disengage_gain(pair.get_ship_by_id("me"), pair, 12, 0.0)
    assert g_pair < g_alone


def test_ai_values_an_awakened_necron_ship_double():
    from src.ai_hazards import ship_value
    from src.lookahead_ai import SimShip
    gs = make_gs([_nec(id="c"), _nec(id="a", special_rules=["necron", "necron_awake"])])
    assert ship_value(gs.get_ship_by_id("a"), gs) == 2 * ship_value(gs.get_ship_by_id("c"), gs)
    assert SimShip.from_ship(gs.get_ship_by_id("a")).points_value == 550
