"""Alternate activation (AA) turn driver (CLAUDE.md To do 13), on top of the
IGOUGO TurnController: a round is Command, Ordnance A, Shooting, Movement,
Ordnance B, End (the phase order is a setting, `AARoundConfig.phase_order`),
both fleets in every phase, units activating one at a time in shooting and
movement by the chosen order system (`aa_round.PhaseScheduler`). Pure logic,
no Tk; the UI and the AI drive it through:

    aa = AATurn(tc)               # reads gs.aa_settings
    aa.start_game()
    while not over:
        ph = aa.phase                       # "command", "shooting", ...
        if ph in ACTIVATION_PHASES:
            while (nxt := aa.next_activation()) is not None:
                player, unit_key = nxt       # unit_key None: the player picks
                ... activate a unit (gs.active_player is set to player) ...
                aa.activated(player, key)
        else:
            ... both players' command orders / ordnance / end phase ...
        aa.advance()

The booklet stays IGOUGO: none of this is a booklet rule."""
import random
from typing import Callable, Dict, Optional, Tuple

from .activation import AAConfig
from .aa_round import (AARoundConfig, ACTIVATION_PHASES, EdgeTracker, PhaseScheduler,
                       ordnance_moves, phase_units)


def config_from(gs) -> AARoundConfig:
    """AARoundConfig from gs.aa_settings (flat: the round fields plus the
    activation fields, e.g. {"order_mode": "bag", "phase_order": "move_first"})."""
    st = dict(getattr(gs, "aa_settings", None) or {})
    act_fields = AAConfig.__dataclass_fields__
    act = AAConfig(**{k: v for k, v in st.items() if k in act_fields})
    rnd = {k: v for k, v in st.items() if k in AARoundConfig.__dataclass_fields__
           and k != "activation"}
    return AARoundConfig(activation=act, **rnd)


