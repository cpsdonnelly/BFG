"""The AI list builder (To do 24) and its random-choice log (To do 31)."""
import collections
import pytest
from src.list_builder import build_random_fleet, ListBuilder, ship_size, _shortfall
from src.fleet_lists import ALL_LISTS
from src.fleet_loader import fleet_to_ships


@pytest.mark.parametrize("key", [fl["key"] for fl in ALL_LISTS
                                 if fl.get("kind", "fleet") == "fleet"][::4])
def test_random_fleets_keep_their_list_rules(key):
    d = build_random_fleet(key, 1000, seed=1)
    assert d["problems"] == [], d["problems"]
    assert 0 < d["total_points"] <= 1000
    assert fleet_to_ships(d, 1)                 # the game loads it


def test_the_same_seed_builds_the_same_fleet_and_logs_its_choices():
    a = build_random_fleet("navy_gothic", 1000, seed=5)
    b = build_random_fleet("navy_gothic", 1000, seed=5)
    assert [s["name"] for s in a["ships"]] == [s["name"] for s in b["ships"]]
    whats = {c["what"] for c in a["random_choices"]}
    assert {"personality", "escorts", "ship"} & whats and "attempt" in whats


def test_carrier_heavy_takes_the_biggest_carrier_and_its_requirements(monkeypatch):
    # no detachment here: a detachment build is a valid fleet of another mix (its own
    # test below), and this one checks the carrier-heavy choices alone (To do 24)
    monkeypatch.setattr(ListBuilder, "_pick_detachment", lambda self: "")
    d = build_random_fleet("navy_gothic", 1000, "carrier", seed=3)
    names = collections.Counter(s["name"] for s in d["ships"])
    assert names["Emperor Battleship"] == 1 and d["problems"] == []
    # escorts: 2D3 of at most two classes (owner), not padding
    esc = {s["name"] for s in d["ships"] if s["ship_type"] == "escort"}
    assert len(esc) <= 2


def test_an_impossible_personality_is_replaced_and_logged():
    b = ListBuilder("tau_demiurg_war_host", 1000, "grand_cruiser", seed=1)
    b.build()
    assert any(c.get("unavailable") == "grand_cruiser" for c in b.choices)


def test_shortfall_reads_how_far_a_rule_is_from_being_met():
    assert _shortfall("X (Xenos p.13): 3 capital ship(s) need at least 9 escorts (5 taken).") == 4
    assert _shortfall("Sword of Eldanesh (Alaitoc): 3 taken, at most 1.") == 2
    assert _shortfall("5 towed dhow(s) but gravitic hooks for only 0.") == 5


def test_ship_sizes():
    from src.ship_catalog import find_ship_class
    assert ship_size(find_ship_class("Emperor Battleship")) == "battleship"
    assert ship_size(find_ship_class("Mars Battlecruiser")) == "heavy_cruiser"
    assert ship_size(find_ship_class("Dauntless Light Cruiser")) == "light_cruiser"


def test_escort_squadron_sizes_follow_the_list():
    from src.fleet_lists import escort_squadron_errors, escort_squadron_limits
    from src.ship_catalog import find_ship_class
    assert escort_squadron_limits("tyranid_vanguard")["min"] == 6
    assert escort_squadron_limits("tyranid_hive")["max"] == 12
    assert escort_squadron_limits("navy_gothic") == {"min": 2, "max": 6, "two_hit_max": 4,
                                                     "kraken_weight": 1, "kraken_max": None,
                                                     "mix": False}
    kraken = {"entry": find_ship_class("Kraken")}
    drone = {"entry": find_ship_class("Vanguard Drone")}
    # Kraken count two: 3 Kraken + 1 drone is 7, fine in the Vanguard's 6-12
    assert escort_squadron_errors("tyranid_vanguard", [kraken] * 3 + [drone], "a") == []
    assert escort_squadron_errors("tyranid_vanguard", [drone] * 5, "a") != []      # 5 < 6
    assert any("Kraken" in e for e in
               escort_squadron_errors("tyranid_hive", [kraken] * 5, "a"))        # 4 at most
    cobra = {"entry": find_ship_class("Cobra Destroyer")}
    assert escort_squadron_errors("navy_gothic", [cobra] * 7, "a") != []         # 2-6


def test_commander_placement_follows_the_list():
    from src.fleet_lists import commander_placement_errors
    from src.fleet_model import make_fleet_row
    from src.ship_catalog import find_ship_class
    styx = make_fleet_row(find_ship_class("Styx Heavy Cruiser"), list_key="chaos_incursion")
    murder = make_fleet_row(find_ship_class("Murder Cruiser"), list_key="chaos_incursion",
                            upgrades=["Chaos Lord (Ld 8)"])
    assert commander_placement_errors("chaos_incursion", [styx, murder])    # not the dearest
    murder["upgrades"], styx["upgrades"] = [], ["Chaos Lord (Ld 8)"]
    assert commander_placement_errors("chaos_incursion", [styx, murder]) == []
    d = build_random_fleet("admech_explorator", 1500, "battleship", seed=2)
    assert d["problems"] == []


@pytest.mark.parametrize("key", ["rt_expedition", "rt_wolf_pack"])
def test_rogue_trader_lists_take_a_warrant_on_the_commander(key):
    """A Rogue Trader force needs a Warrant of Trade on its commander's ship (it sets
    the Fortune rating); the builder used to leave it off (To do 24)."""
    from src.fortune import _warrant, WARRANT
    for seed in (1, 2, 3):
        d = build_random_fleet(key, 1000, seed=seed)
        assert d["problems"] == [], (seed, d["problems"])
        warrants = [u for s in d["ships"] for u in s.get("upgrades", [])
                    if u.startswith(WARRANT)]
        assert len(warrants) == 1, (seed, warrants)


def test_builds_take_detachments_and_keep_the_rules():
    """Some builds take a joining fleet detachment (To do 24); each stays valid, and
    the saved fleet names the detachment it took."""
    taken = []
    for seed in range(1, 7):
        d = build_random_fleet("navy_gothic", 1000, seed=seed)
        assert d["problems"] == [], (seed, d["problems"])
        taken += d["detachments"]
    assert taken, "no build took a detachment in six seeds"
    assert all(k in ("inq_detachment", "rt_detachment") for k in taken)


@pytest.mark.parametrize("det", ["rt_detachment", "inq_detachment"])
def test_a_forced_detachment_builds_a_valid_fleet(det):
    """Each detachment's own requirements are met by the builder: the Rogue Trader's
    commander (who also serves as the joined fleet's commander) and Warrant, the
    Inquisitor (To do 24)."""
    for seed in (1, 2, 3):
        b = ListBuilder("navy_gothic", 1000, None, seed)
        b._pick_detachment = lambda det=det: det
        rows, errs = b.build()
        assert errs == [], (seed, errs)
        assert b.detachment == det, (seed, b.detachment)
