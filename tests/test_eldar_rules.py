"""Eldar MMS v2.0 first slice (To do 14; bfgxr/rules/09_eldar.md)."""
from tests.conftest import DiceStub
from src import eldar


def test_speeds_and_aspects():
    sp = eldar.parse_speeds("10/15/20")
    assert sp == (10, 15, 20)
    assert eldar.parse_holofield("2+H") == 2 and eldar.parse_holofield("2") is None
    # sunward edge north (90 degrees): into the sun, away, abeam
    assert eldar.speed_for(sp, 90.0) == 10
    assert eldar.speed_for(sp, 270.0) == 15
    assert eldar.speed_for(sp, 0.0) == 20 and eldar.speed_for(sp, 135.0) == 20
    assert eldar.sun_aspect(0.0, "east") == eldar.SUN


def test_two_moves_turning_on_the_spot():
    sp = (10, 15, 20)
    ok = [(0.0, 20.0), (45.0, 10.0)]      # abeam 20, then turn into the sun at 45 -> abeam
    assert eldar.validate_mms_move(sp, 0.0, 45.0, ok) == []
    assert eldar.validate_mms_move(sp, 0.0, 45.0, [(90.0, 5.0)])         # beyond 45
    assert eldar.validate_mms_move(sp, 90.0, 45.0, [(0.0, 12.0)])        # into the sun: 10
    assert eldar.validate_mms_move(sp, 0.0, 45.0, [(0, 1), (0, 1), (0, 1)])
    assert eldar.validate_mms_move(sp, 0.0, 45.0, [(0.0, 5.0)], order="burn_retros")
    assert eldar.validate_mms_move(sp, 0.0, 45.0, [(10.0, 5.0)], order="lock_on")
    # All Ahead Full: +5D6 on one move only, no turns
    assert eldar.validate_mms_move(sp, 0.0, 45.0, [(0, 35.0), (0, 20.0)],
                                   order="all_ahead_full", aaf_bonus=17.0) == []
    assert eldar.validate_mms_move(sp, 0.0, 45.0, [(0, 35.0), (0, 30.0)],
                                   order="all_ahead_full", aaf_bonus=17.0)
    # Come to New Heading: one extra turn at the end of the second move
    assert eldar.validate_mms_move(sp, 0.0, 45.0, [(0, 10), (0, 10)],
                                   order="come_to_new_heading", extra_turn=45.0) == []
    assert eldar.validate_mms_move(sp, 0.0, 45.0, [(0, 10)], extra_turn=45.0)
    x, y, h = eldar.mms_end(0.0, 0.0, 0.0, [(0.0, 10.0), (90.0, 10.0)])
    assert abs(x - 10) < 1e-9 and abs(y - 10) < 1e-9 and abs(h - 90) < 1e-9


def test_holofields_and_fragile():
    assert eldar.holofield_gunnery_shift(14.9) == 0 and eldar.holofield_gunnery_shift(20) == 1
    assert eldar.holofield_save(31) == 5 and eldar.holofield_save(30) == 6
    assert eldar.holofield_save(10) is None
    dice = DiceStub([5, 6, 4])
    assert eldar.holofield_saves(dice, 3, 25.0) == 1 and dice._idx == 3
    assert abs(eldar.p_holofield_save(40) - 1 / 3) < 1e-9

    class S:
        special_rules = ["fragile"]
    assert eldar.crit_threshold(S()) == 5
    S.special_rules = ["fragile", "ghostship"]
    assert eldar.crit_threshold(S()) == 6


def test_eldar_catalog_stats():
    """The catalog reads the MMS profiles: three speeds (max as the speed), the
    holofield as the shields, Fragile / holofield / MMS rules, Eldar weapon
    flags and keel launch bays."""
    from src.ship_catalog import find_ship_class
    e = find_ship_class("Eclipse Class Cruiser")
    d = e.to_ship_dict("Eclipse Class Cruiser", 1)
    assert d["speed"] == 25 and d["shields_max"] == 2 and d["turn_angle"] == 45
    assert {"eldar_mms", "fragile", "holofield", "eldar_speeds:10/20/25"} <= set(d["special_rules"])
    lance = next(w for w in d["weapons"] if w["weapon_type"] == "lance")
    bays = next(w for w in d["weapons"] if w["weapon_type"] == "launch_bay")
    assert lance.get("pulsar") and bays["craft_types"] == ["eldar_fighter", "eldar_bomber"]
    assert bays["strength"] == 4
    shadow = find_ship_class("Shadow Class Cruiser").to_ship_dict("s", 1)
    assert any(w.get("eldar_battery") for w in shadow["weapons"])
    assert any(w.get("eldar_torpedo") for w in shadow["weapons"])
    assert not e.unsupported                          # playable now


