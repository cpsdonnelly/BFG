"""Dark Eldar rules (bfgxr/rules/08_dark-eldar.md, Xenos p.4-6): shadowfields
and their tracking marks, flickerfields, movement. Pure logic; the engine
calls these from combat, ordnance and movement."""
from typing import Optional


def is_dark_eldar(ship) -> bool:
    return "dark_eldar" in (getattr(ship, "special_rules", None) or [])


def has_shadowfield(ship) -> bool:
    """Shadowfields work until a Shadowfield Generators Destroyed crit (which
    removes the rule, combat.apply_crit_effects)."""
    return "shadowfield" in (getattr(ship, "special_rules", None) or [])


def attacker_unit_key(attacker) -> str:
    """Tracking marks are limited to one per target per attacking ship or
    squadron."""
    if attacker is None:
        return "?"
    return getattr(attacker, "squadron_id", "") or getattr(attacker, "id", "") or "?"


def add_tracking_mark(gs, target, attacker) -> None:
    """A gunnery hit on a shadowfielded ship or squadron: one mark per
    attacking ship or squadron, on every ship of the target's unit, to the end
    of the turn (applied even if the hit was saved by bracing). Owner: an
    option turns tracking marks on (GameState.rule_tracking_marks, off by
    default, owner ruling 2026-12-03); while off a shadowfield always saves on
    2+."""
    if not has_shadowfield(target) or not getattr(gs, "rule_tracking_marks", False):
        return
    key = attacker_unit_key(attacker)
    unit = [s for s in gs.get_ships() if target.squadron_id
            and s.squadron_id == target.squadron_id] if target.squadron_id else []
    for ship in unit or [gs.get_ship_by_id(target.id) or target]:
        if key not in ship.tracking_marks:
            ship.tracking_marks = list(ship.tracking_marks) + [key]
            gs.update_ship(ship)
    if key not in target.tracking_marks:
        target.tracking_marks = list(target.tracking_marks) + [key]


def shadowfield_need(target) -> Optional[int]:
    """The shadowfield save against lance and ordnance hits (and ordnance
    raids): 2+, +1 per tracking mark, at most 6+. None without shadowfields."""
    if not has_shadowfield(target):
        return None
    return min(6, 2 + len(target.tracking_marks or []))


# Remastered's shadowfields against attacks XR gives them no protection from
# (owner rulings 2026-12-03): teleport attacks (a save per raid, like ordnance
# raids) and ramming / boarding (one save against the attempt, none against
# the damage if it fails). Each has its own switch on the GameState.
_ATTEMPT_RULE = {"teleport": "rule_shadowfield_teleport",
                 "ram": "rule_shadowfield_ram_board",
                 "board": "rule_shadowfield_ram_board",
                 "nova": "rule_shadowfield_nova",
                 "strength": "rule_shadowfield_remastered",
                 "portal": "rule_shadowfield_remastered"}


def shadowfield_blasts(gs, target, n: int, origin=None) -> None:
    """Remastered: each shadowfield save that succeeds places a blast marker in
    contact with the ship ("Missed! Place a Blast marker in contact with the
    ship"), as close as possible to the attack's origin (the shield impact
    placement, combat._place_shield_impacts). Off with the owner's switch
    (`rule_shadowfield_remastered`; XR places none)."""
    if gs is None or n <= 0 or not getattr(gs, "rule_shadowfield_remastered", True):
        return
    from .combat import _place_shield_impacts
    fresh = gs.get_ship_by_id(target.id) or target
    _place_shield_impacts(fresh, n, gs, origin)
    gs.add_log(f"  {target.name} shadowfield: {n} blast marker(s) placed in contact")


def shadowfield_need_vs(gs, target, kind: str) -> Optional[int]:
    """The shadowfield save against a teleport attack, ram or boarding
    attempt ("teleport" / "ram" / "board"), or None (no shadowfields, or the
    owner's Remastered switch for it is off: XR, no protection)."""
    if not getattr(gs, _ATTEMPT_RULE[kind], True):
        return None
    return shadowfield_need(target)


def p_shadowfield(need: Optional[int]) -> float:
    """Chance a shadowfield save on `need`+ succeeds (0 without one)."""
    return 0.0 if need is None else (7 - need) / 6.0


def shadowfield_attempt_saved(gs, dice, target, kind: str, what: str, origin=None) -> bool:
    """One shadowfield save against a ram or boarding attempt (Remastered,
    owner ruling): True if the attempt fails to find its target."""
    need = shadowfield_need_vs(gs, target, kind)
    if need is None:
        return False
    roll = dice.roll_d6(1, f"{target.name} shadowfield vs {what} ({need}+)")[0]
    if roll >= need:
        gs.add_log(f"  {target.name} shadowfield: the {what} fails to find its target")
        shadowfield_blasts(gs, target, 1, origin)
        return True
    return False


def shadowfield_saves(dice, target, hits: int, what: str = "hits", gs=None,
                      origin=None, need: Optional[int] = -1) -> int:
    """Roll the shadowfield save for each hit; returns the number saved. With
    the game state, each save places a blast marker in contact (Remastered,
    shadowfield_blasts). `need`: a save value already worked out (None: no
    save); by default the ship's own (shadowfield_need)."""
    if need == -1:
        need = shadowfield_need(target)
    if need is None or hits <= 0:
        return 0
    rolls = dice.roll_d6(hits, f"{target.name} shadowfield vs {what} ({need}+)")
    saved = sum(1 for r in rolls if r >= need)
    shadowfield_blasts(gs, target, saved, origin)
    return saved


