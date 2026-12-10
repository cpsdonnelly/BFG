

def test_soopa_boostas_and_the_kroozers_zzapp_gunz_swaps():
    from src.ship_catalog import find_ship_class
    from src.movement import aaf_bonus_dice
    from src.models import Ship
    kk = find_ship_class("Kill Kroozer")
    d = kk.to_ship_dict("k", 1, upgrades=["Prow zzapp gunz (D3+1)", "Soopa boostas"])
    names = {w["name"]: w for w in d["weapons"]}
    assert "Prow Heavy Gunz" not in names and names["Prow Zzapp Gunz"]["strength_dice"] == "D3+1"
    assert names["Prow Zzapp Gunz"]["hits_on"] == 5 and d["speed"] == kk.speed + 5
    plain = Ship.from_dict(kk.to_ship_dict("p", 1))
    assert aaf_bonus_dice(Ship.from_dict(d)) == aaf_bonus_dice(plain) + 1
    # built-in soopa boostas: the +1D6 without a second +5cm
    deth = find_ship_class("Dethdeala (0-1)")
    assert "soopa_boostas" in deth.special_rules and deth.speed == 25


def test_grabbin_klaws_hold_on_two_fours():
    from src.orks import grabbin_klaws_hold
    from tests.conftest import DiceStub, make_gs, make_ship
    ork = make_ship(id="o", player=1, special_rules=["grabbin_klaws"])
    ork2 = make_ship(id="o2", player=1, special_rules=["grabbin_klaws"])
    foe = make_ship(id="f", player=2)
    gs = make_gs([ork, ork2, foe])
    d = DiceStub([4, 5])
    assert grabbin_klaws_hold(gs, d, [ork], foe) and d._idx == 2
    d = DiceStub([4, 3])
    assert not grabbin_klaws_hold(gs, d, [ork], foe) and d._idx == 2
    d = DiceStub([6, 2])                       # two sets: a D6 each, two 4+ needed
    assert not grabbin_klaws_hold(gs, d, [ork, ork2], foe) and d._idx == 2
    crippled = make_ship(id="c", player=1, special_rules=["grabbin_klaws"], hits_remaining=3)
    gs2 = make_gs([crippled, foe])
    d = DiceStub([])
    assert not grabbin_klaws_hold(gs2, d, [crippled], foe) and d._idx == 0


def test_magno_tracktor_beam_stops_the_move_on_contact_and_boards():
    from src.orks import magno_stop
    from src.movement import MovementResult
    from tests.conftest import make_gs, make_ship
    ork = make_ship(id="o", player=1, x=100, y=100, heading=0, special_rules=["magno_tracktor"])
    foe = make_ship(id="f", player=2, x=140, y=100, heading=0)
    gs = make_gs([ork, foe])
    gs.rule_boarding = True

    def move():
        r = MovementResult()
        r.path = [(100, 100), (160, 100)]
        r.final_x, r.final_y, r.final_heading, r.total_distance = 160, 100, 0, 60
        return r
    r = move()
    t = magno_stop(gs, gs.get_ship_by_id("o"), r, choose=lambda s, t: True)
    from src.geometry import BASE_CONTACT_MARGIN_CM
    reach = ork.base_radius + foe.base_radius + BASE_CONTACT_MARGIN_CM
    assert t.id == "f" and abs(r.final_x - (140 - reach)) < 1e-6 and r.final_y == 100
    assert abs(r.total_distance - (r.final_x - 100)) < 1e-6 and len(r.path) == 2
    r = move()                                    # declined: the move stands
    assert magno_stop(gs, gs.get_ship_by_id("o"), r, choose=lambda s, t: False) is None
    assert r.final_x == 160
    plain = make_ship(id="p", player=1, x=100, y=100, heading=0)
    gs2 = make_gs([plain, foe]); gs2.rule_boarding = True
    assert magno_stop(gs2, gs2.get_ship_by_id("p"), move(), choose=lambda s, t: True) is None


def test_magno_tracktor_beam_is_a_fleet_option():
    from src.ship_catalog import find_ship_class
    d = find_ship_class("Kill Kroozer").to_ship_dict("k", 1, upgrades=["Magno-tracktor beam"])
    assert "magno_tracktor" in d["special_rules"]


def test_magno_tracktor_decision_is_kept_for_replays():
    from src.orks import magno_stop
    from src.movement import MovementResult
    from tests.conftest import make_gs, make_ship
    ork = make_ship(id="o", player=1, x=100, y=100, heading=0, special_rules=["magno_tracktor"])
    foe = make_ship(id="f", player=2, x=140, y=100, heading=0)
    gs = make_gs([ork, foe]); gs.rule_boarding = True
    r = MovementResult()
    r.path = [(100, 100), (160, 100)]
    r.final_x, r.final_y, r.total_distance = 160, 100, 60
    assert magno_stop(gs, ork, r, choose=lambda s, t: False) is None
    assert r.magno_target is None
    assert magno_stop(gs, ork, r, choose=lambda s, t: True) is None   # declined stays declined
    assert r.final_x == 160


def test_magno_tracktor_default_stops_only_when_the_boarding_pays():
    from src.orks import magno_stop
    from src.movement import MovementResult
    from tests.conftest import make_gs, make_ship

    def run(ork_hits, foe_hits):
        ork = make_ship(id="o", player=1, x=100, y=100, heading=0, hits_max=ork_hits, hits_remaining=ork_hits, points_value=200,
                        special_rules=["magno_tracktor"])
        foe = make_ship(id="f", player=2, x=140, y=100, heading=0, hits_max=foe_hits, hits_remaining=foe_hits, points_value=200)
        gs = make_gs([ork, foe]); gs.rule_boarding = True
        r = MovementResult()
        r.path = [(100, 100), (160, 100)]
        r.final_x, r.final_y, r.total_distance = 160, 100, 60
        return magno_stop(gs, gs.get_ship_by_id("o"), r)
    assert run(20, 2) is not None        # a big ship against a weak one
    assert run(2, 20) is None            # the weak one doesn't go in
