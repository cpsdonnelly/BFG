"""BFG:XR Turn Controller - Game loop, snapshots, action recording"""
import json
import os
import copy
import time
import zipfile
from typing import List, Dict, Optional
from .game_state import GameState
from .models import commander_dead, Ship, SpecialOrder
from .dice import DiceRoller
from . import recorder as _rec


class ActionRecord:
    """A single recorded game action for replay."""
    def __init__(self, turn: int, phase: str, player: int,
                 action_type: str, ship_id: str = "",
                 details: Dict = None, result: Dict = None,
                 description: str = ""):
        self.turn = turn
        self.phase = phase
        self.player = player
        self.action_type = action_type
        self.ship_id = ship_id
        self.details = details or {}
        self.result = result or {}
        self.description = description
        self.timestamp = time.time()

    def to_dict(self):
        return {
            "turn": self.turn,
            "phase": self.phase,
            "player": self.player,
            "action_type": self.action_type,
            "ship_id": self.ship_id,
            "details": self.details,
            "result": self.result,
            "description": self.description,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, d):
        ar = cls(d["turn"], d["phase"], d["player"],
                 d["action_type"], d.get("ship_id", ""),
                 d.get("details"), d.get("result"),
                 d.get("description", ""))
        ar.timestamp = d.get("timestamp", 0)
        return ar



def _cannot_attack(gs, ship) -> bool:
    from .scenarios import cannot_attack
    return cannot_attack(gs, ship)


def _standby(gs, ship) -> bool:
    from .scenarios import on_standby
    return on_standby(gs, ship)


