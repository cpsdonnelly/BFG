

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