def flickerfield_penalty(marker) -> int:
    """Enemy turrets add +2 to their hit roll against Dark Eldar torpedoes and
    attack craft (not mines)."""
    rules = getattr(marker, "special_rules", None) or []
    if "dark_eldar" not in rules:
        return 0
    if "mine" in (getattr(marker, "ordnance_type", "") or ""):
        return 0
    return 2


def resolve_impaler(marker, target, braced: bool, dice, gs) -> dict:
    """An Impaler assault module contacting an enemy ship (Xenos p.5): a D6; 1
    no effect; otherwise two hit-and-run raids or one critical hit (the
    attacker's choice: judgement, a crit against a capital ship, raids against
    an escort), and one point of damage first if the D6 equals or beats the
    target's Armour. A braced target saves 4+ against each effect; shadowfields
    save against it as an ordnance raid. Haemonculi make the crit a Fire."""
    from .combat import apply_damage, roll_critical_hit, add_fire_crits
    from .hit_and_run import resolve_raids
    out = {"raid_rolls": [], "failures": 0, "repelled": 0, "crits_applied": [],
           "damage": 0, "impaler_roll": 0}
    if shadowfield_saves(dice, target, 1, "the Impaler", gs, (marker.x, marker.y)):
        gs.add_log(f"  {target.name} shadowfield: the Impaler misses")
        out["shadowfield_saved"] = 1
        return out
    roll = dice.roll_d6(1, f"Impaler vs {target.name} (1 no effect)")[0]
    out["impaler_roll"] = roll
    if roll == 1:
        gs.add_log("  The Impaler fails to connect")
        out["failures"] = 1
        return out

    def _saved(what):
        if not braced:
            return False
        if dice.roll_d6(1, f"{target.name} Brace vs Impaler {what} (4+)")[0] >= 4:
            out["repelled"] += 1
            return True
        return False

    armour = target.armor_vs(marker.x, marker.y)
    if roll >= armour and not _saved("damage"):
        gs.add_log(f"  The Impaler's bladed prow carves {target.name}: 1 damage")
        apply_damage(target, 1, dice, gs, ignores_shields=True, attacker_key=marker.id)
        out["damage"] += 1
    target = gs.get_ship_by_id(target.id) or target
    if target.hits_remaining <= 0:
        return out
    # Slave-taking (owner ruling): only once the module has connected (a 1
    # fails, slaves too) and after the bladed prow's damage; D6 x 5 VP
    # instead of the raids or the critical hit
    if impaler_slaves(gs, marker, target, braced, dice):
        out["slaves"] = 1
        return out
    choice = choose_impaler_effect(gs, marker, target)
    out["choice"] = choice
    gs.add_log(f"  The Impaler makes {'two hit-and-run raids' if choice == 'raids' else 'a critical hit'}"
               f" on {target.name}")
    if choice == "raids":
        from .hit_and_run import ASSAULT_BOAT_RAID
        res = resolve_raids(2, target, braced, dice, gs, source_name="Impaler",
                            attacker_rules=list(marker.special_rules or []) + [ASSAULT_BOAT_RAID])
        for k in ("raid_rolls", "crits_applied"):
            out[k] += res.get(k, [])
        for k in ("failures", "repelled", "damage"):
            out[k] += res.get(k, 0)
        return out
    if _saved("critical hit"):
        return out
    from .hit_and_run import uses_crit_table
    if not uses_crit_table(target):
        # a ship off the critical hits table takes 1 damage instead (s.33)
        gs.add_log(f"  The Impaler's critical hit on {target.name}: 1 damage instead")
        apply_damage(target, 1, dice, gs, ignores_shields=True, attacker_key=marker.id,
                     no_crits=True)
        out["damage"] += 1
        return out
    if "haemonculi" in (marker.special_rules or []):
        gs.add_log(f"  Haemonculi: the Impaler's critical hit on {target.name} is a Fire")
        add_fire_crits(target, 1, gs)
        out["crits_applied"].append({"crit_type": "fire"})
    else:
        before = len(target.critical_damage)
        rr = ((lambda r, c: frenzy_crit_reroll(target, r, c))
              if pain_frenzy_applies(marker.special_rules, target) else None)
        roll_critical_hit(target, dice, gs, reroll_fn=rr)
        fresh = gs.get_ship_by_id(target.id) or target
        out["crits_applied"] += fresh.critical_damage[before:]
    return out


def greed_binds(gs, ship) -> bool:
    """Insatiable Greed (Xenos p.4) would make this ship's disengaging count as
    destroyed: a non-crippled Dark Eldar ship whose fleet hasn't scored 25% of
    its own value in VP. Cached on the game per turn and losses (the VP sum is
    not cheap)."""
    if not is_dark_eldar(ship) or ship.damage_crippled:
        return False
    ships = gs.get_ships()
    key = (gs.turn_number, ship.player,
           sum(1 for s in ships if s.is_destroyed or s.is_disengaged or s.damage_crippled))
    cache = gs.__dict__.setdefault("_greed_cache", {})
    if key not in cache:
        from .victory_points import calculate_victory_points
        scored = calculate_victory_points(gs)[ship.player]["total"]
        value = sum(s.points_value for s in ships if s.player == ship.player)
        cache[key] = scored * 4 < value
    return cache[key]


# ── Slave-taking (Xenos p.4) ────────────────────────────────────────────────

def _add_slave_vp(gs, player: int, vp: int, why: str) -> None:
    sv = dict(getattr(gs, "slave_vp", None) or {})
    sv[str(player)] = int(sv.get(str(player), 0)) + vp
    gs.slave_vp = sv
    gs.add_log(f"  Slave-taking: +{vp} VP to Player {player} ({why})")


