"""Rogue Trader Fortune (05_rogue-traders.md; src/fortune.py)."""
from src.ship_catalog import find_ship_class
from src import fortune as ft

MOW = find_ship_class("Rogue Trader Man O' War (base Brig)")
CARRACK = find_ship_class("Rogue Trader Carrack")
SLOOP = find_ship_class("Rogue Trader Sloop")
CUTTER = find_ship_class("Xenos Cutter")
CITADEL = find_ship_class("Citadel Commerce Vessel")
LUNAR = find_ship_class("Lunar Cruiser")


def _row(entry, ups=(), sq=None):
    return {"entry": entry, "upgrades": list(ups), "squadron_id": sq}


def test_warrant_options_on_the_commander():
    names = {u.name for u in MOW.upgrades_available}
    assert "Warrant of Trade: Self-Promotion" in names


def test_rating_and_spending():
    rows = [_row(MOW, ["Lord Captain (Ld 8)", "Warrant of Trade: Imperial Trade Mandate",
                       "Rogue Trader Man O' War: Galleon"]),
            _row(CARRACK), _row(SLOOP, sq="s"), _row(SLOOP, sq="s"), _row(SLOOP, sq="s")]
    # convoy 2 + 3 x 0.5 = 3.5 -> 3, +50% -> 4; base 3
    assert ft.rating(rows, "rt_expedition") == 7
    galleon = next(u for u in MOW.upgrades_available if "Galleon" in u.name
                   and "Grand" not in u.name)
    rows[0]["upgrades"][2] = galleon.name
    assert galleon.fortune == 2 and ft.spent(rows, "rt_expedition") == 2
    assert ft.fortune_errors(rows, "rt_expedition") == []


def test_refits_escalate_and_limits():
    rows = [_row(MOW, ["Lord Captain (Ld 8)", "Warrant of Trade: Exiled from Power",
                       "Imperial refit: Targeting Matrix", "Xenos refit: Piercing Ammunition"])]
    assert ft.spent(rows, "rt_expedition") == 1 + 2        # two Weapon refits: 1 then 2
    assert any("Fortune: 3 spent" in e for e in ft.fortune_errors(rows, "rt_expedition"))
    rows[0]["upgrades"][1] = "Warrant of Trade: Recognition of Service"
    assert any("Xenos refits" in e for e in ft.fortune_errors(rows, "rt_expedition"))


def test_non_rt_capitals_cutters_and_missing_warrant():
    rows = [_row(MOW, ["Lord Captain (Ld 8)", "Warrant of Trade: Exiled from Power"]),
            _row(CITADEL), _row(LUNAR)]
    assert ft.rating(rows, "rt_expedition") == 1 + 1      # the Citadel; the Lunar counts as RT
    assert ft.spent(rows, "rt_expedition") == 1 + 1       # Citadel 1, Lunar 1
    rows = [_row(MOW, ["Lord Captain (Ld 8)"])] + [_row(CUTTER, sq="c")] * 4
    assert ft.spent(rows, "rt_detachment") == 2
    assert any("Warrant" in e for e in ft.fortune_errors(rows, "rt_detachment"))


def test_detachment_men_o_war_count_in_the_host_by_chassis():
    from src.fleet_lists import mow_proxies, mow_count_errors, LISTS
    host = LISTS["navy_gothic"]
    det = [_row(MOW, ["Lord Captain (Ld 8)", "Rogue Trader Man O' War: Galleon"]),
           _row(MOW, ["Rogue Trader Man O' War: Grand Galleon"])]
    for r in det:
        r["list"] = "rt_detachment"
    galleon = next(u.name for u in MOW.upgrades_available
                   if "Galleon" in u.name and "Grand" not in u.name)
    grand = next(u.name for u in MOW.upgrades_available if "Grand Galleon" in u.name)
    det[0]["upgrades"][1], det[1]["upgrades"][0] = galleon, grand
    secs = {p["entry"].ship_class for p in mow_proxies(host, det)}
    from src.fleet_lists import section_of
    names = {section_of(host, c)["name"] for c in secs}
    assert any("Cruiser" in n for n in names) and len(names) == 2
    assert mow_count_errors(det)                    # two men o' war, one captain
    det[1]["upgrades"].append("Bond-Captain (+1 Ld, max 8)")
    assert mow_count_errors(det) == []


def test_pirate_strike_cruiser_refits_in_the_wolf_pack_only():
    from src.booklet_options import ship_option_errors
    from src.fleet_lists import option_allowed
    sc = find_ship_class("Strike Cruiser")
    one_each = ["Pirate Imperial refit: Targeting Matrix", "Pirate Xenos refit: Refraction Shield"]
    assert ship_option_errors(sc, one_each) == []
    assert ship_option_errors(sc, ["Pirate Imperial refit: Targeting Matrix",
                                   "Pirate Imperial refit: Extra Turrets"])
    assert option_allowed(one_each[0], ["rt_wolf_pack"])
    assert not option_allowed(one_each[0], ["sm_crusade"])


def test_wolf_pack_pirate_escorts_follow_convoy_rules_unless_exempt():
    from src.fleet_loader import fleet_to_ships
    inf = find_ship_class("Infidel Raider")
    a = inf.to_ship_dict(name="a", player=1)
    b = inf.to_ship_dict(name="b", player=1, upgrades=[ft.EXEMPT])
    ships = fleet_to_ships({"fleet_list": "rt_wolf_pack", "ships": [a, b]}, 1)
    assert "convoy_rules" in ships[0].special_rules and ships[0].leadership == 7
    assert "convoy_rules" not in ships[1].special_rules
    from src.movement import aaf_bonus_dice
    assert aaf_bonus_dice(ships[0]) == 3
    rows = [_row(inf, [ft.EXEMPT], sq="p"), _row(inf, [ft.EXEMPT], sq="p")]
    assert ft.spent(rows, "rt_wolf_pack") == 1                # the exemption, once a squadron
