"""Replaying a game from its record (To do 17): the start state, the rolls
(dice.DiceSource in replay), the answers to questions (prompts.ReplayPrompter)
and each player's actions (the depth-0 seat events, actions.replay_event).

ReplaySeat stands in for a player in the phases being replayed: instead of
deciding, it does that player's recorded actions for the phase again. The
game flow runs as it did (it resolves the consequences itself), so a replay
that reaches the same state shows the record held every decision. Phases not
replayed are played by the AI as before; with every phase replayed, a game
with human players replays too."""
from . import actions

NO_AI = False          # set by replay_verify: the AI must not be consulted


class AIInReplay(BaseException):
    """A decision the record doesn't hold was about to be made by the AI (a
    BaseException: code that keeps play going past an AI error mustn't hide it)."""


def seat_events(events, turn: int, phase: str, player: int):
    """The player's own recorded actions in one phase, in order."""
    return [e for e in events
            if e.get("depth") == 0 and e.get("seat") and e["turn"] == turn
            and e["phase"] == phase and e["player"] == player
            and e["kind"] not in ("prompt", "end_choice", "decide") and "offturn" not in e]


class EndChoices:
    """The end phase's recorded decisions (end_choice events: teleports,
    braces against raids, repairs), handed back in order whoever made them;
    a decision of another kind or ship than the record's is a divergence."""

    def __init__(self, events):
        self.events = [e for e in events if e.get("kind") == "end_choice" and e.get("seat")]
        self.pos = 0

    def next(self, turn: int, what: str, ship_id: str):
        from .prompts import ReplayDivergence
        while self.pos < len(self.events) and self.events[self.pos]["turn"] < turn:
            self.pos += 1
        if self.pos >= len(self.events):
            raise ReplayDivergence(f"end_choice {what} {ship_id}: past the end of the record")
        e = self.events[self.pos]
        if (e["turn"], e["what"], e["ship"]) != (turn, what, ship_id):
            raise ReplayDivergence(f"end_choice: wanted {what} {ship_id} (turn {turn}), the "
                                   f"record has {e['what']} {e['ship']} (turn {e['turn']})")
        self.pos += 1
        return e.get("answer")


class ReplaySeat:
    """A player whose phase is played from the record."""

    def __init__(self, flow, player: int, events):
        self.flow, self.player, self.events = flow, player, events
        self.gs, self.tc, self.dice = flow.ctx.gs, flow.ctx.tc, flow.ctx.dice
        self.brace_fn = None

    def _replay(self, phase: str):
        contacts = self.flow.ordnance._resolve_moving_ship_contacts
        for ev in seat_events(self.events, self.gs.turn_number, phase, self.player):
            actions.replay_event(self.gs, self.tc, self.dice, ev, contacts=contacts,
                                 panel=self.flow.combat)

    def run_movement_phase(self):
        self._replay("movement")

    def run_shooting_phase(self):
        self._replay("shooting")

    def run_ordnance_phase(self):
        self._replay("ordnance")


AA_MARKS = ("aa_decline", "aa_activated", "aa_first", "aa_step")