def _eldar_pair(dist=40.0):
    from src.ship_catalog import find_ship_class
    from src.models import Ship
    from tests.conftest import make_ship
    e = Ship.from_dict(find_ship_class("Eclipse Class Cruiser").to_ship_dict("Eclipse Class Cruiser", 1,
                                                                             ship_id="ecl"))
    e.x, e.y, e.heading = 0.0, 0.0, 0.0
    t = make_ship(id="t", player=2, x=dist, y=0.0, special_rules=["holofield", "fragile"])
    return e, t


def test_holofield_and_eldar_battery_shifts():
    from src.combat import get_column_shifts
    from tests.conftest import make_ship
    shooter = make_ship(id="s", player=1, x=0.0, y=0.0)
    far = make_ship(id="f", player=2, x=20.0, y=0.0, special_rules=["holofield"])
    near = make_ship(id="n", player=2, x=10.0, y=0.0, special_rules=["holofield"])
    plain = make_ship(id="p", player=2, x=20.0, y=0.0)
    assert get_column_shifts(shooter, far, []) == get_column_shifts(shooter, plain, []) + 1
    assert get_column_shifts(shooter, near, []) == -1           # within 15cm: no holofield
    assert get_column_shifts(shooter, plain, [], weapon={"eldar_battery": True}) == \
        get_column_shifts(shooter, plain, []) - 1


def test_pulsar_chain_and_holofield_save():
    from src.combat import resolve_lances
    e, t = _eldar_pair(40.0)
    lance = {"name": "Prow Pulsar Lance", "weapon_type": "lance", "strength": 2, "pulsar": True,
             "range_cm": 30}
    # dice 5 (hit) -> follow-ups 4 (hit), 2 (stop); 3 (miss); holofield 5+ at 40cm: 5, 1
    dice = DiceStub([5, 3, 4, 2, 5, 1])
    r = resolve_lances(e, t, lance, dice)
    assert r.hits == 1 and dice._idx == 6           # 2 hits, one thwarted
    # third hit caps the chain: 6 -> 6, 6 (3 hits), second die 1; no holofield target
    t.special_rules = []
    dice = DiceStub([6, 1, 6, 6])
    assert resolve_lances(e, t, lance, dice).hits == 3 and dice._idx == 4
    # Lock On re-rolls only the first miss: 1 (re-roll 5 -> follow-up 1), 2 stays a miss
    dice = DiceStub([1, 2, 5, 1])
    assert resolve_lances(e, t, lance, dice, lock_on=True).hits == 1 and dice._idx == 4


def test_phantom_lances_and_fragile():
    from src.combat import resolve_lances, apply_damage
    from src.game_state import GameState
    e, t = _eldar_pair(10.0)                         # within 15cm: no holofield save
    t.special_rules = []
    lance = {"name": "Prow Phantom Lance", "weapon_type": "lance", "strength": 3, "phantom": True}
    dice = DiceStub([6, 4, 3])
    assert resolve_lances(e, t, lance, dice).hits == 3 and dice._idx == 3
    gs = GameState()
    t.shields_max = 0
    t.special_rules = ["fragile"]
    gs.add_ship(t)
    dice = DiceStub([5])                              # 5 is a crit for a Fragile ship
    out = apply_damage(gs.get_ship_by_id("t"), 1, dice, gs, ignores_shields=True)
    assert out["hull_hits"] == 1 and len(out["crits"]) == 1


def test_eldar_turrets_stealth_and_torpedo_rerolls():
    from src.ordnance import turret_hit_on, resolve_torpedo_attack
    from src.models import OrdnanceMarker
    from src.game_state import GameState
    from tests.conftest import make_ship
    plain = make_ship(id="p", player=2)
    eldar_ship = make_ship(id="e", player=2, special_rules=["eldar_mms"])
    ork = make_ship(id="o", player=2, special_rules=["ork_turrets"])
    stealthy = OrdnanceMarker(id="m", ordnance_type="torpedo_standard", owner_player=1,
                              launched_by="x", special_rules=["eldar_mms"])
    assert turret_hit_on(plain) == 4 and turret_hit_on(eldar_ship) == 3
    assert turret_hit_on(plain, stealthy) == 6 and turret_hit_on(ork, stealthy) == 6
    assert turret_hit_on(eldar_ship, stealthy) == 5
    # Eldar torpedoes re-roll misses: S2 at a 5+ target with no turrets
    gs = GameState()
    t = make_ship(id="t", player=2, x=10.0, y=0.0, turrets=0)
    gs.add_ship(t)
    stealthy.strength, stealthy.x, stealthy.y = 2, 0.0, 0.0
    dice = DiceStub([5, 2, 6, 1, 1])     # one hit, one miss re-rolled to a hit; two crit checks
    r = resolve_torpedo_attack(stealthy, gs.get_ship_by_id("t"), dice, gs)
    assert r["hits"] == 2 and dice._idx == 5


