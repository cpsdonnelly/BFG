"""Tests for src/ship_catalog.py — ship classes built from the BFG:XR booklet."""
import json

from src.booklet_ships import SHIPS_JSON, LEADERSHIP_TABLES
from src.ship_catalog import (
    list_factions, get_faction_ships, get_ship_class, find_ship_class,
    get_upgrades_for_ship, faction_display_name,
)

BOOKLET = {r["name"]: r for r in json.load(open(SHIPS_JSON))["ships"]}


def _weapon(entry, name):
    return next(w for w in entry.weapons if w["name"] == name)


# ── Factions ─────────────────────────────────────────────────────────────────

def test_all_thirteen_booklet_factions_present():
    assert len(list_factions()) == 13                     # + Dark Eldar, Tyranids (export 14)
    assert "dark_eldar" in list_factions() and "tyranids" in list_factions()
    assert "imperial_navy_gothic" in list_factions()      # id kept for saved fleets
    assert "tau_kororvesh" in list_factions()


def test_every_booklet_ship_is_in_the_catalog():
    entries = [e for f in list_factions() for e in get_faction_ships(f, include_unsupported=True)]
    designed = [e for e in entries if e.ship_class.startswith("Venerable Strike Cruiser (")]
    # The Tyranid Bio-Cruiser is listed once per gene template (four), plus the
    # Gestating Fleet's Scylla with its synapse node (src/tyranids.py)
    bio = [e for e in entries if e.ship_class.startswith("Tyranid Bio-Cruiser (")
           or e.ship_class == "Scylla Strain Bio-Cruiser w/ Synapse Node"]
    assert len(bio) == 5
    # the Tyranid lists' two ordnance swarms (tyranids.swarm_entries) aren't rows
    swarms = [e for e in entries if any(r.startswith("ordnance_swarm:") for r in e.special_rules)]
    assert len(swarms) == 2
    assert len(entries) - len(designed) - len(bio) - len(swarms) == len(BOOKLET) - 1 == 227
    assert len(designed) == 17          # every non-unique Navy / Chaos GC, BC and heavy cruiser


def test_display_names_follow_the_booklet():
    assert faction_display_name("imperial_navy_gothic") == "Imperial Navy"
    assert faction_display_name("tau_kororvesh") == "Tau & Allies"
    assert faction_display_name("orks") == "Orks"
    assert faction_display_name("some_unknown_faction") == "Some Unknown Faction"


# ── Stats come straight from the booklet ─────────────────────────────────────

def test_lunar_stats_match_booklet():
    e = get_ship_class("imperial_navy_gothic", "Lunar Cruiser")
    b = BOOKLET["Lunar Cruiser"]
    assert (e.points_cost, e.hits_max, e.speed, e.turn_angle, e.shields_max, e.turrets) == \
        (b["points"], b["hits"], b["speed_cm"], b["turn_deg"], b["shields"], b["turrets"])
    assert (e.armor_prow, e.armor_side) == ("6+", "5+")
    assert (e.ship_type, e.base_size) == ("cruiser", "small")


def test_lunar_weapons_one_entry_per_mount():
    e = get_ship_class("imperial_navy_gothic", "Lunar Cruiser")
    assert _weapon(e, "Port Lances") == {"name": "Port Lances", "weapon_type": "lance",
                                         "range_cm": 30, "strength": 2, "arcs": ["left"]}
    assert _weapon(e, "Starboard Macrobatteries")["arcs"] == ["right"]
    torps = _weapon(e, "Prow Torps")
    assert (torps["weapon_type"], torps["strength"], torps["torpedo_speed"],
            torps["torpedo_type"], torps["arcs"]) == ("torpedo", 6, 30, "standard", ["front"])


def test_battleship_type_and_large_base():
    e = get_ship_class("imperial_navy_gothic", "Emperor Battleship")
    assert (e.ship_type, e.base_size) == ("battleship", "large")
    assert "ponderous" in e.special_rules


def test_carrier_launch_bays_use_imperial_craft_and_booklet_speeds():
    e = get_ship_class("imperial_navy_gothic", "Emperor Battleship")
    bays = [w for w in e.weapons if w["weapon_type"] == "launch_bay"]
    assert [b["name"] for b in bays] == ["Port Launch Bays", "Starboard Launch Bays"]
    assert bays[0]["strength"] == 4
    assert bays[0]["craft_speeds"]["fury_fighter"] == 30
    assert bays[0]["craft_speeds"]["starhawk_bomber"] == 20