class TurnController:
    """
    Manages game flow: phases, turn order, snapshots, and action recording.
    """

    PHASES = ["movement", "shooting", "ordnance", "end"]

    def __init__(self, game_state: GameState, dice: DiceRoller,
                 save_dir: str = None):
        self.gs = game_state
        self.dice = dice
        from .optional_rules import set_blast_rules, set_ship_source
        set_blast_rules(getattr(game_state, "blast_marker_rules", "standard"))
        from .eldar import set_sunward_edge
        set_sunward_edge(getattr(game_state, "sunward_edge", "north"))
        from .optional_rules import set_suppression_rules
        set_suppression_rules(getattr(game_state, "rule_turret_suppression_remastered", False))
        from .optional_rules import set_sunward
        set_sunward(getattr(game_state, "rule_fighting_sunward", False),
                    getattr(game_state, "sunward_edge", "north"))
        set_ship_source(game_state.get_ships)
        from .optional_rules import set_phenomena_source
        set_phenomena_source(game_state.get_phenomena)
        _rec.set_current_gs(game_state)          # the game the decision events belong to
        self.save_dir = save_dir or os.path.join("saves", game_state.game_name)
        self.snapshots_dir = os.path.join(self.save_dir, "snapshots")
        os.makedirs(self.snapshots_dir, exist_ok=True)

        # Action recording
        self.actions: List[ActionRecord] = []

        # Phase tracking
        self.command_check_failed = False  # tracks if any check failed this turn
        self.ships_moved: List[str] = []   # ship IDs moved this movement phase
        self.ships_fired: List[str] = []   # ship IDs that fired this shooting phase

        # Undo support: snapshot of state at phase start
        self._phase_start_snapshot: Optional[Dict] = None

    # --- Snapshot System ---

    def save_snapshot(self, label: str):
        """Save current game state as a named snapshot."""
        path = os.path.join(self.snapshots_dir, f"{label}.json")
        # Deep copy the entire state as a dict
        from .dice import current_source
        rec = current_source().record
        evs = _rec.events()
        snapshot = {
            "label": label,
            "turn": self.gs.turn_number,
            "phase": self.gs.current_phase,
            "active_player": self.gs.active_player,
            "ships": copy.deepcopy(self.gs.ships),
            "ordnance": copy.deepcopy(self.gs.ordnance),
            "blast_markers": copy.deepcopy(self.gs.blast_markers),
            "phenomena": copy.deepcopy(self.gs.phenomena),
            # Complete state (To do 17): every GameState field, and where the
            # dice and event records stood, so a replay can start here
            "state": self.gs.to_snapshot(),
            "roll": len(rec) if rec is not None else None,
            "event": len(evs) if evs is not None else None,
            "timestamp": time.time(),
        }
        with open(path, "w") as f:
            json.dump(snapshot, f, indent=2)
        return path

    def load_snapshot(self, label: str) -> bool:
        """Load a snapshot, restoring game state."""
        path = os.path.join(self.snapshots_dir, f"{label}.json")
        if not os.path.exists(path):
            return False
        with open(path) as f:
            snapshot = json.load(f)
        if "state" in snapshot:                 # a complete snapshot (To do 17)
            self.gs.restore_snapshot(snapshot["state"])
            return True
        self.gs.ships = snapshot["ships"]
        self.gs.ordnance = snapshot["ordnance"]
        self.gs.blast_markers = snapshot["blast_markers"]
        self.gs.phenomena = snapshot.get("phenomena", [])
        self.gs.turn_number = snapshot["turn"]
        self.gs.current_phase = snapshot["phase"]
        self.gs.active_player = snapshot["active_player"]
        self.gs.clear_transient()
        return True

    def list_snapshots(self) -> List[str]:
        """List all snapshot labels in chronological order."""
        if not os.path.exists(self.snapshots_dir):
            return []
        files = sorted(os.listdir(self.snapshots_dir))
        return [f.replace(".json", "") for f in files if f.endswith(".json")]

    def _save_phase_start(self):
        """Save internal snapshot for undo within current phase."""
        self._phase_start_snapshot = {
            "ships": copy.deepcopy(self.gs.ships),
            "ordnance": copy.deepcopy(self.gs.ordnance),
            "blast_markers": copy.deepcopy(self.gs.blast_markers),
            "rng_counter": self.gs.rng_counter,
        }

    def reset_after_load(self):
        """Clear per-phase tracking after the game state was replaced by a load,
        and re-anchor undo so it can't roll back into the pre-load game."""
        self.ships_moved.clear()
        self.ships_fired.clear()
        self.command_check_failed = False
        self._save_phase_start()

    def undo_to_phase_start(self) -> bool:
        """Undo all changes in current phase, restoring to phase start."""
        if self._phase_start_snapshot is None:
            return False
        self.gs.ships = self._phase_start_snapshot["ships"]
        self.gs.ordnance = self._phase_start_snapshot["ordnance"]
        self.gs.blast_markers = self._phase_start_snapshot["blast_markers"]
        self.gs.rng_counter = self._phase_start_snapshot["rng_counter"]
        self.gs.clear_transient()
        self.ships_moved.clear()
        self.ships_fired.clear()
        self.command_check_failed = False
        return True

    def undo_ship_movement(self, ship_id: str) -> bool:
        """Undo a single ship's movement (revert to phase start position)."""
        if self._phase_start_snapshot is None:
            return False
        # Find the ship in the phase start snapshot
        for old_ship_data in self._phase_start_snapshot["ships"]:
            if old_ship_data["id"] == ship_id:
                # Replace in current state
                for i, s in enumerate(self.gs.ships):
                    if s["id"] == ship_id:
                        # Restore position and heading only
                        self.gs.ships[i]["x"] = old_ship_data["x"]
                        self.gs.ships[i]["y"] = old_ship_data["y"]
                        self.gs.ships[i]["heading"] = old_ship_data["heading"]
                        self.gs.ships[i]["special_order"] = old_ship_data["special_order"]
                        self.gs.ships[i]["moved_this_turn"] = False
                        self.gs.__dict__.pop("_stamp_memo", None)   # changed in place
                        self.gs.ships[i]["distance_moved_this_turn"] = 0.0
                        self.gs.ships[i]["turns_used_this_turn"] = 0
                        self.gs.ships[i]["net_rotation_this_turn"] = 0.0
                        self.gs.ships[i]["crossed_blast_this_turn"] = False
                        self.gs.ships[i]["distance_since_last_turn"] = 0.0
                        # Demiurg absorber fields: blast markers collected on the
                        # undone move go back on the table
                        back = self.gs.__dict__.get("_bm_collected", {}).pop(
                            (self.gs.turn_number, ship_id), [])
                        if back:
                            have = {b["id"] for b in self.gs.blast_markers}
                            self.gs.blast_markers += [b for b in back if b["id"] not in have]
                            self.gs.ships[i]["collected_blast_markers"] = old_ship_data.get(
                                "collected_blast_markers", 0)
                        if ship_id in self.ships_moved:
                            self.ships_moved.remove(ship_id)
                        return True
        return False

    # --- Action Recording ---

    def record_action(self, action_type: str, ship_id: str = "",
                      details: Dict = None, result: Dict = None,
                      description: str = ""):
        """Record a game action."""
        action = ActionRecord(
            turn=self.gs.turn_number,
            phase=self.gs.current_phase,
            player=self.gs.active_player,
            action_type=action_type,
            ship_id=ship_id,
            details=details,
            result=result,
            description=description,
        )
        self.actions.append(action)
        if description:
            self.gs.add_log(description)

    def save_actions_log(self):
        """Save all actions to disk."""
        path = os.path.join(self.save_dir, "actions_log.json")
        with open(path, "w") as f:
            json.dump([a.to_dict() for a in self.actions], f, indent=2)

    def load_actions_log(self) -> bool:
        """Load actions from disk."""
        path = os.path.join(self.save_dir, "actions_log.json")
        if not os.path.exists(path):
            return False
        with open(path) as f:
            data = json.load(f)
        self.actions = [ActionRecord.from_dict(d) for d in data]
        return True

    # --- Turn Flow ---

    def start_game(self):
        """Initialize the game, save first snapshot."""
        self.gs.turn_number = 1
        self.gs.current_phase = "movement"
        # s.2: the roll-off winner's choice (GamePanel._first_turn_roll_off)
        self.gs.active_player = getattr(self.gs, "first_player", 1) or 1
        from .eldar import dying_race_start
        dying_race_start(self.gs)                 # Eldar optional rule: +2 hits
        from .star_forts import expand as _star_forts_expand
        _star_forts_expand(self.gs)               # star forts: quadrants and basilica
        self.save_snapshot("t1_start")
        self.record_action("game_start", description="Game begins")

    def _necron_awakening(self, player: int) -> None:
        """Each Necron capital ship conserving power whose Ld, with the modifiers
        of its command checks (Enemy Contacts), meets the alert level's
        threshold awakens for the rest of the game (Xenos p.39)."""
        from .necrons import AWAKEN_LD, raise_alert
        mine = [s for s in self.gs.get_ships() if s.player == player
                and "necron" in s.special_rules and s.ship_type != "escort"
                and not s.is_destroyed and not s.is_disengaged]
        if not mine:
            return
        level = raise_alert(self.gs, player)
        need = AWAKEN_LD[level]
        contacts = any(e.player != player and e.special_order not in ("none", "")
                       and not e.is_destroyed for e in self.gs.get_ships())
        for s in mine:
            if "necron_awake" in s.special_rules:
                continue
            if s.leadership + (1 if contacts else 0) >= need:
                s.special_rules = list(s.special_rules) + ["necron_awake"]
                self.gs.update_ship(s)
                self.gs.add_log(f"{s.name} awakens (alert level {level}: Ld {need}+)")

    def begin_phase(self, phase: str):
        """Start a new phase."""
        self.gs.current_phase = phase
        self._save_phase_start()
        # A ship's turrets defend against attack craft or against torpedoes and
        # mines "in the same phase" (s.28): the split lasts one phase, every ship
        for i in range(len(self.gs.ships)):
            self.gs.ships[i]["turrets_used_vs"] = ""
        from .blackstone import sweep as _mds_sweep
        _mds_sweep(self.gs)                  # a charging Blackstone's template

        if phase == "movement":
            self.ships_moved.clear()
            self.command_check_failed = False
            # Remove previous special orders (except Brace)
            self._clear_previous_orders()
            # Abaddon's Supreme Leadership: one re-roll a turn, never saved
            for sd in self.gs.ships:
                if sd["player"] == self.gs.active_player and "abaddon" in sd.get(
                        "special_rules", []) and sd.get("status") == "active":
                    sd["rerolls_remaining"] = 1
            # Necron Deadly Awakening (Xenos p.39): at the start of each Necron turn
            self._necron_awakening(self.gs.active_player)
            # Ork kustom force fields: +D3 shields, rolled each game turn
            if self.gs.active_player == (getattr(self.gs, "first_player", 0) or 1):
                from .orks import roll_force_fields
                roll_force_fields(self.gs, self.dice)
            # Tyranids (Xenos p.104): synaptic control, then Instinctive Behaviour,
            # before moving (GameState.synapse_hook(creature, candidates) asks a
            # human which unit to control next; the AI / no hook use the default)
            from .tyranids import start_turn as _tyranid_start
            _tyranid_start(self.gs, self, self.dice, self.gs.active_player,
                           getattr(self.gs, "synapse_hook", None))
            # Dark Eldar Impalers left on the table at the start of the owner's
            # turn are removed (lack of fuel, Xenos p.5)
            from .dark_eldar import remove_spent_impalers, dock_step
            remove_spent_impalers(self.gs, self.gs.active_player)
            # Tormentor docking tests (Xenos p.12), before moving
            dock_step(self.gs, self.dice, self.gs.active_player,
                      getattr(self.gs, "dock_hook", None))
            # Booklet scenarios' start-of-turn effects (The Raiders' alert)
            from .scenarios import turn_start as _scenario_turn_start
            _scenario_turn_start(self.gs, self.dice)
            # s.40: solar flares and radiation bursts at the start of each turn
            from .celestial import start_of_turn as _celestial_start
            _celestial_start(self.gs, self.dice)
            from .eldar import dying_race_turn_start
            dying_race_turn_start(self.gs, self.gs.active_player)
            from .space_hulks import movement_start as _hulk_movement_start
            _hulk_movement_start(self.gs, self.gs.active_player)
            from .blackstone import turn_start as _mds_turn_start
            _mds_turn_start(self.gs, self.gs.active_player, self.dice)
            from .star_forts import rotate as _star_fort_rotate
            _star_fort_rotate(self.gs, self.gs.active_player)
            from .star_forts import orbit_lost as _orbit_lost
            _orbit_lost(self.gs, self.gs.active_player, self.dice)
            from .disengage import refresh_must_flee
            refresh_must_flee(self.gs, self.gs.active_player)
            for s in self.gs.get_ships():
                if (s.player == self.gs.active_player and s.must_flee
                        and not s.is_destroyed and not s.is_disengaged):
                    self.gs.add_log(f"{s.name} must move as fast as possible towards the "
                                    f"nearest table edge (failed a forced disengage test)")

        elif phase == "shooting":
            self.ships_fired.clear()
            # Planetary Assault: ships may assault the planet instead of firing
            from .planet_scenarios import shooting_start as _assault_start
            _assault_start(self.gs, self.gs.active_player,
                           getattr(self.gs, "assault_hook", None))
            # Macharia's End: a fully charged Armageddon Gun must fire
            from .campaign_scenarios import shooting_start as _overcharge_start
            _overcharge_start(self.gs, self.gs.active_player)
            # an Activated Blackstone's charged Super Mega-Death Shot
            from .blackstone import shooting_start as _mds_shooting
            _mds_shooting(self.gs, self.gs.active_player, self.dice)
            from .chaos_boons import shooting_start as _beasts
            _beasts(self.gs, self.gs.active_player, self.dice)     # Warp Beasts
            from .abaddon import shooting_start as _wrath
            _wrath(self.gs, self.gs.active_player, self.dice)      # Abaddon's wrath
            from .refits import jink_start, evasive_start
            jink_start(self.gs, self.dice, self.gs.active_player)  # Jink Engines
            evasive_start(self.gs, self.dice, self.gs.active_player)   # Evasive Jets
            # Craftworld Assault: the fortresses and the Spear of Light
            from .craftworld import shooting_start as _cw_shooting
            from .scenarios import _dice_for
            _cw_shooting(self.gs, self.gs.active_player,
                         _dice_for(self.gs, self.gs.active_player, self.dice))

        label = f"t{self.gs.turn_number}_{phase}"
        self.save_snapshot(label)
        self.record_action("phase_start",
                          description=f"=== {phase.upper()} PHASE ===")

    def end_phase(self):
        """End current phase and advance to next."""
        from .game_record import mark as _record_mark      # To do 21: a check point
        _record_mark(self.gs, "end_phase")
        current = self.gs.current_phase
        if current == "movement":
            # Remember how far each of the moving player's ships went: a ship
            # that moved under 5cm counts as Defenses when shot at
            for s_dict in self.gs.ships:
                if s_dict["player"] == self.gs.active_player:
                    s_dict["last_move_cm"] = s_dict.get("distance_moved_this_turn", 0.0)
            # Escort squadrons that lost a ship off the table keep trying to leave
            from .disengage import forced_disengage_tests
            forced_disengage_tests(self.gs, self.dice, self.gs.active_player)
            from .daemonships import movement_end as _ds_movement_end
            _ds_movement_end(self.gs, self.gs.active_player, self.dice,
                             checks_blocked=self.command_check_failed)
            from .refits import anchor_end
            anchor_end(self.gs, self.gs.active_player)     # Gravity Anchor (Xenos refit)
            from .space_hulks import set_orbits
            set_orbits(self.gs, self.gs.active_player)     # stationary orbits round hulks
            # Navigate the Storm: materialising ships return to normal
            from .navigate_storm import end_of_movement as _storm_moved
            _storm_moved(self.gs, self.gs.active_player, self.dice)
            # Convoy (narrative): contact markers the defender came near
            from .convoy_narrative import end_of_defender_movement as _cn_moved
            _cn_moved(self.gs, self.gs.active_player, self.dice)
            # Dark Eldar Webway Portal reserves, after the fleet moves (Xenos p.12)
            from .dark_eldar import webway_arrivals
            webway_arrivals(self.gs, self.dice, self.gs.active_player,
                            getattr(self.gs, "webway_hook", None))
        if current == "end":
            # Booklet scenarios scoring at the end of a player's turn (Domination)
            from .scenarios import score_end_of_turn
            score_end_of_turn(self.gs, self.gs.active_player)
            # The Gauntlet's Running Battle: everything moves back 20cm
            from .convoy_narrative import running_end_of_turn
            running_end_of_turn(self.gs, self.gs.active_player, self.dice)
            # Escalating Engagement: the player places its next contact marker
            from .scenarios import _dice_for
            from .escalating import end_of_turn as _ee_end
            _ee_end(self.gs, self.gs.active_player,
                    _dice_for(self.gs, self.gs.active_player, self.dice))
            # Navigate the Storm: ships lost in the warp try to come back, and
            # a returned ship's halved armament ends with the turn
            from .navigate_storm import end_phase as _storm_end, clear_half_armament
            _storm_end(self.gs, self.gs.active_player,
                       _dice_for(self.gs, self.gs.active_player, self.dice))
            clear_half_armament(self.gs, self.gs.active_player)
            # Mark of Chaos Undivided lasts until the end of the turn
            from .chaos_undivided import end_turn as _undivided_end
            _undivided_end(self.gs, self.gs.active_player)
            from .celestial import end_of_turn as _celestial_end
            _celestial_end(self.gs, self.gs.active_player)
            from .necrons import end_of_turn_nightmare
            end_of_turn_nightmare(self.gs, self.gs.active_player)
            from .eldar import end_of_turn_ghosts
            end_of_turn_ghosts(self.gs, self.gs.active_player)
            # Craftworld Assault: damage to the fortresses / the Spear; undocking
            from .craftworld import end_phase as _cw_end
            _cw_end(self.gs, self.gs.active_player,
                    _dice_for(self.gs, self.gs.active_player, self.dice))
        if current == "ordnance":
            # Torpedo bomber salvos have limited fuel (s.21)
            from .ordnance import remove_spent_salvos
            remove_spent_salvos(self.gs)
        label = f"t{self.gs.turn_number}_{current}_end"
        self.save_snapshot(label)
        self.save_actions_log()
        self.gs.save(self.save_dir)

    def advance_phase(self):
        """Move to the next phase, or next turn if at end phase."""
        current = self.gs.current_phase
        idx = self.PHASES.index(current) if current in self.PHASES else -1

        if idx < len(self.PHASES) - 1:
            # Next phase
            next_phase = self.PHASES[idx + 1]
            self.begin_phase(next_phase)
        else:
            # End of turn, advance to next turn
            self._advance_turn()

    def _advance_turn(self):
        """Move to the next turn."""
        self.gs.turn_number += 1
        # Swap active player
        self.gs.active_player = 2 if self.gs.active_player == 1 else 1

        label = f"t{self.gs.turn_number}_start"
        self.save_snapshot(label)
        self.record_action("turn_start",
                          description=f"=== TURN {self.gs.turn_number} "
                          f"({self._player_name()}) ===")
        self.begin_phase("movement")

    def _clear_previous_orders(self):
        """Remove special orders from start of movement phase (except Brace)."""
        for i, s_dict in enumerate(self.gs.ships):
            if s_dict["player"] == self.gs.active_player:
                if s_dict.get("special_order") != SpecialOrder.BRACE_FOR_IMPACT.value:
                    self.gs.ships[i]["special_order"] = SpecialOrder.NONE.value
                # The order a braced ship was on before bracing (e.g. All Ahead
                # Full) only affected the move it had already made (s.7)
                self.gs.ships[i]["previous_order"] = SpecialOrder.NONE.value
                # Reset per-turn flags
                self.gs.ships[i]["moved_this_turn"] = False
                # (the movement panel resets these too; alternate activation
                # has no panel phase start, and Planet Strike's bombardment
                # reads them at the end of the turn)
                self.gs.ships[i]["distance_moved_this_turn"] = 0.0
                self.gs.ships[i]["turns_used_this_turn"] = 0
                self.gs.ships[i]["net_rotation_this_turn"] = 0.0
                self.gs.ships[i]["distance_since_last_turn"] = 0.0
                self.gs.ships[i]["collected_blast_markers"] = 0   # unused markers are lost
                self.gs.ships[i]["has_fired"] = False
                self.gs.ships[i]["disengage_failed_this_turn"] = False
                self.gs.ships[i]["weapons_fired_indices"] = []
                self.gs.ships[i]["weapons_remaining"] = {}
                self.gs.ships[i]["weapon_pool_mode"] = {}
                self.gs.ships[i]["turrets_used_vs"] = ""
                self.gs.ships[i]["brace_failed_vs"] = []
                self.gs.ships[i]["target_priority_turn"] = -1
                self.gs.ships[i]["machine_spirit_used_vs"] = []
                # Clear per-turn boarding flags (grapple state persists across turns)
                self.gs.ships[i]["has_boarded"] = False
                self.gs.ships[i]["aa_locked"] = False
                if not self.gs.ships[i].get("is_grappled", False):
                    self.gs.ships[i]["boarding_target_id"] = None

    def _player_name(self) -> str:
        if self.gs.active_player == 1:
            return self.gs.player1_name
        return self.gs.player2_name

    # --- Movement Phase Helpers ---

    def checks_blocked(self, ships) -> bool:
        """A command check failed earlier this turn (s.2) stops these ships
        trying one, unless one of them is led by an Eldar Gryphon Knight (MMS
        p.13: "may attempt a command check even if one has been failed")."""
        if not self.command_check_failed:
            return False
        ships = ships if isinstance(ships, (list, tuple)) else [ships]
        if any("gryphon_knight" in (s.special_rules or []) for s in ships):
            return False
        # Ork Mob Rule: "may be attempted even if another ship or squadron in
        # the fleet has failed a command check on the same turn"
        from .ork_clans import mob_ld
        sq = ships[0].squadron_id if ships and ships[0].squadron_id else None
        if sq:
            mates = [s for s in self.gs.get_ships() if s.squadron_id == sq
                     and s.player == ships[0].player]
            if mob_ld(self.gs, mates) is not None:
                return False
        return True

    def can_issue_special_order(self, ship: Ship) -> bool:
        """Check if this ship can attempt a special order."""
        if self.checks_blocked(ship):
            return False  # a check already failed this turn
        if ship.player != self.gs.active_player:
            return False
        if ship.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
            return False  # Brace persists, can't override with another order
        from .scenarios import orders_forbidden
        if orders_forbidden(self.gs, ship):
            return False
        return True

    @_rec.logged("order", lambda r, A: (A["self"].gs, dict(
        ships=[A["ship"].id], order=A["order"], passed=r.get("success"))))
    def issue_special_order(self, ship: Ship, order: str) -> Dict:
        """
        Attempt to issue a special order to a ship.
        Returns dict with success status and details.
        """
        from .movement import do_command_check

        result = {"success": False, "order": order, "roll": 0, "needed": 0}

        from .scenarios import orders_forbidden
        why = orders_forbidden(self.gs, ship)
        if why:
            result["error"] = why
            return result
        if "immobile" in ship.special_rules and order in (
                SpecialOrder.ALL_AHEAD_FULL.value, SpecialOrder.BURN_RETROS.value,
                SpecialOrder.COME_TO_NEW_HEADING.value):
            result["error"] = ("Defences can't use All Ahead Full, Burn Retros or Come to "
                               "New Heading (Support Assets)")
            return result

        if (order == SpecialOrder.ALL_AHEAD_FULL.value and any(
                c.get("crit_type") == "inertialess_drive" for c in ship.critical_damage)):
            result["error"] = "Inertialess Drive Damaged: no All Ahead Full until repaired"
            return result
        if order == SpecialOrder.RELOAD_ORDNANCE.value and "necron" in ship.special_rules \
                and "tomb_complex" not in ship.special_rules:
            result["error"] = "Necron ships may not use Reload Ordnance (Xenos p.39)"
            return result
        from .eldar import dying_race_disabled
        if order != SpecialOrder.BRACE_FOR_IMPACT.value and dying_race_disabled(self.gs, ship):
            result["error"] = "Disabled (Dying Race): only Brace for Impact"
            return result
        if order == SpecialOrder.BURN_RETROS.value and "eldar_mms" in ship.special_rules:
            result["error"] = "Eldar may not use Burn Retros (MMS p.3)"
            return result
        from .campaign_scenarios import order_forbidden as _campaign_order
        why = _campaign_order(self.gs, ship, order)
        if why:
            result["error"] = why
            return result
        from .tyranids import order_rule
        how, why = order_rule(self.gs, ship, order)
        if how == "deny":
            result["error"] = why
            return result
        if how == "auto":
            # Tyranids: a unit under synaptic control (or its instinct order)
            # takes its order with no command check (Xenos p.104)
            if ship.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
                result["error"] = "A braced Tyranid ship can't be placed on special orders"
                return result
            self.apply_passed_order(ship, order)
            result.update(success=True, needed=ship.leadership)
            self.gs.add_log(f"{ship.name}: {order} (Tyranid, no command check)")
            return result
        if not self.can_issue_special_order(ship):
            result["error"] = "Cannot issue orders (check already failed or ship braced)"
            return result

        if ("rok_movement" in ship.special_rules or "space_hulk" in ship.special_rules) and order in (
                SpecialOrder.BURN_RETROS.value, SpecialOrder.COME_TO_NEW_HEADING.value):
            result["error"] = ("Roks, Warspheres and space hulks can't use Burn Retros or Come "
                               "to New Heading")
            return result
        if "caravan_movement" in ship.special_rules and order in (
                SpecialOrder.BURN_RETROS.value, SpecialOrder.COME_TO_NEW_HEADING.value,
                SpecialOrder.ALL_AHEAD_FULL.value):
            result["error"] = ("A Nicassar Caravan can't use All Ahead Full, Burn Retros or "
                               "Come to New Heading")
            return result
        # Check ponderous restriction
        if order == SpecialOrder.COME_TO_NEW_HEADING.value:
            if "ponderous" in ship.special_rules:
                result["error"] = "Ponderous ships cannot use Come to New Heading"
                return result

        # Demiurg: markers in contact as it begins its move are collected first
        # (no Under Fire for a movement-phase order); Brace is checked normally
        if order != SpecialOrder.BRACE_FOR_IMPACT.value and self.gs.current_phase == "movement":
            from .movement import collect_blast_markers
            if collect_blast_markers(ship, self.gs):
                self.gs.update_ship(ship)
        # Determine Ld modifiers
        blast_markers = self.gs.get_blast_markers()
        from .geometry import count_blast_markers_touching
        in_blast = count_blast_markers_touching(ship, blast_markers) > 0
        enemy_on_special = any(
            s.get("special_order", "none") != "none"
            for s in self.gs.ships
            if s["player"] != ship.player and not Ship.from_dict(s).is_destroyed
        )

        check = do_command_check(ship, order, self.dice,
                                  enemy_on_special, in_blast, gs=self.gs)
        passed = check["passed"]
        roll_val = check["roll"]
        needed = check["needed"]

        result["roll"] = roll_val
        result["needed"] = needed

        if passed:
            self.apply_passed_order(ship, order)
            result["success"] = True
            self.gs.add_log(
                f"{ship.name}: {order} PASSED (rolled {roll_val} vs Ld {needed})")
            self.record_action(
                "special_order", ship.id,
                details={"order": order, "passed": True,
                         "roll": roll_val, "needed": needed},
                description=f"{ship.name}: {order} PASSED "
                           f"(rolled {roll_val} vs Ld {needed})")
        else:
            self.command_check_failed = True
            from .eldar import ghost_failed_order
            ghost_failed_order(self.gs, ship.id)
            result["success"] = False
            result["error"] = (f"{order} FAILED (rolled {roll_val} vs Ld {needed}). "
                              f"No more orders this turn.")
            self.gs.add_log(
                f"{ship.name}: {order} FAILED (rolled {roll_val} vs Ld {needed})")
            self.record_action(
                "special_order", ship.id,
                details={"order": order, "passed": False,
                         "roll": roll_val, "needed": needed},
                description=f"{ship.name}: {order} FAILED "
                           f"(rolled {roll_val} vs Ld {needed})")

        return result

    @_rec.logged("order", lambda r, A: (A["self"].gs, dict(
        ships=[s.id for s in A["ships"]], order=A["order"], passed=r.get("success"),
        squadron=True)))
    def issue_squadron_order(self, ships: List[Ship], order: str) -> Dict:
        """
        Roll once (using the highest-Ld ship) to issue the same special order
        to every ship in a squadron.  Returns same result shape as issue_special_order,
        plus 'leader' and 'ships_affected' keys.
        """
        from .movement import do_command_check

        if self.checks_blocked(list(ships)):
            return {"success": False,
                    "error": "A command check already failed this turn."}

        from .squadron import partition_by_coherency
        in_coh, out_coh = partition_by_coherency(ships)
        for s in out_coh:
            self.gs.add_log(
                f"  {s.name}: out of squadron coherency — must use individual order "
                f"(own Ld {s.leadership})")
        ships = in_coh
        if not ships:
            return {"success": False,
                    "error": "No ships in squadron coherency — cannot issue a squadron order."}

        leader = max(ships, key=lambda s: s.leadership)
        from .tyranids import order_rule
        how, why = order_rule(self.gs, leader, order)
        if how == "deny":
            return {"success": False, "error": why}
        if how == "auto":
            # Tyranid squadron under synaptic control / on its instinct order
            for s in ships:
                self.apply_passed_order(s, order)
            return {"success": True, "order": order, "roll": 0, "needed": leader.leadership,
                    "leader": leader.id, "ships_affected": [s.id for s in ships]}

        if order == SpecialOrder.COME_TO_NEW_HEADING.value:
            ponderous = [s for s in ships if "ponderous" in s.special_rules]
            if ponderous:
                return {"success": False,
                        "error": ("Ponderous ships cannot use Come to New Heading: "
                                  + ", ".join(s.name for s in ponderous))}

        blast_markers = self.gs.get_blast_markers()
        if order != SpecialOrder.BRACE_FOR_IMPACT.value and self.gs.current_phase == "movement":
            from .movement import collect_blast_markers
            if collect_blast_markers(leader, self.gs):
                self.gs.update_ship(leader)
            blast_markers = self.gs.get_blast_markers()
        from .geometry import count_blast_markers_touching
        # s.8: a squadron is under fire if any member touches a blast marker
        in_blast = any(count_blast_markers_touching(m, blast_markers) > 0 for m in ships)
        enemy_on_special = any(
            s.get("special_order", "none") != "none"
            for s in self.gs.ships
            if s["player"] != leader.player and not Ship.from_dict(s).is_destroyed
        )

        # Ork Mob Rule: the squadron's size as its Ld (max 8), when better than
        # the leader's or when another unit has already failed a check (reading:
        # chosen automatically)
        from .ork_clans import mob_ld, mark_mob_failed
        mob = mob_ld(self.gs, ships)
        tester = leader
        if mob is not None and (self.command_check_failed or mob > leader.leadership):
            import dataclasses
            tester = dataclasses.replace(leader, leadership=mob)
            self.gs.add_log(f"  Squadron {leader.squadron_id}: Mob Rule (Ld {mob})")
        check = do_command_check(tester, order, self.dice, enemy_on_special, in_blast,
                                 gs=self.gs)
        passed = check["passed"]
        roll_val = check["roll"]
        needed = check["needed"]
        if not passed and mob is not None:
            mark_mob_failed(self.gs, ships)      # no second attempt either way

        result: Dict = {"success": passed, "leader": leader.name,
                        "roll": roll_val, "needed": needed,
                        "order": order, "ships_affected": []}

        if passed:
            for ship in ships:
                if ship.special_order != SpecialOrder.BRACE_FOR_IMPACT.value:
                    self.apply_passed_order(ship, order)
                    result["ships_affected"].append(ship.name)
                    self.gs.add_log(f"  {ship.name}: {order} (squadron order)")
            self.gs.add_log(
                f"Squadron {order} PASSED via {leader.name} "
                f"(rolled {roll_val} vs Ld {needed})")
            self.record_action(
                "squadron_order", leader.id,
                details={"order": order, "passed": True,
                         "roll": roll_val, "needed": needed,
                         "ships": [s.name for s in ships]},
                description=(f"Squadron {order} PASSED via {leader.name} "
                             f"(rolled {roll_val} vs Ld {needed})"))
        else:
            self.command_check_failed = True
            from .eldar import ghost_failed_order
            for s in ships:
                ghost_failed_order(self.gs, s.id)
            result["error"] = (f"Squadron order FAILED via {leader.name} "
                               f"(rolled {roll_val} vs Ld {needed}). "
                               f"No more orders this turn.")
            self.gs.add_log(
                f"Squadron {order} FAILED via {leader.name} "
                f"(rolled {roll_val} vs Ld {needed})")
            self.record_action(
                "squadron_order", leader.id,
                details={"order": order, "passed": False,
                         "roll": roll_val, "needed": needed},
                description=(f"Squadron {order} FAILED via {leader.name} "
                             f"(rolled {roll_val} vs Ld {needed})"))

        return result

    # --- Fleet Commander Re-rolls ---

    def get_flagship(self, player: int, ship: Optional[Ship] = None) -> Optional[Ship]:
        """Get the flagship for a player; in a team game the commander of
        `ship`'s own team member (each has their own re-roll pool, To do 22)."""
        from .teams import flagship_for
        return flagship_for(self.gs, player, ship)

    def apply_passed_order(self, ship: Ship, order: str) -> None:
        """Put a ship on an order whose command check passed.

        Re-reads the ship from game state first: if it is the flagship that
        just spent a re-roll, the caller's copy still has the old count.
        """
        ship = self.gs.get_ship_by_id(ship.id) or ship
        ship.special_order = order
        if order == SpecialOrder.RELOAD_ORDNANCE.value:
            from .ordnance import reload_ship_ordnance
            from .chaos_boons import reload_blocked as _tide_blocked
            held = _tide_blocked(self.gs, ship) and not ship.ordnance_loaded_craft
            for line in reload_ship_ordnance(ship):
                self.gs.add_log(line)
            if held:                  # the Berzerker Tide: no launch this turn
                ship.ordnance_loaded_craft = False
                self.gs.add_log(f"{ship.name}: its bays can't reload this turn (the "
                                f"Berzerker Tide's extra craft)")
            from .star_forts import quadrant_of
            q = quadrant_of(ship)
            bas = self.gs.get_ship_by_id(q[0]) if q else None
            if bas is not None and not bas.is_destroyed:
                # a star fort's basilica reloads under any quadrant's Reload Ordnance
                for line in reload_ship_ordnance(bas):
                    self.gs.add_log(line + " (the basilica)")
                self.gs.update_ship(bas)
        self.gs.update_ship(ship)
        if order == SpecialOrder.RELOAD_ORDNANCE.value:
            # Macharia's End: recharging after a missed overcharged shot
            from .campaign_scenarios import record_reload
            record_reload(self.gs, ship)

    def _own_reroll_holder(self, ship: Optional[Ship]) -> Optional[Ship]:
        """A secondary commander with re-rolls left on this ship or in its
        squadron (usable only for that ship or squadron, s.5); lost if its
        ship suffers Bridge Smashed or is destroyed."""
        if ship is None:
            return None
        for s in self.gs.get_ships():
            if s.own_rerolls <= 0 or s.player != ship.player or s.is_destroyed:
                continue
            if commander_dead(s):
                continue            # Bridge Smashed or an alien table's result 9
            if s.id == ship.id or (ship.squadron_id and s.squadron_id == ship.squadron_id):
                return s
            from .star_forts import station_id, is_basilica
            if is_basilica(s) and station_id(ship) == s.id:
                return s                    # a star fort's own re-rolls, for its quadrants
        return None

    def get_fleet_rerolls(self, player: int, ship: Optional[Ship] = None) -> int:
        """Re-rolls available: the fleet commander's, plus a secondary
        commander's own when `ship` is his ship or in his squadron."""
        holder = self._own_reroll_holder(ship)
        own = holder.own_rerolls if holder else 0
        from .subplots import reroll_blocked
        fleet = 0 if (self._radiation_blocks(player, ship)
                      or reroll_blocked(self.gs, player, ship)) else self._commander_rerolls(player, ship)
        return own + fleet + self._war_host_rerolls(player, ship)

    def _war_host_rerolls(self, player: int, ship: Optional[Ship]) -> int:
        """Demiurg War Host re-rolls: usable by any Demiurg vessel, not lost
        with the ship they were bought on."""
        if ship is None or "demiurg_commerce" not in ship.special_rules:
            return 0
        return sum(s.war_host_rerolls for s in self.gs.get_ships() if s.player == player)

    def _commander_rerolls(self, player: int, ship: Optional[Ship] = None) -> int:
        flagship = self.get_flagship(player, ship)
        if not flagship:
            return 0
        # Bridge Smashed (or an alien table's result 9) on the flagship = all
        # re-rolls lost (s.5, update 62)
        if commander_dead(flagship):
            return 0
        # Re-rolls are lost if the commander's ship suffers Bridge Smashed or
        # is destroyed (booklet update 33, owner ruling)
        if flagship.is_destroyed:
            return 0
        return flagship.rerolls_remaining

    def _radiation_blocks(self, player: int, ship) -> bool:
        """s.40: during a radiation burst fleet commanders may only use their
        re-rolls for their own ship or squadron."""
        from .celestial import radiation_active
        if ship is None or not radiation_active(self.gs):
            return False
        flag = self.get_flagship(player, ship)
        if flag is None or ship.id == flag.id:
            return False
        return not (flag.squadron_id and ship.squadron_id == flag.squadron_id)

    @_rec.logged("reroll", lambda r, A: (A["self"].gs, dict(
        by=A["player"], ship=_rec._id(A["ship"]))) if r else None)
    def use_fleet_reroll(self, player: int, ship: Optional[Ship] = None) -> bool:
        """
        Use one re-roll: a secondary commander's own first (when `ship` is his
        ship or squadron), else the fleet commander's.
        Returns True if successful, False if none available.
        """
        from .abaddon import note_reroll, reroll_refused
        note_reroll(self.gs, None, ship)
        holder = self._own_reroll_holder(ship)
        if holder is not None:
            holder.own_rerolls -= 1
            self.gs.update_ship(holder)
            self.gs.add_log(f"{holder.name}'s commander re-roll used "
                            f"({holder.own_rerolls} left)")
            return True
        flagship = self.get_flagship(player, ship)
        if (not flagship or flagship.rerolls_remaining <= 0) and self._war_host_rerolls(player, ship):
            pool = next(s for s in self.gs.get_ships()
                        if s.player == player and s.war_host_rerolls > 0)
            pool.war_host_rerolls -= 1
            self.gs.update_ship(pool)
            self.gs.add_log(f"War Host re-roll used ({self._war_host_rerolls(player, ship)} left)")
            return True
        if not flagship or flagship.rerolls_remaining <= 0:
            return False
        if reroll_refused(self.gs, flagship, ship):
            self.gs.add_log(f"Abaddon has left {ship.name} to its fate: no re-roll")
            return False
        from .ork_clans import reroll_clan_blocked
        if ship is not None and reroll_clan_blocked(flagship, ship):
            self.gs.add_log(f"{ship.name} is of another clan: the Boss's re-rolls don't reach it")
            return False
        # Bridge Smashed (or an alien table's result 9): the commander is dead
        if commander_dead(flagship):
            self.gs.add_log(
                f"Re-roll unavailable: the commander aboard {flagship.name} is dead")
            return False
        if flagship.is_destroyed:
            return False                 # the commander is lost with his ship
        if self._radiation_blocks(player, ship):
            self.gs.add_log("Radiation burst: the fleet commander's re-rolls are only for "
                            "his own ship or squadron this turn")
            return False
        from .subplots import reroll_blocked
        if reroll_blocked(self.gs, player, ship):
            self.gs.add_log("Signaling Problems: the fleet commander's re-rolls only reach "
                            "ships within 30cm of his ship")
            return False


        flagship.rerolls_remaining -= 1
        self.gs.update_ship(flagship)
        note_reroll(self.gs, flagship, ship)      # "You Have Failed Me" (src/abaddon.py)
        self.gs.add_log(
            f"Fleet commander re-roll used! "
            f"({flagship.rerolls_remaining} remaining)")
        self.record_action(
            "use_reroll", flagship.id,
            details={"remaining": flagship.rerolls_remaining},
            description=f"Fleet re-roll used ({flagship.rerolls_remaining} left)")
        return True

    @_rec.logged("order_reroll", lambda r, A: (A["self"].gs, dict(
        ship=A["ships"][0].id, ships=[x.id for x in A["ships"]], squadron=True,
        order=A["order"], passed=r.get("success"))))
    def reroll_squadron_order(self, ships: List[Ship], order: str) -> Dict:
        """Re-roll a squadron's failed command check (s.8: one test for the
        squadron, taken by its best Ld; s.5 re-roll). On a pass the order goes
        to every ship given (the squadron in coherency) not braced."""
        leader = max(ships, key=lambda s: s.leadership)
        rr = self.attempt_reroll_command_check(leader, order)
        if rr.get("success"):
            affected = [leader.name]
            for s in ships:
                if s.id == leader.id:
                    continue
                fresh = self.gs.get_ship_by_id(s.id)
                if fresh and fresh.special_order != SpecialOrder.BRACE_FOR_IMPACT.value:
                    self.apply_passed_order(fresh, order)
                    affected.append(fresh.name)
                    self.gs.add_log(f"  {fresh.name}: {order} (squadron re-roll)")
            rr["ships_affected"] = affected
        return rr

    @_rec.logged("order_reroll", lambda r, A: (A["self"].gs, dict(
        ship=A["ship"].id, order=A["order"], passed=r.get("success"))))
    def attempt_reroll_command_check(self, ship: Ship, order: str) -> Dict:
        """
        Re-roll a failed command check using a fleet commander re-roll.
        Returns new check result dict.
        """
        from .movement import do_command_check
        from .scenarios import orders_forbidden
        why = orders_forbidden(self.gs, ship)
        if why:
            return {"success": False, "error": why}     # never a re-roll spent on it

        if not self.use_fleet_reroll(ship.player, ship):
            return {"success": False, "error": "No re-rolls available"}

        # Recalculate modifiers
        blast_markers = self.gs.get_blast_markers()
        from .geometry import count_blast_markers_touching
        in_blast = count_blast_markers_touching(ship, blast_markers) > 0
        enemy_on_special = any(
            s.get("special_order", "none") != "none"
            for s in self.gs.ships
            if s["player"] != ship.player and not Ship.from_dict(s).is_destroyed
        )

        # Ork Blood Axes: +2 Ld while re-rolling command checks
        check = do_command_check(ship, order, self.dice,
                                  enemy_on_special, in_blast, gs=self.gs,
                                  ld_mod=2 if "blood_axes" in ship.special_rules else 0)
        from .abaddon import after_reroll
        check = after_reroll(self.gs, self.dice, ship, check)  # Strands; "You Have Failed Me"
        passed = check["passed"]
        roll_val = check["roll"]
        needed = check["needed"]

        result = {"success": passed, "roll": roll_val, "needed": needed,
                  "order": order, "rerolled": True}

        if passed:
            self.apply_passed_order(ship, order)
            # Undo the command_check_failed flag since re-roll succeeded
            self.command_check_failed = False
            from .eldar import ghost_order_passed
            ghost_order_passed(self.gs, ship.id)
            self.gs.add_log(
                f"{ship.name}: RE-ROLL {order} PASSED "
                f"(rolled {roll_val} vs Ld {needed})")
        else:
            # Still failed even after re-roll
            result["error"] = (
                f"RE-ROLL {order} FAILED (rolled {roll_val} vs Ld {needed}). "
                f"No more orders this turn.")
            self.gs.add_log(
                f"{ship.name}: RE-ROLL {order} FAILED "
                f"(rolled {roll_val} vs Ld {needed})")

        return result

    # Alternate activation: during a human's activation only the ships of the
    # unit being activated may act (set by AAPanelMixin; None otherwise)
    aa_allowed = None

    def _aa_ok(self, s) -> bool:
        return self.aa_allowed is None or self.aa_allowed(s)

    def get_unmoved_ships(self) -> List[Ship]:
        """Get ships belonging to active player that haven't moved yet."""
        return [s for s in self.gs.player_ships(self.gs.active_player)
                if (not s.is_destroyed and not s.is_disengaged
                    and s.id not in self.ships_moved and self._aa_ok(s)
                    and "immobile" not in s.special_rules       # defences never move
                    and not _standby(self.gs, s))]              # Surprise Attack

    def get_unfired_ships(self) -> List[Ship]:
        """Get active player ships that haven't fired yet."""
        return [s for s in self.gs.player_ships(self.gs.active_player)
                if (not s.is_destroyed and not s.is_disengaged
                    and s.id not in self.ships_fired and self._aa_ok(s)
                    and not _cannot_attack(self.gs, s))]

    @_rec.logged("mark_moved", lambda r, A: (A["self"].gs, dict(ship=A["ship_id"])))
    def mark_ship_moved(self, ship_id: str):
        self.ships_moved.append(ship_id)

    def mark_ship_fired(self, ship_id: str):
        self.ships_fired.append(ship_id)

    # --- Export / Import ---

    def export_match(self, filepath: str = None) -> str:
        """
        Export entire match as a single .bfg file (ZIP archive).
        """
        if filepath is None:
            filepath = os.path.join(self.save_dir,
                                    f"{self.gs.game_name}.bfg")

        # Save current state first
        self.gs.save(self.save_dir)
        self.save_actions_log()

        with zipfile.ZipFile(filepath, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(self.save_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, self.save_dir)
                    zf.write(file_path, arcname)

        return filepath

    @classmethod
    def import_match(cls, filepath: str, extract_dir: str = None) -> 'TurnController':
        """
        Import a match from a .bfg file.
        """
        if extract_dir is None:
            name = os.path.splitext(os.path.basename(filepath))[0]
            extract_dir = os.path.join("saves", name)

        os.makedirs(extract_dir, exist_ok=True)
        with zipfile.ZipFile(filepath, 'r') as zf:
            zf.extractall(extract_dir)

        gs = GameState.load(extract_dir)
        dice = DiceRoller(mode=gs.dice_mode)
        tc = cls(gs, dice, extract_dir)
        tc.load_actions_log()
        return tc

    # --- Replay ---

    def get_actions_for_turn(self, turn: int) -> List[ActionRecord]:
        return [a for a in self.actions if a.turn == turn]

    def get_actions_for_phase(self, turn: int, phase: str) -> List[ActionRecord]:
        return [a for a in self.actions
                if a.turn == turn and a.phase == phase]

    def get_snapshot_list(self) -> List[Dict]:
        """Get list of all snapshots with metadata for replay navigation."""
        result = []
        for label in self.list_snapshots():
            path = os.path.join(self.snapshots_dir, f"{label}.json")
            with open(path) as f:
                data = json.load(f)
            result.append({
                "label": label,
                "turn": data.get("turn", 0),
                "phase": data.get("phase", ""),
                "timestamp": data.get("timestamp", 0),
            })
        return result
