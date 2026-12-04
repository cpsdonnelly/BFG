"""Chaos Space Hulk (Imperium p.44-45, 07_chaos.md) and Ork Space Hulk (Xenos
p.69-70, 11_orks.md). Pure logic; the engine calls these. Built: movement
(exactly 10cm straight, never slowed; a turn of up to 45 degrees only at the
end of the move and only every second movement phase, each turn needing a D6
above its thruster assembly crits), orders (no Burn Retros or Come to New
Heading; Ork All Ahead Full +2D6cm, Chaos All Ahead Full no extra speed),
never crippled, the Space Hulk Critical Hits Table (Appendix 3, p.224) and its
Catastrophic Damage (a plasma drive overload leaves an asteroid field, a warp
drive implosion a warp rift), its own gravity well (5cm from its base:
`optional_rules.hulk_well`, high orbit's rules there) and stationary orbits
round it (`set_orbits`, `_carry_orbiters`)."""
import math
from typing import Optional

HULKS = ("Chaos Space Hulk", "Ork Space Hulk")
RULE = "space_hulk"
THRUSTERS = "hulk_thrusters"          # crit_type, one record per hit (max 6)
TURNED = "hulk_turned:"               # special rule: turn number of its last turn


def is_hulk_ship(ship) -> bool:
    return RULE in (getattr(ship, "special_rules", None) or [])


def _last_turn(ship) -> Optional[int]:
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith(TURNED):
            return int(r[len(TURNED):])
    return None


def may_turn(gs, ship) -> bool:
    """Only every second movement phase: not in the movement phase straight
    after one it turned in (its own phases are every second player turn in
    IGOUGO, every round in alternate activation)."""
    last = _last_turn(ship)
    if last is None:
        return True
    step = 1 if getattr(gs, "turn_system", "igougo") == "aa" else 2
    return gs.turn_number - last > step


def note_turn(gs, ship) -> None:
    ship.special_rules = [r for r in ship.special_rules if not r.startswith(TURNED)] \
        + [f"{TURNED}{gs.turn_number}"]


def thruster_hits(ship) -> int:
    return min(6, sum(1 for c in (ship.critical_damage or []) if c.get("crit_type") == THRUSTERS))


def turn_test(gs, dice, ship) -> bool:
    """Target thruster assemblies: "Each time the hulk wishes to turn, it
    must roll higher on a D6 than the number of thruster assembly critical
    hits it has suffered". True if it may make the turn."""
    n = thruster_hits(ship)
    if n <= 0:
        return True
    r = dice.roll_d6(1, f"{ship.name} turns: D6 above {n} (thruster assembly hits)")[0]
    if r > n:
        return True
    gs.add_log(f"  {ship.name}'s thrusters fail: it keeps its heading")
    return False


def _facing(ship, weapon, origin) -> bool:
    """A weapon facing the attacker (its arcs hold the attacker's position);
    with no attacker position, any weapon."""
    if origin is None:
        return True
    arcs = weapon.get("arcs") or []
    if not arcs:
        return True
    return ship.get_target_arc(origin[0], origin[1]).value in arcs


def _reduce(weapon, n: int) -> int:
    """Reduce a weapon's firepower / strength by up to n, never below zero; a
    random value carries the penalty into its roll (`penalty`). How much was
    applied."""
    if weapon.get("strength_dice"):
        from .combat import dice_distribution, is_dice_value
        top = max(v for v, _ in dice_distribution(weapon["strength_dice"])) \
            if is_dice_value(weapon["strength_dice"]) else 0
        room = max(0, top - weapon.get("penalty", 0))
        got = min(n, room)
        weapon["penalty"] = weapon.get("penalty", 0) + got
        return got
    cur = int(weapon.get("strength", 0) or 0)
    got = min(n, cur)
    weapon["strength"] = cur - got
    return got


def weapon_cluster_options(ship, origin) -> list:
    """Target weapons clusters' choices: [(label, kind, weapon index)] for a
    gunnery weapon (a battery: lances aren't gunnery weapons, they are reduced
    only by high-energy systems' 5-6, owner 2026-12-03) or torpedo launcher
    facing the attacker, or any launch bay, that still has something to lose."""
    out = []
    for i, w in enumerate(ship.weapons):
        wt = w.get("weapon_type")
        if wt == "battery" and _facing(ship, w, origin) and _left(w) > 0:
            out.append((f"{w['name']} -2 firepower", "gun", i))
        elif wt == "torpedo" and _facing(ship, w, origin) and _left(w) > 0:
            out.append((f"{w['name']} -2 strength", "torp", i))
        elif wt == "launch_bay" and _left(w) > 0:
            out.append((f"{w['name']} -2 launch capacity", "bay", i))
    return out


def _left(w) -> int:
    if w.get("strength_dice"):
        from .combat import dice_distribution, is_dice_value
        if not is_dice_value(w["strength_dice"]):
            return 0
        return max(v for v, _ in dice_distribution(w["strength_dice"])) - w.get("penalty", 0)
    return int(w.get("strength", 0) or 0)


