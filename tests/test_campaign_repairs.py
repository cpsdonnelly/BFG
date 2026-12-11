import json

from src.campaign import apply_repairs, hull_repair_possible


def test_campaign_hull_repairs_stop_at_the_crippled_threshold(tmp_path):
    fleet = tmp_path / "fleet.json"
    fleet.write_text(json.dumps({
        "ships": [{"id": "s", "hits_remaining": 3, "hits_max": 8}]
    }))

    remaining = apply_repairs(
        str(fleet),
        [{"ship_id": "s", "action": "hull"}] * 2,
        budget=20)

    ship = json.loads(fleet.read_text())["ships"][0]
    assert ship["hits_remaining"] == 4
    assert remaining == 10
    assert not hull_repair_possible(ship)
