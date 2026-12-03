"""Eldar fleet building (MMS v2.0, 09_eldar.md): the Corsair and Craftworld
fleet lists, their commanders and upgrades, and the effects in play
(Gryphon Knights, Aspect Warriors, the +1 boarding bodyguards)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.ship_catalog import get_ship_class
from src.fleet_lists import fleet_list_errors
from src.boarding import _crew_damage_bonus
from src.hit_and_run import _raid_roll_modifier
from src.turn_controller import TurnController


def _e(name):
    return get_ship_class("eldar", name)


def _row(name, ups=(), key="eldar_corsair"):
    return {"entry": _e(name), "upgrades": list(ups), "list": key}


def test_the_owners_corsair_fleet_is_valid():
    rows = ([_row("Eclipse Class Cruiser", ["Shadow Prince (Ld 9)"])]
            + [_row("Hemlock Class Destroyer")] * 4 + [_row("Nightshade Class Destroyer")] * 5
            + [_row("Aconite Class Frigate")] * 4)
    assert fleet_list_errors("eldar_corsair", rows, 1000) == []
    d = _e("Eclipse Class Cruiser").to_ship_dict(name="e", player=1,
                                                 upgrades=["Shadow Prince (Ld 9)"])
    assert d["leadership"] == 9 and d["rerolls_remaining"] == 1 and d["points_value"] == 310
    # over 750 points without a Lord
    assert any("fleet commander" in e for e in fleet_list_errors("eldar_corsair", rows[1:], 760))


def test_list_limits_and_list_only_options():
    assert any("Hero" in e for e in fleet_list_errors(
        "eldar_corsair", [_row("Void Dragon Class Grand Cruiser", ["Dragon Prince (Ld 10)"])], 420))
    assert fleet_list_errors("eldar_corsair", [_row("Void Dragon Class Grand Cruiser", [
        "Dragon Prince (Ld 10)", "Dragon Prince: Hero"])], 470) == []
    # a Supernova needs two cruisers
    assert any("Supernova" in e for e in fleet_list_errors(
        "eldar_corsair", [_row("Supernova Class Grand Cruiser"), _row("Eclipse Class Cruiser")], 530))
    # over 2000 points a Dragon Prince is needed
    big = [_row("Eclipse Class Cruiser", ["Shadow Prince (Ld 9)"])] + [_row("Eclipse Class Cruiser")] * 7
    assert any("Dragon Prince" in e for e in fleet_list_errors("eldar_corsair", big, 2130))
    # Craftworld options aren't Corsair ones
    errs = fleet_list_errors("eldar_corsair", [_row("Eclipse Class Cruiser", ["Admiral (Ld 9)"])], 310)
    assert any("isn't available" in e for e in errs)
    names = [u.name for u in _e("Wyrm Class Battleship").upgrades_available]
    assert "Aspect Warriors" in names
    assert "Aspect Warriors" not in [u.name for u in _e("Eclipse Class Cruiser").upgrades_available]


def test_bodyguard_aspect_warriors_and_gryphon_knights():
    assert _crew_damage_bonus(make_ship(special_rules=["eldar_bodyguard", "aspect_warriors"])) == 2
    assert _raid_roll_modifier(["aspect_warriors"], make_ship()) == 1
    a = make_ship(id="a", player=1, leadership=10)
    b = make_ship(id="b", player=1, leadership=10, special_rules=["gryphon_knight"])
    gs = make_gs([a, b])
    gs.active_player = 1
    tc = TurnController(gs, DiceStub([12]))
    tc.command_check_failed = True
    assert not tc.can_issue_special_order(gs.get_ship_by_id("a"))
    assert tc.can_issue_special_order(gs.get_ship_by_id("b"))


# The Craftworld ships with either / or armament (MMS v2.0): one weapon choice
# per location is required; Ghostships and the Shadowhunter's own rules.
from src.booklet_options import ship_option_errors
from src.boarding import _get_ship_modifier
from src.hit_and_run import check_teleport_eligibility
from src.combat import fire_at_ordnance


def test_either_or_craftworld_ships_are_playable_with_their_choices():
    dragon = _e("Dragonship Class Battle Cruiser")
    assert not dragon.unsupported
    assert sorted(ship_option_errors(dragon, [])) == ["Choose one Eldar Keel.", "Choose one Eldar Prow."]
    ups = ["Prow: Pulsar Lance FP3", "Keel: Launch Bays S4 with Vampires"]
    assert ship_option_errors(dragon, ups) == []
    assert ship_option_errors(dragon, ups + ["Prow: Weapons Battery FP12"]) != []
    d = dragon.to_ship_dict(name="d", player=1, upgrades=ups)
    kinds = {w["weapon_type"]: w for w in d["weapons"]}
    assert kinds["lance"]["pulsar"] and kinds["lance"]["strength"] == 3
    assert "vampire_assault_boat" in kinds["launch_bay"]["craft_types"]
    assert d["points_value"] == 280
    g = _e("Ghost Wraith (Ghostship)").to_ship_dict(
        name="g", player=1, upgrades=["Prow Pulsar Lance FP2 + Keel Battery FP4"])
    assert sorted(w["strength"] for w in g["weapons"]) == [2, 4]
    s = _e("Shadowhunter Class Destroyer").to_ship_dict(
        name="s", player=1, upgrades=["Prow: Phantom Lance FP1"])
    assert s["weapons"][0]["phantom"]


def test_ghostship_rules():
    gs = make_gs()
    gs.rule_hit_and_run = gs.rule_teleport = True
    ghost = make_ship(special_rules=["ghostship", "fragile"])
    assert _get_ship_modifier(ghost, gs) == 1           # enemy boarding +1
    assert _raid_roll_modifier([], ghost) == 1          # enemy raids +1
    ok, why = check_teleport_eligibility(ghost, make_ship(id="t", player=2), gs)
    assert not ok and "Ghostship" in why


def test_shadowhunter_hits_ordnance_on_4plus():
    gs = make_gs()
    gs.ordnance = [{"id": "m1", "ordnance_type": "torpedo", "x": 20, "y": 0, "owner_player": 2,
                    "strength": 2, "heading": 180}]
    sh = make_ship(id="s", x=0, y=0, heading=0, special_rules=["ordnance_shots_4plus"])
    w = {"name": "Prow Phantom Lance", "weapon_type": "lance", "range_cm": 30,
         "strength": 1, "arcs": ["front"]}
    dice = DiceStub([4])
    out = fire_at_ordnance(sh, w, "m1", gs, dice, 1)
    assert out["hits"] == 1 and dice._idx == 1


def test_kinship_reserves_two_to_one_with_a_hero():
    """MMS p.12 Kinship: normal reserve rules (3:1), 2:1 with a Hero."""
    own = [_row("Eclipse Class Cruiser", ["Shadow Prince (Ld 9)"]), _row("Shadow Class Cruiser")]
    res = [_row("Wraithship Class Attack Cruiser", ["Prow: Weapons Battery", "Keel: Torpedoes"],
                key="reserve:eldar_craftworld")]
    errs = fleet_list_errors("eldar_corsair", own + res, 800)
    assert any("Reserves" in e for e in errs)                     # 1 per 3 cruisers: none
    own[0] = _row("Eclipse Class Cruiser", ["Shadow Prince (Ld 9)", "Shadow Prince: Hero"])
    errs = fleet_list_errors("eldar_corsair", own + res, 850)
    assert not any("Reserves" in e for e in errs)                 # 1 per 2 with a Hero


def test_ghostship_failing_an_order_may_only_move_next_turn():
    """MMS p.20: "A Ghostship which fails a special order may only move in the
    following turn"."""
    from src.eldar import end_of_turn_ghosts, ghost_move_only
    from src.scenarios import orders_forbidden, cannot_attack
    g = make_ship(id="g", player=1, leadership=7, special_rules=["eldar_mms", "ghostship"])
    gs = make_gs([g, make_ship(id="e", player=2)])
    gs.active_player = 1
    dice = DiceStub([12])                                # 2D6 = 12: the check fails
    tc = TurnController(gs, dice)
    r = tc.issue_special_order(gs.get_ship_by_id("g"), "lock_on")
    assert not r["success"] and dice._idx == 1
    assert not ghost_move_only(gs, gs.get_ship_by_id("g"))   # this turn: as normal
    end_of_turn_ghosts(gs, 1)                            # end of the failing turn
    gs.active_player = 2
    assert not cannot_attack(gs, gs.get_ship_by_id("g"))      # the enemy's turn
    gs.active_player = 1                                 # its following turn
    g2 = gs.get_ship_by_id("g")
    assert ghost_move_only(gs, g2) and cannot_attack(gs, g2) and orders_forbidden(gs, g2)
    assert g2.id not in [s.id for s in tc.get_unfired_ships()]
    assert g2.id in [s.id for s in tc.get_unmoved_ships()]   # it still moves
    end_of_turn_ghosts(gs, 1)
    assert not ghost_move_only(gs, gs.get_ship_by_id("g"))


