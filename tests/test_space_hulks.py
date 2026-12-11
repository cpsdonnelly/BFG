"""Chaos and Ork Space Hulks (07_chaos.md, 11_orks.md; Appendix 3's Space
Hulk Critical Hits Table)."""
from tests.conftest import make_gs, DiceStub
from src.ship_catalog import get_ship_class
from src.models import Ship
from src.movement import get_effective_speed, validate_movement, MoveCommand, get_max_turns


def _hulk(fac="chaos", name="Chaos Space Hulk", **kw):
    d = get_ship_class(fac, name).to_ship_dict(name="h", player=1, ship_id="h")
    d.update(x=60.0, y=60.0, heading=0.0, leadership=7, **kw)
    return Ship.from_dict(d)


def test_playable_never_crippled_and_profile():
    for fac, name in (("chaos", "Chaos Space Hulk"), ("orks", "Ork Space Hulk")):
        e = get_ship_class(fac, name)
        assert e.playable and "space_hulk" in e.special_rules and e.turn_angle == 45
    h = _hulk(hits_remaining=5)
    assert not h.is_crippled and h.effective_speed == 10
    assert get_ship_class("orks", "Ork Space Hulk").leadership == 6


def test_moves_ten_straight_and_turns_only_at_the_end():
    h = _hulk()
    assert get_effective_speed(h, "") == (10, 10)
    assert get_effective_speed(h, "all_ahead_full", 7) == (10, 10)          # Chaos: no speed
    assert get_effective_speed(_hulk("orks", "Ork Space Hulk"), "all_ahead_full", 7) == (17, 17)
    assert validate_movement(h, [MoveCommand("forward", 10), MoveCommand("turn_left", 45)], "").valid
    middle_turn = validate_movement(
        h, [MoveCommand("forward", 5), MoveCommand("turn_left", 30),
            MoveCommand("forward", 5)], "")
    assert not middle_turn.valid
    assert middle_turn.errors == ["A space hulk may turn only at the end of its move"]
    assert not validate_movement(h, [MoveCommand("forward", 10), MoveCommand("turn_left", 60)], "").valid


def test_turns_every_second_movement_phase_and_thrusters():
    from src.space_hulks import movement_start, after_move
    gs = make_gs([_hulk()])
    gs.turn_number = 3
    h = gs.get_ship_by_id("h")
    h.heading = 45.0
    gs.update_ship(h)
    after_move(gs, DiceStub([]), "h", 0.0)                 # turned, no thruster hits: no roll
    gs.turn_number = 5                                     # its next movement phase (IGOUGO)
    movement_start(gs, 1)
    assert get_max_turns("", gs.get_ship_by_id("h")) == 0
    gs.turn_number = 7
    movement_start(gs, 1)
    assert get_max_turns("", gs.get_ship_by_id("h")) == 1
    h = gs.get_ship_by_id("h")
    h.critical_damage = [{"crit_type": "hulk_thrusters"}] * 2
    h.heading = 90.0
    gs.update_ship(h)
    dice = DiceStub([2])                                   # needs above 2: fails
    after_move(gs, dice, "h", 45.0)
    assert gs.get_ship_by_id("h").heading == 45.0 and dice._idx == 1


def test_critical_hits_table():
    from src.combat import roll_critical_hit
    gs = make_gs([_hulk()])
    h = gs.get_ship_by_id("h")
    t0 = h.turrets
    roll_critical_hit(h, DiceStub([1, 2]), gs)                 # high energy: turrets -1
    assert h.turrets == t0 - 1
    roll_critical_hit(h, DiceStub([5]), gs)                    # thrusters
    assert sum(c["crit_type"] == "hulk_thrusters" for c in h.critical_damage) == 1
    lances = [w["strength"] for w in h.weapons if w["weapon_type"] == "lance"]
    roll_critical_hit(h, DiceStub([2, 6]), gs)                 # high energy: lances -1
    assert [w["strength"] for w in h.weapons if w["weapon_type"] == "lance"] == \
        [v - 1 for v in lances]
    before = sum(w.get("strength", 0) for w in h.weapons)
    dice = DiceStub([3])                                       # weapons clusters: -2 somewhere
    roll_critical_hit(h, dice, gs, origin=(80.0, 60.0))        # attacker ahead
    assert sum(w.get("strength", 0) for w in h.weapons) == before - 2 and dice._idx == 1


def test_random_values_carry_the_penalty_into_the_roll():
    from src.space_hulks import _reduce
    from src.combat import weapon_fire_pool
    h = _hulk("orks", "Ork Space Hulk")
    gunz = next(w for w in h.weapons if w.get("strength_dice") == "2D6+6")
    _reduce(gunz, 2)
    i = h.weapons.index(gunz)
    pool, _m, _e = weapon_fire_pool(h, gunz, i, 20.0, DiceStub([3, 4]))
    assert pool == 3 + 4 + 6 - 2


