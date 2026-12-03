"""Dark Eldar shadowfields, owner rulings 2026-12-03 (docs/RULINGS.md):
tracking marks off by default; Remastered's save against teleport attacks
(GameState.rule_shadowfield_teleport) and its one save against a ram or
boarding attempt (rule_shadowfield_ram_board), both on by default, each
switchable back to XR (no protection)."""
from tests.conftest import make_ship, make_gs_raids, DiceStub
from src.hit_and_run import resolve_teleport_attack
from src.combat import resolve_ram
from src.boarding import resolve_boarding
from src.ai_hazards import ram_vp, boarding_vp
from src.waves import raid_squadron_value

DE = ["dark_eldar", "shadowfield"]
NO_BRACE = (lambda ship, msg: (False, False))


def _pair():
    de = make_ship(id="de", player=2, x=0.0, y=10.0, heading=180.0, hits_max=6,
                   shields_max=0, special_rules=list(DE), armor_prow="5+",
                   armor_side="5+", armor_rear="5+", turrets=0, points_value=180)
    foe = make_ship(id="f", player=1, x=0.0, y=0.0, heading=90.0, hits_max=8,
                    special_rules=["teleport_assault"], points_value=180)
    gs = make_gs_raids([de, foe])
    return gs, gs.get_ship_by_id("f"), gs.get_ship_by_id("de")


def test_defaults():
    gs, _f, _de = _pair()
    assert (gs.rule_tracking_marks, gs.rule_shadowfield_teleport,
            gs.rule_shadowfield_ram_board) == (False, True, True)


def test_teleport_raid_saved_on_2_plus():
    gs, f, de = _pair()
    dice = DiceStub([2])                      # the shadowfield save: 2+ saves the raid
    res = resolve_teleport_attack(f, de, dice, gs, NO_BRACE)
    assert res["shadowfield_saved"] == 1 and res["raid_rolls"] == []
    assert dice._idx == 1


def test_teleport_xr_switch_no_save():
    gs, f, de = _pair()
    gs.rule_shadowfield_teleport = False
    dice = DiceStub([1])                      # the raid itself: a 1, no effect
    res = resolve_teleport_attack(f, de, dice, gs, NO_BRACE)
    assert "shadowfield_saved" not in res and res["raid_rolls"] == [1]
    assert dice._idx == 1


def test_ram_saved_once_no_damage_either_way():
    gs, f, de = _pair()
    dice = DiceStub([3])                      # one save against the attempt
    res = resolve_ram(f, de, dice, gs)
    assert res.get("shadowfield_saved") and res["target_hits"] == res["rammer_hits"] == 0
    assert dice._idx == 1


def test_ram_failed_save_then_damage_not_saved():
    gs, f, de = _pair()
    # save fails (1); the rammer's 8 dice, the target's 3 back (half of 6): all
    # 1s miss; no per-hit shadowfield roll
    dice = DiceStub([1] * 12)
    res = resolve_ram(f, de, dice, gs)
    assert not res.get("shadowfield_saved") and len(res["target_rolls"]) == 8
    assert dice._idx == 12


def test_ram_xr_switch_no_save():
    gs, f, de = _pair()
    gs.rule_shadowfield_ram_board = False
    dice = DiceStub([1] * 11)
    resolve_ram(f, de, dice, gs)
    assert dice._idx == 11


def test_boarding_attempt_saved():
    gs, f, de = _pair()
    dice = DiceStub([4])
    res = resolve_boarding([f], de, dice, gs)
    assert res["winner"] == "none" and res["shadowfield_saved"] and not res["grapple"]
    assert dice._idx == 1


def test_carried_on_grapple_gets_no_save():
    gs, f, de = _pair()
    f.is_grappled = True
    f.grappled_with_id = de.id
    # the two boarding rolls (a draw) and each side's crit check, no save
    dice = DiceStub([3, 3, 3, 3])
    res = resolve_boarding([f], de, dice, gs)
    assert "shadowfield_saved" not in res and dice._idx == 4


def test_ai_values_count_the_saves(monkeypatch):
    import src.dark_eldar
    monkeypatch.setattr(src.dark_eldar, "raid_value", lambda *a, **k: 1.0)   # one raid = 1 VP
    gs, f, de = _pair()
    on = (ram_vp(f, de, gs), boarding_vp(f, de, gs),
          raid_squadron_value(de, gs, 1, f.special_rules, assault_boat=False, teleport=True))
    gs.rule_shadowfield_ram_board = False
    gs.rule_shadowfield_teleport = False
    off = (ram_vp(f, de, gs), boarding_vp(f, de, gs),
           raid_squadron_value(de, gs, 1, f.special_rules, assault_boat=False, teleport=True))
    assert all(b != 0 for b in off)
    for a, b in zip(on, off):
        assert abs(a - b / 6.0) < 1e-9       # a 2+ save lets 1 in 6 through
    # assault boats' raids always face the save (Xenos p.5)
    assert abs(raid_squadron_value(de, gs, 1, [], assault_boat=True) - 1 / 6.0) < 1e-9
    assert raid_squadron_value(f, gs, 2, [], assault_boat=True) == 1.0


# ── Owner ruling 2026-12-03: the save replaces XR's extra protections ──────
from src.combat import ram_ld_dice, resolve_nova_cannon   # noqa: E402
from src.ai_hazards import nova_expected_hits              # noqa: E402
from tests.conftest import make_gs                         # noqa: E402


def test_ram_save_replaces_the_extra_ram_dice():
    gs, f, de = _pair()
    assert ram_ld_dice("cruiser", "cruiser", de, gs) == 2        # the save instead
    gs.rule_shadowfield_ram_board = False
    assert ram_ld_dice("cruiser", "cruiser", de, gs) == 4        # XR: +2D6