def roll_hulk_crit(target, dice, gs, origin=None, choose=None) -> str:
    """The Space Hulk Critical Hits Table (D6; a result that can't be applied
    is rolled again). `choose(options)` -> index: the attacker's pick for
    weapons clusters (default: the option the AI values most, `best_cluster`).
    Changes target in place; returns what happened."""
    for _ in range(20):
        r = dice.roll_d6(1, f"Space hulk critical on {target.name}")[0]
        if r <= 2:
            s = dice.roll_d6(1, f"{target.name}: high-energy systems (1-2 turrets, 3-4 "
                                f"shields, 5-6 lances)")[0]
            if s <= 2 and target.turrets > 0:
                target.turrets -= 1
                return "turrets -1"
            if 3 <= s <= 4 and target.shields_max > 0:
                target.shields_max -= 1
                return "shields -1"
            if s >= 5:
                lances = [w for w in target.weapons if w.get("weapon_type") == "lance"
                          and _left(w) > 0]
                if lances:
                    for w in lances:
                        _reduce(w, 1)
                    return "lances -1 firepower"
            continue
        if r <= 4:
            opts = weapon_cluster_options(target, origin)
            if not opts:
                continue
            best = best_cluster(target, opts, gs)
            k = choose(opts, best) if choose is not None else best
            k = best if k is None else k
            label, _kind, i = opts[max(0, min(len(opts) - 1, k))]
            _reduce(target.weapons[i], 2)
            return label
        if thruster_hits(target) < 6:
            target.critical_damage = list(target.critical_damage) + [
                {"crit_type": THRUSTERS, "name": "Thruster assemblies", "repairable": False}]
            return "thruster assemblies"
    return "no effect (nothing left to damage)"


def best_cluster(target, opts, gs) -> int:
    """The attacker's choice for weapons clusters: the option taking the most
    expected VP off what the hulk can do to the attacker's fleet next turn
    (its guns and bays, `ai_hazards.ship_threat_vp`, and its torpedoes,
    `torpedo_threat_vp`, as it is minus with that weapon reduced by 2)."""
    if gs is None:
        return 0
    from .ai_hazards import ship_threat_vp, torpedo_threat_vp
    import copy

    def threat(ship):
        return ship_threat_vp(ship, gs) + torpedo_threat_vp(ship, gs)
    base = threat(target)
    best_k, best_v = 0, None
    for k, (_label, _kind, i) in enumerate(opts):
        probe = copy.deepcopy(target)
        _reduce(probe.weapons[i], 2)
        v = base - threat(probe)
        if best_v is None or v > best_v + 1e-9:
            best_k, best_v = k, v
    return best_k


def hulk_catastrophe(gs, ship, result: str, dice) -> bool:
    """Its Catastrophic Damage: "a plasma drive overload tears it apart into an
    asteroid field D3x5cm by D3x5cm (no damage to nearby ships); a warp drive
    implosion replaces it with a warp rift (ships caught are affected
    immediately)". True if handled (the ship removed and the phenomenon
    placed). Reading: centred where it was; the rift's immediate effect on
    ships caught isn't applied yet."""
    from .models import Phenomenon
    if result == "plasma_drive_overload":
        w = dice.roll_d3(f"{ship.name} breaks up: asteroid field width (D3 x 5cm)") * 5
        h = dice.roll_d3(f"{ship.name} breaks up: asteroid field depth (D3 x 5cm)") * 5
        gs.add_phenomenon(Phenomenon(id=f"hulk_field_{ship.id}", phenomenon_type="asteroid_field",
                                     x=ship.x, y=ship.y, width=float(w), height=float(h)))
        gs.report(f"  {ship.name} is torn apart: an asteroid field {w}x{h}cm")
    elif result == "warp_drive_implosion":
        # a warp rift's size (core rules, Warp Rifts): D3x5cm wide, D3x10cm
        # long; reading: lying along the hulk's heading
        warp_rift_at(gs, dice, ship.x, ship.y, ship.heading or 0.0, f"hulk_rift_{ship.id}",
                     ship.name, exclude=ship.id)
    else:
        return False
    ship.status = "destroyed"
    ship.hits_remaining = 0
    gs.update_ship(ship)
    return True


def warp_rift_at(gs, dice, x: float, y: float, heading: float, pid: str, name: str,
                 exclude: str = "") -> None:
    """A warp rift sized as the core rules' (D3x5cm wide, D3x10cm long) along
    `heading`, centred at (x, y); every ship it touches is caught at once
    (`_rift_catches`)."""
    from .models import Phenomenon
    w = dice.roll_d3(f"{name} implodes: warp rift width (D3 x 5cm)") * 5
    ln = dice.roll_d3(f"{name} implodes: warp rift length (D3 x 10cm)") * 10
    gs.add_phenomenon(Phenomenon(id=pid, phenomenon_type="warp_rift", x=x, y=y,
                                 width=float(ln), height=float(w), rotation=heading))
    gs.report(f"  {name} implodes into a warp rift {w}x{ln}cm")
    _rift_catches(gs, pid, exclude, dice)