def test_engine_validates_eldar_moves():
    """movement.validate_movement uses MMS for Eldar ships: turn on the spot,
    move, turn, move, each move capped by its heading's speed (sunward edge
    north). An IGOUGO-style 'move, turn, move' is two legs too."""
    from src.ship_catalog import find_ship_class
    from src.models import Ship
    from src.movement import validate_movement, MoveCommand
    from src.eldar import set_sunward_edge
    set_sunward_edge("north")
    e = Ship.from_dict(find_ship_class("Eclipse Class Cruiser").to_ship_dict("e", 1, ship_id="e"))
    e.x, e.y, e.heading = 50.0, 50.0, 0.0              # abeam: 25cm
    ok = [MoveCommand("turn_left", 45), MoveCommand("forward", 25),
          MoveCommand("turn_right", 45), MoveCommand("forward", 25)]
    r = validate_movement(e, ok, "", table_width=180, table_height=120)
    assert r.valid, r.errors
    assert abs(r.total_distance - 50) < 1e-9 and len(r.path) == 3
    into_sun = [MoveCommand("turn_left", 45), MoveCommand("turn_left", 45),
                MoveCommand("forward", 12)]                # heading 90: into the sun, 10cm
    assert not validate_movement(e, into_sun, "", table_width=180, table_height=120).valid
    assert not validate_movement(e, [MoveCommand("forward", 5)], "burn_retros").valid
    igougo = [MoveCommand("forward", 10), MoveCommand("turn_left", 30),
              MoveCommand("forward", 10)]
    assert validate_movement(e, igougo, "", table_width=180, table_height=120).valid


def test_eldar_critical_hits_table():
    """Eldar roll on their own table (Appendix 3): keel armament, infinity
    circuit -1 Ld, holofields destroyed, sail damage limiting the move."""
    from src.ship_catalog import find_ship_class
    from src.models import Ship
    from src.combat import _resolve_crit_cascade, weapon_disabled_by_crit
    from src.movement import validate_movement, MoveCommand
    from src.game_state import GameState
    from src.eldar import set_sunward_edge
    set_sunward_edge("north")
    gs = GameState()
    s = Ship.from_dict(find_ship_class("Shadow Class Cruiser").to_ship_dict("s", 1, ship_id="s"))
    gs.add_ship(s)
    assert _resolve_crit_cascade(3, s, gs)["crit_type"] == "keel_armament"
    assert _resolve_crit_cascade(9, s, gs)["crit_type"] == "infinity_circuit_smashed"   # XR table
    assert _resolve_crit_cascade(10, s, gs)["crit_type"] == "field_generators"
    s.critical_damage = [{"crit_type": "keel_armament"}]
    keel = next(w for w in s.weapons if "Keel" in w["name"])
    prow = next(w for w in s.weapons if "Prow" in w["name"])
    assert weapon_disabled_by_crit(s, keel) and not weapon_disabled_by_crit(s, prow)
    s.x, s.y, s.heading = 50.0, 50.0, 0.0                  # abeam: 25cm
    two = [MoveCommand("forward", 10), MoveCommand("turn_left", 20), MoveCommand("forward", 5)]
    assert validate_movement(s, two, "", table_width=180, table_height=120).valid
    s.critical_damage = [{"crit_type": "mainsail_shredded"}]
    assert not validate_movement(s, two, "", table_width=180, table_height=120).valid
    s.critical_damage = [{"crit_type": "mast_lines"}]
    assert not validate_movement(s, two, "", table_width=180, table_height=120).valid
    s.critical_damage = [{"crit_type": "mainsail_scarred"}]
    assert not validate_movement(s, [MoveCommand("forward", 22)], "",
                                 table_width=180, table_height=120).valid     # 25 - 5


def test_eldar_orders_and_phenomena():
    from tests.conftest import make_ship, make_gs
    from src.turn_controller import TurnController
    from src.movement import aaf_bonus_dice
    from src.terrain_effects import (resolve_asteroid_navigation, resolve_warp_rift_navigation,
                                     resolve_gas_dust_contact)
    esc = make_ship(id="e", player=1, ship_type="escort", leadership=8,
                    special_rules=["eldar_mms", "fragile"])
    cap = make_ship(id="c", player=1, leadership=8, special_rules=["eldar_mms", "fragile"])
    gs = make_gs([esc, cap])
    tc = TurnController(gs, DiceStub([]))
    assert "Burn Retros" in tc.issue_special_order(gs.get_ship_by_id("c"), "burn_retros")["error"]
    assert aaf_bonus_dice(gs.get_ship_by_id("c")) == 5
    assert resolve_gas_dust_contact(gs.get_ship_by_id("c"), DiceStub([]), gs)["speed_penalty"] == 0
    dice = DiceStub([])
    assert resolve_asteroid_navigation(gs.get_ship_by_id("e"), dice, gs)["passed"] and dice._idx == 0
    dice = DiceStub([6, 6, 1, 1])                   # 12 fails Ld 8, the re-roll 2 passes
    assert resolve_asteroid_navigation(gs.get_ship_by_id("c"), dice, gs)["passed"]
    dice = DiceStub([3, 2, 2])                      # 7 vs Ld 8 - 2 = 6: lost
    r = resolve_warp_rift_navigation(gs.get_ship_by_id("c"), dice, gs)
    assert not r["passed"] and r["needed"] == 6 and "3-6" in r["post_game_note"]


