"""Heuristic AI player for singleplayer mode.

Drives movement, shooting, and ordnance phases using pure-logic APIs,
with no Tkinter dialogs. Caller must set dice.mode = "auto" before use.
"""
import math

from . import actions
from .ai_hazards import craft_turret_p, lance_p, BATTERY_HITS_PER_FP as FP_HITS
from .ai_move_score import _move_fp_unit, _move_vp_to_fp
# The move score counts guns in firepower points: a battery point is FP_HITS
# expected hits (the Gunnery table's average, To do 30), a lance lance_p / FP_HITS
# points, a torpedo TORPEDO_FP_EQUIV (0.35 hits a torpedo against 5+ after
# turrets, the value the move score has always given a torpedo; judgement)
TORPEDO_FP_EQUIV = 0.35 / FP_HITS
from .rng import game_random
from .models import ship_copy as _dc_replace  # fast shallow ship copies for trial positions (To do 16)
from typing import List, Optional, Dict

from .models import (Ship, OrdnanceMarker, SpecialOrder,
                     signed_angle_diff)
from .game_state import GameState
from .turn_controller import TurnController
from .dice import DiceRoller
from .geometry import current_shields
from .movement import (
    MoveCommand, validate_movement,
    get_effective_speed, get_max_turns,
)
from .combat import (
    check_weapon_in_arc, check_weapon_in_range, check_los_clear,
    squadron_group, weapon_disabled_by_crit,
)
from .chapter_tactics import shadow_engines_hidden
from .dark_eldar import mimic_hidden
from .ordnance import ship_torpedo_types, SHORT_BURN_SPEED, unused_once_torpedoes
from .ordnance import (fleet_craft_slots, fleet_craft_excess, ai_craft_to_recall, impaler_bays,
                       TORPEDO_SPEED_DEFAULT)


def _brace_hull_hits(gs: GameState, target: Ship, incoming_hits: int,
                     attacker: Ship = None) -> float:
    """Expected hull hits the brace would face: the current volley past shields
    plus follow-on fire from enemies that haven't fired yet (the attacker's
    other weapons included)."""
    shields = current_shields(target, gs.get_blast_markers())
    total = float(incoming_hits)      # every expected hit this turn, then past the shields
    phenomena = gs.get_phenomena()
    blast_markers = gs.get_blast_markers()
    for enemy in gs.get_ships():
        if enemy.player == target.player or enemy.is_destroyed or enemy.is_disengaged:
            continue
        # Include the current attacker (may have more weapons); skip others
        # that have already fully fired this phase.
        if enemy.has_fired and (attacker is None or enemy.id != attacker.id):
            continue
        for weapon in enemy.weapons:
            if weapon.get("weapon_type", "") not in ("battery", "lance"):
                continue
            if not check_weapon_in_arc(enemy, weapon, target.x, target.y):
                continue
            if not check_weapon_in_range(enemy, weapon, target.x, target.y, target):
                continue
            if not check_los_clear(enemy, target, phenomena, blast_markers).get("clear", True):
                continue
            # the engine's estimate: the Gunnery table for batteries, lances'
            # own roll, hits_on (bombardment cannons / killkannons), random values
            from .combat import expected_hits
            total += expected_hits(enemy, weapon, target, gs)
    # E[max(0, H - shields)], H a Poisson count (shields take the first hits
    # of the turn, but a total averaging below them still gets some through)
    from .ai_hazards import past_shields
    return past_shields(total, shields)


def ghost_fail_cost(gs: GameState, ship: Ship, full: bool = False) -> float:
    """What a failed special order costs a Ghostship (MMS p.20: it may only
    move in its following turn): that turn's shooting and launches
    (`ship_threat_vp`) and the order it would take then (`next_order_vp`).
    0 for any other ship."""
    if "ghostship" not in (ship.special_rules or []):
        return 0.0
    from .ai_hazards import ship_threat_vp
    return ship_threat_vp(ship, gs) + next_order_vp(gs, ship, full=full)


def brace_value(gs: GameState, target: Ship, incoming_hits: int,
                attacker: Ship = None, p_pass: float = None,
                full_plan: bool = False, group=None) -> float:
    """Expected VP (risk-adjusted) of trying Brace for Impact now (s.7; To do
    11 c, priced instead of a fixed share of the hits left). Gain: a 4+ save on
    every hull hit from here to the end of the ship's next turn (hits ~ Poisson,
    braced Poisson at half); the loss of k hits is the ship's value if
    destroyed, a quarter if newly crippled, plus its next turn of fire lost
    (all of it / half), plus a little per hit (damage_vp's terms). Cost if it
    passes: half its fire until the end of its next turn (`ship_threat_vp`),
    twice when the brace comes in
    its own turn before it has fired. With a turn limit both choices are valued
    by their certainty equivalents (To do 2: ahead, a ship braces more readily,
    as a brace narrows the spread; behind, less). Pass chance: the command
    check, by the engine's rule (movement.command_check_ld)."""
    from .ai_hazards import (p_sum_at_most, ship_threat_vp,
                             certainty_equivalent, poisson_pmf)
    from .geometry import count_blast_markers_touching
    hull = _brace_hull_hits(gs, target, incoming_hits, attacker)
    if hull <= 0:
        return 0.0
    threat = ship_threat_vp(target, gs)
    rem = max(1, target.hits_remaining)
    from .ai_hazards import hits_vp

    def loss(k):
        # k hull hits on the hull-hit scale (ai_hazards.hits_vp: the
        # thresholds they cross, its fire lost, its explosion, and what they
        # add to the chance the enemy finishes it later; it was a flat 0.2 a hit)
        return hits_vp(target, gs, min(k, rem))

    def dist(mean):
        kmax = rem + 1
        pts = [(poisson_pmf(mean, k), -loss(k)) for k in range(kmax)]
        tail = 1.0 - sum(p for p, _ in pts)
        pts.append((max(0.0, tail), -loss(kmax)))
        return pts

    # the engine's own command check rule (movement.command_check_ld: Tyranid
    # synapse Ld for Brace, Necrons not Under Fire, Siren's Summon, sub-plots,
    # Enemy Contacts incl. the Cobra's sensors and nebuloscope pylons...)
    from .movement import command_check_ld
    from .scenarios import orders_forbidden, BRACE
    if orders_forbidden(gs, target, BRACE):
        return 0.0
    need = command_check_ld(target, "brace_for_impact", gs, in_blast=count_blast_markers_touching(
        target, gs.get_blast_markers()) > 0)
    p = {"pass": 1.0, "fail": 0.0}.get(need["auto"], p_sum_at_most(2, need["needed"]))
    reroll_cost = 0.0
    if p_pass is not None:
        p = p_pass          # a re-roll's worth: the brace given it passes (ai_rerolls)
    # s.7: a braced ship halves its gunnery, lances and ordnance strength
    # (a squadron tests once and braces together, s.8: every member's)
    members = [m for m in (group or []) if not m.is_destroyed] or [target]
    if target.id not in {m.id for m in members}:
        members = [target] + members
    cost = 0.0
    for m in members:
        c = 0.5 * (threat if m.id == target.id else ship_threat_vp(m, gs))
        if gs.active_player == m.player and not m.has_fired:
            c *= 2.0
        cost += c
    # ... and may take no other special order until the end of its next turn
    # (s.7; owner, To do 33 d): that order at its pass chance is lost too; a
    # squadron's one order (s.8) for all its members
    full = full_plan or master_ai(gs, target.player)
    cost += (squadron_order_vp(gs, members, full) if len(members) > 1
             else next_order_vp(gs, target, full=full))
    plain = dist(hull)
    if p_pass is None and 0.0 < p < 1.0 and getattr(gs, "ld_reroll_hook", None):
        # a commander re-roll on a failed brace (s.5; owner, To do 33): taken
        # when the AI would spend one on it (ai_rerolls.should_reroll: the
        # brace's worth given it passes against the bar), so the brace passes
        # at 1 - (1 - p)^2 for the re-roll's own worth spent on a failure
        from .ai_rerolls import rerolls_left, spend_bar
        left = rerolls_left(gs, target)
        if left > 0:
            gain = brace_value(gs, target, incoming_hits, attacker, p_pass=1.0,
                               full_plan=full_plan, group=group)
            bar = spend_bar(target, gs, left)
            if gain >= bar and p * gain > bar:
                reroll_cost = (1.0 - p) * bar
                p = 1.0 - (1.0 - p) ** 2
    # a Ghostship that fails may only move in its following turn (MMS p.20)
    ghost = ghost_fail_cost(gs, target, full)
    braced = ([(p * q, d - cost) for q, d in dist(hull / 2.0)]
              + [((1 - p) * q, d - ghost) for q, d in plain])
    player = target.player
    return (certainty_equivalent(gs, player, braced) - certainty_equivalent(gs, player, plain)
            - reroll_cost)


def order_reader(gs: GameState, player: int) -> "AIPlayer":
    """An AIPlayer reading the game state only (no turn controller, no dice),
    for valuing orders outside the AI's own turn: no check failed yet."""
    from .turn_controller import TurnController
    reader = TurnController.__new__(TurnController)   # reads gs only
    reader.gs = gs
    reader.checks_blocked = lambda _s: False          # next turn: no check failed yet
    return AIPlayer(player, reader, gs, None)


def next_order(gs: GameState, ship: Ship, full: bool = False):
    """(order, gain in VP if it passes) of the special order the ship would
    take next (To do 33 d). The value its own AI planned at its last movement
    / AA command phase (`GameState.planned_orders`, carried over between
    plans; a pure part of the state, so replays and saves keep it). With no
    plan (the first turn before it has moved, a human's ship) the better of
    Lock On's re-roll gain on the guns that bear now (`lock_on_estimate`)
    and, with its ordnance spent, Reload Ordnance (`_reload_value`). `full`
    (a human's "Auto", and the master AI, owner: it may use the slower,
    more accurate value) runs the AI's own order choice from where the ship
    stands now instead, whether or not a plan is stored (a pure function of
    the state, so replays still match)."""
    rec = (getattr(gs, "planned_orders", None) or {}).get(ship.id)
    if rec is not None and not full:
        return rec[0], float(rec[1] or 0.0)
    if full:
        try:
            ai = order_reader(gs, ship.player)
            with gs.ships_snapshot():
                order = ai._pick_special_order(ship)
                if order:
                    o, g, _p = ai._order_value(ship, order)
                    return o, g
        except Exception:
            pass
        return None, 0.0
    # no plan: the better of Lock On (the guns that bear now) and, for a ship
    # whose ordnance is spent (torpedo boats, carriers), Reload Ordnance
    # (`AIPlayer._reload_value`: next turn's strike / CAP / salvo)
    best = (SpecialOrder.LOCK_ON.value, lock_on_estimate(gs, ship))
    if AIPlayer._ordnance_spent(ship):
        try:
            with gs.ships_snapshot():
                rv = order_reader(gs, ship.player)._reload_value(ship)
        except Exception:
            rv = 0.0
        if rv > best[1]:
            best = (SpecialOrder.RELOAD_ORDNANCE.value, rv)
    return best


def master_ai(gs: GameState, player: int) -> bool:
    """Is `player` played by the master AI (10 turns or to the game's end)?
    Owner: it uses the slower, more accurate values (a fresh order plan in
    Brace and Leadership crits, `next_order(full=True)`). Player 1 is human
    unless in spectator mode."""
    if player == 1 and not getattr(gs, "ai_spectator", False):
        return False
    try:
        return gs.difficulty_for(player) == "master"
    except Exception:
        return False


def lock_on_estimate(gs: GameState, ship: Ship) -> float:
    """VP Lock On would add from where the ship stands: each battery / lance
    with an enemy ship in arc and range now (the nearest) re-rolls its misses,
    hits x (1 - p) for a die's to-hit p (batteries on the Armour facing the
    ship, lances `lance_p`), at the target's value a hit (`value_per_hit`)."""
    from .ai_hazards import mount_hits, lance_p, value_per_hit
    enemies = [e for e in gs.get_ships() if e.player != ship.player
               and not e.is_destroyed and not e.is_disengaged and e.status == "active"]
    total = 0.0
    for w in ship.weapons:
        kind = w.get("weapon_type")
        if kind not in ("battery", "lance"):
            continue
        cands = [e for e in enemies if check_weapon_in_arc(ship, w, e.x, e.y)
                 and check_weapon_in_range(ship, w, e.x, e.y, e)]
        if not cands:
            continue
        e = min(cands, key=lambda t: (t.x - ship.x) ** 2 + (t.y - ship.y) ** 2)
        h = mount_hits(ship, w, e)
        if kind == "battery":
            p = min(1.0, max(1.0 / 6.0, (7 - e.armor_vs(ship.x, ship.y)) / 6.0))
        else:
            p = min(1.0, lance_p(w))
        total += h * (1.0 - p) * value_per_hit(e, gs)
    return total


def next_order_vp(gs: GameState, ship: Ship, full: bool = False, ld_ship: Ship = None) -> float:
    """Expected VP of the order a Brace forbids (s.7): `next_order`'s gain at
    its pass chance now (`AIPlayer._pass_chance`, from the ship's current
    Leadership, or `ld_ship`'s). 0 on the game's last turn, for a ship already
    braced or that must flee."""
    limit = getattr(gs, "turn_limit", None)
    if limit and gs.turn_number >= limit:
        return 0.0
    if (getattr(ship, "must_flee", False)
            or ship.special_order == SpecialOrder.BRACE_FOR_IMPACT.value):
        return 0.0
    order, g = next_order(gs, ship, full)
    if not order or g <= 0:
        return 0.0
    ai = order_reader(gs, ship.player)
    return max(0.0, g * ai._pass_chance(ld_ship or ship, order))


def squadron_order_vp(gs: GameState, members, full: bool = False) -> float:
    """Expected VP of the one order a squadron would take (s.8: one command
    check for every member): of the orders its members planned (`next_order`),
    the one whose gains summed over the members planning it are largest, at
    the pass chance of the member with the best Leadership (the squadron's
    test). 0 on the last turn or for a squadron already braced."""
    limit = getattr(gs, "turn_limit", None)
    if limit and gs.turn_number >= limit:
        return 0.0
    live = [m for m in members if not getattr(m, "must_flee", False)
            and m.special_order != SpecialOrder.BRACE_FOR_IMPACT.value]
    if not live:
        return 0.0
    sums = {}
    for m in live:
        order, g = next_order(gs, m, full)
        if order and g > 0:
            sums[order] = sums.get(order, 0.0) + g
    if not sums:
        return 0.0
    order = max(sums, key=sums.get)
    leader = max(live, key=lambda m: m.leadership)
    return max(0.0, sums[order] * order_reader(gs, leader.player)._pass_chance(leader, order))


def ai_should_brace_vs_raid(gs: GameState, target: Ship, attacker: Ship,
                            raids: int = 1) -> bool:
    """Brace against a teleport attack (To do 8 j (3)): a passed brace saves
    the raid on 4+ (half its expected VP, waves.raid_squadron_value), for half
    the ship's fire to the end of its next turn (ship_threat_vp), at the
    command check's odds; the pass chance cancels out, so brace when the
    saving beats the cost."""
    from .waves import raid_squadron_value
    from .ai_hazards import ship_threat_vp
    from .hit_and_run import portal_weapon
    saving = 0.5 * raids * raid_squadron_value(target, gs, attacker.player,
                                               attacker.special_rules, assault_boat=False,
                                               teleport=True,
                                               portal=portal_weapon(attacker) is not None)
    cost = 0.5 * ship_threat_vp(target, gs)
    return saving > cost


def ai_should_brace(gs: GameState, target: Ship,
                    incoming_hits: int, attacker: Ship = None,
                    full_plan: bool = False, group=None) -> bool:
    """Decide whether an AI-controlled ship should attempt Brace For Impact:
    when its priced value is positive (`brace_value`). incoming_hits: hits
    from the current volley before shields."""
    from .scenarios import orders_forbidden, BRACE
    if orders_forbidden(gs, target, BRACE):
        return False
    return brace_value(gs, target, incoming_hits, attacker, full_plan=full_plan,
                       group=group) > 0.0


def _scored_on_snapshot(fn):
    """Run a move-scoring method inside gs.ships_snapshot() (To do 16): its
    many get_ships() calls share one set of copies. Scoring writes nothing."""
    import functools

    @functools.wraps(fn)
    def wrapper(self, *a, **k):
        with self.gs.ships_snapshot():
            return fn(self, *a, **k)
    return wrapper


def ordnance_kinds(ship) -> set:
    """The kinds of ordnance a ship launches that can combine with a squadron
    mate's (s.15, owner: only the same ordnance): "torpedo", "impaler" (Dark
    Eldar Impaler bays) and "craft" (other launch bays: their craft can share a
    wave). Mines don't combine."""
    out = set()
    for w in ship.weapons:
        if w.get("weapon_type") == "torpedo":
            out.add("torpedo")
        elif w.get("weapon_type") == "launch_bay":
            out.add("impaler" if w.get("impaler_bay") else "craft")
    return out


def auto_pass(ship, order: str) -> bool:
    """Orders whose command check is passed automatically
    (movement.command_check_ld): Orks' All Ahead Full ('Ere We Go), Dark
    Eldar Come to New Heading (Xenos p.4)."""
    from .movement import command_check_ld
    return command_check_ld(ship, order)["auto"] == "pass"


