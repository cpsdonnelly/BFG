from src.order_rules import order_allowed, order_error


def test_faction_order_restrictions_are_centralized():
    assert order_allowed("lock_on", ["eldar_mms"])
    assert not order_allowed("burn_retros", ["eldar_mms"])
    assert not order_allowed("unknown", ["eldar_mms"])
    assert order_error("burn_retros", ["eldar_mms"]) == \
        "Eldar may not use Burn Retros (MMS p.3)"

    assert not order_allowed("reload_ordnance", ["necron"])
    assert order_allowed("reload_ordnance", ["necron", "tomb_complex"])
    assert order_allowed("lock_on", ["necron"])
    assert order_error("reload_ordnance", ["necron"]) == \
        "Necron ships may not use Reload Ordnance (Xenos p.39)"


def test_controller_uses_the_shared_eldar_restriction():
    from tests.conftest import make_gs, make_ship
    from src.dice import DiceRoller
    from src.turn_controller import TurnController

    ship = make_ship(id="eldar", player=1, special_rules=["eldar_mms"])
    gs = make_gs([ship])
    tc = TurnController(gs, DiceRoller(mode="auto"))
    result = tc.issue_special_order(gs.get_ship_by_id("eldar"), "burn_retros")
    assert result["error"] == "Eldar may not use Burn Retros (MMS p.3)"