def test_other_ships_failing_orders_are_not_held():
    from src.eldar import ghost_failed_order, ghost_move_only, end_of_turn_ghosts
    s = make_ship(id="s", player=1, special_rules=["eldar_mms"])
    gs = make_gs([s])
    gs.active_player = 1
    ghost_failed_order(gs, "s")
    end_of_turn_ghosts(gs, 1)
    assert not ghost_move_only(gs, gs.get_ship_by_id("s"))


def test_ai_counts_a_ghostships_lost_turn():
    from src.ai_player import ghost_fail_cost
    gun = {"name": "Battery", "weapon_type": "battery", "arcs": ["front", "left", "right"],
           "range_cm": 30, "strength": 8}
    g = make_ship(id="g", player=1, x=0.0, y=0.0, heading=0.0, weapons=[dict(gun)],
                  special_rules=["eldar_mms", "ghostship"])
    plain = make_ship(id="p", player=1, x=0.0, y=5.0, heading=0.0, weapons=[dict(gun)],
                      special_rules=["eldar_mms"])
    foe = make_ship(id="e", player=2, x=20.0, y=0.0, points_value=180)
    gs = make_gs([g, plain, foe])
    assert ghost_fail_cost(gs, gs.get_ship_by_id("g")) > 0
    assert ghost_fail_cost(gs, gs.get_ship_by_id("p")) == 0