def test_catastrophic_plasma_leaves_an_asteroid_field():
    from src.combat import resolve_catastrophic
    gs = make_gs([_hulk(hits_remaining=0)])
    dice = DiceStub([10, 2, 3])                                # 2D6 10: plasma; D3 2, D3 3
    assert resolve_catastrophic(gs.get_ship_by_id("h"), dice, gs) == "plasma_drive_overload"
    f = gs.get_phenomena()[0]
    assert f.phenomenon_type == "asteroid_field" and (f.width, f.height) == (10.0, 15.0)
    assert gs.get_ship_by_id("h").status == "destroyed" and dice._idx == 3


def test_chaos_hulk_doubles_its_launch_limit():
    from src.ordnance import fleet_craft_slots
    gs = make_gs([_hulk()])
    bays = sum(w["strength"] for w in gs.get_ship_by_id("h").weapons
               if w["weapon_type"] == "launch_bay")
    assert fleet_craft_slots(gs, 1) == 2 * bays


def test_attackers_pick_is_the_weapon_that_threatens_most():
    """Weapons clusters: the option taking the most expected VP off the hulk's
    threat to the attacker's ships (here a battery facing the enemy, not the
    same battery facing away)."""
    from tests.conftest import make_ship
    from src.space_hulks import weapon_cluster_options, best_cluster
    bat = {"name": "Macrobatteries", "weapon_type": "battery", "range_cm": 45, "strength": 12}
    foe = make_ship(id="f", player=2, x=85.0, y=60.0, hits_max=6, hits_remaining=3,
                    shields_max=0, points_value=200)
    gs = make_gs([_hulk(weapons=[dict(bat, arcs=["rear"]), dict(bat, arcs=["front"])]), foe])
    h = gs.get_ship_by_id("h")
    opts = weapon_cluster_options(h, None)
    assert [o[2] for o in opts] == [0, 1]
    assert opts[best_cluster(h, opts, gs)][2] == 1


def test_weapons_clusters_never_offer_lances():
    """Owner (2026-12-03): lances are reduced only by high-energy systems
    (1-2); weapons clusters (3-4) are gunnery weapons, torpedoes and bays."""
    from src.space_hulks import weapon_cluster_options
    h = _hulk()
    kinds = {h.weapons[i]["weapon_type"] for _l, _k, i in weapon_cluster_options(h, None)}
    assert "lance" not in kinds and {"battery", "torpedo", "launch_bay"} <= kinds


# ── Fleet rules and the Ork Space Hulk's commanders (Imperium p.44, Xenos p.69) ──
def _chaos_row(name, ups=()):
    return {"entry": get_ship_class("chaos", name), "upgrades": list(ups),
            "list": "chaos_black_crusade"}


def test_chaos_hulk_fleet_rules():
    from src.fleet_lists import fleet_list_errors
    hulk = _chaos_row("Chaos Space Hulk", ["Chaos Warmaster (Ld 9)"])
    ok = fleet_list_errors("chaos_black_crusade", [hulk] + [_chaos_row("Murder Cruiser")] * 3, 1160)
    assert not any("Hulk" in e for e in ok)
    no_cmd = fleet_list_errors("chaos_black_crusade",
                               [_chaos_row("Chaos Space Hulk"),
                                _chaos_row("Murder Cruiser", ["Chaos Warmaster (Ld 9)"])], 900)
    assert any("must be the flagship" in e for e in no_cmd)
    pk = fleet_list_errors("chaos_black_crusade", [hulk, _chaos_row("The Planet Killer")], 1200)
    assert any("can't be fielded with The Planet Killer" in e for e in pk)


def test_ork_hulk_commanders():
    from src.boarding import troop_rating
    e = get_ship_class("orks", "Ork Space Hulk")
    names = {u.name: u for u in e.upgrades_available}
    assert names["Kustom: Extra Turrets"].points_cost == 30
    assert names["Kustom: Extra Power Field"].points_cost == 40
    assert names["Clan: Goffs (Warboss)"].points_cost == 0
    boss = e.to_ship_dict(name="h", player=1, upgrades=["Ork Warboss"])
    b = Ship.from_dict(boss)
    assert troop_rating(b, grappled=True) == 40 + 10          # +10, not doubled