def _rift_catches(gs, rift_id: str, exclude: str, dice) -> None:
    """"Ships caught are affected immediately": each ship whose base the new
    rift touches takes the warp rift test (core rules: 3D6 against its Ld,
    passed it is repositioned 2D6x10cm away, failed it is lost in the warp;
    `terrain_effects.resolve_warp_rift_navigation`); a hulk caught disappears
    ("Hulks which drift into a rift disappear")."""
    from .terrain_effects import _ship_contacts_phenomenon, resolve_warp_rift_navigation
    rift = next((p for p in gs.get_phenomena() if p.id == rift_id), None)
    if rift is None:
        return
    for s in gs.get_ships():
        if s.id == exclude or s.is_destroyed or s.is_disengaged:
            continue
        if not _ship_contacts_phenomenon(s, rift):
            continue
        if s.status in ("drifting_hulk", "burning_hulk"):
            s.status = "destroyed"
            gs.update_ship(s)
            gs.report(f"  The hulk of {s.name} is swallowed by the rift")
            continue
        if s.status == "active":
            gs.report(f"  {s.name} is caught by the warp rift")
            resolve_warp_rift_navigation(s, dice, gs)


def movement_start(gs, player: int) -> None:
    """At the start of a player's movement phase: a hulk that turned in its
    last movement phase may not turn in this one (`hulk_turn_blocked`)."""
    for s in gs.get_ships():
        if s.player != player or not is_hulk_ship(s) or s.is_destroyed:
            continue
        blocked = not may_turn(gs, s)
        has = "hulk_turn_blocked" in s.special_rules
        if blocked != has:
            s.special_rules = ([r for r in s.special_rules if r != "hulk_turn_blocked"]
                               + (["hulk_turn_blocked"] if blocked else []))
            gs.update_ship(s)


ORBIT = "orbiting:"


def set_orbits(gs, player: int) -> None:
    """End of `player`'s movement phase: each of its ships that stayed put in a
    space hulk's gravity well takes a stationary orbit round it ("ships may
    take a stationary orbit and move with the hulk until they break orbit");
    one that moved has broken any orbit (`after_move`)."""
    from .optional_rules import hulk_well
    for s in gs.get_ships():
        if s.player != player or s.is_destroyed or s.is_disengaged or s.status != "active":
            continue
        if (s.distance_moved_this_turn or 0) > 1e-9:
            continue
        h = hulk_well(s)
        rules = [r for r in s.special_rules if not r.startswith(ORBIT)]
        if h is not None:
            rules.append(f"{ORBIT}{h.id}")
        if rules != s.special_rules:
            s.special_rules = rules
            gs.update_ship(s)
            if h is not None:
                gs.add_log(f"  {s.name} holds a stationary orbit round {h.name}")


def _carry_orbiters(gs, hulk, x0: float, y0: float, h0: float) -> None:
    """The hulk moved from (x0, y0) facing h0: the ships orbiting it move with
    it, keeping their place relative to it (turned with it; reading: their
    headings turn with it too)."""
    dh = ((hulk.heading or 0) - (h0 or 0)) % 360
    r = math.radians(dh)
    for s in gs.get_ships():
        if f"{ORBIT}{hulk.id}" not in (s.special_rules or []) or s.status != "active" \
                or s.is_disengaged:
            continue
        dx, dy = s.x - x0, s.y - y0
        s.x = hulk.x + dx * math.cos(r) - dy * math.sin(r)
        s.y = hulk.y + dx * math.sin(r) + dy * math.cos(r)
        s.heading = ((s.heading or 0) + dh) % 360
        gs.update_ship(s)
        gs.add_log(f"  {s.name} moves with {hulk.name} (in orbit)")


def after_move(gs, dice, ship_id: str, start_heading: float, start_xy=None) -> None:
    """After a move: a ship that moved breaks any orbit; a hulk takes the
    thruster test if it turned (back to its old heading on a failure),
    remembers the turn for the next phase and carries its orbiting ships."""
    s = gs.get_ship_by_id(ship_id)
    if s is None:
        return
    if not is_hulk_ship(s):
        if any(r.startswith(ORBIT) for r in s.special_rules) and start_xy is not None \
                and (abs(s.x - start_xy[0]) > 1e-6 or abs(s.y - start_xy[1]) > 1e-6):
            s.special_rules = [r for r in s.special_rules if not r.startswith(ORBIT)]
            gs.update_ship(s)
        return
    if start_xy is not None:
        x0, y0 = start_xy
    else:
        x0, y0 = s.x, s.y
    if abs(((s.heading or 0) - (start_heading or 0) + 180) % 360 - 180) >= 1e-6:
        if not turn_test(gs, dice, s):
            s.heading = start_heading
        else:
            note_turn(gs, s)
        gs.update_ship(s)
    _carry_orbiters(gs, s, x0, y0, start_heading)