def wants_slaves(gs, player: int, target, what: str, value_now: float, slaves: float) -> bool:
    """Take slaves instead of resolving the attack? A human player is asked
    (`GameState.slave_hook`); otherwise (the AI, "Auto") by expected VP:
    slaves when they are worth more than the attack (judgement)."""
    best = slaves > value_now
    hook = getattr(gs, "slave_hook", None)
    if hook is not None:
        answer = hook(player, target, what, best)
        if answer is not None:
            return bool(answer)
    return best


def take_slaves(gs, attacker_rules, target, braced: bool, dice, vp: int) -> bool:
    """A Dark Eldar hit-and-run raid may forgo its result for +5 VP. A braced
    target still saves (4+): then no VP. True if slaves were taken (the raid
    isn't rolled)."""
    if "dark_eldar" not in (attacker_rules or []):
        return False
    player = 3 - target.player
    from .waves import raid_squadron_value
    from . import recorder

    def choose():
        try:
            value = raid_squadron_value(target, gs, player, list(attacker_rules))
        except Exception:                 # a value we can't price: roll the raid
            value = vp + 1
        return bool(wants_slaves(gs, player, target, "raid", value, vp))
    # one recorded decision (To do 21): a replay doesn't price the raid again
    if not recorder.decide(gs, player, "slaves", choose, _always=True, ship=target.id):
        return False
    if braced and dice.roll_d6(1, f"{target.name} Brace vs slave-taking (4+)")[0] >= 4:
        gs.add_log(f"  {target.name} braces: the slave-takers come away empty-handed")
        return True
    _add_slave_vp(gs, player, vp, f"raid on {target.name}")
    return True


def raid_value(rules, target, gs, owner: int, end_phases: int = None) -> float:
    """Expected VP of ONE hit-and-run raid by a ship (or its ordnance) with
    these rules, as `hit_and_run.resolve_raids` plays it: a D6 with the crews'
    modifiers; Pain Frenzy's re-roll against a crippled target (Wych Cult:
    every capital ship) when the result is worth less than a fresh roll;
    Incubi (Xenos p.5): 2D6 and the better result, or against a crippled
    target both results (replacing the re-roll)."""
    from .hit_and_run import raid_result_value, _raid_roll_modifier
    rules = list(rules or [])
    mod = _raid_roll_modifier(rules, target)
    v = [raid_result_value(r + mod, target, gs, owner, end_phases) for r in range(1, 7)]
    mean = sum(v) / 6.0
    frenzy = pain_frenzy_applies(rules, target)
    if "incubi" in rules:
        if frenzy:
            return 2 * mean
        return sum(max(a, b) for a in v for b in v) / 36.0
    if frenzy:
        return sum(max(x, mean) for x in v) / 6.0
    return mean


def impaler_effect_values(rules, target, gs, owner: int, end_phases: int = None) -> dict:
    """Expected VP of an Impaler's two options once its D6 has connected
    (Xenos p.5): "raids", two hit-and-run raids (a D6 each with the crew's
    modifiers, Pain Frenzy's re-roll and Incubi's 2D6 by `raid_value`);
    "crit", one critical hit (2D6 on the target's table, a Fire with
    Haemonculi; 1 damage against a ship off the table), Pain Frenzy's re-roll
    counted. A braced target saves
    on 4+ against each effect, which scales both alike."""
    from .hit_and_run import (raid_result_value, _raid_roll_modifier, critical_hit_value,
                              crit_type_value, uses_crit_table)
    rules = list(rules or [])
    mod = _raid_roll_modifier(rules, target)
    frenzy = pain_frenzy_applies(rules, target)
    raid = [raid_result_value(r + mod, target, gs, owner, end_phases) for r in range(1, 7)]
    from .hit_and_run import ASSAULT_BOAT_RAID
    one = raid_value(rules + [ASSAULT_BOAT_RAID], target, gs, owner, end_phases)
    if not uses_crit_table(target):
        # a ship off the crit table takes 1 damage a successful raid: the two
        # raids together, as it can only be destroyed once
        from .ai_hazards import escort_hits_vp
        p = sum(1 for v in raid if v > 0) / 6.0
        if frenzy or "incubi" in rules:
            p = 1 - (1 - p) ** 2
        rem = max(1, target.hits_remaining)
        raids = sum(q * escort_hits_vp(target, gs, min(k, rem))
                    for k, q in ((1, 2 * p * (1 - p)), (2, p * p)))
    if "haemonculi" in rules and uses_crit_table(target):
        crit = crit_type_value("fire", target, gs, owner, end_phases)
    else:
        crit = critical_hit_value(target, gs, owner, end_phases, reroll=frenzy)
    if not uses_crit_table(target):
        return {"raids": raids, "crit": crit}
    return {"raids": 2 * one, "crit": crit}


def choose_impaler_effect(gs, marker, target) -> str:
    """The Impaler's choice, recorded (To do 21: a replay reads it back)."""
    from . import recorder
    return recorder.decide(gs, marker.owner_player, "impaler_effect",
                           lambda: _choose_impaler_effect(gs, marker, target),
                           _always=True, ship=target.id)


def _choose_impaler_effect(gs, marker, target) -> str:
    """"raids" or "crit", the attacker's choice: a human owner is asked
    (`GameState.impaler_hook`, with "Auto"); the AI and "Auto" take the one
    worth more expected VP (impaler_effect_values)."""
    owner = marker.owner_player
    vals = impaler_effect_values(marker.special_rules, target, gs, owner)
    best = "crit" if vals["crit"] > vals["raids"] else "raids"
    hook = getattr(gs, "impaler_hook", None)
    if hook is not None:
        answer = hook(owner, target, vals, best)
        if answer in ("raids", "crit"):
            return answer
    return best