def _nova_setup():
    a = make_ship(id="a", player=1, x=0.0, y=0.0, heading=0.0)
    de = make_ship(id="de", player=2, x=60.0, y=0.0, hits_max=6, shields_max=0,
                   special_rules=list(DE))
    return make_gs([a, de])


def test_nova_cannon_hit_faces_a_save_per_hit_no_extra_scatter():
    gs = _nova_setup()
    # scatter die 'Hit', D6 4 hits on the centre, shadowfield saves 2, 1, 6, 3 (2+)
    dice = DiceStub([1, 4, 2, 1, 6, 3])
    r = resolve_nova_cannon(gs.get_ship_by_id("a"), 60.0, 0.0, dice, gs)
    assert r["scatter_distance"] == 0 and r["ship_hits"]["de"]["hits"] == 1
    assert dice._idx == 6


def test_nova_cannon_xr_switch_scatters_instead():
    gs = _nova_setup()
    gs.rule_shadowfield_nova = False
    dice = DiceStub([1, 6])                  # 'Hit' rolled, but scatters 1D6 (6cm): no hit
    r = resolve_nova_cannon(gs.get_ship_by_id("a"), 60.0, 0.0, dice, gs)
    assert r["scatter_distance"] == 6 and "de" not in r["ship_hits"]
    assert dice._idx == 2


def test_ai_nova_estimate_follows_the_switch():
    gs = _nova_setup()
    de = gs.get_ship_by_id("de")
    plain = nova_expected_hits(60.0, de)
    assert abs(nova_expected_hits(60.0, de, gs) - plain / 6.0) < 1e-9
    gs.rule_shadowfield_nova = False
    assert nova_expected_hits(60.0, de, gs) < plain


def test_dark_eldar_bombers_reroll_attacks():
    from src.waves import bombers_reroll
    assert bombers_reroll(["dark_eldar"]) and bombers_reroll(["eldar_mms"])
    assert not bombers_reroll(["chaos"])


# ── Remastered: a blast marker per save; strength weapons and every raid ────
from src.combat import resolve_lances                  # noqa: E402
from src.dark_eldar import shadowfield_need_vs          # noqa: E402

LANCE = {"name": "Lance", "weapon_type": "lance", "strength": 2, "range_cm": 30}


def test_saved_lance_hits_place_blast_markers_in_contact():
    gs, f, de = _pair()
    dice = DiceStub([4, 5, 3, 1])            # two hits; saves 3 (saved), 1 (not)
    sr = resolve_lances(f, de, LANCE, dice, gs=gs)
    assert sr.hits == 1 and len(gs.blast_markers) == 1 and dice._idx == 4
    bm = gs.get_blast_markers()[0]
    from math import hypot
    assert hypot(bm.x - de.x, bm.y - de.y) <= de.base_radius + 2.5   # touching its base


def test_xr_switch_places_no_blast_marker():
    gs, f, de = _pair()
    gs.rule_shadowfield_remastered = False
    dice = DiceStub([4, 5, 3, 1])
    sr = resolve_lances(f, de, LANCE, dice, gs=gs)
    assert sr.hits == 1 and gs.blast_markers == [] and dice._idx == 4


def test_saved_ram_places_one_blast_marker():
    gs, f, de = _pair()
    resolve_ram(f, de, DiceStub([2]), gs)
    assert len(gs.blast_markers) == 1


def test_portals_and_strength_weapons_follow_the_remastered_switch():
    gs, f, de = _pair()
    assert shadowfield_need_vs(gs, de, "portal") == 2
    assert shadowfield_need_vs(gs, de, "strength") == 2
    gs.rule_shadowfield_remastered = False
    assert shadowfield_need_vs(gs, de, "portal") is None
    assert shadowfield_need_vs(gs, de, "strength") is None


def test_portal_raids_face_the_save():
    portal = {"name": "Portals", "weapon_type": "portal", "range_cm": 10, "strength": 3,
              "arcs": []}
    n = make_ship(id="n", player=1, x=50.0, y=50.0, hits_max=8, weapons=[dict(portal)],
                  special_rules=["necron", "reactive_hull:5", "necron_awake"])
    de = make_ship(id="de", player=2, x=58.0, y=50.0, hits_max=8, shields_max=0,
                   special_rules=list(DE))
    gs = make_gs_raids([n, de])
    dice = DiceStub([2, 4, 6])               # three portal raids, all saved (2+)
    res = resolve_teleport_attack(gs.get_ship_by_id("n"), gs.get_ship_by_id("de"),
                                  dice, gs, NO_BRACE)
    assert res["shadowfield_saved"] == 3 and len(gs.blast_markers) == 3
    assert dice._idx == 3


def test_massive_claws_hits_face_the_save():
    from src.tyranids import contact_attacks, massive_claws
    ty = make_ship(id="ty", player=1, x=0.0, y=0.0, hits_max=8, special_rules=["tyranid"],
                   weapons=[massive_claws(2)])
    de = make_ship(id="de", player=2, x=0.0, y=0.0, hits_max=8, shields_max=0,
                   special_rules=list(DE))
    gs = make_gs_raids([ty, de])
    de2 = gs.get_ship_by_id("de")
    de2.x = ty.base_radius + de2.base_radius          # bases touching
    gs.update_ship(de2)
    dice = DiceStub([4, 5, 2, 1, 1])                   # 2 hits; saves 2 (saved), 1; no crit
    out = contact_attacks(gs, dice, "ty")
    assert out[0]["hits"] == 1 and len(gs.blast_markers) == 1
    assert dice._idx == 5