class AATurn:
    def __init__(self, tc, cfg: AARoundConfig = None, rng: random.Random = None,
                 choose_first: Optional[Callable[[int, str], int]] = None):
        """choose_first(edge holder, phase) -> the side taking the phase's
        first activation (System 3's choice); default: the edge holder."""
        self.tc = tc
        self.gs = tc.gs
        self.cfg = cfg or config_from(self.gs)
        if rng is None:                  # the bag's draws are game rolls: recorded (To do 17)
            from .dice import RecordedRandom
            rng = RecordedRandom("activation bag")
        self.rng = rng
        self.choose_first = choose_first
        self.phases = self.cfg.round_phases()
        self.phase_index = 0
        self.tracker: Optional[EdgeTracker] = None
        self.scheduler: Optional[PhaseScheduler] = None
        self.command_check_failed: Dict[int, bool] = {1: False, 2: False}
        self.ord_moves: Dict[str, Dict[int, int]] = {}

    # --- round structure ---------------------------------------------------
    @property
    def phase(self) -> str:
        return self.phases[self.phase_index]

    @property
    def round(self) -> int:
        return self.gs.turn_number

    def start_game(self) -> None:
        self.gs.turn_system = "aa"
        self.gs.turn_number = 1
        self.tracker = EdgeTracker(self.gs, self.cfg.activation)
        self.tc.record_action("game_start", description="Game begins (alternate activation)")
        from .eldar import dying_race_start
        dying_race_start(self.gs)                 # Eldar optional rule: +2 hits
        self._start_round()

    def _start_round(self) -> None:
        self.tracker.turn_start(self.gs)
        # Dark Eldar Impalers out of fuel at the start of their owner's turn
        # (Xenos p.5). In IGOUGO that gives them two ordnance moves; in AA
        # (owner) the same two: removed at the start of the first round after
        # their second move (`impaler_moves`; `may_move_ordnance` stops a third)
        from .dark_eldar import remove_spent_impalers
        for p in (1, 2):
            remove_spent_impalers(self.gs, p, keep=lambda o: (
                self.impaler_moves(o) < 2
                and self.round - o.get("aa_round_placed", o.get("launched_turn", self.round)) < 2))
        from .scenarios import turn_start as _scenario_turn_start
        _scenario_turn_start(self.gs, self.tc.dice)
        self.command_check_failed = {1: False, 2: False}
        from .eldar import dying_race_turn_start
        from .space_hulks import movement_start as _hulk_movement_start
        from .disengage import refresh_must_flee
        for p in (1, 2):
            dying_race_turn_start(self.gs, p)
            refresh_must_flee(self.gs, p)        # fleeing only while still forced
            _hulk_movement_start(self.gs, p)
            from .blackstone import turn_start as _mds_turn_start
            _mds_turn_start(self.gs, p, self.tc.dice)
            from .star_forts import rotate as _star_fort_rotate
            _star_fort_rotate(self.gs, p)
            from .star_forts import orbit_lost as _orbit_lost
            _orbit_lost(self.gs, p, self.tc.dice)
        from .orks import roll_force_fields
        roll_force_fields(self.gs, self.tc.dice)      # kustom force fields, each round
        keep = self.gs.active_player
        for p in (1, 2):
            # Orders last until the ship's next command phase (the AA notes);
            # Brace is a command-phase order too, so it goes with the rest
            self.gs.active_player = p
            self.tc._clear_previous_orders()
            if self.cfg.brace_in_command_phase:
                for sd in self.gs.ships:
                    if sd["player"] == p and sd.get("special_order") == "brace_for_impact":
                        sd["special_order"] = "none"
        for p in (1, 2):
            # Tyranids: synaptic control and Instinctive Behaviour in the
            # command phase, before anything moves
            self.gs.active_player = p
            from .tyranids import start_turn as _tyranid_start
            _tyranid_start(self.gs, self.tc, self.tc.dice, p,
                           getattr(self.gs, "synapse_hook", None))
            from .dark_eldar import dock_step          # Tormentor docking tests
            dock_step(self.gs, self.tc.dice, p, getattr(self.gs, "dock_hook", None))
        self.gs.active_player = keep
        self.tc.ships_moved.clear()
        self.tc.ships_fired.clear()
        self.phase_index = 0
        self._begin_phase()

    def _begin_phase(self) -> None:
        ph = self.phase
        self.gs.current_phase = "ordnance" if ph.startswith("ordnance") else ph
        pending = (self.gs.aa_state or {}).get("pending_rams", [])
        deferred = (self.gs.aa_state or {}).get("deferred", {})
        self.gs.aa_state = {"round": self.round, "phase": ph, "pending_rams": pending}
        if self.cfg.delayed_damage:
            # held through the end phase's start too: it lands between the end
            # phase's two repair steps (game_flow._resolve_end_phase)
            self.gs.aa_state.update({"defer_damage": True, "deferred": deferred})
        for sd in self.gs.ships:
            sd["turrets_used_vs"] = ""            # s.28: the split lasts one phase
        from .blackstone import sweep as _mds_sweep
        _mds_sweep(self.gs)                       # a charging Blackstone's template
        self.scheduler = None
        if ph == "shooting":
            from .planet_scenarios import shooting_start as _assault_start
            from .campaign_scenarios import shooting_start as _overcharge_start
            for p in (1, 2):
                _assault_start(self.gs, p, getattr(self.gs, "assault_hook", None))
                _overcharge_start(self.gs, p)
                from .blackstone import shooting_start as _mds_shooting
                _mds_shooting(self.gs, p, self.tc.dice)
                from .chaos_boons import shooting_start as _beasts
                _beasts(self.gs, p, self.tc.dice)               # Warp Beasts
                from .abaddon import shooting_start as _wrath
                _wrath(self.gs, p, self.tc.dice)                # Abaddon's wrath
                from .refits import jink_start, evasive_start
                jink_start(self.gs, self.tc.dice, p)            # Jink Engines
                evasive_start(self.gs, self.tc.dice, p)         # Evasive Jets
                from .craftworld import shooting_start as _cw_shooting
                _cw_shooting(self.gs, p)
        if ph == "movement":
            from .navigate_storm import aa_movement_start
            aa_movement_start(self.gs)
        if ph in ACTIVATION_PHASES:
            elig = {p: phase_units(self.gs, p, ph, self.cfg) for p in (1, 2)}
            chooser = None
            if self.choose_first is not None:
                chooser = lambda holder, ph=ph: self.choose_first(holder, ph)  # noqa: E731
            self.scheduler = PhaseScheduler(ph, elig, self.tracker, self.cfg, self.rng,
                                            choose_first=chooser)
            for line in self.scheduler.log:
                self.gs.add_log(f"[AA] {line}")
        self.tc.record_action("phase_start", description=f"=== {ph.upper()} (AA) ===")

    def advance(self) -> None:
        """To the next phase; after the end phase, the next round."""
        if self.phase == "movement":
            from .navigate_storm import aa_movement_end
            aa_movement_end(self.gs, self.tc.dice)
            from .space_hulks import set_orbits
            from .daemonships import movement_end as _ds_movement_end
            for p in (1, 2):
                _ds_movement_end(self.gs, p, self.tc.dice,   # daemonships
                                 checks_blocked=self.tc.command_check_failed)
                from .refits import anchor_end
                anchor_end(self.gs, p)                  # Gravity Anchor (Xenos refit)
                set_orbits(self.gs, p)                  # stationary orbits round hulks
            from .dark_eldar import webway_arrivals     # Webway Portal reserves
            for p in (1, 2):
                webway_arrivals(self.gs, self.tc.dice, p, getattr(self.gs, "webway_hook", None))
        if self.phase_index < len(self.phases) - 1:
            from .game_record import mark as _record_mark    # To do 21: a check point
            _record_mark(self.gs, f"aa_{self.phase}")
            self.phase_index += 1
            self._begin_phase()
            return
        # The round's end is each ship's turn end: held Ghostships and
        # nightmare-struck ships count down (IGOUGO: TurnController.end_phase)
        from .eldar import end_of_turn_ghosts
        from .necrons import end_of_turn_nightmare
        for p in (1, 2):
            end_of_turn_ghosts(self.gs, p)
            end_of_turn_nightmare(self.gs, p)
        self.gs.turn_number += 1
        self.tc.record_action("turn_start", description=f"=== ROUND {self.round} (AA) ===")
        self._start_round()

    # --- activations -------------------------------------------------------
    def next_activation(self) -> Optional[Tuple[int, Optional[str]]]:
        if self.scheduler is None:
            return None
        nxt = self.scheduler.next()
        if nxt is not None:
            self.gs.active_player = nxt[0]
        return nxt

    def remaining_units(self, player: int):
        return self.scheduler.remaining(player) if self.scheduler else []

    def can_decline(self, player: int) -> bool:
        return self.scheduler is not None and self.scheduler.can_decline(player)

    def decline(self, player: int) -> None:
        self.scheduler.decline(player)
        self.gs.add_log(f"[AA] player {player} passes")
        _aa_event(self.gs, player, "aa_decline")

    def activated(self, player: int, unit_key: str) -> None:
        self.scheduler.activated(player, unit_key)
        _aa_event(self.gs, player, "aa_activated", unit=unit_key)
        for s in self.gs.get_ships():
            if s.is_destroyed:
                self.tracker.unit_destroyed(self.gs)
                break

    def force_first(self, requests: Dict[int, str], dice) -> Optional[int]:
        """System 1 forcing (`allow_forcing`): at the start of the shooting or
        movement phase each requesting player spends a re-roll to make one
        ship (friendly or enemy) activate first. Both forcing: a dice-off,
        2D6 + the highest Ld in each fleet, re-rolled on a tie. Returns the
        winning player (None if nobody forced)."""
        if not requests or self.scheduler is None or self.scheduler.mode != "fixed_initiative":
            return None
        paid = {p: k for p, k in requests.items() if self.tc.use_fleet_reroll(p)}
        if not paid:
            return None
        winner = next(iter(paid))
        if len(paid) == 2:
            best = {p: max((s.leadership for s in self.gs.get_ships()
                            if s.player == p and not s.is_destroyed), default=0)
                    for p in paid}
            while True:
                r = {p: dice.roll_2d6(f"Player {p} forcing dice-off (2D6 + Ld {best[p]})")
                     + best[p] for p in paid}
                if r[1] != r[2]:
                    winner = 1 if r[1] > r[2] else 2
                    break
        self.scheduler.force(paid[winner])
        self.gs.add_log(f"[AA] player {winner} forces {paid[winner]} to activate first")
        return winner

    # --- ordnance cadence ----------------------------------------------------
    def may_move_ordnance(self, marker: Dict) -> bool:
        """Ordnance moves `first_turn_moves` times in its first round on the
        board, `later_moves` afterwards, one move per ordnance phase. Moves are
        counted here by marker id (markers are rebuilt from dicts, so extra
        fields wouldn't survive)."""
        launched = marker.get("aa_round_placed", marker.get("launched_turn", self.round))
        if "impaler" in (marker.get("special_rules") or []) and self.impaler_moves(marker) >= 2:
            return False                       # out of fuel after two moves
        used = self.ord_moves.get(marker.get("id"), {}).get(self.round, 0)
        return used < ordnance_moves(launched, self.round, self.cfg)

    def impaler_moves(self, marker: Dict) -> int:
        """Ordnance moves the marker has made so far (every round)."""
        return sum(self.ord_moves.get(marker.get("id"), {}).values())

    def record_ordnance_move(self, marker: Dict, rnd: int = None) -> None:
        rnd = self.round if rnd is None else rnd
        moves = self.ord_moves.setdefault(marker.get("id"), {})
        moves[rnd] = moves.get(rnd, 0) + 1

    def launch_allowed(self) -> bool:
        """New ordnance is launched in the configured ordnance phase."""
        return self.phase == self.cfg.launch_phase