def test_seer_council_foresight():
    """MMS p.15 Foresight: once a battle, after the hits are rolled, the
    commander's ship braces automatically (4+ saves); a critical check die
    that scores a critical is re-rolled (owner ruling 2026-12-03)."""
    from src.combat import apply_damage
    c = make_ship(id="c", player=1, shields_max=0, hits_max=8, points_value=400,
                  special_rules=["eldar_mms", "seer_council", "fleet_commander"])
    gs = make_gs([c, make_ship(id="e", player=2)])
    asked = []
    gs.foresight_hook = lambda t, n, best: asked.append(n) or True
    # three hits: saves 4, 1, 5 (one through); its crit check 6, re-rolled 2: none
    dice = DiceStub([4, 1, 5, 6, 2])
    r = apply_damage(gs.get_ship_by_id("c"), 3, dice, gs)
    c2 = gs.get_ship_by_id("c")
    assert asked == [3] and r["brace_saves"] == 2 and r["crits"] == []
    assert c2.hits_remaining == 7 and c2.special_order == "brace_for_impact"
    assert dice._idx == 5
    # once a battle: not offered again
    c2.special_order = "none"
    gs.update_ship(c2)
    dice = DiceStub([1])                      # one hit, its crit check
    apply_damage(gs.get_ship_by_id("c"), 1, dice, gs)
    assert asked == [3] and dice._idx == 1


def test_foresight_declined():
    from src.combat import apply_damage
    c = make_ship(id="c", player=1, shields_max=0, hits_max=8,
                  special_rules=["eldar_mms", "seer_council"])
    gs = make_gs([c])
    gs.foresight_hook = lambda t, n, best: False
    dice = DiceStub([1, 1])                   # two hull hits, their crit checks
    apply_damage(gs.get_ship_by_id("c"), 2, dice, gs)
    c2 = gs.get_ship_by_id("c")
    assert c2.hits_remaining == 6 and "foresight_used" not in c2.special_rules
    assert dice._idx == 2
