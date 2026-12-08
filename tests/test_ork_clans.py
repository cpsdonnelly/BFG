"""Ork clan bonuses and More Dakka (src/ork_clans.py)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src import ork_clans as oc

GUNZ = {"name": "Gunz", "weapon_type": "battery", "range_cm": 30, "strength": 4,
        "strength_dice": "D6+1", "arcs": ["front"]}


def test_bad_moons_keep_the_higher_once_a_turn_then_more_dakka():
    s = make_ship(id="s", special_rules=["bad_moons", "more_dakka"])
    gs = make_gs([s])
    dice = DiceStub([2])                          # 2+1 = 3 below 4.5: Bad Moons re-roll, a 2
    assert oc.reroll_random(gs.get_ship_by_id("s"), GUNZ, 3, dice, gs, "g") == 3
    dice = DiceStub([1])                          # second weapon: More Dakka, second stands
    assert oc.reroll_random(gs.get_ship_by_id("s"), GUNZ, 3, dice, gs, "g") == 2
    dice = DiceStub([])                           # both spent this turn
    assert oc.reroll_random(gs.get_ship_by_id("s"), GUNZ, 2, dice, gs, "g") == 2
    assert dice._idx == 0


def test_deathskulls_shift_a_critical_away_from_harm():
    t = make_ship(id="t", player=2, hits_max=8, special_rules=["deathskulls"], points_value=150)
    gs = make_gs([t])
    r = oc.deathskulls_crit(gs.get_ship_by_id("t"), 12, gs)
    assert r in (11, 12) and r != 13
    assert oc.deathskulls_raid(gs.get_ship_by_id("t"), 2, gs) == 1      # a failure


def test_snakebites_and_nobz_limit():
    from src.planet_scenarios import assault_capacity
    a = make_ship(special_rules=["clan:snakebites"])
    b = make_ship()
    assert assault_capacity(a) == assault_capacity(b) + 1
    from src.fleet_lists import fleet_list_errors
    from src.ship_catalog import find_ship_class
    e = find_ship_class("Kill Kroozer")
    rows = [{"entry": e, "upgrades": ["Ork Nob"], "list": "orks_green_tide"} for _ in range(3)]
    assert any("Nobz" in x for x in fleet_list_errors("orks_green_tide", rows, 500, []))
    assert not any("Nobz" in x for x in fleet_list_errors("orks_green_tide", rows, 750, []))


def test_mob_rule_size_as_ld_and_after_another_failure():
    from src.turn_controller import TurnController
    esc = [make_ship(id=f"e{i}", player=1, ship_type="escort", faction="orks", squadron_id="sq",
                     leadership=5, x=50.0 + 3 * i, y=50.0) for i in range(6)]
    gs = make_gs(esc)
    gs.current_phase = "movement"
    tc = TurnController(gs, DiceStub([7]))        # 7 <= Ld 6? no: fails at Ld 6
    tc.command_check_failed = True                # another unit already failed
    assert not tc.checks_blocked([gs.get_ship_by_id("e0")])
    res = tc.issue_squadron_order([gs.get_ship_by_id(f"e{i}") for i in range(6)], "lock_on")
    assert res["needed"] == 6 and not res["success"]
    assert tc.checks_blocked([gs.get_ship_by_id("e0")])          # no second attempt
    assert oc.mob_ld(gs, [gs.get_ship_by_id("e0")]) is None      # one ship: no mob


def test_clan_authority_slots_mixed_squadrons_and_re_rolls():
    from src.ork_clans import authority_errors, reroll_clan_blocked
    from src.ship_catalog import find_ship_class
    kroozer, ram = find_ship_class("Kill Kroozer"), find_ship_class("Ravager Attack Ship")
    goff = "Clan: Goffs (Warboss)"
    under = "Clan: Goffs (under a Boss's authority)"
    boss = {"entry": kroozer, "upgrades": ["Ork Warboss", goff, "Boss title: Big Boss"]}
    rows = [boss, {"entry": kroozer, "upgrades": [under]}]
    assert authority_errors(rows) == []                   # a Big Boss: one more ship
    rows.append({"entry": kroozer, "upgrades": [under]})
    assert any("Bosses allow 1" in e for e in authority_errors(rows))
    sq = [{"entry": ram, "upgrades": [under], "squadron_id": "a"},
          {"entry": ram, "upgrades": [under], "squadron_id": "a"}]
    assert authority_errors([boss] + sq) == []           # a squadron counts once
    sq[1]["upgrades"] = ["Clan: Snakebites"]
    assert any("mixes clans" in e for e in authority_errors([boss] + sq))
    b = make_ship(special_rules=["clan:goffs"])
    assert reroll_clan_blocked(b, make_ship(special_rules=["clan:snakebites"]))
    assert not reroll_clan_blocked(b, make_ship(special_rules=[]))


def test_ai_pass_chance_counts_mob_rule():
    from src import ai_player
    from src.ai_hazards import p_sum_at_most
    sq = [make_ship(id=f"o{i}", player=1, faction="orks", ship_type="escort", squadron_id="s",
                    leadership=5, x=50.0 + 3 * i, y=50.0) for i in range(6)]
    gs = make_gs(sq + [make_ship(id="e", player=2, x=150.0, y=150.0)])
    p = ai_player.order_reader(gs, 1)._pass_chance(gs.get_ship_by_id("o0"), "lock_on")
    assert abs(p - p_sum_at_most(2, 6)) < 1e-9       # six ships: Ld 6 beats Ld 5