def impaler_slaves(gs, marker, target, braced: bool, dice) -> bool:
    """An Impaler may score D6 x 5 VP instead of its raids / crit (a single
    attack for a braced target's save). True if taken."""
    player = marker.owner_player
    from . import recorder

    def choose():
        vals = impaler_effect_values(marker.special_rules, target, gs, player)
        value = max(vals["raids"], vals["crit"])      # what the slaves replace
        return bool(wants_slaves(gs, player, target, "Impaler", value, 17.5))
    if not recorder.decide(gs, player, "impaler_slaves", choose, _always=True, ship=target.id):
        return False
    if braced and dice.roll_d6(1, f"{target.name} Brace vs slave-taking (4+)")[0] >= 4:
        gs.add_log(f"  {target.name} braces: the Impaler's slavers come away empty-handed")
        return True
    roll = dice.roll_d6(1, "Impaler slave-taking (D6 x 5 VP)")[0]
    _add_slave_vp(gs, player, roll * 5, f"Impaler on {target.name}")
    return True


def boarding_slave_vp(gs, attackers, target, summary) -> None:
    """In a boarding action involving a Dark Eldar vessel, its player scores
    +5 VP a hit inflicted on the opposition, +100 for a Bridge Smashed on it."""
    win = summary.get("winner")
    if win not in ("attacker", "defender") or not attackers:
        return
    side = attackers if win == "attacker" else [target]
    if not any(is_dark_eldar(s) for s in side):
        return
    crits = summary.get("defender_crits" if win == "attacker" else "attacker_crits") or []
    vp = 5 * int(summary.get("damage") or 0)
    if any((c or {}).get("crit_type") == "bridge_smashed" for c in crits):
        vp += 100
    if vp:
        _add_slave_vp(gs, side[0].player, vp, "boarding action")


def remove_spent_impalers(gs, player: int, keep=None) -> int:
    """Impalers left on the table at the start of the owning player's turn are
    removed for lack of fuel (Xenos p.5). Called at the start of the player's
    movement phase (IGOUGO, `TurnController.begin_phase`) and of each round
    (alternate activation, `AATurn._start_round`, with `keep` sparing those that
    haven't made their two moves yet). Returns how many went."""
    gone = [o for o in gs.ordnance if o.get("owner_player") == player
            and "impaler" in (o.get("special_rules") or [])
            and not (keep and keep(o))]
    if gone:
        ids = {o["id"] for o in gone}
        gs.ordnance = [o for o in gs.ordnance if o["id"] not in ids]
        gs.add_log(f"{len(gone)} Impaler(s) removed: out of fuel")
    return len(gone)


# ── Pain Frenzy re-rolls (Xenos p.4) ────────────────────────────────────────

def pain_frenzy_applies(attacker_rules, target) -> bool:
    """Against crippled enemy vessels Dark Eldar may re-roll a hit-and-run raid,
    a boarding critical hit or an Impaler critical hit (the second result
    stands). A Wych Cult counts every enemy capital ship as crippled for it."""
    rules = attacker_rules or []
    if "dark_eldar" not in rules or target is None:
        return False
    if target.damage_crippled:
        return True
    return "wych_cult" in rules and target.ship_type != "escort"


def frenzy_raid_reroll(gs, owner: int, roll: int, effective: int, target) -> bool:
    """Re-roll this raid (or boarding crit, rolled the same way on the D6
    table)? A human owner is asked (`GameState.raid_reroll_hook`, the Wings of
    Fury prompt); otherwise by expected value (`hit_and_run.best_raid_reroll`)."""
    from . import recorder

    def choose():
        hook = getattr(gs, "raid_reroll_hook", None)
        answer = hook(owner, roll, effective, target) if hook else None
        if answer is None:
            from .hit_and_run import best_raid_reroll
            return bool(best_raid_reroll(roll, effective, target, gs, owner))
        return bool(answer)
    return recorder.decide(gs, owner, "raid_reroll", choose, _always=True, ship=target.id)


def frenzy_crit_reroll(target, crit_2d6: int, crit_data) -> bool:
    """Re-roll an Impaler's 2D6 critical hit? (judgement, also "Auto"): when its
    extra damage is below the average of a fresh roll on the target's table."""
    from .tables import crit_table_for
    table = crit_table_for(target)
    dist = {t: 0 for t in range(2, 13)}
    for a in range(1, 7):
        for b in range(1, 7):
            dist[a + b] += 1

    def extra(row):
        x = (row or {}).get("extra_damage", 0)
        return {"D3": 2.0, "D6": 3.5}.get(x, x) if isinstance(x, str) else float(x or 0)
    avg = sum(n * extra(table.get(t)) for t, n in dist.items()) / 36.0
    return extra(crit_data) < avg


def superstructure_strain(gs, dice, ship_id: str, commands) -> int:
    """Dark Eldar Superstructure Damaged (Appendix 3, crit 7): until repaired,
    a D6 each time the ship turns in its movement phase, 1-2 one point of
    damage. Called after every move (`actions.apply_move`). Returns damage."""
    ship = gs.get_ship_by_id(ship_id)
    # The Eldar table's Superstructure Damaged (XR, update 62) is the same test
    # ("other than a solar jibe": the engine has no solar jibes)
    if ship is None or ship.is_destroyed or not any(
            c.get("crit_type") in ("de_superstructure", "eldar_superstructure")
            for c in ship.critical_damage):
        return 0
    turns = sum(1 for c in commands or []
                if getattr(c, "action", "") in ("turn_left", "turn_right")
                and abs(getattr(c, "value", 0) or 0) > 1e-9)
    hits = 0
    for _ in range(turns):
        if dice.roll_d6(1, f"{ship.name} superstructure strain on turning (1-2: 1 damage)")[0] <= 2:
            hits += 1
    if hits:
        from .combat import apply_damage
        gs.add_log(f"{ship.name}: superstructure damaged, {hits} damage from turning")
        apply_damage(gs.get_ship_by_id(ship_id), hits, dice, gs, ignores_shields=True,
                     rolled_to_hit=False)
        from .actions import resolve_kill
        resolve_kill(gs, dice, ship_id)
    return hits