class AIPlayer:
    """
    Drives one player's movement, shooting, and ordnance phases
    using pure-logic backend APIs.

    Difficulty tiers:
      easy   — no special orders, random target selection
      normal — situational orders, weakest-HP% target
      hard   — aggressive orders, focus-fire on crippled ships
    """

    def __init__(self, player: int, tc: TurnController,
                 gs: GameState, dice: DiceRoller,
                 difficulty: str = "normal"):
        from . import replay as _replay
        if _replay.NO_AI:                # a verified replay decides nothing (To do 21)
            raise _replay.AIInReplay(f"the AI was asked to decide for player {player} "
                                     f"during a replay")
        self.player = player
        self.tc = tc
        self.gs = gs
        self.dice = dice
        self.difficulty = difficulty
        # Resolves the ordnance a ship ran into as it moves (s.15), set by the
        # game flow (the window's own resolver, as for a human's moves); None:
        # left for the flow to resolve after the phase
        self.contacts_fn = None
        # Carried across AI instances (the game flow can replace its player AI
        # each movement phase).
        self._strategy_plans = gs.__dict__.setdefault("_strategy_plans", {})

    # ── Movement phase ───────────────────────────────────────────────────────

    def run_movement_phase(self):
        gs = self.gs
        tc = self.tc

        my_ships = [s for s in gs.player_ships(self.player)
                    if not s.is_destroyed and not s.is_disengaged
                    and s.id not in tc.ships_moved]
        # Immobile defences (Support Assets) never move: only their orders;
        # Surprise Attack's ships on standby neither move nor take orders
        from .scenarios import on_standby
        for s in [s for s in my_ships if on_standby(gs, s)]:
            tc.mark_ship_moved(s.id)
        my_ships = [s for s in my_ships if not on_standby(gs, s)]
        for s in [s for s in my_ships if "immobile" in s.special_rules]:
            self._move_ship(s)
        my_ships = [s for s in my_ships if "immobile" not in s.special_rules]
        my_ships = self._movement_setup(my_ships)
        for ship in my_ships:
            self._move_ship(ship)
        self._order_plan = None
        self._planned_ends = {}
        if self.difficulty != "very_easy":
            for ship in my_ships:
                self._consider_disengage(gs.get_ship_by_id(ship.id))

    def _movement_setup(self, my_ships, orders: bool = True):
        """The movement phase's fleet-wide plans: the enemy's likely focus and
        our hits per enemy (explosions), the fleet focus targets, the order
        plan (when `orders`) and the coordination pass. Returns the ships in
        coordinated move order."""
        gs = self.gs
        # Explosion risk / opportunity for this phase's moves (owner): where the
        # enemy is likely to focus, and what our guns can put on each enemy
        self._enemy_plan, self._our_hits = {}, {}
        if self.difficulty != "very_easy":
            from .ai_hazards import enemy_fire_plan, fleet_hits_on
            self._enemy_plan = enemy_fire_plan(gs, self.player)
            self._our_hits = fleet_hits_on(gs, self.player)
        # Fleet focus (owner): the enemy ship the fleet concentrates on this turn
        self._focus = None
        self._focus_map = {}
        if self.difficulty != "very_easy":
            from .ai_hazards import fleet_focus_targets, fleet_focus_assignment
            ranked = fleet_focus_targets(gs, self.player)
            self._focus = ranked[0][1].id if ranked else None
            # Several focus targets: each ship's guns where they add the most VP
            # given the rest of the fleet's (owner: focus fire)
            self._focus_map = fleet_focus_assignment(gs, self.player)
            if ranked:
                gs.add_log(f"[AI] fleet focus: {ranked[0][1].name} (about "
                           f"{ranked[0][0]:.0f} VP in reach)")
            groups = {}
            for sid, eid in self._focus_map.items():
                groups.setdefault(eid, []).append(sid)
            if len(groups) > 1:
                names = ", ".join(f"{gs.get_ship_by_id(e).name} ({len(v)})"
                                  for e, v in groups.items())
                gs.add_log(f"[AI] focus targets: {names}")
        self._order_plan = None
        self._planned_ends = {}
        if self.difficulty != "very_easy":
            my_ships = self._coordinated_order(my_ships)
            if orders:
                self._plan_orders(my_ships)
            self._planned_ends = self._coordination_plan(my_ships)
        return my_ships

    # --- Alternate activation (To do 13; aa_turn.AATurn drives these) -------
    def aa_command_phase(self) -> None:
        """AA command phase: every ship's special order is declared and tested
        here, before anything moves (the AA notes), valued as in the movement
        phase; the order plan's skip rule still applies (a failed check ends
        this player's later checks this round)."""
        gs, tc = self.gs, self.tc
        tc.command_check_failed = False          # each player's own checks (s.2)
        ships = [s for s in gs.player_ships(self.player)
                 if not s.is_destroyed and not s.is_disengaged]
        ships = self._movement_setup(ships)
        self._aa_aaf = {}
        from .aa_turn import brace_is_reactive
        for ship in ships:
            ship = gs.get_ship_by_id(ship.id)
            if not brace_is_reactive(gs) and self._aa_brace_worth_it(ship):
                res = tc.issue_special_order(ship, SpecialOrder.BRACE_FOR_IMPACT.value)
                gs.add_log(f"[AI] {ship.name}: Brace for Impact "
                           f"{'passed' if res.get('success') else 'failed'} (command phase)")
                continue
            order, aaf = self._issue_order(ship)
            if aaf:
                self._aa_aaf[ship.id] = aaf
        self._order_plan = None
        self._aa_orders_done = True

    def _aa_brace_worth_it(self, ship: Ship) -> bool:
        """AA command-phase Brace (a prediction, not a reaction): priced as the
        reactive Brace is (`brace_value`) against the hits the enemy can bring
        on this ship over the round (`incoming_hits`, the threat model)."""
        from .ai_hazards import incoming_hits
        if self.difficulty == "very_easy" or ship.status != "active":
            return False
        lam = incoming_hits(ship, self.gs)
        return lam > 0 and brace_value(self.gs, ship, int(round(lam))) > 0.0

    def aa_phase_start(self, phase: str) -> None:
        """Fleet-wide plans at the start of an AA shooting / movement phase."""
        if phase == "shooting":
            self._committed = {}
            self._volley_fired = set()
        elif phase == "movement":
            ships = [s for s in self.gs.player_ships(self.player)
                     if not s.is_destroyed and not s.is_disengaged]
            self._movement_setup(ships, orders=False)

    def aa_move_unit(self, ship_ids) -> None:
        """Move one AA unit (a ship, or an escort squadron's ships)."""
        from .aa_turn import is_locked
        from .scenarios import on_standby
        gs = self.gs
        for sid in ship_ids:
            s = gs.get_ship_by_id(sid)
            if s is not None and on_standby(gs, s):
                self.tc.mark_ship_moved(s.id)
                continue
            if s is not None and not s.is_destroyed and not s.is_disengaged:
                if is_locked(s):
                    gs.add_log(f"[AA] {s.name} is locked in a boarding action: no move")
                    continue
                self._move_ship(s)
        if self.difficulty != "very_easy":
            for sid in ship_ids:
                s = gs.get_ship_by_id(sid)
                if s is not None and "immobile" not in s.special_rules:
                    self._consider_disengage(s)

    def aa_shoot_unit(self, ship_ids) -> None:
        """Fire one AA unit: its squadron volley first (s.8), then each ship."""
        gs, tc = self.gs, self.tc
        ships = [gs.get_ship_by_id(i) for i in ship_ids]
        ships = [s for s in ships if s is not None]
        if self.difficulty != "very_easy" and ships and ships[0].squadron_id and len(ships) > 1:
            self._squadron_volleys(only=ships[0].squadron_id)
        for ship in ships:
            ship = gs.get_ship_by_id(ship.id)
            from .aa_turn import is_locked
            if ship.is_destroyed or ship.is_disengaged or ship.has_fired or is_locked(ship):
                continue
            from .scenarios import cannot_attack
            if cannot_attack(gs, ship):
                continue
            self._fire_ship(ship)
            actions.mark_fired(tc, ship.id)

    def aa_unit_value(self, phase: str, unit) -> float:
        """How much acting with `unit` now is worth, for choosing which unit to
        activate on a draw (first form, judgement): in shooting, the guns that
        bear now on their best target, at that target's value a hit (fire the
        best shot before return fire can remove it); in movement, minus that
        (a unit with little in reach loses least by committing early, so the
        ones with the most to gain move later, after seeing the enemy move)."""
        from .ai_hazards import value_per_hit
        best = 0.0
        for sid in unit.ship_ids:
            s = self.gs.get_ship_by_id(sid)
            if s is None or s.is_destroyed:
                continue
            for e in self._live_enemies():
                v = self._arc_score(s, s.x, s.y, s.heading, e, guns_only=True,
                                    in_range_only=True) * FP_HITS * value_per_hit(e, self.gs)
                best = max(best, v)
        return best if phase == "shooting" else -best

    def aa_decline(self, phase: str, enemy_left: int) -> bool:
        """Passing (allow_pass): decline a draw of our colour? Movement: yes
        while the enemy still has units to move (moving later sees them
        commit); shooting: never (firing early removes return fire). First
        form, judgement, to confirm with the owner."""
        return phase == "movement" and enemy_left > 0

    def aa_pick_unit(self, phase: str, units):
        """The unit to activate on a draw of our colour."""
        return max(units, key=lambda u: self.aa_unit_value(phase, u))

    def aa_choose_first(self, phase: str, opponent_best: float = 0.0) -> bool:
        """System 3's choice, as edge holder: take the phase's first
        activation? Shooting: yes when our best unit's shot is worth more than
        letting the enemy's best go first; movement: no when the enemy still
        has units to move (acting late lets us see it commit). First form,
        judgement; flagged for the owner (the notes: value both, don't
        hard-code)."""
        if phase == "shooting":
            ours = [self.aa_unit_value("shooting", u) for u in self._aa_units("shooting")]
            return (max(ours) if ours else 0.0) >= opponent_best
        return False

    def _aa_units(self, phase):
        from .aa_round import phase_units
        return phase_units(self.gs, self.player, phase)

    def _ships_at(self, ends):
        """Context manager: our ships in `ends` ({id: (x, y, heading)}) stand at
        those positions while planning, then go back where they were."""
        import contextlib
        gs = self.gs

        @contextlib.contextmanager
        def cm():
            saved = []
            try:
                for sid, (x, y, h) in ends.items():
                    sh = gs.get_ship_by_id(sid)
                    if sh is None or sh.is_destroyed or sh.is_disengaged:
                        continue
                    saved.append((sid, sh.x, sh.y, sh.heading))
                    sh.x, sh.y, sh.heading = x, y, h
                    gs.update_ship(sh)
                yield
            finally:
                for sid, x, y, h in saved:
                    sh = gs.get_ship_by_id(sid)
                    if sh is not None:
                        sh.x, sh.y, sh.heading = x, y, h
                        gs.update_ship(sh)
        return cm()

    def _coordination_plan(self, ships: List[Ship]):
        """The coordination pass's first sweep (To do 11 a, suggestion): each
        ship's move planned in move order with the ships before it at their
        planned ends (the greedy plan), with no special order. The real moves
        are then planned with the ships still to move at these ends, so each
        sees where the others mean to go (one round of coordinate descent).
        {ship id: (x, y, heading)}; uses the normal planner even for the expert
        (its search plans the real move). Only for fleets of two or more."""
        ends = {}
        if len(ships) < 2:
            return ends
        for ship in ships:
            sh = self.gs.get_ship_by_id(ship.id)
            if sh is None or sh.must_flee:
                continue
            with self._ships_at(dict(ends)):
                enemy = self._nearest_enemy(sh)
                if enemy is None:
                    continue
                prev = getattr(self, "_move_nearest", None)
                self._move_nearest = enemy
                enemy = self._focus_for(sh) or enemy
                try:
                    cmds = AIPlayer._plan_move_toward(self, sh, enemy, "", 0)
                finally:
                    self._move_nearest = prev
            ends[sh.id] = self._cmds_end(sh, cmds)
        return ends

    @staticmethod
    def _coordinated_order(ships: List[Ship]) -> List[Ship]:
        """Move order for fleet coordination (To do 11 a, a first step towards
        the coordination pass): the ships others support move first, so the
        supporters plan against where they end: the commander's ship, then
        carriers, other capital ships, escorts, then ships that help friends
        in range (synapse, tracking systems, Fleet Defence Turrets: they plan
        against where the friends end). Squadrons stay together (a squadron
        goes at its earliest member's place); otherwise fleet order."""
        from .buffs import buff_kinds

        def rank(s):
            if buff_kinds(s):
                return 4
            if s.is_flagship:
                return 0
            if any(w.get("weapon_type") == "launch_bay" for w in s.weapons):
                return 1
            return 3 if s.ship_type == "escort" else 2
        group_rank = {}
        for s in ships:
            if s.squadron_id:
                group_rank[s.squadron_id] = min(group_rank.get(s.squadron_id, 9), rank(s))
        first = {}
        for i, s in enumerate(ships):
            first.setdefault(s.squadron_id or s.id, i)
        return sorted(ships, key=lambda s: (group_rank.get(s.squadron_id, rank(s))
                                            if s.squadron_id else rank(s),
                                            first[s.squadron_id or s.id]))

    def _consider_disengage(self, ship: Optional[Ship]):
        """Voluntary disengagement (s.37) at the end of movement when it is worth
        more in expected VP than fighting on (ai_hazards.disengage_gain): mostly
        crippled ships about to be destroyed. Escort squadrons and ships already
        made to flee are left to the existing rules."""
        from .ai_hazards import disengage_gain
        from .ai_rerolls import firepower_outcomes
        from .disengage import get_disengage_ld_modifiers, attempt_disengage, _ftl_blocked
        gs = self.gs
        if ship is not None and "immobile" in ship.special_rules:
            return
        if (ship is None or ship.is_destroyed or ship.is_disengaged
                or getattr(ship, "must_flee", False) or ship.status != "active"):
            return
        if ship.ship_type == "escort" and ship.squadron_id and any(
                s.squadron_id == ship.squadron_id and s.id != ship.id
                for s in gs.get_ships() if s.player == ship.player and not s.is_destroyed
                and not s.is_disengaged):
            return
        if _ftl_blocked(ship, gs):
            return
        ld = get_disengage_ld_modifiers(ship, gs)["effective_ld"]
        ev_fire, fire_outs = firepower_outcomes(ship, gs)
        gain = disengage_gain(ship, gs, ld, ev_fire, fire_outs)
        gain -= self._objective_stake(ship)
        if gain <= 0:
            return
        gs.add_log(f"[AI] {ship.name} tries to disengage (Ld {ld}; worth about "
                   f"{gain:.0f} VP)")
        attempt_disengage(ship, self.dice, gs)

    def _move_ship(self, ship: Ship):
        gs = self.gs

        if getattr(self, "_aa_orders_done", False):
            # AA: orders were declared in the command phase
            order = ship.special_order or ""
            aaf_bonus = getattr(self, "_aa_aaf", {}).get(ship.id, 0)
        else:
            order, aaf_bonus = self._issue_order(ship)
            ship = gs.get_ship_by_id(ship.id)
        self._move_ship_planned(ship, order, aaf_bonus)
        from .roks import is_rok, drift
        if is_rok(ship) and order == SpecialOrder.ALL_AHEAD_FULL.value and aaf_bonus > 0:
            moved = gs.get_ship_by_id(ship.id)
            if moved is not None and moved.status == "active" and not moved.is_disengaged:
                drift(gs, ship.id, self.rok_drift_choice(moved, aaf_bonus), aaf_bonus)

    def _issue_order(self, ship: Ship):
        """Choose and test this ship's special order (the movement phase in
        IGOUGO, the command phase in AA). Returns (order in force, AAF bonus)."""
        gs, tc = self.gs, self.tc
        order = ""
        aaf_bonus = 0
        group = self._order_group(ship)
        if group is not None:
            return self._issue_squadron_order(ship, group)
        from .scenarios import orders_forbidden
        if self.difficulty != "very_easy" and not tc.checks_blocked(ship) \
                and not orders_forbidden(gs, ship):     # e.g. a star fort's basilica
            chosen = self._choose_special_order(ship)
            if chosen:
                res = tc.issue_special_order(ship, chosen)
                if res.get("success"):
                    gs.add_log(f"[AI] {ship.name}: {chosen} passed")
                    ship = gs.get_ship_by_id(ship.id)
                    order = ship.special_order or ""
                    if order == SpecialOrder.ALL_AHEAD_FULL.value:
                        self._declare_ram(ship)      # before the speed roll (s.12)
                        ship = gs.get_ship_by_id(ship.id)
                        aaf_bonus = self._aaf_bonus(ship)
                else:
                    gs.add_log(f"[AI] {ship.name}: {chosen} failed")
                    ship = gs.get_ship_by_id(ship.id)
                    from .ai_rerolls import should_reroll
                    left = tc.get_fleet_rerolls(ship.player, ship)
                    plan = getattr(self, "_order_plan", None) or {}
                    seq = plan.get("seq", [])
                    blocked = sum(pp * gg for sid in (seq[seq.index(ship.id) + 1:]
                                                      if ship.id in seq else [])
                                  for _oo, gg, pp in [plan.get("orders", {}).get(
                                      sid, (None, 0.0, 0.0))])
                    own = plan.get("orders", {}).get(ship.id)
                    ctx = {"blocked_orders_vp": blocked, "tc": tc}
                    if own and own[0] == chosen:
                        ctx["order_vp"] = own[1]
                    if left and should_reroll(ship, chosen, gs, left, ctx):
                        rr = tc.attempt_reroll_command_check(ship, chosen)
                        gs.add_log(f"[AI] {ship.name}: re-roll for {chosen} "
                                   f"{'passed' if rr.get('success') else 'failed'}")
                        ship = gs.get_ship_by_id(ship.id)
                        if rr.get("success") and ship.special_order == SpecialOrder.ALL_AHEAD_FULL.value:
                            aaf_bonus = self._aaf_bonus(ship)
                    order = ship.special_order or ""
        else:
            order = ship.special_order or ""
        return order, aaf_bonus

    def _order_group(self, ship: Ship):
        """A squadron's members in coherency (s.8), when the ship belongs to a
        squadron with another member still in play; None for a single ship."""
        if not ship.squadron_id:
            return None
        mates = [s for s in self.gs.player_ships(self.player)
                 if s.squadron_id == ship.squadron_id
                 and not s.is_destroyed and not s.is_disengaged]
        if len(mates) < 2:
            return None
        from .squadron import partition_by_coherency
        return partition_by_coherency(mates)[0]

    def _issue_squadron_order(self, ship: Ship, group):
        """s.8: a squadron makes a single command check to put every member in
        coherency on the order; ships out of formation can't benefit from it
        (they move to rejoin, `_coherency_term`). The first member to move
        chooses and tests the order for the squadron; the rest move under it."""
        gs, tc = self.gs, self.tc
        done = self.__dict__.setdefault("_squadron_orders", {})
        key = (gs.turn_number, gs.current_phase, ship.squadron_id)
        ids = {s.id for s in group}
        if key not in done:
            done[key] = ""
            if (self.difficulty != "very_easy" and not tc.checks_blocked(list(group))
                    and ship.id in ids):
                chosen = self._choose_special_order(ship)
                if chosen:
                    res = tc.issue_squadron_order(list(group), chosen)
                    if res.get("success"):
                        gs.add_log(f"[AI] squadron {ship.squadron_id}: {chosen} passed")
                        done[key] = chosen
                    else:
                        gs.add_log(f"[AI] squadron {ship.squadron_id}: {chosen} failed")
                        from .ai_rerolls import should_reroll
                        leader = max(group, key=lambda s: s.leadership)
                        left = tc.get_fleet_rerolls(ship.player, leader)
                        if left and should_reroll(leader, chosen, gs, left, {"tc": tc}):
                            rr = tc.reroll_squadron_order(list(group), chosen)
                            gs.add_log(f"[AI] squadron {ship.squadron_id}: re-roll for "
                                       f"{chosen} {'passed' if rr.get('success') else 'failed'}")
                            if rr.get("success"):
                                done[key] = chosen
        ship = gs.get_ship_by_id(ship.id)
        order = ship.special_order or "" if ship.id in ids else ""
        aaf_bonus = 0
        if order == SpecialOrder.ALL_AHEAD_FULL.value:
            self._declare_ram(ship)
            ship = gs.get_ship_by_id(ship.id)
            aaf_bonus = self._aaf_bonus(ship)
        return order, aaf_bonus

    def mimic_free_move_pick(self, ship_ids, options):
        """The Mimic Engine's free 15cm move (Xenos p.4, dark_eldar.run_free_moves):
        the option with the best move score (`_move_score`, summed over a
        squadron), the same score the movement phase uses. While a ship is
        hidden, only moves that keep it more than 30cm from every enemy
        (judgement: the move mustn't give the protection away); "Stay" is
        scored where the ship stands. Returns the option's commands."""
        from .dark_eldar import mimic_hidden, MIMIC_RANGE
        gs = self.gs
        ships = [s for s in (gs.get_ship_by_id(i) for i in ship_ids) if s is not None]
        if not ships or self.difficulty == "very_easy":
            return []
        mine = [s for s in gs.get_ships() if s.player == self.player
                and not s.is_destroyed and not s.is_disengaged]
        self._movement_setup(mine, orders=False)
        foes = [e for e in gs.get_ships() if e.player != self.player
                and not e.is_destroyed and not e.is_disengaged]
        best, best_cmds = None, []
        for _label, cmds in options:
            turn = sum(v for a, v in cmds if a == "turn_left") - sum(
                v for a, v in cmds if a == "turn_right")
            dist = sum(v for a, v in cmds if a == "forward")
            total, ok = 0.0, True
            for ship in ships:
                fx, fy, _fh = self._simulate_final_pos(ship, turn, dist, 0.0)
                if mimic_hidden(gs, ship, 3 - self.player) and any(
                        math.hypot(fx - e.x, fy - e.y) <= MIMIC_RANGE for e in foes):
                    ok = False
                    break
                enemy = self._nearest_enemy(ship)
                if enemy is None:
                    continue
                self._move_nearest = enemy
                total += self._move_score(ship, enemy, "", turn, dist, 0.0)
            if ok and (best is None or total > best + 1e-9):
                best, best_cmds = total, cmds
        return best_cmds

    def _move_ship_planned(self, ship: Ship, order: str, aaf_bonus: int):
        gs, tc = self.gs, self.tc
        if "immobile" in ship.special_rules:
            tc.mark_ship_moved(ship.id)       # immobile defences never move
            return
        if order == SpecialOrder.BURN_RETROS.value and self._bombard_hold_value(ship) > 0:
            # Planet Strike: hold position over the planet (Burn Retros, no
            # minimum move) to score bombardment points at the end of the turn
            gs.add_log(f"[AI] {ship.name} holds position over the planet")
            tc.mark_ship_moved(ship.id)
            return
        enemy = self._nearest_enemy(ship)
        self._move_nearest = enemy
        focus = self._focus_for(ship)
        if focus is not None:
            enemy = focus
        if ship.must_flee:                 # failed a forced disengage test
            commands = self._plan_flee(ship, order, aaf_bonus)
        else:
            # Tyranid Instinctive Behaviour: the move its action prescribes
            from .tyranids import instinct_commands
            commands = instinct_commands(gs, ship, order, aaf_bonus)
        if commands is None and enemy is not None:
            # Coordination pass (To do 11 a): plan against where the ships still
            # to move are planned to end, not where they stand
            pending = {sid: end for sid, end in (getattr(self, "_planned_ends", None)
                                                  or {}).items()
                       if sid != ship.id and sid not in tc.ships_moved}
            with self._ships_at(pending):
                commands = self._plan_move_toward(ship, enemy, order, aaf_bonus)
        commands = commands or self._forward_commands(ship, order, aaf_bonus, fraction=0.6)

        start = (ship.x, ship.y)
        executed = self._try_execute(ship, commands, order, aaf_bonus)
        if executed:
            ship = gs.get_ship_by_id(ship.id)
            gs.add_log(f"[AI] {ship.name} moved to ({ship.x:.0f},{ship.y:.0f})")
        self._resolve_ram(gs.get_ship_by_id(ship.id), start)
        self._consider_boarding(gs.get_ship_by_id(ship.id))

        tc.mark_ship_moved(ship.id)

    def _ram_candidate(self, ship: Ship):
        """(net VP, target) of the best ram from here (s.12): an enemy dead
        ahead on the straight All Ahead Full line (lateral offset within the
        two bases) and within the move even with the lowest bonus roll, its
        `ram_vp` at the chance of passing the ram's Leadership test (1D6 / 2D6 /
        3D6 by size). None if nothing is worth ramming or ramming is off."""
        from .ai_hazards import ram_vp, p_sum_at_most
        from .combat import ram_ld_dice
        from .movement import aaf_bonus_dice
        if self.difficulty == "very_easy" or not getattr(self.gs, "rule_ramming", False):
            return None
        reach = (ship.speed or 0) + aaf_bonus_dice(ship)       # every die a 1
        h = math.radians(ship.heading)
        best = None
        for e in self._live_enemies():
            dx, dy = e.x - ship.x, e.y - ship.y
            along = dx * math.cos(h) + dy * math.sin(h)
            side = abs(-dx * math.sin(h) + dy * math.cos(h))
            if along <= 0 or along - e.base_radius > reach or \
                    side > ship.base_radius + e.base_radius:
                continue
            n = ram_ld_dice(ship.ship_type, e.ship_type, e, self.gs)
            p = p_sum_at_most(n, ship.leadership) if "goffs" not in ship.special_rules else 1.0
            v = p * ram_vp(ship, e, self.gs)
            if v > 0 and (best is None or v > best[0]):
                best = (v, e)
        return best

    def _declare_ram(self, ship: Ship) -> None:
        """On All Ahead Full, before the speed roll: declare a ram on the best
        target dead ahead and take the Leadership test (s.12; 8 h)."""
        from .combat import ram_ld_dice
        cand = self._ram_candidate(ship)
        if cand is None:
            return
        target = cand[1]
        n = ram_ld_dice(ship.ship_type, target.ship_type, target, self.gs)
        from .actions import declare_ram
        if declare_ram(self.gs, self.dice, ship.id, target.id):
            self.gs.add_log(f"[AI] {ship.name} declares a ram on {target.name}")
        else:
            self.gs.add_log(f"[AI] {ship.name} ram on {target.name} fails its Leadership "
                            f"test ({n}D6)")

    def _resolve_ram(self, ship: Optional[Ship], start) -> None:
        """After the move: a declared ram connects if the path touched the
        target's base (combat.resolve_ram); then it is cleared."""
        if ship is None or not ship.ramming_target_id:
            return
        target = self.gs.get_ship_by_id(ship.ramming_target_id)
        from .actions import resolve_declared_ram
        if resolve_declared_ram(self.gs, self.dice, ship.id, start) and target is not None:
            self.gs.add_log(f"[AI] {ship.name} rams {target.name}!")

    def _boarding_gain(self, ship: Ship, enemy: Ship) -> float:
        """A boarding action's expected VP (ai_hazards.boarding_vp) less what the
        ship gives up: it may not fire or launch ordnance this turn (s.32),
        worth its guns' value (`ai_rerolls.firepower_swing`)."""
        from .ai_hazards import boarding_gain
        return boarding_gain(ship, enemy, self.gs)

    def _consider_boarding(self, ship: Optional[Ship]) -> None:
        """To do 8 h: after moving, declare a boarding action against the enemy
        in base contact where it is worth most, when its value beats the fire
        given up. Only with the boarding rule on (owner)."""
        gs = self.gs
        if (ship is None or self.difficulty == "very_easy" or not getattr(gs, "rule_boarding", False)
                or ship.has_boarded or ship.is_grappled or ship.is_destroyed):
            return
        from .boarding import ships_in_base_contact
        best = None
        for e in self._live_enemies():
            if e.status in ("drifting_hulk", "burning_hulk") or not ships_in_base_contact(ship, e):
                continue
            from .star_forts import boarding_forbidden
            if boarding_forbidden(ship, e):
                continue                  # a star fort: only a space hulk boards it
            g = self._boarding_gain(ship, e)
            if g > 0 and (best is None or g > best[0]):
                best = (g, e)
        if best is None:
            return
        from .actions import declare_boarding
        declare_boarding(gs, ship.id, best[1].id)
        gs.add_log(f"[AI] {ship.name} declares a boarding action against {best[1].name} "
                   f"(worth about {best[0]:.0f} VP)")

    def _try_execute(self, ship: Ship, commands: List[MoveCommand],
                     order: str, aaf_bonus: int) -> bool:
        """Attempt to execute commands; fall back to simpler moves if invalid."""
        gs = self.gs
        kwargs = dict(
            special_order=order, aaf_bonus=aaf_bonus,
            blast_markers=gs.get_blast_markers(),
            table_width=gs.table_width, table_height=gs.table_height,
        )

        def execute(result, cmds) -> bool:
            # The move, the ordnance it ran into (s.15: as each ship moves, as
            # for a human's move), the asteroid / warp rift / cloud tests (s.39)
            # and its staged-move count (actions.apply_move, shared with the window)
            from .actions import apply_move
            apply_move(gs, self.dice, ship, result, cmds,
                       order == SpecialOrder.ALL_AHEAD_FULL.value, contacts=self.contacts_fn)
            return True

        r = validate_movement(ship, commands, **kwargs)
        if r.valid:
            return execute(r, commands)

        # Blast markers shortened the move: go straight ahead as far as allowed
        if r.crossed_blast_markers and r.max_allowed > 0:
            cb = [MoveCommand("forward", r.max_allowed)]
            rb = validate_movement(ship, cb, **kwargs)
            if rb.valid:
                return execute(rb, cb)

        # Fallback: straight forward at half speed
        min_spd, max_spd = get_effective_speed(ship, order, aaf_bonus)
        dist = max(min_spd, max_spd / 2)
        c2 = [MoveCommand("forward", dist)]
        r2 = validate_movement(ship, c2, **kwargs)
        if r2.valid:
            return execute(r2, c2)

        # Last resort: minimum speed
        if min_spd > 0:
            c3 = [MoveCommand("forward", min_spd)]
            r3 = validate_movement(ship, c3, **kwargs)
            if r3.valid:
                return execute(r3, c3)

        return False

    @_scored_on_snapshot
    def _plan_move_toward(self, ship: Ship, enemy: Ship,
                          order: str, aaf_bonus: int) -> List[MoveCommand]:
        """Choose the move worth most against `enemy` (the move score below)
        among the candidates of `_move_candidates` (To do 11 a: an even grid
        plus target-directed goals)."""
        if "eldar_mms" in ship.special_rules:
            moves = self._eldar_moves(ship, enemy, order, aaf_bonus)
            if moves:
                sc, cmds, src = max(moves, key=lambda t: t[0])
                self._last_move_source = src
                return cmds
        if order == SpecialOrder.COME_TO_NEW_HEADING.value:
            # only legal moves: an illegal choice fell back to a straight move
            # at full speed, which could leave the table
            from .movement import validate_movement as _vm
            bms = self.gs.get_blast_markers()
            ctnh = [t for t in self._ctnh_moves(ship, enemy)
                    if _vm(ship, t[1], order, aaf_bonus, bms, self.gs.table_width,
                           self.gs.table_height).valid]
            if ctnh:
                sc, cmds, src = max(ctnh, key=lambda t: t[0])
                self._last_move_source = src
                return cmds
        best_cmds: Optional[List[MoveCommand]] = None
        # -inf, not -1: when every move scores below -1 (a ship cornered and
        # out-gunned) the fallback below, straight ahead, could leave the table
        best_score = float("-inf")
        best_src = None
        scored = []
        candidates = list(self._move_candidates(ship, enemy, order, aaf_bonus)) \
            + self._orbit_candidates(ship, order, aaf_bonus)
        if self.difficulty == "easy":
            # Easy has no minimax, but it still tries each strategy's first
            # move and lets the existing move score compare it with the normal
            # candidates (To do 34).
            for cand, strategy in self._strategy_moves(ship, enemy, order, aaf_bonus):
                turn_deg, dist, turn_at, src = cand
                candidates.append((turn_deg, dist, turn_at,
                                   src if src else "strategy:" + strategy.name))
        if self.difficulty in ("easy", "normal", "hard", "expert", "master"):
            for cand, strategy in self._carried_strategy_move(
                    ship, enemy, order, aaf_bonus):
                candidates.append((cand[0], cand[1], cand[2],
                                   "strategy:" + strategy.name))
        for cand in candidates:
            turn_deg, dist, turn_at, src = cand
            score = self._move_score(ship, enemy, order, turn_deg, dist, turn_at)
            if src == "hulk orbit":
                score += self._orbit_gain(ship, enemy, order, score)
            scored.append((score, cand))
            if score > best_score:
                best_score, best_src = score, src
                best_cmds = self._move_cmds(ship, turn_deg, dist, turn_at)
        if scored and self.difficulty == "very_easy":
            # To do 11 i: Very easy picks by softmax on the move score (temperature
            # EASY_TEMPERATURE, judgement), so it errs like a person: usually a
            # good move, sometimes a worse one, never at random
            top = max(sc for sc, _c in scored)
            weights = [math.exp((sc - top) / self.EASY_TEMPERATURE) for sc, _c in scored]
            pick = game_random(self.gs).choices(range(len(scored)), weights=weights)[0]
            turn_deg, dist, turn_at, src = scored[pick][1]
            self._last_move_source = src + " (easy)"
            return self._move_cmds(ship, turn_deg, dist, turn_at)
        if scored and self.difficulty != "very_easy":
            # Refine the best few (To do 11 a, coarse-to-fine)
            valid = self._candidate_validator(ship, order, aaf_bonus)
            scored.sort(key=lambda x: -x[0])
            for sc, cand in scored[:3]:
                if not valid(*cand[:3]):
                    continue
                ref, rs = self._refine_move(ship, enemy, order, aaf_bonus, cand, sc, valid)
                if rs > best_score + 1e-9:
                    best_score, best_src = rs, ref[3] + " (" + cand[3] + ")"
                    best_cmds = self._move_cmds(ship, ref[0], ref[1], ref[2])
        self._last_move_source = best_src            # diagnostic (11 a e)
        if best_cmds is None:
            min_spd, max_spd = get_effective_speed(ship, order, aaf_bonus)
            return [MoveCommand("forward", max(min_spd, max_spd / 2))]
        if self.difficulty != "very_easy":
            best_cmds = self._with_orbit_turns(ship, enemy, order, aaf_bonus, best_cmds,
                                               best_score)
        if best_src and "strategy:" in str(best_src):
            name = str(best_src).split("strategy:", 1)[1].strip()
            name = name.split(")", 1)[0].strip()
            for candidate, strategy in (self._strategy_moves(ship, enemy, order, aaf_bonus)
                                        + self._carried_strategy_move(
                                            ship, enemy, order, aaf_bonus)):
                if strategy.name == name:
                    self._remember_strategy(ship, strategy)
                    break
        return best_cmds

    def _orbit_turn_cmd(self, x: float, y: float, heading: float, ship_id: str):
        """High orbit's free turn at (x, y) facing `heading` (core s.41): the
        full turn towards the gravity well's centre (45 degrees, or until it
        faces it) as a MoveCommand, or None outside a well."""
        from .optional_rules import high_orbit_planet
        from types import SimpleNamespace
        p = high_orbit_planet(SimpleNamespace(x=x, y=y, special_rules=[], id=ship_id))
        if p is None:
            return None
        want = math.degrees(math.atan2(p.y - y, p.x - x)) % 360
        diff = (want - heading + 180) % 360 - 180
        amt = min(45.0, abs(diff))
        if amt < 1.0:
            return None
        return MoveCommand("turn_left" if diff > 0 else "turn_right", amt)

    def _with_orbit_turns(self, ship: Ship, enemy: Ship, order: str, aaf_bonus: int,
                          cmds: List[MoveCommand], score: float) -> List[MoveCommand]:
        """High orbit's free turns in the AI's moves (core s.41): starting in a
        gravity well, the move is also planned from the free-turned heading
        (taken when it scores more); ending in one, the free end turn is added
        when the turned end scores more. Only legal moves (`validate_movement`)."""
        from .movement import validate_movement as _vm
        bms = self.gs.get_blast_markers()
        tw, th = self.gs.table_width, self.gs.table_height

        def legal(c):
            return _vm(ship, c, order, aaf_bonus, bms, tw, th).valid
        start = self._orbit_turn_cmd(ship.x, ship.y, ship.heading, ship.id)
        if start is not None and not (ship.distance_moved_this_turn or 0):
            signed = start.value if start.action == "turn_left" else -start.value
            probe = _dc_replace(ship, heading=(ship.heading + signed) % 360)
            for cand in self._move_candidates(probe, enemy, order, aaf_bonus):
                turn_deg, dist, turn_at, _src = cand
                sc = self._move_score(probe, enemy, order, turn_deg, dist, turn_at)
                if sc > score + 1e-9:
                    c2 = [start] + self._move_cmds(probe, turn_deg, dist, turn_at)
                    if legal(c2):
                        score, cmds = sc, c2
                        self._last_move_source = "high orbit free turn"
        r = _vm(ship, cmds, order, aaf_bonus, bms, tw, th)
        if not r.valid:
            return cmds
        end = self._orbit_turn_cmd(r.final_x, r.final_y, r.final_heading, ship.id)
        if end is None:
            return cmds
        signed = end.value if end.action == "turn_left" else -end.value
        at = _dc_replace(ship, x=r.final_x, y=r.final_y, heading=r.final_heading)
        turned = _dc_replace(at, heading=(r.final_heading + signed) % 360)
        if self._move_score(turned, enemy, order, 0.0, 0.01, None) > \
                self._move_score(at, enemy, order, 0.0, 0.01, None) + 1e-9:
            c2 = list(cmds) + [end]
            if legal(c2):
                return c2
        return cmds

    def rok_drift_choice(self, ship: Ship, distance: float) -> float:
        """A Rok's / Warsphere's All Ahead Full drift (roks.drift): the
        direction, of 16 around the compass (0 = keep its heading), whose end
        scores best by the move score (as the Eldar moves are scored: the ship
        placed where it ends); the human's "Auto" takes the same."""
        from .roks import DRIFT_TURN_CM
        enemy = self._nearest_enemy(ship)
        if enemy is None:
            return ship.heading
        best, best_d = None, ship.heading
        r = self.gs.table_width, self.gs.table_height
        from .disengage import check_off_table
        for k in range(16):
            d = (ship.heading + 22.5 * k) % 360
            end = Ship.from_dict(ship.to_dict())
            end.x = ship.x + distance * math.cos(math.radians(d))
            end.y = ship.y + distance * math.sin(math.radians(d))
            if distance >= DRIFT_TURN_CM:
                end.heading = d
            if check_off_table(end, r[0], r[1]):
                # drifting off the table disengages it (owner review C1, s.37)
                sc = self._off_table_score(ship, end.x, end.y, enemy)
            else:
                sc = self._move_score(end, enemy, SpecialOrder.ALL_AHEAD_FULL.value, 0.0,
                                      0.01, None)
            if best is None or sc > best + 1e-9:
                best, best_d = sc, d
        return best_d

    def _orbit_candidates(self, ship: Ship, order: str, aaf_bonus: int):
        """Staying put inside a friendly space hulk's gravity well (no need to
        move there) takes a stationary orbit round it (`space_hulks.set_orbits`)."""
        from .optional_rules import hulk_well
        from .space_hulks import is_hulk_ship
        if is_hulk_ship(ship):
            return []
        h = hulk_well(ship)
        if h is None or h.player != ship.player:
            return []
        min_spd, _mx = get_effective_speed(ship, order, aaf_bonus)
        return [(0.0, 0.0, None, "hulk orbit")] if min_spd <= 1e-9 else []

    def _orbit_gain(self, ship: Ship, enemy: Ship, order: str, now: float) -> float:
        """An orbiting ship is carried by its hulk's next move and may still
        make its own: the move score from where the hulk's straight move at
        its speed would carry it, over the score where it stands, discounted to
        next turn (`phase_weight(2)`). Judgement (To do 33): the hulk's next
        move is taken as straight ahead at its speed."""
        import dataclasses
        from .optional_rules import hulk_well
        from .ai_hazards import phase_weight
        h = hulk_well(ship)
        if h is None:
            return 0.0
        rad = math.radians(h.heading or 0.0)
        moved = dataclasses.replace(ship, x=ship.x + h.speed * math.cos(rad),
                                    y=ship.y + h.speed * math.sin(rad))
        later = self._move_score(moved, enemy, order, 0.0, 0.0, None)
        return max(0.0, later - now) * phase_weight(2)

    def _tyranid_instinct_next_turn(self, ship: Ship, x: float, y: float,
                                    heading: float, enemy: Ship) -> float:
        """Value the move's effect on next turn's Tyranid instinct chart.

        The gain is the next-turn best free move minus the move prescribed by
        Instinctive Behaviour, computed in the move-score's FP units and
        discounted as a next-turn hit. Synapse creatures and controlled units
        have no instinct move, so they add no term.
        """
        from .ai_hazards import _state_stamp, phase_weight
        from .movement import aaf_bonus_dice
        from .tyranids import (instinct, instinct_commands, instinct_of,
                               is_synapse_creature)

        if "tyranid" not in ship.special_rules or is_synapse_creature(ship):
            return 0.0
        if instinct_of(self.gs, ship) is None:
            return 0.0

        key = (_state_stamp(self.gs), ship.id, round(x, 1), round(y, 1),
               round(heading, 1), enemy.id)
        cache = self.__dict__.setdefault("_tyranid_instinct_next_cache", {})
        if key in cache:
            return cache[key]
        if len(cache) > 500:
            cache.clear()

        future = _dc_replace(ship, x=x, y=y, heading=heading)
        future_enemy = self._nearest_enemy(future)
        if future_enemy is None:
            cache[key] = 0.0
            return 0.0

        free = max((self._move_score(
            future, future_enemy, "", *candidate[:3],
            _ignore_tyranid_next=True)
            for candidate in self._move_candidates(future, future_enemy, "", 0)),
            default=0.0)

        act = instinct(self.gs, future)
        order = act.get("order") or ""
        aaf = (int(round(3.5 * aaf_bonus_dice(future)))
               if order == "all_ahead_full" else 0)
        forced_commands = instinct_commands(
            self.gs, future, order, aaf, act=act)
        if forced_commands:
            turn = sum(c.value for c in forced_commands
                       if c.action == "turn_left") - sum(
                           c.value for c in forced_commands
                           if c.action == "turn_right")
            dist = sum(c.value for c in forced_commands
                       if c.action == "forward")
            first = (forced_commands[0].value
                     if (forced_commands and
                         forced_commands[0].action == "forward" and
                         len(forced_commands) > 1)
                     else 0.0)
            forced = self._move_score(
                future, future_enemy, order, turn, dist, first,
                _ignore_tyranid_next=True)
        else:
            forced = max((self._move_score(
                future, future_enemy, order, *candidate[:3],
                _ignore_tyranid_next=True)
                for candidate in self._move_candidates(
                    future, future_enemy, order, aaf)),
                default=free)

        gain = max(0.0, free - forced) * phase_weight(2)
        cache[key] = gain
        return gain

    def _move_score(self, ship: Ship, enemy: Ship, order: str, turn_deg: float,
                    dist: float, turn_at: Optional[float], end=None, path=None,
                    _ignore_tyranid_next: bool = False) -> float:
        """The move score of one candidate: guns that bear on the target (0.3
        of those on the nearest enemy), minus hazards and flagship danger on
        the way, exposure, carrier exposure, plus screening and explosions.
        `end` (x, y, heading) and `path` [(x, y), ...]: a move of another shape
        (an Eldar ship's two legs) given whole, instead of simulated."""
        if end is not None:
            fx, fy, fh = end
        else:
            fx, fy, fh = self._simulate_final_pos(ship, turn_deg, dist, turn_at)
        r = ship.base_radius
        from .low_orbit import bounds_for, in_low_orbit
        bx0, by0, bx1, by1 = bounds_for(ship.y, self.gs.table_width, self.gs.table_height)
        if fx - r < bx0 or fy - r < by0 or fx + r > bx1 or fy + r > by1:
            if in_low_orbit(ship):
                return self._low_orbit_exit_score(ship, fx, fy, enemy)
            return self._off_table_score(ship, fx, fy, enemy)
        if path is None:
            path = self._simulate_path(ship, turn_deg, dist, turn_at)
        trap = self._edge_trap_penalty(ship, fx, fy, fh, enemy)
        terms = [-trap + self._arc_score(ship, fx, fy, fh, enemy)
                 - self._position_penalty(fx, fy, ship, path, order, enemy)]
        near = getattr(self, "_move_nearest", None)
        if near is not None and near.id != enemy.id:
            terms.append(0.3 * self._arc_score(ship, fx, fy, fh, near))
        terms.extend((
            self.COVERAGE_WEIGHT * self._mount_coverage(ship, fx, fy, fh, enemy),
            self._kite_bonus(ship, fx, fy, fh, enemy),
            -self._exposure_penalty(ship, fx, fy, fh, enemy),
            -self._carrier_exposure(ship, fx, fy, enemy),
            -self._teleport_exposure(ship, fx, fy, enemy),
            self._teleport_reach(ship, fx, fy, enemy, order),
            self._boarding_reach(ship, fx, fy, enemy),
            self._screen_bonus(ship, fx, fy, fh, enemy),
            self._explosion_term(ship, fx, fy, enemy),
            self._fire_ship_term(ship, fx, fy, enemy),
            self._disengage_spot(ship, fx, fy, fh, enemy),
            self._objective_term(ship, fx, fy, enemy),
            self._rescue_escape(ship, fx, fy, enemy),
            self._breakthrough(ship, fx, fy, enemy),
            self._convoy_run(ship, fx, fy, enemy),
            self._bombard_approach(ship, fx, fy, enemy),
            self._planet_term(ship, fx, fy, enemy, fh),
            self._macharia_approach(ship, fx, fy, fh, enemy),
            self._coherency_term(ship, fx, fy, enemy),
            self._massed_turret_term(ship, fx, fy, enemy),
            self._buff_term(ship, fx, fy, enemy),
            self._dock_term(ship, fx, fy, enemy),
            -self._minefield_term(ship, fx, fy, enemy),
        ))
        if not _ignore_tyranid_next:
            terms.append(self._tyranid_instinct_next_turn(
                ship, fx, fy, fh, enemy))
        score = terms[0]
        for term in terms[1:]:
            score += term
        return score

    def _fire_ship_term(self, ship: Ship, x: float, y: float, target: Ship) -> float:
        """A fire ship (src/fire_ships.py): what detonating where it ends
        would be worth (`detonation_vp`, it may detonate after its move), in
        the planner's firepower units (as `_explosion_term`)."""
        if "fire_ship" not in ship.special_rules or self.difficulty == "very_easy":
            return 0.0
        from .fire_ships import detonation_vp, can_detonate
        if not can_detonate(ship):
            return 0.0
        vp = max(0.0, detonation_vp(self.gs, ship, x, y))
        # the way to its best detonation: at the enemy ship where one is worth
        # most, in proportion to the distance this move closes (as the
        # scenarios' exit terms, `_breakthrough`)
        cache = self.__dict__.setdefault("_fire_target", {})
        foes = self._live_enemies()
        key = (ship.id, round(ship.x, 1), round(ship.y, 1),
               tuple((e.id, round(e.x, 1), round(e.y, 1), e.hits_remaining,
                      len(e.critical_damage)) for e in foes))
        if key not in cache:
            if len(cache) > 500:
                cache.clear()
            best = (0.0, None)
            for e in foes:
                v = detonation_vp(self.gs, ship, e.x, e.y)
                if v > best[0]:
                    best = (v, (e.x, e.y))
            cache[key] = best
        best_v, at = cache[key]
        if at is not None:
            d0 = math.hypot(ship.x - at[0], ship.y - at[1])
            d1 = math.hypot(x - at[0], y - at[1])
            vp = max(vp, best_v * max(0.0, d0 - d1) / max(1.0, d0))
        return _move_vp_to_fp(vp, target, self.gs)

    def _minefield_term(self, ship: Ship, x: float, y: float, target: Ship) -> float:
        """Enemy minefields (Rulebook p.67): the expected VP their detection
        and mines take off the ship ending here (`ai_hazards.minefield_risk_vp`),
        in the planner's firepower units (as `_explosion_term`)."""
        if self.difficulty == "very_easy":
            return 0.0
        from .ai_hazards import minefield_risk_vp
        vp = minefield_risk_vp(ship, x, y, self.gs)
        if vp <= 0:
            return 0.0
        return _move_vp_to_fp(vp, target, self.gs)

    def _dock_term(self, ship: Ship, x: float, y: float, target: Ship) -> float:
        """Tormentor docking (Xenos p.12): ending in base contact with a
        friendly Tormentor lets the ship dock at its next turn's start; worth
        the docking value net of the turn of attacks it gives up
        (dark_eldar.dock_gain - ship_threat_vp, as ai_dock_wanted decides),
        in the planner's firepower units (as `_explosion_term`)."""
        if "dark_eldar" not in ship.special_rules or self.difficulty == "very_easy":
            return 0.0
        from .dark_eldar import is_tormentor, docked_to
        if is_tormentor(ship) or docked_to(ship) is not None:
            return 0.0
        margin = getattr(self.gs, "contact_margin_cm", 0.5) or 0.5
        near = [t for t in self.gs.get_ships()
                if is_tormentor(t) and t.player == ship.player and not t.is_destroyed
                and math.hypot(t.x - x, t.y - y) <= ship.base_radius + t.base_radius + margin]
        if not near:
            return 0.0
        memo = self.__dict__.setdefault("_dock_net", {})
        from .ai_hazards import _state_stamp
        key = (_state_stamp(self.gs), ship.id)
        if key not in memo:
            from .dark_eldar import dock_gain
            from .ai_hazards import ship_threat_vp
            memo[key] = dock_gain(self.gs, ship) - ship_threat_vp(ship, self.gs)
        net = memo[key]
        if net <= 0:
            return 0.0

        return _move_vp_to_fp(net, target, self.gs)

    def _buff_term(self, ship: Ship, x: float, y: float, enemy: Ship) -> float:
        """Owner: ships that help friends in range (Tyranid synapse, Tau
        tracking systems, Fleet Defence Turrets) move to cover as many friends
        as they can (`buffs.buff_value`: each friend newly in reach x its share
        of its points), weighed in VP against everything else in the score, so
        a spot that costs more (an asteroid field, exposure) isn't taken for
        it. Friends still to move stand at their planned ends (`_ships_at`).
        In move-score units."""
        if self.difficulty == "very_easy":
            return 0.0
        from .buffs import buff_kinds, buff_value
        if not buff_kinds(ship):
            return 0.0
        vp = buff_value(ship, x, y, self.gs.player_ships(self.player))
        if not vp:
            return 0.0

        return _move_vp_to_fp(vp, enemy, self.gs) if enemy is not None else vp

    MACHARIA_WEIGHT = 0.5    # judgement: the share of the points on the table the winning shot is worth

    def _macharia_approach(self, ship: Ship, x: float, y: float, h: float,
                           enemy: Ship) -> float:
        """Macharia's End: the Planet Killer heads for a firing position, the
        planet dead ahead within the overcharged shot's 60cm after its three
        charging moves (it can't turn while charging). Worth `MACHARIA_WEIGHT`
        x the points on the table at the firing position, in proportion to
        the way covered and how well it is aimed. In move-score units."""
        gs = self.gs
        if gs.scenario_mode != "macharia" or self.difficulty == "very_easy":
            return 0.0
        from .campaign_scenarios import planet_killer, macharia, OVERCHARGE_RANGE
        pk, pl = planet_killer(gs), macharia(gs)
        if pk is None or pl is None or ship.id != pk.id:
            return 0.0

        win = self.MACHARIA_WEIGHT * sum(s.points_value for s in gs.get_ships())
        unit = _move_fp_unit(enemy, gs) if enemy is not None else 1.0
        if unit <= 0:
            return 0.0
        rad = math.radians(h)
        dx, dy = pl.x - x, pl.y - y
        along = dx * math.cos(rad) + dy * math.sin(rad) - ship.base_radius
        lateral = abs(-dx * math.sin(rad) + dy * math.cos(rad))
        if along <= pl.radius:
            return -win / unit                 # past it or about to hit it
        aim = max(0.0, 1.0 - lateral / (pl.radius + 10.0))
        target = 0.5 * OVERCHARGE_RANGE        # judgement: a firing spot 30cm off
        d0 = max(0.0, math.hypot(pl.x - ship.x, pl.y - ship.y) - target)
        d1 = max(0.0, math.hypot(dx, dy) - target)
        progress = 1.0 if d1 <= 0 else max(0.0, d0 - d1) / max(1.0, d0)
        return win * (0.5 * progress + 0.5 * aim) / unit

    def _planet_objective_vp(self, ship: Ship) -> float:
        """What getting this ship into position over the planet is worth
        (Exterminatus! / Planetary Assault, judgement): an Exterminator the
        planet's share (its kill bonus: half the points on the table shared
        out) x the 4+ / 3+ chance; an assaulting ship two turns of its assault
        points."""
        from .planet_scenarios import is_exterminator, kill_bonus_vp, mode
        gs = self.gs
        if mode(gs) == "exterminatus" and is_exterminator(ship):
            need = next((int(r.split(":")[1]) for r in ship.special_rules
                         if r.startswith("exterminator:")), 4)
            return kill_bonus_vp(gs, ship) * (7 - need) / 6.0
        if mode(gs) == "planetary_assault" and ship.player == gs.scenario_attacker:
            return kill_bonus_vp(gs, ship)
        return 0.0

    def _planet_term(self, ship: Ship, x: float, y: float, enemy: Ship,
                     end_heading: Optional[float] = None) -> float:
        """Exterminatus! / Planetary Assault (low orbit, s.39), judgement:
        ships with a planet objective close on the gravity well in high orbit
        (in proportion to the way covered; they enter low orbit at the start
        of their next turn); in low orbit they end within reach of the planet
        edge (45cm for an Exterminator's roll, 30cm to assault) but never
        where the two falls before their next move (the enemy's turn start
        and their own) would take them off the planet edge, which costs the
        ship. In move-score units."""
        from .planet_scenarios import active as _pa, EXTERMINATUS_RANGE, ASSAULT_RANGE, mode
        from . import low_orbit as lo
        gs = self.gs
        if not _pa(gs) or self.difficulty == "very_easy":
            return 0.0
        from .ai_hazards import ship_value
        units = _move_fp_unit(enemy, gs)
        if units <= 0:
            return 0.0
        goal = self._planet_objective_vp(ship)
        if lo.in_low_orbit(ship):
            pl = lo.planet(gs)
            fall = lo.FALL.get(pl.phenomenon_type, 8.0) if pl else 8.0
            d = lo.planet_edge_y() - y
            if d <= lo.GRIP + 2 * fall:
                # It falls at the start of the enemy's turn and its own, then
                # moves: it must survive those falls and still be able to
                # climb clear of the next two (away from the planet is -y; a
                # ship turns at most its turn angle a move, so its heading
                # decides how much it can climb)
                h = end_heading if end_heading is not None else ship.heading
                after = d - 2 * fall
                # Long run: a ship that can't out-climb two falls a round even
                # pointing straight away (it can turn there in two moves) only
                # sinks once inside the 45cm grip: it falls in the end unless
                # it can land first (escorts, transports)
                if (d <= lo.GRIP and ship.effective_speed <= 2 * fall
                        and not lo.lands(ship)):
                    return -1.5 * ship_value(ship, gs) / units
                if after - ship.base_radius <= 0:
                    return -2.0 * ship_value(ship, gs) / units
                ta = ship.turn_angle or 0
                spd = ship.effective_speed
                climb = max(0.0, max(-math.sin(math.radians(h + t)) * spd
                                     for t in (-ta, -ta / 2.0, 0.0, ta / 2.0, ta)))
                if after + climb - 2 * fall - ship.base_radius <= 0:
                    return -1.5 * ship_value(ship, gs) / units
            reach = EXTERMINATUS_RANGE if mode(gs) == "exterminatus" else ASSAULT_RANGE
            if goal > 0 and d <= reach:
                return goal / units
            if goal > 0:
                d0 = lo.planet_edge_y() - ship.y
                return 0.5 * goal * max(0.0, d0 - d) / max(1.0, d0) / units
            return 0.0
        if goal <= 0:
            return 0.0
        pl = lo.planet(gs)
        if pl is None:
            return 0.0
        well = pl.gravity_well_radius
        d0 = max(0.0, math.hypot(ship.x - pl.x, ship.y - pl.y) - well)
        d1 = max(0.0, math.hypot(x - pl.x, y - pl.y) - well)
        progress = 1.0 if d1 <= 0 else max(0.0, d0 - d1) / max(1.0, d0)
        return 0.5 * goal * progress / units

    def _low_orbit_exit_score(self, ship: Ship, x: float, y: float, enemy: Ship) -> float:
        """A move off the low orbit table's edge: landing (escorts and
        transports, off the planet edge: a Planetary Assault convoy ship scores
        that turn), returning to high orbit, or for a capital ship stopping
        at the planet edge (it falls off next turn). In move-score units."""
        from . import low_orbit as lo
        from .ai_hazards import ship_value
        gs = self.gs
        units = _move_fp_unit(enemy, gs)
        if units <= 0:
            return 0.0
        goal = self._planet_objective_vp(ship)
        if y + ship.base_radius > lo.planet_edge_y():
            if lo.lands(ship):
                from .planet_scenarios import assault_capacity, assault_point_vp, mode
                gain = (assault_capacity(ship) * assault_point_vp(gs)
                        if mode(gs) == "planetary_assault" and ship.player == gs.scenario_attacker
                        else 0.0)
                return (gain - 0.1 * ship_value(ship, gs)) / units
            return -2.0 * ship_value(ship, gs) / units
        return -goal / units

    def _edge_trap_penalty(self, ship: Ship, x: float, y: float, h: float,
                           enemy: Ship) -> float:
        """An end position from which every move next turn leaves the table
        (the minimum move straight on, or turning the full angle either way
        after the turning distance, all ending off it) is a disengage next
        turn: it costs what leaving loses (`_off_table_score` when that is
        negative) at `PHASE_DISCOUNT`. Burn Retros might save it, at its
        command check's odds, which isn't counted (judgement). Immobile and
        escorts (they turn anywhere) excepted. In move-score units."""
        if ship.ship_type == "escort" or "immobile" in ship.special_rules \
                or "in_low_orbit" in ship.special_rules \
                or "dark_eldar" in ship.special_rules:       # no minimum move there
            return 0.0
        from .movement import turn_distance
        gs = self.gs
        r = ship.base_radius
        lo = max(1.0, (ship.speed or 0) / 2.0)
        td = min(lo, turn_distance(ship))
        ta = math.radians(ship.turn_angle or 0)

        from .low_orbit import bounds_for
        bx0, by0, bx1, by1 = bounds_for(y, gs.table_width, gs.table_height)

        def off(px, py):
            return px - r < bx0 or py - r < by0 or px + r > bx1 or py + r > by1
        hr = math.radians(h)
        for turn in (0.0, ta, -ta):
            mx, my = x + td * math.cos(hr), y + td * math.sin(hr)
            h2 = hr + turn
            ex, ey = mx + (lo - td) * math.cos(h2), my + (lo - td) * math.sin(h2)
            if not off(mx, my) and not off(ex, ey):
                return 0.0
        leave = self._off_table_score(ship, x, y, enemy)
        from .ai_hazards import PHASE_DISCOUNT
        return max(0.0, -leave) * PHASE_DISCOUNT

    def _off_table_score(self, ship: Ship, x: float, y: float, enemy: Ship) -> float:
        """A move ending off the table disengages the ship (s.37: no test):
        worth what a sure disengage is (`disengage_gain` at a certain pass:
        the risk of staying avoided, less the 10% conceded and its guns), less
        what the scenario loses by it (`_objective_stake`), plus what the
        scenario gives for that edge (Convoy, Rescue, Line Breaker). Rescue's
        flagship off any other edge is destroyed. Before this, the move score
        priced an off-table end as if the ship were still there. In
        move-score units."""
        from .ai_hazards import disengage_gain, ship_value
        from .ai_rerolls import firepower_outcomes
        from .scenarios import off_table_destroyed
        gs = self.gs
        units = _move_fp_unit(enemy, gs)
        if units <= 0:
            return 0.0
        moved = _dc_replace(ship, x=x, y=y)
        if off_table_destroyed(gs, moved):
            return -2.0 * ship_value(ship, gs) / units
        cache = self.__dict__.setdefault("_leave_cache", {})
        from .ai_hazards import _state_stamp
        key = (_state_stamp(gs), ship.id, ship.hits_remaining)
        if key not in cache:
            if "immobile" in ship.special_rules:
                cache[key] = -1e6
            else:
                ev, outs = firepower_outcomes(ship, gs)
                cache[key] = disengage_gain(ship, gs, 12, ev, outs) - self._objective_stake(ship)
                # An escort leaving the table makes the rest of its squadron try
                # to disengage too (s.37; Necrons all phase out): the squadron's
                # leaving, each mate at its own test, not this ship's alone
                if ship.ship_type == "escort" and ship.squadron_id:
                    from .disengage import get_disengage_ld_modifiers
                    for m in gs.get_ships():
                        if (m.id == ship.id or m.squadron_id != ship.squadron_id
                                or m.player != ship.player or m.is_destroyed
                                or m.is_disengaged):
                            continue
                        ld = get_disengage_ld_modifiers(m, gs)["effective_ld"]
                        mev, mouts = firepower_outcomes(m, gs)
                        cache[key] += disengage_gain(m, gs, ld, mev, mouts) \
                            - self._objective_stake(m)
        # Only the scenario's own exit edge counts as its exit
        from .scenarios import exit_edge
        edge = exit_edge(gs, moved)
        if gs.scenario_mode == "navigate_storm":
            from .navigate_storm import via_exit_point
            exit_term = self._convoy_run(ship, x, y, enemy) if via_exit_point(gs, moved) else 0.0
        elif gs.scenario_mode in ("convoy_narrative", "gauntlet", "gauntlet_running"):
            from .convoy_narrative import exit_edge_for
            exit_term = self._convoy_run(ship, x, y, enemy) if edge == exit_edge_for(gs) else 0.0
        else:
            from .scenarios import defender_edge
            mine = defender_edge(gs)
            exit_term = ((self._rescue_escape(ship, x, y, enemy)
                          if gs.scenario_mode == "rescue" and edge == mine else 0.0)
                         + (self._breakthrough(ship, x, y, enemy)
                            if edge == (mine if gs.scenario_mode == "line_breaker" else "bottom")
                            else 0.0)
                         + (self._convoy_run(ship, x, y, enemy) if edge == "top" else 0.0))
        if exit_term > 0:
            return exit_term          # the scenario's own exit (scored by the scenario)
        return cache[key] / units

    from .scenarios import BOMBARD_WEIGHT  # noqa: E402 (judgement, shared)

    def bombard_point_vp(self) -> float:
        """Planet Strike (To do 7): a bombardment point in VP. The table runs
        from 6 (6+ to win) to 31 (an automatic win), so a point is about a
        25th of the game: judgement, `BOMBARD_WEIGHT` x the points on the
        table / 25."""
        from .scenarios import bombard_point_vp, table_points
        return bombard_point_vp(table_points(self.gs))

    def _bombard_hold_value(self, ship: Ship) -> float:
        """Planet Strike: an attacking ship in base contact with the planet
        that holds position all turn scores its remaining hits plus transport
        capacity. Its value in VP (0 when it can't)."""
        gs = self.gs
        if gs.scenario_mode != "planet_strike" or ship.player != gs.scenario_attacker:
            return 0.0
        from .scenarios import in_planet_contact, bombardment_points
        if not in_planet_contact(gs, ship):
            return 0.0
        return bombardment_points(gs, ship) * self.bombard_point_vp()

    def _bombard_approach(self, ship: Ship, x: float, y: float, enemy: Ship) -> float:
        """Planet Strike: the attacker's ships close on the planet; ending in
        base contact sets up next turn's bombardment (half its value,
        judgement), and short of it they gain in proportion to the way
        covered. In move-score units."""
        gs = self.gs
        if (gs.scenario_mode != "planet_strike" or ship.player != gs.scenario_attacker
                or self.difficulty == "very_easy"):
            return 0.0
        from .scenarios import strike_planet, bombardment_points
        pl = strike_planet(gs)
        if pl is None:
            return 0.0

        reach = pl.radius + ship.base_radius + 0.2
        d0 = max(0.0, math.hypot(ship.x - pl.x, ship.y - pl.y) - reach)
        d1 = max(0.0, math.hypot(x - pl.x, y - pl.y) - reach)
        full = 0.5 * bombardment_points(gs, ship) * self.bombard_point_vp()
        progress = 1.0 if d1 <= 0 else max(0.0, d0 - d1) / max(1.0, d0)
        return _move_vp_to_fp(full * progress, enemy, gs)

    CONVOY_RUN_WEIGHT = 0.5      # judgement: the share of its points a convoy ship saves by escaping

    def _exit_value(self, ship: Ship) -> float:
        """VP a ship gains by leaving off the top edge (the scenario's exit):
        Convoy's convoy ships (100 + `CONVOY_RUN_WEIGHT` x their points);
        Blockade Run's attackers (their points, a quarter if crippled, less
        the 10% the enemy still scores for a disengaged ship)."""
        gs = self.gs
        from .scenarios import is_convoy, transport, defender
        if gs.scenario_mode == "convoy_matched":
            if ship.player == defender(gs) and is_convoy(ship) and transport(ship) > 0:
                return 100.0 + self.CONVOY_RUN_WEIGHT * ship.points_value
            return 0.0
        if gs.scenario_mode in ("blockade_run", "daemon_blockade") and ship.player == gs.scenario_attacker:
            p = ship.points_value
            return (p // 4 if ship.damage_crippled else p) - 0.1 * p
        if gs.scenario_mode == "navigate_storm":
            from .navigate_storm import exit_value
            return exit_value(gs, ship)
        if gs.scenario_mode in ("convoy_narrative", "gauntlet", "gauntlet_running"):
            from .convoy_narrative import exit_value as _cn_exit_value
            return _cn_exit_value(gs, ship)
        return 0.0

    def _convoy_run(self, ship: Ship, x: float, y: float, enemy: Ship) -> float:
        """Convoy (To do 7): a convoy ship moving off the attacker's long edge
        (the top) gives the defender 100 VP and saves its own points, so its
        moves gain 100 + `CONVOY_RUN_WEIGHT` x its points in proportion to the
        way covered towards that edge, all of it for leaving there. In
        move-score units."""
        gs = self.gs
        if self.difficulty == "very_easy":
            return 0.0
        g = self._exit_value(ship)
        if g <= 0:
            return 0.0

        if gs.scenario_mode == "navigate_storm":
            # Navigate the Storm: the exit point on the right edge
            from .navigate_storm import exit_progress
            return _move_vp_to_fp(g * exit_progress(gs, ship, x, y), enemy, gs)
        if gs.scenario_mode in ("convoy_narrative", "gauntlet", "gauntlet_running"):
            # the short edge opposite the entry point
            from .convoy_narrative import exit_edge_for
            w = gs.table_width
            if exit_edge_for(gs) == "right":
                progress = 1.0 if x + ship.base_radius > w else \
                    max(0.0, x - ship.x) / max(1.0, w - ship.x)
            else:
                progress = 1.0 if x - ship.base_radius < 0 else \
                    max(0.0, ship.x - x) / max(1.0, ship.x)
            return _move_vp_to_fp(g * progress, enemy, gs)
        h = gs.table_height
        if y + ship.base_radius > h:
            progress = 1.0
        else:
            progress = max(0.0, y - ship.y) / max(1.0, h - ship.y)
        return _move_vp_to_fp(g * progress, enemy, gs)

    BREAKTHROUGH_WEIGHT = 0.5    # judgement: winning Line Breaker ~ half the points on the table

    def _breakthrough(self, ship: Ship, x: float, y: float, enemy: Ship) -> float:
        """Line Breaker (To do 7): once every defence platform is destroyed the
        attacker wins by moving a capital ship off the defender's long edge
        (chosen at set-up, `scenarios.defender_edge`), so its capital ships gain `BREAKTHROUGH_WEIGHT` x the points
        on the table in proportion to the way covered towards it, all of it
        for a move that leaves the table there. In move-score units."""
        gs = self.gs
        if (gs.scenario_mode not in ("line_breaker", "chance_encounter")
                or ship.player != gs.scenario_attacker
                or ship.ship_type == "escort" or self.difficulty == "very_easy"):
            return 0.0
        from .scenarios import is_platform, defender, chance_flagship
        if gs.scenario_mode == "chance_encounter":
            # Chance Encounter: the flagship (uncrippled) and one more capital
            # ship off the defender's long edge win
            flag = chance_flagship(gs)
            if flag is None or flag.damage_crippled:
                return 0.0
        elif any(not s.is_destroyed for s in gs.get_ships()
                 if s.player == defender(gs) and is_platform(s)):
            return 0.0
        win = self.BREAKTHROUGH_WEIGHT * sum(s.points_value for s in gs.get_ships())
        from .scenarios import defender_edge
        if gs.scenario_mode == "line_breaker" and defender_edge(gs) == "top":
            H = gs.table_height
            progress = 1.0 if y + ship.base_radius > H else \
                max(0.0, y - ship.y) / max(1.0, H - ship.y)
        else:
            progress = 1.0 if y - ship.base_radius < 0 else \
                max(0.0, ship.y - y) / max(1.0, ship.y)
        return _move_vp_to_fp(win * progress, enemy, gs)

    def _rescue_escape(self, ship: Ship, x: float, y: float, enemy: Ship) -> float:
        """Rescue (To do 7): the sabotaged flagship can only disengage by
        moving off the defender's short edge (`scenarios.defender_edge`), so when leaving is worth
        it (disengage_gain with a sure pass: the risk of staying, its doubled
        value, against the 10% conceded) the move gains that much in
        proportion to the way covered towards the edge. In move-score units."""
        gs = self.gs
        if (gs.scenario_mode != "rescue" or self.difficulty == "very_easy"
                or ship.id != (gs.scenario_state or {}).get("flagship")):
            return 0.0
        from .ai_hazards import disengage_gain
        from .ai_rerolls import firepower_outcomes
        cache = self.__dict__.setdefault("_rescue_cache", {})
        key = (ship.id, gs.turn_number, ship.hits_remaining)
        if key not in cache:
            ev, outs = firepower_outcomes(ship, gs)
            cache[key] = max(0.0, disengage_gain(ship, gs, 12, ev, outs))
        g = cache[key]
        if g <= 0:
            return 0.0
        from .scenarios import defender_edge
        if defender_edge(gs) == "right":
            W = gs.table_width
            progress = max(0.0, x - ship.x) / max(1.0, W - ship.x)
        else:
            progress = max(0.0, ship.x - x) / max(1.0, ship.x)
        return _move_vp_to_fp(g * progress, enemy, gs)

    from .scenarios import OBJECTIVE_POINT_WEIGHT  # noqa: E402 (judgement, shared)
    OBJECTIVE_DENIAL = 0.5         # judgement: contesting an enemy-held marker

    def objective_point_vp(self) -> float:
        """Domination (To do 7): an objective point in VP. The game is won on
        points, 10 ending it, so a point is a tenth of the game: judgement,
        `OBJECTIVE_POINT_WEIGHT` x the points on the table / (2 x 10)."""
        from .scenarios import domination_point_vp, table_points
        return domination_point_vp(table_points(self.gs))

    def _objective_stake(self, ship: Ship) -> float:
        """Domination (To do 7): what leaving the table gives up in VP terms,
        (Line Breaker: an attacking capital ship's share of the breakthrough),
        the objective points this ship would help score for the rest of the
        game: its share of the markers (markers / our ships on the table, at
        most 1) for each of our turns left (to the turn limit, or until a
        player could reach 10 at that rate), at `objective_point_vp`.
        Judgement, first form."""
        from .scenarios import objectives, points, DOMINATION_TARGET, is_convoy, defender
        gs = self.gs
        if gs.scenario_mode in ("blockade_run", "daemon_blockade") and ship.player == gs.scenario_attacker:
            return max(0.0, self._exit_value(ship))  # leaving by a test gives up the bonus
        if gs.scenario_mode == "gauntlet_running" and ship.player == defender(gs) \
                and is_convoy(ship):
            # Running Battle: the convoy's capacity counts only on the table
            from .convoy_narrative import capacity_vp
            from .scenarios import transport
            return capacity_vp(gs) * transport(ship) + ship.points_value
        if gs.scenario_mode in ("navigate_storm", "convoy_narrative", "gauntlet"):
            return max(0.0, self._exit_value(ship))  # only the exit counts
        if gs.scenario_mode == "macharia" and ship.player != gs.scenario_attacker:
            # Macharia's End: each Imperial ship leaving gives up its share of
            # stopping the Planet Killer
            mine = [s for s in gs.get_ships() if s.player == ship.player
                    and not s.is_destroyed and not s.is_disengaged]
            return (self.MACHARIA_WEIGHT * sum(s.points_value for s in gs.get_ships())
                    / max(1, len(mine)))
        if gs.scenario_mode in ("exterminatus", "planetary_assault", "craftworld_assault"):
            # The planet battles: the defender gives up its share of stopping
            # the attack (half the points on the table shared out, judgement);
            # an attacker with a planet objective gives that up
            if ship.player != gs.scenario_attacker:
                mine = [s for s in gs.get_ships() if s.player == ship.player
                        and not s.is_destroyed and not s.is_disengaged
                        and "immobile" not in s.special_rules]
                return (0.5 * sum(s.points_value for s in gs.get_ships())
                        / max(1, len(mine)))
            return self._planet_objective_vp(ship)
        if (gs.scenario_mode == "convoy_matched" and is_convoy(ship)
                and ship.player == defender(gs)):
            # Convoy: leaving except off the attacker's edge counts as destroyed, +50
            return 100.0 + ship.points_value + 50.0
        if gs.scenario_mode == "planet_strike" and ship.player != gs.scenario_attacker:
            # Planet Strike: the attacker wins outright by holding the field, so
            # each defending ship leaving gives up its share of keeping it
            mine = [s for s in gs.get_ships() if s.player == ship.player
                    and not s.is_destroyed and not s.is_disengaged
                    and "immobile" not in s.special_rules]
            return (self.BOMBARD_WEIGHT * sum(s.points_value for s in gs.get_ships())
                    / max(1, len(mine)))
        if (gs.scenario_mode == "line_breaker" and ship.player == gs.scenario_attacker
                and ship.ship_type != "escort"):
            # Line Breaker: the attacker wins only by breaking through with a
            # capital ship, so each one leaving gives up its share of that
            caps = [s for s in gs.get_ships() if s.player == ship.player
                    and s.ship_type != "escort" and not s.is_destroyed
                    and not s.is_disengaged]
            return (self.BREAKTHROUGH_WEIGHT * sum(s.points_value for s in gs.get_ships())
                    / max(1, len(caps)))
        objs = objectives(self.gs)
        if not objs or self.gs.scenario_mode != "domination":
            return 0.0
        ours = [s for s in self.gs.get_ships() if s.player == self.player
                and not s.is_destroyed and not s.is_disengaged]
        share = min(1.0, len(objs) / max(1, len(ours)))
        lead = max(points(self.gs).values())
        left = math.ceil((DOMINATION_TARGET - lead) / max(1.0, len(objs) / 2.0))
        if self.gs.turn_limit:
            left = min(left, max(0, (self.gs.turn_limit - self.gs.turn_number) // 2 + 1))
        return share * max(0, left) * self.objective_point_vp()

    def _objective_term(self, ship: Ship, x: float, y: float, enemy: Ship) -> float:
        """Domination (To do 7): we score at the end of our own turn for every
        marker we control then, so this ship's end position is worth the
        markers it wins us (alone in range, or the only side there) plus
        `OBJECTIVE_DENIAL` of each enemy-held marker it contests (the enemy
        scores at the end of its turn, after it moves: judgement). Ships still
        to move stand at their planned ends (the coordination pass). A small
        pull towards the nearest marker we don't hold, within two moves, gives
        ships out of reach a direction. In move-score units (VP / FP_HITS x the
        target's value a hit)."""
        from .scenarios import objectives, controller, CONTROL_RANGE

        objs = objectives(self.gs)
        if not objs or self.gs.scenario_mode != "domination":
            return 0.0
        ships = [s for s in self.gs.get_ships() if s.id != ship.id]
        moved = _dc_replace(ship, x=x, y=y)
        gain = 0.0
        pull = 0.0
        reach = 2.0 * max(1.0, ship.speed or 0) + CONTROL_RANGE
        for m in objs:
            before = controller(self.gs, m, ships)
            after = controller(self.gs, m, ships + [moved])
            if after == self.player and before != self.player:
                gain += 1.0
            elif before == 3 - self.player and after is None:
                gain += self.OBJECTIVE_DENIAL
            if before != self.player:
                d = math.hypot(m[0] - x, m[1] - y)
                if CONTROL_RANGE < d < reach:
                    pull = max(pull, 0.25 * (1.0 - (d - CONTROL_RANGE) / reach))
        vp = (gain + pull) * self.objective_point_vp()
        return _move_vp_to_fp(vp, enemy, self.gs)

    def _disengage_spot(self, ship: Ship, x: float, y: float, h: float, enemy: Ship) -> float:
        """To do 11 a goal 3 / 11 c (disengaging): the test is taken at the end
        of this move (s.37), so a ship likely to try it values end positions
        where the test is easier (+3 for a celestial phenomenon within 15cm, +1
        per blast marker within 5cm, -1 per enemy and enemy ordnance marker within
        15cm) and the risk of staying is what it is from there: the move gains
        max(0, disengage_gain) at the end position, in move-score units (FP_HITS
        hits a point at the target's value a hit). Only for ships that could
        gain by trying from somewhere (checked at the current position with
        the best modifier, +3), and not escorts in a squadron (they test
        together) or ships already made to flee."""
        from .ai_hazards import disengage_gain
        from .ai_rerolls import firepower_outcomes
        from .disengage import get_disengage_ld_modifiers, _ftl_blocked
        if self.difficulty == "very_easy" or ship.must_flee or ship.status != "active":
            return 0.0
        if ship.ship_type == "escort" and ship.squadron_id:
            return 0.0
        gs = self.gs
        cache = self.__dict__.setdefault("_dis_cache", {})
        key = (ship.id, gs.turn_number, ship.hits_remaining)
        if key not in cache:
            ok = False
            if not _ftl_blocked(ship, gs):
                ev, outs = firepower_outcomes(ship, gs)
                best_ld = min(10, get_disengage_ld_modifiers(ship, gs)["effective_ld"] + 3)
                ok = disengage_gain(ship, gs, best_ld, ev, outs) > 0
                cache[key] = (ok, ev, outs)
            else:
                cache[key] = (False, 0.0, None)
        ok, ev, outs = cache[key]
        if not ok:
            return 0.0
        moved = _dc_replace(ship, x=x, y=y, heading=h)
        ld = get_disengage_ld_modifiers(moved, gs)["effective_ld"]
        g = disengage_gain(moved, gs, ld, ev, outs)
        if g <= 0:
            return 0.0
        return _move_vp_to_fp(g, enemy, gs)

    COVERAGE_WEIGHT = 0.5    # judgement: a mount busy on another enemy vs the target
    COHERENCY_WEIGHT = 3.0   # judgement: out of formation (s.8) loses squadron orders,
                             # combined fire and launches, and must rejoin at once
    def _move_reach(self, ship: Ship) -> float:
        """How far a ship can move this phase: its normal speed; an Eldar (MMS)
        ship its two legs at their best speed."""
        from . import eldar
        speeds = eldar.ship_speeds(ship) if "eldar_mms" in (ship.special_rules or []) else None
        if speeds:
            return 2.0 * max(speeds)
        return get_effective_speed(ship, ship.special_order or "")[1]

    def _coherency_term(self, ship: Ship, fx: float, fy: float,
                        enemy: Optional[Ship] = None) -> float:
        """Squadron coherency (s.8): each member within 15cm of another, and a
        ship out of formation "must move to restore squadron coherency as soon as
        possible". An end more than 15cm from every other member pays
        COHERENCY_WEIGHT, more the further it is (judgement). Base contact is
        priced by armament (owner): a member carrying ordnance gains what its
        load adds to a combined wave / salvo of the same ordnance with the
        mates in its contact chain, against the target's turrets
        (`formations.marginal_gain`, exact turret maths), half while unloaded
        (a Reload Ordnance away, judgement); gun-only ships gain nothing from
        contact. Members still to move stand at their planned ends
        (`_ships_at`). In move-score units."""
        if not ship.squadron_id:
            return 0.0
        mates = [s for s in self.gs.player_ships(self.player)
                 if s.squadron_id == ship.squadron_id and s.id != ship.id
                 and not s.is_destroyed and not s.is_disengaged]
        if not mates:
            return 0.0
        from .squadron import COHERENCY_RANGE
        # A mate still to move this phase can close the gap with its own move
        # (s.8: a ship out of formation moves to restore coherency), so the
        # first member to move isn't held to where the others stand now: its
        # distance counts less that mate's reach (To do 37: Eldar escorts, whose
        # long moves broke coherency with mates still to move, sailed off the
        # table instead, where no coherency is asked)
        moved = set(getattr(getattr(self, "tc", None), "ships_moved", None) or ())
        dists = [(max(0.0, math.hypot(m.x - fx, m.y - fy)
                      - (0.0 if m.id in moved else self._move_reach(m))), m) for m in mates]
        d, _m = min(dists, key=lambda t: t[0])
        term = 0.0
        if d > COHERENCY_RANGE:
            term -= self.COHERENCY_WEIGHT * (1.0 + (d - COHERENCY_RANGE) / COHERENCY_RANGE)
        if self.difficulty == "very_easy" or enemy is None:
            return term

        # Combining ordnance (s.15) needs a chain of base contact, and only the
        # same ordnance combines (owner: torpedoes with torpedoes, Impalers with
        # Impalers)
        from .formations import kinds_of, load, marginal_gain

        best = 0.0
        for kind in kinds_of(ship):
            pool = [m for m in mates if load(m, kind)]
            chain = [(fx, fy, ship.base_radius)]
            joined = 0
            grew = True
            while grew and pool:
                grew = False
                for m in list(pool):
                    if any(math.hypot(m.x - cx, m.y - cy) <= m.base_radius + cr + 0.5
                           for cx, cy, cr in chain):
                        chain.append((m.x, m.y, m.base_radius))
                        pool.remove(m)
                        joined += load(m, kind)
                        grew = True
            if not joined:
                continue
            loaded = (ship.ordnance_loaded_torps if kind == "torpedo"
                      else ship.ordnance_loaded_craft)
            best = max(best, marginal_gain(ship, kind, joined, enemy, self.gs)
                       * (1.0 if loaded else 0.5))
        if best:
            term += _move_vp_to_fp(best, enemy, self.gs)
        return term

    def _massed_turret_term(self, ship: Ship, fx: float, fy: float,
                            enemy: Optional[Ship]) -> float:
        """Massed turrets (s.29): +1 turret per non-crippled friend in base
        contact, at most +3, for this ship and (if it isn't crippled) for each
        friend it touches; worth something only while enemy torpedoes, mines,
        bombers or assault boats can reach them (`formations.turret_value`;
        the commander's ship is left to `_screen_bonus`). Any armament gains
        this, gun escorts too. In move-score units."""
        if self.difficulty == "very_easy" or enemy is None:
            return 0.0
        from .formations import turret_value, attacking_ordnance_near
        if not attacking_ordnance_near(fx, fy, self.player, self.gs):
            return 0.0

        friends = [s for s in self.gs.player_ships(self.player)
                   if s.id != ship.id and not s.is_destroyed and not s.is_disengaged
                   and s.status == "active"]
        touch = [f for f in friends
                 if math.hypot(f.x - fx, f.y - fy) <= f.base_radius + ship.base_radius + 0.5]
        if not touch:
            return 0.0
        vp = min(3, sum(1 for f in touch if not f.is_crippled)) * turret_value(ship, fx, fy, self.gs)
        if not ship.is_crippled:
            vp += sum(turret_value(f, f.x, f.y, self.gs) for f in touch if not f.is_flagship)
        return _move_vp_to_fp(vp, enemy, self.gs)

    EASY_TEMPERATURE = 2.0   # judgement: Very easy's softmax temperature (move-score units)
    KITE_WEIGHT = 0.5        # judgement: the band bonus, a share of the guns that bear

    @staticmethod
    def _gun_reach(s: Ship) -> float:
        return max([w.get("range_cm") or 0 for w in s.weapons
                    if w.get("weapon_type") in ("battery", "lance")] or [0])

    def range_speed_edge(self, ship: Ship, enemy: Ship) -> bool:
        """To do 8 c: we out-range the enemy's guns and are at least as fast."""
        return (self._gun_reach(ship) > self._gun_reach(enemy)
                and (ship.effective_speed or 0) >= (enemy.effective_speed or 0))

    def _kite_bonus(self, ship: Ship, x: float, y: float, h: float, enemy: Ship) -> float:
        """To do 8 c (kiting): with a range and speed edge, an end position
        where our guns reach the target but its guns can't reach us even after
        its next move (distance in (its range + its speed, our range]) earns
        KITE_WEIGHT x the guns that bear there. No edge (a brawler such as the
        Slaughter): nothing, so it closes as before. Owner: not a hard rule;
        it adds to the move score's values."""
        if self.difficulty == "very_easy" or not self.range_speed_edge(ship, enemy):
            return 0.0
        d = math.hypot(enemy.x - x, enemy.y - y)
        theirs = self._gun_reach(enemy) + (enemy.effective_speed or 0)
        if not (theirs < d <= self._gun_reach(ship)):
            return 0.0
        return self.KITE_WEIGHT * self._arc_score(ship, x, y, h, enemy, guns_only=True,
                                                  in_range_only=True)

    def _mount_coverage(self, ship: Ship, x: float, y: float, h: float,
                        target: Ship) -> float:
        """To do 8 b (both broadsides busy): the battery / lance strength at the
        end position that can't bear on the target but can on another enemy
        (in arc and range), so a position with an enemy off each beam beats one
        with both off one side; crossing the T comes out of this and the
        Armour-facing exposure (8 a). Mounts knocked out by crits don't count."""
        if self.difficulty == "very_easy":
            return 0.0
        others = [e for e in self._live_enemies() if e.id != target.id]
        if not others:
            return 0.0
        at = _dc_replace(ship, x=x, y=y, heading=h)
        total = 0.0
        for w in ship.weapons:
            if w.get("weapon_type") not in ("battery", "lance"):
                continue
            if weapon_disabled_by_crit(ship, w):
                continue
            if check_weapon_in_arc(at, w, target.x, target.y) and \
                    check_weapon_in_range(at, w, target.x, target.y, target):
                continue
            if any(check_weapon_in_arc(at, w, e.x, e.y) and check_weapon_in_range(at, w, e.x, e.y, e)
                   for e in others):
                total += w.get("strength", 0) or 0
        return total

    @staticmethod
    def _move_cmds(ship: Ship, turn_deg: float, dist: float,
                   turn_at: Optional[float]) -> List[MoveCommand]:
        """Commands for a move of `dist` with one turn after `turn_at` cm (by
        default right after the minimum distance before turning)."""
        from .movement import turn_distance
        if abs(turn_deg) <= 0.5:
            return [MoveCommand("forward", dist)]
        t = turn_distance(ship, ship.special_order) if turn_at is None else turn_at
        t = max(0.0, min(dist, t))
        cmds: List[MoveCommand] = []
        if t > 0:
            cmds.append(MoveCommand("forward", t))
        cmds.append(MoveCommand("turn_left" if turn_deg > 0 else "turn_right", abs(turn_deg)))
        if dist - t > 0:
            cmds.append(MoveCommand("forward", dist - t))
        return cmds

    def _candidate_validator(self, ship: Ship, order: str, aaf_bonus: int):
        """valid(turn_deg, dist, turn_at): the same limits `_move_candidates`
        applies (speed, turn angle, turning distance)."""
        from .movement import turn_distance
        min_spd, max_spd = get_effective_speed(ship, order, aaf_bonus)
        max_t = get_max_turns(order, ship)
        min_td = turn_distance(ship, order)
        ta = ship.turn_angle if max_t > 0 else 0

        from .roks import turns_before_moving
        caravan = turns_before_moving(ship)

        def valid(turn_deg, dist, turn_at):
            if dist < 1 or dist < min_spd - 1e-9 or dist > max_spd + 1e-9:
                return False
            if caravan and abs(turn_deg) > 0.5 and (turn_at is None or turn_at > 1e-9):
                return False                  # a Caravan turns only before it moves
            if abs(turn_deg) > 0.5:
                if abs(turn_deg) > ta + 1e-9 or turn_at is None:
                    return False
                if turn_at < min_td - 1e-9 or turn_at > dist + 1e-9:
                    return False
            return True
        return valid

    def _strategy_key(self, ship: Ship) -> str:
        """A strategy belongs to a squadron as a unit, or to one ship."""
        return "squadron:" + ship.squadron_id if ship.squadron_id else "ship:" + ship.id

    def _remember_strategy(self, ship: Ship, strategy) -> None:
        if strategy is None:
            return
        turns = max(1, getattr(strategy, "turns", 1))
        self.gs.__dict__.setdefault("_strategy_plans", {})[self._strategy_key(ship)] = (
            strategy, self.gs.turn_number + turns - 1)

    def _carried_strategy(self, ship: Ship):
        entry = self.gs.__dict__.setdefault("_strategy_plans", {}).get(self._strategy_key(ship))
        if not entry:
            return None
        strategy, expires = entry
        if self.gs.turn_number > expires:
            self.gs.__dict__.setdefault("_strategy_plans", {}).pop(self._strategy_key(ship), None)
            return None
        return strategy

    def _carried_strategy_move(self, ship: Ship, enemy: Ship, order: str,
                               aaf_bonus: int):
        """One candidate for a strategy already carried into this turn."""
        from .movement import turn_distance
        strategy = self._carried_strategy(ship)
        if strategy is None:
            return []
        from .strategies import plan_waypoint
        wp = plan_waypoint(strategy, ship, self.gs.get_ships())
        if wp is None:
            return []
        valid = self._candidate_validator(ship, order, aaf_bonus)
        min_spd, max_spd = get_effective_speed(ship, order, aaf_bonus)
        ta = ship.turn_angle if get_max_turns(order, ship) > 0 else 0
        if not ta:
            return []
        min_td = turn_distance(ship, order)
        points = {min_td, max(min_td, min_spd)}
        if min_td == 0:
            points.add(0.0)
        found = []

        def add(turn_deg, dist, turn_at, src):
            if abs(turn_deg) <= 0.5:
                turn_deg, turn_at = 0.0, None
            if valid(turn_deg, dist, turn_at):
                found.append((turn_deg, dist, turn_at, src))

        self._head_for(ship, wp[0], wp[1], points, min_spd, max_spd, ta, add,
                       "strategy:" + strategy.name)
        if not found:
            return []
        best = min(found, key=lambda c: math.hypot(
            *(lambda p: (p[0] - wp[0], p[1] - wp[1]))(
                self._simulate_final_pos(ship, c[0], c[1], c[2]))))
        return [(best, strategy)]

    def _strategy_moves(self, ship: Ship, enemy: Ship, order: str, aaf_bonus: int):
        """[((turn_deg, dist, turn_at, source), Strategy)] (To do 34, owner):
        this turn's first move towards each strategy's waypoint
        (`strategies.strategies_for`: flanks, the range band, kiting, closing,
        screening, the nearest edge), legal by the candidates' own limits.
        The expert search follows each for its turns (lookahead_ai). Not for
        Eldar MMS ships (their two-leg moves) or a ship that can't turn."""
        from .strategies import strategies_for, plan_waypoint
        from .movement import turn_distance
        if ship.squadron_id:
            mates = [s for s in self.gs.get_ships()
                     if s.squadron_id == ship.squadron_id and s.player == ship.player
                     and not s.is_destroyed and not s.is_disengaged]
            if mates and mates[0].id != ship.id:
                return []
        if "eldar_mms" in ship.special_rules:
            return []
        min_spd, max_spd = get_effective_speed(ship, order, aaf_bonus)
        ta = ship.turn_angle if get_max_turns(order, ship) > 0 else 0
        if not ta:
            return []
        min_td = turn_distance(ship, order)
        valid = self._candidate_validator(ship, order, aaf_bonus)
        points = {min_td, max(min_td, min_spd)}
        if min_td == 0:
            points.add(0.0)
        out = []
        for strat in strategies_for(self, ship, enemy):
            wp = plan_waypoint(strat, ship, self.gs.get_ships())
            if wp is None:
                continue
            found = []

            def add(turn_deg, dist, turn_at, src, _found=found):
                if abs(turn_deg) <= 0.5:
                    turn_deg, turn_at = 0.0, None
                if valid(turn_deg, dist, turn_at):
                    _found.append((turn_deg, dist, turn_at, src))
            self._head_for(ship, wp[0], wp[1], points, min_spd, max_spd, ta, add,
                           "strategy:" + strat.name)
            if found:
                # the turn point ending nearest the waypoint
                best = min(found, key=lambda c: math.hypot(
                    *(lambda p: (p[0] - wp[0], p[1] - wp[1]))(
                        self._simulate_final_pos(ship, c[0], c[1], c[2]))))
                out.append((best, strat))
        return out

    def _move_candidates(self, ship: Ship, enemy: Ship, order: str, aaf_bonus: int):
        """[(turn_deg, dist, turn_at, source)] (To do 11 a, owner):
          - the even grid kept as the fallback: straight, half and full turn
            angle each way, at the minimum move (50%), 60, 80 and 100% of speed,
            turning right after the minimum distance before turning;
          - turn points (the rules for every candidate): a capital ship may
            also turn just after its minimum move (half speed) or at the end of
            its move; escorts anywhere, including at the very start; Burn
            Retros needs no movement before turning;
          - target-directed goals against `enemy`: bring the best guns to bear
            (the end heading, searched every 5 degrees up to the turn angle,
            that maximises the arc score) and a range band (the distance along
            those headings that ends nearest the middle of the range bracket
            where this ship beats the target most, ai_hazards.bracket_matchup;
            none when it beats the target nowhere).
        Candidates propose, the move score decides (owner: not hard rules).
        A Nicassar Caravan or Activated Blackstone (src/roks.py): every 15
        degrees, turned before it moves, at each legal distance (the
        Caravan 10cm, 0-10cm in a gravity well; the Blackstone up to 10cm)."""
        from .movement import turn_distance
        min_spd, max_spd = get_effective_speed(ship, order, aaf_bonus)
        from .roks import turns_before_moving
        if turns_before_moving(ship):
            dists = sorted({d for d in (min_spd, max_spd * 0.5, max_spd) if d >= max(1, min_spd)})
            return [(float(a), d, 0.0 if a else None, "caravan")
                    for d in dists for a in range(-165, 181, 15)]
        max_t = get_max_turns(order, ship)
        min_td = turn_distance(ship, order)
        ta = ship.turn_angle if max_t > 0 else 0
        out, seen = [], set()

        def add(turn_deg, dist, turn_at, src):
            if dist < 1 or dist < min_spd - 1e-9 or dist > max_spd + 1e-9:
                return
            if abs(turn_deg) > 0.5:
                if abs(turn_deg) > ta + 1e-9:
                    return
                if turn_at is None:
                    if min_td > 0 and dist <= min_td:
                        return                    # the grid turns after min_td
                    turn_at = float(min_td)       # explicit: simulator = commands
                if turn_at < min_td - 1e-9 or turn_at > dist + 1e-9:
                    return                        # not enough distance to turn
            else:
                turn_at = None
            key = (round(turn_deg, 1), round(dist, 1),
                   None if turn_at is None else round(turn_at, 1))
            if key not in seen:
                seen.add(key)
                out.append((turn_deg, dist, turn_at, src))

        dists = sorted({min_spd, max_spd * 0.6, max_spd * 0.8, max_spd})
        if min_spd < max_spd * 0.5:
            # no minimum move (Dark Eldar, Burn Retros, high / low orbit):
            # shorter moves too, down to a quarter of the speed
            dists = sorted(set(dists) | {max_spd * 0.25, max_spd * 0.5})
        dists = [d for d in dists if d >= min_spd]
        turns = [0.0] + ([-ta, -ta * 0.5, ta * 0.5, ta] if ta else [])
        for t in turns:
            for d in dists:
                add(t, d, None, "grid")
        if self.difficulty == "very_easy" or not ta:
            return out
        # Turn points: after the minimum move, at the end, at the start (escorts,
        # Burn Retros)
        points = {min_td, max(min_td, min_spd)}
        if min_td == 0:
            points.add(0.0)
        for t in (-ta, -ta * 0.5, ta * 0.5, ta):
            for d in dists:
                for p in sorted(points | {d}):
                    add(t, d, p, "turn point")
        # Goal: bring the best guns to bear on the target
        steps = max(1, int(ta // 5))
        angles = [ta * k / steps for k in range(-steps, steps + 1)]
        best_heads = []
        for p in sorted(points):
            for d in (min_spd, max_spd):
                if d < p:
                    continue
                best = max(angles, key=lambda a: self._arc_score(
                    ship, *self._simulate_final_pos(ship, a, d, p), enemy))
                add(best, d, p, "guns to bear")
                best_heads.append((best, p))
        # Goal: the range band where this ship beats the target most
        band = self._range_band(ship, enemy)
        if band is not None:
            span = max(0.0, max_spd - min_spd)
            n = max(1, int(span))
            for a, p in best_heads + [(t, None) for t in turns]:  # noqa: B007
                cands = [min_spd + span * k / n for k in range(n + 1)]
                cands = [d for d in cands if p is None or d >= p]
                if not cands:
                    continue
                d = min(cands, key=lambda dd: abs(math.hypot(
                    *(lambda q: (q[0] - enemy.x, q[1] - enemy.y))(
                        self._simulate_final_pos(ship, a, dd, p))) - band))
                add(a, d, p, "range band")
        # Point goals (To do 11 a, goals c / d / 3): head for a point, turning at
        # each turn point by the angle that points at it (clamped to the turn
        # angle), ending on it or as close as the move allows ("progress
        # towards" when out of reach this turn)
        from .ai_hazards import _predicted_positions
        nxt = _predicted_positions(enemy, True)[1]
        goals = [((nxt.x, nxt.y), "prow-on")]          # c: closing prow-on
        h = math.radians(nxt.heading)
        behind = max(10.0, min(30.0, band or 15.0))
        # d: out of the target's arcs, into its rear (from its predicted end)
        goals.append(((nxt.x - behind * math.cos(h), nxt.y - behind * math.sin(h)),
                      "rear arc"))
        # a second target: guns to bear on the next nearest enemy too
        others = sorted((e for e in self.gs.get_ships() if e.player != self.player
                         and not e.is_destroyed and not e.is_disengaged
                         and e.id != enemy.id), key=lambda e: ship.distance_to(e))
        if others:
            o = others[0]
            for p in sorted(points):
                for d in (min_spd, max_spd):
                    if d >= p:
                        best = max(angles, key=lambda a: self._arc_score(
                            ship, *self._simulate_final_pos(ship, a, d, p), o))
                        add(best, d, p, "second target")
        # f: boarding reach (8 h), only with the boarding rule on: the point in
        # base contact with the target on our side of it
        if getattr(self.gs, "rule_boarding", False) and self.difficulty != "very_easy":
            d0 = ship.distance_to(enemy) or 1.0
            k = (enemy.base_radius + ship.base_radius) / d0
            goals.append(((enemy.x - (enemy.x - ship.x) * k, enemy.y - (enemy.y - ship.y) * k),
                          "board"))
        # 3: fleet support, an escort to the commander's ship (massed turrets)
        if ship.ship_type == "escort":
            flag = next((f for f in self.gs.get_ships() if f.player == self.player
                         and f.is_flagship and not f.is_destroyed and not f.is_disengaged
                         and f.id != ship.id), None)
            if flag is not None:
                goals.append(((flag.x, flag.y), "support"))
        # s.8 squadron coherency: towards the nearest other member (where it
        # stands, or its planned end), and alongside it for base contact
        if ship.squadron_id:
            mates = [m for m in self.gs.player_ships(self.player)
                     if m.squadron_id == ship.squadron_id and m.id != ship.id
                     and not m.is_destroyed and not m.is_disengaged]
            if mates:
                m = min(mates, key=lambda q: ship.distance_to(q))
                goals.append(((m.x, m.y), "squadron"))
                # base contact: alongside the nearest mate with the same
                # ordnance (only the same ordnance combines, owner)
                kinds = ordnance_kinds(ship)
                same = [q for q in mates if kinds & ordnance_kinds(q)]
                m = min(same, key=lambda q: ship.distance_to(q)) if same else m
                side = ship.base_radius + m.base_radius
                hr = math.radians(m.heading + 90)
                for sgn in (1, -1):
                    goals.append(((m.x + sgn * side * math.cos(hr),
                                   m.y + sgn * side * math.sin(hr)), "squadron contact"))
        goals += self._safety_goals(ship, max_spd)
        # To do 7: scenario objectives (Domination markers), the three nearest
        from .scenarios import objectives as _scenario_objectives
        objs = sorted(_scenario_objectives(self.gs),
                      key=lambda m: math.hypot(m[0] - ship.x, m[1] - ship.y))[:3]
        goals += [((mx, my), "objective") for mx, my in objs]
        if self.gs.scenario_mode == "navigate_storm" and self._exit_value(ship) > 0:
            # Navigate the Storm: the exit point (and just past it)
            from .navigate_storm import exit_target
            ex, ey = exit_target(self.gs)
            goals += [((ex - 10.0, ey), "objective"), ((ex + 5.0, ey), "objective")]
        for (gx, gy), src in goals:
            self._head_for(ship, gx, gy, points, min_spd, max_spd, ta, add, src)
        # g: Lock On next turn forbids turning, so end pointed for a straight
        # move: guns to bear on where the target will be after its next two
        # moves, from our end position moved straight on at speed
        far = _predicted_positions(enemy, True)[3]
        spd = ship.speed or 0
        for p in sorted(points):
            d = max_spd
            if d < p:
                continue

            def lock_score(a, d=d, p=p):
                x, y, hh = self._simulate_final_pos(ship, a, d, p)
                rx = x + spd * math.cos(math.radians(hh))
                ry = y + spd * math.sin(math.radians(hh))
                return self._arc_score(ship, rx, ry, hh, far)
            add(max(angles, key=lock_score), d, p, "lock on next")
        # Denser grid (hybrid b) when enemy ordnance or terrain crowds the
        # reachable area: the best move may be a gap no goal predicts
        reach = max_spd + 30.0
        crowded = sum(1 for o in self.gs.ordnance if o.get("owner_player") != self.player
                      and math.hypot(o["x"] - ship.x, o["y"] - ship.y) <= reach)
        crowded += sum(1 for ph in self.gs.get_phenomena()
                       if math.hypot(ph.x - ship.x, ph.y - ship.y) <= reach)
        crowded += sum(1 for b in self.gs.get_blast_markers()
                       if math.hypot(b.x - ship.x, b.y - ship.y) <= max_spd)
        if crowded >= 2:
            fine = [ta * k / 4 for k in range(-4, 5)]
            for t in fine:
                for d in sorted({min_spd, (min_spd + max_spd) / 2, max_spd}):
                    for p in sorted(points):
                        add(t, d, p, "dense grid")
        return out

    def _safety_goals(self, ship: Ship, max_spd: float):
        """To do 11 a goal 3 (safety): the tangents past a hazard. For the (up
        to three) nearest hazards ahead within this move's reach (asteroid
        fields, warp rifts, gas / dust clouds, enemy ordnance markers, blast
        markers), a point either side of it, clear of it by the ship's base and
        3cm, at the hazard's distance along the line to it; the move score's
        path hazards decide whether going round is worth it."""
        r = math.radians
        hx, hy = math.cos(r(ship.heading)), math.sin(r(ship.heading))
        haz = []
        for ph in self.gs.get_phenomena():
            if ph.phenomenon_type in ("asteroid_field", "warp_rift", "gas_dust_cloud"):
                haz.append((ph.x, ph.y, math.hypot(ph.width, ph.height) / 2))
        for o in self.gs.ordnance:
            if o.get("owner_player") != self.player:
                haz.append((o["x"], o["y"], 2.0))
        for b in self.gs.get_blast_markers():
            haz.append((b.x, b.y, 2.5))
        ahead = []
        for x, y, rad in haz:
            dx, dy = x - ship.x, y - ship.y
            d = math.hypot(dx, dy)
            if d - rad > max_spd + ship.base_radius or (dx * hx + dy * hy) <= 0:
                continue
            ahead.append((d, x, y, rad))
        out = []
        for d, x, y, rad in sorted(ahead)[:3]:
            ux, uy = (x - ship.x) / max(d, 1e-9), (y - ship.y) / max(d, 1e-9)
            off = rad + ship.base_radius + 3.0
            for sgn in (1, -1):
                out.append(((x - sgn * uy * off, y + sgn * ux * off), "safety"))
        return out

    def _head_for(self, ship: Ship, gx: float, gy: float, points, min_spd: float,
                  max_spd: float, ta: float, add, src: str) -> None:
        """Add the candidate per turn point that ends nearest (gx, gy): go
        straight to the turn point, turn towards the goal (clamped to the turn
        angle), then on for the distance left to it (within the move's
        limits)."""
        r = math.radians
        for p in sorted(points):
            if p > max_spd:
                continue
            px = ship.x + p * math.cos(r(ship.heading))
            py = ship.y + p * math.sin(r(ship.heading))
            want = math.degrees(math.atan2(gy - py, gx - px))
            turn = signed_angle_diff(want, ship.heading)
            turn = max(-ta, min(ta, turn))
            rest = math.hypot(gx - px, gy - py)
            d = max(min_spd, min(max_spd, p + rest))
            add(turn, d, p, src)

    def _refine_move(self, ship: Ship, enemy: Ship, order: str, aaf_bonus: int,
                     start, start_score: float, valid):
        """Coarse-to-fine (To do 11 a, hybrid c): hill-climb a candidate with
        small changes to turn angle, distance and turn point until no change
        scores better (at most 12 steps). `valid(turn, dist, turn_at)` keeps
        every step legal. Returns (candidate, score)."""
        best, best_s = start, start_score
        steps = [(5, 0, 0), (-5, 0, 0), (0, 2, 0), (0, -2, 0), (0, 0, 2), (0, 0, -2),
                 (2, 0, 0), (-2, 0, 0), (0, 1, 0), (0, -1, 0)]
        for _ in range(12):
            improved = False
            t0, d0, p0, _src = best
            for dt, dd, dp in steps:
                cand = (t0 + dt, d0 + dd, None if p0 is None else p0 + dp)
                if abs(cand[0]) <= 0.5:
                    cand = (0.0, cand[1], None)
                elif cand[2] is None:
                    continue
                if not valid(*cand):
                    continue
                sc = self._move_score(ship, enemy, order, *cand)
                if sc > best_s + 1e-9:
                    best, best_s, improved = (cand[0], cand[1], cand[2], "refined"), sc, True
            if not improved:
                break
        return best, best_s

    def _range_band(self, ship: Ship, enemy: Ship) -> Optional[float]:
        """The middle of the range bracket where `ship` beats `enemy` most in
        expected VP per shooting phase (ai_hazards.bracket_matchup, To do 8 f),
        or None when it beats it in none. Cached per pair and turn."""
        from .ai_hazards import bracket_matchup
        cache = self.__dict__.setdefault("_band_cache", {})
        key = (ship.id, enemy.id, self.gs.turn_number, ship.hits_remaining,
               enemy.hits_remaining)
        if key not in cache:
            rows = [(br, o - t) for br, o, t in bracket_matchup(ship, enemy)]
            best = max(rows, key=lambda r: r[1])
            cache[key] = (sum(best[0]) / 2.0) if best[1] > 0 else None
        return cache[key]

    def _focus_for(self, ship: Ship) -> Optional[Ship]:
        """This ship's focus target (run_movement_phase: its own from
        fleet_focus_assignment, else the fleet's) if this ship can bring
        guns to bear on it within about two moves (its longest battery / lance
        range + twice its speed), else None (it plans against its nearest
        enemy as before)."""
        if self.difficulty == "very_easy":
            return None
        fid = getattr(self, "_focus_map", {}).get(ship.id) or getattr(self, "_focus", None)
        if not fid:
            return None
        f = self.gs.get_ship_by_id(fid)
        if f is None or f.is_destroyed or f.is_disengaged:
            return None
        reach = max((w.get("range_cm") or 0) for w in ship.weapons
                    if w.get("weapon_type") in ("battery", "lance")) if any(
            w.get("weapon_type") in ("battery", "lance") for w in ship.weapons) else 0
        if not reach or ship.distance_to(f) > reach + 2 * (ship.speed or 0):
            return None
        return f

    def _explosion_term(self, ship: Ship, x: float, y: float, target: Ship) -> float:
        """ai_hazards.explosion_position_vp in the planner's firepower units:
        keep clear of ships about to blow up; a ship likely to die gains by
        ending next to enemy ships rather than its own (owner)."""
        if self.difficulty == "very_easy" or getattr(self, "_enemy_plan", None) is None:
            return 0.0
        from .ai_hazards import explosion_position_vp
        vp = explosion_position_vp(ship, x, y, self.gs, getattr(self, "_enemy_plan", {}),
                                   getattr(self, "_our_hits", {}))
        return _move_vp_to_fp(vp, target, self.gs)

    def _screen_bonus(self, ship: Ship, x: float, y: float, h: float, target: Ship) -> float:
        """Escorts guard the commander's ship (CLAUDE.md To do 1): ending in base
        contact with it adds one massed turret (s.29: +1 per contributing ship in
        base contact, limit +3; not if this escort is crippled or has no turrets)
        while enemy torpedoes, torpedo bombers, bombers, assault boats or mines
        could reach it in their next ordnance phase (owner: with none of those about, ships don't
        try to mass turrets; enemy fighters don't count). Worth the turret's half chance to stop one of them (a
        torpedo's or bomber's expected hits on the flagship), in the planner's
        firepower units."""
        if self.difficulty == "very_easy" or ship.ship_type != "escort" or ship.is_crippled:
            return 0.0
        if (ship.turrets or 0) <= 0:
            return 0.0
        from .boarding import ships_in_base_contact
        from .ordnance import get_massed_turret_bonus, ATTACK_CRAFT_TYPES
        from .ai_hazards import value_per_hit, p_hit
        gs = self.gs
        flag = next((s for s in gs.player_ships(self.player) if s.is_flagship
                     and s.id != ship.id and not s.is_destroyed and not s.is_disengaged), None)
        if flag is None:
            return 0.0
        moved = _dc_replace(ship, x=x, y=y, heading=h)
        if not ships_in_base_contact(moved, flag):
            return 0.0
        others = [s for s in gs.get_ships() if s.id != ship.id]
        if get_massed_turret_bonus(flag, others) >= 3:
            return 0.0
        from .ordnance import attacks_ships
        threats = 0
        for o in gs.ordnance:
            if o["owner_player"] == self.player or o.get("cap_ship_id"):
                continue
            kind = o["ordnance_type"]
            # Owner: only massing against torpedoes, torpedo bombers (they fire
            # S2 salvos, s.21), bombers and assault boats (and mines, which turrets
            # also shoot, s.28); fighters don't attack ships
            ship_attacker = kind in ATTACK_CRAFT_TYPES and attacks_ships(kind)
            torps = kind.startswith("torpedo") or kind == "torpedo_bomber"
            if not (torps or "mine" in kind or ship_attacker):
                continue
            if math.hypot(o["x"] - flag.x, o["y"] - flag.y) <= (o.get("speed") or 20) * 2 + 10:
                threats += 1
        if not threats:
            return 0.0
        saved_hits = 0.5 * p_hit(flag.lowest_armor_value) * min(threats, 3)
        per_fp = _move_fp_unit(target, gs)
        if per_fp <= 0:
            return 0.0
        # value_per_hit already counts the commander's ship double while it has re-rolls
        flag_vph = value_per_hit(flag, gs)
        return saved_hits * flag_vph / per_fp if flag_vph > 0 else 0.0

    def _exposure_penalty(self, ship: Ship, x: float, y: float, h: float,
                          target: Ship) -> float:
        """Half the expected hits the enemy could focus on the ship at this end
        position (ai_hazards.position_exposure_hits), in the planner's
        firepower units (one point of in-arc firepower ~ FP_HITS expected hits on
        the target). Half, as the enemy has other targets and our own fire
        thins it first."""
        if self.difficulty == "very_easy":
            return 0.0
        from .ai_hazards import position_exposure_hits, damage_vp
        hits = position_exposure_hits(ship, x, y, h, self.gs)
        per_fp = _move_fp_unit(target, self.gs)
        if per_fp <= 0:
            return 0.0
        from .scenarios import admiral_bonus_vp, admiral_crit_vp
        # The expected hits by what they cost (`damage_vp`: the thresholds they
        # cross, never more than the ship is worth). It was hits x value a hit,
        # uncapped: a 1-hit escort under 8 expected hits priced at 8 times its
        # value, so every spot on the table looked worse than leaving it
        # (To do 37: Eldar escorts sailing off)
        loss = damage_vp(ship, self.gs, hits)
        # Kill the Admiral: every hit on our flagship brings the lost game
        # nearer (its share of the bonus), and each may crit the bridge
        admiral = admiral_bonus_vp(self.gs, ship)
        if admiral:
            loss += hits * (admiral / max(1, ship.hits_remaining)
                            + admiral_crit_vp(self.gs, ship) / 6.0)
        return 0.5 * loss / per_fp

    def _simulate_final_pos(self, ship: Ship, turn_deg: float,
                            total_dist: float, turn_at: Optional[float] = None):
        """Return (x, y, heading) after moving total_dist with one turn of
        turn_deg: after `turn_at` cm of forward movement (To do 11 a turn
        points), by default right after the minimum distance before turning."""
        from .movement import turn_distance
        min_td = turn_distance(ship, ship.special_order)
        r = math.radians
        if turn_at is not None and abs(turn_deg) >= 0.5:
            t = max(0.0, min(total_dist, turn_at))
            h0 = ship.heading
            mx = ship.x + t * math.cos(r(h0))
            my = ship.y + t * math.sin(r(h0))
            h1 = (h0 + turn_deg) % 360
            rem = total_dist - t
            return (mx + rem * math.cos(r(h1)), my + rem * math.sin(r(h1)), h1)

        if abs(turn_deg) < 0.5:
            h = ship.heading
            return (ship.x + total_dist * math.cos(r(h)),
                    ship.y + total_dist * math.sin(r(h)), h)

        if min_td > 0 and total_dist > min_td:
            h0 = ship.heading
            mx = ship.x + min_td * math.cos(r(h0))
            my = ship.y + min_td * math.sin(r(h0))
            h1 = (h0 + turn_deg) % 360
            rem = total_dist - min_td
            return (mx + rem * math.cos(r(h1)),
                    my + rem * math.sin(r(h1)), h1)

        h1 = (ship.heading + turn_deg) % 360
        return (ship.x + total_dist * math.cos(r(h1)),
                ship.y + total_dist * math.sin(r(h1)), h1)

    def _arc_score(self, ship: Ship, final_x: float, final_y: float,
                   final_heading: float, target: Ship, guns_only: bool = False,
                   in_range_only: bool = False, reroll_gain: bool = False) -> float:
        """Score total in-arc weapon strength from a hypothetical end position
        (loaded torpedoes too: they launch from there). guns_only: batteries
        and lances only (what Lock On re-rolls, and what All Ahead Full / Come
        to New Heading / Burn Retros halve). reroll_gain: each gun's extra
        from re-rolling its misses (Lock On, s.7): a die hitting with p gains
        1 - p (batteries on the Armour facing the end position, lances their
        own roll), so +50% at 4+, +67% at 5+, +83% at 6+."""
        dx = target.x - final_x
        dy = target.y - final_y
        dist = math.sqrt(dx * dx + dy * dy)
        bearing = math.degrees(math.atan2(dy, dx)) % 360
        relative = (bearing - final_heading + 360) % 360

        if relative <= 45 or relative > 315:
            arc = "front"
        elif relative <= 135:
            arc = "left"
        elif relative <= 225:
            arc = "rear"
        else:
            arc = "right"

        score = 0.0
        for weapon in ship.weapons:
            if guns_only and weapon.get("weapon_type") not in ("battery", "lance"):
                continue
            if weapon.get("weapon_type") == "torpedo":
                # Torpedoes launch from where the ship ends its move (s.15), within
                # the launcher's arc: worth their strength within one torpedo move,
                # half within two (the lead plan's reach), nothing unloaded, at
                # TORPEDO_FP_EQUIV firepower points a torpedo
                if not ship.ordnance_loaded_torps:
                    continue
                arcs = weapon.get("arcs", [])
                if arcs and arc not in arcs:
                    continue
                tspeed = weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) or TORPEDO_SPEED_DEFAULT
                strength = weapon.get("strength") or 0
                strength *= TORPEDO_FP_EQUIV
                if dist <= tspeed + target.base_radius:
                    score += strength
                elif dist <= 2 * tspeed + target.base_radius:
                    score += 0.5 * strength
                continue
            if weapon.get("weapon_type") not in ("battery", "lance", "nova_cannon"):
                continue
            arcs = weapon.get("arcs", [])
            if arcs and arc not in arcs:
                continue
            strength = weapon.get("strength", 1)
            if weapon.get("weapon_type") == "lance":
                strength *= lance_p(weapon) / FP_HITS     # a lance in firepower points
            if reroll_gain:
                if weapon.get("weapon_type") == "lance":
                    p = (7 - int(weapon.get("hits_on") or 4)) / 6.0
                else:
                    from .ai_hazards import p_hit
                    p = p_hit(target.armor_vs(final_x, final_y))
                strength *= (1.0 - p)
            w_range  = weapon.get("range_cm", 0)
            from .combat import night_shield_extra       # Tormentor: +10cm for guns
            gdist = dist + night_shield_extra(ship, target)
            if w_range == 0 or gdist <= w_range:
                score += strength
            elif not in_range_only:
                score += strength * (w_range / gdist) * 0.5  # closing bonus
        return score

    def _simulate_path(self, ship: Ship, turn_deg: float, total_dist: float,
                       turn_at: Optional[float] = None):
        """[(x, y), ...] of a move: start, turn point, end."""
        from .movement import turn_distance
        min_td = turn_distance(ship, ship.special_order) if turn_at is None else turn_at
        pts = [(ship.x, ship.y)]
        if abs(turn_deg) >= 0.5 and 0 < min_td <= total_dist:
            r = math.radians(ship.heading)
            pts.append((ship.x + min_td * math.cos(r), ship.y + min_td * math.sin(r)))
        fx, fy, _ = self._simulate_final_pos(ship, turn_deg, total_dist, turn_at)
        pts.append((fx, fy))
        return pts

    def _position_penalty(self, final_x: float, final_y: float, ship: Ship = None,
                          path=None, order: str = "", enemy: Ship = None) -> float:
        """Penalty for a move, in the planner's units (in-arc firepower). With
        the ship, the hazards along its path in expected VP (ai_hazards:
        mines, torpedoes, attack craft, asteroid fields, warp rifts, dust
        clouds, blast markers), converted at what one point of in-arc
        firepower is worth against the enemy (about FP_HITS expected hits)."""
        if ship is not None:
            from .ai_hazards import move_hazard_vp
            risk = move_hazard_vp(ship, (final_x, final_y), path or [(ship.x, ship.y),
                                  (final_x, final_y)], self.gs, order)["vp"]
            if ship.is_flagship:
                risk += self._flagship_exposure_vp(ship, final_x, final_y)
            target = enemy or self._nearest_enemy(ship)
            return _move_vp_to_fp(risk, target, self.gs) if target else risk
        gs = self.gs
        penalty = 0.0

        # Terrain hazards
        for p in gs.get_phenomena():
            ptype = p.phenomenon_type
            dx = final_x - p.x
            dy = final_y - p.y
            buf = 5.0  # ship base radius buffer
            in_rect = abs(dx) < p.width / 2 + buf and abs(dy) < p.height / 2 + buf

            if "planet" in ptype and p.radius > 0:
                dist = math.sqrt(dx * dx + dy * dy)
                if dist < p.radius + buf:
                    penalty += 5.0
            elif ptype == "warp_rift":
                if in_rect:
                    penalty += 120.0  # very likely to be lost
            elif ptype == "asteroid_field":
                if in_rect:
                    penalty += 30.0  # nav test + damage risk
            elif ptype == "gas_dust_cloud":
                if in_rect:
                    penalty += 8.0   # speed/gunnery penalty

        # Predicted torpedo positions
        for o_dict in gs.ordnance:
            marker = OrdnanceMarker.from_dict(o_dict)
            if marker.owner_player == self.player:
                continue
            if "torpedo" not in marker.ordnance_type and "mine" not in marker.ordnance_type:
                continue
            rad = math.radians(marker.heading)
            next_x = marker.x + marker.speed * math.cos(rad)
            next_y = marker.y + marker.speed * math.sin(rad)
            dist_to_torp = math.sqrt((final_x - next_x) ** 2 + (final_y - next_y) ** 2)
            if dist_to_torp < 6.0:
                penalty += marker.strength * 4.0

        return penalty

    def _flagship_exposure_vp(self, ship: Ship, x: float, y: float) -> float:
        """Owner guidance: keep the commander's ship out of harm. Expected VP of
        the enemy direct fire that could reach it at (x, y) next turn: every
        enemy mount that can bear there within its move and one turn
        (`_mount_bears`), at its expected hits on the Gunnery table and the
        Armour it would hit (`mount_hits`; the ship's heading as it is now, the
        end heading isn't passed here), past the shields; half-weighted since not
        all of it will be aimed there."""
        from .ai_hazards import value_per_hit, past_shields, _mount_bears, mount_hits
        at = _dc_replace(ship, x=x, y=y)
        hits = sum(mount_hits(e, w, at) for e in self._live_enemies() for w in e.weapons
                   if w.get("weapon_type") in ("battery", "lance") and _mount_bears(e, w, at))
        hits = past_shields(hits, ship.effective_shields)
        return hits * value_per_hit(ship, self.gs) * 0.5

    def _plan_flee(self, ship: Ship, order: str, aaf_bonus: int) -> List[MoveCommand]:
        """As fast as possible towards the nearest table edge (s.37; Demiurg
        Mercenaries): the candidate move that ends closest to it."""
        from .movement import turn_distance
        gs = self.gs
        _, max_spd = get_effective_speed(ship, order, aaf_bonus)
        td = min(turn_distance(ship, order), max_spd)
        ta = ship.turn_angle
        cands = [[MoveCommand("forward", max_spd)]]
        for turn in ("turn_left", "turn_right"):
            for ang in (ta, ta / 2):
                cmds = ([MoveCommand("forward", td)] if td else []) + [MoveCommand(turn, ang)]
                if max_spd - td > 0:
                    cmds.append(MoveCommand("forward", max_spd - td))
                cands.append(cmds)

        def edge_dist(x, y):
            return min(x, y, gs.table_width - x, gs.table_height - y)

        best, best_d = None, None
        for cmds in cands:
            r = validate_movement(ship, cmds, special_order=order, aaf_bonus=aaf_bonus,
                                  blast_markers=gs.get_blast_markers(),
                                  table_width=gs.table_width, table_height=gs.table_height)
            if not r.valid:
                continue
            d = edge_dist(r.final_x, r.final_y)
            if best_d is None or d < best_d:
                best, best_d = cmds, d
        return best

    def _forward_commands(self, ship: Ship, order: str, aaf_bonus: int,
                          fraction: float = 1.0) -> List[MoveCommand]:
        min_spd, max_spd = get_effective_speed(ship, order, aaf_bonus)
        dist = max(min_spd, int(max_spd * fraction))
        return [MoveCommand("forward", dist)]

    def _choose_special_order(self, ship: Ship) -> Optional[str]:
        """The ship's order, or None when trying it isn't worth the risk to
        the orders still to come (To do 10 c): the first failed command check
        ends every later check this turn (s.2), so an order with gain g and
        pass chance p is tried only if p x g beats (1 - p) x the expected gain
        of the later ships' orders (planned at the start of the phase,
        `_order_plan`)."""
        from .tyranids import order_rule
        if order_rule(self.gs, ship, "lock_on")[0] == "deny":
            return None       # Tyranid on Instinctive Behaviour: its order is set already
        order = self._pick_special_order(ship)
        if order is None:
            return order
        # a Ghostship that fails may only move in its following turn (MMS p.20)
        ghost = ghost_fail_cost(self.gs, ship, master_ai(self.gs, self.player))
        plan = getattr(self, "_order_plan", None)
        if not ghost and (not plan or ship.id not in plan.get("seq", [])):
            return order
        _o, g, p = self._order_value(ship, order)
        later = 0.0
        if plan and ship.id in plan.get("seq", []):
            seq = plan["seq"]
            later = sum(pp * gg for sid in seq[seq.index(ship.id) + 1:]
                        for _oo, gg, pp in [plan["orders"].get(sid, (None, 0.0, 0.0))])
        if g > 0 and p * g < (1 - p) * (later + ghost):
            self.gs.add_log(f"[AI] {ship.name}: skips {order} (worth {p * g:.1f} VP, risks "
                            f"{(1 - p) * (later + ghost):.1f} VP of later orders"
                            + (" and its next turn" if ghost else "") + ")")
            return None
        return order

    def _plan_orders(self, ships: List[Ship]) -> None:
        """At the start of the movement phase: each ship's order and its value
        (`_order_value`) in move order, for `_choose_special_order`."""
        orders = {}
        for s in ships:
            o = self._pick_special_order(s)
            if o:
                orders[s.id] = self._order_value(s, o)
        # kept on the game state (saves, snapshots and replays carry it) for
        # Brace / Leadership crits until each ship's next plan (To do 33 d)
        from .actions import store_order_plan
        store_order_plan(self.gs, {s.id: [orders.get(s.id, (None,))[0],
                                          float(orders.get(s.id, (None, 0.0))[1])]
                                   for s in ships})
        self._order_plan = {"seq": [s.id for s in ships], "orders": orders}

    def _pass_chance(self, ship: Ship, order: str, gain_vp: float = None) -> float:
        """The chance the ship's command check for `order` passes, from the
        engine's own rule (movement.command_check_ld: Ld with Fleet Experience
        / Blood Bond, Under Fire -1 (not Necrons), Mark of Slaanesh -1,
        sub-plot modifiers, Grot Riggers +1 on Reload, Enemy Contacts +1 (the
        Cobra's sensors +2, nebuloscope pylons, a veiled Shroud not counted),
        the Ld 0-10 clamp; automatic passes; Siren's Summon; an Ork escort
        squadron's Mob Rule), and 0 when the
        order can't be tried at all (a failed check earlier this turn, s.2;
        a scenario forbidding orders; a Tyranid on instinct). With `gain_vp` (the order's worth if it
        passes) a commander re-roll is counted (owner, To do 33): the
        effective chance `ai_rerolls.with_reroll` gives, a failure re-rolled
        when the AI would spend one on an order worth that much, less the
        re-roll's own worth."""
        from .ai_hazards import p_sum_at_most
        from .geometry import count_blast_markers_touching
        from .movement import command_check_ld
        from .scenarios import orders_forbidden
        from .tyranids import order_rule
        gs = self.gs
        if orders_forbidden(gs, ship, order):
            return 0.0
        rule = order_rule(gs, ship, order)[0]
        if rule == "deny":
            return 0.0
        if rule == "auto":
            return 1.0
        tc = getattr(self, "tc", None)
        if tc is not None and tc.checks_blocked(ship):
            return 0.0
        if ship.squadron_id:
            # Ork Mob Rule: the squadron tests on its size when that's better
            # or another unit has failed (TurnController.issue_squadron_order)
            from .ork_clans import mob_ld
            mates = [s for s in gs.get_ships() if s.squadron_id == ship.squadron_id
                     and s.player == ship.player]
            mob = mob_ld(gs, mates)
            if mob and (getattr(tc, "command_check_failed", False)
                        or mob > ship.leadership):
                import dataclasses
                ship = dataclasses.replace(ship, leadership=mob)
        need = command_check_ld(ship, order, gs, in_blast=count_blast_markers_touching(
            ship, gs.get_blast_markers()) > 0)
        if need["auto"] == "pass":
            return 1.0
        if need["auto"] == "fail":
            return 0.0
        p = p_sum_at_most(2, need["needed"])
        if gain_vp is None or gain_vp <= 0:
            return p
        from .ai_rerolls import with_reroll
        return with_reroll(ship, gs, p, gain_vp, self._later_orders_vp(ship)) / gain_vp

    def _later_orders_vp(self, ship: Ship) -> float:
        """The expected VP of the orders planned after this ship's this phase
        (`_order_plan`), which a failed check would block (s.2)."""
        plan = getattr(self, "_order_plan", None) or {}
        seq = plan.get("seq", [])
        if ship.id not in seq:
            return 0.0
        return sum(pp * gg for sid in seq[seq.index(ship.id) + 1:]
                   for _oo, gg, pp in [plan.get("orders", {}).get(sid, (None, 0.0, 0.0))])

    def _units_vp(self, ship: Ship, units: float) -> float:
        """Move-score units (firepower points) as VP at the target's value a hit."""
        from .ai_hazards import value_per_hit
        target = self._focus_for(ship) or self._nearest_enemy(ship)
        return units * FP_HITS * value_per_hit(target, self.gs) if target else 0.0

    @staticmethod
    def _gain_key(ship: Ship, order: str):
        return (ship.id, order, round(ship.x, 2), round(ship.y, 2), round(ship.heading, 1))

    def _order_value(self, ship: Ship, order: str):
        """(order, gain in VP, pass chance) (To do 10 b-c, f): Lock On's move
        gain at FP_HITS a firepower point at the target's value a hit; Burn
        Retros the hazard it saves less its halved guns; Reload Ordnance
        next turn's launch (`_reload_value`). Pass chance: `_pass_chance` (the
        engine's own command check rule)."""
        gains = {SpecialOrder.LOCK_ON.value: self._lock_on_gain,
                 SpecialOrder.ALL_AHEAD_FULL.value: self._aaf_gain,
                 SpecialOrder.COME_TO_NEW_HEADING.value: self._ctnh_gain}
        if order in gains:
            gains[order](ship)        # computes (or reuses) the raw move gain
            raw = getattr(self, "_raw_gain", {}).get(self._gain_key(ship, order), 0.0)
            g = self._units_vp(ship, max(0.0, raw))
        elif order == SpecialOrder.BURN_RETROS.value:
            g = getattr(self, "_retros_saved", {}).get(ship.id, 0.0)
        elif order == SpecialOrder.RELOAD_ORDNANCE.value:
            g = self._reload_value(ship)
        else:
            g = 0.0
        # the pass chance with a commander re-roll counted for an order worth g
        p = self._pass_chance(ship, order, g)
        return order, g, p

    def _pick_special_order(self, ship: Ship) -> Optional[str]:
        """The order worth most expected VP (To do 10 b): every order's gain
        over the best move without one, times its pass chance
        (`_pass_chance`), all on one scale: Burn Retros the hazard it saves
        less its halved guns; Lock On / All Ahead Full / Come to New Heading
        their move gains (move-score units, already pass-weighted) at FP_HITS a
        point at the target's value a hit; Reload Ordnance next turn's launch.
        With nothing worth more, a spent ship still reloads (it costs no
        firepower). Very easy: the old simple rules."""
        if self.difficulty == "very_easy":
            if self._burn_retros_worth_it(ship):
                return SpecialOrder.BURN_RETROS.value
            enemies = self._live_enemies()
            for enemy in enemies:
                for weapon in ship.weapons:
                    if weapon.get("weapon_type") not in ("battery", "lance"):
                        continue
                    if (check_weapon_in_arc(ship, weapon, enemy.x, enemy.y) and
                            check_weapon_in_range(ship, weapon, enemy.x, enemy.y, enemy)):
                        return SpecialOrder.LOCK_ON.value
            if self._ordnance_spent(ship):
                return SpecialOrder.RELOAD_ORDNANCE.value
            return None

        from .ai_hazards import value_per_hit
        SO = SpecialOrder
        target = self._focus_for(ship) or self._nearest_enemy(ship)
        vph = value_per_hit(target, self.gs) if target else 0.0
        vals = {}
        if self._burn_retros_worth_it(ship):
            g = getattr(self, "_retros_saved", {}).get(ship.id, 0.0)
            vals[SO.BURN_RETROS.value] = self._pass_chance(ship, SO.BURN_RETROS.value, g) * g
        from .roks import forbidden_orders
        banned = forbidden_orders(ship)
        vals = {o: v for o, v in vals.items() if o not in banned}
        for order, gain in ((SO.LOCK_ON.value, self._lock_on_gain(ship)),
                            (SO.ALL_AHEAD_FULL.value, self._aaf_gain(ship)),
                            (SO.COME_TO_NEW_HEADING.value, self._ctnh_gain(ship))):
            if gain > 0 and order not in banned:
                vals[order] = gain * FP_HITS * vph
        spent = self._ordnance_spent(ship)
        if spent:
            g = self._reload_value(ship)
            vals[SO.RELOAD_ORDNANCE.value] = self._pass_chance(
                ship, SO.RELOAD_ORDNANCE.value, g) * g
        best = max(vals, key=vals.get, default=None)
        if best is not None and vals[best] > 0:
            return best
        return SO.RELOAD_ORDNANCE.value if spent else None

    @staticmethod
    def _ordnance_spent(ship: Ship) -> bool:
        has = {w.get("weapon_type") for w in ship.weapons}
        return (("torpedo" in has and not ship.ordnance_loaded_torps)
                or ("launch_bay" in has and not ship.ordnance_loaded_craft)
                or ("mine_launcher" in has and not ship.ordnance_loaded_mines)
                or "armageddon_spent" in ship.special_rules
                or "pk_recharging" in ship.special_rules)

    def _reload_value(self, ship: Ship) -> float:
        """Expected VP of Reload Ordnance (To do 10 b): next turn's launch from
        each spent launcher. Bays: the strike planner's strike a turn on
        (`_strike_option(next_turn=True)`) or the CAP enemy strikes would call
        for, whichever is more; torpedoes: the salvo's expected hits on the
        nearest enemy it could reach (two torpedo moves and its move) after
        its turrets, on the Armour it shows (torpedo_salvo_hits), at its value a hit, discounted to next turn
        (`phase_weight(2)`); mines by `ai_hazards.mine_value` from where it
        stands, discounted the same; the Armageddon Gun its value from here."""
        from .ai_hazards import value_per_hit, phase_weight
        enemies = self._live_enemies()
        if not enemies:
            return 0.0
        v = 0.0
        if not ship.ordnance_loaded_craft:
            bays = [w for w in ship.weapons if w.get("weapon_type") == "launch_bay"]
            if bays:
                from .ordnance import craft_type_allowed, bay_launch_capacity
                craft_types = [ct for w in bays for ct in w.get("craft_types", [])
                               if craft_type_allowed(ct, [w], self.gs)]
                count = min(bay_launch_capacity(ship, bays, None)[0],
                            fleet_craft_slots(self.gs, self.player, impaler_bays(bays)))
                if craft_types and count > 0:
                    try:
                        nxt = self._strike_option(ship, craft_types, count, enemies,
                                                  next_turn=True)
                    except Exception:
                        nxt = None
                    bv = nxt[0] if nxt else 0.0
                    friends = [s for s in self.gs.get_ships() if s.player == self.player
                               and not s.is_destroyed and not s.is_disengaged]
                    cap = sorted((t[0] for t in self._anticipated_strike_slots(friends)),
                                 reverse=True)
                    v += max(bv, sum(cap[:count]))
        if not ship.ordnance_loaded_torps:
            for w in ship.weapons:
                if w.get("weapon_type") != "torpedo":
                    continue
                st = w.get("strength") or 0
                if isinstance(st, str):
                    from .combat import dice_value_average
                    st = dice_value_average(st)
                speed = w.get("torpedo_speed") or 30
                reach = [e for e in enemies
                         if ship.distance_to(e) <= 2 * speed + ship.speed + e.base_radius]
                if not reach or st <= 0:
                    continue
                e = min(reach, key=ship.distance_to)
                # the salvo's hits as torpedo targeting counts them (turrets,
                # plasma / Eldar re-rolls, Mucous Membrane)
                from .ai_hazards import torpedo_salvo_hits
                hits = torpedo_salvo_hits(int(round(st)), e, self.gs, (ship.x, ship.y),
                                          list(ship.special_rules or []))
                v += hits * value_per_hit(e, self.gs) * phase_weight(2)
        if not ship.ordnance_loaded_mines:
            # next turn's mines laid from where it stands (ai_hazards.mine_value)
            from .ai_hazards import mine_value
            n = sum(w.get("strength", 1) or 1 for w in ship.weapons
                    if w.get("weapon_type") == "mine_launcher")
            if n:
                v += mine_value(ship.x, ship.y, self.gs, self.player, n,
                                "phage_mines" in ship.special_rules) * phase_weight(2)
        if "armageddon_spent" in ship.special_rules and "armageddon_broken" not in ship.special_rules:
            try:
                shot = max(0.0, self._armageddon_value(ship))
                v += shot - self._armageddon_reload_risk(ship, shot)
            except Exception:
                pass
        if "pk_recharging" in ship.special_rules:
            # Macharia's End: recharging is the way back to the winning shot
            v += 0.5 * self.MACHARIA_WEIGHT * sum(s.points_value for s in self.gs.get_ships())
        return v

    def _lock_on_gain(self, ship: Ship) -> float:
        """Lock On's value in move-score units (To do 10 a): the best straight
        move under Lock On (it may not turn; s.7), its guns that bear on the
        target counted by what re-rolling their misses adds (1 - p a die:
        `_arc_score(reroll_gain=True)`), minus the
        best move without the order (which may turn to bring guns to bear),
        at the command check's pass chance (a failed check moves normally, so
        it costs nothing here; what it blocks for later ships is To do 10 c).
        The target is the one the move will plan against (focus, else the
        nearest enemy)."""
        key = (ship.id, round(ship.x, 2), round(ship.y, 2), round(ship.heading, 1),
               ship.hits_remaining, self.gs.turn_number, len(self.gs.ordnance))
        cache = self.__dict__.setdefault("_lock_cache", {})
        if key not in cache:
            if len(cache) > 200:
                cache.clear()
            cache[key] = self._lock_on_gain_uncached(ship)
        return cache[key]

    @_scored_on_snapshot
    def _aaf_gain(self, ship: Ship) -> float:
        """All Ahead Full's value in move-score units (To do 10 b): the best
        straight move at full speed plus the expected bonus (4D6, 14cm; Orks
        3D6 and their automatic pass), with the batteries and lances it brings to
        bear halved (s.7; torpedoes and bays keep their strength), minus the best move without an order,
        at the pass chance. Its uses (closing, escaping hazards and guns,
        reaching torpedo range) come out of the move score. Not yet: ramming
        and disengaging plans (8 h)."""
        from .movement import aaf_bonus_dice
        if self.difficulty == "very_easy" or not ship.speed:
            return 0.0
        key = ("aaf", ship.id, round(ship.x, 2), round(ship.y, 2), round(ship.heading, 1),
               ship.hits_remaining, self.gs.turn_number, len(self.gs.ordnance))
        cache = self.__dict__.setdefault("_lock_cache", {})
        if key in cache:
            return cache[key]
        enemy = self._focus_for(ship) or self._nearest_enemy(ship)
        if enemy is None:
            return 0.0
        bonus = (35 if "necron" in ship.special_rules          # inertialess: D6 x 10cm
                 else int(round(3.5 * aaf_bonus_dice(ship))))
        aaf_o = SpecialOrder.ALL_AHEAD_FULL.value
        prev = getattr(self, "_move_nearest", None)
        self._move_nearest = self._nearest_enemy(ship)
        try:
            free = max((self._move_score(ship, enemy, "", *c[:3])
                        for c in self._move_candidates(ship, enemy, "", 0)), default=None)
            # s.7: All Ahead Full halves weapons batteries and lances only
            fast = max((self._move_score(ship, enemy, aaf_o, *c[:3])
                        - 0.5 * self._arc_score(ship, *self._simulate_final_pos(ship, *c[:3]),
                                                enemy, guns_only=True, in_range_only=True)
                        for c in self._move_candidates(ship, enemy, aaf_o, bonus)), default=None)
        finally:
            self._move_nearest = prev
        if free is None or fast is None:
            cache[key] = 0.0
            return 0.0
        ram = self._ram_candidate(ship)
        if ram is not None:
            fast += _move_vp_to_fp(ram[0], enemy, self.gs)
        cache[key] = self._weighted_gain(ship, aaf_o, fast - free)
        return cache[key]

    def _ctnh_moves(self, ship: Ship, enemy: Ship):
        """Come to New Heading moves (To do 10 b): two turns, each after the
        minimum distance before turning (s.10). Built as a first leg (that
        distance, then a turn of half or all the turn angle either way) and a
        normal one-turn candidate from there (`_move_candidates` on the ship at
        the end of the first leg, with the speed left). [(score, commands,
        source)], scored by the move score from the first leg's end (judgement:
        hazards on the first leg aren't counted)."""
        from .movement import turn_distance, get_effective_speed as _ges
        o = SpecialOrder.COME_TO_NEW_HEADING.value
        if get_max_turns(o, ship) < 2 or not ship.turn_angle:
            return []
        min_spd, max_spd = _ges(ship, o, 0)
        m = float(turn_distance(ship, o))
        if max_spd < m + 1:
            return []
        ta = ship.turn_angle
        out = []
        for t1 in (-ta, -ta / 2, ta / 2, ta):
            h = math.radians(ship.heading)
            leg = Ship.from_dict(ship.to_dict())
            leg.x, leg.y = ship.x + m * math.cos(h), ship.y + m * math.sin(h)
            leg.heading = (ship.heading + t1) % 360
            leg.speed = max_spd - m
            first = ([MoveCommand("forward", m)] if m > 0 else []) + \
                [MoveCommand("turn_left" if t1 > 0 else "turn_right", abs(t1))]
            for c in self._move_candidates(leg, enemy, "", 0):
                td, dist, tat = c[:3]
                if m + dist < min_spd - 1e-9:
                    continue
                if abs(td) > 0.5 and (tat is None or tat < max(m, 0.5) - 1e-9):
                    # the second turn needs m again; with no turning distance
                    # (escorts, Dark Eldar) some forward movement between the
                    # turns, or the two merge into one turn past the limit
                    continue
                sc = self._move_score(leg, enemy, "", td, dist, tat)
                cmds = first + self._move_cmds(leg, td, dist, tat)
                out.append((sc, cmds, "come to new heading (" + c[3] + ")",
                            self._simulate_final_pos(leg, td, dist, tat)))
        return [t[:3] for t in out] if out else []

    def _eldar_moves(self, ship: Ship, enemy: Ship, order: str, aaf_bonus: int):
        """Eldar MMS moves (To do 14; MMS p.3): two legs, each a turn on the
        spot then a move up to the speed for the new heading, no minimum. A
        grid of first turns and lengths, second turns and lengths (no turns on
        Lock On / All Ahead Full, AAF's bonus on the first leg; Come to New
        Heading's extra turn after the second move), each scored by the move score where
        the second leg ends (both moves are made in the movement phase; its own
        path hazards not counted, judgement).
        Only legal moves (`movement.validate_movement`). [(score, commands,
        source)]."""
        from . import eldar
        from .movement import validate_movement
        speeds = eldar.ship_speeds(ship) or (ship.speed,) * 3
        crits = [c.get("crit_type") for c in ship.critical_damage]
        cut = 5 * crits.count("mainsail_scarred") + (5 if ship.is_crippled else 0)
        no_turn = order in (SpecialOrder.LOCK_ON.value, SpecialOrder.ALL_AHEAD_FULL.value) \
            or "mast_lines" in crits
        ta = 0 if no_turn else ship.turn_angle
        turns = sorted({0.0, -ta, -ta / 2, ta / 2, ta})
        one_move = "mainsail_shredded" in crits
        edge = eldar.sunward_edge()
        bonus = aaf_bonus if order == SpecialOrder.ALL_AHEAD_FULL.value else 0
        out = []
        kw = dict(special_order=order, aaf_bonus=aaf_bonus,
                  blast_markers=self.gs.get_blast_markers(),
                  table_width=self.gs.table_width, table_height=self.gs.table_height)
        r = math.radians
        for t1 in turns:
            h1 = (ship.heading + t1) % 360
            cap1 = max(0.0, eldar.speed_for(speeds, h1, edge) - cut) + bonus
            for d1 in sorted({cap1 / 2, cap1}):
                x1 = ship.x + d1 * math.cos(r(h1))
                y1 = ship.y + d1 * math.sin(r(h1))
                for t2 in ([0.0] if one_move else turns):
                    h2 = (h1 + t2) % 360
                    cap2 = 0.0 if one_move else max(0.0, eldar.speed_for(speeds, h2, edge) - cut)
                    for d2 in sorted({0.0, cap2 / 2, cap2}):
                        if one_move and d2:
                            continue
                        # MMS: both moves are made in the movement phase, so the
                        # ship ends (and fires, and may leave the table) where the
                        # second one ends
                        leg = Ship.from_dict(ship.to_dict())
                        leg.x = x1 + d2 * math.cos(r(h2))
                        leg.y = y1 + d2 * math.sin(r(h2))
                        leg.heading = h2
                        cmds = []
                        if t1:
                            cmds.append(MoveCommand("turn_left" if t1 > 0 else "turn_right",
                                                    abs(t1)))
                        if d1:
                            cmds.append(MoveCommand("forward", d1))
                        if t2 and d2:
                            cmds.append(MoveCommand("turn_left" if t2 > 0 else "turn_right",
                                                    abs(t2)))
                        if d2:
                            cmds.append(MoveCommand("forward", d2))
                        if not cmds or not validate_movement(ship, cmds, **kw).valid:
                            continue
                        # scored where the second leg really ends (it had been
                        # moved on another d1 + d2 from there: To do 37, Eldar
                        # aiming at spots they'd never reach and ending off the edge)
                        sc = self._move_score(ship, enemy, order, 0.0, d1 + d2, None,
                                              end=(leg.x, leg.y, leg.heading),
                                              path=[(ship.x, ship.y), (x1, y1), (leg.x, leg.y)])
                        out.append((sc, cmds, "eldar mms"))
                        # Come to New Heading: one extra turn after the second
                        # move (MMS p.3, eldar.validate_mms_move)
                        if order != SpecialOrder.COME_TO_NEW_HEADING.value or not d2:
                            continue
                        for t3 in turns:
                            if not t3:
                                continue
                            c3 = cmds + [MoveCommand("turn_left" if t3 > 0 else "turn_right",
                                                     abs(t3))]
                            if not validate_movement(ship, c3, **kw).valid:
                                continue
                            sc = self._move_score(ship, enemy, order, 0.0, d1 + d2, None,
                                                  end=(leg.x, leg.y, (h2 + t3) % 360),
                                                  path=[(ship.x, ship.y), (x1, y1),
                                                        (leg.x, leg.y)])
                            out.append((sc, c3, "eldar mms"))
        return out

    @_scored_on_snapshot
    def _ctnh_gain(self, ship: Ship) -> float:
        """Come to New Heading's value in move-score units: the best two-turn
        move, with what it brings to bear in range halved (s.7: half
        firepower), minus the best move without an order, at the pass chance.
        Ponderous ships can't (s.7)."""
        if self.difficulty == "very_easy" or not ship.speed:
            return 0.0
        key = ("ctnh", ship.id, round(ship.x, 2), round(ship.y, 2), round(ship.heading, 1),
               ship.hits_remaining, self.gs.turn_number, len(self.gs.ordnance))
        cache = self.__dict__.setdefault("_lock_cache", {})
        if key in cache:
            return cache[key]
        enemy = self._focus_for(ship) or self._nearest_enemy(ship)
        if enemy is None or get_max_turns(SpecialOrder.COME_TO_NEW_HEADING.value, ship) < 2:
            cache[key] = 0.0
            return 0.0
        prev = getattr(self, "_move_nearest", None)
        self._move_nearest = self._nearest_enemy(ship)
        try:
            free = max((self._move_score(ship, enemy, "", *c[:3])
                        for c in self._move_candidates(ship, enemy, "", 0)), default=None)
            best = None
            for sc, cmds, _src in self._ctnh_moves(ship, enemy):
                fx, fy, fh = self._cmds_end(ship, cmds)
                # s.7: Come to New Heading halves weapons batteries and lances
                # only; torpedoes and attack craft launch at full strength
                v = sc - 0.5 * self._arc_score(ship, fx, fy, fh, enemy, guns_only=True,
                                               in_range_only=True)
                best = v if best is None else max(best, v)
        finally:
            self._move_nearest = prev
        if free is None or best is None:
            cache[key] = 0.0
            return 0.0
        cache[key] = self._weighted_gain(ship, SpecialOrder.COME_TO_NEW_HEADING.value,
                                         best - free)
        return cache[key]

    @staticmethod
    def _cmds_end(ship: Ship, cmds):
        """(x, y, heading) at the end of a list of move commands."""
        x, y, h = ship.x, ship.y, ship.heading
        for c in cmds:
            if c.action == "forward":
                x += c.value * math.cos(math.radians(h))
                y += c.value * math.sin(math.radians(h))
            elif c.action == "turn_left":
                h = (h + c.value) % 360
            elif c.action == "turn_right":
                h = (h - c.value) % 360
        return x, y, h

    @_scored_on_snapshot
    def _lock_on_gain_uncached(self, ship: Ship) -> float:
        if not any(w.get("weapon_type") in ("battery", "lance") for w in ship.weapons):
            return 0.0
        enemy = self._focus_for(ship) or self._nearest_enemy(ship)
        if enemy is None:
            return 0.0
        prev = getattr(self, "_move_nearest", None)
        self._move_nearest = self._nearest_enemy(ship)
        try:
            free = max((self._move_score(ship, enemy, "", *c[:3])
                        for c in self._move_candidates(ship, enemy, "", 0)), default=None)
            lock = SpecialOrder.LOCK_ON.value
            locked = max((self._move_score(ship, enemy, lock, *c[:3])
                          + self._arc_score(
                              ship, *self._simulate_final_pos(ship, *c[:3]), enemy,
                              guns_only=True, in_range_only=True, reroll_gain=True)
                          for c in self._move_candidates(ship, enemy, lock, 0)), default=None)
        finally:
            self._move_nearest = prev
        if free is None or locked is None:
            return 0.0
        return self._weighted_gain(ship, lock, locked - free)

    def _weighted_gain(self, ship: Ship, order: str, units: float) -> float:
        """A move gain (move-score units) weighted by the order's pass chance,
        a commander re-roll counted at the gain's worth in VP; the raw gain
        is kept for `_order_value`."""
        self.__dict__.setdefault("_raw_gain", {})[self._gain_key(ship, order)] = units
        if units <= 0:
            return self._pass_chance(ship, order) * units
        return self._pass_chance(ship, order, self._units_vp(ship, units)) * units

    def _safest_move_vp(self, ship: Ship, order: str) -> float:
        """The least hazard (ai_hazards.move_hazard_vp, along the path) of the
        moves this order allows: straight or one turn of the ship's turn angle,
        at its minimum, middle and maximum speed."""
        from .ai_hazards import move_hazard_vp
        from .movement import turn_distance
        min_spd, max_spd = get_effective_speed(ship, order, 0)
        turns = [0.0]
        if get_max_turns(order, ship) > 0:
            turns += [-ship.turn_angle, ship.turn_angle]
        min_td = turn_distance(ship, order)
        best = None
        for turn in turns:
            for dist in sorted({min_spd, (min_spd + max_spd) / 2.0, max_spd}):
                if abs(turn) > 0.5 and min_td > 0 and dist <= min_td:
                    continue
                fx, fy, _fh = self._simulate_final_pos(ship, turn, dist)
                path = self._simulate_path(ship, turn, dist)
                vp = move_hazard_vp(ship, (fx, fy), path, self.gs, order)["vp"]
                best = vp if best is None else min(best, vp)
        return best or 0.0

    def _teleport_given_up(self, ship: Ship) -> float:
        """To do 10 g: an order other than Lock On / Reload Ordnance gives up
        this turn's end-phase teleport raid (s.31). Its value: the best raid on
        an enemy within teleport range plus the ship's move (waves.
        raid_squadron_value), at half (judgement: the target's shields must be
        down and it must have no more hits left than this ship). Nothing when
        teleports or hit-and-run raids are off (owner), or the ship can't."""
        gs = self.gs
        if not (getattr(gs, "rule_teleport", False) and getattr(gs, "rule_hit_and_run", False)):
            return 0.0
        if "teleport_assault" not in ship.special_rules or ship.is_crippled:
            return 0.0
        from .hit_and_run import teleport_range
        from .waves import raid_squadron_value
        reach = teleport_range(ship) + (ship.effective_speed or 0)
        best = 0.0
        for e in self._live_enemies():
            if ship.distance_to(e) <= reach + e.base_radius and \
                    e.hits_remaining <= ship.hits_remaining:
                best = max(best, raid_squadron_value(e, gs, self.player, ship.special_rules,
                                                     assault_boat=False, teleport=True))
        return 0.5 * best

    def _burn_retros_worth_it(self, ship: Ship) -> bool:
        """Burn Retros (s.7: half speed) when the safest normal move risks more
        expected VP from hazards (asteroids, warp rifts, mines, torpedoes, blast
        markers...) than the safest half-speed move, by more than the order
        costs: Burn Retros halves its batteries and lances this turn (s.7),
        worth what its guns at full strength take off the best target less
        what they take at half (`ai_rerolls.firepower_outcomes`, exact).
        Eldar may not use Burn Retros (MMS p.3)."""
        if self.difficulty == "very_easy" or "eldar_mms" in ship.special_rules:
            return False
        from .ai_rerolls import firepower_swing, firepower_outcomes
        halved = max(0.0, firepower_swing(ship, self.gs)
                     - firepower_outcomes(ship, self.gs, halve=True)[0])
        hold = self._bombard_hold_value(ship)
        if hold > 0:
            cost = halved + self._teleport_given_up(ship)
            self.__dict__.setdefault("_retros_saved", {})[ship.id] = max(0.0, hold - cost)
            if hold > cost:
                self.gs.add_log(f"[AI] {ship.name}: Burn Retros to hold over the planet "
                                f"(bombardment worth about {hold:.0f} VP)")
                return True
        normal = self._safest_move_vp(ship, "")
        retros = self._safest_move_vp(ship, SpecialOrder.BURN_RETROS.value)
        saved = normal - retros
        if saved <= 0:
            return False
        cost = halved + self._teleport_given_up(ship)
        self.__dict__.setdefault("_retros_saved", {})[ship.id] = max(0.0, saved - cost)
        if saved > cost:
            self.gs.add_log(f"[AI] {ship.name}: Burn Retros avoids about {saved:.0f} VP of "
                            f"hazards (costs about {cost:.0f})")
            return True
        return False

    # ── Shooting phase ───────────────────────────────────────────────────────

    def run_shooting_phase(self):
        gs = self.gs
        tc = self.tc
        self._committed = {}                # expected hits planned per target this phase
        self._volley_fired = set()          # (ship id, weapon index) used in a squadron volley
        if self.difficulty != "very_easy":
            self._squadron_volleys()
        from .scenarios import cannot_attack
        for ship in gs.player_ships(self.player):
            if ship.is_destroyed or ship.is_disengaged or ship.has_fired:
                continue
            if ship.has_boarded:                 # boarding: no firing this turn (s.32)
                continue
            if cannot_attack(gs, ship):          # on standby; a held Ghostship
                continue
            self._fire_ship(ship)
            actions.mark_fired(tc, ship.id)

    def _fire_ship(self, ship: Ship):
        gs = self.gs
        enemies = self._live_enemies()
        if not enemies:
            return

        lock_on = ship.special_order == SpecialOrder.LOCK_ON.value
        blast_markers = gs.get_blast_markers()
        phenomena = gs.get_phenomena()
        all_ships = gs.get_ships()
        siege_done = self._fire_siege_cannons(ship, enemies, lock_on, blast_markers,
                                              phenomena, all_ships)

        # Batteries before lances (To do 11 d; owner): lance hits on shields
        # place blast markers too, which would shift gunnery fired after them
        # (s.11), while battery markers never affect lances
        order = sorted(enumerate(ship.weapons),
                       key=lambda iw: {"battery": 0, "lance": 2}.get(
                           iw[1].get("weapon_type", ""), 1))
        battery_plans = []                  # (w_idx, weapon, target), fired as groups
        flushed = False
        for w_idx, weapon in order:
            wtype = weapon.get("weapon_type", "")
            if wtype != "battery" and not flushed:
                flushed = True
                self._fire_battery_groups(ship, battery_plans, lock_on, phenomena)
                ship = gs.get_ship_by_id(ship.id)
            if wtype in ("torpedo", "launch_bay", "mine_launcher", "feeder_tendrils",
                         "massive_claws") or w_idx in siege_done:
                continue                        # Tyranid contact weapons attack on contact
            if weapon_disabled_by_crit(ship, weapon):
                continue                        # armament critical hit
            if (ship.id, w_idx) in getattr(self, "_volley_fired", set()):
                continue                        # already fired in its squadron's volley

            if wtype == "nova_cannon":
                self._fire_nova_cannon(ship, enemies, weapon)
                continue
            if wtype == "star_pulse":
                from .necrons import field_usable, FIELD_RANGE
                if field_usable(ship.is_crippled, ship.special_order or "") and any(
                        "necron" not in t.special_rules and ship.distance_to(t)
                        <= FIELD_RANGE + t.base_radius for t in enemies):
                    actions.fire_area_weapon(gs, self.dice, ship.id, "star_pulse")
                    ship = gs.get_ship_by_id(ship.id)
                continue
            if wtype == "nightmare_field":
                pick = self._nightmare_target(ship)
                if pick is not None:
                    actions.fire_nightmare_field(gs, self.dice, ship.id, pick)
                    ship = gs.get_ship_by_id(ship.id)
                continue
            if wtype == "armageddon_gun":
                if self._armageddon_value(ship) > 0:
                    actions.fire_area_weapon(gs, self.dice, ship.id, "armageddon_gun")
                    ship = gs.get_ship_by_id(ship.id)
                continue

            # Shoot an incoming mine / salvo / wave instead, when that's worth more
            ordshot = self._ordnance_shot(ship, weapon, w_idx) if self.difficulty != "very_easy" else None
            if ordshot:
                from .tyranids import may_fire_at_ordnance
                if not may_fire_at_ordnance(gs, ship, ordshot["marker"]):
                    ordshot = None              # Tyranids: highlighted ordnance only
            if ordshot:
                m = ordshot["marker"]
                res = actions.fire_at_marker(gs, self.dice, ship.id, w_idx, m.id, ordshot["avail"])
                gs.add_log(f"[AI] {ship.name} → {m.ordnance_type}: {weapon['name']} "
                           f"{res['dice']} dice, {'destroyed' if res['hits'] else 'missed'}")
                continue

            if wtype == "battery" and weapon.get("lightning_arc"):
                plan = self._lightning_plan(ship, weapon, w_idx)
                if plan:
                    for t, _fp in plan:
                        self._offer_brace(ship, t, [weapon])
                    actions.fire_split(gs, self.dice, ship.id, w_idx,
                                       [(t.id, fp) for t, fp in plan], lock_on, tag="[AI] ")
                    ship = gs.get_ship_by_id(ship.id)
                    continue
            hulk = self._hulk_shot(ship, weapon) if self.difficulty != "very_easy" else None
            if hulk is not None:
                enemies = [hulk]                 # worth more than any ship shot (below)
            else:
                enemies = self._live_enemies()  # earlier weapons may have killed some
            if hulk is not None and hulk.player == ship.player:
                # its own hulk: the target priority test decides (Xenos p.39)
                target = self._enforce_target_priority(ship, weapon, hulk, [hulk])
            else:
                target = self._pick_target(ship, weapon, enemies)
            if not target:
                continue
            if wtype == "battery":
                # s.13 (owner): a ship's batteries of one type at one target
                # make one roll, so they are planned first and fired together
                battery_plans.append((w_idx, weapon, target))
                continue
            if wtype != "lance":
                continue
            self._offer_brace(ship, target, [weapon])
            # Firepower fixed when fired, one attack at the target or its squadron
            actions.fire_weapons(gs, self.dice, ship.id, target.id, [w_idx], lock_on,
                                 tag="[AI] ")
        if not flushed:
            self._fire_battery_groups(ship, battery_plans, lock_on, phenomena)

    def _lightning_plan(self, ship: Ship, weapon: Dict, w_idx: int):
        """A lightning arc's firepower split between its arcs (Xenos p.40):
        [(target, firepower)], or None to fire it as one weapon at one target.
        Reciprocating Tesla Pylons force the split (`necrons.tesla_plan`).
        Otherwise, with two or more arcs holding a closest valid target (each
        free of the target priority test), every whole-number split of the
        firepower between them is valued (expected hits by `combat.
        expected_hits`, their VP by `ai_hazards.added_vp`) and the best one
        using two or more targets is taken when it beats firing everything at
        the target `_pick_target` would choose."""
        from .necrons import tesla_pylons, tesla_plan, closest_in_arcs
        from .combat import expected_hits, shot_weapon, weapon_fire_pool
        from .ai_hazards import added_vp
        gs = self.gs
        pool, _m, err = weapon_fire_pool(ship, weapon, w_idx, 0.0, self.dice, gs)
        if err or pool <= 0:
            return None
        if tesla_pylons(ship, weapon):
            return tesla_plan(gs, ship, weapon, pool) or None
        if self.difficulty == "very_easy" or len(weapon.get("arcs") or []) < 2:
            return None
        targets = list({t.id: t for t in closest_in_arcs(gs, ship, weapon).values()}.values())
        if len(targets) < 2:
            return None
        memo = {}
        committed = getattr(self, "_committed", {})

        def hits(t, fp):
            return expected_hits(ship, shot_weapon(weapon, fp), t, gs)

        def val(t, fp):
            if fp <= 0:
                return 0.0
            if (t.id, fp) not in memo:
                memo[(t.id, fp)] = added_vp(t, gs, committed.get(t.id, 0.0), hits(t, fp))
            return memo[(t.id, fp)]
        targets = sorted(targets, key=lambda t: t.id)[:3]
        best, best_split = -1.0, None

        def splits(n, k):
            if k == 1:
                yield (n,)
                return
            for i in range(n + 1):
                for rest in splits(n - i, k - 1):
                    yield (i,) + rest
        for sp in splits(pool, len(targets)):
            if sum(1 for x in sp if x) < 2:
                continue
            v = sum(val(t, fp) for t, fp in zip(targets, sp))
            if v > best + 1e-9:
                best, best_split = v, sp
        # the best single target, as if any were reachable (no test assumed
        # failed: a split must beat the best one-target shot to be taken)
        valid = [e for e in self._live_enemies() if check_weapon_in_arc(ship, weapon, e.x, e.y)
                 and check_weapon_in_range(ship, weapon, e.x, e.y, e)
                 and check_los_clear(ship, e, gs.get_phenomena(), gs.get_blast_markers(),
                                     gs.ships).get("clear", True)]
        single = max((val(e, pool) for e in valid), default=0.0)
        if best_split is None or best <= single + 1e-9:
            return None
        plan = [(t, fp) for t, fp in zip(targets, best_split) if fp]
        for t, fp in plan:
            committed[t.id] = committed.get(t.id, 0.0) + hits(t, fp)
        self._committed = committed
        return plan

    def _fire_battery_groups(self, ship: Ship, plans, lock_on: bool, phenomena) -> None:
        """Fire the ship's planned batteries (owner ruling, s.11 / s.13): those
        of one gunnery type at one target as ONE roll on their total firepower
        (`combat.resolve_battery_group`); each attack sees the blast markers in
        play now (markers come into effect at once), except that different
        gunnery types at the same target may fire simultaneously (s.13's Mixing
        Different Gunnery Weapons: all to-hit rolls on the markers from before,
        but all committed). The AI fires them together when the first type
        alone isn't expected to destroy the target (committing costs little;
        judgement), else in sequence. A group whose target is already gone
        picks new targets."""
        from .combat import gunnery_kind, expected_hits
        from .geometry import current_shields
        gs = self.gs
        if not plans:
            return
        start_markers = gs.get_blast_markers()
        groups = {}
        for w_idx, weapon, target in plans:
            groups.setdefault((target.id, gunnery_kind(weapon)), []).append((w_idx, weapon))
        kinds_at = {}
        for (tid, kind) in groups:
            kinds_at.setdefault(tid, []).append(kind)
        simultaneous = {}
        for tid, kinds in kinds_at.items():
            if len(kinds) < 2:
                continue
            t = gs.get_ship_by_id(tid)
            first = groups[(tid, kinds[0])]
            exp = sum(expected_hits(ship, w, t, gs) for _i, w in first) if t else 0.0
            simultaneous[tid] = t is not None and exp < t.hits_remaining + current_shields(
                t, gs.get_blast_markers())
        replanned = set()
        queue = list(groups.items())
        while queue:
            (tid, kind), members = queue.pop(0)
            target = gs.get_ship_by_id(tid)
            ship = gs.get_ship_by_id(ship.id)
            if target is None or target.is_destroyed or target.is_disengaged:
                fresh = {}
                for w_idx, weapon in members:
                    if w_idx in replanned:
                        continue
                    replanned.add(w_idx)
                    t2 = self._pick_target(ship, weapon, self._live_enemies())
                    if t2 is not None:
                        fresh.setdefault((t2.id, kind), []).append((w_idx, weapon))
                queue.extend(fresh.items())
                continue
            weapons = [w for _i, w in members]
            self._offer_brace(ship, target, weapons)
            actions.fire_weapons(
                gs, self.dice, ship.id, target.id, [i for i, _w in members], lock_on,
                marker_ids=([b.id for b in start_markers] if simultaneous.get(tid) else None),
                tag="[AI] ")

    def _squadron_volleys(self, only: Optional[str] = None):
        """Shooting by Squadrons for the AI (s.8, combat.plan_squadron_volley):
        each AI squadron of 2+ ships combines its batteries into one volley
        when that rolls at least as many dice as firing them separately. The
        target is the one adding the most expected VP (ai_hazards.added_vp,
        counting hits already planned this phase), among enemies that are the
        nearest valid target for every contributing battery (so no target
        priority test is needed). Lances, torpedoes and the rest still fire
        ship by ship afterwards."""
        from .combat import plan_squadron_volley
        from .ai_hazards import added_vp, p_hit
        gs = self.gs
        squads = {}
        for s in gs.player_ships(self.player):
            if (s.squadron_id and not s.is_destroyed and not s.is_disengaged
                    and not s.has_fired and not s.disengage_failed_this_turn
                    and (only is None or s.squadron_id == only)):
                squads.setdefault(s.squadron_id, []).append(s)
        for members in squads.values():
            # s.11: blast markers come into effect at once, so each volley sees
            # those the earlier volleys placed (and the ships as they now are)
            bms, phen, all_ships = gs.get_blast_markers(), gs.get_phenomena(), gs.get_ships()
            members = [m for m in (gs.get_ship_by_id(x.id) for x in members)
                       if m is not None and not m.is_destroyed and not m.is_disengaged]
            if len(members) < 2:
                continue
            from .necrons import tesla_pylons
            batteries = [(m, i, w) for m in members for i, w in enumerate(m.weapons)
                         if w.get("weapon_type") == "battery" and not w.get("strength_dice")
                         and not weapon_disabled_by_crit(m, w)
                         and not tesla_pylons(m, w)]      # its own forced split
            if len(batteries) < 2:
                continue
            enemies = self._live_enemies()
            best = None
            for target in enemies:
                contrib = []
                for m, i, w in batteries:
                    valid = self._valid_targets(m, w, enemies)
                    if valid and min(valid, key=lambda e: m.distance_to(e)).id == target.id:
                        contrib.append((m, i, w))
                if len(contrib) < 2:
                    continue
                group = squadron_group(target, all_ships)
                pairs = [(m, w) for m, _i, w in contrib]
                from .combat import best_aspect_choice
                aspects = (best_aspect_choice(pairs, group, bms, phen, all_ships)
                           if len(group) > 1 else None)
                plan = plan_squadron_volley(pairs, group, bms, phen, all_ships,
                                            aspect_choice=aspects)
                combined = sum(a["dice"] for a in plan["attacks"])
                separate = sum(sum(a["dice"] for a in plan_squadron_volley(
                    [pr], group, bms, phen, all_ships)["attacks"]) for pr in pairs)
                if combined <= 0 or combined < separate:
                    continue
                hits = sum(a["dice"] * p_hit(min(a["armors"].values())) for a in plan["attacks"])
                value = added_vp(target, gs, self._committed.get(target.id, 0.0), hits)
                if best is None or value > best[0]:
                    best = (value, target, group, contrib, plan, hits)
            if best is None:
                continue
            value, target, group, contrib, plan, hits = best
            lead = contrib[0][0]
            self._offer_brace(lead, target, expected=hits)
            lock_on = all(m.special_order == SpecialOrder.LOCK_ON.value for m, _i, _w in contrib)
            # bms: the markers in play as this volley is planned
            actions.fire_squadron_volley(
                gs, self.dice, lead.id, [(m.id, i) for m, i, _w in contrib], target.id,
                "best" if len(group) > 1 else None, lock_on,
                marker_ids=[b.id for b in bms], tag="[AI] ")
            self._committed[target.id] = self._committed.get(target.id, 0.0) + hits
            for m, i, _w in contrib:
                self._volley_fired.add((m.id, i))

    def _aaf_bonus(self, ship) -> int:
        """All Ahead Full speed bonus: a squadron rolls once this turn, members
        taking their own number of the highest dice (s.7)."""
        from .movement import resolve_aaf_speed, squadron_aaf_bonuses
        if not ship.squadron_id:
            return resolve_aaf_speed(ship, self.dice)
        cache = getattr(self, "_aaf_cache", {})
        key = (self.gs.turn_number, ship.squadron_id)
        if key not in cache:
            members = [s for s in self.gs.player_ships(self.player)
                       if s.squadron_id == ship.squadron_id
                       and not s.is_destroyed and not s.is_disengaged]
            cache[key] = squadron_aaf_bonuses(members, self.dice)
            self._aaf_cache = cache
        return cache[key].get(ship.id, resolve_aaf_speed(ship, self.dice))

    def _offer_brace(self, ship, target, weapons=None, expected=None):
        """The target decides on Brace for Impact before this ship's attack on
        it is rolled (s.7). It decides separately against each of the
        attacker's weapons (it may brace against the lances after not bracing
        against the gunnery), so it is asked before each attack: `weapons` are
        the weapons about to fire at it (None: every battery / lance bearing).
        Only one try per attacker per turn: after a failed test, or once
        braced, `_brace_before_attack` doesn't ask again. brace_fn is set by
        the game (asks a human player; the AI decides for its own ships);
        without it nothing is asked. expected: the attack's expected hits when
        known (a squadron volley)."""
        fn = getattr(self, "brace_fn", None)
        if fn is None:
            return
        group = squadron_group(target, self.gs.get_ships())
        if expected is not None:
            fn(ship, target, expected, group)
            return
        from .combat import expected_hits
        if weapons is None:
            weapons = [w for w in ship.weapons
                       if w.get("weapon_type") in ("battery", "lance")
                       and check_weapon_in_arc(ship, w, target.x, target.y)
                       and check_weapon_in_range(ship, w, target.x, target.y, target)]
        expected = sum(expected_hits(ship, w, target, self.gs) for w in weapons
                       if w.get("weapon_type") in ("battery", "lance"))
        fn(ship, target, expected, group)

    def _fire_siege_cannons(self, ship, enemies, lock_on, blast_markers, phenomena,
                            all_ships) -> set:
        """Siege Cannons: fire bombardment cannons and the macrobatteries that
        can reach the same (non-squadron) target together. Returns the weapon
        indices used."""
        from .chapter_tactics import siege_ship
        if not siege_ship(ship):
            return set()
        bcs = [(i, w) for i, w in enumerate(ship.weapons) if w.get("hits_on")
               and not weapon_disabled_by_crit(ship, w)]
        if not bcs:
            return set()
        target = self._pick_target(ship, bcs[0][1], enemies)
        if not target or len(squadron_group(target, self.gs.get_ships())) > 1:
            return set()
        group = [(i, w) for i, w in enumerate(ship.weapons)
                 if w.get("weapon_type") == "battery"
                 and not weapon_disabled_by_crit(ship, w)
                 and self._pick_target(ship, w, [target]) is not None]
        macro = [(i, w) for i, w in group if not w.get("hits_on")]
        bc_ok = [(i, w) for i, w in group if w.get("hits_on")]
        if not macro or not bc_ok:
            return set()
        self._offer_brace(ship, target, [w for _i, w in macro + bc_ok])
        actions.fire_siege_cannons(self.gs, self.dice, ship.id, target.id,
                                   [i for i, _ in macro], [i for i, _ in bc_ok], lock_on,
                                   tag="[AI] ")
        return {i for i, _ in macro + bc_ok}

    def _apply_hits_to(self, target: Ship, hits: int, crit_on: int = 6,
                       attacker_key: str = "", bypass_hits: int = 0):
        """Apply hits from AI fire, then resolve the ship's destruction if it died.
        Returns (unused hits, destroyed) for squadron hit allocation."""
        return actions.apply_hits(self.gs, self.dice, target.id, hits, crit_on, attacker_key,
                                  bypass_hits=bypass_hits, log=self.gs.add_log, tag="[AI] ")

    def _resolve_kill(self, target: Ship):
        """A ship the AI reduced to 0 rolls catastrophic damage (or becomes a
        blast marker if it is an escort). Nothing else does this after AI fire."""
        t = self.gs.get_ship_by_id(target.id)
        if t and t.hits_remaining <= 0 and t.status == "active":
            from .combat import resolve_catastrophic
            resolve_catastrophic(t, self.dice, self.gs)

    NOVA_FRIEND_CLEARANCE = 12.0    # cm from the aim point (judgement: scatter + template)

    def _nightmare_target(self, ship):
        """The unit a nightmare field is worth most against: the chance it
        fails its Leadership test x its points (judgement: losing orders and
        Brace for a turn and a point of Ld scale with what the unit is worth).
        Using the field costs nothing, so it is always used when there is a
        target; None when none (or it can't be used)."""
        from .combat import nightmare_targets, nightmare_field_error
        if nightmare_field_error(ship):
            return None
        best, best_v = None, -1.0
        for unit in nightmare_targets(ship, self.gs):
            ld = unit[0].leadership or 0
            p_fail = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b > ld) / 36.0
            v = p_fail * sum(t.points_value or 0 for t in unit)
            if v > best_v:
                best, best_v = unit[0].id, v
        return best

    def _armageddon_reload_risk(self, ship: Ship, shot: float) -> float:
        """What a Reload Ordnance check risks while the Armageddon Gun
        recharges (combat.armageddon_reload_dice): a double 6 (1/36) loses the
        gun and gives a critical hit (`critical_hit_value`); any double loses
        the shots after the next. Each later shot is valued as this one, one
        every two of its turns to the turn limit (judgement: the geometry
        repeats)."""
        from .hit_and_run import critical_hit_value
        limit = getattr(self.gs, "turn_limit", None)
        own_left = ((limit - self.gs.turn_number + 1) // 2) if limit else 3
        later = shot * max(0, own_left // 2 - 1)
        crit = critical_hit_value(ship, self.gs, 3 - ship.player)
        return (shot + crit) / 36.0 + later * 6 / 36.0

    def _armageddon_value(self, ship: Ship) -> float:
        """Expected VP of firing the Armageddon Gun now: along its track, 3.5
        hits on ships under the centre hole and 1 on those the template
        crosses, past shields (`added_vp`), enemies for us and friends against."""
        from .combat import armageddon_ready, armageddon_path
        from .ai_hazards import added_vp
        from .geometry import (NOVA_CANNON_TEMPLATE_RADIUS_CM as TR,
                               NOVA_CANNON_CENTER_HOLE_RADIUS_CM as CR)
        if armageddon_ready(ship):
            return 0.0
        x0, y0, x1, y1, _b = armageddon_path(ship, self.gs)
        dx, dy = x1 - x0, y1 - y0
        L = dx * dx + dy * dy
        v = 0.0
        for s in self.gs.get_ships():
            if s.id == ship.id or s.is_destroyed or s.is_disengaged:
                continue
            t = 0.0 if L == 0 else max(0.0, min(1.0, ((s.x - x0) * dx + (s.y - y0) * dy) / L))
            d = math.hypot(s.x - (x0 + t * dx), s.y - (y0 + t * dy))
            h = 3.5 if d <= s.base_radius + CR else (1.0 if d <= s.base_radius + TR else 0.0)
            if h:
                g = added_vp(s, self.gs, 0.0, h)
                v += g if s.player != self.player else -g
        from .planet_scenarios import armageddon_exterminates
        if armageddon_exterminates(self.gs, ship, (x0, y0, x1, y1)):
            # Exterminatus: the planet destroyed, the battle won; valued as the
            # planet (half the points on the table, as `kill_bonus_vp`)
            from .scenarios import table_points
            v += 0.5 * table_points(self.gs)
        return v

    def _fire_nova_cannon(self, ship: Ship, enemies: List[Ship], weapon: Dict = None):
        """The Nova Cannon (s.14) at the enemy in arc and 30-150cm where its
        expected hits (`ai_hazards.nova_expected_hits`: direct hit or scatter by
        range, shields still stop them) add the most VP given this phase's
        other fire (`added_vp`, To do 9); never at a target with one of our
        ships within `NOVA_FRIEND_CLEARANCE` of it (a scatter could land on it)."""
        from .ai_hazards import nova_expected_hits, added_vp
        gs = self.gs
        if not enemies:
            return
        friends = [f for f in gs.player_ships(self.player)
                   if f.id != ship.id and not f.is_destroyed and not f.is_disengaged]
        committed = getattr(self, "_committed", {}) or {}
        best = None
        for e in enemies:
            dist = math.hypot(e.x - ship.x, e.y - ship.y)
            if dist < 30 or dist > 150:
                continue
            if weapon is not None and not check_weapon_in_arc(ship, weapon, e.x, e.y):
                continue
            if any(math.hypot(f.x - e.x, f.y - e.y) <= self.NOVA_FRIEND_CLEARANCE
                   for f in friends):
                continue
            v = added_vp(e, gs, committed.get(e.id, 0.0), nova_expected_hits(dist, e, self.gs))
            if best is None or v > best[0]:
                best = (v, e)
        if best is None or best[0] <= 0:
            return
        target = best[1]
        self._offer_brace(ship, target)          # before the scatter roll (s.7)
        actions.fire_nova_cannon(gs, self.dice, ship.id, target.x, target.y, tag="[AI] ")

    def _ordnance_shot(self, ship: Ship, weapon: Dict, w_idx: int) -> Optional[Dict]:
        """Is shooting enemy ordnance with this weapon worth more than its best
        shot at a ship (owner guidance: shoot incoming mines and the like when
        fighters won't get there first)? The nearest enemy marker in arc, range
        and line of fire (no target priority test needed, s.30); value = P(at
        least one 6) x the VP it threatens, a third of that when a friendly
        fighter squadron can reach it in our ordnance phase."""
        from .ai_hazards import marker_threat_vp, shot_vp
        from .combat import ordnance_fire_dice
        gs = self.gs
        if weapon.get("weapon_type") not in ("battery", "lance"):
            return None
        enemy_ord = [OrdnanceMarker.from_dict(o) for o in gs.ordnance
                     if o["owner_player"] != self.player and not o.get("cap_ship_id")]
        in_reach = [m for m in enemy_ord
                    if check_weapon_in_arc(ship, weapon, m.x, m.y)
                    and check_weapon_in_range(ship, weapon, m.x, m.y)]
        if not in_reach:
            return None
        m = min(in_reach, key=lambda o: math.hypot(o.x - ship.x, o.y - ship.y))
        threat = marker_threat_vp(m, gs, self.player)
        if threat <= 0:
            return None
        from .ordnance import craft_roles
        covered = any("fighter" in craft_roles(o["ordnance_type"]) and o["owner_player"] == self.player
                      and not o.get("cap_ship_id")
                      and math.hypot(o["x"] - m.x, o["y"] - m.y) <= (o.get("speed") or 0)
                      for o in gs.ordnance)
        avail = weapon.get("strength", 0)
        if ship.is_crippled:
            avail = ship.crippled_value(avail)
        n = ordnance_fire_dice(ship, weapon, m.x, m.y, gs, avail)
        need = weapon.get("hits_on") or (4 if "ordnance_shots_4plus" in ship.special_rules else 6)
        p = 1.0 - (1.0 - max(0, 7 - need) / 6.0) ** n
        value = p * threat * (0.33 if covered else 1.0)
        ships = self._valid_targets(ship, weapon, self._live_enemies())
        best_ship = max((shot_vp(ship, weapon, e, gs, self._committed.get(e.id, 0.0))
                         for e in ships), default=0.0) if hasattr(self, "_committed") else 0.0
        if value <= best_ship:
            return None
        return {"marker": m, "avail": avail, "value": value}

    def _hulk_shot(self, ship: Ship, weapon: Dict) -> Optional[Ship]:
        """An enemy hulk worth shooting with this weapon instead of a ship:
        P(at least one hit) x ai_hazards.hulk_shot_vp (its re-rolled
        Catastrophic Damage exploding among enemy ships, never near ours)
        beats the best ship shot. Only when the hulk is the closest target in
        arc, so no target priority test is needed (s.34 Hulks in combat); a
        Necron ship's own hulks too, after a target priority test (Xenos p.39)."""
        from .ai_hazards import hulk_shot_vp, shot_vp
        from .combat import expected_hits
        if weapon.get("weapon_type") not in ("battery", "lance"):
            return None
        gs = self.gs
        hulks = [s for s in gs.get_ships() if s.player != self.player
                 and s.status in ("drifting_hulk", "burning_hulk")]
        hulks = self._valid_targets(ship, weapon, hulks)
        ships = self._valid_targets(ship, weapon, self._live_enemies())
        h = min(hulks, key=lambda x: ship.distance_to(x)) if hulks else None
        if h is not None and any(ship.distance_to(e) < ship.distance_to(h) for e in ships):
            h = None
        if h is None:
            # Without a Trace (Xenos p.39): a Necron ship may fire on its own
            # side's hulks after a passed target priority test; a failed test
            # fires at the closest enemy as usual, so the shot is worth taking on
            # the same comparison (value x P(hit) beats the best ship shot)
            from .necrons import own_hulks_for
            own = self._valid_targets(ship, weapon, own_hulks_for(gs, ship))
            if not own:
                return None
            h = max(own, key=lambda x: (hulk_shot_vp(x, gs, self.player), x.id))
        value = hulk_shot_vp(h, gs, self.player)
        if value <= 0:
            return None
        p_any = 1.0 - math.exp(-max(0.0, expected_hits(ship, weapon, h, self.gs)))
        best_ship = max((shot_vp(ship, weapon, e, gs, self._committed.get(e.id, 0.0))
                         for e in ships), default=0.0) if hasattr(self, "_committed") else 0.0
        if p_any * value <= best_ship:
            return None
        gs.add_log(f"[AI] {ship.name} {weapon['name']}: shooting the hulk of {h.name} "
                   f"(about {p_any * value:.0f} VP if it blows up among enemies)")
        return h

    def _valid_targets(self, ship: Ship, weapon: Dict, enemies: List[Ship]) -> List[Ship]:
        valid = []
        for e in enemies:
            if not check_weapon_in_arc(ship, weapon, e.x, e.y):
                continue
            if not check_weapon_in_range(ship, weapon, e.x, e.y, e):
                continue
            los = check_los_clear(ship, e, self.gs.get_phenomena(),
                                  self.gs.get_blast_markers(), self.gs.ships)
            if not los.get("clear", True):
                continue
            if shadow_engines_hidden(ship, e, enemies):
                continue
            if mimic_hidden(self.gs, e, ship.player):
                continue                  # the Mimic Engine (Xenos p.4)
            from .star_forts import hidden_from
            if hidden_from(e, ship.x, ship.y):
                continue                  # a star fort quadrant facing away / the basilica
            valid.append(e)
        return valid

    def _pick_target(self, ship: Ship, weapon: Dict,
                     enemies: List[Ship]) -> Optional[Ship]:
        valid = []
        for e in enemies:
            if not check_weapon_in_arc(ship, weapon, e.x, e.y):
                continue
            if not check_weapon_in_range(ship, weapon, e.x, e.y, e):
                continue
            los = check_los_clear(ship, e,
                                  self.gs.get_phenomena(),
                                  self.gs.get_blast_markers(),
                                  self.gs.ships)
            if not los.get("clear", True):
                continue
            # Shadow Engines: escorts beyond 30cm that aren't the closest target
            if shadow_engines_hidden(ship, e, enemies):
                continue
            if mimic_hidden(self.gs, e, ship.player):
                continue                  # the Mimic Engine (Xenos p.4)
            from .star_forts import hidden_from
            if hidden_from(e, ship.x, ship.y):
                continue                  # a star fort quadrant facing away / the basilica
            valid.append(e)
        valid = self._veil_filter(ship, valid)
        if not valid:
            return None

        if self.difficulty == "very_easy":
            # owner: very easy shoots the closest valid target (no target
            # priority test needed)
            return self._enforce_target_priority(
                ship, weapon, min(valid, key=lambda e: ship.distance_to(e)), valid)
        # normal / hard / expert: the most expected VP for this weapon, counting the
        # fire already committed to each target this phase (owner guidance:
        # finish and cripple ships, no overkill, don't spread too thin)
        from .ai_hazards import shot_vp
        committed = getattr(self, "_committed", {})
        best = max(valid, key=lambda e: shot_vp(ship, weapon, e, self.gs,
                                                committed.get(e.id, 0.0)))
        if shot_vp(ship, weapon, best, self.gs, committed.get(best.id, 0.0)) <= 0:
            return min(valid, key=lambda s: s.hits_remaining / max(1, s.hits_max))
        best = self._enforce_target_priority(ship, weapon, best, valid)
        if best is None:
            return None                   # a living barrier held: nothing to fire at
        from .combat import expected_hits
        committed[best.id] = committed.get(best.id, 0.0) + expected_hits(ship, weapon, best, self.gs)
        self._committed = committed
        return best

    def _veil_filter(self, ship: Ship, valid: List[Ship]) -> List[Ship]:
        """Negative energy veils (Xenos p.45): a conserving Shroud can't be fired
        on without a passed target priority test. The test is taken only when
        every target is veiled (judgement: otherwise not worth spending it)."""
        from .necrons import veil_hidden
        if not any(veil_hidden(e) for e in valid):
            return valid
        gs = self.gs
        att = gs.get_ship_by_id(ship.id) or ship
        if att.target_priority_turn != gs.turn_number and all(veil_hidden(e) for e in valid):
            from .ai_rerolls import should_reroll

            def _want(a):
                left = self.tc.get_fleet_rerolls(a.player, a)
                return bool(left and should_reroll(a, "target priority", gs, left))
            actions.target_priority_test(gs, self.dice, self.tc, att.id, _want, tag="[AI] ")
            att = gs.get_ship_by_id(ship.id) or att
        if att.target_priority_turn == gs.turn_number and att.target_priority_passed:
            return valid
        return [e for e in valid if not veil_hidden(e)]

    def _enforce_target_priority(self, ship: Ship, weapon: Dict, wanted: Ship,
                                 valid: List[Ship]) -> Ship:
        """Target priority (s.13): a weapon fires at the nearest enemy in its arc
        unless the ship passes a target priority test (once per ship per turn,
        the result stands). A closer hulk may be fired on without a test (s.34).
        Same rule as the player's Fire dialog (`_check_target_priority`)."""
        gs = self.gs
        if wanted is not None and wanted.player == ship.player:
            # Without a Trace (Xenos p.39): its own side's hulk only after a passed
            # target priority test; failed, the closest valid enemy
            att = gs.get_ship_by_id(ship.id) or ship
            if att.target_priority_turn != gs.turn_number:
                actions.target_priority_test(gs, self.dice, self.tc, att.id, None, tag="[AI] ")
                att = gs.get_ship_by_id(ship.id) or att
            if att.target_priority_passed:
                return wanted
            foes = self._valid_targets(ship, weapon, self._live_enemies())
            return min(foes, key=lambda e: (ship.distance_to(e), e.id)) if foes else None
        if "tyranid" in ship.special_rules:
            # Tyranids (Xenos p.105): the closest enemy ship in range and arc or a
            # highlighted target; no target priority test needed or allowed
            from .tyranids import highlighted
            if highlighted(gs, ship, wanted) or not valid:
                return wanted
            return min(valid, key=lambda v: (ship.distance_to(v), v.id))
        from .necrons import veil_hidden
        from .eldar import dying_race_disabled
        visible = sorted((e for e in self._live_enemies() if e.status == "active"
                          and not veil_hidden(e) and not dying_race_disabled(gs, e)
                          and check_los_clear(ship, e, gs.get_phenomena(),
                                              gs.get_blast_markers(), gs.ships).get("clear", True)),
                         key=ship.distance_to)
        cv = visible[0] if visible else None
        from .tyranids import living_barrier
        if living_barrier(gs, ship, wanted):
            # Living Barrier (Xenos p.108): the protected ship only after a passed
            # target priority test at -1 Ld
            att = gs.get_ship_by_id(ship.id) or ship
            if att.target_priority_turn != gs.turn_number:
                actions.target_priority_test(gs, self.dice, self.tc, att.id, None,
                                             tag="[AI] ", ld_mod=-1)
                att = gs.get_ship_by_id(ship.id) or att
            if att.target_priority_passed:
                return wanted
            others = [v for v in valid if v.id != wanted.id]
            return min(others, key=ship.distance_to) if others else None
        from .subplots import punitive_target
        pt = punitive_target(gs, ship, valid)
        if pt is not None:
            cv = pt                           # Punitive Strike: must target it, or test
        if cv is None or wanted.id == cv.id or not any(v.id == cv.id for v in valid):
            return wanted                     # the closest isn't a target for this weapon
        from .planet_scenarios import priority_free
        if priority_free(gs, ship, wanted):
            return wanted                     # Exterminatus!: counts as the closest
        from .necrons import lightning_arc_free
        if lightning_arc_free(gs, ship, weapon, wanted):
            return wanted                     # lightning arc: closest in each of its arcs
        if (wanted.status in ("drifting_hulk", "burning_hulk")
                and ship.distance_to(wanted) < ship.distance_to(cv)):
            return wanted
        att = gs.get_ship_by_id(ship.id) or ship
        if att.target_priority_turn != gs.turn_number:
            from .ai_rerolls import should_reroll

            def _want(a):
                left = self.tc.get_fleet_rerolls(a.player, a)
                return bool(left and should_reroll(a, "target priority", gs, left))
            actions.target_priority_test(gs, self.dice, self.tc, att.id, _want, tag="[AI] ")
            att = gs.get_ship_by_id(ship.id) or att
        return wanted if att.target_priority_passed else next(v for v in valid if v.id == cv.id)

    def _log_damage(self, target: Ship, dmg: Dict):
        gs = self.gs
        if dmg.get("crits"):
            for c in dmg["crits"]:
                gs.add_log(f"[AI]   CRIT: {c}")
        if dmg.get("crippled"):
            gs.add_log(f"[AI]   {target.name} CRIPPLED")
        if dmg.get("destroyed"):
            gs.add_log(f"[AI]   {target.name} DESTROYED")

    # ── Ordnance phase ───────────────────────────────────────────────────────

    def run_ordnance_phase(self):
        gs = self.gs

        # Torpedo bombers launched on an earlier turn fire their salvos at the
        # start of the phase (s.21), so a Tiger Shark salvo moves with the
        # missiles below
        self._fire_torpedo_bombers()

        # Steer this player's guided missiles. Everything else moves when the
        # ordnance phase is resolved (OrdnanceMovementMixin).
        for o_dict in list(gs.ordnance):
            marker = OrdnanceMarker.from_dict(o_dict)
            if marker.owner_player != self.player or marker.moved_this_phase:
                continue
            if marker.can_turn:
                self._steer_guided_missile(marker)

        # Launch new ordnance. Targets are chosen by expected VP from the enemy's
        # actual state (after this turn's shooting) plus what this phase's
        # launches are planned to do (_ord_committed)
        self._ord_committed = {}
        # Planned arrivals this phase: {target id: {"torps": [(phase, strength, xy)],
        # "craft": [(phase, fighters, bombers, f_save, b_save)]}} for the turret
        # split (owner: co-ordinate bombers and missiles, s.28)
        self._ord_arrivals = {}
        if getattr(self, "aa_no_launch", False):
            return                    # AA: launches happen in the other ordnance phase
        enemies = self._live_enemies()
        self._fleet_defence = (self._plan_fleet_defence(enemies)
                               if enemies and self.difficulty != "very_easy" else None)
        from .scenarios import cannot_attack
        # Attack craft first, fleet-wide, then torpedoes and mines (owner): a
        # ship's CAP fighter removes a whole torpedo salvo (s.19, s.26), but only
        # one squadron of a wave, so craft reaching the target in the same phase
        # strip its CAP first (the engine resolves craft before torpedoes, and
        # the salvo's value counts the CAP left, `_torp_cap_factor`)
        for only in ("bays", "rest"):
            for ship in gs.player_ships(self.player):
                if ship.is_destroyed or ship.is_disengaged or ship.has_boarded or ship.aa_locked:
                    continue                      # boarding: no launches (s.32)
                if cannot_attack(gs, ship):
                    continue                      # on standby; a held Ghostship
                self._launch_ship_ordnance(ship, only)
        self._fleet_defence = None
        if self.difficulty != "very_easy":
            self._combine_squadron_waves()

    def _combine_squadron_waves(self):
        """Combining ordnance in squadrons (s.15): members of one squadron in
        contiguous base contact may combine their attack craft into one wave,
        measured from the member furthest from the target. The AI combines the
        strike craft (not CAP) its squadron members launched this phase, at the
        target most of them were given (judgement): one wave faces the turrets
        once, so more of it gets through (Impalers, bombers, assault boats).
        Torpedo salvos at one planned target are combined into one too.""" 
        from .ordnance import ATTACK_CRAFT_TYPES
        gs = self.gs
        ships = [s for s in gs.player_ships(self.player)
                 if s.squadron_id and not s.is_destroyed and not s.is_disengaged]
        by_sq = {}
        for s in ships:
            by_sq.setdefault(s.squadron_id, []).append(s)
        for members in by_sq.values():
            if len(members) < 2:
                continue
            # contiguous base contact components
            left = list(members)
            while left:
                comp, frontier = [left.pop(0)], None
                frontier = list(comp)
                while frontier:
                    a = frontier.pop()
                    for b in list(left):
                        if a.distance_to(b) <= a.base_radius + b.base_radius + 0.5:
                            left.remove(b)
                            comp.append(b)
                            frontier.append(b)
                ids = {s.id for s in comp}
                markers = [o for o in gs.ordnance
                           if o.get("launched_by") in ids and o.get("owner_player") == self.player
                           and o.get("ordnance_type") in ATTACK_CRAFT_TYPES
                           and o.get("launched_turn") == gs.turn_number
                           and not o.get("cap_ship_id") and not o.get("moved_this_phase")]
                # only the same ordnance combines (owner): Impalers with
                # Impalers, other attack craft with other attack craft
                for kind in ("impaler", "craft"):
                    group = [o for o in markers
                             if ("impaler" in (o.get("special_rules") or [])) == (kind == "impaler")]
                    if len({o["launched_by"] for o in group}) < 2:
                        continue
                    targets = [o.get("craft_target_id") for o in group if o.get("craft_target_id")]
                    target = max(targets, key=targets.count) if targets else None
                    ids_m = [o["id"] for o in group]
                    actions.form_craft_wave(gs, ids_m, "close")
                    if target:
                        actions.set_craft_target(gs, ids_m, target)
                        t = gs.get_ship_by_id(target)
                        if t is not None:
                            # measured from the member furthest from the target
                            launchers = [s for s in comp if s.id in {o["launched_by"] for o in group}]
                            far = max(launchers, key=lambda s: s.distance_to(t))
                            actions.place_craft(gs, ids_m, far.x, far.y)
                    gs.add_log(f"[AI] squadron {comp[0].squadron_id}: {len(ids_m)} "
                               f"{'Impalers' if kind == 'impaler' else 'attack craft'} "
                               f"combined into one wave")
                # Torpedoes (s.15): salvos of one type at one planned target
                # become one salvo, so the target's turrets fire at it once
                # (formations.combine_gain: never worse, often better)
                torps = [o for o in gs.ordnance
                         if o.get("launched_by") in ids and o.get("owner_player") == self.player
                         and str(o.get("ordnance_type", "")).startswith("torpedo")
                         and o.get("ordnance_type") != "torpedo_bomber"
                         and o.get("launched_turn") == gs.turn_number
                         and not o.get("moved_this_phase") and o.get("torp_target_id")]
                by_key = {}
                for o in torps:
                    by_key.setdefault((o["ordnance_type"], o["torp_target_id"]), []).append(o)
                for (_ot, tid), group in by_key.items():
                    if len({o["launched_by"] for o in group}) < 2:
                        continue
                    t = gs.get_ship_by_id(tid)
                    if t is None:
                        continue
                    far = max(group, key=lambda o: math.hypot(o["x"] - t.x, o["y"] - t.y))
                    actions.combine_salvos(gs, far["id"], [o["id"] for o in group])
                    gs.add_log(f"[AI] squadron {comp[0].squadron_id}: "
                               f"{sum(o.get('strength', 0) for o in group)} torpedoes "
                               f"combined into one salvo")

    def _fire_torpedo_bombers(self):
        """At the start of the ordnance phase, each torpedo bomber wave (or
        lone squadron) fires its salvo (2 a squadron, s.21) at the enemy ship
        within this phase's salvo move where it does most expected VP, aimed
        straight at it (ships don't move in the ordnance phase); it holds when
        none is in reach (the salvo is removed at the end of the phase)."""
        from .ordnance import torpedo_bomber_groups
        from .ai_hazards import torpedo_bomber_target, torpedo_bomber_heading
        for group in torpedo_bomber_groups(self.gs, self.player):
            best = torpedo_bomber_target(self.gs, group, self.player)
            if best is None or best[0] <= 0:
                continue
            e = best[1]
            heading = torpedo_bomber_heading(self.gs, group, self.player, e)
            salvo = actions.fire_bomber_salvo(self.gs, [m.id for m in group], heading, e.id)
            if salvo is not None:
                self.gs.add_log(f"[AI] torpedo bombers fire at {e.name}")

    def _steer_guided_missile(self, marker: OrdnanceMarker, our_phase: bool = True) -> None:
        """A Tau missile salvo's move (Tau Missiles: one turn of up to 45
        degrees at the start of its move, then 20-40cm, every ordnance phase):
        the approach planner's heading and first move length against its
        planned target while it can still reach it, else the enemy ship it is
        worth most against with the turns it can make (`salvo_approach`, owner:
        turning salvos don't manoeuvre like craft); with no plan, towards where
        the nearest enemy can end its next move, at full length."""
        gs = self.gs
        from .ai_hazards import salvo_approach
        max_t = getattr(marker, "turn_angle", 45) or 45
        aim = None
        plan = salvo_approach(marker, gs, our_phase=our_phase)
        if plan is not None:
            # Owner: come in on the weakest facing it can reach
            desired, length = plan["heading"] % 360, plan.get("length") or marker.speed
            aim = plan["target"]
        else:
            target = self._nearest_enemy_to(marker.x, marker.y)
            if target is None:
                desired, length = marker.heading, marker.speed
            else:
                # Owner: turning salvos lead too (less than straight ones, since
                # they steer again): out of reach this phase, head for the middle
                # of where the target can end its next move
                tx, ty = target.x, target.y
                if math.hypot(tx - marker.x, ty - marker.y) > (marker.speed or 0) + target.base_radius:
                    from .ai_hazards import enemy_move_samples
                    paths = enemy_move_samples(target)[0]
                    wsum = sum(p.weight for p in paths) or 1.0
                    tx = sum(p.weight * p[-1][0] for p in paths) / wsum
                    ty = sum(p.weight * p[-1][1] for p in paths) / wsum
                desired = math.degrees(math.atan2(ty - marker.y, tx - marker.x)) % 360
                length = marker.speed
        turn = max(-max_t, min(max_t, signed_angle_diff(desired, marker.heading)))
        length = max(20.0, min(40.0, float(length or 40.0)))
        actions.move_tau_missile(gs, marker.id, turn, length, aim)

    def _torpedo_kind_by_value(self, ship: Ship, weapon: dict, target: Ship) -> str:
        """The torpedo load worth most expected VP against `target` among the
        launcher's standard kinds (ordnance.torpedo_kind_options): standard
        torpedoes (Dark Eldar plasma re-roll their misses) by their hull hits
        (hull_hits_vp); boarding torpedoes one hit-and-run raid a hit
        (waves.raid_squadron_value, not an assault boat; off with the
        hit-and-run toggle); leech torpedoes one Thrusters Damaged a hit and no
        damage (its crit value without the extra damage). Hits after the
        target's turrets, on the Armour facing the launcher. "" = standard."""
        from .ordnance import torpedo_kind_options
        from .ai_hazards import torpedo_salvo_hits, hull_hits_vp
        gs = self.gs
        keys = {k for k, _ in torpedo_kind_options(ship, weapon, gs.rule_hit_and_run)}
        if not keys & {"boarding", "leech"}:
            return ""
        n = int(weapon.get("strength") or 0)
        if ship.is_crippled:
            n = (n + 1) // 2
        if n <= 0:
            return ""
        rules = list(ship.special_rules or [])
        xy = (ship.x, ship.y)
        vals = {"": hull_hits_vp(target, gs, 0.0,
                                 torpedo_salvo_hits(n, target, gs, xy, rules))}
        if "boarding" in keys:
            from .waves import raid_squadron_value
            hits = torpedo_salvo_hits(n, target, gs, xy, rules, "torpedo_boarding")
            vals["boarding"] = hits * raid_squadron_value(target, gs, ship.player, rules,
                                                          assault_boat=False)
        if "leech" in keys:
            # each hit an automatic Thrusters Damaged, no damage (Xenos p.6):
            # the effect measured on the target (hit_and_run.crit_effect_value,
            # its speed lost until every thruster hit is repaired), over the
            # salvo's exact hit distribution
            from .ai_hazards import torpedo_salvo_pmf
            from .hit_and_run import crit_effect_value
            pmf = torpedo_salvo_pmf(n, target, gs, xy, rules, "torpedo_leech")
            vals["leech"] = sum(q * crit_effect_value(target, "thrusters_damaged", gs,
                                                      ship.player, count=k)
                                for k, q in enumerate(pmf) if k and q > 1e-4)
        return max(vals, key=lambda k: (vals[k], k == ""))

    def _launch_ship_ordnance(self, ship: Ship, only: Optional[str] = None):
        """Launch the ship's ordnance; only "bays" (launch bays) or "rest"
        (torpedoes, mines...) when given."""
        gs = self.gs
        enemies = self._live_enemies()
        if not enemies:
            return

        bays_held = False
        for w_i, weapon in enumerate(ship.weapons):
            wtype = weapon.get("weapon_type", "")
            if only is not None and (wtype == "launch_bay") != (only == "bays"):
                continue

            if wtype == "torpedo" and ship.ordnance_loaded_torps:
                # Pick target whose predicted next position is best covered
                target = self._best_torp_target(ship, weapon, enemies)
                if target:
                    # Short burn torpedoes (if carried) for targets beyond a
                    # standard salvo's reach. Barrage bombs are for planetary
                    # assaults (assault points), which aren't modelled yet
                    kind, aim_weapon = "", weapon
                    once = unused_once_torpedoes(ship)
                    if (once and weapon.get("torpedo_type") != "guided"
                            and target.ship_type != "escort"):
                        # Save the one-per-game salvo for a capital ship
                        kind = next(k for k in ("vortex", "melta", "seeking") if k in once)
                    elif ("guided" in ship_torpedo_types(ship)
                          and weapon.get("torpedo_type") != "guided"):
                        # Owner: the enemy can only take control after a failed
                        # Leadership test (and a re-roll), so guide them freely
                        kind = "guided"
                    elif ("short_burn" in ship_torpedo_types(ship)
                            and weapon.get("torpedo_type") != "guided"
                            and ship.distance_to(target) > weapon.get(
                                "torpedo_speed", TORPEDO_SPEED_DEFAULT)):
                        kind = "short_burn"
                        aim_weapon = {**weapon, "torpedo_speed": SHORT_BURN_SPEED}
                    if not kind:
                        # plasma / standard, boarding or leech torpedoes by
                        # expected VP (owner: the AI must know its torpedo types)
                        kind = self._torpedo_kind_by_value(ship, weapon, target)
                    aim = self._torpedo_aim_heading(ship, aim_weapon, target)
                    from .dark_eldar import mimic_launch_blocked
                    if mimic_launch_blocked(gs, ship, aim):
                        continue          # the path meets a hidden mimic ship (update 63, C1)
                    # its in-flight turns follow the plan (torp_target_id)
                    m = actions.launch_salvo(gs, self.dice, ship.id, w_i, aim, kind, target.id)
                    if m is not None:
                        tsp = aim_weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) or 30
                        tph = 0 if ship.distance_to(target) <= tsp + target.base_radius else 1
                        self.__dict__.setdefault("_ord_arrivals", {}).setdefault(target.id, {}).setdefault(
                            "torps", []).append((tph, m.strength, (ship.x, ship.y)))
                    ship = gs.get_ship_by_id(ship.id)

            elif wtype == "mine_launcher" and ship.ordnance_loaded_mines:
                # Mines (s.17) home 10cm on the nearest enemy vessel in every
                # ordnance phase and stay active until destroyed: lay them when
                # they can reach an enemy within the horizon (mine_value > 0)
                from .ai_hazards import mine_value
                if mine_value(ship.x, ship.y, gs, self.player, weapon.get("strength", 1) or 1,
                              "phage_mines" in ship.special_rules) > 0.0:
                    actions.lay_ship_mines(gs, ship.id, w_i)
                    ship = gs.get_ship_by_id(ship.id)

            elif wtype == "launch_bay" and ship.ordnance_loaded_craft and not bays_held:
                # All of the ship's bays launch together: launching any craft
                # means reloading before launching again (s.15)
                bays = [w for w in ship.weapons if w.get("weapon_type") == "launch_bay"]
                bay_idx = {id(w): i for i, w in enumerate(ship.weapons)}
                from .ordnance import craft_type_allowed
                # no assault boats while hit-and-run raids are off (owner)
                craft_types = [ct for w in bays for ct in w.get("craft_types", [])
                               if craft_type_allowed(ct, [w], gs)]
                if not craft_types:
                    continue
                enemy_ord = [OrdnanceMarker.from_dict(o) for o in gs.ordnance
                             if o["owner_player"] != self.player]
                multi_role = ("thunderhawk", "fighta_bommer", "gun_cutter")
                if enemy_ord and self.difficulty != "very_easy":
                    wanted = multi_role + ("fury_fighter", "barracuda", "fighter")
                else:
                    wanted = multi_role + ("starhawk_bomber", "manta", "bomber")
                preferred = next((ct for ct in wanted if ct in craft_types), craft_types[0])
                if not enemy_ord and self.difficulty != "very_easy":
                    held = self._hold_bays(ship, bays, craft_types, enemies)
                    if held:
                        gs.add_log(f"[AI] {ship.name} keeps its bays loaded ({held})")
                        bays_held = True
                        continue
                # Craft in play beyond the fleet's bays must go first (s.15)
                excess = fleet_craft_excess(gs, self.player)
                if excess:
                    actions.recall(gs, self.player, ai_craft_to_recall(gs, self.player, excess))
                count = actions.roll_bays(gs, self.dice, ship.id, [bay_idx[id(w)] for w in bays],
                                          tag="[AI] ")
                count = min(count, fleet_craft_slots(gs, self.player, impaler_bays(bays)))
                alloc = (self._bay_allocation(ship, craft_types, count, enemies)
                         if count > 0 and self.difficulty != "very_easy" else None)
                plan = None
                if alloc is not None:
                    plan = alloc["strike"]
                    self._launch_defence(ship, bays, alloc, bay_idx)
                    count = sum(n for _ct, n in plan) if plan else 0
                else:
                    plan = self._wave_split(ship, craft_types, count, enemies,
                                            defending=bool(enemy_ord))
                if alloc is not None and not plan:
                    pass                         # all bays went to CAP / free fighters
                elif count > 0 and plan:
                    # Plain fighters + bombers: the wave planner's split against
                    # the nearest enemy ship (waves.plan_wave_against)
                    launched = []
                    for ct, n in plan:
                        if n > 0:
                            bay = next(w for w in bays if ct in w.get("craft_types", []))
                            launched += actions.launch_craft(gs, ship.id, bay_idx[id(bay)], ct, n)
                    if len(launched) > 1:
                        for group in self._wave_groups(launched, plan):
                            actions.form_craft_wave(gs, [m.id for m in group], "close")
                    # Fly at the chosen target; later launches this phase see its hits
                    tgt = getattr(self, "_strike_target", None)
                    if tgt:
                        actions.set_craft_target(gs, [m.id for m in launched], tgt[0])
                        oc = getattr(self, "_ord_committed", {})
                        oc[tgt[0]] = oc.get(tgt[0], 0.0) + tgt[1]
                        self._ord_committed = oc
                        self._strike_target = None
                elif count > 0:
                    bay = next(w for w in bays if preferred in w.get("craft_types", []))
                    launched = actions.launch_craft(gs, ship.id, bay_idx[id(bay)], preferred,
                                                    count)
                    if len(launched) > 1:            # the AI flies them as one wave (s.25)
                        actions.form_craft_wave(gs, [m.id for m in launched], "close")
                ship = gs.get_ship_by_id(ship.id)

    def _wave_groups(self, launched, plan):
        """The launched strike as one wave, or two when the strike planner chose
        two (`_strike_waves`): each craft type shared out, the first wave
        taking the odd one."""
        tgt = getattr(self, "_strike_target", None)
        counts = tuple(n for _ct, n in plan)
        key = (tgt[0], *counts) if tgt and len(counts) == 2 else None
        if not key or self.__dict__.get("_strike_waves", {}).get(key, 1) < 2:
            return [launched]
        first, second = [], []
        by_type = {}
        for m in launched:
            by_type.setdefault(m.ordnance_type, []).append(m)
        for ms in by_type.values():
            k = len(ms) - len(ms) // 2
            first += ms[:k]
            second += ms[k:]
        return [g for g in (first, second) if g]

    def _two_wave_value(self, tl, caps, wave, target, committed, f, b):
        """(value, expected hits) of launching f fighters + b bombers as two
        waves (fighters and bombers shared out, the first wave taking the odd
        one), or None when it can't help: fewer than two bombers, or fewer than
        two enemy shots on the way. Each wave survives the guns aimed at it
        (`split_wave_survival`), faces the turrets alone and gets half the
        interceptors; outcomes mixed over which waves get through."""
        from .ai_hazards import split_wave_survival, hull_hits_vp
        shots = tl.get("shots") or []
        if b < 2 or len(shots) < 2:
            return None
        s1, s2 = split_wave_survival(shots, 2)
        f1, b1 = f - f // 2, b - b // 2
        f2, b2 = f // 2, b // 2
        value = hits = 0.0
        for w, inp in caps:
            cap = inp["cap"]
            _v1, e1 = wave(dict(inp, cap=cap - cap // 2), f1, b1)
            _v2, e2 = wave(dict(inp, cap=cap // 2), f2, b2)
            gs = self.gs
            value += w * (s1 * s2 * hull_hits_vp(target, gs, committed, e1 + e2)
                          + s1 * (1 - s2) * hull_hits_vp(target, gs, committed, e1)
                          + (1 - s1) * s2 * hull_hits_vp(target, gs, committed, e2))
            hits += w * (s1 * e1 + s2 * e2)
        return value * tl["_disc_no_guns"], hits

    def _turret_split_bonus(self, target: Ship, phase: int, fighters: int, bombers: int,
                            f_save: int = 0, b_save: int = 0) -> float:
        """Extra hits a wave of `fighters` + `bombers` gains from torpedoes /
        missiles planned this phase to reach `target` in the same `phase`
        (ai_hazards.turret_split_gain; none against Ork turrets)."""
        from .ai_hazards import turret_split_gain
        torps = [t for t in getattr(self, "_ord_arrivals", {}).get(target.id, {}).get("torps", [])
                 if t[0] == phase]
        if not torps:
            return 0.0
        strength = sum(t[1] for t in torps)
        return turret_split_gain(target, self.gs, strength, fighters, bombers, f_save, b_save,
                                 torps[0][2])

    def _cap_strip_bonus(self, target: Ship, phase: int, squadrons: int,
                         committed: float = 0.0) -> float:
        """VP a wave of `squadrons` reaching `target` in `phase` adds by
        spending its CAP for our loaded torpedoes that can reach it in that
        phase this turn (launched after the bays, `run_ordnance_phase`): each
        salvo's expected VP (`torpedo_salvo_hits`) x how much likelier it gets
        through with the wave there (`_torp_cap_factor` with and without)."""
        if not any(o.get("cap_ship_id") == target.id for o in self.gs.ordnance):
            return 0.0
        from .ai_hazards import torpedo_salvo_hits, hull_hits_vp
        arrivals = self.__dict__.setdefault("_ord_arrivals", {})
        before = self._torp_cap_factor(target, phase)
        entry = arrivals.setdefault(target.id, {})
        entry.setdefault("craft", []).append((phase, 0, squadrons, 0, 0))
        try:
            after = self._torp_cap_factor(target, phase)
        finally:
            entry["craft"].pop()
        if after <= before:
            return 0.0
        total = 0.0
        for sh in self.gs.player_ships(self.player):
            if sh.is_destroyed or sh.is_disengaged or not sh.ordnance_loaded_torps:
                continue
            for w in sh.weapons:
                if w.get("weapon_type") != "torpedo":
                    continue
                speed = w.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) or TORPEDO_SPEED_DEFAULT
                reach = 0 if sh.distance_to(target) <= speed + target.base_radius else 1
                if reach != phase or not check_weapon_in_arc(sh, w, target.x, target.y):
                    continue
                hits = torpedo_salvo_hits(w.get("strength") or 0, target, self.gs,
                                          (sh.x, sh.y), rules=sh.special_rules)
                total += hull_hits_vp(target, self.gs, committed, hits)
        return total * (after - before)

    def _torp_cap_factor(self, target: Ship, phase: int) -> float:
        """The chance a salvo reaching `target` in `phase` meets no CAP (owner):
        a CAP fighter intercepting a salvo removes all of it (s.19, s.26:
        both markers removed, a resilient fighter staying on a save), so the
        salvo only gets through once the CAP is spent. Each of our attack
        craft squadrons due there in that phase (planned this phase or
        flying, `_craft_due`; the engine resolves craft before torpedoes) and
        each salvo of ours planned there earlier uses up one CAP squadron,
        unless that fighter makes its resilient save (exact binomial). The
        enemy launching more CAP before it arrives isn't counted."""
        caps = [o for o in self.gs.ordnance
                if o.get("cap_ship_id") == target.id and o.get("owner_player") == target.player]
        if not caps:
            return 1.0
        from .ordnance import craft_roles
        caps = [o for o in caps if "fighter" in craft_roles(o["ordnance_type"])]
        if not caps:
            return 1.0
        save = max((o.get("resilient_save") or 0) for o in caps)
        q = 1.0 - (max(0, 7 - save) / 6.0 if save else 0.0)   # a strip that sticks
        due = [d for d in self._craft_due(target) if d[0] == phase]
        n = sum(d[1] + d[2] for d in due)
        n += sum(1 for t in getattr(self, "_ord_arrivals", {}).get(target.id, {}).get("torps", [])
                 if t[0] == phase)
        need = len(caps)
        if n < need:
            return 0.0
        from math import comb
        return sum(comb(n, k) * q ** k * (1 - q) ** (n - k) for k in range(need, n + 1))

    def _craft_due(self, target: Ship):
        """Attack craft due at `target`, as [(phase, fighters, bombers)]: planned
        this phase (_ord_arrivals) and our craft already flying at it (arrival
        by ai_hazards.strike_timeline from where they are)."""
        from .ai_hazards import strike_timeline
        from .ordnance import craft_roles
        due = [(c[0], c[1], c[2]) for c in
               getattr(self, "_ord_arrivals", {}).get(target.id, {}).get("craft", [])]
        groups = {}
        for o in self.gs.ordnance:
            if (o["owner_player"] == self.player and o.get("craft_target_id") == target.id
                    and not o.get("cap_ship_id")):
                groups.setdefault(o.get("wave_id") or o["id"], []).append(o)
        for g in groups.values():
            f = sum(1 for o in g if craft_roles(o["ordnance_type"]) == ("fighter",))
            b = sum(1 for o in g if set(craft_roles(o["ordnance_type"])) == {"bomber"})
            if not b:
                continue
            tl = strike_timeline(g[0]["x"], g[0]["y"], min((o.get("speed") or 20) for o in g),
                                 target, self.gs, self.player)
            if tl is not None:
                due.append((tl["phase"], f, b))
        return due

    def _hold_bays(self, ship: Ship, bays, craft_types, enemies) -> str:
        """Whether to keep the bays loaded this turn (a reason, or "" to launch).
        A launch means a Reload Ordnance order before the next one (s.15): a
        Leadership test, odds p. Launching now is worth V_now + p x V_next,
        holding V_next, so hold when (1 - p) x V_next > V_now. V_next: the same
        strike a turn later from a turn closer (_strike_option(next_turn=True),
        two ordnance phases of PHASE_DISCOUNT), or the CAP the enemy's loaded
        carriers would call for by then. Out of the strike planner's reach (no
        enemy within three moves of the fastest craft) the bays are always held.
        Within reach a turn's closure (both ships' moves) saves about as much
        flight as a turn's delay costs, so with fair reload odds this rarely
        holds; it does when the odds are poor and next turn's launch or CAP is
        worth clearly more."""
        from .ordnance import craft_stats, bay_launch_capacity
        from .ai_hazards import p_sum_at_most
        count = min(bay_launch_capacity(ship, bays, None)[0],
                    fleet_craft_slots(self.gs, self.player, impaler_bays(bays)))
        if count <= 0:
            return ""
        # Out of the strike planner's reach (3 moves of the fastest craft): hold.
        # Craft flying that far face reactive fighters, turrets and guns on the
        # way and can't fly CAP meanwhile, which the values below don't capture
        fast = max((craft_stats(ct, bays)[1] or 20) for ct in set(craft_types))
        if all(ship.distance_to(e) > 3 * fast for e in enemies):
            return f"no enemy within {3 * fast}cm"
        now = self._strike_option(ship, craft_types, count, enemies)
        if now is None:
            return ""
        nxt = self._strike_option(ship, craft_types, count, enemies, next_turn=True)
        v_now, v_next = now[0], (nxt[0] if nxt else 0.0)
        friends = [s for s in self.gs.get_ships() if s.player == self.player
                   and not s.is_destroyed and not s.is_disengaged]
        cap = sorted((t[0] for t in self._anticipated_strike_slots(friends)), reverse=True)
        v_next = max(v_next, sum(cap[:count]))
        p = p_sum_at_most(2, min(10, ship.leadership or 8))
        if (1 - p) * v_next > v_now + 1e-9:
            return (f"launching now ~{v_now:.0f} VP, next turn ~{v_next:.0f} VP; "
                    f"reload odds {p:.0%}")
        return ""

    def _wave_split(self, ship: Ship, craft_types, count: int, enemies,
                    defending: bool):
        """[(type, n), ...] for one strike wave (_strike_option) when there are
        2+ squadrons and no enemy ordnance to defend against, else None (then
        the AI keeps launching fighters; used when _bay_allocation can't plan)."""
        if count < 2 or self.difficulty == "very_easy" or defending or not enemies:
            return None
        opt = self._strike_option(ship, craft_types, count, enemies)
        if opt is None:
            return None
        value, plan, label, target, ev = opt
        self.gs.add_log(f"[AI] {ship.name} wave vs {target.name}: {label} "
                        f"(about {value:.0f} VP)")
        self._strike_target = (target.id, ev)
        self._note_craft_arrival(target, plan)
        return plan

    def _note_craft_arrival(self, target: Ship, plan) -> None:
        """Record a planned fighter / bomber wave's arrival phase for the turret
        split (torpedoes launched later this phase can join it)."""
        if not plan or len(plan) != 2:
            return
        (_fk, f), (_bk, b) = plan
        ph = getattr(self, "_strike_phase", {}).get((target.id, f, b))
        if ph is not None and b:
            self.__dict__.setdefault("_ord_arrivals", {}).setdefault(target.id, {}).setdefault("craft", []).append(
                (ph, f, b, 0, 0))

    def _strike_option(self, ship: Ship, craft_types, count: int, enemies,
                       next_turn: bool = False):
        """Best strike of `count` squadrons against the nearest enemy ship, in
        expected VP: the wave planner's fighter / bomber split, or all assault
        boats (they ignore Armour, To do 1b). (value, [(type, n)], label,
        target), or None when the bays can't strike (multi-role craft use the
        s.24 / s.27 choices; no bombers or boats)."""
        from .waves import (split_craft_types, wave_plan_inputs,
                            expected_survivors, raid_squadron_value)
        from .ordnance import craft_roles, craft_stats
        if count < 1 or not enemies:
            return None
        cts = tuple(dict.fromkeys(craft_types))
        bays = [w for w in ship.weapons if w.get("weapon_type") == "launch_bay"]
        stats = {ct: craft_stats(ct, bays) for ct in cts}
        if any(len(craft_roles(st[0])) > 1 for st in stats.values()):
            return None
        types = split_craft_types(ship, cts)
        bomber = next((ct for ct, st in stats.items()
                       if set(craft_roles(st[0])) == {"bomber"}), None)
        boat = next((ct for ct, st in stats.items()
                     if set(craft_roles(st[0])) == {"assault_boat"}), None)
        if not getattr(self.gs, "rule_hit_and_run", True):
            boat = None
        tb = next((ct for ct, st in stats.items() if st[0] == "torpedo_bomber"), None)
        if not bomber and not boat and not tb:
            return None
        from .ai_hazards import hull_hits_vp
        committed = getattr(self, "_ord_committed", {})
        speed = min((stats[ct][1] or 20) for ct in (bomber, boat, tb) if ct)
        near = min(enemies, key=lambda e: ship.distance_to(e))
        # Owner: focus on the easiest, most valuable targets in reach, by
        # expected VP (bomber hits through damage_vp's thresholds, counting the
        # enemy's actual damage and this phase's other launches; raids by
        # raid_squadron_value), less for targets further away
        def closure(e):
            # next_turn: the same launch a turn later, each side having moved closer
            return ((ship.effective_speed or 0) + (e.effective_speed or 0)) if next_turn else 0.0
        targets = [e for e in enemies
                   if ship.distance_to(e) - closure(e) <= 3 * speed] or [near]
        options = []
        self._strike_phase = {}
        from .ai_hazards import (best_route, phase_weight, strike_timeline,
                                 interception_cases, _predicted_positions)
        for target in targets:
            base_inputs = wave_plan_inputs(target, self.gs)
            # craft may fly round obstacles (owner): best of straight line / detours
            route = best_route(ship.x, ship.y, target.x, target.y, self.gs, "craft", speed,
                               target=target)
            ratio = max(1.0, route[2] / max(1.0, ship.distance_to(target)))
            # Valued when it lands (To do 2): the arrival phase (phase_weight),
            # enemy guns on the way, reactive CAP, the raid's repair window
            tls = {}

            def timeline(spd):
                """strike_timeline for a wave of speed `spd` (a wave moves at its
                slowest craft's speed, s.25), with the discount and CAP cases."""
                if spd not in tls:
                    if next_turn:
                        # the same launch a turn later: we move a mean move closer and
                        # the target is where it will be at our next ordnance phase
                        mv = 0.75 * (ship.effective_speed or 0)
                        d = ship.distance_to(target) or 1.0
                        lx = ship.x + (target.x - ship.x) * min(1.0, mv / d)
                        ly = ship.y + (target.y - ship.y) * min(1.0, mv / d)
                        tl = strike_timeline(lx, ly, spd, _predicted_positions(target, True)[2],
                                             self.gs, self.player, ratio)
                        offset = 2
                    else:
                        tl = strike_timeline(ship.x, ship.y, spd, target, self.gs,
                                             self.player, ratio)
                        offset = 0
                    if tl is None:
                        tls[spd] = None
                    else:
                        # Interceptors on the way, each meeting the wave's lead
                        # like CAP (s.19 / s.25): the target's CAP and other
                        # carriers' launches (REACTIVE_CAP_WEIGHT), fighters
                        # already flying (AIRBORNE_INTERCEPT_WEIGHT); every mix
                        caps = [(w, dict(base_inputs, cap=base_inputs["cap"] + ec))
                                for w, ec in interception_cases(tl)]
                        disc = route[1] * tl["survival"] * phase_weight(tl["phase"] + offset)
                        tl = dict(tl, _disc_no_guns=route[1] * phase_weight(tl["phase"] + offset))
                        tls[spd] = (tl, disc, caps)
                return tls[spd]

            def mixed(fn, caps):
                """fn(inputs) -> (value, ev, cases) mixed over the reactive-CAP
                cases; cases [(weight, value)] for risk_value."""
                v = e = 0.0
                vals = []
                for w, inp in caps:
                    a, b = fn(inp)
                    v, e = v + w * a, e + w * b
                    vals.append((w, a))
                return v, e, vals

            def risk_value(vals, disc, tl_x):
                """The strike as a gamble (To do 2, risk preference): it gets
                past the enemy guns on the way (survival) or not, and meets
                each interception case; its certainty equivalent for the game
                state (certainty_equivalent: its expected value, v x disc,
                without a turn limit; behind, gambles are worth more)."""
                from .ai_hazards import certainty_equivalent
                rest = tl_x.get("_disc_no_guns") or disc
                surv = min(1.0, disc / rest) if rest else 0.0
                outs = [(w * surv, a * rest) for w, a in vals] + [(1.0 - surv, 0.0)]
                return certainty_equivalent(self.gs, self.player, outs)
            c = committed.get(target.id, 0.0)
            if types:
                fk, bk, f_save, b_save = types

                def wave(inp, f=0, b=0):
                    from .waves import wave_split_value, bombers_reroll
                    t = inp["turrets"]
                    pp = craft_turret_p(target, ship.special_rules)
                    ev = wave_split_value(f, b, t, t + inp["massed"], inp["cap"],
                                          inp["armour"], pp, f_save, b_save, inp["cap_save"],
                                          b_reroll=bombers_reroll(ship.special_rules))
                    return hull_hits_vp(target, self.gs, c, ev), ev
                # The split against every interception case on the way (owner:
                # expected interceptors meet the lead, so our fighters may lead)
                best_split = None
                for f in range(count + 1):
                    b = count - f
                    spd = min((stats[k][1] or 20) for k, n in ((fk, f), (bk, b)) if n)
                    got = timeline(spd)
                    if not got:
                        continue
                    tl_s, disc, caps = got
                    v, ev, vals = mixed(lambda inp, f=f, b=b: wave(inp, f, b), caps)
                    # Owner: co-ordinate with torpedoes / missiles reaching it in the
                    # same phase: its turrets can't shoot down both (s.28)
                    syn = self._turret_split_bonus(target, tl_s["phase"], f, b,
                                                   f_save, b_save)
                    if syn:
                        sv = hull_hits_vp(target, self.gs, c + ev, syn)
                        v += sv
                        ev += syn
                        vals = [(w, a + sv) for w, a in vals]
                    # Owner: the wave also strips the target's CAP for our
                    # torpedoes reaching it in the same phase (a CAP fighter
                    # takes a whole salvo, one squadron of a wave)
                    strip = self._cap_strip_bonus(target, tl_s["phase"], f + b, c)
                    if strip:
                        v += strip
                        vals = [(w, a + strip) for w, a in vals]
                    rv = risk_value(vals, disc, tl_s)
                    if best_split is None or rv > best_split[0] + 1e-9:
                        best_split = (rv, f, b, ev, tl_s["phase"], 1)
                    # Two waves instead of one (To do 2): one hit removes a whole
                    # wave (s.25), but each enemy weapon fires at one marker, so
                    # splitting spreads the guns; each wave then faces the
                    # turrets and suppresses alone, and the CAP is shared
                    two = self._two_wave_value(tl_s, caps, wave, target, c, f, b)
                    if two and two[0] > best_split[0] + 1e-9:
                        best_split = (two[0], f, b, two[1], tl_s["phase"], 2)
                if best_split:
                    v, f, b, ev, ph, n_waves = best_split
                    label = f"{f} fighters + {b} bombers" + (" in two waves" if n_waves > 1
                                                             else "")
                    options.append((v, [(fk, f), (bk, b)], label, target, ev))
                    self._strike_phase[(target.id, f, b)] = ph
                    self.__dict__.setdefault("_strike_waves", {})[(target.id, f, b)] = n_waves
            elif bomber:
                from .waves import best_wave_split, bombers_reroll

                def bombers(inp):
                    t = inp["turrets"]
                    pp = craft_turret_p(target, ship.special_rules)
                    _f, _b, ev = best_wave_split(count, t, t + inp["massed"], inp["cap"],
                                                 inp["armour"], pp, 0, stats[bomber][2] or 0,
                                                 inp["cap_save"],
                                                 b_reroll=bombers_reroll(ship.special_rules))
                    return hull_hits_vp(target, self.gs, c, ev), ev
                got = timeline(stats[bomber][1] or 20)
                if got:
                    _tl, disc, caps = got
                    v, ev, vals = mixed(bombers, caps)
                    options.append((risk_value(vals, disc, _tl), [(bomber, count)],
                                    f"{count} bombers", target, ev))
            got = timeline(stats[boat][1] or 20) if boat else None
            if got and boat == "impaler" and got[0]["phase"] > 1:
                # Impalers are removed at the start of our next turn (lack of
                # fuel, Xenos p.5): only a strike landing in this ordnance phase
                # or the enemy's next one counts
                got = None
            if got:
                tl, disc, caps = got
                raid = raid_squadron_value(
                    target, self.gs, self.player,
                    list(ship.special_rules) + (["impaler"] if boat == "impaler" else []),
                    end_phases=tl["end_phases"])

                def boats(inp):
                    pp = craft_turret_p(target, ship.special_rules)
                    through = expected_survivors(count, inp["turrets"] + inp["massed"],
                                                 inp["cap"], pp, stats[boat][2] or 0,
                                                 inp["cap_save"])
                    return through * raid, 0.0
                v, _e, vals = mixed(boats, caps)
                options.append((risk_value(vals, disc, tl), [(boat, count)],
                                f"{count} assault boats", target, 0.0))
            got = timeline(stats[tb][1] or 20) if tb else None
            if got:
                # Torpedo bombers (s.21): the squadrons that get past the
                # interceptors fire a salvo of 2 each (Tiger Sharks: Tau
                # missiles, 5/6 of it through), which the target's turrets
                # shoot at (4+ each), on the facing it hits; they never meet
                # the turrets as craft
                tl, disc, caps = got
                from .ai_hazards import p_hit as _ph
                tiger = tb == "tiger_shark"

                def tbs(inp):
                    pp = craft_turret_p(target, ship.special_rules)
                    through = expected_survivors(count, 0, inp["cap"], pp, stats[tb][2] or 0,
                                                 inp["cap_save"])
                    strength = 2 * through * (5 / 6 if tiger else 1.0)
                    hits = max(0.0, strength - 0.5 * inp["turrets"]) * _ph(
                        target.armor_vs(ship.x, ship.y))
                    return hull_hits_vp(target, self.gs, c, hits), hits
                v, ev, vals = mixed(tbs, caps)
                options.append((risk_value(vals, disc, tl), [(tb, count)],
                                f"{count} torpedo bombers", target, ev))
        if not options:
            return None
        value, plan, label, target, ev = max(options, key=lambda o: o[0])
        return value, plan, label, target, ev

    def _bay_allocation(self, ship: Ship, craft_types, count: int, enemies):
        """CAP vs free fighters vs strike (owner: a trade-off; HANDOFF "AI design").
        Greedy over the ship's launch slots in one VP currency: each slot goes to
        whichever is worth more now -
          - a fighter against the next uncovered enemy threat (intercept_gain:
            a whole salvo or mine, or the next squadron of a wave): on CAP for the
            friendly ship it is closing on (full value; CAP always intercepts,
            s.26) if the fighters can reach that ship, else free (0.75) if the
            threat is within the fighters' reach;
          - one more squadron in the strike (its value with k + 1 squadrons minus
            with k, _strike_option).
        Threats our fighters already fly at count as covered. Returns {"strike":
        [(type, n)], "cap": [(ship_id, n)], "free": n, "fighter": type}, or None
        when the bays have no plain fighter type (multi-role craft)."""
        from .ordnance import craft_roles, craft_stats
        bays = [w for w in ship.weapons if w.get("weapon_type") == "launch_bay"]
        stats = {ct: craft_stats(ct, bays) for ct in dict.fromkeys(craft_types)}
        if any(len(craft_roles(st[0])) > 1 for st in stats.values()):
            return None
        fighter = next((ct for ct, st in stats.items()
                        if set(craft_roles(st[0])) == {"fighter"}), None)
        if fighter is None:
            return None
        spd = stats[fighter][1] or 30
        gs = self.gs
        fleet = getattr(self, "_fleet_defence", None)
        if fleet is not None and ship.id in fleet["carriers"]:
            # Fleet-wide plan (_plan_fleet_defence): only the threats this
            # carrier was given; the others are covered by better-placed carriers
            threats = list(fleet["assigned"].get(ship.id, []))
        else:
            threats = [t for slot in self._threat_slots()
                       for t in [self._slot_for(ship, spd, slot)] if t]
        threats.sort(key=lambda t: -t[0])
        cache = {0: (0.0, None)}

        def strike(k):
            if k not in cache:
                opt = self._strike_option(ship, craft_types, k, enemies)
                cache[k] = (opt[0], opt) if opt else (0.0, None)
            return cache[k][0]
        # Strike values are far from linear (fighters suppress turrets, a big
        # wave cripples), so choose how many slots defend exactly: j maximising
        # strike(count - j) + the j best threat gains
        threats = [t for t in threats if t[0] > 0]
        j = self._best_defence_count(count, [t[0] for t in threats], strike)
        cap, free = {}, 0
        for _g, kind, sid in threats[:j]:
            if kind == "cap":
                cap[sid] = cap.get(sid, 0) + 1
            else:
                free += 1
        k = count - j
        plan = None
        if k:
            strike(k)
            opt = cache[k][1]
            if opt:
                value, plan, label, target, ev = opt
                gs.add_log(f"[AI] {ship.name} strike vs {target.name}: {label} "
                           f"(about {value:.0f} VP)")
                self._strike_target = (target.id, ev)
                self._note_craft_arrival(target, plan)
            else:
                free += k                 # nothing to strike with: fighters go free
        if cap or free:
            gs.add_log(f"[AI] {ship.name} keeps {sum(cap.values())} fighter(s) on CAP, "
                       f"{free} free against incoming ordnance")
        return {"strike": plan, "cap": list(cap.items()), "free": free, "fighter": fighter}

    @staticmethod
    def _best_defence_count(count, gains, strike):
        """j in 0..min(count, len(gains)) maximising strike(count - j) +
        sum(gains[:j]) (gains best first); ties keep the strike."""
        best_j, best_v, acc = 0, strike(count), 0.0
        for j in range(1, min(count, len(gains)) + 1):
            acc += gains[j - 1]
            v = strike(count - j) + acc
            if v > best_v + 1e-9:
                best_j, best_v = j, v
        return best_j

    def _threat_slots(self):
        """Enemy ordnance a fighter could meet, one entry per fighter it would
        take: (gain, marker x, y, guard ship id or None, threat key, k). A salvo or
        mine is one slot; a wave one per squadron, lead first (intercept_gain).
        Threats our fighters already fly at count as covered."""
        import math as _m
        from .ai_hazards import intercept_gain
        gs = self.gs
        covered = {o.get("craft_target_id") for o in gs.ordnance
                   if o["owner_player"] == self.player and o.get("craft_target_id")}
        friends = [s for s in gs.get_ships() if s.player == self.player
                   and not s.is_destroyed and not s.is_disengaged]
        slots, seen_waves = [], set()
        for o in gs.ordnance:
            if o["owner_player"] == self.player or o.get("cap_ship_id"):
                continue
            m = OrdnanceMarker.from_dict(o)
            if m.wave_id:
                if m.wave_id in seen_waves:
                    continue
                seen_waves.add(m.wave_id)
            if m.id in covered:
                continue
            n_sq = (sum(1 for x in gs.ordnance if x.get("wave_id") == m.wave_id)
                    if m.wave_id else 1)
            # The friendly ship it is closing on: nearest within its move + 15cm
            reach = (m.speed or 20) + 15.0
            near = [f for f in friends if _m.hypot(f.x - m.x, f.y - m.y) <= reach]
            guard = min(near, key=lambda f: _m.hypot(f.x - m.x, f.y - m.y)) if near else None
            for k in range(n_sq):
                g = intercept_gain(gs, self.player, m, already=k)
                if g <= 0:
                    break
                slots.append((g, m.x, m.y, guard, m.wave_id or m.id, k))
        # Fighters already on CAP for a ship intercept whatever reaches it (s.26):
        # each takes one of the slots closing on that ship, the most valuable first
        cap_left = {}
        for o in gs.ordnance:
            if o["owner_player"] == self.player and o.get("cap_ship_id"):
                cap_left[o["cap_ship_id"]] = cap_left.get(o["cap_ship_id"], 0) + 1
        drop = set()
        for idx in sorted(range(len(slots)), key=lambda i: -slots[i][0]):
            guard = slots[idx][3]
            if guard is not None and cap_left.get(guard.id, 0) > 0:
                cap_left[guard.id] -= 1
                drop.add(idx)
        slots = [t for i, t in enumerate(slots) if i not in drop]
        slots += self._anticipated_strike_slots(friends, cap_left)
        return slots

    # Weight on a strike the enemy hasn't launched yet: it may not launch, may
    # go for another ship, and its wave may lead with a fighter (judgement)
    ANTICIPATED_STRIKE_WEIGHT = 0.5

    def _anticipated_weight(self) -> float:
        """ANTICIPATED_STRIKE_WEIGHT scaled by the air balance (owner: carrier
        doctrine): out-carriered, expect more enemy strikes and fly more CAP /
        interception; dominant, less (x enemy / our launch capacity, kept to
        0.5-1.8 times: 0.25-0.9)."""
        from .ai_hazards import air_balance
        ours, theirs = air_balance(self.gs, self.player)
        ratio = theirs / max(1, ours) if theirs else 0.0
        return self.ANTICIPATED_STRIKE_WEIGHT * max(0.5, min(1.8, ratio)) if theirs else 0.0

    TELEPORT_SHIELDS_DOWN = 0.3   # judgement: chance enemy guns drop our shields first

    def _teleport_exposure(self, ship: Ship, x: float, y: float, target: Ship) -> float:
        """To do 8 j (2), defence: ending within an enemy teleporter's reach
        (teleport range + its move) risks its end-phase raid (s.31) when our
        shields may be down by then (certain if blast markers at the end point
        already cover them, else TELEPORT_SHIELDS_DOWN) and we have no more hits
        left than it. The raid's expected VP (waves.raid_squadron_value), in the
        planner's firepower units. Nothing unless teleports and hit-and-run
        raids are on (owner)."""
        gs = self.gs
        if self.difficulty == "very_easy" or not (getattr(gs, "rule_teleport", False)
                                             and getattr(gs, "rule_hit_and_run", False)):
            return 0.0
        if ship.ship_type == "escort" and ship.hits_max < 3:
            return 0.0
        from .hit_and_run import teleport_range
        from .waves import raid_squadron_value
        from .ai_hazards import blast_markers_at
        from .geometry import current_shields
        vp = 0.0
        for e in self._live_enemies():
            if "teleport_assault" not in e.special_rules or e.is_crippled:
                continue
            if ship.hits_remaining > e.hits_remaining:
                continue
            if math.hypot(e.x - x, e.y - y) > teleport_range(e) + (e.effective_speed or 0):
                continue
            shields = current_shields(ship, gs.get_blast_markers())
            down = 1.0 if blast_markers_at(ship, (x, y), gs) >= shields else \
                self.TELEPORT_SHIELDS_DOWN
            vp += down * raid_squadron_value(ship, gs, e.player, e.special_rules,
                                             assault_boat=False, teleport=True)
        if vp <= 0:
            return 0.0
        return _move_vp_to_fp(vp, target, gs)

    def _boarding_reach(self, ship: Ship, x: float, y: float, target: Ship) -> float:
        """To do 8 h: an end position in base contact with an enemy gains the
        boarding action's net value (`_boarding_gain`), in the planner's
        firepower units. Only with the boarding rule on (owner)."""
        if self.difficulty == "very_easy" or not getattr(self.gs, "rule_boarding", False):
            return 0.0
        from .geometry import BASE_CONTACT_MARGIN_CM

        at = _dc_replace(ship, x=x, y=y)
        best = 0.0
        for e in self._live_enemies():
            if math.hypot(e.x - x, e.y - y) <= e.base_radius + ship.base_radius + BASE_CONTACT_MARGIN_CM:
                best = max(best, self._boarding_gain(at, e))
        if best <= 0:
            return 0.0
        return _move_vp_to_fp(best, target, self.gs)

    def _teleport_reach(self, ship: Ship, x: float, y: float, target: Ship,
                        order: str = "") -> float:
        """To do 8 j (1), offence: a teleporter (s.31: not crippled, on no order
        but Lock On / Reload Ordnance) ending within teleport range of an enemy
        with no more hits left than it gains the best raid there (waves.
        raid_squadron_value) x the chance the target's shields are down in our
        end phase: 1 if they already are, 0.6 if our fleet's guns this turn
        are expected to put at least that many hits on it (`_our_hits`), else
        0.1 (judgement), in the planner's firepower units. Nothing unless
        teleports and hit-and-run raids are on (owner)."""
        gs = self.gs
        if self.difficulty == "very_easy" or not (getattr(gs, "rule_teleport", False)
                                             and getattr(gs, "rule_hit_and_run", False)):
            return 0.0
        if "teleport_assault" not in ship.special_rules or ship.is_crippled:
            return 0.0
        if order not in ("", "none", SpecialOrder.LOCK_ON.value,
                         SpecialOrder.RELOAD_ORDNANCE.value):
            return 0.0
        from .hit_and_run import teleport_range
        from .waves import raid_squadron_value

        from .geometry import current_shields
        ours = getattr(self, "_our_hits", {}) or {}
        best = 0.0
        for e in self._live_enemies():
            if e.hits_remaining > ship.hits_remaining:
                continue
            if e.ship_type == "escort" and e.hits_max < 3:
                continue
            if math.hypot(e.x - x, e.y - y) > teleport_range(ship) + e.base_radius:
                continue
            sh = current_shields(e, gs.get_blast_markers())
            p = 1.0 if sh <= 0 else (0.6 if ours.get(e.id, 0.0) >= sh else 0.1)
            best = max(best, p * raid_squadron_value(e, gs, self.player, ship.special_rules,
                                                     assault_boat=False, teleport=True))
        if best <= 0:
            return 0.0
        return _move_vp_to_fp(best, target, gs)

    def _carrier_exposure(self, ship: Ship, x: float, y: float, target: Ship) -> float:
        """Owner: when the enemy has more launch capacity, protect our carriers.
        The expected VP of enemy strikes that could reach this end position (each
        loaded enemy carrier with bombers / assault boats within its move + its
        craft's speed: its squadrons at a bomber squadron's value against this
        ship, shared over our ships in that reach, x the doctrine weight),
        counted for carriers only and weighted by the share of our launch
        capacity this ship carries, doubled when the enemy out-carriers us; in
        the planner's firepower units."""
        if self.difficulty == "very_easy":
            return 0.0
        from .ai_hazards import air_balance, _bays
        from .ordnance import craft_roles, craft_stats, bay_launch_capacity
        from .waves import bomber_squadron_value, bombers_reroll
        mine = _bays(ship)
        if not mine:
            return 0.0
        ours, theirs = air_balance(self.gs, self.player)
        if not theirs:
            return 0.0
        share = bay_launch_capacity(ship, mine, None)[0] / max(1, ours)
        doctrine = 2.0 if theirs > ours else 1.0
        moved = _dc_replace(ship, x=x, y=y)
        friends = [f for f in self.gs.get_ships() if f.player == self.player
                   and not f.is_destroyed and not f.is_disengaged]
        vp = 0.0
        for e in self.gs.get_ships():
            if (e.player == self.player or e.is_destroyed or e.is_disengaged
                    or not e.ordnance_loaded_craft):
                continue
            bays = _bays(e)
            strike_speeds = [craft_stats(ct, bays)[1] or 20 for w in bays
                             for ct in w.get("craft_types", [])
                             if set(craft_roles(craft_stats(ct, bays)[0])) & {"bomber",
                                                                              "assault_boat"}]
            if not strike_speeds:
                continue
            reach = (e.effective_speed or 0) + max(strike_speeds)
            if math.hypot(e.x - x, e.y - y) > reach:
                continue
            others = sum(1 for f in friends if f.id != ship.id
                         and math.hypot(e.x - f.x, e.y - f.y) <= reach)
            n = bay_launch_capacity(e, bays, None)[0]
            vp += n * bomber_squadron_value(moved, self.gs,
                                            reroll=bombers_reroll(e.special_rules)) / (1 + others)
        vp *= self._anticipated_weight() * (1 + share) * doctrine
        return _move_vp_to_fp(vp, target, self.gs)

    def _anticipated_strike_slots(self, friends, cap_left=None):
        """CAP against enemy strikes not launched yet (To do 1): fighters on CAP
        stay with their ship until removed (s.26), so a ship within reach of an
        enemy carrier with loaded bombers / assault boats (its move + the craft's
        speed) gains by one fighter per enemy squadron that could come: each
        removes one squadron (s.19). Value per slot: that squadron's value against
        the ship (waves.bomber_squadron_value / raid_squadron_value), split
        evenly over the ships in that carrier's reach, x ANTICIPATED_STRIKE_WEIGHT.
        Fighters already on CAP for the ship (`cap_left`: those not already taken
        by launched threats) take the best slots first. Slots are
        (gain, None, None, guard, key, k): CAP only."""
        from .ordnance import craft_roles, craft_stats, bay_launch_capacity
        from .waves import bomber_squadron_value, raid_squadron_value, bombers_reroll
        gs = self.gs
        per_ship = {}                    # ship id -> [(value, squadrons)]
        for e in gs.get_ships():
            if (e.player == self.player or e.is_destroyed or e.is_disengaged
                    or not e.ordnance_loaded_craft):
                continue
            bays = [w for w in e.weapons if w.get("weapon_type") == "launch_bay"]
            roles, speed = set(), None
            for ct in {ct for w in bays for ct in w.get("craft_types", [])}:
                st = craft_stats(ct, bays)
                r = set(craft_roles(st[0]))
                if r - {"fighter"}:
                    roles |= r
                    speed = min(speed or 99, st[1] or 20)
            if not roles:
                continue
            n = bay_launch_capacity(e, bays, None)[0]
            reach = (e.effective_speed or 0) + speed
            near = [f for f in friends if e.distance_to(f) <= reach]
            for f in near:
                v = 0.0
                if roles & {"bomber"}:
                    v = bomber_squadron_value(f, gs, reroll=bombers_reroll(e.special_rules))
                if roles & {"assault_boat"} and getattr(gs, "rule_hit_and_run", True):
                    v = max(v, raid_squadron_value(f, gs, e.player, e.special_rules))
                g = self._anticipated_weight() * v / len(near)
                if g > 0 and n > 0:
                    per_ship.setdefault(f.id, []).append((g, n))
        slots = []
        for fid, items in per_ship.items():
            guard = next(f for f in friends if f.id == fid)
            if cap_left is None:
                have = sum(1 for o in gs.ordnance if o["owner_player"] == self.player
                           and o.get("cap_ship_id") == fid)
            else:
                have = cap_left.get(fid, 0)     # CAP not taken by launched threats
            gains = sorted((g for g, n in items for _ in range(n)), reverse=True)[have:]
            slots += [(g, None, None, guard, f"pre:{fid}", k) for k, g in enumerate(gains)]
        return slots

    @staticmethod
    def _slot_for(carrier, spd, slot):
        """A threat slot as this carrier would cover it: (gain, "cap", guard id)
        when its fighters can reach the guarded ship (CAP always intercepts,
        s.26), (0.75 x gain, "free", "") when they can reach the threat, else None."""
        import math as _m
        g, x, y, guard, _key, _k = slot
        if guard is not None and carrier.distance_to(guard) <= spd:
            return (g, "cap", guard.id)
        if x is None:
            return None                       # a strike not launched yet: CAP only
        if _m.hypot(carrier.x - x, carrier.y - y) <= spd:
            return (0.75 * g, "free", "")
        return None

    def _plan_fleet_defence(self, enemies):
        """Fleet-wide CAP vs strike (To do 1): which carrier covers which
        incoming threat. Every carrier starts with all its bays in its strike;
        carriers with the weakest strike per squadron then take threat slots
        first, as many as maximise their strike value (_strike_option) plus the
        fighters' gains (CAP full, free 0.75), best reachable slot first (a
        wave's squadrons lead first). A slot nobody gains by covering is left. Carriers with
        multi-role or no plain fighters, or nothing loaded, are left out (they
        plan alone). Returns {"carriers": set of ids, "assigned": {id: [(gain,
        kind, guard id)]}}."""
        from .ordnance import craft_roles, craft_stats, bay_launch_capacity
        gs = self.gs
        carriers = []
        for ship in gs.player_ships(self.player):
            if ship.is_destroyed or ship.is_disengaged or not ship.ordnance_loaded_craft:
                continue
            bays = [w for w in ship.weapons if w.get("weapon_type") == "launch_bay"]
            cts = [ct for w in bays for ct in w.get("craft_types", [])]
            if not cts:
                continue
            stats = {ct: craft_stats(ct, bays) for ct in dict.fromkeys(cts)}
            if any(len(craft_roles(st[0])) > 1 for st in stats.values()):
                continue
            fighter = next((ct for ct, st in stats.items()
                            if set(craft_roles(st[0])) == {"fighter"}), None)
            if fighter is None:
                continue
            count = bay_launch_capacity(ship, bays, None)[0]    # random bays: estimate
            if count > 0:
                carriers.append((ship, cts, count, stats[fighter][1] or 30))
        plan = {"carriers": {c[0].id for c in carriers}, "assigned": {}}
        if not carriers:
            return plan
        cache = {}

        def strike(i, k):
            if (i, k) not in cache:
                ship, cts, _n, _s = carriers[i]
                opt = self._strike_option(ship, cts, k, enemies) if k else None
                cache[(i, k)] = opt[0] if opt else 0.0
            return cache[(i, k)]
        by_key = {}
        for slot in self._threat_slots():
            by_key.setdefault(slot[4], []).append(slot)
        queues = {key: sorted(v, key=lambda t: t[5]) for key, v in by_key.items()}
        # Carriers with the weakest strike per squadron defend first; each takes
        # the exact number of slots that maximises its own strike + the gains
        # (_best_defence_count), always the best slot it can reach next (a wave's
        # squadrons lead first)
        order = sorted(range(len(carriers)),
                       key=lambda i: strike(i, carriers[i][2]) / carriers[i][2])
        for i in order:
            ship, _cts, n, spd = carriers[i]
            trial = {key: list(q) for key, q in queues.items()}
            picks = []
            while len(picks) < n:
                heads = [(self._slot_for(ship, spd, q[0]), key)
                         for key, q in trial.items() if q]
                heads = [(t, key) for t, key in heads if t and t[0] > 0]
                if not heads:
                    break
                t, key = max(heads, key=lambda h: h[0][0])
                picks.append((t, key))
                trial[key].pop(0)
            jn = self._best_defence_count(n, [t[0] for t, _k in picks],
                                          lambda k, i=i: strike(i, k))
            for t, key in picks[:jn]:
                queues[key].pop(0)
                plan["assigned"].setdefault(ship.id, []).append(t)
        return plan

    def _launch_defence(self, ship: Ship, bays, alloc, bay_idx):
        """Launch _bay_allocation's CAP and free fighters (not in the wave)."""
        gs = self.gs
        fk = alloc["fighter"]
        bay = next(w for w in bays if fk in w.get("craft_types", []))
        for sid, n in alloc["cap"]:
            actions.launch_craft(gs, ship.id, bay_idx[id(bay)], fk, n,
                                 cap_ship_id=sid if gs.get_ship_by_id(sid) else None)
        if alloc["free"]:
            actions.launch_craft(gs, ship.id, bay_idx[id(bay)], fk, alloc["free"])

    # ── Auto repair (for end phase) ──────────────────────────────────────────

    @staticmethod
    def auto_repair_choices(repairable: List[str], max_repairs: int) -> List[str]:
        """Pick the first N repairable crits (list is already priority-ordered)."""
        return repairable[:max_repairs]

    # ── Position / ordnance prediction ──────────────────────────────────────

    def _predict_torp_positions(self):
        """
        Return list of (x, y, strength) for each enemy torpedo/mine
        at its predicted next-turn position.
        """
        gs = self.gs
        results = []
        for o_dict in gs.ordnance:
            marker = OrdnanceMarker.from_dict(o_dict)
            if marker.owner_player == self.player:
                continue
            if "torpedo" not in marker.ordnance_type and "mine" not in marker.ordnance_type:
                continue
            rad = math.radians(marker.heading)
            nx = marker.x + marker.speed * math.cos(rad)
            ny = marker.y + marker.speed * math.sin(rad)
            results.append((nx, ny, marker.strength))
        return results

    def _predict_ship_pos(self, ship: Ship):
        """Rough prediction of where a ship will be next turn (straight ahead, full speed)."""
        rad = math.radians(ship.heading)
        return (ship.x + ship.effective_speed * math.cos(rad),
                ship.y + ship.effective_speed * math.sin(rad))

    def _torpedo_aim_heading(self, ship: Ship, weapon: Dict,
                             target: Ship) -> float:
        """
        Intercept heading for a straight-running torpedo, clamped to the
        front arc. The iterative solve naturally yields direct fire at
        short range (time-to-impact → 0, so the aim point is the target's
        current position) and leads the target at long range.
        """
        if not self._torpedo_turns(ship, weapon):
            plan = self._torp_lead_plan(ship, weapon, target)
        else:
            plan = self._approach_for_launch(ship, weapon, target)
        if plan is not None:
            return plan["heading"]
        return self._torp_lane(ship, weapon, target, *self._intercept(ship, weapon, target))[0]

    def _approach_for_launch(self, ship: Ship, weapon: Dict, target: Ship):
        """Owner: a salvo that can turn and rolls against Armour may fire off to
        the side or take a detour to come in on a weaker facing
        (ai_hazards.approach_plan from the launcher: any heading in the launch
        arc, then a 45-degree turn at the start of each later move)."""
        from .ai_hazards import approach_plan, p_sum_at_most
        from .ordnance import compute_torpedo_launch_exempt
        ttype = weapon.get("torpedo_type")
        boarding = ttype == "boarding"
        tau = ttype == "guided"
        p_turn = 1.0
        if not (boarding or tau):                      # bought Leadership-guided torpedoes
            p_turn = p_sum_at_most(2, min(10, ship.leadership or 8))
        speed = weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) or TORPEDO_SPEED_DEFAULT
        exempt = set(compute_torpedo_launch_exempt(ship, self.gs))
        friends = [] if boarding else [
            f for f in self.gs.get_ships() if f.player == self.player and f.id not in exempt
            and not f.is_destroyed and not f.is_disengaged]
        committed = getattr(self, "_ord_committed", {}).get(target.id, 0.0)
        return approach_plan(ship.x, ship.y, ship.heading, speed, target, self.gs, self.player,
                             weapon.get("strength") or 0, arc_half=45.0, p_turn=p_turn,
                             our_phase=True, boarding=boarding, tau=tau, friends=friends,
                             committed=committed, lengths=(20.0, 30.0, 40.0) if tau else None)

    @staticmethod
    def _torpedo_turns(ship: Ship, weapon: Dict) -> bool:
        """Salvos that can turn after launch (Tau missiles, Leadership-guided
        torpedoes) lead less: they steer (owner). These keep the intercept aim."""
        return (weapon.get("torpedo_type") in ("guided", "boarding")
                or "guided" in ship_torpedo_types(ship))

    def _torp_lane(self, ship: Ship, weapon: Dict, target: Ship, desired: float,
                   dist: float, strength: Optional[int] = None):
        """(heading, value, hits on target, friendly VP lost) for a straight salvo aimed at
        `target`, over the headings that still meet it (the intercept heading
        +/- the angle its base and the marker's half width subtend, s.15),
        clamped to the 45-degree launch arc either side of the heading.
        The salvo attacks every ship it contacts, friend or foe, and carries on
        with its strength reduced by 1 per hit (s.15). So along each lane, in
        order of contact up to one move past the target: a friendly ship takes
        the salvo's strength against its Armour (no turrets: they only fire at
        enemy ordnance, s.28) and costs us its expected VP (owner: friendly fire
        is negative VP), an enemy ship takes torpedo_salvo_hits; each reduces
        the strength. Value = path survival (blast markers, phenomena) x
        (enemy VP added - friendly VP lost). Ships in contiguous base contact
        with the launcher are passed through; boarding torpedoes ignore friends
        (s.16). With no `strength` the weapon's is used."""
        from .geometry import torpedo_first_contact, TORP_BODY_HALF_W_CM
        from .ordnance import compute_torpedo_launch_exempt
        from .ai_hazards import (torpedo_path_survival, torpedo_salvo_hits, added_vp, p_hit,
                                 attack_survival)
        gs = self.gs
        dist = max(dist, 1.0)
        if strength is None:
            strength = weapon.get("strength") or 0
        speed = weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) or TORPEDO_SPEED_DEFAULT
        reach = dist + speed
        window = math.degrees(math.atan((target.base_radius + TORP_BODY_HALF_W_CM) / dist))
        friendly_ok = weapon.get("torpedo_type") == "boarding"
        exempt = set(compute_torpedo_launch_exempt(ship, gs))
        committed = getattr(self, "_ord_committed", {})
        others = [o for o in gs.get_ships() if o.id not in exempt and not o.is_destroyed
                  and not o.is_disengaged and not (friendly_ok and o.player == self.player)]
        best = None
        for frac in (0.0, -0.3, 0.3, -0.6, 0.6, -0.85, 0.85):
            diff = signed_angle_diff((desired + frac * window) % 360, ship.heading)
            h = (ship.heading + max(-45.0, min(45.0, diff))) % 360
            ex = ship.x + reach * math.cos(math.radians(h))
            ey = ship.y + reach * math.sin(math.radians(h))
            contacts = []
            for o in others:
                pt = torpedo_first_contact(o.x, o.y, o.base_radius, ship.x, ship.y, ex, ey, h)
                if pt:
                    contacts.append((math.hypot(pt[0] - ship.x, pt[1] - ship.y), o, pt))
            contacts.sort(key=lambda c: c[0])
            left, value, on_target, met, lost = float(strength), 0.0, 0.0, False, 0.0
            for _d, o, _pt in contacts:
                if left <= 0:
                    break
                if o.player == self.player:
                    hits = left * p_hit(o.armor_vs(ship.x, ship.y))
                    loss = added_vp(o, gs, 0.0, hits, shields=False)
                    value -= loss
                    lost += loss
                else:
                    hits = torpedo_salvo_hits(left, o, gs, (ship.x, ship.y), rules=ship.special_rules)
                    value += added_vp(o, gs, committed.get(o.id, 0.0), hits, shields=False)
                    if o.id == target.id:
                        on_target, met = hits, True
                left -= hits
            if not met:
                continue                          # this heading misses the target
            value *= torpedo_path_survival(ship.x, ship.y, ex, ey, gs) * attack_survival(target, gs)
            if best is None or value > best[1] + 1e-9:
                best = (h, value, on_target, lost)
        if best is None:                          # no heading meets it: aim as near as allowed
            diff = signed_angle_diff(desired % 360, ship.heading)
            return ((ship.heading + max(-45.0, min(45.0, diff))) % 360, 0.0, 0.0, 0.0)
        return best

    def _torp_lead_plan(self, ship: Ship, weapon: Dict, target: Ship,
                        strength: Optional[int] = None):
        """Owner: lead the target with straight-running torpedoes from where it
        can be. The salvo moves its speed now (P0 -> P1), stays at P1 while the
        enemy moves (a ship moving into it is attacked, s.15) and moves on to P2
        in the enemy's ordnance phase. The target's next move is sampled
        (ai_hazards.enemy_move_samples: half to full speed, one turn after its
        turning distance); it dodges when it can with DODGE_WEIGHT: by a normal
        move that misses if there is one (so abeam targets, spread across the
        lane, are hard to hit and closing ones, spread along it, easy), else by
        Burn Retros / All Ahead Full at its Leadership odds; a salvo parked
        within its minimum move ahead can only be escaped that way. Friendly
        ships stay put until our next turn, so every one the salvo touches on
        P0 -> P2 costs its damage's VP (owner: friendly fire is negative VP);
        hits weaken the salvo (s.15); other enemies in the lane soak up strength
        but their VP is left to their own plans. Returns {"heading", "value" (expected VP,
        path survival included), "p_hit", "hits"} for the best heading in the
        launch arc, or None when no heading can reach the target within this
        turn and the enemy's (then the longer-range intercept is used)."""
        from .ai_hazards import (attack_survival, enemy_move_samples, seg_first_contact, path_touches,
                                 TORP_CONTACT_HALF_W, DODGE_WEIGHT, torpedo_path_survival,
                                 LATER_TURN_WEIGHT, phase_weight,
                                 torpedo_salvo_hits, added_vp, p_hit, p_sum_at_most)
        from .ordnance import compute_torpedo_launch_exempt
        gs = self.gs
        if strength is None:
            strength = weapon.get("strength") or 0
        speed = weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) or TORPEDO_SPEED_DEFAULT
        normal, dodge = enemy_move_samples(target)
        reach = 2 * speed + target.base_radius + TORP_CONTACT_HALF_W
        if min(math.hypot(p[-1][0] - ship.x, p[-1][1] - ship.y) for p in normal + dodge) > reach:
            return None
        friendly_ok = weapon.get("torpedo_type") == "boarding"
        exempt = set(compute_torpedo_launch_exempt(ship, gs))
        friends = [] if friendly_ok else [
            f for f in gs.get_ships() if f.player == self.player and f.id not in exempt
            and not f.is_destroyed and not f.is_disengaged]
        foes = [o for o in gs.get_ships() if o.player != self.player and o.id != target.id
                and not o.is_destroyed and not o.is_disengaged]
        committed = getattr(self, "_ord_committed", {})
        from_xy = (ship.x, ship.y)
        rt = target.base_radius + TORP_CONTACT_HALF_W
        p_pass = p_sum_at_most(2, min(10, target.leadership or 8))

        heads = {round(math.degrees(math.atan2(target.y - ship.y, target.x - ship.x)) % 360, 1)}
        for path in normal + dodge:
            for pt in path[1:]:
                heads.add(round(math.degrees(math.atan2(pt[1] - ship.y, pt[0] - ship.x)) % 360, 1))
        heads.add(round(self._intercept(ship, weapon, target)[0], 1))
        clamped = set()
        for h in heads:
            diff = signed_angle_diff(h, ship.heading)
            clamped.add(round((ship.heading + max(-45.0, min(45.0, diff))) % 360, 1))

        def friend_hits(seg, left):
            """Friendly losses (VP) and strength left along a static segment."""
            hits_on = []
            for f in friends:
                t = seg_first_contact(*seg, f.x, f.y, f.base_radius + TORP_CONTACT_HALF_W)
                if t is not None:
                    hits_on.append((t, f))
            return sorted(hits_on, key=lambda c: c[0])

        best = None
        for h in sorted(clamped):
            c, sn = math.cos(math.radians(h)), math.sin(math.radians(h))
            p1 = (ship.x + speed * c, ship.y + speed * sn)
            p2 = (ship.x + 2 * speed * c, ship.y + 2 * speed * sn)
            # Launch move: ships where they are now
            left, base_v, lost = float(strength), 0.0, 0.0
            hit_now = False
            seq = [(t, f) for t, f in friend_hits((ship.x, ship.y, p1[0], p1[1]), left)]
            for o in foes + [target]:
                t = seg_first_contact(ship.x, ship.y, p1[0], p1[1], o.x, o.y,
                                      o.base_radius + TORP_CONTACT_HALF_W)
                if t is not None:
                    seq.append((t, o))
            target_hits_now = 0.0
            for _t, o in sorted(seq, key=lambda c: c[0]):
                if left <= 0:
                    break
                if o.player == self.player:
                    hh = left * p_hit(o.armor_vs(*from_xy))
                    loss = added_vp(o, gs, 0.0, hh, shields=False)
                    base_v -= loss
                    lost += loss
                else:
                    hh = torpedo_salvo_hits(left, o, gs, from_xy, rules=ship.special_rules)
                    if o.id == target.id:
                        hit_now, target_hits_now = True, hh
                    # other enemies in the lane soak up strength; their VP is
                    # counted when they are the target (keeps targets distinct)
                left -= hh

            def outcome(path):
                """(hit?, value) of this enemy move after the launch move."""
                if hit_now:
                    return True, added_vp(target, gs, committed.get(target.id, 0.0),
                                          target_hits_now, shields=False)
                lft, v = left, 0.0
                w1 = phase_weight(1)           # the enemy's turn: one phase later
                if lft > 0 and path_touches(path, p1[0], p1[1], rt):
                    hh = torpedo_salvo_hits(lft, target, gs, from_xy, rules=ship.special_rules)   # it runs into the salvo
                    v = w1 * added_vp(target, gs, committed.get(target.id, 0.0), hh,
                                      shields=False)
                    lft -= hh
                    hit = True
                else:
                    hit = False
                ex, ey = path[-1]
                seq2 = friend_hits((p1[0], p1[1], p2[0], p2[1]), lft)
                if not hit:
                    t = seg_first_contact(p1[0], p1[1], p2[0], p2[1], ex, ey, rt)
                    if t is not None:
                        seq2.append((t, target))
                for _t, o in sorted(seq2, key=lambda cc: cc[0]):
                    if lft <= 0:
                        break
                    if o.player == self.player:
                        hh = lft * p_hit(o.armor_vs(*from_xy))
                        v -= added_vp(o, gs, 0.0, hh, shields=False)
                    else:
                        hh = torpedo_salvo_hits(lft, o, gs, from_xy, rules=ship.special_rules)
                        v += w1 * added_vp(o, gs, committed.get(o.id, 0.0), hh, shields=False)
                        hit = True
                    lft -= hh
                if hit or lft <= 0:
                    return (1.0 if hit else 0.0), v
                # Missed this turn: the salvo runs on (P2 -> P3 in our next
                # ordnance phase while the target sits at E, P3 -> P4 in the
                # enemy's), and the target carries on along its course for a mean
                # move. A receding target is chased down the lane; an abeam one
                # that was missed stays missed. Weighted LATER_TURN_WEIGHT: it
                # sees the salvo coming and the course is a guess
                fh = (math.atan2(path[-1][1] - path[-2][1], path[-1][0] - path[-2][0])
                      if len(path) > 1 else math.radians(target.heading))
                mv = 0.75 * (target.effective_speed or 0)
                e2 = (ex + mv * math.cos(fh), ey + mv * math.sin(fh))
                p3 = (p2[0] + speed * c, p2[1] + speed * sn)
                p4 = (p3[0] + speed * c, p3[1] + speed * sn)
                if seg_first_contact(p2[0], p2[1], p3[0], p3[1], ex, ey, rt) is not None:
                    k2 = 2                     # our next ordnance phase
                elif (path_touches([(ex, ey), e2], p3[0], p3[1], rt)
                      or seg_first_contact(p3[0], p3[1], p4[0], p4[1], e2[0], e2[1], rt)
                      is not None):
                    k2 = 3                     # the enemy's next turn
                else:
                    return 0.0, v
                hh = torpedo_salvo_hits(lft, target, gs, from_xy, rules=ship.special_rules)
                # phase_weight includes LATER_TURN_WEIGHT from the next turn on
                v += phase_weight(k2) * added_vp(target, gs, committed.get(target.id, 0.0),
                                                 hh, shields=False)
                return LATER_TURN_WEIGHT, v
            outs_n = [outcome(p) for p in normal]
            # an All Ahead Full dodge is one choice whose distance is rolled
            # after it: its bands (aaf_p) make one expected outcome
            outs_d = [outcome(p) for p in dodge if not getattr(p, "aaf_p", 0)]
            aaf = [(p.aaf_p, outcome(p)) for p in dodge if getattr(p, "aaf_p", 0)]
            if aaf:
                tot = sum(q for q, _o in aaf) or 1.0
                outs_d.append((sum(q * o[0] for q, o in aaf) / tot,
                               sum(q * o[1] for q, o in aaf) / tot))
            wts = [getattr(p, "weight", 1.0) for p in normal]
            wsum = sum(wts) or 1.0
            mean_v = sum(w * v for w, (_h, v) in zip(wts, outs_n)) / wsum
            mean_p = sum(w * hh for w, (hh, _v) in zip(wts, outs_n)) / wsum
            # A dodge is any move that escapes this turn's hit; the enemy takes the
            # one worst for us (a later-turn catch still counts, discounted)
            miss_n = [(v, hh) for hh, v in outs_n if hh < 1.0]
            miss_d = [(v, hh) for hh, v in outs_d if hh < 1.0]
            if miss_n:
                dv, dp = min(miss_n)
            elif miss_d:
                mv_, mp_ = min(miss_d)
                dv = p_pass * mv_ + (1 - p_pass) * mean_v
                dp = p_pass * mp_ + (1 - p_pass) * mean_p
            else:
                dv, dp = mean_v, 1.0
            value = (1 - DODGE_WEIGHT) * mean_v + DODGE_WEIGHT * dv + base_v
            p_h = (1 - DODGE_WEIGHT) * mean_p + DODGE_WEIGHT * dp
            at_t = attack_survival(target, gs)    # Miasma / blast contact
            value *= torpedo_path_survival(ship.x, ship.y, p2[0], p2[1], gs) * at_t
            p_h *= torpedo_path_survival(ship.x, ship.y, p2[0], p2[1], gs) * at_t
            if best is None or value > best["value"] + 1e-9:
                best = {"heading": h, "value": value, "p_hit": p_h, "lost": lost,
                        "hits": torpedo_salvo_hits(strength, target, gs, from_xy, rules=ship.special_rules)}
        if best is None or best["p_hit"] <= 0:
            return None
        return best

    def _intercept(self, ship: Ship, weapon: Dict, target: Ship):
        """(heading, distance) to where a straight torpedo meets `target`."""
        torp_speed = weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) or TORPEDO_SPEED_DEFAULT
        tvx = target.effective_speed * math.cos(math.radians(target.heading))
        tvy = target.effective_speed * math.sin(math.radians(target.heading))
        aim_x, aim_y = target.x, target.y
        for _ in range(4):
            dist = math.hypot(aim_x - ship.x, aim_y - ship.y)
            t = dist / torp_speed
            aim_x = target.x + tvx * t
            aim_y = target.y + tvy * t
        return (math.degrees(math.atan2(aim_y - ship.y, aim_x - ship.x)) % 360,
                math.hypot(aim_x - ship.x, aim_y - ship.y))

    def _best_torp_target(self, ship: Ship, weapon: Dict,
                          enemies: List[Ship]) -> Optional[Ship]:
        """
        Pick the enemy that the torpedo is most likely to hit.
        Checks both current position and predicted position; prefers targets
        whose predicted position is still in arc and within torpedo range.
        """
        torp_range = weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) * 3  # rough 3-turn intercept range
        candidates = []
        for e in enemies:
            if mimic_hidden(self.gs, e, ship.player):
                continue          # the Mimic Engine: torpedoes may not be launched at it
            from .star_forts import is_basilica
            if is_basilica(e):
                continue          # the basilica can't be attacked
            # Check current position in arc
            current_in_arc = check_weapon_in_arc(ship, weapon, e.x, e.y)
            # Check predicted position in arc
            px, py = self._predict_ship_pos(e)
            predicted_in_arc = check_weapon_in_arc(ship, weapon, px, py)
            if not (current_in_arc or predicted_in_arc):
                continue
            # Prefer targets within intercept range
            dist = math.sqrt((ship.x - e.x) ** 2 + (ship.y - e.y) ** 2)
            if dist <= torp_range:
                candidates.append(e)
        if candidates and self.difficulty != "very_easy":
            # Owner: focus by expected VP; easy targets (low Armour / turrets /
            # shields, damaged ships) score most. Counts what the guns have done
            # (ships' actual state) and what this phase's ordnance is planned to do
            from .ai_hazards import added_vp, torpedo_salvo_hits, travel_discount
            committed = getattr(self, "_ord_committed", {})
            speed = weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT) or TORPEDO_SPEED_DEFAULT
            strength = weapon.get("strength") or 0

            from .ai_hazards import best_route

            def split_bonus(e, phase, hits):
                """Owner: co-ordinate missiles with bombers reaching `e` in the
                same phase; its turrets can't shoot down both (s.28)."""
                from .ai_hazards import turret_split_gain
                due = [d for d in self._craft_due(e) if d[0] == phase]
                if not due:
                    return 0.0
                f = sum(d[1] for d in due)
                b = sum(d[2] for d in due)
                gain = turret_split_gain(e, self.gs, strength, f, b, from_xy=(ship.x, ship.y))
                return added_vp(e, self.gs, committed.get(e.id, 0.0) + hits, gain,
                                shields=False) if gain else 0.0

            def phase_of(e):
                return 0 if ship.distance_to(e) <= speed + e.base_radius else 1

            def score(e):
                if not self._torpedo_turns(ship, weapon):
                    plan = self._torp_lead_plan(ship, weapon, e)
                    if plan is not None:
                        # Within this turn and the enemy's: value from where the
                        # target can move (owner: lead it; dodges counted)
                        hits = plan["p_hit"] * plan["hits"]
                        return plan["value"] + split_bonus(e, phase_of(e), hits), hits
                else:
                    plan = self._approach_for_launch(ship, weapon, e)
                    if plan is not None:
                        # Turning salvo: best approach, weaker facings included
                        return (plan["value"] + split_bonus(e, plan["phase"], plan["hits"]),
                                plan["hits"])
                hits = torpedo_salvo_hits(strength, e, self.gs, (ship.x, ship.y), rules=ship.special_rules)
                # Planets / asteroid fields on the way destroy the salvo; blast
                # markers and dust clouds on a 6 (owner: hazards on the path)
                # Salvos that can turn may go round obstacles within 45 degrees:
                # Tau missiles (weapon "guided") always; Leadership-guided torpedoes
                # (bought type) at the launcher's Ld odds; standard ones run straight
                straight = best_route(ship.x, ship.y, e.x, e.y, self.gs, "torpedo",
                                      speed, max_turn=0, target=e)[1]
                if weapon.get("torpedo_type") == "guided":
                    surv = best_route(ship.x, ship.y, e.x, e.y, self.gs, "torpedo", 40.0,
                                      max_turn=45.0, target=e)[1]
                elif "guided" in ship_torpedo_types(ship):
                    from .ai_hazards import p_sum_at_most
                    p_ld = p_sum_at_most(2, min(10, ship.leadership or 8))
                    turned = best_route(ship.x, ship.y, e.x, e.y, self.gs, "torpedo",
                                        speed, max_turn=45.0, target=e)[1]
                    surv = p_ld * turned + (1 - p_ld) * straight
                else:
                    surv = straight
                # Owner: friendly fire is negative VP. The best lane (_torp_lane)
                # counts every ship the salvo contacts on the way (s.15: it attacks
                # friend or foe and carries on, weakened by its hits): the target
                # takes what is left, and our ships hit cost their damage's VP
                friendly = 0.0
                lane = self._torp_lane(ship, weapon, e, *self._intercept(ship, weapon, e))
                if lane[2] > 0:
                    hits, friendly = min(hits, lane[2]), lane[3]
                hits *= surv
                px, py = self._predict_ship_pos(e)
                both = (check_weapon_in_arc(ship, weapon, e.x, e.y)
                        and check_weapon_in_arc(ship, weapon, px, py))
                return ((added_vp(e, self.gs, committed.get(e.id, 0.0), hits, shields=False)
                         * (1.0 if both else 0.6) - friendly * surv)
                        * travel_discount(ship.distance_to(e), speed), hits)
            raw_score = score

            def score(e):                         # noqa: F811 (the CAP left on e)
                v, h = raw_score(e)
                f = self._torp_cap_factor(e, phase_of(e))
                return (v * f if v > 0 else v), h * f
            best = max(candidates, key=lambda e: score(e)[0])
            if score(best)[0] <= 0 and self._torp_cap_factor(best, phase_of(best)) == 0:
                return None                     # its CAP would take the whole salvo
            if score(best)[0] < 0:
                return None                     # friendly fire would cost more than it gains
            committed[best.id] = committed.get(best.id, 0.0) + score(best)[1]
            self._ord_committed = committed
            return best
        if candidates:
            return self._nearest_ship(ship, candidates)
        # Fallback: nearest enemy in current arc
        in_arc = [e for e in enemies
                  if check_weapon_in_arc(ship, weapon, e.x, e.y)]
        return self._nearest_ship(ship, in_arc) if in_arc else None

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _live_enemies(self) -> List[Ship]:
        out = [s for s in self.gs.get_ships()
               if s.player != self.player
               and not s.is_destroyed and not s.is_disengaged]
        led = (getattr(self.gs, "aa_state", None) or {}).get("deferred")
        if led:
            # AA delayed damage (owner's experiment): judge targets by the
            # damage they will have at the end phase; one already doomed
            # isn't worth more fire
            from dataclasses import replace
            out = [replace(s, hits_remaining=s.hits_remaining - led[s.id]["hits"],
                           critical_damage=list(s.critical_damage) + list(led[s.id]["crits"]))
                   if s.id in led else s for s in out]     # copies: get_ships may share
            out = [s for s in out if s.hits_remaining > 0]
        return out

    def _nearest_enemy(self, ship: Ship) -> Optional[Ship]:
        return self._nearest_ship(ship, self._live_enemies())

    def _nearest_ship(self, ref: Ship, ships: List[Ship]) -> Optional[Ship]:
        if not ships:
            return None
        return min(ships,
                   key=lambda s: math.sqrt((s.x - ref.x)**2 + (s.y - ref.y)**2))

    def _nearest_enemy_to(self, x: float, y: float) -> Optional[Ship]:
        enemies = self._live_enemies()
        if not enemies:
            return None
        return min(enemies,
                   key=lambda s: math.sqrt((s.x - x)**2 + (s.y - y)**2))


def synapse_control_gain(gs, unit) -> float:
    """Expected VP of a Tyranid unit acting freely this turn instead of on its
    Instinctive Behaviour (Xenos p.104): for each ship, its best move score
    (the movement phase's `_move_score` over `_move_candidates`, no order)
    less the score of what its instinct forces (the prescribed move,
    `tyranids.instinct_commands`; an instinct order, the best move under that
    order, All Ahead Full at its expected bonus, 3.5 a die), each in VP
    through its target's value a hit (`FP_HITS * value_per_hit`, as the move
    score's other VP terms are converted). Never negative per ship."""
    from .tyranids import instinct, instinct_commands

    from .movement import aaf_bonus_dice
    if not unit:
        return 0.0
    player = unit[0].player
    # the AI and its movement set-up (most of the cost) once per game state
    # (keyed on the state stamp: a pure function of the state, replays exact)
    from .ai_hazards import _state_stamp
    memo = gs.__dict__.setdefault("_synapse_ai", {})
    key = (_state_stamp(gs), player)
    ai = memo.get(key)
    if ai is None:
        memo.clear()
        ai = AIPlayer(player, None, gs, None, gs.difficulty_for(player))
        mine = [s for s in gs.get_ships() if s.player == player
                and not s.is_destroyed and not s.is_disengaged]
        ai._movement_setup(mine, orders=False)
        memo[key] = ai
    act = instinct(gs, unit[0])
    total = 0.0
    for ship in unit:
        enemy = ai._nearest_enemy(ship)
        if enemy is None:
            continue
        ai._move_nearest = enemy
        free = max((ai._move_score(ship, enemy, "", *c[:3])
                    for c in ai._move_candidates(ship, enemy, "", 0)), default=0.0)
        order = act.get("order") or ""
        aaf = int(round(3.5 * aaf_bonus_dice(ship))) if order == "all_ahead_full" else 0
        cmds = instinct_commands(gs, ship, order, aaf, act=act)
        if cmds:
            turn = sum(c.value for c in cmds if c.action == "turn_left") - sum(
                c.value for c in cmds if c.action == "turn_right")
            dist = sum(c.value for c in cmds if c.action == "forward")
            first = cmds[0].value if cmds and cmds[0].action == "forward" and len(cmds) > 1 \
                else 0.0
            forced = ai._move_score(ship, enemy, order, turn, dist, first)
        else:
            forced = max((ai._move_score(ship, enemy, order, *c[:3])
                          for c in ai._move_candidates(ship, enemy, order, aaf)), default=free)
        gain = free - forced
        if gain > 0:
            total += gain * _move_fp_unit(enemy, gs)
    return total


# The Decoy (src/decoy.py): the AI deliberates on what its player can see
from .decoy import ai_views as _ai_views  # noqa: E402
_ai_views(AIPlayer, extra=("_steer_guided_missile", "_fire_torpedo_bombers"))
