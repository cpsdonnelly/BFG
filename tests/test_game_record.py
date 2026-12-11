"""To do 21: a game record replays from its start state, rolls and decisions
alone (no AI consulted), phase by phase; a changed record is caught where it
first differs."""
import copy
import gzip
import json
from pathlib import Path

from src import game_record, recorder
from src.dice import DiceRoller, DiceSource, set_source
from src.game_state import GameState
from src.headless_game import HeadlessGame
from src.models import Ship
from src.replay_verify import replay, report
from src.ship_catalog import find_ship_class
from src.turn_controller import TurnController


def _record(tmp_path, system="igougo"):
    set_source(DiceSource(7, record=True))
    recorder.start_recording()
    gs = GameState(game_name="rec", game_seed=7)
    gs.table_width, gs.table_height, gs.dice_mode, gs.turn_limit = 120.0, 90.0, "auto", 4
    gs.turn_system = system
    for p, names, x in ((1, ["Lunar Class Cruiser", "Dauntless Class Light Cruiser"], 40.0),
                        (2, ["Murder Class Cruiser", "Infidel Class Raider"], 80.0)):
        for i, n in enumerate(names):
            d = find_ship_class(n).to_ship_dict(n, p, ship_id=f"p{p}_{i}")
            d.update(x=x, y=30.0 + 25 * i, heading=0.0 if p == 1 else 180.0, leadership=8)
            gs.add_ship(Ship.from_dict(d))
    tc = TurnController(gs, DiceRoller(mode="auto"), save_dir=str(tmp_path / "s"))
    game = HeadlessGame(tc)
    rec = game_record.begin(gs, {"test": True})
    res = game.play(timeout=120)
    out = json.loads(json.dumps(rec.finish(gs, res)))      # as written to a file
    game_record.end()
    recorder.stop_recording()
    return out


def test_a_recorded_game_replays_exactly_without_the_ai(tmp_path):
    rec = _record(tmp_path)
    assert not game_record.check(rec) and rec["marks"] and rec["rolls"]
    out = replay(rec, timeout=120)
    assert out["ok"], report(out)
    assert out["rolls_used"] == len(rec["rolls"])


def test_human_seat_golden_replays_its_action_and_prompt():
    path = Path(__file__).resolve().parents[1] / "golden" / "human_igougo.json.gz"
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        rec = json.load(fh)
    assert rec["start"]["ai_spectator"] is False
    assert rec["start"]["ai_player"] == 1
    assert any(e.get("kind") == "act_move" and e.get("player") == 2 and e.get("seat")
               for e in rec["events"])
    assert any(e.get("kind") == "prompt" and e.get("ask") == "yes_no"
               and e.get("title") == "Ships Haven't Moved" and e.get("answer") is True
               for e in rec["events"])
    out = replay(rec, timeout=120)
    assert out["ok"], report(out)


def test_an_alternate_activation_game_replays_exactly(tmp_path):
    rec = _record(tmp_path, "aa")
    assert any(e["kind"] == "aa_activated" for e in rec["events"])
    out = replay(rec, timeout=120)
    assert out["ok"], report(out)


def test_a_changed_record_is_caught_where_it_first_differs(tmp_path):
    rec = _record(tmp_path)
    bad = copy.deepcopy(rec)
    i = next(i for i, r in enumerate(bad["rolls"]) if r[1] == 2)  # a command check, say
    bad["rolls"][i][2] = [7 - v for v in bad["rolls"][i][2]]      # other dice
    out = replay(bad, timeout=120)
    assert not out["ok"] and "DIFFERENT" in report(out)
    assert out["difference"] is not None or out["error"]
    old = dict(rec, version=99)
    assert "version" in game_record.check(old)[0]
