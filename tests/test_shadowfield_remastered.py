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