MIMIC_RANGE = 30.0     # cm


def _first_game_turn(gs) -> bool:
    """Up to the end of the first game turn: both players' first turns in
    IGOUGO (turn_number counts player turns), the first round in AA."""
    last = 1 if getattr(gs, "turn_system", "igougo") == "aa" else 2
    return gs.turn_number <= last


def mimic_blind(gs, player: int) -> bool:
    """Necron and Tyranid fleets can't be fooled by mimic engines (Xenos p.4)."""
    return any(("necron" in (s.special_rules or []) or "tyranid" in (s.special_rules or []))
               for s in gs.get_ships() if s.player == player)


def mimic_hidden(gs, target, by_player: int) -> bool:
    """The Mimic Engine (Xenos p.4): until the end of the first game turn a Dark
    Eldar ship more than 30cm from every enemy vessel can't be targeted by
    enemy shooting (torpedo launches included) unless it has revealed itself
    (fired, used its turrets, launched ordnance or attacked in any way)."""
    rules = getattr(target, "special_rules", None) or []
    if gs is None or "dark_eldar" not in rules or "mimic_revealed" in rules:
        return False
    if not _first_game_turn(gs) or mimic_blind(gs, by_player):
        return False
    return all(target.distance_to(e) > MIMIC_RANGE for e in gs.get_ships()
               if e.player == by_player and not e.is_destroyed and not e.is_disengaged)


def mimic_launch_blocked(gs, launcher, heading: float, reach: float = 240.0) -> Optional[str]:
    """The Mimic Engine (Xenos p.4) bars launching torpedoes at a hidden ship
    "unless the path of the marker would first contact a different enemy
    target within 30cm": the name of the hidden ship a torpedo launched from
    `launcher` along `heading` would reach, unless the first enemy ship on the
    path is one that may be targeted. Owner ruling (2026-12-02, C1): the 30cm
    is the hidden rule's own ("more than 30cm from every enemy vessel"), so a
    Dark Eldar ship within 30cm of an enemy is a target, and a launch at it
    may go on to hit a hidden ship behind it; a revealed ship counts too.
    Else None. The path is the straight line from the launcher (torpedoes fly
    straight, s.15) out to `reach`."""
    import math
    from .geometry import torpedo_first_contact
    if gs is None:
        return None
    x1 = launcher.x + reach * math.cos(math.radians(heading))
    y1 = launcher.y + reach * math.sin(math.radians(heading))
    contacts = []
    for e in gs.get_ships():
        if e.player == launcher.player or e.is_destroyed or e.is_disengaged:
            continue
        hit = torpedo_first_contact(e.x, e.y, e.base_radius, launcher.x, launcher.y,
                                    x1, y1, heading, step=0.5)
        if hit is not None:
            contacts.append((math.hypot(hit[0] - launcher.x, hit[1] - launcher.y), e))
    if not contacts:
        return None
    contacts.sort(key=lambda c: c[0])
    hidden = [e for _d, e in contacts if mimic_hidden(gs, e, launcher.player)]
    if not hidden:
        return None
    if contacts[0][1] is not hidden[0]:
        return None                     # a targetable enemy is met first
    return hidden[0].name


def mimic_reveal(gs, ship_id: str) -> None:
    """A mimicking ship that attacks in any way, uses its turrets or launches
    ordnance is revealed for good."""
    if gs is None:
        return
    s = gs.get_ship_by_id(ship_id)
    if s is None or "dark_eldar" not in (s.special_rules or []) \
            or "mimic_revealed" in s.special_rules:
        return
    s.special_rules = list(s.special_rules) + ["mimic_revealed"]
    gs.update_ship(s)
    gs.add_log(f"{s.name}'s mimic engine is revealed")


# ── The Mimic Engine's free move (Xenos p.4) ─────────────────────────────────

FREE_MOVE_CM = 15.0


def mimic_free_movers(gs) -> list:
    """[[ship ids]] of the ships that may make the free move "after
    deployment, but before either player has taken their first turn": every
    Dark Eldar ship (all carry a mimic engine) on the table, a squadron as one
    group (reading: it moves together, keeping its formation); none against
    Necron or Tyranid fleets ("before deployment or otherwise")."""
    groups, seen = [], {}
    for s in gs.get_ships():
        if "dark_eldar" not in (s.special_rules or []) or s.is_destroyed or s.is_disengaged \
                or s.status == "reserve" or mimic_blind(gs, 3 - s.player):
            continue
        key = s.squadron_id or s.id
        if key not in seen:
            seen[key] = len(groups)
            groups.append([])
        groups[seen[key]].append(s.id)
    return groups