# --- delayed damage (owner's experiment, AARoundConfig.delayed_damage) ----
# Owner (2026-12-09): all damage in the end phase. While it is on, every
# phase records damage instead of applying it, until the end phase's first
# repair step is over (owner: then it lands, and the second step is its one
# repair try; game_flow._resolve_end_phase): hits lost, Leadership lost
# and critical hits are held in gs.aa_state["deferred"] (GameState.update_ship
# calls `defer_write`), and a ship reduced to 0 hits is destroyed, with its
# catastrophic damage roll, only in the end phase (`apply_deferred`). Ships
# keep acting, and being targeted, as they were at the start of the round.
_KILLED = ("destroyed", "drifting_hulk", "burning_hulk")


def deferring(gs) -> bool:
    st = getattr(gs, "aa_state", None) or {}
    return bool(st.get("defer_damage"))


def _ledger(gs, ship_id) -> dict:
    d = gs.aa_state.setdefault("deferred", {})
    return d.setdefault(ship_id, {"hits": 0, "crits": [], "catastrophic": False})


def defer_write(gs, old: dict, new: dict) -> dict:
    """A ship written back while damage is deferred: hits lost, critical hits
    added and destruction are moved to the ledger; `new` keeps the rest."""
    lost = (old.get("hits_remaining") or 0) - (new.get("hits_remaining") or 0)
    pool = list(old.get("critical_damage") or [])
    added, kept = [], []
    for c in new.get("critical_damage") or []:
        if c in pool:
            pool.remove(c)
            kept.append(c)
        else:
            added.append(c)
    killed = new.get("status") in _KILLED and old.get("status") != new.get("status")
    ld_lost = (old.get("leadership") or 0) - (new.get("leadership") or 0)
    if lost <= 0 and not added and not killed and ld_lost <= 0:
        return new
    led = _ledger(gs, new["id"])
    if ld_lost > 0:                   # Ld lost to damage (crits, Eldar hits, Demiurg)
        led["ld"] = led.get("ld", 0) + ld_lost
        new["leadership"] = old.get("leadership")
    if lost > 0:
        led["hits"] += lost
        new["hits_remaining"] = old.get("hits_remaining")
    if added:
        led["crits"] += added
        new["critical_damage"] = kept
    if killed:
        led["catastrophic"] = True
        new["status"] = old.get("status")
    return new


