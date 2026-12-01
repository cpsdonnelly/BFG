"""Team play (To do 22, owner design).

Two teams, each one side, so the engine stays two-sided: `player` 1 / 2 is the
team. Players on a team are "like the same player but cut up": every ship
belongs to one team member (a seat, `Ship.controller`), and all of a team's
ships act in that team's phases together, whoever controls them.

Owner rulings (no rules source): each player has their own fleet list,
commander and re-roll pool; points are split equally by default, adjustable at
set-up; fleets of different factions on one team follow their factions' normal
allies rules; team-wide choices (System 3's first activation, end-phase blast
marker removal, anything else the rules give "the player") are made by a
nominated team leader, by default the player whose commander has the highest
Ld.

`GameState.teams` = {"1": {"seats": [{"id": "1a", "name": ..., "ai": bool,
"difficulty": ..., "fleet": path}, ...], "leader": seat id or ""}, "2": ...};
empty for an ordinary game, where each player is its own single seat.
"""
from contextlib import contextmanager
from typing import Dict, List, Optional


def is_team_game(gs) -> bool:
    """More than one seat on either side."""
    return any(len(t.get("seats") or []) > 1 for t in (gs.teams or {}).values())


def seats(gs, player: int) -> List[Dict]:
    """The team's seats, in set-up order; an ordinary game's player is one
    seat with id "" (its ships' controller)."""
    team = (gs.teams or {}).get(str(player))
    if team and team.get("seats"):
        return list(team["seats"])
    return [{"id": "", "name": f"Player {player}", "ai": None}]


def seat_ids(gs, player: int) -> List[str]:
    return [s["id"] for s in seats(gs, player)]


def seat(gs, seat_id: str) -> Optional[Dict]:
    for p in (1, 2):
        for s in seats(gs, p):
            if s["id"] == seat_id:
                return s
    return None


def seat_of(ship) -> str:
    """The seat controlling `ship` ("" in an ordinary game)."""
    return getattr(ship, "controller", "") or ""


def same_seat(a, b) -> bool:
    """Two ships of one team member (always true in an ordinary game)."""
    return a.player == b.player and seat_of(a) == seat_of(b)


def seat_ships(gs, player: int, seat_id: str):
    return [s for s in gs.get_ships() if s.player == player and seat_of(s) == seat_id]


@contextmanager
def seat_scope(gs, seat_id: str):
    """Run pre-game steps that work on "the player's ships" (forming squadrons,
    placing the commander) for one team member: inside, `gs.player_ships`
    returns only that seat's ships. A no-op for "" (an ordinary game)."""
    old = gs.__dict__.get("_seat_scope")
    gs.__dict__["_seat_scope"] = seat_id or None
    try:
        yield
    finally:
        if old is None:
            gs.__dict__.pop("_seat_scope", None)
        else:
            gs.__dict__["_seat_scope"] = old


def flagship_for(gs, player: int, ship=None):
    """The fleet commander's ship whose re-rolls and Leadership serve `ship`:
    each team member has their own commander and re-roll pool (owner), so the
    flagship among the ship's own seat's ships; without a ship (or in an
    ordinary game) the team leader's, else the first."""
    pool = [s for s in gs.get_ships() if s.player == player and s.is_flagship]
    if not pool:
        return None
    if ship is not None and is_team_game(gs):
        own = [s for s in pool if seat_of(s) == seat_of(ship)]
        return own[0] if own else None
    if is_team_game(gs):
        lead = leader(gs, player)
        own = [s for s in pool if seat_of(s) == lead]
        if own:
            return own[0]
    return pool[0]


def leader(gs, player: int) -> str:
    """The team leader's seat (owner): the nominated one, else the member whose
    commander has the highest Leadership (ties: the first seat)."""
    team = (gs.teams or {}).get(str(player)) or {}
    if team.get("leader"):
        return team["leader"]
    ids = seat_ids(gs, player)
    best, best_ld = ids[0], -1
    for sid in ids:
        flags = [s for s in seat_ships(gs, player, sid) if s.is_flagship]
        ld = max((s.leadership for s in flags), default=-1)
        if ld > best_ld:
            best, best_ld = sid, ld
    return best