def free_move_options(gs, ship_ids) -> list:
    """[(label, [[action, value], ...])]: stay, or turn 0 / 45 / 90 degrees
    either way (the ship's turn angle at most) and move 5, 10 or 15cm, each
    valid for every ship of the group (movement.validate_movement: a basic
    move, no special orders)."""
    from .movement import validate_movement, MoveCommand
    ships = [gs.get_ship_by_id(i) for i in ship_ids]
    ships = [s for s in ships if s is not None]
    out = [("Stay", [])]
    if not ships:
        return out
    ta = min(s.turn_angle or 0 for s in ships)
    for turn in (0, 45, -45, 90, -90):
        if abs(turn) > ta:
            continue
        for dist in (5.0, 10.0, 15.0):
            cmds = ([["turn_left", float(turn)]] if turn > 0 else
                    [["turn_right", float(-turn)]] if turn < 0 else []) + [["forward", dist]]
            mc = [MoveCommand(a, v) for a, v in cmds]
            if all(not validate_movement(s, mc, "none", table_width=gs.table_width,
                                         table_height=gs.table_height).errors for s in ships):
                side = "left" if turn > 0 else "right"
                out.append((f"Turn {abs(turn)} {side}, {dist:g}cm" if turn
                            else f"Straight {dist:g}cm", cmds))
    return out


def do_free_move(gs, dice, ship_ids, cmds) -> None:
    """Make the free move (each ship of the group the same commands), then
    clear the movement it counted: the first turn hasn't begun."""
    from .movement import validate_movement, MoveCommand
    from . import actions
    if not cmds:
        return
    mc = [MoveCommand(a, v) for a, v in cmds]
    for sid in ship_ids:
        ship = gs.get_ship_by_id(sid)
        if ship is None:
            continue
        res = validate_movement(ship, mc, "none", table_width=gs.table_width,
                                table_height=gs.table_height)
        if res.errors:
            continue
        actions.apply_move(gs, dice, ship, res, mc, False)
        ship = gs.get_ship_by_id(sid)
        if ship is None:
            continue
        ship.distance_moved_this_turn = 0.0
        ship.turns_used_this_turn = 0
        ship.net_rotation_this_turn = 0.0
        ship.distance_since_last_turn = 0.0
        ship.crossed_blast_this_turn = False
        ship.moved_this_turn = False
        gs.update_ship(ship)
    gs.add_log(f"[Mimic Engine] {', '.join(gs.get_ship_by_id(i).name for i in ship_ids if gs.get_ship_by_id(i))}"
               f": free move ({', '.join(f'{a} {v:g}' for a, v in cmds)})")


def run_free_moves(gs, dice, choose) -> None:
    """Every group's free move: choose(player, ship ids, options) -> the
    commands (an option's second item)."""
    for ids in mimic_free_movers(gs):
        player = gs.get_ship_by_id(ids[0]).player
        opts = free_move_options(gs, ids)
        cmds = choose(player, ids, opts)
        do_free_move(gs, dice, ids, cmds or [])


# ── The Tormentor Spire (Xenos pp.11-12) ──────────────────────────────────────

TORMENTOR_DRIFT_CM = 5.0


def spectral_or_polarized(ship) -> bool:
    """Never harmed by blast markers or gas clouds touched: Dark Eldar Spectral
    Plating (Xenos p.5), or the Tormentor's Polarization Field, which replaces
    it (lost while its crit 8 is unrepaired)."""
    rules = getattr(ship, "special_rules", None) or []
    if "polarization_field" in rules:
        return polarization_field(ship)
    return "dark_eldar" in rules


def polarization_field(ship) -> bool:
    """The Tormentor's Polarization Field (Xenos p.11): no hit for touching
    blast markers, no effect from solar flares; off while its crit 8
    (Polarization Field Offline) is unrepaired."""
    return ("polarization_field" in (getattr(ship, "special_rules", None) or [])
            and not any(c.get("crit_type") == "polarization_offline"
                        for c in (getattr(ship, "critical_damage", None) or [])))


def tormentor_turn_start(gs, dice, player: int) -> None:
    """At the start of each of its owner's turns, each Tormentor with
    Superstructure Damaged rolls a D6: on a 1 it suffers 1 point of damage;
    with Polarization Field Offline it "drifts 5cm toward the nearest
    celestial phenomena" (reading: each of its turns, towards the nearest
    phenomenon's centre; none on the table, no drift)."""
    import math
    if dice is None:
        from .dice import DiceRoller
        dice = DiceRoller(mode="auto")
    for s in gs.get_ships():
        if s.player != player or "tormentor_crits" not in (s.special_rules or []) \
                or s.is_destroyed or s.is_disengaged:
            continue
        crits = {c.get("crit_type") for c in s.critical_damage}
        if "tormentor_superstructure" in crits:
            if dice.roll_d6(1, f"{s.name} superstructure damaged (1: 1 damage)")[0] == 1:
                from .combat import apply_damage
                from .actions import resolve_kill
                gs.add_log(f"{s.name}: superstructure damaged, 1 damage")
                apply_damage(gs.get_ship_by_id(s.id), 1, dice, gs, ignores_shields=True,
                             rolled_to_hit=False)
                resolve_kill(gs, dice, s.id)
        if "polarization_offline" in crits:
            ship = gs.get_ship_by_id(s.id)
            if ship is None or ship.is_destroyed:
                continue
            ph = [p for p in gs.get_phenomena()]
            if not ph:
                continue
            near = min(ph, key=lambda p: (math.hypot(p.x - ship.x, p.y - ship.y), p.id))
            d = math.hypot(near.x - ship.x, near.y - ship.y)
            if d <= 1e-6:
                continue
            step = min(TORMENTOR_DRIFT_CM, d)
            ship.x += step * (near.x - ship.x) / d
            ship.y += step * (near.y - ship.y) / d
            gs.update_ship(ship)
            gs.add_log(f"{ship.name}: polarization field offline, drifts {step:g}cm "
                       f"towards {near.phenomenon_type}")