def doomed(gs, ship) -> bool:
    """With damage held, a ship whose held hits will leave it with none: it
    is destroyed in the end phase whatever else hits it (the AI's targets)."""
    led = (getattr(gs, "aa_state", None) or {}).get("deferred") or {}
    d = led.get(ship.id)
    return bool(d) and (ship.hits_remaining - d["hits"] <= 0 or d.get("catastrophic", False))


def defer_catastrophic(gs, ship) -> bool:
    """resolve_catastrophic while deferring: noted for the end phase."""
    if not deferring(gs):
        return False
    _ledger(gs, ship.id)["catastrophic"] = True
    return True


def apply_deferred(gs, dice) -> None:
    """In the end phase, between its two repair steps: every held hit,
    critical hit and Leadership loss lands, then each ship left with no hits
    (or owed a catastrophic roll) is destroyed."""
    st = gs.aa_state or {}
    led = st.pop("deferred", {}) or {}
    st["defer_damage"] = False
    for sd in gs.ships:
        d = led.get(sd["id"])
        if not d:
            continue
        sd["hits_remaining"] = (sd.get("hits_remaining") or 0) - d["hits"]
        sd["critical_damage"] = list(sd.get("critical_damage") or []) + d["crits"]
        if d.get("ld"):
            sd["leadership"] = max(1, (sd.get("leadership") or 0) - d["ld"])
        if d["hits"] or d["crits"]:
            gs.add_log(f"[AA] {sd.get('name', sd['id'])}: deferred damage lands "
                       f"({d['hits']} hits, {len(d['crits'])} critical hits)")
    gs.__dict__.pop("_ships_snapshot", None)
    from .combat import resolve_catastrophic
    for sid, d in led.items():
        s = gs.get_ship_by_id(sid)
        if s is None:
            continue
        if (s.hits_remaining <= 0 and s.status == "active") or (
                d["catastrophic"] and s.hits_remaining <= 0):
            gs.add_log(f"  {s.name}: {resolve_catastrophic(s, dice, gs)}")