def test_nova_cannon_conversion():
    e = get_ship_class("imperial_navy_gothic", "Apocalypse Battleship")
    nova = next(w for w in e.weapons if w["weapon_type"] == "nova_cannon")
    assert (nova["range_cm"], nova["min_range_cm"], nova["arcs"]) == (150, 30, ["front"])


def test_tau_terms_follow_tau_rules():
    e = get_ship_class("tau_kororvesh", "Custodian Battleship")
    assert _weapon(e, "Port Railguns")["weapon_type"] == "battery"       # Railguns = macrobatteries
    assert _weapon(e, "Port Railguns")["arcs"] == ["left", "front"]
    assert _weapon(e, "Port Ion Cannons")["weapon_type"] == "lance"      # Ion Cannon = lance
    launcher = _weapon(e, "Prow Gravitic Launcher")
    assert (launcher["torpedo_type"], launcher["torpedo_speed"],
            launcher.get("torpedo_speed_min")) == ("guided", 40, 20)
    bay = next(w for w in e.weapons if w["weapon_type"] == "launch_bay")
    assert bay["craft_speeds"] == {"manta": 20, "barracuda": 25}
    assert e.playable                                                    # gravitic hooks: no battle effect


def test_towed_escort_is_marked():
    e = get_ship_class("tau_kororvesh", "Warden Gunship")
    assert e.ship_type == "escort" and "towed" in e.special_rules and e.playable


def test_boarding_torpedo_option_is_kept():
    e = get_ship_class("space_marines", "Vanguard Cruiser")
    torps = next(w for w in e.weapons if w["weapon_type"] == "torpedo")
    assert torps.get("boarding_torpedoes") is True


# ── Old catalog names and owner rulings ──────────────────────────────────────

def test_old_catalog_names_still_resolve():
    assert get_ship_class("imperial_navy_gothic", "Gothic Class Cruiser").ship_class == "Gothic Cruiser"
    assert find_ship_class("Endeavour Class Light Cruiser").ship_class == "Endeavour Light Cruiser"


def test_hero_and_messenger_map_to_booklet_starships():
    assert find_ship_class("Hero Class Cruiser").ship_class == "Hero Starship"
    messenger = find_ship_class("Messenger Class Light Cruiser")
    assert (messenger.ship_class, messenger.ship_type) == ("Messenger Starship", "escort")


def test_wrong_faction_or_unknown_name_returns_none():
    assert get_ship_class("imperial_navy_gothic", "Custodian Battleship") is None
    assert find_ship_class("Nonexistent Class") is None
    assert get_faction_ships("made_up_faction") == []


# ── Unsupported ships are listed with reasons ────────────────────────────────

def test_ork_ships_listed_with_reasons_when_not_playable():
    # Gunz, Heavy Gunz, random values, three Armour values and Fighta-Bommerz
    assert sorted(e.ship_class for e in get_faction_ships("orks")) == [
        "Basha Lite Kroozer", "Brute Ramship", "Dethdeala (0-1)", "Gorbag's Revenge (0-1)",
        "Grunt Assault Ship", "Hammer Battlekroozer", "Kill Kroozer", "Kroolboy (0-1)",
        "Onslaught Attack Ship", "Ork Rok", "Ork Space Hulk", "Ravager Attack Ship",
        "Savage Gunship", "Slamblasta (0-1)", "Terror Ship"]
    orks = get_faction_ships("orks", include_unsupported=True)
    assert len(orks) == 15
    assert all(e.playable for e in orks)
    reasons = {r for e in orks for r in e.unsupported}
    assert "Zzapp Gunz not modelled yet" not in reasons    # built: lances on 5+ (To do 5)
    assert not any("variable firepower" in r or "launch bay strength" in r
                   or "attack craft" in r for r in reasons)


def test_multi_role_craft_in_catalog():
    vanguard = get_ship_class("space_marines", "Vanguard Cruiser")
    assert vanguard.playable
    assert [w["craft_types"] for w in vanguard.weapons if w["weapon_type"] == "launch_bay"] == [
        ["thunderhawk"]]
    inq = find_ship_class("Inquisitorial Cruiser")
    assert inq.playable and ["gun_cutter"] in [w.get("craft_types") for w in inq.weapons]
    gorbag = find_ship_class("Gorbag's Revenge (0-1)")
    bays = [w for w in gorbag.weapons if w["weapon_type"] == "launch_bay"]
    assert [(w["strength"], w.get("strength_dice")) for w in bays] == [
        (4, "D3+1"), (2, None), (2, None)]                 # max counts for the craft limit
    assert bays[0]["craft_types"] == ["fighta_bommer", "assault_boat"]
    assert bays[0]["craft_speeds"] == {"fighta_bommer": 25, "assault_boat": 30}


