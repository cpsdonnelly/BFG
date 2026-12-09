"""Decision events (To do 17): what each player decided, recorded where the
engine acts on it, so a human's choices and the AI's are logged the same
way. Each event carries the turn, phase, active player and the dice
position (how many rolls the game's DiceSource had recorded when it
happened), which ties it to the roll record; with the start state, the
seed and the rolls, the events are the game.

Kinds (data keys): move (ship, from, path, to, heading, distance, turns),
order (ships, order, passed), fire (ship, target, weapon, kind, hits),
launch (ship, weapon, kind, markers), brace (ship, passed), reroll (player,
ship), board (attackers, target), teleport (ship, target), ram (ship,
target), disengage (ship, passed), prompt (title, answer, best) for every
"Auto (best)" prompt a player answered, end_choice (what, ship, by, target,
answer) for each end-phase decision (teleport, raid_brace, repair).

Off unless a game starts it (start_recording); the AI's planning never
calls these entry points, so it records nothing."""
import os
from typing import Dict, List, Optional

_EVENTS: Optional[List[Dict]] = None
_DEPTH = 0      # how deep in recorded calls we are (a replay repeats depth 0 only)
_FLOW = 0       # inside the game flow's own steps (not a player's decision)


class flow:
    """Context: the game flow resolving things itself (ordnance moving, the
    end phase, a phase starting), not a player deciding; events recorded
    inside have "seat": False, and a replay leaves them to the flow."""

    def __enter__(self):
        global _FLOW
        _FLOW += 1

    def __exit__(self, *exc):
        global _FLOW
        _FLOW -= 1
        return False


class seat:
    """Context: a player's own decision made while the game flow runs (the
    end phase's teleports, braces against raids and repair choices); events
    recorded inside have "seat": True again."""

    def __enter__(self):
        global _FLOW
        self._saved, _FLOW = _FLOW, 0

    def __exit__(self, *exc):
        global _FLOW
        _FLOW = self._saved
        return False


def start_recording(events: List[Dict] = None) -> List[Dict]:
    """Record this game's events (a new game, or a loaded game's own)."""
    global _EVENTS
    _EVENTS = list(events or [])
    return _EVENTS


def stop_recording() -> None:
    global _EVENTS
    _EVENTS = None


def events() -> Optional[List[Dict]]:
    return _EVENTS


def recording() -> bool:
    return _EVENTS is not None


def _jsonable(v):
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    if v is None or isinstance(v, (bool, int, float, str)):   # floats exact: moves replay
        return v
    return str(v)


_TAGS: Dict = {}


class tag:
    """Context: every event recorded inside carries these extra fields (the
    off-turn ordnance block's "offturn": its player)."""

    def __init__(self, **tags):
        self.tags = tags

    def __enter__(self):
        global _TAGS
        self._saved, _TAGS = _TAGS, {**_TAGS, **self.tags}

    def __exit__(self, *exc):
        global _TAGS
        _TAGS = self._saved
        return False


RESERVED = frozenset(("n", "kind", "depth", "seat", "turn", "phase", "player", "roll"))


def event(gs, kind: str, _depth: int = None, **data) -> None:
    """Record one decision (no-op unless recording). `depth`: 0 for a call
    made directly by a player (the window, the AI, a replay), more when made
    inside another recorded call (a replay repeats only depth 0)."""
    if _EVENTS is None:
        return
    clash = RESERVED.intersection(data)
    if clash:                    # To do 21: an event's data never overwrites its own fields
        if STRICT:
            raise ValueError(f"event {kind}: data keys {sorted(clash)} are the event's own")
        data = {(f"data_{k}" if k in clash else k): v for k, v in data.items()}
    from .dice import current_source
    rec = current_source().record
    _EVENTS.append({
        "n": len(_EVENTS), "kind": kind,
        "depth": _DEPTH if _depth is None else _depth,
        "seat": _FLOW == 0,
        "turn": getattr(gs, "turn_number", 0), "phase": getattr(gs, "current_phase", ""),
        "player": getattr(gs, "active_player", 0),
        "roll": len(rec) if rec is not None else None,
        **{k: _jsonable(v) for k, v in data.items()},
        **_TAGS,
    })


def weapon_label(ship, weapon) -> str:
    """A weapon as '<index>:<name>' on its ship (index in ship.weapons)."""
    try:
        idx = next(i for i, w in enumerate(ship.weapons) if w is weapon)
    except StopIteration:
        idx = next((i for i, w in enumerate(ship.weapons) if w == weapon), -1)
    return f"{idx}:{weapon.get('name', weapon.get('weapon_type', ''))}"


STRICT = os.environ.get("BFG_RECORD_STRICT") == "1"   # tests: a broken extractor fails