def test_ai_plans_legal_mms_moves():
    from tests.test_ai_move_candidates import _ai
    from src.ship_catalog import find_ship_class
    from src.models import Ship
    from src.movement import validate_movement
    from src.eldar import set_sunward_edge
    set_sunward_edge("north")

    def mk(n, p, x, y, h):
        d = find_ship_class(n).to_ship_dict(n, p, ship_id=f"{n[:4]}{p}")
        d.update(x=x, y=y, heading=h, leadership=8)
        return Ship.from_dict(d)
    me = mk("Eclipse Class Cruiser", 1, 40.0, 60.0, 0.0)
    foe = mk("Lunar Class Cruiser", 2, 120.0, 60.0, 180.0)
    ai, gs = _ai([me, foe])
    me = gs.get_ship_by_id(me.id)
    moves = ai._eldar_moves(me, foe, "", 0)
    assert moves
    for _sc, cmds, _src in moves:
        assert validate_movement(me, cmds, "", table_width=180, table_height=120).valid
    cmds = ai._plan_move_toward(me, foe, "", 0)
    assert ai._last_move_source == "eldar mms"
    assert sum(c.action.startswith("turn") for c in cmds) <= 2
    locked = ai._eldar_moves(me, foe, "lock_on", 0)
    assert locked and all(not c.action.startswith("turn") for _s, cs, _r in locked for c in cs)
    # Come to New Heading: one extra turn after the second move, only on that order
    ctnh = ai._eldar_moves(me, foe, "come_to_new_heading", 0)
    last_turn = [cs for _s, cs, _r in ctnh if cs[-1].action.startswith("turn")]
    assert last_turn and all(validate_movement(me, cs, "come_to_new_heading", table_width=180,
                                               table_height=120).valid for cs in last_turn)
    assert not any(cs[-1].action.startswith("turn") for _s, cs, _r in moves)


def test_eldar_slowed_by_blast_markers():
    """Sign-off answer 58: MMS has no blast marker exemption. -5cm from the
    first touch, on that move and the later one."""
    from src.ship_catalog import find_ship_class
    from src.models import Ship, BlastMarker
    from src.movement import validate_movement, MoveCommand
    from src.eldar import set_sunward_edge
    set_sunward_edge("north")
    e = Ship.from_dict(find_ship_class("Eclipse Class Cruiser").to_ship_dict("e", 1, ship_id="e"))
    e.x, e.y, e.heading = 50.0, 50.0, 0.0              # abeam: 25cm a move
    bm = [BlastMarker(id="b", x=65.0, y=50.0)]
    full = [MoveCommand("forward", 25)]
    r = validate_movement(e, full, "", blast_markers=bm, table_width=180, table_height=120)
    assert not r.valid and r.crossed_blast_markers
    assert validate_movement(e, [MoveCommand("forward", 20)], "", blast_markers=bm,
                             table_width=180, table_height=120).valid
    # the second move is slowed too
    two = [MoveCommand("forward", 20), MoveCommand("turn_left", 45),
           MoveCommand("forward", 25)]
    assert not validate_movement(e, two, "", blast_markers=bm,
                                 table_width=180, table_height=120).valid
    # without markers the full move is fine
    assert validate_movement(e, full, "", table_width=180, table_height=120).valid


def test_move_dialog_mms_help():
    from tests.conftest import make_ship
    from src.eldar import mms_help, set_sunward_edge
    set_sunward_edge("north")
    el = make_ship(heading=90.0, turn_angle=45, special_rules=["eldar_mms", "eldar_speeds:10/20/25"])
    text = mms_help(el, "come_to_new_heading")
    assert "into the sun 10 / away 20 / abeam 25cm" in text and "now sun, 10cm" in text
    assert "extra turn after the second move" in text and "No Burn Retros" in text
    assert "no turns; +5D6cm" in mms_help(el, "all_ahead_full")
    assert mms_help(make_ship()) == ""