def test_every_playable_ship_has_complete_stats():
    for f in list_factions():
        for e in get_faction_ships(f):
            if {"minefield_area", "orbital_mine"} & set(e.special_rules) or any(
                    r.startswith("ordnance_swarm:") for r in e.special_rules):
                continue                    # mine units, swarms: no stat block
            assert e.ship_type in ("battleship", "cruiser", "escort", "defense"), e.ship_class
            if "immobile" in e.special_rules:      # defences that never move
                assert e.speed == 0 and e.ship_type == "defense", e.ship_class
            elif "rok_movement" in e.special_rules:   # Roks / Warspheres never turn
                assert e.speed > 0 and e.turn_angle == 0, e.ship_class
            else:
                assert e.speed > 0 and e.turn_angle > 0, e.ship_class
            assert e.hits_max > 0, e.ship_class
            assert e.armor_prow.endswith("+") and e.armor_side.endswith("+"), e.ship_class
            # unarmed convoy ships (Fast Clipper) carry cargo, not guns
            # Tyranid escorts and the either / or Craftworld ships choose their
            # weapons in the fleet builder
            # the Nicassar Rig: gravitic hooks, "no offensive weapons"
            # the Rogue Trader Man O' War is built from its options (src/man_o_war.py)
            assert e.weapons or "fire_ship" in e.special_rules \
                or any(u.name.startswith("MoW P/S set:") for u in e.upgrades_available) \
                or any(r.startswith(("transport:", "hooks:")) for r in e.special_rules) \
                or any(r.startswith(("tyranid_slot:weapon", "required_group:eldar_"))
                       for u in e.upgrades_available for r in u.restrictions), e.ship_class


# ── Leadership and upgrades ──────────────────────────────────────────────────

def test_leadership_is_rolled_on_the_faction_table():
    assert get_ship_class("imperial_navy_gothic", "Lunar Cruiser").leadership_table == "Default"
    assert get_faction_ships("adeptus_mechanicus")[0].leadership_table == "Mechanicus"
    assert get_faction_ships("space_marines")[0].leadership_table == "Astartes"
    assert get_faction_ships("orks", True)[0].leadership_table == "Orks"
    assert LEADERSHIP_TABLES["Default"] == [6, 7, 7, 8, 8, 9]


def test_to_ship_dict_carries_leadership_table_and_booklet_points():
    e = get_ship_class("imperial_navy_gothic", "Lunar Cruiser")
    d = e.to_ship_dict(name="INS Test", player=1)
    assert (d["ship_class"], d["points_value"], d["leadership"], d["leadership_table"]) == \
        ("Lunar Cruiser", 180, 0, "Default")


def test_booklet_ships_without_options_have_no_upgrades():
    # Lunar: the Navy torpedo types, its nova cannon refit and commanders
    from src.booklet_options import commander_names
    cmd = set(commander_names("Imperial Navy"))
    assert {u.name.split(":")[0] for u in get_upgrades_for_ship(
        get_ship_class("imperial_navy_gothic", "Lunar Cruiser")) if u.name not in cmd} == {
        "Torpedoes", "Refit", "Commander", "Strategic Commander (+1 Ld, max 9)",
        "Strategic Commander", "Veteran Captain (+1 Ld, max 10)", "Veteran Captain",
        "Space Marine Captain", "Veteran honour guard (Space Marine Captain)",
        "Lord Admiral Rath (Ld 10)", "Lord Admiral Rath",
        # with an Inquisitorial Fleet Detachment (src/inquisition.py)
        *[f"Inquisitor{' Lord' if lord else ''} (Ordo {o}, Ld {10 if lord else 9})"
          for o in ("Hereticus", "Xenos", "Malleus") for lord in (False, True)],
        "Inquisitor", "Elite Captain (+1 Ld, max 9)", "Elite Captain", "Inquisitorial retinue",
        "Ordo Hereticus", "Ordo Xenos", "Ordo Malleus", "Grey Knight Purifiers (Banisher)",
        "Radical Ordo Malleus", "Radical Ordo Xenos"}


def test_old_defense_spelling_still_resolves():
    from src.ship_catalog import find_ship_class
    e = find_ship_class("Defense Monitor")
    assert e is not None and e.ship_class == "Defence Monitor"