class AAReplaySeat:
    """Alternate activation from the record (To do 21): a player's command
    and ordnance steps, each activation, every pass and the choice of who goes
    first, read back in the order they were made. One cursor over the record's
    depth-0 seat events is shared by both players' seats, so the order itself
    is checked: an event of another player or kind than the replay asks for
    is a divergence."""

    def __init__(self, flow, player: int, cursor: dict):
        self.flow, self.player, self.cur = flow, player, cursor
        self.gs, self.tc, self.dice = flow.ctx.gs, flow.ctx.tc, flow.ctx.dice
        self.brace_fn = self.contacts_fn = None
        self.aa_no_launch = False

    @classmethod
    def for_player(cls, flow, player: int) -> "AAReplaySeat":
        cur = flow.__dict__.get("_aa_cursor")
        if cur is None:
            # the end phase is the game flow's (its choices: EndChoices)
            evs = [e for e in flow.replay_events if e.get("depth") == 0 and e.get("seat")
                   and e["kind"] not in ("prompt", "end_choice", "decide")
                   and e.get("phase") != "end" and "offturn" not in e]
            cur = flow.__dict__["_aa_cursor"] = {"events": evs, "pos": 0}
        return cls(flow, player, cur)

    def _peek(self):
        ev = self.cur["events"]
        return ev[self.cur["pos"]] if self.cur["pos"] < len(ev) else None

    def _diverge(self, wanted: str):
        from .prompts import ReplayDivergence
        e = self._peek()
        got = "the end of the record" if e is None else \
            f"{e['kind']} by player {e['player']} (event {e.get('n')})"
        raise ReplayDivergence(f"AA: wanted {wanted} by player {self.player}, the record has {got}")

    def _take(self, kind: str):
        e = self._peek()
        if e is None or e["kind"] != kind or e["player"] != self.player:
            self._diverge(kind)
        self.cur["pos"] += 1
        return e

    def _play_until(self, mark: str):
        """Replay this player's actions up to its next `mark` (consumed)."""
        contacts = self.flow.ordnance._resolve_moving_ship_contacts
        while True:
            e = self._peek()
            if e is None:
                self._diverge(mark)
            if e["kind"] in AA_MARKS:
                return self._take(mark)
            if e["player"] != self.player:
                self._diverge("an action")
            self.cur["pos"] += 1
            actions.replay_event(self.gs, self.tc, self.dice, e, contacts=contacts,
                                 panel=self.flow.combat)

    # what the AA driver asks of a seat
    def aa_choose_first(self, phase: str) -> bool:
        return bool(self._take("aa_first").get("first"))

    def aa_phase_start(self, phase: str) -> None:
        pass

    def aa_command_phase(self) -> None:
        self._play_until("aa_step")

    def run_ordnance_phase(self) -> None:
        self._play_until("aa_step")

    def aa_decline(self, phase: str, enemy_left: int) -> bool:
        e = self._peek()
        if e is not None and e["kind"] == "aa_decline" and e["player"] == self.player:
            self.cur["pos"] += 1
            return True
        return False

    def aa_pick_unit(self, phase: str, units):
        ev, pos = self.cur["events"], self.cur["pos"]
        key = next((e.get("unit") for e in ev[pos:]
                    if e["kind"] == "aa_activated" and e["player"] == self.player), None)
        unit = next((u for u in units if u.key == key), None)
        if unit is None:
            self._diverge(f"the activation of {key}")
        return unit

    def aa_move_unit(self, ship_ids) -> None:
        self._play_until("aa_activated")

    def aa_shoot_unit(self, ship_ids) -> None:
        self._play_until("aa_activated")


def replay_offturn(flow, player: int) -> None:
    """The off-turn ordnance block (a player's torpedo bombers and missile
    moves in the enemy's ordnance phase, ordnance_movement._ai_off_turn_
    ordnance) read back from the record: its "offturn" marker, then its
    actions up to the next marker."""
    from .prompts import ReplayDivergence
    q = flow.__dict__.get("_offturn_q")
    if q is None:
        q = flow.__dict__["_offturn_q"] = {
            "events": [e for e in flow.replay_events if "offturn" in e and e.get("depth") == 0],
            "pos": 0}
    ev = q["events"]
    if q["pos"] >= len(ev) or ev[q["pos"]]["kind"] != "offturn" or ev[q["pos"]].get("by") != player:
        got = ev[q["pos"]] if q["pos"] < len(ev) else None
        raise ReplayDivergence(f"off-turn ordnance of player {player}: the record has "
                               f"{got and (got['kind'], got.get('by'), got.get('n'))}")
    q["pos"] += 1
    contacts = flow.ordnance._resolve_moving_ship_contacts
    while q["pos"] < len(ev) and ev[q["pos"]]["kind"] != "offturn":
        e = ev[q["pos"]]
        q["pos"] += 1
        actions.replay_event(flow.ctx.gs, flow.ctx.tc, flow.ctx.dice, e, contacts=contacts,
                             panel=getattr(flow, "combat", None))