def brace_is_reactive(gs) -> bool:
    """IGOUGO: Brace for Impact is declared when attacked (s.7). AA with
    `brace_in_command_phase` (the AA notes' decision): it is a command-phase
    order only, so no reactive prompts."""
    if getattr(gs, "turn_system", "igougo") != "aa":
        return True
    return not config_from(gs).brace_in_command_phase


def lock_boarding(gs, boarder_id: str, target_id: str) -> None:
    """AA (the AA notes, from ABFG): a boarding action locks both ships the
    instant it is declared: neither moves, fires nor launches for the rest of
    the round, and it resolves in the end phase (as IGOUGO's does). In IGOUGO
    only the boarder is marked (s.32); the target's own turn comes later."""
    if getattr(gs, "turn_system", "igougo") != "aa":
        return
    t = gs.get_ship_by_id(target_id)
    if t is not None:
        t.aa_locked = True
        gs.update_ship(t)


def is_locked(ship) -> bool:
    """A ship that can't act this AA round: it declared a boarding action or
    is the target of one (or is still grappled from a drawn one)."""
    return bool(ship.has_boarded or ship.is_grappled or getattr(ship, "aa_locked", False))


def defer_ram(gs, rammer_id: str, target_id: str) -> bool:
    """AA (the AA notes, from ABFG): a ram that connects locks both ships the
    instant it happens (no further move, fire or launch this round) and is
    resolved in the end phase. Returns True when deferred (AA), False in
    IGOUGO, where the caller resolves it at once (s.12)."""
    if getattr(gs, "turn_system", "igougo") != "aa":
        return False
    st = dict(gs.aa_state or {})
    st["pending_rams"] = list(st.get("pending_rams", [])) + [[rammer_id, target_id]]
    gs.aa_state = st
    for sid in (rammer_id, target_id):
        s = gs.get_ship_by_id(sid)
        if s is not None:
            s.aa_locked = True
            gs.update_ship(s)
    gs.add_log("[AA] the ram resolves in the end phase; both ships are locked")
    return True


def resolve_pending_rams(gs, dice, on_hit=None) -> list:
    """The AA end phase: resolve every deferred ram (combat.resolve_ram), in the
    order declared; `on_hit(ship)` after each (destruction checks)."""
    from .combat import resolve_ram
    out = []
    st = dict(gs.aa_state or {})
    for rid, tid in st.get("pending_rams", []):
        r, t = gs.get_ship_by_id(rid), gs.get_ship_by_id(tid)
        if r is None or t is None or r.is_destroyed or t.is_destroyed:
            continue
        gs.add_log(f"[AA] {r.name} rams {t.name} (end phase)")
        out.append(resolve_ram(r, t, dice, gs))
        if on_hit is not None:
            for sid in (tid, rid):
                s = gs.get_ship_by_id(sid)
                if s is not None:
                    on_hit(s)
    st["pending_rams"] = []
    gs.aa_state = st
    return out


def _aa_event(gs, player: int, kind: str, **data) -> None:
    """A player's own AA choice (To do 21: the game record): passing, the unit
    activated, who takes a phase's first activation, the end of a command or
    ordnance step. A replay (replay.AAReplaySeat) reads them back in order."""
    from . import recorder
    keep = gs.active_player
    gs.active_player = player
    with recorder.seat():
        recorder.event(gs, kind, _depth=0, **data)
    gs.active_player = keep