def logged(kind: str, extract):
    """Decorator: after the call, record `kind` with extract(result, A) ->
    (gs, data), or None to skip; A is the call's arguments by parameter name
    (defaults filled in), so keyword and positional calls record alike.
    Outside tests a recording failure never stops the game."""
    import functools
    import inspect

    def deco(fn):
        sig = inspect.signature(fn)

        @functools.wraps(fn)
        def wrapper(*a, **k):
            global _DEPTH
            level = _DEPTH
            _DEPTH += 1
            try:
                res = fn(*a, **k)
            finally:
                _DEPTH = level
            if _EVENTS is not None:
                try:
                    ba = sig.bind(*a, **k)
                    ba.apply_defaults()
                    out = extract(res, ba.arguments)
                except Exception:            # noqa: BLE001 (never break play for a log)
                    if STRICT:
                        raise
                    out = None
                if out:
                    event(out[0], kind, _depth=level, **out[1])
            return res
        return wrapper
    return deco


def _id(s):
    return getattr(s, "id", None)


_GS = None


def set_current_gs(gs) -> None:
    """The game being recorded, for entry points that aren't given it."""
    global _GS
    _GS = gs


def current_gs():
    return _GS


# --- decisions made inside the game flow (To do 21) ---------------------------------

_DECISIONS: Optional[Dict] = None      # a replay's queue of recorded decisions


def replay_decisions(events) -> None:
    """A replay: decide() answers from these events' "decide" records, in
    order, instead of computing (None: stop)."""
    global _DECISIONS
    _DECISIONS = None if events is None else {
        "list": [e for e in events if e.get("kind") == "decide" and e.get("flow")], "pos": 0}


def decide(gs, player: int, what: str, compute, _always: bool = False, **key):
    """A player's decision taken inside the game flow (the AI's Brace against
    ordnance, a re-roll, an off-turn missile...): `compute()` decides it and
    the answer is recorded ("decide": what, by, the key, answer); a replay
    reads the answers back in order, so it consults no AI. `key` (ids) names
    what is decided and is checked against the record."""
    # read back when a replay asks again: in the game flow, or inside a recorded
    # action it repeats (a move running into ordnance); a decision a player made
    # before its own recorded action (a Brace before an attack) isn't asked again
    if _TAGS.get("in_hook") is not None:
        return compute()           # inside a recorded hook: its answer covers this one
    in_flow = _always or _FLOW > 0 or _DEPTH > 0
    if _DECISIONS is not None and in_flow:
        from .dice import ReplayDivergence
        q = _DECISIONS
        if q["pos"] >= len(q["list"]):
            raise ReplayDivergence(f"decision {what} {key}: past the end of the record")
        e = q["list"][q["pos"]]
        want = {k: _jsonable(v) for k, v in key.items()}
        if e.get("what") != what or e.get("by") != player or \
                any(e.get(k) != v for k, v in want.items()):
            raise ReplayDivergence(f"decision: wanted {what} by player {player} {want}, the "
                                   f"record has {e.get('what')} by player {e.get('by')} "
                                   f"(event {e.get('n')})")
        q["pos"] += 1
        return e.get("answer")
    with tag(in_hook=what):        # decisions and prompts inside are covered by this one
        ans = compute()
    with seat():
        event(gs, "decide", _depth=0, what=what, by=player, answer=_jsonable(ans),
              flow=in_flow, **key)
    return ans


def _answer_out(gs, ans):
    """A hook's answer as JSON: a ship (or ship-like with an id) by its id."""
    from .models import Ship
    if isinstance(ans, Ship):
        return {"ship": ans.id}
    if isinstance(ans, (list, tuple)) and ans and all(isinstance(a, Ship) for a in ans):
        return {"ships": [a.id for a in ans]}
    return _jsonable(ans)


def _answer_in(gs, ans, args):
    """Back from JSON: a ship id becomes the ship (one of the arguments' ships
    if it is there, as the hook would have returned), tuples stay lists."""
    from .models import Ship

    def ship(i):
        for a in args:
            if isinstance(a, Ship) and a.id == i:
                return a
            if isinstance(a, (list, tuple)):
                for b in a:
                    if isinstance(b, Ship) and b.id == i:
                        return b
        return gs.get_ship_by_id(i)
    if isinstance(ans, dict) and set(ans) == {"ship"}:
        return ship(ans["ship"])
    if isinstance(ans, dict) and set(ans) == {"ships"}:
        return [ship(i) for i in ans["ships"]]
    return ans


def recorded_hook(gs, name: str, fn):
    """A GameState hook whose every answer is a recorded decision (To do 21).
    Prompts asked inside it are tagged, so a replay's prompt queue skips them
    (the decision carries the answer)."""
    import functools
    from .models import Ship

    @functools.wraps(fn)
    def hook(*args, **kw):
        ids = []
        for a in args:
            if isinstance(a, Ship):
                ids.append(a.id)
        if _EVENTS is None and _DECISIONS is None:
            return fn(*args, **kw)
        player = getattr(gs, "active_player", 0)

        def compute():
            with tag(in_hook=name):
                return _answer_out(gs, fn(*args, **kw))
        ans = decide(gs, player, "hook:" + name, compute, _always=True, ships=ids)
        return _answer_in(gs, ans, args)
    hook.recorded = True
    return hook
