"""BFG:XR game flow (To do 18): the turn flow without the window.

GameFlow runs a game: the first turn, ending each phase (ordnance movement,
the end phase, the next phase and turn, game over and scenario ends), the
AI's phases and the decision hooks the engine asks through. It knows the
screen only through a few methods a subclass overrides: _update_phase_display,
_show_game_over_dialog, _show_victory_points and _disengage_dialog; it asks
players through ctx.prompt and schedules its steps with self.root.after.

GamePanel (game_panel.py) is the desktop window on top of it; HeadlessGame
(headless_game.py) runs it with no window at all.
"""
import os
from contextlib import contextmanager, nullcontext

from .models import Ship, SpecialOrder  # noqa: F401 (used by the moved flow code)
from .movement_panel import MovementPanel
from .combat_panel import CombatPanel
from .ordnance_panel import OrdnancePanel
from .end_phase_panel import EndPhasePanel
from .aa_panel import AAPanelMixin
from . import recorder


class GameFlow(AAPanelMixin):
    """The game's flow; `self.ctx` is its GameContext, `self.root` its
    scheduler (Tk's root, or headless_game's queue)."""

    def _init_flow(self, ctx, root):
        """Compose the panels on `ctx` and wire the engine's decision hooks."""
        self.ctx = ctx
        self.root = root
        tc = ctx.tc
        self.movement = MovementPanel(self.ctx)
        self.combat = CombatPanel(self.ctx)
        self.ordnance = OrdnancePanel(self.ctx)
        self.ordnance.flow = self             # a replay's record (To do 21)
        self.end_phase = EndPhasePanel(self.ctx)

        # Wire cross-panel references into context
        self.ctx.movement = self.movement
        self.ctx.ordnance = self.ordnance
        self.ctx.combat = self.combat
        # Engine hook: ships about to take damage from ramming, explosions or
        # asteroid fields may brace first (s.7)
        tc.gs.brace_hook = self._brace_hook
        tc.gs.raid_reroll_hook = self._raid_reroll_hook
        tc.gs.slave_hook = self._slave_hook
        tc.gs.impaler_hook = self._impaler_hook
        tc.gs.bomber_reroll_hook = self._bomber_reroll_hook
        tc.gs.foresight_hook = self._foresight_hook
        tc.gs.hulk_crit_hook = self._hulk_crit_hook
        tc.gs.synapse_hook = self._synapse_hook
        tc.gs.dock_hook = self._dock_hook
        tc.gs.webway_hook = self._webway_hook
        tc.gs.minefield_hook = self._minefield_hook
        tc.gs.ld_reroll_hook = self._ld_reroll_hook
        tc.gs.undivided_hook = self._undivided_hook
        tc.gs.crit_reroll_hook = self._crit_reroll_hook
        tc.gs.turret_choice_hook = self._turret_choice_hook
        tc.gs.mr_suppress_hook = self._mr_suppress_hook
        tc.gs.reserve_hook = self._reserve_hook
        tc.gs.low_orbit_hook = self._low_orbit_hook
        tc.gs.low_orbit_facing_hook = self._low_orbit_facing_hook
        tc.gs.assault_hook = self._assault_hook
        tc.gs.overcharge_hook = self._overcharge_hook
        tc.gs.mds_charge_hook = self._mds_charge_hook
        tc.gs.mds_template_hook = self._mds_template_hook
        tc.gs.domination_placement_hook = self._domination_placement_hook
        tc.gs.mds_disrupt_hook = self._mds_disrupt_hook
        tc.gs.mds_fire_hook = self._mds_fire_hook
        tc.gs.mds_combine_hook = self._mds_combine_hook
        tc.gs.edge_choice_hook = self._edge_choice_hook
        tc.gs.division_choice_hook = self._division_choice_hook
        tc.gs.rift_choice_hook = self._rift_choice_hook
        tc.gs.satellite_choice_hook = self._satellite_choice_hook
        tc.gs.marker_choice_hook = self._marker_choice_hook
        tc.gs.field_choice_hook = self._field_choice_hook
        tc.gs.convoy_marker_hook = self._convoy_marker_hook
        tc.gs.convoy_entry_hook = self._convoy_entry_hook
        tc.gs.alert_choice_hook = self._alert_choice_hook
        tc.gs.patrol_anchor_hook = self._patrol_anchor_hook
        tc.gs.patrol_facing_hook = self._patrol_facing_hook
        tc.gs.bait_arrival_hook = self._bait_arrival_hook
        tc.gs.flee_target_hook = self._flee_target_hook
        tc.gs.fire_ship_hook = self._fire_ship_hook
        tc.gs.hive_hook = self._hive_hook
        tc.gs.ds_translate_hook = self._ds_translate_hook
        tc.gs.ds_choice_hook = self._ds_choice_hook
        tc.gs.warp_beasts_hook = self._warp_beasts_hook
        tc.gs.tide_hook = self._tide_hook
        tc.gs.tide_launch_hook = self._tide_launch_hook
        tc.gs.evasive_hook = self._evasive_hook
        tc.gs.anchor_hook = self._anchor_hook
        # To do 21: every hook's answer is a recorded decision (a replay reads
        # it back instead of asking the AI or a player again)
        from .recorder import recorded_hook
        # (not the hooks that act as well as decide: they record their own
        # decision inside, then act - Brace rolls its check, a re-roll is spent)
        acting = {"brace_hook", "ld_reroll_hook"}
        for k in [k for k in vars(tc.gs) if k.endswith("_hook") and callable(getattr(tc.gs, k))
                  and k not in acting and not getattr(getattr(tc.gs, k), "recorded", False)]:
            setattr(tc.gs, k, recorded_hook(tc.gs, k[:-5], getattr(tc.gs, k)))

        self._game_over = False
        self._ai_thinking = False   # expert AI search running on a worker thread
        self._ai_epoch = 0          # bumped on load so stale AI callbacks do nothing
        self.ctx.actions_locked = self._actions_locked

    # ── The screen (overridden by GamePanel) ────────────────────────────────

    def _update_phase_display(self):
        """Show the phase, turn and whose turn it is."""

    def _show_victory_points(self):
        """Show the victory points so far."""

    def _show_game_over_dialog(self, winner, reason: str = "", detail: str = ""):
        """The game is over: show the result."""
        self.game_result = {"winner": winner, "reason": reason, "detail": detail}

    def _disengage_dialog(self):
        """A human player's disengage choices (the window asks)."""

    def _brace_hook(self, ship, attacker_key, attacker_name, expected):
        """GameState.brace_hook: ask the ship's player (the AI decides for its
        own ships). A human is asked only on the Tk main thread (elsewhere: no
        Brace); an AI ship decides on any thread, so the expert's moves (a worker
        thread) and a replay decide alike (To do 21)."""
        import threading
        if (threading.current_thread() is not threading.main_thread()
                and not self.ctx.is_ai_controlled(ship.player, ship)):
            return False
        from .combat import squadron_group
        main = threading.current_thread() is threading.main_thread()
        return self.combat._brace_before_attack(
            attacker_key, attacker_name, ship, expected,
            log_fn=None if main else self.ctx.gs.add_log,      # no Tk off the main thread
            group=squadron_group(ship, self.ctx.gs.get_ships()))

    def _mr_suppress_hook(self, ship, group):
        """GameState.mr_suppress_hook (s.27): how many of the wave's multi-role
        fighter-bombers suppress turrets instead of attacking (before the
        turrets fire; at least one squadron must attack)."""
        import threading
        from .waves import mr_suppress_candidates
        if threading.current_thread() is not threading.main_thread():
            return 0
        n_mr = len(mr_suppress_candidates(group))
        from .waves import best_mr_suppress
        from .ordnance import turret_hit_on, ordnance_turrets
        from .ordnance import get_massed_turret_bonus
        t = ordnance_turrets(ship, self.ctx.gs)
        best = best_mr_suppress(group, t, (7 - turret_hit_on(ship)) / 6.0, ship.lowest_armor_value,
                                shots=t + get_massed_turret_bonus(ship, self.ctx.gs.get_ships()))
        return self.ctx.prompt.choose("Suppress turrets?",
            f"A wave of {len(group)} squadrons is attacking {ship.name} "
            f"({ship.effective_turrets} turrets). {n_mr} multi-role squadron(s) may suppress "
            f"turrets instead of attacking (s.27): each surviving one gives a bomber exactly 3 "
            f"attacks. At least one squadron must attack. How many suppress?",
            [(str(k), k) for k in range(n_mr + 1)], best)

    def _turret_choice_hook(self, ship, craft, torps):
        """GameState.turret_choice_hook (s.28): attack craft and torpedoes /
        mines attack this ship in one phase; its turrets may defend against
        one kind only. Off the main thread nothing is asked (AI choice)."""
        import threading
        if threading.current_thread() is not threading.main_thread():
            return None
        tdesc = ", ".join(f"{m.ordnance_type} S{m.strength}" for m in torps)
        from .ordnance import choose_turret_target
        best = choose_turret_target(ship, craft, torps, self.ctx.gs, ai=True)
        return self.ctx.prompt.choose("Turrets: attack craft or torpedoes?",
            f"{ship.name} is attacked by {len(craft)} attack craft squadron(s) and by {tdesc}. "
            f"Its turrets can defend against only one kind this phase (s.28).",
            [("Shoot the attack craft", "craft"), ("Shoot the torpedoes / mines", "torp")], best)

    def _crit_reroll_hook(self, player, text, best=False):
        """GameState.crit_reroll_hook (Mark of Tzeentch): ask the owner. Off the
        main thread nothing is asked (the engine's AI choice applies)."""
        import threading
        if threading.current_thread() is not threading.main_thread():
            return False
        return self.ctx.prompt.choose("Mark of Tzeentch", f"Player {player}: {text}",
                      [("Re-roll", True), ("Keep", False)], best)

    def _first_turn_roll_off(self):
        """s.2 First turn: roll off; the winner moves first or second (the AI
        by first_turn.ai_moves_first, a human asked with "Auto (best)")."""
        from .first_turn import roll_off, ai_moves_first
        from .dice import DiceRoller
        gs = self.ctx.gs
        auto = DiceRoller(mode="auto")
        winner, (a, b) = roll_off(auto if self.ctx.is_ai_controlled(1) else self.ctx.dice,
                                  auto if self.ctx.is_ai_controlled(2) else self.ctx.dice)
        best = ai_moves_first(gs, winner)
        if self.ctx.is_ai_controlled(winner):
            first = best
        else:
            first = self.ctx.prompt.choose("First Turn",
                           f"Roll-off: player 1 rolled {a}, player 2 rolled {b}. "
                           f"Player {winner} wins: move first or second?",
                           [("Move first", True), ("Move second", False)], best)
        gs.first_player = winner if first else 3 - winner
        self.ctx.log(f"First turn: player {winner} wins the roll-off ({a} v {b}) and "
                     f"chooses to move {'first' if first else 'second'}")

    def _undivided_hook(self, ship, leader, label):
        """GameState.undivided_hook: Mark of Chaos Undivided, once per game
        before a Leadership test or command check. A human owner is asked
        ("Auto (best)" is the AI's rule); the AI decides for its own fleet.
        Main thread only."""
        import threading
        from .chaos_undivided import ai_wants_undivided
        best = ai_wants_undivided(self.ctx.gs, ship, leader, label)
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(ship.player, ship)):
            return best
        return self.ctx.prompt.choose("Mark of Chaos Undivided",
                      f"{ship.name} is about to test Leadership ({label}, Ld {ship.leadership}). "
                      f"Use the Mark of Chaos Undivided now (once per game): the whole fleet "
                      f"uses {leader.name}'s Ld {leader.leadership} until the end of the turn?",
                      [("Use it", True), ("Not now", False)], best)

    def _ld_reroll_hook(self, ship, label, roll, needed):
        """GameState.ld_reroll_hook: a failed Leadership test may use a fleet
        commander re-roll (s.5). A human owner is asked; the AI uses one while
        it has two or more left. A human is asked only on the main thread; the AI
        decides on any thread (To do 21: the same game whichever thread runs it)."""
        import threading
        if (threading.current_thread() is not threading.main_thread()
                and not self.ctx.is_ai_controlled(ship.player, ship)):
            return False
        tc = self.ctx.tc
        left = tc.get_fleet_rerolls(ship.player, ship)
        if left <= 0:
            return False
        from . import recorder

        def choose():
            from .ai_rerolls import should_reroll     # importance-based (owner guidance)
            if self.ctx.is_ai_controlled(ship.player, ship):
                return bool(should_reroll(ship, label, self.ctx.gs, left))
            return bool(self.ctx.prompt.choose("Leadership Test Failed - Re-roll?",
                f"{ship.name}: {label} failed (rolled {roll} vs Ld {needed}). "
                f"Use a fleet commander re-roll ({left} left)?",
                [("Re-roll", True), ("Don't", False)],
                should_reroll(ship, label, self.ctx.gs, left)))
        # the decision recorded (To do 21), the re-roll spent here either way
        use = recorder.decide(self.ctx.gs, ship.player, "ld_reroll", choose, _always=True,
                              ship=ship.id)
        if use and tc.use_fleet_reroll(ship.player, ship):
            log = self.ctx.log if threading.current_thread() is threading.main_thread() \
                else self.ctx.gs.add_log                    # no Tk off the main thread
            log(f"  {ship.name}: fleet re-roll for {label}")
            return True
        return False

    def _raid_reroll_hook(self, owner, roll, effective, target):
        """GameState.raid_reroll_hook (Wings of Fury): ask a human owner whether
        to re-roll a Thunderhawk raid. None lets the engine decide (AI owner,
        or off the Tk main thread)."""
        import threading
        gs = self.ctx.gs
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(owner)):
            return None
        from .hit_and_run import describe_raid_result
        shown = f"{roll}" + (f" ({effective} after modifiers)" if effective != roll else "")
        from .hit_and_run import best_raid_reroll
        return self.ctx.prompt.choose("Raid re-roll (Wings of Fury / Pain Frenzy)",
            f"Hit-and-run result against {target.name} rolled {shown}: "
            f"{describe_raid_result(effective, target)}. Re-roll it? The second result "
            f"stands, even if it is worse.",
            [("Re-roll", True), ("Keep", False)],
            best_raid_reroll(roll, effective, target, gs, owner))

    def _impaler_hook(self, owner, target, vals, best):
        """GameState.impaler_hook (Dark Eldar Impaler, Xenos p.5): ask a human
        owner for two hit-and-run raids or one critical hit, with "Auto"
        (the option worth more expected VP). None lets the engine decide."""
        import threading
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(owner)):
            return None
        return self.ctx.prompt.choose(
            "Impaler",
            f"Your Impaler connects with {target.name}. Two hit-and-run raids (a D6 each) "
            f"or one critical hit (2D6)?",
            [("Two hit-and-run raids", "raids"), ("One critical hit", "crit")], best)

    def _bomber_reroll_hook(self, owner, target, roll, best):
        """GameState.bomber_reroll_hook (Eldar bombers, MMS p.4): ask a human
        owner whether to re-roll the bombers' D6 of attacks, with "Auto" (the
        choice worth more expected VP). None lets the engine decide."""
        import threading
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(owner)):
            return None
        return self.ctx.prompt.choose(
            "Bombers: re-roll attacks?",
            f"Your bombers rolled {roll} for their attacks on {target.name} (less one per "
            f"turret). Re-roll it? The second roll stands, even if it is worse.",
            [("Re-roll", True), ("Keep", False)], best)

    def _hulk_crit_hook(self, target, opts, best):
        """GameState.hulk_crit_hook (Space Hulk Critical Hits, weapons
        clusters): the attacker picks which weapon loses 2; a human attacker is
        asked, with "Auto" (the AI's pick). None lets the engine decide."""
        import threading
        attacker = 3 - target.player
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(attacker)):
            return None
        return self.ctx.prompt.choose(
            "Space hulk critical: weapons clusters",
            f"Critical hit on {target.name}: choose which of its weapons loses 2.",
            [(label, k) for k, (label, _kind, _i) in enumerate(opts)], best)

    def _foresight_hook(self, target, hits, best):
        """GameState.foresight_hook (Eldar Seer Council, MMS p.15): ask a
        human owner whether to use Foresight now, with "Auto" (the choice worth
        more expected VP). None lets the engine decide."""
        import threading
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(target.player)):
            return None
        return self.ctx.prompt.choose(
            "Seer Council: Foresight?",
            f"{target.name} is about to take {hits} hit(s). Use the Seer Council's "
            f"Foresight (once a battle)? The ship goes onto Brace for Impact now: a 4+ save "
            f"against each hit, critical dice that score a critical re-rolled, and its "
            f"firepower halved until the end of its next turn.",
            [("Use Foresight", True), ("Not now", False)], best)

    def _slave_hook(self, owner, target, what, best):
        """GameState.slave_hook (Dark Eldar slave-taking, Xenos p.4): ask a
        human owner whether to take slaves instead of resolving the raid /
        Impaler. None lets the engine decide (AI owner, off the main thread)."""
        import threading
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(owner)):
            return None
        gain = "D6 x 5 VP" if what == "Impaler" else "+5 VP"
        return self.ctx.prompt.choose("Slave-taking",
            f"Your {what} reaches {target.name}. Take slaves ({gain}) instead of "
            f"resolving the attack? A braced target still saves on 4+.",
            [("Take slaves", True), ("Attack", False)], best)

    def _synapse_hook(self, creature, candidates):
        """GameState.synapse_hook (Tyranids, Xenos p.104): which unit the
        synapse creature tries to control next, or None to stop (a Vanguard
        fleet: whether this unit tests to ignore its instinct). A human player
        is asked, with "Auto" the default order; the AI uses the default."""
        import threading
        from .tyranids import default_control_order, unit_of
        gs = self.ctx.gs
        best = default_control_order(gs, creature, candidates)
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(creature.player, creature)):
            return best
        opts = [(f"{c.name}" + (f" (squadron of {len(unit_of(gs, c))})"
                                if len(unit_of(gs, c)) > 1 else ""), c.id) for c in candidates]
        opts.append(("Stop (no more attempts)", None))
        pick = self.ctx.prompt.choose(
            "Synaptic control", f"{creature.name}: which unit should it try to control next? "
            f"A failed command check ends its synaptic control this turn; uncontrolled units "
            f"act on Instinctive Behaviour.", opts, best.id if best else None)
        return next((c for c in candidates if c.id == pick), None)

    def _dock_hook(self, gs, ship, station, docking: bool) -> bool:
        """GameState.dock_hook (Tormentor docking, Xenos p.12): whether `ship`
        tests to dock with `station` (or, docked, to undock). A human player is
        asked through the recorded prompt, "Auto" the AI's choice; the AI
        decides by dark_eldar.ai_dock_wanted."""
        import threading
        from .dark_eldar import ai_dock_wanted
        best = ai_dock_wanted(gs, ship, station, docking)
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(ship.player, ship)):
            return best
        if docking:
            text = (f"{ship.name} touches {station.name}: test Leadership to dock? Docked, it "
                    f"can't attack or launch ordnance; docked all turn it gets +2D6 to "
                    f"repairs and reloads its ordnance in the end phase.")
        else:
            text = (f"{ship.name} is docked with {station.name}: test Leadership to undock "
                    f"(and move this turn)?")
        return self.ctx.prompt.yes_no("Tormentor docking", text, best)

    def _webway_hook(self, player, options, best):
        """GameState.webway_hook (Webway Portal, Xenos p.12): which reserve
        unit arrives ("owner's choice"); a human through the recorded prompt,
        "Auto" the AI's (the dearest unit)."""
        import threading
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(player)):
            return best
        return self.ctx.prompt.choose("Webway Portal", f"Player {player}: a reserve unit "
                                      f"arrives through the Webway. Which one?", options, best)

    def _minefield_hook(self, owner, ship, field) -> bool:
        """GameState.minefield_hook (Rulebook p.67): a detected ship; the
        owner "may place one mine marker touching the field's edge". A human
        is asked through the recorded prompt (Auto: place it, as the AI
        always does: a mine only goes after enemies); it goes at the edge
        point nearest the ship (owner ruling)."""
        import threading
        if (threading.current_thread() is not threading.main_thread()
                or self.ctx.is_ai_controlled(owner)):
            return True
        return self.ctx.prompt.yes_no(
            "Minefield", f"Your minefield detects {ship.name}: place a mine at the "
            f"minefield's edge nearest it?", True)

    def _is_ai_turn(self) -> bool:
        gs = self.ctx.gs
        if gs.current_phase == "setup":
            return False
        if getattr(self, "replay_phases", ()):
            return True
        from .teams import is_team_game, ai_seats, human_seats
        if is_team_game(gs) and not self._aa_on():
            # team play (To do 22): the AI plays its members' ships first, then
            # the human members theirs (a mixed team); an all-human team never
            p = gs.active_player
            if not ai_seats(gs, p):
                return False
            if not human_seats(gs, p):
                return True
            return self._team_ai_key() not in getattr(self, "_team_ai_done", set())
        return gs.ai_spectator or (
            gs.ai_player is not None and gs.active_player == gs.ai_player)

    @contextmanager
    def _auto_dice(self):
        """Roll automatically for the duration (rolls made on the AI's behalf)."""
        gs, dice = self.ctx.gs, self.ctx.dice
        old = (gs.dice_mode, dice.mode)
        gs.dice_mode = dice.mode = "auto"
        try:
            yield
        finally:
            gs.dice_mode, dice.mode = old

    def _auto_dice_if(self, condition: bool):
        return self._auto_dice() if condition else nullcontext()

    def _actions_locked(self) -> bool:
        return self._game_over or self._ai_thinking or self._is_ai_turn()

    def _busy_with_ai(self) -> bool:
        """Tell the player to wait if the AI search is mid-flight."""
        if self._ai_thinking:
            self.ctx.prompt.notify("AI Thinking",
                                "The AI is still planning its move. Try again in a moment.")
            return True
        return False

    def _network_sync_phase(self):
        """After each phase: active player sends state; passive player receives."""
        net = self.ctx.network
        if net is None:
            return
        gs = self.ctx.gs
        local = self.ctx.local_player
        try:
            # The player who just finished their turn sends state
            if local == gs.active_player:
                net.send_state(gs)
            else:
                # Receive updated state from the active player
                new_gs = net.recv_state()
                # Preserve our reference but overwrite all mutable fields
                for attr in ("ships", "ordnance", "blast_markers", "phenomena",
                             "log", "turn_number", "current_phase", "active_player",
                             "phase_step"):
                    setattr(gs, attr, getattr(new_gs, attr))
        except ConnectionError as e:
            self.ctx.prompt.notify("Multiplayer Error",
                                 f"Network error: {e}\nGame will continue locally.", "error")
            self.ctx.network = None

    # ── Game flow ─────────────────────────────────────────────────────────────

    def _fleet_engagement_formations(self):
        """Fleet Engagement (p.108): each player secretly picks a formation (a
        human from a dialog; the AI at random, judgement), then the set-up
        and roles follow from the table and a roll (scenarios)."""
        from .rng import game_random
        from .scenarios import FORMATIONS, resolve_formations
        from .dice import DiceRoller
        gs = self.ctx.gs
        forms = {}
        for p in (1, 2):
            if self.ctx.is_ai_controlled(p):
                forms[p] = game_random(gs).choice(FORMATIONS)
            else:
                forms[p] = self.ctx.prompt.choose("Fleet Engagement",
                                  f"Player {p}: choose your fleet's formation (secret)",
                                  [(f.title(), f) for f in FORMATIONS], "wedge")

        def pick(player, options):
            if self.ctx.is_ai_controlled(player):
                return options[0]
            labels = [(f"Set-up {s}" + (f" as {'attacker' if r == 'atk' else 'defender'}"
                                        if r else ""), (s, r)) for s, r in options]
            return self.ctx.prompt.choose("Fleet Engagement", f"Player {player}: you choose the "
                          f"set-up", labels, options[0])
        resolve_formations(gs, forms[1], forms[2], DiceRoller(mode="auto"), pick)
        self.ctx.log(gs.log[-1])

    def _reserve_hook(self, player, names) -> bool:
        """Scenario reinforcements (The Bait, Rearguard Attack) may enter this
        turn: the AI brings them on at once (judgement); a human is asked."""
        import threading
        if self.ctx.is_ai_controlled(player) or \
                threading.current_thread() is not threading.main_thread():
            return True
        return self.ctx.prompt.choose("Reinforcements",
                      f"Player {player}: bring {names} on from the table edge this turn?",
                      [("Enter now", True), ("Wait", False)], True)

    def _low_orbit_hook(self, ship) -> bool:
        """Low orbit (s.39): a ship in the planet's gravity well at the start of
        its turn may enter low orbit. A human is asked, with "Auto (best)"
        (the AI's choice, `planet_scenarios.wants_low_orbit`)."""
        import threading
        from .planet_scenarios import wants_low_orbit
        best = wants_low_orbit(self.ctx.gs, ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose("Low orbit",
                      f"{ship.name} is in the planet's gravity well: enter low orbit?",
                      [("Enter low orbit", True), ("Stay in high orbit", False)], best)

    def _low_orbit_facing_hook(self, ship) -> float:
        """Entering low orbit: the owning player chooses the facing (owner
        ruling); "Auto" is along the planet edge (`low_orbit.default_facing`)."""
        import threading
        from .low_orbit import FACINGS, default_facing
        best = default_facing(ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose("Low orbit facing",
                      f"{ship.name} enters low orbit touching the edge furthest from the "
                      f"planet. Which way does it face?", FACINGS, best)

    def _ds_translate_hook(self, ship):
        """A daemonship in the Warp at the end of its movement phase: try warp
        translation next to which capital ship, or wait ("Auto": the AI's)."""
        import threading
        from .daemonships import ai_arrival, arrival_near
        gs = self.ctx.gs
        best = ai_arrival(gs, ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        caps = [s for s in gs.get_ships() if s.status == "active" and not s.is_disengaged
                and s.ship_type in ("cruiser", "battleship") and s.id != ship.id]
        name = gs.get_ship_by_id(best[0]).name if best else "wait"
        opts = [(f"Auto ({name})", "auto"), ("Wait in the Warp", None)] + \
            [(f"Next to {s.name}", s.id) for s in caps]
        pick = self.ctx.prompt.choose(
            "Warp translation", f"{ship.name}: translate from the Warp (2+ on a D6) to "
            f"within 20cm of a capital ship?", opts, "auto")
        if pick == "auto":
            return best
        if pick is None:
            return None
        return arrival_near(gs, ship, gs.get_ship_by_id(pick))

    def _warp_beasts_hook(self, ship, targets, best):
        """Warp Beasts (once per game, D6 damage on an enemy within 15cm):
        which enemy, or not yet ("Auto": `chaos_boons.ai_beast_target`)."""
        import threading
        gs = self.ctx.gs
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        name = gs.get_ship_by_id(best).name if best else "not yet"
        return self.ctx.prompt.choose(
            "Warp Beasts", f"{ship.name}: loose the Warp Beasts (once per game: D6 damage past "
            f"shields and defences; a Brace saves)?",
            [(f"Auto ({name})", best), ("Not yet", None)] + [(t.name, t.id) for t in targets],
            best)

    def _tide_hook(self, ship, target, best) -> bool:
        """The Berzerker Tide after a won boarding action: D3 extra criticals on
        the ship boarded, then no special orders until the end of its next turn."""
        import threading
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose(
            "Berzerker Tide", f"{ship.name}: inflict D3 extra critical hits on {target.name}? "
            f"(then no special orders until the end of its next turn)",
            [(f"Auto ({'yes' if best else 'no'})", best), ("Yes", True), ("No", False)], best)

    def _anchor_hook(self, ship, best) -> float:
        """Gravity Anchor at the end of its movement phase: an extra 45° turn
        ("Auto": `refits.ai_anchor`)."""
        import threading
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        name = {45.0: "turn +45°", -45.0: "turn -45°"}.get(best, "no")
        return self.ctx.prompt.choose(
            "Gravity Anchor", f"{ship.name}: make the gravity anchor's extra 45° turn?",
            [(f"Auto ({name})", best), ("Turn +45°", 45.0), ("Turn -45°", -45.0),
             ("No", 0)], best)

    def _evasive_hook(self, ship, best) -> float:
        """Evasive Jets at the start of the enemy shooting phase: a Leadership
        test, then a 45° turn ("Auto": `refits.ai_evasive`)."""
        import threading
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        name = {45.0: "turn +45°", -45.0: "turn -45°"}.get(best, "no")
        return self.ctx.prompt.choose(
            "Evasive Jets", f"{ship.name}: fire the evasive jets? (a Leadership test; passed, "
            f"it turns 45° and can't take special orders in its next turn)",
            [(f"Auto ({name})", best), ("Turn +45°", 45.0), ("Turn -45°", -45.0),
             ("No", 0)], best)

    def _tide_launch_hook(self, ship, best) -> bool:
        """The Berzerker Tide at the end of the shooting phase: D3 extra attack
        craft markers, then its bays can't reload in its next turn."""
        import threading
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose(
            "Berzerker Tide", f"{ship.name}: launch D3 extra attack craft markers? (then its "
            f"bays can't reload in its next turn)",
            [(f"Auto ({'yes' if best else 'no'})", best), ("Yes", True), ("No", False)], best)

    def _ds_choice_hook(self, ship, what: str) -> bool:
        """A daemonship at the end of its movement phase: materialise / haunt
        ("Auto": `daemonships.ai_materialise` / `ai_haunt`)."""
        import threading
        from .daemonships import ai_materialise, ai_haunt, ai_reload
        best = {"materialise": ai_materialise, "reload": ai_reload}.get(
            what, ai_haunt)(self.ctx.gs, ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        text = {"materialise": "materialise now? (a Leadership test: failed, half armament "
                               "this turn; no special orders until the end of its next turn)",
                "reload": "Reload Ordnance in the Warp? (a command check)"}.get(
            what, "return to the Warp (haunting)? It may come back later by warp "
                  "translation, repairing on 4+ meanwhile.")
        return self.ctx.prompt.choose(
            "Daemonship", f"{ship.name}: {text}",
            [(f"Auto ({'yes' if best else 'no'})", best), ("Yes", True), ("No", False)], best)

    def _hive_hook(self, ship, spots, left, best):
        """Terminus Est's Hives of Nurgle after a stage of its move: blast
        markers along that path, at most `left` (minimal form: the path's
        start, end or both; "Auto" is the AI's spots, `hives.ai_spots`)."""
        import threading
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        opts = [(f"Auto ({len(best)} marker(s))", best), ("None", []),
                ("At the start of the path", [spots[0]]), ("At the end of the path", [spots[-1]])]
        if left >= 2 and len(spots) > 1:
            opts.append(("At the start and the end", [spots[0], spots[-1]]))
        return self.ctx.prompt.choose(
            "Hives of Nurgle", f"{ship.name}: place blast markers along its path (up to {left})?",
            opts, best)

    def _fire_ship_hook(self, ship) -> bool:
        """A fire ship after a stage of its move may detonate (src/fire_ships.py);
        "Auto" is the AI's choice (`fire_ships.ai_detonate`)."""
        import threading
        from .fire_ships import ai_detonate
        best = ai_detonate(self.ctx.gs, ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose(
            "Fire Ship", f"{ship.name}: detonate now? D3 Fire criticals on every ship within "
            f"3D6cm (friend or foe), ordnance in range removed; the fire ship is destroyed.",
            [(f"Auto ({'detonate' if best else 'not yet'})", best), ("Detonate", True),
             ("Not yet", False)], best)

    def _flee_target_hook(self, ship, phenomenon) -> str:
        """Dying Race (MMS p.4): a disabled Eldar ship heads for the nearest
        celestial phenomenon or table edge, its player's choice; "Auto" is
        the AI's (the nearest edge, judgement). Returns "edge" or the
        phenomenon's id."""
        import threading
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return "edge"
        name = phenomenon.phenomenon_type.replace("_", " ")
        return self.ctx.prompt.choose(
            "Dying Race", f"{ship.name} is disabled: it may only try to disengage. Head for "
            f"the nearest table edge or the nearest celestial phenomenon ({name})?",
            [("Auto (nearest table edge)", "edge"), ("Nearest table edge", "edge"),
             (f"Nearest phenomenon: {name}", phenomenon.id)], "edge")

    def _edge_choice_hook(self, player: int, title: str, options, best: str) -> str:
        """A player's table edge at set-up (Rescue, Line Breaker, Alien
        Intervention): an AI player takes `best`; "Auto" is the same."""
        if self.ctx.is_ai_controlled(player):
            return best
        label = next((lab for lab, v in options if v == best), best)
        return self.ctx.prompt.choose(title, f"Player {player}: choose the table edge.",
                                      [(f"Auto ({label})", best)] + list(options), best)

    def _bait_arrival_hook(self, player: int, options):
        """The Bait's reinforcements after turn 1 (To do 7): an index into `options`
        ((edge, cm from the short edge), index 0 the short edge, the usual entry). An AI
        or "Auto" takes the short edge."""
        if self.ctx.is_ai_controlled(player):
            return 0
        labels = ["Short edge (the usual entry)"] + [
            f"{edge} long edge, {d:g}cm from the short edge"
            for edge, d in options[1:]]
        ans = self.ctx.prompt.choose(
            "The Bait: reinforcements",
            f"Player {player}: where do the reinforcements enter? (up to 30cm a turn along a "
            f"long edge, from the second turn)",
            [(lab, i) for i, lab in enumerate(labels)], 0)
        return ans if isinstance(ans, int) else 0

    def _patrol_facing_hook(self, player: int, headings):
        """The defender's facing for a patrol group (booklet: "a direction of the
        defender's choice"): an index into `headings` (degrees; 0 = +x), or None for
        "Auto" (the usual facing, towards the enemy)."""
        if self.ctx.is_ai_controlled(player):
            return None
        options = [("Auto (towards the enemy)", "auto")] + [
            (f"{h:g} degrees", i) for i, h in enumerate(headings)]
        ans = self.ctx.prompt.choose(
            "Patrol: facing",
            f"Player {player}: which way does this patrol face?", options, "auto")
        return None if ans == "auto" else ans

    def _patrol_anchor_hook(self, player: int, spots):
        """Planetary Assault: the attacker places a defender patrol group (To do 7): an
        index into `spots` (the group's middle), or None for "Auto" (the automatic column)."""
        if self.ctx.is_ai_controlled(player) or not spots:
            return None
        options = [("Auto (automatic column)", "auto")] + [
            (f"{x:g}, {y:g}cm", i) for i, (x, y) in enumerate(spots)]
        ans = self.ctx.prompt.choose(
            "Planetary Assault: patrol",
            f"Player {player}: place this patrol (30cm from every edge, not in a phenomenon).",
            options, "auto")
        return None if ans == "auto" else ans

    def _alert_choice_hook(self, player: int, options):
        """Surprise Attack's full-alert unit (To do 7): an index into `options` (unit,
        points), or None for "Auto" (the dearest remaining unit)."""
        if self.ctx.is_ai_controlled(player) or not options:
            return None
        labels = [(f"Auto (dearest: {options[0][0]}, {options[0][1]} pts)", "auto")] + [
            (f"{k} ({v} pts)", i) for i, (k, v) in enumerate(options)]
        ans = self.ctx.prompt.choose(
            "Surprise Attack: full alert",
            f"Player {player}: choose a ship or squadron to go on full alert.", labels, "auto")
        return None if ans == "auto" else ans

    def _convoy_marker_hook(self, player: int, spots):
        """The Convoy's contact marker (To do 7): an index into `spots`, or None for
        "Auto" (the automatic grid spot)."""
        if self.ctx.is_ai_controlled(player) or not spots:
            return None
        options = [("Auto (grid)", "auto")] + [
            (f"{x:g}, {y:g}cm", i) for i, (x, y) in enumerate(spots)]
        ans = self.ctx.prompt.choose(
            "Convoy: contact marker",
            f"Player {player}: place a face-down contact marker (30cm apart, not within 30cm of "
            f"an edge).", options, "auto")
        return None if ans == "auto" else ans

    def _convoy_entry_hook(self, player: int, heights):
        """The Convoy's entry point along the defender's rolled edge (To do 7): an index
        into `heights`, or None for "Auto" (the middle of the edge)."""
        if self.ctx.is_ai_controlled(player) or not heights:
            return None
        options = [("Auto (middle)", "auto")] + [
            (f"{y:g}cm along the edge", i) for i, y in enumerate(heights)]
        ans = self.ctx.prompt.choose(
            "Convoy: entry point",
            f"Player {player}: where does the convoy enter? (at least 45cm from either long edge)",
            options, "auto")
        return None if ans == "auto" else ans

    def _field_choice_hook(self, player: int, spots):
        """Destroy the Docks' asteroid field (To do 7): an index into `spots`, or None
        for "Auto" (the module's automatic position)."""
        if self.ctx.is_ai_controlled(player) or not spots:
            return None
        options = [("Auto (automatic position)", "auto")] + [
            (f"{x:g}, {y:g}cm", i) for i, (x, y) in enumerate(spots)]
        ans = self.ctx.prompt.choose(
            "Destroy the Docks: asteroid field",
            f"Player {player}: place your asteroid field outside the planet's gravity well.",
            options, "auto")
        return None if ans == "auto" else ans

    def _marker_choice_hook(self, player: int, spots):
        """Escalating Engagement's starting contact marker (To do 7): an index into
        `spots`, or None for "Auto" (the dice place it, as before)."""
        if self.ctx.is_ai_controlled(player) or not spots:
            return None
        options = [("Auto (dice)", "auto")] + [
            (f"{x:g}, {y:g}cm", i) for i, (x, y) in enumerate(spots)]
        ans = self.ctx.prompt.choose(
            "Escalating Engagement: starting marker",
            f"Player {player}: place your contact marker (30cm from every edge, 60cm from the "
            f"enemy's marker).", options, "auto")
        return None if ans == "auto" else ans

    def _satellite_choice_hook(self, player: int, group: str, k: int, auto: str, types):
        """Destroy the Docks' defender satellite (To do 7): one of `types`, or "Auto"
        (the module's mix for that slot)."""
        if self.ctx.is_ai_controlled(player):
            return auto
        options = [(f"Auto ({auto})", auto)] + [(t, t) for t in types]
        return self.ctx.prompt.choose(
            "Destroy the Docks: satellite",
            f"Player {player}: the {group} platform {k + 1} of 4: which satellite?",
            options, auto)

    def _rift_choice_hook(self, player: int, spots):
        """Navigate the Storm's warp rift at set-up (To do 7): the index of one of
        `spots` (the best first), or None for "Auto", the AI's best spot."""
        if self.ctx.is_ai_controlled(player) or not spots:
            return None
        options = [(f"Auto ({spots[0][0]:g}, {spots[0][1]:g}cm)", "auto")] + [
            (f"{x:g}, {y:g}cm" + (" (best)" if i == 0 else ""), i)
            for i, (x, y) in enumerate(spots)]
        ans = self.ctx.prompt.choose(
            "Navigate the Storm: warp rift",
            f"Player {player}: where does this warp rift go?", options, "auto")
        return None if ans == "auto" else ans

    def _division_choice_hook(self, player: int, auto):
        """Escalating Engagement's divisions at set-up (To do 7): "Auto" is the AI's
        split; otherwise the number of divisions, then the division of each unit
        (dearest first). Returns the divisions (lists of unit keys)."""
        from .escalating import _units
        if self.ctx.is_ai_controlled(player):
            return auto
        units = sorted(_units(self.ctx.gs, player).items(), key=lambda kv: (-kv[1], kv[0]))
        names = [k for k, _v in units]
        top = min(5, len(names))
        counts = [(f"{k} division{'s' if k > 1 else ''}", k) for k in range(1, top + 1)]
        n = self.ctx.prompt.choose(
            "Escalating Engagement: divisions",
            f"Player {player}: split the fleet into how many divisions (one contact marker each)?",
            [(f"Auto ({len(auto)})", "auto")] + counts, "auto")
        if n == "auto" or not names:
            return auto
        divs = [[] for _ in range(n)]
        for k in names:
            i = self.ctx.prompt.choose(
                "Escalating Engagement: divisions",
                f"Player {player}: which division does {k} join?",
                [(f"Division {j + 1}", j) for j in range(n)], 0)
            divs[i].append(k)
        return divs

    def _mds_charge_hook(self, ship) -> bool:
        """An Activated Blackstone at the start of its turn may begin charging
        its Super Mega-Death Shot; "Auto" is the AI's choice
        (`blackstone.ai_charge_choice`)."""
        import threading
        from .blackstone import ai_charge_choice
        best = ai_charge_choice(self.ctx.gs, ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose(
            "Super Mega-Death Shot",
            f"{ship.name}: begin charging? It neither moves nor fires for two turns, then "
            f"fires 90cm in a direction you choose then, in the third turn's shooting phase.",
            [(f"Auto ({'charge' if best else 'not yet'})", best), ("Charge", True),
             ("Not yet", False)], best)

    def _domination_placement_hook(self):
        """Domination on a table other than 180 x 120cm (owner ruling C28: the players
        choose): "edges" (the diagrams' distances from the edges), "scaled" (scaled with
        the table), or None for "Auto" (edges). Not asked when both players are AI."""
        if self.ctx.is_ai_controlled(1) and self.ctx.is_ai_controlled(2):
            return None
        ans = self.ctx.prompt.choose(
            "Domination: objective markers",
            "The table isn't 180 x 120cm. How are the diagram's objective markers placed?",
            [("Auto (keep the distances from the edges)", "auto"),
             ("Keep the diagram's distances from the table edges", "edges"),
             ("Scale the positions with the table", "scaled")], "auto")
        return None if ans == "auto" else ans

    def _mds_template_hook(self, ship, bearings):
        """Where a single Blackstone's charging template goes (owner ruling B1: where its
        player chooses): an index into `bearings` (degrees from its stem, on its base
        edge), or None for "Auto" (straight ahead)."""
        import threading
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return None
        options = [("Auto (straight ahead)", "auto")] + [
            (f"{b:g} degrees" + (" (straight ahead)" if i == 0 else ""), i)
            for i, b in enumerate(bearings)]
        ans = self.ctx.prompt.choose(
            "Super Mega-Death Shot: charging template",
            f"{ship.name}: where does the charging template sit, on its base edge? Escorts and "
            f"ordnance touching it are destroyed; capital ships may disrupt the charge.",
            options, "auto")
        return None if ans == "auto" else ans

    def _mds_combine_hook(self, group, pt, best):
        """Charged Blackstones that may combine their shot: a direction for the
        combined shot, or None to fire separately ("Auto": `blackstone.ai_combine`)."""
        import threading
        from .blackstone import DIRECTIONS
        if self.ctx.is_ai_controlled(group[0].player, group[0]) or \
                threading.current_thread() is not threading.main_thread():
            return best
        names = " + ".join(f.name for f in group)
        auto = "fire separately" if best is None else f"combined, {best:.0f} deg"
        return self.ctx.prompt.choose(
            "Super Mega-Death Shot",
            f"{names} may combine their shot ({len(group) * 90}cm, {len(group) * 8} lances, "
            f"from the template's centre). Combine, and which direction?",
            [(f"Auto ({auto})", best), ("Fire separately", None)]
            + [(f"Combined, {d} deg", float(d)) for d in DIRECTIONS], best)

    def _mds_fire_hook(self, ship) -> float:
        """The charged Blackstone fires: its direction (degrees); "Auto" is the
        AI's (`blackstone.ai_fire_direction`)."""
        import threading
        from .blackstone import ai_fire_direction, DIRECTIONS
        best = ai_fire_direction(self.ctx.gs, ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose(
            "Super Mega-Death Shot",
            f"{ship.name} fires: which direction (0 deg = right, 90 deg = up)?",
            [(f"Auto ({best:.0f} deg)", best)] + [(f"{d} deg", float(d)) for d in DIRECTIONS],
            best)

    def _mds_disrupt_hook(self, ship) -> bool:
        """A capital ship touching a charging Blackstone's template may
        disrupt the charge ("Auto": `blackstone.ai_disrupt_choice`)."""
        import threading
        from .blackstone import ai_disrupt_choice
        best = ai_disrupt_choice(self.ctx.gs, ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose(
            "Disrupt the charge",
            f"{ship.name} touches a charging Super Mega-Death Shot. Disrupt it? It takes 8 "
            f"unbraceable lance shots past its shields per fortress; each fortress takes D6 "
            f"hits, can't move or shoot next turn and must recharge.",
            [(f"Auto ({'disrupt' if best else 'leave it'})", best), ("Disrupt", True),
             ("Leave it", False)], best)

    def _overcharge_hook(self, ship) -> bool:
        """Macharia's End: at the start of a Chaos turn the Planet Killer may
        begin charging its Armageddon Gun ("Auto (best)": the AI's choice,
        `campaign_scenarios.wants_overcharge`)."""
        import threading
        from .campaign_scenarios import wants_overcharge
        best = wants_overcharge(self.ctx.gs, ship)
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return best
        return self.ctx.prompt.choose("Armageddon Overcharge",
                      f"{ship.name}: begin charging the Armageddon Gun? (3 counters, then it "
                      f"must fire 60cm ahead; while charging +2 shields, no turns, special "
                      f"orders or lances; it can't be stopped)",
                      [("Begin charging", True), ("Not yet", False)], best)

    def _assault_hook(self, ship) -> bool:
        """Planetary Assault: at the start of the attacker's shooting phase a
        ship within 30cm of the planet edge may assault instead of firing."""
        import threading
        if self.ctx.is_ai_controlled(ship.player, ship) or \
                threading.current_thread() is not threading.main_thread():
            return True
        from .planet_scenarios import assault_capacity
        return self.ctx.prompt.choose("Planetary Assault",
                      f"{ship.name}: assault the planet (+{assault_capacity(ship):g} assault "
                      f"points; no shooting, launching or teleporting this turn)?",
                      [("Assault", True), ("Fight normally", False)], True)

    def _roll_subplots(self):
        """Sub-plots (p.80): with the rule on, each player (the attacker
        first) rolls one before deployment; nominations are asked of a human
        owner (the AI nominates the dearest ship)."""
        gs = self.ctx.gs
        if not getattr(gs, "rule_subplots", False) or gs.subplots:
            return
        from .subplots import generate, apply_setup
        from .dice import DiceRoller
        first = gs.scenario_attacker if gs.scenario_mode != "standard" else 1
        for p in (first, 3 - first):
            ai = self.ctx.is_ai_controlled(p)
            dice = DiceRoller(mode="auto") if ai else self.ctx.dice
            sp = generate(gs, p, dice)
            if ai:
                chooser = None
            else:

                def chooser(cands, prompt):
                    if not cands:
                        return None
                    best = max(cands, key=lambda s: s.points_value)
                    return self.ctx.prompt.choose("Sub-plot", prompt,
                                  [(c.name, c) for c in cands], best)
            from .subplots import faction_subplots, banisher_swap_allowed
            if banisher_swap_allowed(gs, p):
                # a Banisher fleet against Chaos may exchange one sub-plot for
                # Vendetta or Desperate Mission, before any is set up
                sps = [sp] + faction_subplots(gs, p, dice)
                sps = self._banisher_swap(p, sps, ai)
                for one in sps:
                    for line in apply_setup(gs, p, one, dice, chooser):
                        self.ctx.log(f"[Sub-plot] {line}")
                continue
            for line in apply_setup(gs, p, sp, dice, chooser):
                self.ctx.log(f"[Sub-plot] {line}")
            # a faction sub-plot on top (Quest for Knowledge, Business as
            # Usual, an Inquisitor Lord's Secret Ploys)
            for extra in faction_subplots(gs, p, dice):     # and a Secret Ploys per Ordo
                for line in apply_setup(gs, p, extra, dice, chooser):
                    self.ctx.log(f"[Sub-plot] {line}")
        self.ctx.board.redraw()

    def _banisher_swap(self, p: int, sps, ai: bool):
        """The Banisher fleet's exchange of one sub-plot for Vendetta or
        Desperate Mission ("Auto": `subplots.ai_swap`)."""
        from .subplots import ai_swap, swap_choices, make
        best = ai_swap(sps)
        pick = best
        if not ai:
            opts = [(f"Auto ({'keep them' if best is None else 'swap'})", "auto"),
                    ("Keep them", None)]
            for i, one in enumerate(sps):
                for key, name, t, n in swap_choices():
                    if one.get("key") != key:
                        opts.append((f"{one['name']} -> {name}", (i, (t, n))))
            got = self.ctx.prompt.choose(
                "Banisher Fleet", f"Player {p}: against a Chaos fleet you may exchange one "
                f"sub-plot for Vendetta or Desperate Mission.", opts, "auto")
            pick = best if got == "auto" else got
        if pick is None:
            return sps
        i, (t, n) = pick
        new = make(t, n)
        for k in ("slot", "ordo"):
            if k in sps[i]:
                new[k] = sps[i][k]
        self.ctx.log(f"[Sub-plot] Banisher Fleet: {sps[i]['name']} exchanged for {new['name']}")
        return sps[:i] + [new] + sps[i + 1:]

    def _mimic_free_moves(self):
        """Dark Eldar Mimic Engines (Xenos p.4): after deployment, before
        either player's first turn, each ship (a squadron together) may make
        one basic move up to 15cm. The AI's pick (AIPlayer.mimic_free_move_pick)
        or the player's, from the options through the recorded prompt."""
        from .dark_eldar import run_free_moves
        from .ai_player import AIPlayer
        gs, tc = self.ctx.gs, self.ctx.tc

        def choose(player, ids, options):
            from . import recorder
            if self.ctx.is_ai_controlled(player):
                # recorded (To do 21): a replay reads the pick back
                pick = recorder.decide(
                    gs, player, "mimic_move", lambda: recorder._jsonable(
                        AIPlayer(player, tc, gs, self.ctx.dice, gs.difficulty_for(player))
                        .mimic_free_move_pick(ids, options)),
                    _always=True, ships=list(ids))
                return next((v for _l, v in options if recorder._jsonable(v) == pick), pick)
            best = None if recorder._DECISIONS is not None else \
                AIPlayer(player, tc, gs, self.ctx.dice,
                         gs.difficulty_for(player)).mimic_free_move_pick(ids, options)
            names = ", ".join(gs.get_ship_by_id(i).name for i in ids)
            return self.ctx.prompt.choose(
                "Mimic Engine", f"Player {player}: {names} may make a free move of up to "
                f"15cm before the first turn (no special orders).", options, best)
        n = len(gs.log)
        run_free_moves(gs, self.ctx.dice, choose)
        for line in gs.log[n:]:
            if "[Mimic Engine]" in line:
                self.ctx.log(line)
        self.ctx.board.redraw()

    writes_records = False        # the window saves a game record (GamePanel)

    def _begin_turn1(self):
        from . import game_record
        if self.writes_records and game_record.active() is None and recorder.events() is not None:
            # the game record from here (To do 17 / 21): written at game over, so a
            # game with human players replays (tools/replay_verify.py, replay_viewer.py)
            game_record.begin(self.ctx.gs, {"source": "window",
                                            "name": getattr(self.ctx.gs, "game_name", "")})
            self._own_record = True
        with recorder.flow():                 # the flow's own steps (recorder)
            return self._begin_turn1_steps()

    def _begin_turn1_steps(self):
        """Called by DeploymentPanel when all ships are placed."""
        tc = self.ctx.tc
        gs = self.ctx.gs
        # Kill the Admiral: a fleet without a flagship designates one (owner)
        from .scenarios import designate_flagships

        def _pick_flag(player, ships, best):
            if self.ctx.is_ai_controlled(player):
                return best
            return self.ctx.prompt.pick_ship(
                f"Kill the Admiral: player {player}, designate your flagship", ships, best)
        designate_flagships(gs, _pick_flag)
        self._mimic_free_moves()
        # Meteor Storm wrecks: catastrophic damage where they stand, once
        # deployment is finished (owner ruling)
        from .subplots import deployed_wrecks
        for res in deployed_wrecks(gs, self.ctx.dice):
            self.ctx.log(f"[Meteor Storm] a wreck: {res}")
        from .scenarios import first_player as _scenario_first, first_turn_chooser
        from .scenarios import roll_for_choice
        from .dice import DiceRoller
        chooser = first_turn_chooser(gs) or roll_for_choice(gs, DiceRoller(mode="auto"))
        if _scenario_first(gs):
            gs.first_player = _scenario_first(gs)
            self.ctx.log(f"First turn: player {gs.first_player} (the scenario's attacker)")
        elif chooser:
            # The scenario lets one player choose (Chance Encounter: the defender)
            from .first_turn import ai_moves_first
            best = ai_moves_first(gs, chooser)
            if self.ctx.is_ai_controlled(chooser):
                first = best
            else:
                first = self.ctx.prompt.choose("First Turn",
                               f"Player {chooser}: the scenario lets you choose. Move first "
                               f"or second?", [("Move first", True), ("Move second", False)],
                               best)
            gs.first_player = chooser if first else 3 - chooser
            self.ctx.log(f"First turn: player {chooser} chooses to move "
                         f"{'first' if first else 'second'}")
        else:
            self._first_turn_roll_off()
        tc.start_game()
        if self._aa_on():
            # Alternate activation (To do 13): the AA driver runs the rounds
            self._aa_begin()
            return
        tc.begin_phase("movement")
        with self._auto_dice_if(self._is_ai_turn()):
            self.movement._process_movement_phase_start()
        self._update_phase_display()
        self.ctx.log("=== GAME START ===")
        self.ctx.log(f"Turn 1 - {gs.player1_name}")
        self.ctx.log("Movement Phase")
        self.ctx.log(
            "Keys: M=min-move selected  Space=min-move all  "
            "BackSpace=undo all movement  Scroll=pending turn  Esc=cancel")
        self.ctx.board.canvas.focus_set()
        self.ctx.board.redraw()
        # If Player 1 (or both players) is AI, start automation immediately
        if self._is_ai_turn():
            self._schedule_ai_phase(500)

    def _resolve_end_phase_interactive(self):
        """The end phase when a human pressed End Phase (_resolve_end_phase)."""
        self._resolve_end_phase()

    def _end_choice(self, player: int, what: str, ship_id: str, auto, ask, target_id=None):
        """One end-phase decision of `player`'s (To do 18): "teleport" (a
        target id or None), "raid_brace" (bool), "repair" (the crits to
        repair). The record's when the end phase is replayed (replay.
        EndChoices), the AI's (`auto`) for an AI seat, else the human's
        (`ask`); recorded as that player's own decision (an end_choice event,
        seat True although the end phase is the game flow's)."""
        gs = self.ctx.gs
        if "end" in getattr(self, "replay_phases", ()):
            if getattr(self, "_end_replay", None) is None:
                from .replay import EndChoices
                self._end_replay = EndChoices(self.replay_events)
            answer = self._end_replay.next(gs.turn_number, what, ship_id)
        elif self.ctx.is_ai_controlled(player, gs.get_ship_by_id(ship_id) if ship_id else None):
            answer = auto()
        else:
            answer = ask()
        with recorder.seat():
            recorder.event(gs, "end_choice", _depth=0, what=what, ship=ship_id, by=player,
                           target=target_id, answer=answer)
        return answer

    def _resolve_end_phase(self):
        """The end phase (s.36's order): boarding actions and teleport attacks,
        damage control (both players, the player whose turn it is first),
        fires, blast marker removal, expired braces. The players' decisions go
        through _end_choice, so the AI, a human and a replay share one path."""
        from .end_phase import (get_repair_info, apply_repair_choices,
                                remove_blast_markers, remove_brace_orders)
        from .ai_player import AIPlayer
        gs = self.ctx.gs

        self.ctx.log("=== END PHASE ===")

        # 0a. Boarding actions (before teleport, before damage control)
        self.end_phase._resolve_boarding_actions()

        # 0b. Teleport attacks
        self.end_phase._resolve_teleport_attacks(self._end_choice)

        # 1. Damage control: "the player whose turn it is rolls for his or her
        # ships first" (s.36)
        active = gs.active_player
        from .daemonships import end_phase_skipped

        def damage_control():
            for ship in sorted(gs.get_ships(), key=lambda s: s.player != active):
                if end_phase_skipped(ship):
                    continue
                if ship.status in ("drifting_hulk", "burning_hulk"):
                    continue

                info = get_repair_info(ship, self.ctx.dice, gs)
                if info["sixes"] > 0 and info["repairable"]:
                    rep = list(info["repairable"])
                    n = min(info["sixes"], len(rep))
                    touch_msg = (f" (halved, {info['touching_blast']} blast markers)"
                                 if info.get("touching_blast", 0) > 0 else "")
                    self.ctx.log(
                        f"{ship.name}: {info['num_dice']} dice{touch_msg}, "
                        f"{info['sixes']} repair(s) available!")
                    choices = self._end_choice(
                        ship.player, "repair", ship.id,
                        lambda rep=rep, n=n: AIPlayer.auto_repair_choices(rep, n),
                        lambda ship=ship, rep=rep, n=n: self.end_phase._repair_choice_dialog(
                            ship, rep, n))
                    if choices:
                        repair_logs = apply_repair_choices(ship, list(choices), gs)
                        self.ctx.log_lines(repair_logs)
                    else:
                        self.ctx.log(f"  {ship.name}: no repairs applied")
                elif info["num_dice"] > 0:
                    self.ctx.log(f"{ship.name}: {info['num_dice']} dice, no 6s rolled")

        aa = getattr(gs, "turn_system", "igougo") == "aa"
        if aa:
            # Owner (2026-12-09): an AA round is both players' turns, so two
            # repair steps, each followed by the fires still burning (IGOUGO:
            # damage control and fires in each player's end phase). With all
            # damage in the end phase, what was held this round lands between
            # the steps: an old effect gets two repair tries, a new one one
            from .aa_turn import deferring, apply_deferred
            self.ctx.log("-- repair step 1 --")
            damage_control()
            self._resolve_unextinguished_fires()
            if deferring(gs):
                n_log = len(gs.log)
                apply_deferred(gs, self.ctx.dice)
                for line in gs.log[n_log:]:
                    self.ctx.log(line)
            self.ctx.log("-- repair step 2 --")
        damage_control()

        # 1b. Ships docked with a Tormentor all turn have reloaded (Xenos p.12)
        from .dark_eldar import dock_reloads
        from .star_forts import pier_reloads
        n_log = len(gs.log)
        for p in ((1, 2) if getattr(gs, "turn_system", "igougo") == "aa" else (active,)):
            dock_reloads(gs, p)
            pier_reloads(gs, p)               # docked at a star fort's pier
        for line in gs.log[n_log:]:
            self.ctx.log(line)

        # 2. Fires not extinguished by damage control each deal 1 damage
        self._resolve_unextinguished_fires()          # (AA: after the second step)

        # 3. Remove blast markers
        bm_logs = remove_blast_markers(gs, self.ctx.dice)
        self.ctx.log_lines(bm_logs)

        # 4. Remove expired brace orders
        brace_logs = remove_brace_orders(gs)
        self.ctx.log_lines(brace_logs)

        self.ctx.board.redraw()

    def _end_phase(self, from_ai: bool = False):
        with recorder.flow():
            return self._end_phase_steps(from_ai)

    def _end_phase_steps(self, from_ai: bool = False):
        # team play: whoever acted, every member's ships count again from here
        from .teams import set_acting
        set_acting(self.ctx.gs, 0, None)
        return self._end_phase_steps_inner(from_ai)

    def _end_phase_steps_inner(self, from_ai: bool = False):
        """Advance to the next phase.

        from_ai: the AI driver already resolved this phase, so skip the
        prompts aimed at a human player and the interactive end phase.
        """
        if self._game_over:
            return
        if self._aa_on() and self.aa is not None:
            if not from_ai:
                self._aa_end_button()
            return
        gs = self.ctx.gs
        tc = self.ctx.tc
        phase = gs.current_phase

        if phase == "movement" and not from_ai:
            unmoved = tc.get_unmoved_ships()
            from .movement import movement_budget
            unmoved_obligated = [
                s for s in unmoved
                if not s.is_destroyed
                and s.special_order != SpecialOrder.BURN_RETROS.value
                and movement_budget(s, s.special_order or "")[0] > 0   # high orbit etc.
            ]
            if unmoved_obligated:
                names = "\n  ".join(s.name for s in unmoved_obligated[:8])
                if not gs.allow_movement_pass:
                    self.ctx.prompt.notify(
                        "Ships Must Move",
                        f"These ships have not moved:\n  {names}\n\n"
                        f"All ships must move before ending the movement phase.\n"
                        f"Use Burn Retros to remain stationary.", "error")
                    return
                else:
                    override = self.ctx.prompt.yes_no(
                        "Ships Haven't Moved",
                        f"These ships haven't moved:\n  {names}\n\n"
                        f"All ships should move before ending movement.\n"
                        f"Use Burn Retros to remain stationary.\n\n"
                        f"OVERRIDE and end phase anyway?")
                    if not override:
                        return

        if phase == "ordnance":
            with self._auto_dice_if(from_ai):
                self.ordnance._resolve_ordnance_movement()

        if phase == "shooting" and not from_ai:
            unfired_warnings = []
            for s in gs.player_ships(gs.active_player):
                if s.is_destroyed or s.is_disengaged:
                    continue
                unfired = []
                for i, w in enumerate(s.weapons):
                    wtype = w.get("weapon_type", "")
                    if wtype in ("torpedo", "launch_bay"):
                        continue
                    if self.combat._weapon_disabled_by_crit(s, w):
                        continue
                    if i not in s.weapons_fired_indices:
                        unfired.append(w["name"])
                if unfired:
                    unfired_warnings.append(f"{s.name}: {', '.join(unfired)}")
            if unfired_warnings:
                msg = "\n".join(unfired_warnings[:6])
                self.ctx.prompt.notify("Unfired Weapons",
                    f"These weapons haven't fired:\n{msg}\n\nEnd shooting phase anyway?", "warning")

        if phase == "end" and not from_ai:
            self._resolve_end_phase_interactive()

        tc.end_phase()
        tc.advance_phase()

        # LAN multiplayer: sync state to peer after each phase
        self._network_sync_phase()

        # Check for game-over conditions at the start of each new turn
        if gs.current_phase == "movement" and gs.turn_number > 1:
            if self._check_game_over():
                self._update_phase_display()
                self.ctx.board.redraw()
                return

        if gs.current_phase == "movement":
            with self._auto_dice_if(self._is_ai_turn()):
                self.movement._process_movement_phase_start()
            self._check_artefact_pickup()
            self.ctx.log(
                "Keys: M=min-move selected  Space=min-move all  "
                "BackSpace=undo all  Scroll=pending turn  Esc=cancel")
            self.ctx.board.canvas.focus_set()

        if gs.current_phase == "ordnance":
            for i, o_dict in enumerate(gs.ordnance):
                if o_dict.get("moved_this_phase"):
                    gs.ordnance[i] = {**o_dict, "moved_this_phase": False}

        # Check scenario conditions after shooting and ordnance resolve too
        if phase in ("shooting", "ordnance", "end") and self._check_scenario_end():
            self._update_phase_display()
            self.ctx.board.redraw()
            return

        self._update_phase_display()
        self.ctx.log(f"--- {gs.current_phase.upper()} PHASE ---")
        self.ctx.board.redraw()

        if self._is_ai_turn():
            self._schedule_ai_phase(400)

    # ── AI phase automation ───────────────────────────────────────────────────

    # Fast mode (the headless runner, tools/headless_runner.py; or BFG_FAST=1):
    # no pacing pauses between AI phases, the AI's worker polled every 1ms
    FAST = bool(os.environ.get("BFG_FAST"))

    def _pace(self, ms: int) -> int:
        return 1 if self.FAST else ms

    def _schedule_ai_phase(self, delay_ms: int):
        epoch = self._ai_epoch
        self.root.after(self._pace(delay_ms), lambda: self._run_ai_phase(epoch))

    def _ai_callback_stale(self, epoch: int) -> bool:
        """True if a load or game over happened since this AI callback was queued."""
        return epoch != self._ai_epoch or self._game_over

    def _run_ai_phase(self, epoch: int):
        import threading
        from .ai_player import AIPlayer
        if self._ai_callback_stale(epoch) or self._ai_thinking or not self._is_ai_turn():
            return
        gs = self.ctx.gs
        tc = self.ctx.tc
        dice = self.ctx.dice
        phase = gs.current_phase
        replaying = phase in getattr(self, "replay_phases", ())

        # In spectator mode both players are AI; use active_player as the controller
        ai_player_num = gs.active_player if gs.ai_spectator or replaying else gs.ai_player
        from .teams import is_team_game, is_mixed, set_acting, ai_seats, seat_difficulty
        if is_team_game(gs):
            ai_player_num = gs.active_player
            if is_mixed(gs, ai_player_num):
                # the AI plays only its own members' ships (To do 22)
                set_acting(gs, ai_player_num, ai_seats(gs, ai_player_num))

        # DiceRoller reads its own mode; gs.dice_mode is just the saved setting
        old_modes = (gs.dice_mode, dice.mode)
        gs.dice_mode = dice.mode = "auto"

        def restore_dice():
            gs.dice_mode, dice.mode = old_modes

        difficulty = gs.difficulty_for(ai_player_num)
        if is_team_game(gs) and ai_seats(gs, ai_player_num):
            # the team's AI members (first AI member's level; per-member levels
            # within one team: not yet)
            difficulty = seat_difficulty(gs, ai_player_num, ai_seats(gs, ai_player_num)[0])
        from .lookahead_ai import DEPTH_FOR
        # A replay (replay.py): this phase's actions come from the record
        if replaying:
            from .replay import ReplaySeat
            ai = ReplaySeat(self, ai_player_num, self.replay_events)
        else:
            if DEPTH_FOR.get(difficulty, 0) > 0:                   # the lookahead search
                from .lookahead_ai import LookaheadAI
                ai = LookaheadAI(ai_player_num, tc, gs, dice, difficulty)
            else:
                ai = AIPlayer(ai_player_num, tc, gs, dice, difficulty)
            # Targets decide on Brace for Impact before the AI's attacks are rolled
            ai.brace_fn = (lambda att, tgt, exp, grp: self.combat._brace_before_attack(
                att.id, att.name, tgt, exp, None, grp, att))
            # Ordnance a ship moves into attacks it as it moves (s.15), with the
            # window's resolver; the worker-thread search hands it to the main thread
            ai.contacts_fn = self.ordnance._resolve_moving_ship_contacts

        # Hard / expert movement is slow (the lookahead search); run off-thread
        # so the UI stays live. The worker never touches Tk: the main thread polls.
        if DEPTH_FOR.get(difficulty, 0) > 0 and phase == "movement" and not replaying:
            outcome = {}
            import queue
            calls = queue.Queue()

            def _on_main(fn):
                """Run fn on the Tk main thread (_poll) and wait for it: the
                contact resolver may draw, log and ask a human to brace."""
                done = threading.Event()
                box = {}

                def run():
                    try:
                        fn()
                    except Exception as exc:          # noqa: BLE001 (re-raised on the worker)
                        box["error"] = exc
                    done.set()
                calls.put(run)
                done.wait()
                if "error" in box:
                    raise box["error"]
            resolver = ai.contacts_fn
            ai.contacts_fn = lambda: _on_main(resolver)

            def _do_movement():
                try:
                    ai.run_movement_phase()
                except Exception as exc:
                    outcome["error"] = exc

            def _poll():
                while not calls.empty():
                    calls.get_nowait()()
                if worker.is_alive():
                    self.root.after(self._pace(100), _poll)
                    return
                if "error" not in outcome:
                    # Main thread: ordnance the AI's ships ran into attacks them
                    with recorder.flow():
                        self.ordnance._resolve_moving_ship_contacts()
                restore_dice()
                self._ai_thinking = False
                if "error" in outcome:
                    self._report_ai_error(phase, outcome["error"])
                self.ctx.board.redraw()
                self.ctx.log("[AI] movement phase complete")
                self._update_phase_display()
                self._finish_ai_phase(phase, epoch)

            self._ai_thinking = True
            self._update_phase_display()
            worker = threading.Thread(target=_do_movement, daemon=True)
            worker.start()
            self.root.after(self._pace(100), _poll)
            return

        try:
            if phase == "movement":
                ai.run_movement_phase()
                # Ordnance the AI's ships ran into attacks them (s.15)
                with recorder.flow():
                    self.ordnance._resolve_moving_ship_contacts()
            elif phase == "shooting":
                ai.run_shooting_phase()
            elif phase == "ordnance":
                ai.run_ordnance_phase()
            elif phase == "end":
                with recorder.flow():
                    self._resolve_end_phase_auto(ai)
        except Exception as exc:
            self._report_ai_error(phase, exc)
        finally:
            restore_dice()

        self.ctx.board.redraw()
        self.ctx.log(f"[AI] {phase} phase complete")
        self._finish_ai_phase(phase, epoch)

    def _finish_ai_phase(self, phase: str, epoch: int):
        from .teams import is_mixed, set_acting, human_seats
        gs = self.ctx.gs
        if (not self._aa_on() and is_mixed(gs, gs.active_player) and phase != "end"):
            # a mixed team (To do 22): the AI members are done; the human
            # members now act with their own ships and end the phase themselves
            self.__dict__.setdefault("_team_ai_done", set()).add(self._team_ai_key())
            set_acting(gs, gs.active_player, human_seats(gs, gs.active_player))
            self.ctx.log("[Team] the AI members are done: the human members' ships now")
            self._update_phase_display()
            return

        def advance():
            if not self._ai_callback_stale(epoch):
                self._end_phase(from_ai=True)
        self.root.after(self._pace(300), advance)

    def _team_ai_key(self):
        gs = self.ctx.gs
        return (gs.turn_number, gs.current_phase, gs.active_player)

    def _report_ai_error(self, phase: str, exc: Exception):
        """An AI failure ends the AI's phase instead of freezing the game (a
        verified replay stops there instead: the error is the divergence)."""
        if getattr(self, "replay_phases", ()) and getattr(self, "replay_strict", False):
            raise exc
        import traceback
        traceback.print_exception(type(exc), exc, exc.__traceback__)
        self.ctx.log(f"[AI] Error during {phase} phase: {exc!r} — ending the AI's phase")
        self.ctx.prompt.notify(
            "AI Error",
            f"The AI hit an error during the {phase} phase and will end its phase "
            f"early so the game can continue.\n\n{exc!r}", "error")

    def _resolve_end_phase_auto(self, ai):
        """The end phase run by the game for an AI turn (_resolve_end_phase)."""
        self._resolve_end_phase()

    def _resolve_unextinguished_fires(self):
        """After damage control: each fire still burning deals 1 damage."""
        from .end_phase import resolve_fire_damage
        from .daemonships import end_phase_skipped
        for ship in self.ctx.gs.get_ships():
            if end_phase_skipped(ship):
                continue
            if ship.status in ("drifting_hulk", "burning_hulk"):
                continue
            self.ctx.log_lines(resolve_fire_damage(ship, self.ctx.dice, self.ctx.gs))
            if ship.hits_remaining <= 0:
                self.ctx.check_destruction(ship)

    def _check_game_over(self) -> bool:
        from .scenario import check_game_over
        return self._declare_game_over(check_game_over(self.ctx.gs))

    def _check_scenario_end(self) -> bool:
        from .scenario import check_scenario_end
        return self._declare_game_over(check_scenario_end(self.ctx.gs))

    def _declare_game_over(self, result) -> bool:
        if not result:
            return False
        from .aa_turn import deferring, apply_deferred
        from .scenario import check_game_over
        if deferring(self.ctx.gs):          # AA, all damage in the end phase: held damage lands
            apply_deferred(self.ctx.gs, self.ctx.dice)
            result = check_game_over(self.ctx.gs) or result
        # Rolls the scenario makes when the game ends (Warp Storm's warp tests)
        from .scenarios import end_of_game, winner_at_end
        from .scenario import vp_winner
        from .dice import DiceRoller
        dice = DiceRoller(mode="auto") if all(self.ctx.is_ai_controlled(p) for p in (1, 2)) \
            else self.ctx.dice
        if end_of_game(self.ctx.gs, dice) and result.get("reason") != "objective_points":
            result = {**result, "winner": winner_at_end(self.ctx.gs, vp_winner)}
        self._game_over = True
        self.ctx.log("=== GAME OVER ===")
        self._write_record(result)
        self._show_game_over_dialog(
            result["winner"], reason=result["reason"], detail=result["detail"])
        return True

    def _write_record(self, result) -> None:
        """The window's game record (saves/records/<game>_<seed>.json)."""
        from . import game_record
        rec = game_record.active()
        if not getattr(self, "_own_record", False) or rec is None:
            return
        import json
        import os
        gs = self.ctx.gs
        try:
            d = os.path.join("saves", "records")
            os.makedirs(d, exist_ok=True)
            path = os.path.join(d, f"{gs.game_name or 'game'}_{gs.game_seed}.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(rec.finish(gs, result), fh)
            self.ctx.log(f"Game record saved: {path}")
        except OSError as exc:                  # a record never stops the game
            self.ctx.log(f"Game record not saved: {exc}")
        game_record.end()
        self._own_record = False

    def _check_artefact_pickup(self):
        """After movement: check if any ship moved onto the uncarried artefact token."""
        from .scenario import check_artefact_pickup
        ship = check_artefact_pickup(self.ctx.gs)
        if ship:
            self.ctx.board.redraw()
            self.ctx.prompt.notify("Artefact Seized",
                f"{ship.name} has picked up the artefact!\n"
                f"Escape the board edge or warp out to win.")