def seat_is_ai(gs, player: int, seat_id: str) -> Optional[bool]:
    """True / False when the seat says who plays it; None when the game's own
    setting decides (an ordinary game)."""
    s = seat(gs, seat_id) if seat_id else None
    if s is None or s.get("ai") is None:
        return None
    return bool(s["ai"])


def is_ai(gs, player: int, ship=None) -> bool:
    """Is this player's decision (for `ship`'s seat, when given) made by the
    AI? A team seat says so itself; otherwise the game's own setting (the AI
    player, spectator mode)."""
    if ship is not None:
        flag = seat_is_ai(gs, player, seat_of(ship))
        if flag is not None:
            return flag
    elif is_team_game(gs):
        # a team-wide decision (no ship): the team leader's (owner)
        flag = seat_is_ai(gs, player, leader(gs, player))
        if flag is not None:
            return flag
    return bool(gs.ai_spectator or gs.ai_player == player)


def seat_difficulty(gs, player: int, seat_id: str) -> str:
    s = seat(gs, seat_id) if seat_id else None
    if s and s.get("difficulty"):
        return s["difficulty"]
    return gs.difficulty_for(player)


def make_teams(team1: List[Dict], team2: List[Dict], leaders: Dict[int, str] = None) -> Dict:
    """`GameState.teams` from each team's seat list (dicts with at least
    "fleet"); seat ids "1a", "1b"... are filled in when missing."""
    out = {}
    for p, members in ((1, team1), (2, team2)):
        rows = []
        for i, m in enumerate(members):
            row = dict(m)
            row.setdefault("id", f"{p}{chr(ord('a') + i)}")
            row.setdefault("name", f"Player {p}{chr(ord('a') + i)}")
            row.setdefault("ai", None)
            rows.append(row)
        out[str(p)] = {"seats": rows, "leader": (leaders or {}).get(p, "")}
    return out


def load_team_fleets(gs, load) -> List:
    """Each seat's fleet as ships of its team, controlled by that seat, with
    ids unique across the team (`load(path)` -> fleet data). Returns them."""
    from .fleet_loader import fleet_to_ships
    out = []
    for p in (1, 2):
        used = set()
        for st in seats(gs, p):
            for sh in fleet_to_ships(load(st["fleet"]), p, seat=st["id"], used=used):
                out.append(sh)
    return out


def points_split(total: int, n: int, shares: List[float] = None) -> List[int]:
    """Points per member: equal by default (owner), else by the given shares."""
    if n <= 0:
        return []
    if not shares:
        base = total // n
        return [base + (1 if i < total - base * n else 0) for i in range(n)]
    tot = float(sum(shares)) or 1.0
    vals = [int(total * s / tot) for s in shares]
    vals[0] += total - sum(vals)
    return vals


def ai_seats(gs, player: int) -> List[str]:
    """The team members the AI plays (an ordinary game: none listed)."""
    return [s["id"] for s in seats(gs, player) if s.get("ai") is True]


def human_seats(gs, player: int) -> List[str]:
    return [s["id"] for s in seats(gs, player) if s.get("ai") is False]


def is_mixed(gs, player: int) -> bool:
    """A team with both human and AI members: in its phases the AI plays its
    members' ships first, then the humans theirs (GameFlow)."""
    return bool(ai_seats(gs, player)) and bool(human_seats(gs, player))


def set_acting(gs, player: int, seat_list) -> None:
    """Only these members of `player`'s team act now: `gs.player_ships(player)`
    (and so the turn controller's unmoved / unfired lists, the AI's own ships
    and the window's choices) lists their ships only. Other players' ships are
    untouched. `seat_list` None clears it."""
    if seat_list is None:
        gs.__dict__.pop("_seat_scope", None)
    else:
        gs.__dict__["_seat_scope"] = (player, frozenset(seat_list))


def is_admiral(gs, ship) -> bool:
    """The side's admiral for Kill the Admiral, Chance Encounter and Rescue: its
    flagship; in a team game only the team leader's (owner)."""
    if not getattr(ship, "is_flagship", False):
        return False
    return not is_team_game(gs) or seat_of(ship) == leader(gs, ship.player)
