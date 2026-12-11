"""BFG:XR — Ordnance phase movement & contact resolution.

Mixin for OrdnancePanel: moves every ordnance marker, then resolves
ship contacts (torpedoes, bombers, assault boats, mines), CAP fighter
interception, ordnance-vs-ordnance clashes, and terrain effects.
Split out of ordnance_panel.py, which keeps the launch dialogs.
"""
import math

from .models import SpecialOrder, OrdnanceMarker, OrdnanceType



def _ai_salvo_turn(marker, gs, fallback: float) -> float:
    """The AI's turn for its own boarding or guided salvo in flight (owner:
    come in on the weakest Armour facing it can reach, ai_hazards.
    salvo_approach); `fallback` (at the nearest enemy) when there is no plan."""
    from .ai_hazards import salvo_approach
    from .models import signed_angle_diff
    plan = salvo_approach(marker, gs)
    if plan is None:
        return fallback
    # keep the (possibly new) target for its later moves
    marker.torp_target_id = plan["target"]
    for o in gs.ordnance:
        if o["id"] == marker.id:
            o["torp_target_id"] = plan["target"]
    return max(-45.0, min(45.0, signed_angle_diff(plan["heading"] % 360, marker.heading)))

class OrdnanceMovementMixin:
    """Ordnance-phase resolution methods shared into OrdnancePanel."""

    def _ai_off_turn_ordnance(self):
        """The non-active AI player's start of this ordnance phase: torpedo
        bomber salvos (fired first, so a Tiger Shark salvo moves with the
        missiles) and its Tau missiles' moves, planned from this phase's side
        of the turn (`AIPlayer._steer_guided_missile(our_phase=False)`)."""
        from .ordnance import torpedo_bomber_groups
        gs = self.ctx.gs
        for p in (1, 2):
            if p == gs.active_player or not self.ctx.is_ai_controlled(p):
                continue
            def unmoved():
                return [OrdnanceMarker.from_dict(o) for o in gs.ordnance
                        if o.get("owner_player") == p and o.get("can_turn")
                        and o.get("ordnance_type") == OrdnanceType.TORPEDO_GUIDED.value
                        and not o.get("moved_this_phase")]
            if not torpedo_bomber_groups(gs, p) and not unmoved():
                continue
            from . import recorder
            flow = getattr(self, "flow", None)
            if flow is not None and getattr(flow, "replay_phases", ()):
                from .replay import replay_offturn       # To do 21: from the record
                replay_offturn(flow, p)
                continue
            from .ai_player import AIPlayer
            ai = AIPlayer(p, self.ctx.tc, gs, self.ctx.dice, gs.difficulty_for(p))
            with recorder.tag(offturn=p):
                recorder.event(gs, "offturn", _depth=0, by=p)    # the block's start
                ai._fire_torpedo_bombers()
                for m in unmoved():
                    ai._steer_guided_missile(m, our_phase=False)

    def _get_player_bay_capacity(self, player: int) -> int:
        """Total launch bay strength across all non-destroyed, non-disengaged ships for player."""
        total = 0
        for ship in self.ctx.gs.player_ships(player):
            if ship.is_destroyed or ship.is_disengaged:
                continue
            for w in ship.weapons:
                if w.get("weapon_type") == "launch_bay":
                    total += w.get("strength", 0)
        return total

    def _count_active_craft(self, player: int) -> int:
        """Count attack craft markers currently on the board for player.
        Mines are excluded — they behave like torpedoes, not attack craft."""
        from .ordnance import ATTACK_CRAFT_TYPES
        return sum(1 for o in self.ctx.gs.ordnance
                   if o.get("owner_player") == player
                   and o.get("ordnance_type") in ATTACK_CRAFT_TYPES)

    def _update_cap_positions(self):
        """Sync CAP fighters to their parent ship's current position."""
        ship_pos = {s["id"]: (s["x"], s["y"]) for s in self.ctx.gs.ships}
        for i, o_dict in enumerate(self.ctx.gs.ordnance):
            cap_id = o_dict.get("cap_ship_id", "")
            if cap_id and cap_id in ship_pos:
                updated = dict(o_dict)
                updated["x"] = ship_pos[cap_id][0]
                updated["y"] = ship_pos[cap_id][1]
                self.ctx.gs.ordnance[i] = updated

    def _check_cap_intercept(self, marker: OrdnanceMarker, ship,
                              to_remove_set: set) -> bool:
        """
        Resolve CAP fighter intercepts for incoming ordnance targeting ship.
        Returns True if the marker was destroyed by CAP (skip the ship attack).
        Removes destroyed CAP fighters from gs.ordnance immediately.

        CAP fighters never intercept friendly ordnance — only enemy torpedoes
        and enemy mines.
        """
        from .ordnance import resolve_fighter_intercept, is_fighter_type

        # Friendly ordnance is never intercepted by friendly CAP
        if marker.owner_player == ship.player:
            return False

        cap_to_remove = []
        for o_dict in list(self.ctx.gs.ordnance):
            if marker.id in to_remove_set:
                break
            if o_dict.get("cap_ship_id", "") != ship.id:
                continue
            if o_dict.get("owner_player") != ship.player:
                continue
            cap_marker = OrdnanceMarker.from_dict(o_dict)
            if not is_fighter_type(cap_marker):
                continue

            self.ctx.log(
                f"  CAP fighter intercepts {marker.ordnance_type} "
                f"threatening {ship.name}!")
            result = resolve_fighter_intercept(
                cap_marker, marker, self.ctx.dice, self.ctx.gs)
            if result["fighter_removed"]:
                cap_to_remove.append(cap_marker.id)
            elif cap_marker.saved_vs or cap_marker.resilient_used:
                # keep the save it used (an Eldar fighter's per enemy wave)
                self.ctx.gs.ordnance = [cap_marker.to_dict() if o["id"] == cap_marker.id
                                        else o for o in self.ctx.gs.ordnance]
            if result["target_removed"]:
                to_remove_set.add(marker.id)

        if cap_to_remove:
            self.ctx.gs.ordnance = [
                o for o in self.ctx.gs.ordnance
                if o["id"] not in cap_to_remove]

        return marker.id in to_remove_set

    def _torps_first_vs_cap(self, ships, mover, skip_ids, touching, to_remove_set):
        """For each ship with CAP touched this pass by both the mover's attack
        craft (that attack ships) and its torpedo salvos, the mover chooses
        the order; torpedoes first: those salvos meet the CAP now (it removes a
        whole salvo, s.19 / s.26), before the craft do."""
        from .ordnance import ATTACK_CRAFT_TYPES, attacks_ships, is_torpedo_salvo
        from .formations import contact_order_values
        gs = self.ctx.gs
        live = [OrdnanceMarker.from_dict(o) for o in gs.ordnance]
        for s in ships:
            if s.is_destroyed or s.is_disengaged:
                continue
            if not any(o.get("cap_ship_id") == s.id and o.get("owner_player") == s.player
                       for o in gs.ordnance):
                continue
            mine = [m for m in live if m.owner_player != s.player and m.id not in skip_ids
                    and m.id not in to_remove_set and not m.cap_ship_id
                    and (mover is None or m.owner_player == mover) and touching(m, s)]
            craft = [m for m in mine if m.ordnance_type in ATTACK_CRAFT_TYPES
                     and attacks_ships(m.ordnance_type)]
            torps = [m for m in mine if is_torpedo_salvo(m)]
            if not craft or not torps:
                continue
            owner = torps[0].owner_player
            groups = {}
            for m in craft:
                groups.setdefault(m.wave_id or m.id, []).append(m)
            vals = contact_order_values(s, list(groups.values()), torps, gs)
            best = "torpedoes" if vals["torpedoes"] > vals["craft"] + 1e-9 else "craft"
            if self.ctx.is_ai_controlled(owner):
                choice = best
            else:
                choice = self.ctx.prompt.choose(
                    "Ordnance order",
                    f"{s.name} has fighters on CAP. Which of your ordnance reaches it "
                    f"first? A CAP fighter removes a whole torpedo salvo, but only one "
                    f"squadron of attack craft.",
                    [("Attack craft first", "craft"), ("Torpedoes first", "torpedoes")], best)
            if choice != "torpedoes":
                continue
            self.ctx.log(f"  Torpedoes reach {s.name} before the attack craft")
            for m in sorted(torps, key=lambda t: t.strength):
                self._check_cap_intercept(m, s, to_remove_set)

    def _cap_vs_group(self, group, ship, to_remove_set: set):
        """waves.resolve_cap_vs_group for the ship's own CAP fighters against an
        enemy group touching it; removes the casualties and keeps the survivors'
        used resilient saves. Returns the surviving group, lead first."""
        from .ordnance import is_fighter_type
        from .waves import resolve_cap_vs_group
        gs = self.ctx.gs
        caps = [OrdnanceMarker.from_dict(o) for o in gs.ordnance
                if o.get("cap_ship_id") == ship.id and o.get("owner_player") == ship.player]
        caps = [c for c in caps if is_fighter_type(c)]
        if not caps or not group:
            return group
        n0 = len(gs.log) if hasattr(gs, "log") else None
        res = resolve_cap_vs_group(group, caps, self.ctx.dice, gs)
        if n0 is not None:
            for msg in gs.log[n0:]:
                self.ctx.log(msg)
        to_remove_set.update(res["removed"])
        keep = {m.id: m for m in res["survivors"]}
        keep.update({c.id: c for c in caps})
        gone = set(res["cap_removed"]) | set(res["removed"])
        gs.ordnance = [keep[o["id"]].to_dict() if o["id"] in keep and o["id"] not in gone
                       else o for o in gs.ordnance if o["id"] not in gone]
        self.ctx.log(f"  {ship.name}'s CAP: {len(res['cap_removed'])} of {len(caps)} lost, "
                     f"{len(res['removed'])} of {len(group)} incoming squadron(s) removed")
        return res["survivors"]

    def _raid_brace_fn(self, default_raids: int = 1):
        """Callback asking a raid target whether to Brace for Impact before
        the raids are rolled (s.31). Returns fn(target, msg, n_raids=None)
        -> (wanted, passed). The AI braces against more than two raids or
        when it has fewer than 6 hits left."""
        def _brace_fn(target_ship, msg, n_raids=None):
            from .movement import attempt_brace
            n = default_raids if n_raids is None else n_raids
            if target_ship.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
                self.ctx.log(f"  {target_ship.name} already braced — "
                             f"will roll to repel each raid")
                return True, True
            if self.ctx.is_ai_controlled(target_ship.player, target_ship):
                if not (n > 2 or target_ship.hits_remaining < 6):
                    return False, False
                check = attempt_brace(target_ship, self.ctx.gs, self.ctx.dice)
                self.ctx.log(
                    f"  [AI] {target_ship.name} brace: "
                    f"{'PASSED' if check['passed'] else 'FAILED'} "
                    f"(rolled {check['roll']} vs Ld {check['needed']})")
                return True, check["passed"]
            if not self.ctx.prompt.yes_no("Hit-and-Run Raid — Brace?", msg):
                return False, False
            check = attempt_brace(target_ship, self.ctx.gs, self.ctx.dice)
            self.ctx.log(
                f"  {target_ship.name} brace check: "
                f"{'PASSED' if check['passed'] else 'FAILED'} "
                f"(rolled {check['roll']} vs Ld {check['needed']})")
            return True, check["passed"]
        return _brace_fn

    def _turn_boarding_torps(self, ships, mover=None):
        """Before ordnance moves, each boarding salvo launched on an earlier turn
        may turn up to 45° (s.16). The owner chooses; the AI points it at the
        nearest enemy."""
        from .ordnance import (boarding_torp_may_turn, boarding_torp_suggested_turn,
                               turn_boarding_torp)
        gs = self.ctx.gs
        for i, o_dict in enumerate(list(gs.ordnance)):
            marker = OrdnanceMarker.from_dict(o_dict)
            if mover is not None and marker.owner_player != mover:
                continue
            if not boarding_torp_may_turn(marker, gs.turn_number):
                continue
            suggested = boarding_torp_suggested_turn(marker, ships)
            if self.ctx.is_ai_controlled(marker.owner_player):
                deg = _ai_salvo_turn(marker, gs, suggested)
            else:
                deg = self.ctx.prompt.number(
                    "Boarding Torpedoes",
                    f"Player {marker.owner_player}: boarding torpedoes Str "
                    f"{marker.strength} at ({marker.x:.0f}, {marker.y:.0f}), "
                    f"heading {marker.heading:.0f}°.\n"
                    f"Turn before moving: -45 (clockwise) to +45 (anticlockwise).\n"
                    f"Suggested {suggested:+.0f}° points at the nearest enemy.",
                    suggested, -45, 45)
                if deg is None:
                    deg = 0.0
            if abs(deg) >= 0.5:
                turn_boarding_torp(marker, deg)
                gs.ordnance[i] = marker.to_dict()
                self.ctx.log(f"  Boarding torpedoes Str {marker.strength} turn "
                             f"{deg:+.0f}° to heading {marker.heading:.0f}°")
        self._turn_guided_and_seeking(ships, mover)

    def _guided_reroll(self, player, ship, roll) -> bool:
        """A failed guided-torpedo Leadership test may use a fleet commander
        re-roll: the AI decides by importance (ai_rerolls), a human is asked."""
        tc = self.ctx.tc
        if tc.get_fleet_rerolls(player, ship) <= 0:
            return False
        if self.ctx.is_ai_controlled(player):
            from .ai_rerolls import should_reroll
            if not should_reroll(ship, "guided torpedoes", self.ctx.gs,
                                 tc.get_fleet_rerolls(player, ship),
                                 {"marker": getattr(self, "_guided_marker", None)}):
                return False
        else:
            from .ai_rerolls import should_reroll
            left = tc.get_fleet_rerolls(player, ship)
            if not self.ctx.prompt.choose("Guided Torpedoes - Re-roll?",
                          f"{ship.name} rolled {roll} against Leadership {ship.leadership}. "
                          f"Use a fleet commander re-roll ({left} left)?",
                          [("Re-roll", True), ("Don't", False)],
                          should_reroll(ship, "guided torpedoes", self.ctx.gs, left,
                                        {"marker": getattr(self, "_guided_marker", None)})):
                return False
        return tc.use_fleet_reroll(player, ship)

    def _guided_enemy_choice(self, enemy_player, candidates):
        """The enemy player chooses which of its ships tries to take control of
        guided torpedoes whose launcher failed its test (owner ruling); the AI
        uses its best Leadership."""
        if self.ctx.is_ai_controlled(enemy_player):
            return max(candidates, key=lambda s: s.leadership)
        names = [f"{i + 1}. {s.name} (Ld {s.leadership})" for i, s in enumerate(candidates)]
        pick = self.ctx.prompt.number(
            "Guided Torpedoes - Take Control?",
            f"Player {enemy_player}: the enemy's guided torpedoes failed their guidance "
            f"test. Choose a ship to try to take control (Leadership test), or Cancel:\n\n"
            + "\n".join(names),
            None, 1, len(candidates), integer=True)
        return candidates[pick - 1] if pick else None

    def _turn_guided_and_seeking(self, ships, mover=None):
        """Seeking torpedoes turn up to 45° at the nearest enemy ship; guided
        torpedoes turn up to 45° for whoever wins the Leadership tests (s.16).
        Neither turns in the ordnance phase of its launch turn."""
        from .ordnance import (seeking_turn, guided_control, guided_suggested_turn,
                               turn_boarding_torp)
        gs = self.ctx.gs
        for i, o_dict in enumerate(list(gs.ordnance)):
            marker = OrdnanceMarker.from_dict(o_dict)
            if mover is not None and marker.owner_player != mover:
                continue
            if marker.launched_turn >= gs.turn_number:
                continue
            if marker.ordnance_type == OrdnanceType.TORPEDO_SEEKING.value:
                deg = seeking_turn(marker, ships)
                label = "Seeking torpedoes"
            elif marker.ordnance_type == OrdnanceType.TORPEDO_GUIDED_LD.value:
                self._guided_marker = marker        # the re-roll's value (ai_rerolls)
                controller, logs = guided_control(marker, gs, self.ctx.dice,
                                                  reroll_fn=self._guided_reroll,
                                                  choose_enemy_fn=self._guided_enemy_choice)
                for line in logs:
                    self.ctx.log(line)
                if controller is None:
                    continue
                suggested = guided_suggested_turn(marker, ships, controller)
                if self.ctx.is_ai_controlled(controller):
                    deg = (_ai_salvo_turn(marker, gs, suggested)
                           if controller == marker.owner_player else suggested)
                else:
                    who = "your" if controller == marker.owner_player else "the enemy's"
                    deg = self.ctx.prompt.number(
                    "Guided Torpedoes",
                        f"Player {controller}: you control {who} guided torpedoes Str "
                        f"{marker.strength} at ({marker.x:.0f}, {marker.y:.0f}), heading "
                        f"{marker.heading:.0f}°.\nTurn before moving: -45 (clockwise) to "
                        f"+45 (anticlockwise).\nSuggested {suggested:+.0f}° points at the "
                        f"nearest of your enemy's ships.",
                        suggested, -45, 45)
                    if deg is None:
                        deg = 0.0
                label = "Guided torpedoes"
            else:
                continue
            if abs(deg) >= 0.5:
                turn_boarding_torp(marker, deg)
                gs.ordnance[i] = marker.to_dict()
                self.ctx.log(f"  {label} Str {marker.strength} turn {deg:+.0f}° to "
                             f"heading {marker.heading:.0f}°")

    def _choose_mr_attack_modes(self, ships, removed, mover=None, touching=None) -> dict:
        """{marker id: "bomber" | "assault_boat"} for multi-role craft touching an
        enemy ship. Craft with only one attacking role use it; craft that can do
        both attack the same way as the rest of their wave on that ship (s.24):
        the owner chooses (the AI raids ships with 3+ turrets, else bombs)."""
        from .geometry import circle_touches_square
        from .ordnance import craft_roles, MULTI_ROLE_TYPES, mr_attack_mode_ai
        gs = self.ctx.gs
        modes, groups = {}, {}
        for o in gs.ordnance:
            m = OrdnanceMarker.from_dict(o)
            if m.id in removed or m.ordnance_type not in MULTI_ROLE_TYPES:
                continue
            if mover is not None and m.owner_player != mover:
                continue
            roles = craft_roles(m.ordnance_type)
            can_bomb = "bomber" in roles
            can_raid = "assault_boat" in roles and gs.rule_hit_and_run
            if not (can_bomb or can_raid):
                continue
            target = next((s for s in ships
                           if s.player != m.owner_player
                           and not s.is_destroyed and not s.is_disengaged
                           and s.status not in ("drifting_hulk", "burning_hulk")
                           and (touching(m, s) if touching else
                                circle_touches_square(s.x, s.y, s.base_radius,
                                                      m.x, m.y, m.heading))), None)
            if target is None:
                continue
            if can_bomb and can_raid:
                groups.setdefault((target.id, m.owner_player), (target, []))[1].append(m)
            else:
                modes[m.id] = "bomber" if can_bomb else "assault_boat"
        for (_sid, owner), (target, ms) in groups.items():
            names = ms[0].ordnance_type.replace("_", " ").title()
            best = mr_attack_mode_ai(target, self.ctx.gs, owner, ms[0].special_rules)
            if self.ctx.is_ai_controlled(owner):
                mode = best
            else:
                from .waves import bomber_squadron_value, raid_squadron_value
                bv = bomber_squadron_value(target, self.ctx.gs)
                av = raid_squadron_value(target, self.ctx.gs, owner, ms[0].special_rules)
                mode = self.ctx.prompt.choose("Multi-role Attack Craft",
                    f"{len(ms)} {names} squadron(s) attack {target.name} "
                    f"({target.effective_turrets} turrets, Armour {target.lowest_armor_value}+)."
                    f"\n\nExpected VP per squadron: as bombers {bv:.1f}, as assault boats "
                    f"(hit-and-run raids) {av:.1f}.",
                    [("Bombers", "bomber"), ("Assault boats", "assault_boat")], best)
            self.ctx.log(f"  {len(ms)} {names} attack {target.name} as "
                         f"{'bombers' if mode == 'bomber' else 'assault boats'}")
            for m in ms:
                modes[m.id] = mode
        return modes

    def _brace_vs_ordnance(self, marker, ship, expected):
        """Offer Brace for Impact to a ship about to be attacked by ordnance,
        before turrets or attack rolls (s.7). The launching ship counts as the
        attacker (one attempt per attacker per turn). Returns the decision, or
        None when there is no combat panel to ask through."""
        combat = getattr(self.ctx, "combat", None)
        if combat is None:
            return None
        from .combat import squadron_group
        launcher = self.ctx.gs.get_ship_by_id(marker.launched_by)
        name = f"{marker.ordnance_type.replace('_', ' ')}" + (
            f" from {launcher.name}" if launcher else "")
        return combat._brace_before_attack(
            marker.launched_by or marker.id, name, ship, expected,
            group=squadron_group(ship, self.ctx.gs.get_ships()), attacker=launcher)

    def _resolve_moving_ship_contacts(self):
        """Ships that moved into ordnance during their own move are attacked by
        it now (s.15). execute_movement records the markers each ship touched."""
        gs = self.ctx.gs
        live = {o["id"] for o in gs.ordnance}
        for sd in list(gs.ships):
            pending = sd.get("pending_ordnance_contacts") or []
            if not pending:
                continue
            ship = gs.get_ship_by_id(sd["id"])
            ship.pending_ordnance_contacts = []
            gs.update_ship(ship)
            forced = {mid: ship.id for mid in pending if mid in live}
            if not forced or ship.is_destroyed or ship.is_disengaged:
                continue
            self.ctx.log(f"  {ship.name} moved into {len(forced)} ordnance marker(s)")
            self._resolve_ship_contacts([ship], forced=forced)
        self.ctx.board.redraw()

    def _remove_blast_contact_ordnance(self, ships, mover, skip_ids, touching):
        """Resolve optional blast-marker and Miasma losses before ship attacks."""
        from .optional_rules import blast_rules, in_blast_contact
        from .ordnance import check_ordnance_vs_blast_contact

        modern = blast_rules() != "standard"

        def through_blast(ship, bms):
            return "miasma" in ship.special_rules or (
                modern and in_blast_contact(ship, bms, ships))

        if not modern and not any("miasma" in ship.special_rules for ship in ships):
            return skip_ids

        bms = self.ctx.gs.get_blast_markers()
        rolled, gone = set(), set()
        for marker in [OrdnanceMarker.from_dict(o) for o in self.ctx.gs.ordnance]:
            key = marker.wave_id or marker.id
            if (marker.id in skip_ids or key in rolled or marker.cap_ship_id
                    or (mover is not None and marker.owner_player != mover)):
                continue
            hit = next((ship for ship in ships if not ship.is_destroyed
                        and ship.player != marker.owner_player
                        and touching(marker, ship) and through_blast(ship, bms)), None)
            if hit is None:
                continue
            rolled.add(key)
            if check_ordnance_vs_blast_contact(self.ctx.dice):
                gone.update(o["id"] for o in self.ctx.gs.ordnance
                            if (o.get("wave_id") or o["id"]) == key)
                why = ("Miasma of Pestilence" if "miasma" in hit.special_rules
                       else "its blast markers")
                self.ctx.log(f"  {marker.ordnance_type} attacking {hit.name} destroyed by "
                             f"{why}")
        if gone:
            self.ctx.gs.ordnance = [o for o in self.ctx.gs.ordnance if o["id"] not in gone]
        return (frozenset(skip_ids) | gone) if gone else skip_ids

    def _choose_turret_defence(self, ships, mover, skip_ids, touching):
        """Record which incoming ordnance type each ship's turrets defend against."""
        from .ordnance import (ATTACK_CRAFT_TYPES, choose_turret_target,
                               is_torpedo_salvo as is_torp, attacks_ships as _attacks)

        live = [OrdnanceMarker.from_dict(o) for o in self.ctx.gs.ordnance]
        for ship in ships:
            if (ship.is_destroyed or ship.is_disengaged or ship.turrets_used_vs
                    or "ork_turrets" in ship.special_rules or ship.effective_turrets <= 0):
                continue
            incoming = [marker for marker in live
                        if marker.owner_player != ship.player and marker.id not in skip_ids
                        and not marker.cap_ship_id
                        and (mover is None or marker.owner_player == mover)
                        and touching(marker, ship)]
            craft = [marker for marker in incoming
                     if marker.ordnance_type in ATTACK_CRAFT_TYPES
                     and _attacks(marker.ordnance_type)]
            torps = [marker for marker in incoming
                     if is_torp(marker) or "mine" in marker.ordnance_type]
            if craft and torps:
                kind = choose_turret_target(
                    ship, craft, torps, self.ctx.gs,
                    ai=self.ctx.is_ai_controlled(ship.player, ship))
                fresh = self.ctx.gs.get_ship_by_id(ship.id)
                fresh.turrets_used_vs = kind
                self.ctx.gs.update_ship(fresh)
                self.ctx.log(f"  {ship.name} turrets defend against "
                             f"{'attack craft' if kind == 'craft' else 'torpedoes / mines'} "
                             f"this phase")
        return [self.ctx.gs.get_ship_by_id(ship.id) or ship for ship in ships]

    def _resolve_ship_contacts(self, ships, mover=None, skip_ids=frozenset(),
                               forced=None):
        """Ordnance touching ships attacks them (s.15): turrets fire at incoming
        attack craft, multi-role craft choose how to attack, then torpedoes,
        bombers, mines and assault boats resolve.

        mover: only this player's markers (the ordnance phase runs one pass per
        player); None for all. forced: {marker id: ship id} contacts made by a
        ship moving into ordnance during its own move; only those resolve, and
        they count as touching whatever the end positions."""
        from .star_forts import hidden_from as _sf_hidden   # a star fort's quadrants
        from .ordnance import craft_roles
        from .ordnance import (check_torpedo_contact, resolve_torpedo_attack,
                               torpedo_may_attack, is_torpedo_salvo,
                               resolve_bomber_attack, resolve_mine_contact,
                               resolve_bomber_interception, attacks_ships,
                               ATTACK_CRAFT_TYPES)
        from .geometry import circle_touches_square

        path_start = getattr(self, "_ord_path_start", None) or {}

        def contact_point(m, s):
            """Where a torpedo salvo touched the ship during this move (its
            whole path counts, s.15), else None."""
            from .geometry import torpedo_first_contact
            x0, y0 = path_start.get(m.id, (m.x, m.y))
            return torpedo_first_contact(s.x, s.y, s.base_radius, x0, y0, m.x, m.y, m.heading)

        def touching(m, s):
            if forced is not None:
                return forced.get(m.id) == s.id
            if _sf_hidden(s, m.x, m.y):
                return False     # a star fort: the quadrant on the marker's side
            if is_torpedo_salvo(m):
                return check_torpedo_contact(m, s) or contact_point(m, s) is not None
            return circle_touches_square(s.x, s.y, s.base_radius, m.x, m.y, m.heading)

        skip_ids = self._remove_blast_contact_ordnance(ships, mover, skip_ids, touching)

        # 3. Check ordnance contact with ships
        to_remove_after = set()

        # s.28 turret split: a ship touched this phase by both attack craft that
        # attack it and torpedoes / mines chooses which its turrets defend against
        # (Orks fire at everything); the AI by expected hits saved, a human is asked
        ships = self._choose_turret_defence(ships, mover, skip_ids, touching)

        # Owner: the moving player moves markers one at a time, so it chooses
        # which of its ordnance meets a ship's CAP first. Craft first is the
        # default (a wave soaks the CAP up for a big salvo); torpedoes first
        # lets a small salvo draw the CAP off a wave (the AI and "Auto" by
        # formations.contact_order_values)
        self._torps_first_vs_cap(ships, mover, skip_ids, touching, to_remove_after)

        # Phase 1: attack craft wave interception — turrets (with massed bonus) fire
        # once per ship at every incoming wave of bombers and assault boats before
        # any attack or hit-and-run raid resolves.
        live_ordnance = [OrdnanceMarker.from_dict(o) for o in self.ctx.gs.ordnance]
        from .waves import ship_attack_plan
        from . import combat as _combat          # the Pthuxutl disruptor cannon
        self._wave_plan = {}            # attacking marker id -> how it attacks which ship
        planned = set()
        wave_spent = set()              # whole waves removed after attacking (s.25)
        for s in ships:
            if s.is_destroyed or s.is_disengaged:
                continue
            # Enemy attack craft touching this ship, by wave (a lone squadron is
            # its own group). Turrets fire once at each group that must attack.
            touching_craft = [
                m for m in live_ordnance
                if m.ordnance_type in ATTACK_CRAFT_TYPES and not m.cap_ship_id
                and (mover is None or m.owner_player == mover)
                and m.owner_player != s.player
                and m.id not in skip_ids and m.id not in planned
                and touching(m, s)]
            groups = {}
            for m in touching_craft:
                groups.setdefault(m.wave_id or m.id, []).append(m)
            for key, group in groups.items():
                if group[0].wave_id:    # the whole wave, lead first
                    group = sorted((m for m in live_ordnance if m.wave_id == key
                                    and m.id not in to_remove_after), key=lambda m: m.wave_order)
                # CAP fighters intercept any enemy ordnance the ship encounters,
                # on contact, lead first, before the turrets fire (s.26; s.23)
                group = self._cap_vs_group(group, s, to_remove_after)
                if not group or not any(attacks_ships(m.ordnance_type) for m in group):
                    continue            # fighters alone don't attack ships
                planned.update(m.id for m in group)
                # Brace for Impact before the turrets fire at a wave that may make
                # attack runs (s.7); raids keep their own order (s.31)
                if any("bomber" in craft_roles(m.ordnance_type) for m in group):
                    self._brace_vs_ordnance(group[0], s, 2.0 * len(group))
                    s = self.ctx.gs.get_ship_by_id(s.id) or s     # keep the brace
                # s.27: multi-role fighter-bombers may suppress turrets instead
                # of attacking, chosen before the turrets fire (suppressors to
                # the front; at least one squadron attacks)
                from .waves import mr_suppress_candidates, apply_mr_suppress, best_mr_suppress
                mr_suppress = {}
                if mr_suppress_candidates(group) and len(group) > 1:
                    from .ordnance import turret_hit_on, ordnance_turrets
                    owner = group[0].owner_player
                    hook = getattr(self.ctx.gs, "mr_suppress_hook", None)
                    if self.ctx.is_ai_controlled(owner) or hook is None:
                        from .ordnance import get_massed_turret_bonus
                        t = ordnance_turrets(s, self.ctx.gs)
                        n = best_mr_suppress(group, t, (7 - turret_hit_on(s)) / 6.0,
                                             s.lowest_armor_value,
                                             shots=t + get_massed_turret_bonus(s, ships))
                    else:
                        n = hook(s, group)
                    group, mr_suppress = apply_mr_suppress(group, n or 0)
                    if mr_suppress:
                        self.ctx.log(f"  {len(mr_suppress)} multi-role squadron(s) suppress "
                                     f"{s.name}'s turrets instead of attacking")
                # a Pthuxutl disruptor cannon fires before the turrets
                if group and _combat.disruptor_vs_ordnance(s, group[0].id, self.ctx.gs, self.ctx.dice):
                    to_remove_after.update(m.id for m in group)
                    continue
                p1 = resolve_bomber_interception(
                    len(group), s, ships, self.ctx.dice, self.ctx.gs,
                    marker=group[0] if group else None)
                for msg in p1["log"]:
                    self.ctx.log(msg)
                plan = ship_attack_plan(group, p1["killed"], mr_suppress,
                                        self.ctx.gs.rule_turret_suppression_remastered)
                by_id = {m.id: m for m in group}
                for mid in plan["killed"]:      # (Remastered: fighters first)
                    m = by_id[mid]
                    self.ctx.log(f"  {m.ordnance_type} [{m.id[:8]}] destroyed by turrets")
                    to_remove_after.add(m.id)
                n_bombers = sum(1 for m in plan["attackers"]
                                if "bomber" in craft_roles(m.ordnance_type))
                for m in plan["attackers"]:
                    self._wave_plan[m.id] = {"ship": s.id,
                                             "suppressed": m.id in plan["suppressed"],
                                             "fighters": plan["suppressors"],
                                             "bombers": n_bombers,
                                             "bonus": (plan.get("bonus", 0)
                                                       if m.id == plan.get("bonus_to") else 0)}
                if plan.get("bonus"):
                    self.ctx.log(f"  Remastered suppression: {plan['suppressors']} fighter(s) "
                                 f"in the wave add {plan['bonus']} attack(s) (capped at "
                                 f"{n_bombers} surviving bomber(s))")
                if group[0].wave_id:
                    if plan["suppressors"] and not plan.get("bonus") and \
                            not self.ctx.gs.rule_turret_suppression_remastered:
                        self.ctx.log(f"  {plan['suppressors']} fighter squadron(s) in the "
                                     f"wave suppress turrets for "
                                     f"{len(plan['suppressed'])} bomber squadron(s)")
                    wave_spent.update(plan["removed_after"])

        # Multi-role craft that can attack as bombers or assault boats choose
        # now, after the turrets have fired, one way per wave (s.24)
        mr_modes = self._choose_mr_attack_modes(ships, to_remove_after | skip_ids, mover,
                                                touching)

        # Per-marker ship contact resolution
        for o_dict in list(self.ctx.gs.ordnance):
            marker = OrdnanceMarker.from_dict(o_dict)
            if marker.id in to_remove_after or marker.id in skip_ids:
                continue
            if mover is not None and marker.owner_player != mover:
                continue
            if forced is not None and marker.id not in forced:
                continue

            is_torp = is_torpedo_salvo(marker)
            is_bomber = (marker.ordnance_type in (
                OrdnanceType.BOMBER.value, OrdnanceType.MANTA.value)
                or mr_modes.get(marker.id) == "bomber")
            is_assault_boat = (marker.ordnance_type == OrdnanceType.ASSAULT_BOAT.value
                               or mr_modes.get(marker.id) == "assault_boat")

            if is_torp:
                # Torpedoes attack ANY ship they contact (friend or foe), except
                # friendly ships that were in base contact with the launcher at
                # launch (captured in marker.launch_exempt_ships).
                # Ships in the order the salvo reaches them along its path
                _h = math.radians(marker.heading)
                for s in sorted(ships, key=lambda sh: (sh.x - marker.x) * math.cos(_h)
                                + (sh.y - marker.y) * math.sin(_h)):
                    if s.is_destroyed or s.is_disengaged:
                        continue
                    if s.status == "destroyed":
                        continue
                    if (s.id in (marker.launch_exempt_ships or [])
                            and marker.launched_turn == self.ctx.gs.turn_number):
                        continue
                    if not torpedo_may_attack(marker, s, self.ctx.gs):
                        continue   # not a valid target, outside the launch arc, or already attacked
                    if not touching(marker, s):
                        continue

                    # CAP fighters intercept before the torpedo hits
                    if self._check_cap_intercept(marker, s, to_remove_after):
                        break
                    # a Pthuxutl disruptor cannon fires before the turrets
                    if _combat.disruptor_vs_ordnance(s, marker.id, self.ctx.gs, self.ctx.dice):
                        to_remove_after.add(marker.id)
                        break

                    self.ctx.log(
                        f"  Torpedoes contact {s.name}"
                        + (" (FRIENDLY FIRE!)" if s.player == marker.owner_player else "")
                        + "!")
                    # The attack comes from where the salvo touched the ship
                    # (armour facing, shield impacts), not where it ended up
                    hit_at = (None if forced is not None or check_torpedo_contact(marker, s)
                              else contact_point(marker, s))
                    attacker = marker
                    if hit_at is not None:
                        attacker = OrdnanceMarker.from_dict(
                            {**marker.to_dict(), "x": hit_at[0], "y": hit_at[1]})
                    # Brace for Impact before turrets and to-hit rolls (s.7)
                    braced = self._brace_vs_ordnance(
                        marker, s, marker.strength * max(0, 7 - s.armor_vs(attacker.x, attacker.y)) / 6)
                    s = self.ctx.gs.get_ship_by_id(s.id) or s     # keep the brace
                    result = resolve_torpedo_attack(
                        attacker, s, self.ctx.dice, self.ctx.gs,
                        all_ships=ships,
                        brace_decision_fn=None if braced is not None else self._raid_brace_fn())
                    marker.attacked_turns = {**(marker.attacked_turns or {}),
                                             s.id: self.ctx.gs.turn_number}
                    raids = result.get("raids")
                    if raids:
                        self.ctx.log(
                            f"  Raid result: {len(raids['crits_applied'])} crit(s), "
                            f"{raids['damage']} damage, {raids['repelled']} repelled, "
                            f"{raids['failures']} failed")

                    # remaining_strength = initial − turret_kills − hits;
                    # torps destroyed by turrets and torps that struck the target
                    # are both spent — only misses pass through.
                    marker.strength = result["remaining_strength"]
                    if result["hits"] > 0:
                        self.ctx.check_destruction(s)
                    if marker.strength <= 0:
                        to_remove_after.add(marker.id)
                        break
                    # Update marker for next ship in path
                    for j, od in enumerate(self.ctx.gs.ordnance):
                        if od["id"] == marker.id:
                            self.ctx.gs.ordnance[j] = marker.to_dict()
                            break

            elif is_bomber:
                # Bombers attack the enemy ship their wave (or they alone)
                # contacted and faced turrets from
                plan = self._wave_plan.get(marker.id)
                for s in ships:
                    if plan is None or s.id != plan["ship"]:
                        continue
                    if s.is_destroyed or s.is_disengaged:
                        continue
                    # CAP fighters intercept before the bomber attacks
                    if self._check_cap_intercept(marker, s, to_remove_after):
                        break

                    self.ctx.log(
                        f"  {marker.ordnance_type} attacks {s.name}!")

                    # Turret suppression by fighters in the same wave: XR (s.27)
                    # exactly 3 attacks for a suppressed bomber; Remastered p.82
                    # the wave's fighter bonus once, on top of normal attacks
                    if self.ctx.gs.rule_turret_suppression_remastered:
                        result = resolve_bomber_attack(
                            marker, s, self.ctx.dice, self.ctx.gs,
                            bonus_attacks=plan.get("bonus", 0))
                    elif plan["suppressed"]:
                        result = resolve_bomber_attack(
                            marker, s, self.ctx.dice, self.ctx.gs,
                            suppressed_by_fighter=True)
                    else:
                        result = resolve_bomber_attack(
                            marker, s, self.ctx.dice, self.ctx.gs)

                    if result["hits"] > 0:
                        self.ctx.check_destruction(s)
                    to_remove_after.add(marker.id)
                    break

            elif marker.ordnance_type == OrdnanceType.MINE_FIELD.value:
                # Mine fields detonate against any ship in contact (friend or foe).
                # Only friendly ships that were in base contact with the launcher
                # at launch are exempt (captured in marker.launch_exempt_ships).
                for s in ships:
                    if s.is_destroyed or s.is_disengaged:
                        continue
                    if s.status in ("drifting_hulk", "burning_hulk", "destroyed"):
                        continue
                    if (s.id in (marker.launch_exempt_ships or [])
                            and marker.launched_turn == self.ctx.gs.turn_number):
                        continue
                    if not touching(marker, s):
                        continue

                    # CAP fighters intercept the mine before it detonates
                    if self._check_cap_intercept(marker, s, to_remove_after):
                        break

                    self.ctx.log(
                        f"  Mine contacts {s.name}"
                        + (" (FRIENDLY FIRE!)" if s.player == marker.owner_player else "")
                        + "!")
                    self._brace_vs_ordnance(
                        marker, s, 8 * max(0, 7 - s.armor_vs(marker.x, marker.y)) / 6)
                    s = self.ctx.gs.get_ship_by_id(s.id) or s     # keep the brace
                    result = resolve_mine_contact(
                        marker, s, self.ctx.dice, self.ctx.gs, ships)
                    if result["hits"] > 0:
                        self.ctx.check_destruction(s)
                    to_remove_after.add(marker.id)
                    break  # one ship triggers the field

            elif is_assault_boat:
                if not self.ctx.gs.rule_hit_and_run:
                    continue
                # Assault boats trigger hit-and-run raids against enemy ships
                from .hit_and_run import resolve_hit_and_run
                plan = self._wave_plan.get(marker.id)
                for s in ships:
                    if plan is None or s.id != plan["ship"]:
                        continue
                    if s.is_destroyed or s.is_disengaged:
                        continue
                    if s.status in ("drifting_hulk", "burning_hulk", "destroyed"):
                        continue

                    # CAP fighters intercept before the raid
                    if self._check_cap_intercept(marker, s, to_remove_after):
                        break

                    self.ctx.log(
                        f"  Assault boats contact {s.name} — hit-and-run raid!")

                    _brace_fn = self._raid_brace_fn(marker.strength)

                    result = resolve_hit_and_run(
                        marker, s, self.ctx.dice, self.ctx.gs, _brace_fn)

                    n_crits = len(result["crits_applied"])
                    n_repelled = result["repelled"]
                    n_failed = result["failures"]
                    self.ctx.log(
                        f"  Raid result: {n_crits} crit(s) applied, "
                        f"{n_repelled} repelled, {n_failed} failed")
                    self.ctx.check_destruction(s)
                    to_remove_after.add(marker.id)
                    break

        # Remove spent ordnance; a wave that attacked a ship is removed whole,
        # squadrons that didn't attack included (s.25)
        to_remove_after |= wave_spent
        if to_remove_after:
            self.ctx.gs.ordnance = [
                o for o in self.ctx.gs.ordnance
                if o["id"] not in to_remove_after]
        from .waves import tidy_waves
        tidy_waves(self.ctx.gs)


    def _resolve_ordnance_movement(self):
        """Move all ordnance markers in the ordnance phase.
        Order: degrade Tau missiles, move all, blast checks,
        ordnance-vs-ordnance interactions, then ship contacts."""
        from .ordnance import (move_ordnance, degrade_tau_missiles,
                                check_ordnance_vs_blast,
                                check_ordnance_vs_phenomena,
                                resolve_ordnance_interactions)

        self.ctx.log("--- Ordnance Movement ---")

        # Sync CAP fighters to their parent ships before movement
        self._update_cap_positions()

        # Degrade Tau missiles from previous turns
        degrade_tau_missiles(self.ctx.gs, self.ctx.dice, self.ctx.gs.turn_number)

        # Minefields (Rulebook p.67): in their owner's ordnance phase, detection,
        # mines placed (they move this phase, owner ruling) and ships inside hit
        from .minefields import ordnance_phase as _minefield_phase
        gs_ = self.ctx.gs
        owners = (1, 2) if getattr(self, "aa_turn", None) is not None else (gs_.active_player,)
        for owner in owners:
            for line in _minefield_phase(gs_, self.ctx.dice, owner,
                                         getattr(gs_, "minefield_hook", None)):
                self.ctx.log(line)
        # the Berzerker Tide's extra attack craft (Khorne), after this phase's
        # launches and before anything moves
        from .chaos_boons import tide_launch as _tide_launch
        for owner in owners:
            _tide_launch(gs_, self.ctx.dice, owner)

        # The AI player whose turn it isn't (IGOUGO; alternate activation runs
        # both players' AI ordnance phases): at the start of this ordnance phase
        # its torpedo bombers may fire (s.21: any ordnance phase after their
        # launch turn) and its Tau missiles make their move (Tau Missiles: each
        # ordnance phase), as in its own phase
        if getattr(self, "aa_turn", None) is None:
            self._ai_off_turn_ordnance()

        # Unmoved Tau missiles (either player's: they move every ordnance
        # phase) auto-move at minimum speed straight
        for i, o_dict in enumerate(list(self.ctx.gs.ordnance)):
            if (o_dict.get("ordnance_type") == OrdnanceType.TORPEDO_GUIDED.value
                    and not o_dict.get("moved_this_phase", False)):
                marker = OrdnanceMarker.from_dict(o_dict)
                rad = math.radians(marker.heading)
                marker.x += 20 * math.cos(rad)  # minimum speed
                marker.y += 20 * math.sin(rad)
                self.ctx.gs.ordnance[i] = marker.to_dict()
                self.ctx.log(
                    f"  Tau missiles Str {marker.strength} auto-moved 20cm (minimum)")

        # AI attack craft pick their targets for this move (s.18)
        from .ordnance import recorded_craft_targets
        for player in (1, 2):
            if self.ctx.is_ai_controlled(player):
                recorded_craft_targets(self.ctx.gs, player)

        # Both players move and attack with all their ordnance; the player whose
        # turn it is moves all of theirs first (s.15)
        active = self.ctx.gs.active_player
        for mover in (active, 2 if active == 1 else 1):
            ships = self.ctx.gs.get_ships()
            blast_markers = self.ctx.gs.get_blast_markers()
            phenomena = self.ctx.gs.get_phenomena()
            to_remove = set()

            # 1. Move this player's ordnance
            self._turn_boarding_torps(ships, mover)

            self._ord_path_start = {}
            from .waves import members as wave_members, wave_speed
            all_markers = [OrdnanceMarker.from_dict(o) for o in self.ctx.gs.ordnance]
            wave_of = {}                 # lead id -> its wave's other member ids
            for i, o_dict in enumerate(list(self.ctx.gs.ordnance)):
                marker = OrdnanceMarker.from_dict(o_dict)
                if marker.owner_player != mover:
                    continue
                aa = getattr(self, "aa_turn", None)
                if aa is not None:
                    # Alternate activation: 1 move on its first round, then 2
                    if not aa.may_move_ordnance(o_dict):
                        continue
                    aa.record_ordnance_move(o_dict)
                if marker.wave_id:
                    # A wave moves as one marker, at its slowest squadron's
                    # speed, with one blast marker roll (s.25)
                    ms = wave_members(all_markers, marker.wave_id)
                    if ms[0].id != marker.id:
                        continue                         # follows its lead
                    wave_of[marker.id] = [m.id for m in ms[1:]]
                    marker.speed = wave_speed(ms)
                self._ord_path_start[marker.id] = (marker.x, marker.y)
                move_ordnance(marker, self.ctx.gs, self.ctx.dice)
                if marker.wave_id:
                    marker.speed = o_dict["speed"]

                # CAP fighters are co-located with their ship; skip off-table check
                if marker.cap_ship_id:
                    self.ctx.gs.ordnance[i] = marker.to_dict()
                    continue

                # Off table check
                from .low_orbit import marker_off_bounds
                if marker_off_bounds(marker.x, marker.y, self.ctx.gs.table_width,
                                     self.ctx.gs.table_height):
                    to_remove.add(marker.id)
                    from .low_orbit import is_low, planet_edge_y
                    if is_low(marker.y) and marker.y >= planet_edge_y():
                        from .planet_scenarios import barrage_strike
                        barrage_strike(self.ctx.gs, marker, self.ctx.dice)
                    self.ctx.log(f"  {marker.ordnance_type} left the table")
                    continue

                # Blast marker destruction (D6=6)
                if check_ordnance_vs_blast(marker, blast_markers, self.ctx.dice):
                    to_remove.add(marker.id)
                    self.ctx.log(f"  {marker.ordnance_type} destroyed by blast marker")
                    continue

                # A charging Blackstone's template, anywhere along the move
                from .blackstone import ordnance_path_hit
                from .ordnance import (TORP_BODY_HALF_W_CM, ATTACK_CRAFT_HALF_SIDE_CM,
                                       _TORP_LIKE)
                fort = ordnance_path_hit(
                    self.ctx.gs, self._ord_path_start.get(marker.id), (marker.x, marker.y),
                    TORP_BODY_HALF_W_CM if marker.ordnance_type in _TORP_LIKE
                    else ATTACK_CRAFT_HALF_SIDE_CM)
                if fort:
                    to_remove.add(marker.id)
                    self.ctx.log(f"  {marker.ordnance_type} destroyed by {fort}'s charging "
                                 f"shot")
                    continue

                # Terrain check: applies to all ordnance types.
                # Torpedoes/mines: asteroid/planet/warp rift = auto-destroyed; dust = D6=6.
                # Attack craft: asteroid = D6=6; warp rift/planet = auto-destroyed.
                destroyed, terrain_type = check_ordnance_vs_phenomena(
                    marker, phenomena, self.ctx.dice,
                    start=self._ord_path_start.get(marker.id))
                if destroyed:
                    to_remove.add(marker.id)
                    if "planet" in terrain_type:
                        from .planet_scenarios import barrage_strike
                        barrage_strike(self.ctx.gs, marker, self.ctx.dice)
                    self.ctx.log(
                        f"  {marker.ordnance_type} destroyed by {terrain_type}")
                    continue

                # Update position
                self.ctx.gs.ordnance[i] = marker.to_dict()

            # Waves: the rest of each wave goes where its lead went, or with it
            for lead_id, others in wave_of.items():
                lead = next((o for o in self.ctx.gs.ordnance if o["id"] == lead_id), None)
                for j, o in enumerate(self.ctx.gs.ordnance):
                    if o["id"] not in others:
                        continue
                    if lead_id in to_remove or lead is None:
                        to_remove.add(o["id"])
                    else:
                        self.ctx.gs.ordnance[j] = {**o, "x": lead["x"], "y": lead["y"],
                                                   "heading": lead["heading"]}
                        self._ord_path_start[o["id"]] = self._ord_path_start.get(lead_id)

            # Remove off-table and blast-destroyed ordnance
            if to_remove:
                self.ctx.gs.ordnance = [
                    o for o in self.ctx.gs.ordnance if o["id"] not in to_remove]

            # 2. Ordnance-vs-ordnance interactions (fighters intercept, torp collisions)
            interaction_logs = resolve_ordnance_interactions(self.ctx.gs, self.ctx.dice)
            for log in interaction_logs:
                self.ctx.log(log)

            self._resolve_ship_contacts(ships, mover, frozenset(to_remove))

            # 3. Short burn torpedoes that moved may run out of fuel (s.16)
            from .ordnance import short_burn_fuel_checks
            for log in short_burn_fuel_checks(self.ctx.gs, self.ctx.dice, mover):
                self.ctx.log(log)

        self.ctx.log(
            f"  Ordnance phase complete: {len(self.ctx.gs.ordnance)} markers remain")
        self.ctx.board.redraw()