# ── Docking with a Tormentor (Xenos p.12) ─────────────────────────────────────
# "Dark Eldar ships can dock (or undock) with a Tormentor Spire in base contact
# by passing a leadership test. Ships that are docked cannot attack or launch
# ordnance, though shadowfields continue to work normally, and they can attempt
# special orders if desired. Vessels that remain docked with the station for
# one full turn gain +2D6 to repair critical damage in the end phase, and are
# considered to have reloaded ordnance for free. The station may also apply its
# repair bonus to itself if there are no ships docked with it at any point
# during its turn."
# Readings: the tests are taken at the start of the owner's turn, before
# moving (a docked ship stays where it is; one undocked moves normally); a ship
# docked at the start of its turn and still docked in its end phase has
# remained docked for one full turn.

DOCK_RULE = "tdock:"          # tdock:<station id>
DOCK_REPAIR_DICE = 2


def is_tormentor(ship) -> bool:
    return "tormentor_crits" in (getattr(ship, "special_rules", None) or [])


def docked_to(ship) -> Optional[str]:
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith(DOCK_RULE):
            return r[len(DOCK_RULE):]
    return None


def stations_in_contact(gs, ship) -> list:
    """Friendly Tormentors in base contact with `ship` (bases touching, the
    contact margin allowed)."""
    margin = getattr(gs, "contact_margin_cm", 0.5) or 0.5
    return [t for t in gs.get_ships()
            if is_tormentor(t) and t.player == ship.player and t.id != ship.id
            and not t.is_destroyed and not t.is_disengaged
            and ship.distance_to(t) <= ship.base_radius + t.base_radius + margin]


def _mark_station_used(gs, station_id: str) -> None:
    st = gs.get_ship_by_id(station_id)
    if st is None:
        return
    tag = f"tdock_used:{gs.turn_number}"
    if tag not in st.special_rules:
        st.special_rules = list(st.special_rules) + [tag]
        gs.update_ship(st)


def dock_step(gs, dice, player: int, hook=None) -> None:
    """The start of `player`'s turn: each docked ship may test to undock, each
    Dark Eldar ship touching a friendly Tormentor may test to dock.
    hook(ship, station, docking: bool) -> bool says whether to try (None: the
    AI's choice, `ai_dock_wanted`)."""
    from .movement import do_command_check
    if hook is None:
        hook = ai_dock_wanted
    for s in gs.get_ships():
        if s.player != player or "dark_eldar" not in (s.special_rules or []) or is_tormentor(s) \
                or s.is_destroyed or s.is_disengaged or s.status == "reserve":
            continue
        sid = docked_to(s)
        if sid is not None:
            station = gs.get_ship_by_id(sid)
            if station is None or station.is_destroyed:
                _set_docked(gs, s.id, None)
                continue
            _mark_station_used(gs, sid)                 # docked at the start of its turn
            if hook(gs, s, station, False):
                if do_command_check(s, "undock", dice, False, False, gs=gs)["passed"]:
                    _set_docked(gs, s.id, None)
                    gs.add_log(f"[Tormentor] {s.name} undocks from {station.name}")
                else:
                    gs.add_log(f"[Tormentor] {s.name} fails to undock")
            continue
        here = stations_in_contact(gs, s)
        if not here:
            continue
        station = here[0]
        if hook(gs, s, station, True):
            if do_command_check(s, "dock", dice, False, False, gs=gs)["passed"]:
                _set_docked(gs, s.id, station.id)
                _mark_station_used(gs, station.id)
                gs.add_log(f"[Tormentor] {s.name} docks with {station.name}")
            else:
                gs.add_log(f"[Tormentor] {s.name} fails to dock")


def _set_docked(gs, ship_id: str, station_id: Optional[str]) -> None:
    s = gs.get_ship_by_id(ship_id)
    if s is None:
        return
    rules = [r for r in s.special_rules if not r.startswith(DOCK_RULE)]
    if station_id:
        rules.append(DOCK_RULE + station_id)
    s.special_rules = rules
    gs.update_ship(s)


def dock_repair_dice(gs, ship) -> int:
    """Extra damage-control dice in the end phase: +2 for a ship docked all
    turn; +2 for a Tormentor no ship was docked with during its turn."""
    if docked_to(ship) is not None:
        return DOCK_REPAIR_DICE
    if is_tormentor(ship) and f"tdock_used:{gs.turn_number}" not in (ship.special_rules or []):
        return DOCK_REPAIR_DICE
    return 0


def dock_reloads(gs, player: int) -> None:
    """In the end phase: each docked ship of `player` has reloaded its ordnance."""
    from .ordnance import reload_ship_ordnance
    for s in gs.get_ships():
        if s.player == player and docked_to(s) is not None and not s.is_destroyed:
            lines = reload_ship_ordnance(s)
            gs.update_ship(s)
            for line in lines:
                gs.add_log(f"[Tormentor] {line}")


def ai_dock_wanted(gs, ship, station, docking: bool) -> bool:
    """The AI's choice (expected VP): dock (or stay docked) when the extra
    repairs and the free reload are worth more than the ship's next turn of
    attacks (`ai_hazards.ship_threat_vp`) it gives up. The repairs: the
    exact gain of two more damage-control dice on its repairable crits, each
    by `repair_value`; the reload: the ordnance it has spent, by
    `AIPlayer._reload_value`. Returns True to dock (docking) or to undock."""
    from .ai_hazards import ship_threat_vp
    gain = dock_gain(gs, ship)
    cost = ship_threat_vp(ship, gs)
    stay = gain > cost
    return stay if docking else not stay


