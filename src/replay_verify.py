"""Replay verifier (To do 21): re-run a game record (src/game_record.py) and
report the first divergence. Every seat's movement, shooting, ordnance and end
phases are played from the record's events (replay.ReplaySeat, EndChoices),
its questions answered from them (prompts.ReplayPrompter) and its rolls taken
in order (dice.DiceSource in replay); a check point at the end of each phase
is compared with the record's."""
from __future__ import annotations

import os
import tempfile
from typing import Dict

PHASES = ("movement", "shooting", "ordnance", "end")


def replay(record: Dict, timeout: float = 600.0) -> Dict:
    """Replay `record`. Returns {"ok", "error", "difference", "marks",
    "result", "rolls_used", "rolls"}."""
    from . import game_record, recorder
    from .dice import DiceRoller, DiceSource, ReplayDivergence, set_source
    from .game_state import GameState
    from .headless_game import HeadlessGame
    from .prompts import ReplayDivergence as PromptDivergence, ReplayPrompter
    from .turn_controller import TurnController
    errs = game_record.check(record)
    if errs:
        return {"ok": False, "error": "; ".join(errs), "difference": None, "marks": []}
    os.environ.setdefault("BFG_FAST", "1")
    src = DiceSource(record.get("seed"), replay=[list(r) for r in record["rolls"]])
    set_source(src)
    recorder.start_recording()
    gs = GameState()
    gs.restore_snapshot(record["start"])
    tc = TurnController(gs, DiceRoller(mode="auto"), save_dir=tempfile.mkdtemp())
    game = HeadlessGame(tc, replay_events=record["events"], replay_phases=PHASES,
                        preserve_seats=True)
    game.replay_strict = True          # an error in a replayed phase is the divergence
    if any(e.get("kind") == "prompt" for e in record["events"]):
        game.ctx.prompt = ReplayPrompter(record["events"])
    rec = game_record.begin(gs)
    error, result = None, None
    from . import replay as _replay
    _replay.NO_AI = os.environ.get("BFG_REPLAY_NO_AI", "1") == "1"
    recorder.replay_decisions(record["events"])
    try:
        result = game.play(timeout)
    except (ReplayDivergence, PromptDivergence) as ex:
        error = f"{type(ex).__name__}: {ex}"
    except BaseException as ex:                 # a crash is a divergence too
        if isinstance(ex, KeyboardInterrupt):
            raise
        import traceback
        frames = [f for f in traceback.extract_tb(ex.__traceback__) if "/src/" in f.filename]
        where = " <- ".join(f"{os.path.basename(f.filename)}:{f.lineno} {f.name}"
                            for f in reversed(frames[-22:]))
        error = f"{type(ex).__name__}: {ex} (at {where})"
    finally:
        _replay.NO_AI = False
        recorder.replay_decisions(None)
        game_record.end()
        recorder.stop_recording()
    diff = game_record.first_difference(record["marks"], rec.marks)
    final_ok = game_record.state_hash(gs) == record["result"].get("hash")
    ok = error is None and diff is None and final_ok
    return {"ok": ok, "error": error, "difference": diff, "marks": len(rec.marks),
            "final_same": final_ok, "result": result,
            "rolls_used": src.pos, "rolls": len(record["rolls"])}


def report(out: Dict) -> str:
    """The verifier's verdict in words."""
    if out["ok"]:
        return (f"same: {out['marks']} phase check points, {out['rolls_used']} rolls, "
                f"the final state identical")
    lines = ["DIFFERENT"]
    if out.get("error"):
        lines.append(f"  error: {out['error']}")
    d = out.get("difference")
    if d:
        w, g = d.get("want") or {}, d.get("got") or {}
        lines.append(f"  first difference at check point {d['index']} ({d['why']}): the "
                     f"record turn {w.get('turn')} {w.get('phase')} player {w.get('player')} "
                     f"roll {w.get('rolls')}; the replay turn {g.get('turn')} {g.get('phase')} "
                     f"player {g.get('player')} roll {g.get('rolls')}")
        if d.get("parts"):
            lines.append(f"    differs: {', '.join(d['parts'])}")
        for sid, fields in list(d["ships"].items())[:8]:
            lines.append(f"    {sid}: " + ", ".join(f"{k} {a} -> {b}" for k, (a, b)
                                                     in fields.items()))
    elif not out.get("final_same", True):
        lines.append("  every check point agreed, but the final state differs")
    if out.get("rolls") is not None:
        lines.append(f"  rolls used {out.get('rolls_used')} of {out.get('rolls')}")
    return "\n".join(lines)
