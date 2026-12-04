"""The Rogue Trader Man O' War configuration (05_rogue-traders.md)."""
from src.ship_catalog import find_ship_class
from src.booklet_options import ship_option_errors

E = find_ship_class("Rogue Trader Man O' War (base Brig)")


def _build(chosen):
    assert ship_option_errors(E, chosen) == [], ship_option_errors(E, chosen)
    return E.to_ship_dict(name="m", player=1, upgrades=chosen)


def _w(d):
    return {w["name"]: (w["range_cm"], w["strength"], tuple(w["arcs"])) for w in d["weapons"]}


def test_example_1_brig():
    d = _build(["MoW P/S set: Small Macrobatteries 45cm FP4", "MoW prow: Lances 30cm FP3",
                "MoW: +1 Shield"])
    assert d["points_value"] == 115 and (d["hits_max"], d["speed"], d["shields_max"]) == (6, 25, 2)
    assert _w(d) == {"Port Macrobatteries": (45, 4, ("left",)),
                     "Starboard Macrobatteries": (45, 4, ("right",)),
                     "Prow Lances": (30, 3, ("front",))}


def test_example_2_galleon():
    d = _build(["MoW chassis: Galleon", "MoW P/S set: Large Macrobatteries 45cm FP6",
                "MoW P/S set: Long-Range Lances 45cm FP2", "MoW dorsal: Lances 60cm FP2",
                "MoW prow: Torps 30cm S6", "MoW: 6+ Prow Armour", "MoW: +1 Shield"])
    assert d["points_value"] == 250 and (d["hits_max"], d["speed"]) == (8, 20)
    assert d["armor_prow"] == "6+" and d["ship_type"] == "cruiser"


def test_same_range_type_and_arc_combine():
    d = _build(["MoW chassis: Grand Galleon", "MoW P/S set: Large Macrobatteries 45cm FP6",
                "MoW P/S set: Large Macrobatteries 45cm FP6 (2)",
                "MoW P/S set: Small Macrobatteries 45cm FP4"])
    assert _w(d)["Port Macrobatteries"] == (45, 16, ("left",))


def test_limits():
    assert ship_option_errors(E, [])                                     # a P/S set needed
    two = ["MoW P/S set: Small Macrobatteries 30cm FP6",
           "MoW P/S set: Small Macrobatteries 30cm FP6 (2)"]
    assert ship_option_errors(E, two)                                    # a brig: one set
    assert not ship_option_errors(E, two + ["MoW chassis: Galleon"])     # 8+ hits: one more
    assert ship_option_errors(E, ["MoW P/S set: Heavy Lances 30cm FP4"])          # galleon+
    assert ship_option_errors(E, ["MoW chassis: Galleon", "MoW prow: Lances 30cm FP3",
                                  "MoW P/S set: Small Macrobatteries 30cm FP6"])  # brig only
    line = _build(["MoW chassis: Ship of the Line", "MoW P/S set: Small Macrobatteries 30cm FP6"])
    assert line["ship_type"] == "battleship" and "ponderous" in line["special_rules"]


def test_counts_in_the_section_its_chassis_names():
    from src.fleet_lists import LISTS, section_of
    fl = LISTS["rt_wolf_pack"]
    assert section_of(fl, E.ship_class, [])["name"] == "Pirate Cruisers"
    assert section_of(fl, E.ship_class, ["MoW chassis: Galleon"])["name"] == "Pirate Cruisers"
    assert section_of(fl, E.ship_class, ["MoW chassis: Ship of the Line"])["name"] == \
        "Infamous Pirate Ships"
    ex = LISTS["rt_expedition"]
    assert section_of(ex, E.ship_class, ["MoW chassis: Grand Galleon"])["name"] == \
        "Expedition Flagship"


def test_veteran_bond_captains_one_per_two_men_o_war():
    from src.fleet_lists import fleet_list_errors
    from src.booklet_options import VET_BOND_CAPTAIN
    d = E.to_ship_dict(name="m", player=1, upgrades=[
        "MoW P/S set: Small Macrobatteries 30cm FP6", VET_BOND_CAPTAIN])
    assert d["leadership"] == 8 and d["own_rerolls"] == 1
    set1 = "MoW P/S set: Small Macrobatteries 30cm FP6"
    rows = [{"entry": E, "upgrades": [set1, VET_BOND_CAPTAIN], "list": "rt_expedition"},
            {"entry": E, "upgrades": [set1], "list": "rt_expedition"}]
    assert not any("Veteran Bond" in x for x in fleet_list_errors("rt_expedition", rows, 1000, []))
    rows[1]["upgrades"].append(VET_BOND_CAPTAIN)
    assert any("Veteran Bond" in x for x in fleet_list_errors("rt_expedition", rows, 1000, []))
