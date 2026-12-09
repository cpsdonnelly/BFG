"""Game records (To do 21): the replay standard both the Python engine and the
port are checked against. One JSON file per game, language-neutral and
versioned (schema: docs/RECORD_FORMAT.md):

- "start": every GameState field at the start of turn 1 (after deployment and
  the pre-battle steps), as JSON data;
- "rolls": every roll from then on, in order ([kind, count, values,
  description, source], dice.DiceSource's record);
- "events": every decision event from then on (recorder.py: what each player
  decided, each with the roll position it came at);
- "marks": a check point at the end of each phase (turn, phase, player, roll
  position, a hash of the state and a short per-ship summary), so a replay
  that goes wrong says where first (tools/replay_verify.py);
- "result": the winner, the reason and the final state's hash.

A replay rebuilds the start state, takes the rolls in order and plays every
seat's phases from the events (replay.ReplaySeat, EndChoices); reaching each
mark's hash shows the record held every decision and roll."""
from __future__ import annotations

import hashlib
import json
from typing import Dict, List, Optional

FORMAT = "bfgxr-game-record"
VERSION = 1

_ACTIVE: Optional["GameRecord"] = None


def _state(gs) -> Dict:
    return {"ships": gs.ships, "ordnance": gs.ordnance, "blast_markers": gs.blast_markers,
            "phenomena": gs.phenomena, "scenario_state": getattr(gs, "scenario_state", None),
            "subplots": getattr(gs, "subplots", None), "turn": gs.turn_number,
            "phase": gs.current_phase, "active": gs.active_player}


def state_hash(gs) -> str:
    """A hash of everything the rules act on (not the log)."""
    blob = json.dumps(_state(gs), sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def _r(v) -> float:
    return round(float(v or 0.0), 3)


def ship_summary(gs) -> Dict[str, list]:
    """Per ship: [x, y, heading, hits, status, critical hits, its own hash]."""
    out = {}
    for s in gs.ships:
        h = hashlib.sha256(json.dumps(s, sort_keys=True, default=str).encode()).hexdigest()[:10]
        out[s["id"]] = [_r(s.get("x")), _r(s.get("y")), _r(s.get("heading")),
                        s.get("hits_remaining"), s.get("status"),
                        len(s.get("critical_damage") or []), h]
    return out


def part_hashes(gs) -> Dict[str, str]:
    """A hash of each part of the state other than the ships."""
    st = _state(gs)
    return {k: hashlib.sha256(json.dumps(st[k], sort_keys=True, default=str).encode())
            .hexdigest()[:10]
            for k in ("ordnance", "blast_markers", "phenomena", "scenario_state", "subplots")}


SUMMARY_FIELDS = ("x", "y", "heading", "hits", "status", "crits", "hash")


class GameRecord:
    """Collects a game's record from the start of turn 1."""

    def __init__(self, gs, meta: Optional[Dict] = None):
        from .dice import current_source
        from . import recorder
        self.src = current_source()
        self.roll0 = len(self.src.record or [])
        self.ev0 = len(recorder.events() or [])
        self.start = gs.to_snapshot()
        self.meta = dict(meta or {})
        self.marks: List[Dict] = []

    def rolls_now(self) -> int:
        return len(self.src.record or []) - self.roll0

    def mark(self, gs, where: str) -> None:
        self.marks.append({"turn": gs.turn_number, "phase": gs.current_phase,
                           "player": gs.active_player, "where": where,
                           "rolls": self.rolls_now(), "hash": state_hash(gs),
                           "ships": ship_summary(gs), "parts": part_hashes(gs)})
        import os
        if os.environ.get("BFG_RECORD_DEBUG"):        # the full ordnance, to compare
            self.marks[-1]["ordnance"] = json.loads(json.dumps(gs.ordnance, default=str))
            self.marks[-1]["full_ships"] = json.loads(json.dumps(gs.ships, default=str))

    def finish(self, gs, result: Optional[Dict]) -> Dict:
        from . import recorder
        evs = (recorder.events() or [])[self.ev0:]
        return {"format": FORMAT, "version": VERSION, "meta": self.meta,
                "seed": self.src.seed, "start": self.start,
                "rolls": [list(r) for r in (self.src.record or [])[self.roll0:]],
                "roll_offset": self.roll0,
                "events": json.loads(json.dumps(evs, default=str)),
                "marks": self.marks,
                "result": {"winner": (result or {}).get("winner"),
                           "reason": (result or {}).get("reason"),
                           "turns": gs.turn_number, "hash": state_hash(gs)}}


def begin(gs, meta: Optional[Dict] = None) -> GameRecord:
    global _ACTIVE
    _ACTIVE = GameRecord(gs, meta)
    return _ACTIVE


def active() -> Optional[GameRecord]:
    return _ACTIVE


def mark(gs, where: str) -> None:
    """A phase ended (TurnController.end_phase, AATurn's phases)."""
    if _ACTIVE is not None:
        _ACTIVE.mark(gs, where)


def end() -> None:
    global _ACTIVE
    _ACTIVE = None


def check(record: Dict) -> List[str]:
    """The record's format errors (empty: readable by this version)."""
    errs = []
    if record.get("format") != FORMAT:
        errs.append(f"not a game record (format {record.get('format')!r})")
    if record.get("version") != VERSION:
        errs.append(f"record version {record.get('version')}, this reader reads {VERSION}")
    for k in ("start", "rolls", "events", "marks", "result"):
        if k not in record:
            errs.append(f"missing {k!r}")
    return errs


def first_difference(want: List[Dict], got: List[Dict]) -> Optional[Dict]:
    """The first mark where a replay differs from the record: {index, want,
    got, ships: {id: {field: (want, got)}}}; None when they agree."""
    for i in range(max(len(want), len(got))):
        w = want[i] if i < len(want) else None
        g = got[i] if i < len(got) else None
        if w is None or g is None:
            return {"index": i, "want": w and _where(w), "got": g and _where(g), "ships": {},
                    "why": "the replay ended early" if g is None else "the replay ran on"}
        if (w["turn"], w["phase"], w["player"]) != (g["turn"], g["phase"], g["player"]) \
                or w["hash"] != g["hash"] or w["rolls"] != g["rolls"]:
            ships = {}
            for sid in sorted(set(w["ships"]) | set(g["ships"])):
                a, b = w["ships"].get(sid), g["ships"].get(sid)
                if a != b:
                    if a is None or b is None:
                        ships[sid] = {"present": (a is not None, b is not None)}
                    else:
                        ships[sid] = {f: (x, y) for f, x, y in zip(SUMMARY_FIELDS, a, b) if x != y}
            parts = [k for k in (w.get("parts") or {})
                     if (w.get("parts") or {}).get(k) != (g.get("parts") or {}).get(k)]
            return {"index": i, "want": _where(w), "got": _where(g), "ships": ships,
                    "parts": parts,
                    "why": "state differs" if w["hash"] != g["hash"] else
                           ("rolls differ" if w["rolls"] != g["rolls"] else "phase differs")}
    return None


def _where(m: Dict) -> Dict:
    return {k: m[k] for k in ("turn", "phase", "player", "where", "rolls")}