def test_big_mek_restores_a_hit():
    from src.end_phase import big_mek_restore
    e = get_ship_class("orks", "Ork Space Hulk")
    d = e.to_ship_dict(name="h", player=1, ship_id="h", upgrades=["Ork Big Mek"])
    d.update(hits_remaining=30, critical_damage=[{"crit_type": "hulk_thrusters"}])
    gs = make_gs([Ship.from_dict(d)])
    dice = DiceStub([1] * 30 + [6])                 # 30 dice + the Big Mek's, one 6
    big_mek_restore(gs.get_ship_by_id("h"), dice, gs)
    assert gs.get_ship_by_id("h").hits_remaining == 31 and dice._idx == 31


def test_warp_rift_catches_ships_at_once():
    from src.combat import resolve_catastrophic
    from tests.conftest import make_ship
    near = make_ship(id="n", player=2, x=62.0, y=60.0, leadership=8)
    gs = make_gs([_hulk(hits_remaining=0), near])
    # 2D6 12: warp drive implosion; rift D3 1 (5cm) x D3 3 (30cm); the ship
    # caught: 3D6 4+4+4 = 12 vs Ld 8, lost in the warp
    dice = DiceStub([12, 1, 3, 4, 4, 4])
    assert resolve_catastrophic(gs.get_ship_by_id("h"), dice, gs) == "warp_drive_implosion"
    assert gs.get_phenomena()[0].phenomenon_type == "warp_rift"
    assert gs.get_ship_by_id("n").is_disengaged and dice._idx == 6


def test_hulk_gravity_well_and_orbits():
    """Its own gravity well reaches 5cm from its base and works like a
    planet's; ships may take a stationary orbit and move with the hulk until
    they break orbit."""
    from tests.conftest import make_ship
    from src.optional_rules import hulk_well, set_ship_source
    from src.space_hulks import set_orbits, after_move
    hulk = _hulk()
    gap = hulk.base_radius + 4.0
    near = make_ship(id="n", player=2, x=60.0, y=60.0 + gap, heading=0.0, speed=20)
    far = make_ship(id="far", player=2, x=60.0, y=60.0 + gap + 10, heading=0.0, speed=20)
    gs = make_gs([hulk, near, far])
    set_ship_source(gs.get_ships)
    assert hulk_well(gs.get_ship_by_id("n")).id == "h" and hulk_well(gs.get_ship_by_id("far")) is None
    assert get_effective_speed(gs.get_ship_by_id("n"), "")[0] == 0     # may stay put
    set_orbits(gs, 2)                                                    # it didn't move
    assert "orbiting:h" in gs.get_ship_by_id("n").special_rules
    h = gs.get_ship_by_id("h")
    h.x += 10.0
    gs.update_ship(h)
    after_move(gs, DiceStub([]), "h", 0.0, (60.0, 60.0))
    n = gs.get_ship_by_id("n")
    assert (round(n.x, 6), round(n.y, 6)) == (70.0, round(60.0 + gap, 6))
    assert gs.get_ship_by_id("far").x == 60.0
    n.y += 15.0                                                          # it moves off: breaks orbit
    gs.update_ship(n)
    after_move(gs, DiceStub([]), "n", 0.0, (70.0, 60.0 + gap))
    assert not any(r.startswith("orbiting:") for r in gs.get_ship_by_id("n").special_rules)


def test_ai_orbits_a_friendly_hulk_heading_for_the_enemy():
    from tests.conftest import make_ship
    from src.optional_rules import set_ship_source
    from src import ai_player
    hulk = _hulk()
    hulk.player, hulk.heading = 2, 0.0
    gap = hulk.base_radius + 4.0
    gun = {"name": "Prow battery", "weapon_type": "battery", "strength": 6, "range_cm": 30,
           "arcs": ["front"]}
    near = make_ship(id="n", player=2, x=60.0, y=60.0 + gap, heading=0.0, speed=20,
                     weapons=[gun])
    foe = make_ship(id="e", player=1, x=125.0, y=60.0 + gap)
    gs = make_gs([hulk, near, foe])
    set_ship_source(gs.get_ships)
    ai = ai_player.order_reader(gs, 2)
    ship = gs.get_ship_by_id("n")
    cands = ai._orbit_candidates(ship, "", 0)
    assert cands == [(0.0, 0.0, None, "hulk orbit")]
    now = ai._move_score(ship, gs.get_ship_by_id("e"), "", 0.0, 0.0, None)
    assert ai._orbit_gain(ship, gs.get_ship_by_id("e"), "", now) >= 0.0
    foe_ship = make_ship(id="x", player=1, x=60.0, y=60.0 + gap)
    enemy_hulk = _hulk()
    enemy_hulk.player = 2
    gs2 = make_gs([enemy_hulk, foe_ship])
    set_ship_source(gs2.get_ships)
    assert ai_player.order_reader(gs2, 1)._orbit_candidates(
        gs2.get_ship_by_id("x"), "", 0) == []            # an enemy's hulk: no orbit
