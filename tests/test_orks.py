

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