def dock_gain(gs, ship) -> float:
    from .ai_hazards import repair_value, binomial_pmf
    crits = sorted((repair_value(ship, c, gs) for c in ship.critical_damage
                    if c.get("repairable", False)), reverse=True)
    need = 4 if ("mad_meks" in ship.special_rules or "necron" in ship.special_rules) else 6
    p = (7 - need) / 6.0
    base = max(0, ship.hits_remaining)

    def ev(n):
        return sum(q * sum(crits[:k]) for k, q in enumerate(binomial_pmf(n, p)))
    gain = ev(base + DOCK_REPAIR_DICE) - ev(base) if crits else 0.0
    if not ship.ordnance_loaded_torps or not ship.ordnance_loaded_craft:
        try:
            from .ai_player import AIPlayer
            gain += AIPlayer(ship.player, None, gs, None, "normal")._reload_value(ship)
        except Exception:                 # noqa: BLE001 (a value never stops play)
            pass
    return gain


# ── The Webway Portal (Xenos p.12) ───────────────────────────────────────────
# "Beginning on turn 2, after the Dark Eldar fleet moves, roll a D6. On a 5+,
# one reserve capital ship or escort squadron (owner's choice) appears along
# the table edge closest to the Tormentor Spire. These reserve ships cannot
# move in the same turn they arrive, and do not benefit from their mimic
# engines." Readings: game turns; the portal is the Tormentor's, so none
# arrive while no Tormentor of the player's is on the table.

WEBWAY_NEED = 5


def webway_units(gs, player: int) -> dict:
    """{unit key: [ships]} of `player`'s Webway reserves still waiting."""
    out: dict = {}
    for s in gs.get_ships():
        if s.player == player and s.status == "reserve" and "webway_reserve" in s.special_rules:
            out.setdefault(s.squadron_id or s.id, []).append(s)
    return out


def webway_arrivals(gs, dice, player: int, choose=None) -> Optional[str]:
    """After `player`'s movement (from game turn 2): a D6, on a 5+ one unit
    arrives at the table edge closest to a Tormentor. choose(player, options
    [(label, key)], best key) -> key picks it (None: the AI's, the dearest
    unit, reading). Returns the names that arrived, or None."""
    units = webway_units(gs, player)
    if not units:
        return None
    game_turn = gs.turn_number if getattr(gs, "turn_system", "igougo") == "aa" \
        else (gs.turn_number + 1) // 2
    if game_turn < 2:
        return None
    stations = [t for t in gs.get_ships() if t.player == player and is_tormentor(t)
                and not t.is_destroyed and not t.is_disengaged]
    if not stations:
        return None
    if dice is None:
        from .dice import DiceRoller
        dice = DiceRoller(mode="auto")
    r = dice.roll_d6(1, f"Webway Portal ({WEBWAY_NEED}+: a reserve unit arrives)")[0]
    if r < WEBWAY_NEED:
        gs.add_log(f"[Webway Portal] no reserves arrive (rolled {r})")
        return None
    keys = sorted(units, key=lambda k: (-sum(s.points_value or 0 for s in units[k]), k))
    best = keys[0]
    if choose is not None:
        opts = [(", ".join(s.name for s in units[k]) + f" ({sum(s.points_value or 0 for s in units[k])}pts)", k)
                for k in keys]
        pick = choose(player, opts, best)
        if pick in units:
            best = pick
    ships = units[best]
    st = stations[0]
    w, h = gs.table_width, gs.table_height
    edge = min((("left", st.x), ("right", w - st.x), ("bottom", st.y), ("top", h - st.y)),
               key=lambda t: t[1])[0]
    from .scenarios import place_arrival_at
    place_arrival_at(gs, ships, edge)
    for s0 in ships:
        s = gs.get_ship_by_id(s0.id)
        s.special_rules = [x for x in s.special_rules if x != "webway_reserve"] + [
            "mimic_revealed", "webway_arrived"]
        s.moved_this_turn = True
        gs.update_ship(s)
    names = ", ".join(s.name for s in ships)
    gs.add_log(f"[Webway Portal] {names} arrive from the {edge} edge (rolled {r})")
    return names


# ── Hidden Base (Xenos p.11) ─────────────────────────────────────────────────
# "Tormentor Spires cannot be used in any battlezone from the Flare Region to
# the Inner Biosphere." Battlezones (s.39): 1 Flare Region, 2 Mercurial Zone,
# 3 Inner Biosphere, 4 Primary Biosphere, 5 Outer Reaches, 6 Deep Space.

BATTLEZONE_NAMES = {1: "Flare Region", 2: "Mercurial Zone", 3: "Inner Biosphere",
                    4: "Primary Biosphere", 5: "Outer Reaches", 6: "Deep Space"}
# scenarios that fix the battlezone (14_scenarios.md); those that let the
# defender choose Primary or Inner Biosphere allow a Tormentor (Primary)
SCENARIO_BATTLEZONE = {"planet_strike": 4, "macharia": 4, "pelucidar": 5}


def battlezone_of(gs) -> int:
    """The game's battlezone: the random terrain's, else the scenario's; 0
    unknown (demo / blank / edited terrain)."""
    return int(getattr(gs, "battlezone", 0) or 0) or SCENARIO_BATTLEZONE.get(
        getattr(gs, "scenario_mode", ""), 0)


def hidden_base_errors(gs) -> list:
    """A Tormentor on the table in a battlezone from the Flare Region to the
    Inner Biosphere (warnings at the game's start)."""
    bz = battlezone_of(gs)
    if bz not in (1, 2, 3):
        return []
    return [f"Player {t.player}: {t.name} can't be used in the {BATTLEZONE_NAMES[bz]} "
            f"(Hidden Base: no Tormentor from the Flare Region to the Inner Biosphere)."
            for t in gs.get_ships() if is_tormentor(t) and t.status != "reserve"]
