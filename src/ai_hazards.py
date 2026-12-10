"""AI hazard assessment: what a move risks, in expected victory points.

Owner guidance: the AI avoids asteroid fields, dust clouds, blast markers and
incoming torpedoes and mines, each with a threat level (one mine is more
dangerous than one torpedo salvo). Threats come from the rules, not invented
weights, so they compare with each other and with the damage a move lets the
ship deal:

- mines (s.17): 8D6 against Armour (4D6 if any turret scores 4+), ignoring shields; a mine moves exactly 10cm
  straight at the nearest enemy vessel in every ordnance phase;
- torpedoes (s.16): their strength in dice against Armour, ignoring shields,
  along their next move; turrets shoot some down first (4+ each);
- attack craft (s.18-24): bombers make D6 attacks less turrets, assault boats
  raids;
- asteroid fields: a failed Leadership test does D6 damage that shields stop
  (escorts re-roll); warp rifts: a failed 3D6 test loses the ship;
- dust clouds: -5cm, and 1/6 damage only to shieldless ships;
- blast markers: -5cm, a shield down for each touching at the end of the move,
  1/6 damage to a shieldless ship moving through.

Everything is pure logic (no Tk), so the expert AI's worker thread may use it.
"""
import math
import threading
from itertools import product
from .models import ship_copy as _dc_replace  # fast shallow ship copies for trial positions (To do 16)
from typing import Dict, List, Optional, Sequence, Tuple

from .models import OrdnanceMarker, Ship

Point = Tuple[float, float]


# ── Probabilities ────────────────────────────────────────────────────────────

def p_sum_at_most(n_dice: int, target: int) -> float:
    """P(sum of n D6 <= target)."""
    if target < n_dice:
        return 0.0
    if target >= 6 * n_dice:
        return 1.0
    hits = sum(1 for r in product(range(1, 7), repeat=n_dice) if sum(r) <= target)
    return hits / 6 ** n_dice


def p_sum_at_least(n_dice: int, target: int) -> float:
    """P(sum of n D6 >= target)."""
    return 1.0 - p_sum_at_most(n_dice, target - 1)


def binomial_pmf(n: int, p: float) -> List[float]:
    """P(H = k), k = 0..n, for n dice each hitting with chance p (exact)."""
    n = max(0, int(n))
    return [math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)]


def binomial_past_shields(n: int, p: float, shields: int) -> float:
    """E[max(0, H - shields)] for H ~ Binomial(n, p): the hits that get past
    the shields when n dice hit on p each (an explosion's lance shots)."""
    s = max(0, int(shields or 0))
    return sum(q * max(0, k - s) for k, q in enumerate(binomial_pmf(n, p)))


def d6_past_shields(shields: int) -> float:
    """E[max(0, D6 - shields)]: a D6 of hits, less the shields (asteroid fields)."""
    s = max(0, int(shields or 0))
    return sum(max(0, r - s) for r in range(1, 7)) / 6.0


def lance_p(w: dict) -> float:
    """A lance die's expected hits by its own rules, where the target isn't
    known (`combat.lance_die_hits`): 4+ (Ork zzapp gunz 5+), Eldar / Dark
    Eldar phantom lances and pulsars their own values. With a target,
    `combat.lance_expected` (saves, bio-plasma range, shield bypass)."""
    from .combat import lance_die_hits
    return lance_die_hits(w)


def _ns(attacker, target) -> float:
    """The Tormentor's Night Shields: +10cm on the range to it (combat.night_shield_extra)."""
    from .combat import night_shield_extra
    return night_shield_extra(attacker, target)


def p_hit(armour: int) -> float:
    """One die against Armour N+ (a 6 always hits)."""
    return max(1, 7 - armour) / 6.0


# To do 30: battery hits from the real Gunnery table rather than a rule of
# thumb. BATTERY_HITS_PER_FP is the table's own average for a firepower point
# against Armour 5+ (firepower 2-12 at a capital ship closing, moving away and
# abeam, no shifts): where the target or its aspect isn't known (a ship's
# threat in general, the move score's firepower units). It replaces the old
# 0.35, which was about twice what the table gives.
BATTERY_HITS_PER_FP = 0.176

_GUNNERY_CACHE: Dict[tuple, float] = {}


def table_battery_hits(fp: int, column: int, shifts: int, armour: int) -> float:
    """Exact expected hits of `fp` firepower on the Gunnery table: the dice the
    column (after shifts) gives, each hitting on the Armour. Cached."""
    key = (fp, column, shifts, armour)
    v = _GUNNERY_CACHE.get(key)
    if v is None:
        from .tables import lookup_gunnery_dice
        v = lookup_gunnery_dice(fp, column, shifts) * p_hit(armour)
        _GUNNERY_CACHE[key] = v
    return v


def battery_dice(e: Ship, w: dict, t: Ship, fp: Optional[int] = None,
                 halve: bool = False) -> List[Tuple[int, float, float]]:
    """The Gunnery table's dice for ship `e`'s battery `w` at `t` (as
    `battery_hits` reads it): [(dice, chance each hits, probability)], one per
    outcome of a random firepower. `halve`: the firepower halved, rounding up
    (s.7: All Ahead Full, Burn Retros, Come to New Heading, Brace)."""
    from .combat import _battery_orientation, gunnery_target_type, get_column_shifts
    from .tables import get_gunnery_column, lookup_gunnery_dice
    if fp is None:
        from .combat import strength_outcomes
        outcomes = strength_outcomes(w)
    else:
        outcomes = [(fp, 1.0)]
    ttype = gunnery_target_type(t)
    column = get_gunnery_column(ttype, _battery_orientation(e, t, w, ttype))
    d = math.hypot(e.x - t.x, e.y - t.y)
    proxy = e
    est = max(1.0, d - (e.effective_speed or 0))
    if d > 1e-6 and est < d:
        k = est / d
        proxy = _dc_replace(e, x=t.x + (e.x - t.x) * k, y=t.y + (e.y - t.y) * k)
    shifts = get_column_shifts(proxy, t, [], [], [], w)
    need = w.get("hits_on") or t.armor_vs(e.x, e.y)
    crippled = fp is None and e.is_crippled
    out = []
    for v, q in outcomes:
        v = e.crippled_value(v) if crippled else v
        if halve:
            v = (v + 1) // 2
        out.append((lookup_gunnery_dice(v, column, shifts), p_hit(need), q))
    return out


def weapon_hit_pmf(e: Ship, w: dict, t: Ship, halve: bool = False) -> Dict[Tuple[int, int], float]:
    """Exact distribution of one battery / lance mount's hits on `t` next
    shooting phase: {(hits shields can stop, hits past shields): chance}.
    Batteries: the Gunnery table's dice (`battery_dice`), binomial. Lances by
    their own rules die by die (as `combat.resolve_lances`): 4+ (zzapp gunz
    5+), Dark Eldar phantom lances 1 on the need / 2 above, Eldar phantom 1
    to 5 / 2 on a 6, pulsars a hit and up to two follow-ups, particle whips'
    6s and bio-plasma (a 6 beyond 15cm) past the shields; then holofield and
    shadowfield saves, each hit kept binomially. Random strength over its
    outcomes; crippled at half (next turn's shot, `lance_strength(now=False)`)."""
    out: Dict[Tuple[int, int], float] = {}
    from .necrons import tesla_share_weapon
    w = tesla_share_weapon(e, w)            # Tesla Pylons: one arc's share at one target
    if w.get("weapon_type") == "battery":
        for n, ph, q in battery_dice(e, w, t, halve=halve):
            for k, pk in enumerate(binomial_pmf(n, ph)):
                if pk:
                    out[(k, 0)] = out.get((k, 0), 0.0) + q * pk
        return out
    from .combat import lance_strength, strength_outcomes
    outcomes = strength_outcomes(w)
    dist = e.distance_to(t)
    need = w.get("hits_on") or 4
    if w.get("bio_plasma") and dist > 15:
        need = 6
    if need > 6:
        return {(0, 0): 1.0}
    p = (7 - need) / 6.0
    # one die: {(regular, bypass): chance}
    if w.get("de_phantom"):
        die = {(0, 0): (need - 1) / 6.0, (1, 0): 1 / 6.0, (2, 0): (6 - need) / 6.0}
    elif w.get("phantom"):
        die = {(0, 0): (need - 1) / 6.0, (1, 0): (6 - need) / 6.0, (2, 0): 1 / 6.0}
    elif w.get("pulsar"):
        die = {(0, 0): 1 - p, (1, 0): p * (1 - p), (2, 0): p * p * (1 - p), (3, 0): p ** 3}
    elif w.get("bio_plasma"):
        die = {(0, 0): 1 - p, (0, 1): p}
    elif w.get("particle_whip") or w.get("shield_bypass_6"):
        die = {(0, 0): 1 - p, (1, 0): p - 1 / 6.0, (0, 1): 1 / 6.0}
    else:
        die = {(0, 0): 1 - p, (1, 0): p}
    keep = 1.0
    if "holofield" in (t.special_rules or []):
        from .eldar import p_holofield_save
        keep *= 1.0 - p_holofield_save(dist)
    from .dark_eldar import shadowfield_need
    sf = shadowfield_need(t)
    if sf is not None:
        keep *= 1.0 - (7 - sf) / 6.0
    holo_only_regular = "holofield" in (t.special_rules or []) and not w.get("bio_plasma")
    for v, q in outcomes:
        n = lance_strength(e, t, w, v, now=False)
        if halve:
            n = (n + 1) // 2
        acc = {(0, 0): 1.0}
        for _ in range(max(0, n)):
            acc = _convolve2(acc, die)
        for (a, b), pa in acc.items():
            # saves: each hit kept with `keep` (the holofield doesn't save the
            # whip's bypassing 6s; the shadowfield saves everything)
            ka = keep
            kb = keep if not holo_only_regular else (1.0 - (7 - sf) / 6.0 if sf is not None else 1.0)
            for i, pi in enumerate(binomial_pmf(a, ka)):
                for jj, pj in enumerate(binomial_pmf(b, kb)):
                    key = (i, jj)
                    out[key] = out.get(key, 0.0) + q * pa * pi * pj
    return out


def _convolve2(a: Dict[Tuple[int, int], float], b: Dict[Tuple[int, int], float]):
    out: Dict[Tuple[int, int], float] = {}
    for (x1, y1), p1 in a.items():
        for (x2, y2), p2 in b.items():
            k = (x1 + x2, y1 + y2)
            out[k] = out.get(k, 0.0) + p1 * p2
    return out


def volley_hull_pmf(mounts, t: Ship, shields: int) -> List[float]:
    """P(k hull hits) on `t` from several mounts fired together, exact:
    [(shooter, weapon, weight)] each by `weapon_hit_pmf` (weight 1 when it
    bears, 0.75 when a turn would bring it in: a mixture with no hits),
    convolved; the shields take the first stoppable hits."""
    acc = {(0, 0): 1.0}
    for e, w, wt, halve in mounts:
        pmf = weapon_hit_pmf(e, w, t, halve=halve)
        if wt < 1.0:
            pmf = {k: v * wt for k, v in pmf.items()}
            pmf[(0, 0)] = pmf.get((0, 0), 0.0) + (1.0 - wt)
        acc = _convolve2(acc, pmf)
    n = max((a + b for a, b in acc), default=0)
    out = [0.0] * (n + 1)
    s = max(0, int(shields or 0))
    for (a, b), q in acc.items():
        out[max(0, a - s) + b] += q
    return out


def battery_hits(e: Ship, w: dict, t: Ship, fp: Optional[int] = None) -> float:
    """Expected hits of ship `e`'s battery `w` on `t` from where both stand,
    on the real Gunnery table (To do 30): the target's type and aspect, the
    shifts that don't depend on range (holofields, shadowfields, Eldar / Dark
    Eldar batteries, targeting matrices, low orbit...), the Armour facing `e`
    and a random firepower over its outcomes. The range (owner: estimate it,
    don't leave it out): the shot comes after the firer's move, and closer is
    never worse on the Gunnery table, so the firer is taken to close as far as
    its move allows (the reach `_mount_bears` gives it), and the range shifts
    (under 15cm, over 30cm, Fighting Sunward, Miasma...) are read there.
    Blast markers aren't counted (they change before the shot)."""
    from .combat import _battery_orientation, gunnery_target_type, get_column_shifts
    from .tables import get_gunnery_column
    if fp is None:
        from .combat import strength_outcomes
        outcomes = strength_outcomes(w)
    else:
        outcomes = [(fp, 1.0)]
    ttype = gunnery_target_type(t)
    column = get_gunnery_column(ttype, _battery_orientation(e, t, w, ttype))
    d = math.hypot(e.x - t.x, e.y - t.y)
    proxy = e
    est = max(1.0, d - (e.effective_speed or 0))       # the range after its move
    if d > 1e-6 and est < d:
        # the shifts read at that range, on the same bearing
        k = est / d
        proxy = _dc_replace(e, x=t.x + (e.x - t.x) * k, y=t.y + (e.y - t.y) * k)
    shifts = get_column_shifts(proxy, t, [], [], [], w)
    need = w.get("hits_on") or t.armor_vs(e.x, e.y)
    crippled = fp is None and e.is_crippled
    return sum(p * table_battery_hits(e.crippled_value(v) if crippled else v,
                                      column, shifts, need)
               for v, p in outcomes)


def torpedo_p_hit(armour: int, rules=None, otype: str = "torpedo_standard") -> float:
    """One torpedo against Armour N+, re-rolling a miss where the launcher's rules
    say so: Eldar torpedoes (MMS p.4) and Dark Eldar plasma torpedoes, which are
    standard torpedoes that must re-roll missed attacks (Xenos p.5; not leech or
    boarding torpedoes), as `ordnance.resolve_torpedo_attack` rolls them."""
    p = p_hit(armour)
    rules = rules or []
    if "eldar_mms" in rules or ("dark_eldar" in rules and otype == "torpedo_standard"):
        p = 1.0 - (1.0 - p) ** 2
    return p


# ── Values ───────────────────────────────────────────────────────────────────

def ship_value(ship: Ship, gs) -> float:
    """Victory points the ship is worth to its opponent if destroyed (s.38):
    its points (commander and options included), x1.25 for venerable ships;
    the flagship counts double while its fleet still has commander re-rolls
    to lose (owner guidance: protect the commander's ship). An awakened Necron
    capital ship scores double (Xenos p.39, `necrons.vp_multiplier`)."""
    from .necrons import vp_multiplier
    v = float(ship.points_value or 0) * (1.25 if "venerable" in ship.special_rules else 1.0)
    v *= vp_multiplier(ship)
    if ship.is_flagship and ship.rerolls_remaining > 0:
        v *= 2.0
    return v


def static_value_per_hit(ship: Ship, gs=None) -> float:
    """The ship's value shared over its starting hits: only a stand-in inside
    a valuation that is itself computing a hit's worth (value_per_hit's
    guard), never a hit's value in its own right."""
    return ship_value(ship, gs) / max(1, ship.hits_max)


_VPH_GUARD = threading.local()


def value_per_hit(ship: Ship, gs) -> float:
    """VP of one more hull hit on `ship` now (owner: "s.38 scores nothing
    until a threshold", so not its value shared over its hits): what the hit
    adds by crossing the cripple / destroy thresholds now, plus what it adds
    to the chance its enemies cripple or destroy it with their next turn of
    fire (`hits_vp`, the rule escorts already used). Where several hits'
    worth matters, `hits_vp` / `damage_vp` count them together (thresholds
    aren't linear); this is the rate for one. Cached per state; inside its
    own computation (a kill's value counts the ship's fire on others) the
    shared value stands in (second order, it would loop)."""
    if gs is None or getattr(_VPH_GUARD, "on", False):
        return static_value_per_hit(ship, gs)
    lam = _future_fire(ship, gs) if ship.ship_type != "escort" else 0.0
    cache = gs.__dict__.setdefault("_vph_cache", {})
    key = (ship.id, ship.hits_remaining, ship.is_crippled, ship.points_value,
           ship.rerolls_remaining, round(lam, 3), gs.turn_number, gs.current_phase,
           round(ship.x, 1), round(ship.y, 1))
    v = cache.get(key)
    if v is None:
        if len(cache) > 5000:
            cache.clear()
        _VPH_GUARD.on = True
        try:
            v = hits_vp(ship, gs, 1)
        finally:
            _VPH_GUARD.on = False
        cache[key] = v
    return v


# ── Geometry ─────────────────────────────────────────────────────────────────

def _seg_dist(px, py, ax, ay, bx, by) -> float:
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _dense(path: Sequence[Point], step: float = 1.0) -> List[Point]:
    pts: List[Point] = [path[0]]
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / step))
        pts += [(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n) for k in range(1, n + 1)]
    return pts


def _in_rect(x, y, p, pad) -> bool:
    return abs(x - p.x) <= p.width / 2 + pad and abs(y - p.y) <= p.height / 2 + pad


def _touches_phenomenon(x, y, r, p) -> bool:
    if "planet" in p.phenomenon_type and p.radius > 0:
        return math.hypot(x - p.x, y - p.y) <= p.radius + r
    return _in_rect(x, y, p, r)


# ── Threats ──────────────────────────────────────────────────────────────────

def mine_attack_dice(ship: Ship) -> float:
    """Expected dice a mine attacks a ship with (s.17): 8D6, or 4D6 if any of
    the ship's turrets scores 4+ (Orks 5+), as `ordnance.resolve_mine_contact`
    rolls it. Innate turrets only (massed turrets depend on who is in base
    contact when it lands)."""
    need = 5 if "ork_turrets" in ship.special_rules else 4
    t = max(0, ship.effective_turrets)
    p_any = 1.0 - (1.0 - (7 - need) / 6.0) ** t
    return 8.0 - 4.0 * p_any


def _turret_kills(ship: Ship, marker=None, gs=None) -> float:
    """Expected torpedoes a ship's turrets shoot down: 4+ each (Orks 5+, Eldar
    turrets +1), worse against Eldar stealth and Dark Eldar flickerfields (the
    marker's rules, `ordnance.turret_hit_on`); misses re-rolled by Tau tracking
    systems in range (`ordnance.turret_kill_p`, with the game state)."""
    from .ordnance import turret_hit_on, turret_kill_p
    return ship.effective_turrets * turret_kill_p(ship, turret_hit_on(ship, marker), gs)


def _raid_hits(ship: Ship, m: OrdnanceMarker, gs) -> float:
    """An enemy assault boat squadron (or Impaler) reaching `ship`, in hits:
    its exact raid value (`waves.raid_squadron_value`: the D6 over the raid
    table with the crews' modifiers, an Impaler's own choice) over the ship's
    value a hit. Cached per ship and marker for the phase. Without a game
    state, half a hit (the old estimate)."""
    if gs is None:
        return 0.5
    cache = gs.__dict__.setdefault("_raid_hits_cache", {})
    key = (gs.turn_number, gs.current_phase, ship.id, m.id, ship.hits_remaining,
           len(ship.critical_damage))
    if key not in cache:
        if len(cache) > 2000:
            cache.clear()
        from .waves import raid_squadron_value
        vp = raid_squadron_value(ship, gs, m.owner_player, rules=m.special_rules)
        # as hit-equivalents on the hull-hit scale (one hit's worth now), no
        # more than it has left
        cache[key] = min(float(ship.hits_remaining), vp / max(1e-6, value_per_hit(ship, gs)))
    return cache[key]


def marker_hits(ship: Ship, m: OrdnanceMarker, end: Point, pts: Sequence[Point],
                my_ships: Sequence[Ship], gs=None) -> Tuple[float, str]:
    """Expected hits one enemy marker does to a ship that ends at `end` having
    passed through `pts` (0 if it can't reach it). my_ships: the ship's other
    friends (a mine goes for the nearest enemy vessel)."""
    r = ship.base_radius
    otype = m.ordnance_type
    if m.cap_ship_id or otype == "mine_field":
        return 0.0, ""
    ph = p_hit(ship.armor_vs(m.x, m.y))
    on_path = any(math.hypot(px - m.x, py - m.y) <= r + 1.5 for px, py in pts)
    if "mine" in otype:
        # 10cm straight at the nearest enemy vessel, in our ordnance phase and
        # the enemy's: reach 20cm if this ship is the nearest
        d_end = math.hypot(end[0] - m.x, end[1] - m.y) - r
        nearest = all(math.hypot(s.x - m.x, s.y - m.y) - s.base_radius >= d_end
                      for s in my_ships if s.id != ship.id)
        if on_path or (d_end <= 20.0 and nearest):
            h = mine_attack_dice(ship) * ph
            if "phage" in (m.special_rules or []) and gs is not None:
                # a Tyranid phage mine: Fire criticals, not damage (Xenos p.103),
                # as hit-equivalents on the hull-hit scale
                pmf = binomial_pmf(max(1, round(mine_attack_dice(ship))), ph)
                vp = sum(q * fire_value(ship, gs, k) for k, q in enumerate(pmf) if k)
                h = min(float(ship.hits_remaining), vp / max(1e-6, value_per_hit(ship, gs)))
                return h, f"phage mine ({h:.1f} hit-equivalents)"
            return h, f"mine ({h:.1f} hits)"
        return 0.0, ""
    if "torpedo" in otype and otype != "torpedo_bomber":
        ph = torpedo_p_hit(ship.armor_vs(m.x, m.y), m.special_rules, otype)
        strength = max(0.0, m.strength - _turret_kills(ship, m))
        if strength <= 0:
            return 0.0, ""
        h = strength * ph * (0.5 if "boarding" in otype else 1.0)   # raids, not hull
        if otype == "torpedo_guided":
            h *= 5 / 6        # Tau missiles: each strength point lost on a 1 before moving
        heading, p_reach = _torpedo_heading(m, ship, end, my_ships, gs)
        rad = math.radians(heading)
        reach = torpedo_reach(m)
        ex, ey = m.x + reach * math.cos(rad), m.y + reach * math.sin(rad)
        # contact: the ship's base (large bases are easier to hit) plus the
        # marker's half width
        if on_path or _seg_dist(end[0], end[1], m.x, m.y, ex, ey) <= r + TORP_CONTACT_HALF_W:
            return h, f"torpedoes S{m.strength} ({h:.1f} hits)"
        # Guided salvos (s.16) may turn up to 45 degrees before they move: the
        # whole cone in reach is at risk, weighted by the chance they turn
        if p_reach > 0 and _in_turn_cone(m, end, r):
            return h * p_reach, f"turning torpedoes S{m.strength} ({h * p_reach:.1f} hits)"
        return 0.0, ""
    if otype == "torpedo_bomber":
        # s.21: from the ordnance phase after launch each squadron may become a
        # strength-2 salvo facing any direction (so the lowest Armour, judgement:
        # the enemy picks the facing), fired from up to a salvo move away; a
        # wave combines them, so the turret kills are shared out per squadron
        tiger = "tiger_shark" in (m.special_rules or [])
        salvo = 40.0 if tiger else 30.0
        if on_path or math.hypot(end[0] - m.x, end[1] - m.y) <= (m.speed or 20) + salvo + r:
            h = max(0.0, 2.0 - 0.5 * _turret_kills(ship, m)) * p_hit(ship.lowest_armor_value)
            h *= 5 / 6 if tiger else 1.0
            return h, f"torpedo bombers ({h:.1f} hits)"
        return 0.0, ""
    # attack craft that may reach the ship before it moves again
    if on_path or math.hypot(end[0] - m.x, end[1] - m.y) <= (m.speed or 20) + r:
        if "bomber" in otype or otype in ("manta", "thunderhawk", "fighta_bommer"):
            # D6 attacks less one per turret, each hitting the LOWEST Armour
            # value whatever side they come from (s.20)
            h = (sum(max(0, k - ship.effective_turrets) for k in range(1, 7)) / 6.0
                 * p_hit(ship.lowest_armor_value))
        elif "assault" in otype or otype == "gun_cutter":
            # survives the turrets (each die kills it on its hit roll, worse
            # against Eldar / Dark Eldar craft), then half a hit a raid; a Dark
            # Eldar Impaler connects on 2+ for a crit (or two raids) and a hull
            # hit on a roll equal to or above the Armour (judgement: a crit as 1)
            from .ordnance import turret_hit_on
            p_kill = max(0, 7 - turret_hit_on(ship, m)) / 6.0
            survive = (1.0 - p_kill) ** max(0, ship.effective_turrets)
            h = survive * _raid_hits(ship, m, gs)
        else:
            return 0.0, ""                       # fighters don't attack ships
        return h, f"{otype} ({h:.1f} hits)"
    return 0.0, ""


def ordnance_threat(ship: Ship, end: Point, path: Sequence[Point], gs) -> Tuple[float, List[str]]:
    """Expected hits from enemy ordnance on a ship that moves along `path` to
    `end`: what it runs into on the way (attacks at once), and what can reach
    it before its next move (the enemy's ordnance phase; mines also move in
    ours). Returns (expected hits, reasons)."""
    hits, why = 0.0, []
    pts = _dense(path)
    my_ships = [s for s in gs.get_ships() if s.player == ship.player
                and not s.is_destroyed and not s.is_disengaged]
    for o in gs.ordnance:
        m = OrdnanceMarker.from_dict(o)
        if m.owner_player == ship.player:
            continue
        h, w = marker_hits(ship, m, end, pts, my_ships, gs)
        if h > 0:
            hits += h
            why.append(w)
    return hits, why


def marker_threat_vp(m: OrdnanceMarker, gs, player: int) -> float:
    """Expected VP an enemy marker (or its whole wave) threatens against
    `player`'s ships where they stand: the worst ship it can reach. Used to
    pick what fighters intercept and what is worth shooting at."""
    from .waves import whole_wave_ids
    mine = [s for s in gs.get_ships() if s.player == player
            and not s.is_destroyed and not s.is_disengaged]
    ids = set(whole_wave_ids(gs, m.id)) if m.wave_id else {m.id}
    markers = [OrdnanceMarker.from_dict(o) for o in gs.ordnance if o["id"] in ids]
    best = 0.0
    for s in mine:
        hits = sum(marker_hits(s, mk, (s.x, s.y), [(s.x, s.y)], mine, gs)[0] for mk in markers)
        best = max(best, hits * value_per_hit(s, gs))
    return best


# Guided torpedoes turn if their launcher passes a Leadership test (s.16); with
# no game state to look the launcher up, assume Ld 8 (2D6 <= 8: 26 in 36)
GUIDED_TURN_CHANCE = 26 / 36


def guided_turn_chance(m: OrdnanceMarker, gs) -> float:
    """Chance a guided salvo turns next move (s.16): its launcher passes a
    Leadership test (2D6 <= Ld); a launcher no longer in play can't guide it
    (owner ruling). Without the game state, an assumed Ld 8."""
    if gs is None:
        return GUIDED_TURN_CHANCE
    src = gs.get_ship_by_id(m.launched_by) if m.launched_by else None
    if src is None or src.is_destroyed or src.is_disengaged:
        return 0.0
    ld = src.leadership or 8
    return p_sum_at_most(2, min(10, ld))


def _torpedo_heading(m: OrdnanceMarker, ship: Ship, end: Point,
                     my_ships: Sequence[Ship], gs=None) -> Tuple[float, float]:
    """(heading the salvo will run on next, chance it can instead turn anywhere
    in its 45-degree cone). Seeking torpedoes (s.16) must turn up to 45 degrees
    towards the nearest enemy ship, which is this ship at its end position if
    it will be the nearest; guided ones (s.16) may turn on a Leadership test;
    Tau missiles are steered every move (s.09)."""
    otype = m.ordnance_type
    if otype == "torpedo_seeking":
        pts = [(end[0], end[1])] + [(s.x, s.y) for s in my_ships if s.id != ship.id]
        tx, ty = min(pts, key=lambda p: math.hypot(p[0] - m.x, p[1] - m.y))
        want = math.degrees(math.atan2(ty - m.y, tx - m.x)) % 360
        diff = (want - m.heading + 180) % 360 - 180
        return (m.heading + max(-45.0, min(45.0, diff))) % 360, 0.0
    if otype == "torpedo_guided_ld":
        return m.heading, guided_turn_chance(m, gs)
    if otype in ("torpedo_boarding", "torpedo_boarding_guided"):
        return m.heading, 1.0          # manned: turn up to 45 degrees as their owner wishes
    if otype == "torpedo_guided":
        return m.heading, 1.0          # Tau missiles: one 45-degree turn every move
    return m.heading, 0.0


def torpedo_reach(m: OrdnanceMarker) -> float:
    """How far a salvo can go in its next move: Tau missiles 20-40cm at their
    owner's choice (s.09), everything else its speed."""
    return 40.0 if m.ordnance_type == "torpedo_guided" else (m.speed or 0.0)


def _in_turn_cone(m: OrdnanceMarker, end: Point, r: float) -> bool:
    """Is `end` within a salvo's reach after a turn of up to 45 degrees?"""
    d = math.hypot(end[0] - m.x, end[1] - m.y)
    if d > torpedo_reach(m) + r + 1.0:
        return False
    if d <= r + 1.0:
        return True
    bearing = math.degrees(math.atan2(end[1] - m.y, end[0] - m.x)) % 360
    off = abs((bearing - m.heading + 180) % 360 - 180)
    return off <= 45.0 + math.degrees(math.asin(min(1.0, (r + 1.0) / d)))


def terrain_threat(ship: Ship, end: Point, path: Sequence[Point], gs,
                   order: str = "") -> Tuple[float, float, List[str]]:
    """(expected hits, chance of losing the ship, reasons) from celestial
    phenomena and blast markers along the move."""
    r = ship.base_radius
    pts = _dense(path)
    hits, lose, why = 0.0, 0.0, []
    ld = max(0, ship.leadership)
    n_dice = 3 if order == "all_ahead_full" else 2
    shields = ship.effective_shields
    for p in gs.get_phenomena():
        if not any(_touches_phenomenon(x, y, r, p) for x, y in pts):
            continue
        t = p.phenomenon_type
        if t == "asteroid_field":
            fail = 1.0 - p_sum_at_most(n_dice, ld)
            if ship.ship_type == "escort":
                fail *= fail                         # escorts re-roll
            h = fail * d6_past_shields(shields)       # E[max(0, D6 - shields)]
            hits += h
            why.append(f"asteroid field ({fail:.0%} fail)")
        elif t == "warp_rift":
            fail = 1.0 - p_sum_at_most(3, ld)
            lose = max(lose, fail)
            why.append(f"warp rift ({fail:.0%} lost)")
        elif t == "gas_dust_cloud" and "demiurg_commerce" not in ship.special_rules:
            if shields == 0:
                hits += 1 / 6
            why.append("dust cloud")
    bms = gs.get_blast_markers()
    if bms and "demiurg_commerce" not in ship.special_rules:
        from .geometry import BLAST_MARKER_RADIUS_CM
        reach = r + BLAST_MARKER_RADIUS_CM
        crossed = [b for b in bms if any(math.hypot(b.x - x, b.y - y) <= reach for x, y in pts)]
        if crossed:
            if shields == 0:
                hits += 1 / 6
            why.append(f"blast markers ({len(crossed)})")
    return hits, lose, why


def blast_markers_at(ship: Ship, end: Point, gs) -> int:
    from .geometry import BLAST_MARKER_RADIUS_CM
    reach = ship.base_radius + BLAST_MARKER_RADIUS_CM
    return sum(1 for b in gs.get_blast_markers() if math.hypot(b.x - end[0], b.y - end[1]) <= reach)


def lost_ship_vp(ship: Ship, gs) -> float:
    """What losing a ship in a warp rift costs: its value plus any scenario
    kill bonus (a Navigate the Storm convoy ship's transport capacity: a lost
    defending ship counts as destroyed). Navigate the Storm's attacking ships
    come back after a turn or more (judgement: 0.1 of their value)."""
    from .scenarios import kill_bonus_vp
    if getattr(gs, "scenario_mode", "") == "navigate_storm" and \
            ship.player == getattr(gs, "scenario_attacker", 0):
        return 0.1 * ship_value(ship, gs)
    return ship_value(ship, gs) + kill_bonus_vp(gs, ship)


def move_hazard_vp(ship: Ship, end: Point, path: Sequence[Point], gs,
                   order: str = "") -> Dict:
    """Expected VP a move risks (owner: computed): the hits it runs into as
    hull hits (`hull_hits_vp`: the thresholds they cross and what they add to
    the chance the enemy's fire finishes the ship later), the chance of losing
    the whole ship, and blast markers it ends on knocking shields down: the
    extra enemy fire next turn that gets past them (`_fire_on`'s fire before
    shields, past the lowered shields less past the full ones), as hull hits.
    Returns {"vp", "why"}."""
    oh, ow = ordnance_threat(ship, end, path, gs)
    th, lose, tw = terrain_threat(ship, end, path, gs, order)
    hits = oh + th
    vp = (hull_hits_vp(ship, gs, 0.0, hits) if hits > 0 else 0.0) + lose * lost_ship_vp(ship, gs)
    from .blackstone import hazard_vp as _mds_hazard
    vp += _mds_hazard(ship, end[0], end[1], gs)       # a charging Blackstone's template
    if "demiurg_commerce" not in ship.special_rules:
        down = min(ship.effective_shields, blast_markers_at(ship, end, gs))
        if down > 0:
            raw = _raw_fire_on(ship, gs)
            sh = ship.effective_shields
            extra = past_shields(raw, sh - down) - past_shields(raw, sh)
            if extra > 0:
                vp += hull_hits_vp(ship, gs, hits, extra)
    return {"vp": vp, "why": ow + tw}


# ── Targeting by expected VP ─────────────────────────────────────────────────

def poisson_pmf(mean: float, k: int) -> float:
    """P(X = k) for X ~ Poisson(mean)."""
    if mean <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-mean + k * math.log(mean) - math.lgamma(k + 1))


def poisson_at_least(mean: float, k: int) -> float:
    """P(X >= k) for X ~ Poisson(mean): a stand-in for the spread of hits."""
    if k <= 0:
        return 1.0
    if mean <= 0:
        return 0.0
    term, cdf = math.exp(-mean), 0.0
    for i in range(k):
        cdf += term
        term *= mean / (i + 1)
    return max(0.0, 1.0 - cdf)


def _opponent(player: int) -> int:
    return 2 if player == 1 else 1


def ship_threat_vp(ship: Ship, gs) -> float:
    """Expected VP the ship could take off its enemies in their next turn: every
    battery / lance mount that can bear (`_mount_bears`: in range + its move,
    facing) at the most valuable enemy it bears on, plus its launch bays
    (`bay_threat_vp`: strikes and the denial of the enemy's). Killing it
    removes this, crippling halves it (s.33: half firepower). Cached per
    position and damage. Not re-entered: the hits it would score are valued
    by what they do to its targets, whose own kills count their fire in
    turn; inside that the targets' fire isn't valued again (second order;
    it would loop)."""
    if getattr(_THREAT_GUARD, "on", False):
        return 0.0
    _THREAT_GUARD.on = True
    try:
        return _ship_threat_vp(ship, gs)
    finally:
        _THREAT_GUARD.on = False


_THREAT_GUARD = threading.local()


def _ship_threat_vp(ship: Ship, gs) -> float:
    foes = [t for t in gs.get_ships() if t.player != ship.player
            and not t.is_destroyed and not t.is_disengaged
            and t.status not in ("drifting_hulk", "burning_hulk")]
    # Cached on the game itself (never across games: an id(gs) key let a new
    # game read an old one's values), by everything the value depends on: the
    # ship's state and guns and every enemy's position and state
    cache = gs.__dict__.setdefault("_threat_cache", {})
    key = (gs.turn_number, gs.current_phase, _bracket_state(ship), ship.is_crippled,
           round(ship.x, 1), round(ship.y, 1), round(ship.heading),
           tuple((_bracket_state(t), round(t.x, 1), round(t.y, 1), round(t.heading))
                 for t in foes))
    if key in cache:
        return cache[key]
    if len(cache) > 5000:
        cache.clear()
    total = 0.0
    for w in ship.weapons:
        wt = w.get("weapon_type")
        if wt not in ("battery", "lance"):
            continue
        # each target it bears on at the hits it would score there (To do 30:
        # batteries on the Gunnery table; crippled halves the firepower)
        best = 0.0
        for t in foes:
            if not _mount_bears(ship, w, t):
                continue
            h = _gun_hits(ship, w, t)
            best = max(best, h * value_per_hit(t, gs))
        total += best
    # its launch bays too (owner: carrier doctrine; already halved when crippled)
    total += bay_threat_vp(ship, gs)
    cache[key] = total
    return total


# ── Air power (owner: carrier doctrine) ─────────────────────────────────────
# A carrier's bays are worth what they can do to us (strikes) and what they
# deny us (each fighter can stop one of our strike squadrons), so the side with
# more launch capacity gains by killing the other's carriers (air supremacy),
# and the side with less protects its carriers and flies more interception.

# Share of a carrier's bays that act in a given turn (it launches, then must
# Reload Ordnance; it may also hold them back): judgement
AIR_THREAT_WEIGHT = 0.5


def _bays(ship):
    return [w for w in ship.weapons if w.get("weapon_type") == "launch_bay"]


def launch_capacity(gs, player: int) -> int:
    """Squadrons `player`'s ships in play could launch at once (bay strengths,
    crippled / braced halved; random bays at their listed strength)."""
    from .ordnance import bay_launch_capacity
    return sum(bay_launch_capacity(s, _bays(s), None)[0] for s in gs.get_ships()
               if s.player == player and not s.is_destroyed and not s.is_disengaged
               and _bays(s))


def air_balance(gs, player: int):
    """(our launch capacity, the enemy's)."""
    return launch_capacity(gs, player), launch_capacity(gs, 3 - player)


def bay_threat_vp(ship: Ship, gs) -> float:
    """Expected VP the ship's launch bays are worth to its side per turn
    (owner: carrier doctrine): its strike squadrons (bomber / assault boat
    types) at a bomber squadron's value against its enemies' ships on average,
    plus its fighters denying the enemy's strikes (each stops one squadron, up
    to the enemy's own launch capacity) at a bomber squadron's value against its
    own side; x AIR_THREAT_WEIGHT. Killing it removes this, crippling halves
    the bays (in ship_threat_vp)."""
    from .ordnance import craft_roles, craft_stats, bay_launch_capacity
    from .waves import bomber_squadron_value, bombers_reroll
    bays = _bays(ship)
    if not bays:
        return 0.0
    n = bay_launch_capacity(ship, bays, None)[0]
    if n <= 0:
        return 0.0
    roles = set()
    for w in bays:
        for ct in w.get("craft_types", []):
            roles |= set(craft_roles(craft_stats(ct, bays)[0]))
    live = [t for t in gs.get_ships() if not t.is_destroyed and not t.is_disengaged
            and not t.is_hulk]
    foes = [t for t in live if t.player != ship.player]
    own = [t for t in live if t.player == ship.player]
    v = 0.0
    if roles & {"bomber", "assault_boat"} and foes:
        rr = bombers_reroll(ship.special_rules) and "bomber" in roles
        v += n * sum(bomber_squadron_value(t, gs, reroll=rr) for t in foes) / len(foes)
    if "fighter" in roles and own:
        enemy_cap = launch_capacity(gs, 3 - ship.player)
        v += min(n, enemy_cap) * sum(bomber_squadron_value(t, gs) for t in own) / len(own)
    return AIR_THREAT_WEIGHT * v


def explosion_odds(ship: Ship):
    """(P plasma drive overload, P warp drive implosion) when a capital ship is
    destroyed (Catastrophic Damage, 2D6: 9-11 / 12); the Mercury rolls 3D6
    (over 12 counts as 12). Escorts and small defences never explode (they
    become blast markers)."""
    from .combat import becomes_blast_marker
    if becomes_blast_marker(ship):
        return 0.0, 0.0
    if "tyranid" in (ship.special_rules or []):
        # the Tyranid table (Xenos p.107): 10-11 biological eruption, 12
        # bio-plasma detonation (blast_kinds names them; blast_hull_pmf
        # values each as it is resolved)
        return 5 / 36, 1 / 36
    if "catastrophic_3d6" in ship.special_rules:
        p = [0.0] * 19
        for a in range(1, 7):
            for b in range(1, 7):
                for c in range(1, 7):
                    p[a + b + c] += 1 / 216
        plasma = p[9] + p[10] + p[11]
        warp = sum(p[12:])
        return plasma, warp
    return 9 / 36, 1 / 36


def blast_kinds(ship) -> List[Tuple[float, str]]:
    """[(chance, kind)] of the blasts a capital ship makes when destroyed:
    "plasma" / "warp" on the standard table, "eruption" / "detonation" for a
    Tyranid bio-ship (Xenos p.107; combat._tyranid_explosion). `ship` may be
    a Ship or the search's SimShip (its own odds and a `tyranid` flag)."""
    if hasattr(ship, "p_plasma"):
        pp, pw = ship.p_plasma, ship.p_warp
        tyr = getattr(ship, "tyranid", False)
    else:
        pp, pw = explosion_odds(ship)
        tyr = "tyranid" in (ship.special_rules or [])
    if tyr:
        return [(pp, "eruption"), (pw, "detonation")]
    return [(pp, "plasma"), (pw, "warp")]


def blast_hull_pmf(kind: str, hits_max: int, dist: float, shields: int,
                   ttype: str = "capital", aspect: str = "abeam",
                   armour: int = 5) -> List[float]:
    """P(k hull hits), k = 0.., on a ship `dist` cm from a dying ship's blast
    that reaches it, exactly as the engine resolves it: plasma drive overload
    half its starting hits, warp implosion all of them, as 4+ shots less the
    shields (s.34); a Tyranid biological eruption a gunnery attack at
    firepower = its starting hits (the Gunnery table at the target's type
    `ttype` and `aspect` from the blast, no shifts, each die on `armour`, less
    the shields); a bio-plasma detonation half its starting hits as 4+ shots
    (only a 6 beyond 15cm) that shields don't stop."""
    if kind == "eruption":
        from .tables import get_gunnery_column, lookup_gunnery_dice
        n, p = lookup_gunnery_dice(hits_max, get_gunnery_column(ttype, aspect)), p_hit(armour)
    elif kind == "detonation":
        n, p, shields = hits_max // 2, (0.5 if dist <= 15 else 1 / 6), 0
    else:
        n, p = (hits_max // 2 if kind == "plasma" else hits_max), 0.5
    sh = max(0, int(shields or 0))
    out = [0.0] * (max(0, n - sh) + 1)
    for k, q in enumerate(binomial_pmf(n, p)):
        out[max(0, k - sh)] += q
    return out


def _blast_aspect(target: Ship, cx: float, cy: float) -> str:
    """The aspect `target` shows a blast at (cx, cy) (Ship.get_target_orientation)."""
    from .models import Arc
    arc = target.get_arc_for_bearing(target.bearing_to(cx, cy))
    return "closing" if arc == Arc.FRONT else "moving_away" if arc == Arc.REAR else "abeam"


def ship_blast_pmf(kind: str, hits_max: int, centre, target: Ship, shields: int) -> List[float]:
    """blast_hull_pmf for a real ship `target` and a blast at `centre`."""
    from .combat import gunnery_target_type
    d = math.hypot(target.x - centre[0], target.y - centre[1])
    if kind != "eruption":
        return blast_hull_pmf(kind, hits_max, d, shields)
    return blast_hull_pmf(kind, hits_max, d, shields, gunnery_target_type(target),
                          _blast_aspect(target, *centre), target.armor_vs(*centre))


def death_explosion_vp(ship: Ship, gs, player: int, at=None) -> float:
    """Net expected VP for `player` of `ship` blowing up (at its position, or
    `at`) if it is destroyed: plasma overload (half its starting hits) or warp
    implosion (all of them) over 3D6cm (explosion_vp). Not re-entered: the
    ships a blast finishes may blow up in turn, which isn't valued again
    (second order; two ships next to each other would loop)."""
    pp, pw = explosion_odds(ship)
    if not pp and not pw:
        return 0.0
    if getattr(_BOOM_GUARD, "on", False):
        return 0.0
    cache = gs.__dict__.setdefault("_boom_cache", {})
    key = (_state_stamp(gs), ship.id, player, at and (round(at[0], 1), round(at[1], 1)))
    if key in cache:
        return cache[key]
    if len(cache) > 5000:
        cache.clear()
    cache[key] = _death_explosion_vp(ship, gs, player, at, pp, pw)
    return cache[key]


def _death_explosion_vp(ship, gs, player, at, pp, pw):
    _BOOM_GUARD.on = True
    try:
        centre = at or (ship.x, ship.y)
        total = 0.0
        for p, kind in blast_kinds(ship):
            if p:
                # a plasma overload also sweeps the ordnance in its radius;
                # the Tyranid blasts don't (the table doesn't say so)
                swept = plasma_ordnance_vp(centre, gs, player) if kind == "plasma" else 0.0
                total += p * (blast_vp(centre, kind, ship.hits_max, gs, player, ship.id)
                              + swept)
        return total
    finally:
        _BOOM_GUARD.on = False


_BOOM_GUARD = threading.local()


_PLASMA_GUARD = threading.local()


def plasma_ordnance_vp(centre, gs, player: int) -> float:
    """A plasma drive overload destroys all ordnance within its 3D6cm radius
    (Appendix 5, 9-11; To do 11 c): for `player`, the threat of the enemy's
    markers removed (marker_threat_vp) minus what our own removed markers would
    have done (their threat to the enemy), each at the chance the radius
    (3D6, mean 10.5) reaches it. Not re-entered: a marker's threat may itself
    value a ship's death (an Impaler's crit, its extra damage, an explosion),
    so inside that valuation the ordnance an explosion sweeps away isn't
    valued again (second order; it would loop)."""
    if getattr(_PLASMA_GUARD, "on", False):
        return 0.0
    _PLASMA_GUARD.on = True
    try:
        return _plasma_ordnance_vp(centre, gs, player)
    finally:
        _PLASMA_GUARD.on = False


def _plasma_ordnance_vp(centre, gs, player: int) -> float:
    total = 0.0
    for o in gs.ordnance:
        m = OrdnanceMarker.from_dict(o)
        if m.cap_ship_id:
            continue
        d = math.hypot(m.x - centre[0], m.y - centre[1])
        p = p_sum_at_least(3, math.ceil(d)) if d > 3 else 1.0
        if p <= 0:
            continue
        if m.owner_player == player:
            total -= p * marker_threat_vp(m, gs, _opponent(player))
        else:
            total += p * marker_threat_vp(m, gs, player)
    return total


def finish_chance(target: Ship, gs, hits_left: int) -> float:
    """Chance the escort's enemies destroy it later with `hits_left` hits to go:
    the expected hits their guns can put on it in their next shooting phase
    (every battery / lance mount that can bear, `_mount_bears` / `mount_hits`,
    hull saves included), past its shields, as a Poisson count. Cached per
    phase and escort state (judgement: one turn's fire, undiscounted)."""
    if hits_left <= 0:
        return 1.0
    return poisson_at_least(_fire_on(target, gs), hits_left)


def _fire_on(target: Ship, gs) -> float:
    """Expected hits (past shields, hull saves counted) the target's enemies
    can put on it in their next shooting phase; cached by both sides' state."""
    from .geometry import current_shields
    return past_shields(_raw_fire_on(target, gs), current_shields(target, gs.get_blast_markers()))


def _raw_fire_on(target: Ship, gs) -> float:
    """`_fire_on` before shields: every battery / lance mount of its enemies
    that can bear next shooting phase (`_mount_bears` / `mount_hits`)."""
    cache = gs.__dict__.setdefault("_finish_cache", {})
    foes = [e for e in gs.get_ships() if e.player != target.player and not e.is_destroyed
            and not e.is_disengaged and e.status == "active"]
    key = (target.id, target.hits_remaining, round(target.x, 1), round(target.y, 1),
           len(gs.blast_markers),
           target.special_order,
           tuple((e.id, round(e.x, 1), round(e.y, 1), round(e.heading), e.hits_remaining,
                  e.special_order) for e in foes))
    lam = cache.get(key)
    if lam is None:
        if len(cache) > 4096:
            cache.clear()
        lam = 0.0
        for e in foes:
            for w in e.weapons:
                if w.get("weapon_type") in ("battery", "lance") and _mount_bears(e, w, target):
                    lam += mount_hits(e, w, target)
        cache[key] = lam
    return lam


def _squadron_score(gs, n: int, destroyed: int, pts: float) -> float:
    """What an escort squadron of `n` ships with `destroyed` of them gone
    scores (s.38, `victory_points._score_squadron`): all gone its points,
    at least half gone (rounding up) a quarter, else nothing; the Remastered
    option scores only the whole squadron destroyed."""
    if destroyed >= n:
        return pts
    if getattr(gs, "rule_remastered_escort_vp", False):
        return 0.0
    return pts / 4.0 if destroyed >= (n + 1) // 2 else 0.0


def escort_kill_vp(target: Ship, gs) -> float:
    """VP of destroying this escort now (owner: escorts are scored by
    squadron, s.38): the change in the squadron's expected score, i.e. the
    threshold the loss crosses now plus how much likelier the squadron becomes
    to be crippled or wiped out by its enemies' next turn of fire (shared
    between the escorts left, `_fire_on`; judgement: one turn, undiscounted).
    A lone escort is a squadron of one."""
    sq = [s for s in gs.get_ships() if s.player == target.player and s.squadron_id
          and s.squadron_id == target.squadron_id] if target.squadron_id else []
    if not any(s.id == target.id for s in sq):
        sq = [target]
    n = len(sq)
    pts = sum(ship_value(s, gs) for s in sq)
    gone = sum(1 for s in sq if s.is_destroyed or s.hits_remaining <= 0)
    alive = [s for s in sq if not s.is_destroyed and not s.is_disengaged
             and s.hits_remaining > 0]
    others = [s for s in alive if s.id != target.id]

    def expected(dead: int, ships) -> float:
        # the squadron's expected score when each of `ships` may still die
        # next turn, the fire shared between them (a Poisson-binomial count)
        k = max(1, len(ships))
        dist = [1.0]
        for s in ships:
            q = poisson_at_least(_fire_on(s, gs) / k, max(1, s.hits_remaining))
            new = [0.0] * (len(dist) + 1)
            for i, p in enumerate(dist):
                new[i] += p * (1 - q)
                new[i + 1] += p * q
            dist = new
        return sum(p * _squadron_score(gs, n, dead + i, pts) for i, p in enumerate(dist))

    return max(0.0, expected(gone + 1, others) - expected(gone, alive))


def escort_hits_vp(target: Ship, gs, k: int) -> float:
    """VP of `k` hull hits on an escort (owner): the hits that destroy it are
    worth the kill to its squadron's score (`escort_kill_vp`); hits that leave
    it alive score nothing themselves, so they are worth only what they add to
    the chance it is finished off later (`finish_chance`): the kill's value x
    (P(finished from its new hits) - P(from now))."""
    rem = max(1, target.hits_remaining)
    v = escort_kill_vp(target, gs)           # scored by squadron (owner)
    if k <= 0:
        return 0.0
    if k >= rem:
        return v
    return v * max(0.0, finish_chance(target, gs, rem - k) - finish_chance(target, gs, rem))


# Game turns of enemy fire a hit's worth is followed over when there's no turn
# limit (a game's usual length; judgement); with one, the turns left
FUTURE_TURNS = 6


_NEXT_TURN_GUARD = threading.local()


def _future_fire(target: Ship, gs) -> float:
    """Expected hits past shields the target's enemies put on it over the
    rest of the game (the turns left to the turn limit, else FUTURE_TURNS):
    next turn the fire
    that can reach it (`_fire_on`); later turns its share of the enemy fleet's
    whole fire (every battery at the Gunnery table's average a point,
    `BATTERY_HITS_PER_FP`, every lance by its die, crippled ships at half,
    shared evenly over our ships, past its shields), every turn alike (VP
    are scored at the end, so a later kill counts the same). Damage that
    cripples nothing now is worth what it adds to these."""
    from .geometry import current_shields
    from .combat import lance_die_hits
    turns = FUTURE_TURNS
    limit = getattr(gs, "turn_limit", None)
    if limit:
        turns = max(1, min(turns, limit - gs.turn_number + 1))
    if getattr(_NEXT_TURN_GUARD, "on", False):
        # valuing the very shots of that next turn (enemy_fire_plan): the
        # future that may finish the ship starts the turn after them
        lam = 0.0
    else:
        lam = _fire_on(target, gs)
    if turns <= 1:
        return lam
    cache = gs.__dict__.setdefault("_fleet_fire_cache", {})
    key = (target.player, gs.turn_number, gs.current_phase,
           tuple((e.id, e.hits_remaining, e.is_crippled, e.status) for e in gs.get_ships()))
    share = cache.get(key)
    if share is None:
        if len(cache) > 200:
            cache.clear()
        foes = [e for e in gs.get_ships() if e.player != target.player and not e.is_destroyed
                and not e.is_disengaged and e.status == "active"]
        ours = [e for e in gs.get_ships() if e.player == target.player and not e.is_destroyed
                and not e.is_disengaged and e.status == "active"]
        tot, ordn = 0.0, 0.0
        armour = min((s2.lowest_armor_value for s2 in ours), default=5)
        turrets = min((s2.effective_turrets for s2 in ours), default=0)
        p_arm = p_hit(armour)
        for e in foes:
            for w in e.weapons:
                st = w.get("strength") or 0
                if not isinstance(st, (int, float)) or st <= 0:
                    continue
                if e.is_crippled:
                    st = e.crippled_value(st)
                wt = w.get("weapon_type")
                if wt == "battery":
                    tot += st * BATTERY_HITS_PER_FP
                elif wt == "lance":
                    tot += st * lance_die_hits(w)
                elif wt == "torpedo":
                    # a salvo each time it is loaded (AIR_THREAT_WEIGHT: the
                    # share of turns ordnance acts, it must Reload), 4+ turret
                    # shots first
                    left = max(0.0, st - turrets * 0.5)
                    ordn += AIR_THREAT_WEIGHT * left * torpedo_p_hit(armour)
                elif wt == "launch_bay":
                    # bomber squadrons: D6 attacks less the turrets on the
                    # lowest Armour (s.20), at the same share of turns
                    per = sum(max(0, k - turrets) for k in range(1, 7)) / 6.0 * p_arm
                    ordn += AIR_THREAT_WEIGHT * st * per
        share = (tot / max(1, len(ours)), ordn / max(1, len(ours)))
        cache[key] = share
    # guns past its shields; ordnance ignores shields (s.11 / s.15)
    later = past_shields(share[0], current_shields(target, gs.get_blast_markers())) + share[1]
    # VP are scored at the end of the game, so a kill later counts the same:
    # no discount for the later turns (their fire is already an expectation)
    return lam + (turns - 1) * later


def _future_loss(target: Ship, gs, rem: int, crippled: bool, lam: float) -> float:
    """VP the enemy is expected to score on `target` with its next turn of
    fire (`lam` expected hits past shields, `_fire_on`) when it has `rem`
    hits left: destroyed (its value and any scenario kill bonus) or newly
    crippled (a quarter), as Poisson counts (exact counts: To do 30)."""
    if lam <= 0 or rem <= 0:
        return 0.0
    from .scenarios import kill_bonus_vp
    v = ship_value(target, gs)
    out = poisson_at_least(lam, rem) * (v + kill_bonus_vp(gs, target))
    to_cripple = rem - target.hits_max // 2
    if not crippled and to_cripple > 0:
        out += max(0.0, poisson_at_least(lam, to_cripple) - poisson_at_least(lam, rem)) * 0.25 * v
    return out


def hits_vp(target: Ship, gs, k: int) -> float:
    """VP of exactly `k` hull hits on `target` now (owner: "s.38 scores
    nothing until a threshold"): the thresholds they cross now (destroyed:
    its value, any scenario kill bonus, its next turn of fire and its
    explosion; newly crippled: a quarter and half its fire), plus what they
    add to the chance its enemies' fire over the next turns (`_future_fire`)
    cripples or destroys it (`_future_loss`);
    Kill the Admiral's bridge chance on each hit short of the kill; escorts by
    `escort_hits_vp`."""
    if k <= 0:
        return 0.0
    rem = max(1, target.hits_remaining)
    k = min(k, rem)
    stamp = _state_stamp(gs)
    cache = gs.__dict__.setdefault("_hits_vp_cache", {})
    key = (stamp, target.id, target.hits_remaining, target.is_crippled, round(target.x, 1),
           round(target.y, 1), round(target.heading or 0), len(target.critical_damage),
           target.points_value, target.rerolls_remaining, k,
           getattr(_THREAT_GUARD, "on", False), getattr(_BOOM_GUARD, "on", False),
           getattr(_VPH_GUARD, "on", False), getattr(_NEXT_TURN_GUARD, "on", False))
    v = cache.get(key)
    if v is None:
        if len(cache) > 20000:
            cache.clear()
        v = _hits_vp(target, gs, k)
        cache[key] = v
    return v


def _state_stamp(gs):
    """Every ship's place and state, for caches of values that depend on the
    whole table. Worked out once per set of stored ship records: a change to
    a ship replaces its record (`GameState.update_ship`), so the records'
    identities, the phase and the markers say when it must be redone."""
    ships = _ship_dicts(gs)
    ids = (gs.turn_number, gs.current_phase, gs.active_player, len(gs.blast_markers),
           len(gs.ordnance), getattr(gs, "scenario_mode", ""), getattr(gs, "turn_limit", None),
           id(getattr(gs, "scenario_state", None)), len(getattr(gs, "scenario_state", None) or ()),
           id(getattr(gs, "subplots", None)), len(getattr(gs, "subplots", None) or ()),
           tuple(map(id, ships)))
    memo = gs.__dict__.get("_stamp_memo")
    if memo is not None and memo[0] == ids:
        return memo[1]
    stamp = _compute_stamp(gs)
    # the memo keeps the records (and the scenario / sub-plot objects) it was
    # made from: while it holds them their ids can't be reused by new records,
    # so a matching id tuple really is the same records (an id freed and given
    # to a new record would return a stale stamp, differently in every
    # process, and break replays)
    gs.__dict__["_stamp_memo"] = (ids, stamp, list(ships),
                                  getattr(gs, "scenario_state", None),
                                  getattr(gs, "subplots", None))
    return stamp


def table_key(gs):
    """A key for values that depend on the whole table: every ship
    (`_state_stamp`), the ordnance and the blast markers where they stand.
    A function of the game state only, so a cache keyed on it gives the same
    answer whenever and in whatever order it is asked (seeded games replay)."""
    return (_state_stamp(gs),
            tuple((o.get("id"), round(o.get("x") or 0, 1), round(o.get("y") or 0, 1),
                   o.get("strength")) for o in (gs.ordnance or ())),
            tuple((round(b.get("x") or 0, 1), round(b.get("y") or 0, 1))
                  for b in (gs.blast_markers or ())))


def ship_key(ship, grid: float = 0.0):
    """The ship's own state for a cache key; with `grid`, its position rounded
    to that many cm and its heading to 15 degrees (the value is then worked
    out at the rounded spot, `placed_at_key`, so it is still exact for it)."""
    if grid:
        x, y = round(ship.x / grid) * grid, round(ship.y / grid) * grid
        h = round((ship.heading or 0) / 15.0) * 15.0
    else:
        x, y, h = round(ship.x, 2), round(ship.y, 2), round(ship.heading or 0, 1)
    return (ship.id, x, y, h, ship.hits_remaining, ship.status, ship.leadership,
            ship.special_order, ship.ordnance_loaded_torps, ship.ordnance_loaded_craft,
            tuple(sorted(c.get("crit_type", "") for c in ship.critical_damage)))


def placed_at_key(ship, key):
    """A copy of the ship standing where its `ship_key` (with a grid) says."""
    from .models import ship_copy
    return ship_copy(ship, x=key[1], y=key[2], heading=key[3])


def _compute_stamp(gs):
    return (gs.turn_number, gs.current_phase, gs.active_player, len(gs.blast_markers),
            len(gs.ordnance), getattr(gs, "scenario_mode", ""), getattr(gs, "turn_limit", None),
            hash(repr(getattr(gs, "scenario_state", None))), hash(repr(getattr(gs, "subplots", None))),
            tuple((d.get("id"), round(d.get("x") or 0, 1), round(d.get("y") or 0, 1),
                   round(d.get("heading") or 0), d.get("hits_remaining"), d.get("status"),
                   len(d.get("critical_damage") or ()), d.get("special_order"),
                   d.get("leadership"), d.get("points_value"), d.get("rerolls_remaining"),
                   len(d.get("special_rules") or ()), len(d.get("weapons") or ()))
                  for d in _ship_dicts(gs)))


def _ship_dicts(gs):
    """The stored ship records, read without copying (for cache keys only)."""
    ships = getattr(gs, "ships", None)
    if isinstance(ships, list) and (not ships or isinstance(ships[0], dict)):
        return ships
    return [sh.to_dict() for sh in gs.get_ships()]


def _dying_race_hits_vp(target: Ship, gs, k: int):
    """Eldar Dying Race (MMS p.5): a capital ship reduced to 2 hits is
    disabled, worth 100% of its value to the opponent and firing no more;
    destroyed it is worth 150%. VP of exactly `k` hull hits when they reach
    either threshold, else None (the usual valuation below the first)."""
    from .eldar import DYING_RACE
    if not getattr(gs, "rule_dying_race", False) or DYING_RACE not in (target.special_rules or []):
        return None
    from .scenarios import kill_bonus_vp
    v = ship_value(target, gs)
    rem = max(1, target.hits_remaining)
    if k >= rem:                                   # destroyed
        out = 0.5 * v + kill_bonus_vp(gs, target) \
            + death_explosion_vp(target, gs, _opponent(target.player))
        if rem > 2:                                # and disabled on the way
            out += v + ship_threat_vp(target, gs)
        return out
    if rem > 2 and k >= rem - 2:                   # disabled
        return v + ship_threat_vp(target, gs)
    if rem <= 2:
        return 0.0                                 # already disabled: only the kill counts
    return None


def _hits_vp(target: Ship, gs, k: int) -> float:
    dr = _dying_race_hits_vp(target, gs, k)
    if dr is not None:
        return dr
    if target.ship_type == "escort":
        return escort_hits_vp(target, gs, k)
    from .scenarios import kill_bonus_vp, cripple_bonus_vp, admiral_crit_vp, admiral_bonus_vp
    v = ship_value(target, gs)
    rem = max(1, target.hits_remaining)
    to_cripple = rem - target.hits_max // 2
    kill = k >= rem
    crip = (not target.is_crippled) and to_cripple > 0 and k >= to_cripple
    out = 0.0
    if (kill or crip) and not target.damage_crippled:
        out += cripple_bonus_vp(gs, target)
    if kill:
        out += v + kill_bonus_vp(gs, target) + ship_threat_vp(target, gs)
        out += death_explosion_vp(target, gs, _opponent(target.player))
        return out
    if crip:
        out += 0.25 * v + 0.5 * ship_threat_vp(target, gs)
    lam = _future_fire(target, gs)
    out += (_future_loss(target, gs, rem - k, target.is_crippled or crip, lam)
            - _future_loss(target, gs, rem, target.is_crippled, lam))
    per_crit = admiral_crit_vp(gs, target)
    if per_crit:
        q = per_crit / admiral_bonus_vp(gs, target)
        out += (1.0 - (1.0 - q / 6.0) ** min(k, rem - 1)) * admiral_bonus_vp(gs, target)
    return out


def damage_vp(target: Ship, gs, mean_hits: float) -> float:
    """Expected VP of `mean_hits` hull hits (`_damage_vp`), cached per table
    state and target."""
    if mean_hits <= 0:
        return 0.0
    cache = gs.__dict__.setdefault("_damage_vp_cache", {})
    key = (_state_stamp(gs), target.id, target.hits_remaining, target.is_crippled,
           round(target.x, 1), round(target.y, 1), round(target.heading or 0),
           len(target.critical_damage), target.points_value, target.rerolls_remaining,
           round(mean_hits, 4), getattr(_THREAT_GUARD, "on", False),
           getattr(_BOOM_GUARD, "on", False), getattr(_VPH_GUARD, "on", False),
           getattr(_NEXT_TURN_GUARD, "on", False))
    v = cache.get(key)
    if v is None:
        if len(cache) > 50000:
            cache.clear()
        v = _damage_vp(target, gs, mean_hits)
        cache[key] = v
    return v


def _damage_vp(target: Ship, gs, mean_hits: float) -> float:
    """Expected VP from `mean_hits` hull hits on a target (s.38): its value if
    destroyed, a quarter if crippled, plus a little for each hit (later
    damage, crits). Owner: also the damage it would have done that we prevent,
    destroying it removes its next turn's threat (ship_threat_vp), crippling
    halves it, and a destroyed ship may explode among the ships near it
    (death_explosion_vp: good for us near enemies, bad near our own ships).
    Capital ships: the Poisson count of hull hits, each count valued by
    `hits_vp` (the thresholds it crosses and what it adds to the chance the
    next turn's fire finishes the job; no flat share a hit, owner)."""
    if target.ship_type != "escort":
        rem = max(1, target.hits_remaining)
        if mean_hits <= 0:
            return 0.0
        total, left = 0.0, 1.0
        for n in range(1, rem):
            q = poisson_pmf(mean_hits, n)
            total += q * hits_vp(target, gs, n)
            left -= q
        left -= poisson_pmf(mean_hits, 0)
        return total + max(0.0, left) * hits_vp(target, gs, rem)
    v = ship_value(target, gs)
    rem = max(1, target.hits_remaining)
    p_kill = poisson_at_least(mean_hits, rem)
    to_cripple = rem - target.hits_max // 2
    p_crip = 0.0 if target.is_crippled or to_cripple <= 0 else poisson_at_least(mean_hits, to_cripple)
    if target.ship_type == "escort":
        p_crip = 0.0              # escorts aren't crippled one by one (squadron VP, s.38)
    from .scenarios import kill_bonus_vp
    from .scenarios import cripple_bonus_vp
    crip_bonus = cripple_bonus_vp(gs, target)
    if crip_bonus and not target.damage_crippled:
        p_c = poisson_at_least(mean_hits, max(1, rem - target.hits_max // 2))
        crip_bonus *= max(p_c, p_kill)
    else:
        crip_bonus = 0.0
    partial = 0.0
    if rem > 1 and mean_hits > 0:
        # an escort's hits short of the kill: what they add to finishing it
        # off later (escort_hits_vp), not a flat share per hit (owner)
        pk = math.exp(-mean_hits)
        for k in range(1, rem):
            pk *= mean_hits / k
            partial += pk * escort_hits_vp(target, gs, k)
    v_kill = escort_kill_vp(target, gs) if target.ship_type == "escort" else v
    base = crip_bonus + (p_kill * (v_kill + kill_bonus_vp(gs, target))
                         + max(0.0, p_crip - p_kill) * v * 0.25 + partial)
    from .scenarios import admiral_crit_vp, admiral_bonus_vp
    per_crit = admiral_crit_vp(gs, target)
    if per_crit and target.ship_type != "escort":
        # Kill the Admiral: each hull hit short of the kill crits on a 6, and a
        # crit may smash the bridge (the admiral dies: the whole bonus)
        q = per_crit / admiral_bonus_vp(gs, target)
        p_bridge = 1.0 - math.exp(-min(mean_hits, rem - 1) * q / 6.0) if rem > 1 else 0.0
        base += (1.0 - p_kill) * p_bridge * admiral_bonus_vp(gs, target)
    if p_kill <= 0 and p_crip <= 0:
        return base
    threat = ship_threat_vp(target, gs)
    prevented = p_kill * threat + max(0.0, p_crip - p_kill) * 0.5 * threat
    boom = p_kill * death_explosion_vp(target, gs, _opponent(target.player)) if p_kill > 0.01 else 0.0
    return base + prevented + boom


def shot_vp(attacker: Ship, weapon: dict, target: Ship, gs, committed: float = 0.0) -> float:
    """Marginal expected VP of firing `weapon` at `target`, given `committed`
    expected hull hits already planned against it this phase (so the AI stops
    piling fire on a ship that is probably dead, and doesn't spread too thin)."""
    from .combat import expected_hits
    from .geometry import current_shields
    raw = expected_hits(attacker, weapon, target, gs)     # with column shifts
    if raw <= 0:
        return 0.0
    shields = current_shields(target, gs.get_blast_markers())
    # `committed` counts all expected hits planned so far; shields take the first
    # (E[max(0, H - shields)], H Poisson: a total averaging below the shields
    # still gets some through, `past_shields`)
    before = past_shields(committed, shields)
    after = past_shields(committed + raw, shields)
    alive = 1.0 - poisson_at_least(before, max(1, target.hits_remaining))
    # Bombardment cannons / killkannons crit on 4+ (crit_on): the extra crits
    # over the usual 6+ per hull hit, each at its value on the target's own
    # table (hit_and_run.critical_hit_value; it was "a crit ~ a hit")
    crit_on = weapon.get("crit_on", 6)
    crit_extra = 0.0
    if crit_on < 6 and target.ship_type != "escort":
        from .hit_and_run import critical_hit_value
        crit_extra = ((after - before) * ((7 - crit_on) / 6.0 - 1 / 6.0)
                      * critical_hit_value(target, gs, attacker.player) * alive)
    # (shields knocked down: the fleet's later shots this phase already see
    # them through `committed`, so no extra share for the hits they stopped)
    return damage_vp(target, gs, after) - damage_vp(target, gs, before) + crit_extra




def intercept_gain(gs, player: int, target: OrdnanceMarker, already: int = 0) -> float:
    """VP a fighter squadron saves by meeting `target` (s.19: both markers are
    removed). A torpedo salvo or a mine is one marker: the whole of its threat
    goes, however strong the salvo. A wave meets fighters one squadron at a
    time (s.25), lead first: the fighter removes only the squadron it meets
    (`already` fighters have taken the ones in front). Resilient craft save on
    4+, so they are worth half."""
    from .waves import members
    if target.wave_id:
        ms = members([OrdnanceMarker.from_dict(o) for o in gs.ordnance], target.wave_id)
        if already >= len(ms):
            return 0.0
        hit = ms[already]
    else:
        if already:
            return 0.0                       # one fighter is enough for one marker
        hit = target
    mine = [s for s in gs.get_ships() if s.player == player
            and not s.is_destroyed and not s.is_disengaged]
    best = 0.0
    for s in mine:
        h, _ = marker_hits(s, hit, (s.x, s.y), [(s.x, s.y)], mine, gs)
        best = max(best, h * value_per_hit(s, gs))
    if hit.resilient_save:
        best *= 0.5
    return best


def explosion_vp(centre, strength: int, gs, player: int, exclude_id: str = "") -> float:
    """Net expected VP for `player` of a standard explosion of `strength` 4+
    shots at `centre` (s.34): blast_vp with a warp implosion's model."""
    return blast_vp(centre, "warp", strength, gs, player, exclude_id)


def blast_vp(centre, kind: str, hits_max: int, gs, player: int, exclude_id: str = "") -> float:
    """Net expected VP for `player` of a dying ship's blast of `kind`
    (blast_kinds) at `centre`, the ship having `hits_max` starting hits (for
    "warp", the shots): every ship within the 3D6cm radius takes the hull hits
    blast_hull_pmf gives; enemy losses count for us, our own against us. Each
    count of hull hits by its exact value (hits_vp: the thresholds and the
    next turn's finishing chance)."""
    import math as _m
    from .geometry import current_shields
    total = 0.0
    bms = gs.get_blast_markers()
    for s in gs.get_ships():
        if s.id == exclude_id or s.is_destroyed or s.is_disengaged:
            continue
        d = _m.hypot(s.x - centre[0], s.y - centre[1])
        p_in = 1.0 - p_sum_at_most(3, max(0, _m.ceil(d) - 1))
        if p_in <= 0:
            continue
        pmf = ship_blast_pmf(kind, hits_max, centre, s, current_shields(s, bms))
        v = sum(q * hits_vp(s, gs, min(k, s.hits_remaining))
                for k, q in enumerate(pmf) if k > 0)
        if v <= 0:
            continue
        total += p_in * v * (1 if s.player != player else -1)
    return total


def hulk_shot_vp(hulk: Ship, gs, player: int) -> float:
    """Expected VP for `player` of putting at least one hit on an enemy hulk.
    It already scores as destroyed (s.38), so the value is the re-rolled
    Catastrophic Damage result (owner ruling): 9-11 plasma drive overload
    (half its starting hits as blast strength), 12 warp drive implosion (all of
    them), 7-8 a burning hulk that may blow up at its next re-roll (10 in 36,
    at half value), 2-6 a drifting hulk (nothing). Explosions hurt whoever is near:
    with our own ships close by, the value goes negative. Not counted: the
    Holding the Field points a removed hulk no longer gives. A Tyranid hulk
    re-rolls on its own table (Xenos p.107): 10-11 biological eruption, 12
    bio-plasma detonation, 8-9 death throes (a burning hulk), which explode 6
    in 36 (blast_vp)."""
    centre = (hulk.x, hulk.y)
    tyr = "tyranid" in (hulk.special_rules or [])
    if tyr:
        odds, p_burn = [(5 / 36, "eruption"), (1 / 36, "detonation")], 9 / 36
    else:
        odds, p_burn = [(9 / 36, "plasma"), (1 / 36, "warp")], 11 / 36
    now = sum(p * blast_vp(centre, kind, hulk.hits_max, gs, player, hulk.id)
              for p, kind in odds)
    # A new burning hulk re-rolls in its next movement phase (explodes as
    # often as now); half value, as ships will have moved by then
    p_boom = sum(p for p, _ in odds)
    later = 0.0 if hulk.status == "burning_hulk" else p_burn * p_boom * 0.5 * (now / p_boom)
    return now + later


def _poisson_at_least(lam: float, k: int) -> float:
    """P(X >= k) for X ~ Poisson(lam)."""
    import math as _m
    if k <= 0:
        return 1.0
    if lam <= 0:
        return 0.0
    term, cdf = _m.exp(-lam), 0.0
    for i in range(k):
        cdf += term
        term *= lam / (i + 1)
    return max(0.0, 1.0 - cdf)


def _mount_bears(e: Ship, w: dict, t: Ship) -> bool:
    """Could enemy `e`'s weapon `w` fire at `t` in its next turn? In range +
    its move, and facing: a port broadside (arcs left only) covers ships on its
    left side, a starboard one ships on its right (turning can swing a
    broadside across that whole side, but not onto the other one); other
    mounts count within their arc after a turn of up to its turn angle."""
    import math as _m
    from .combat import check_weapon_in_arc
    from .combat import night_shield_extra
    from .star_forts import hidden_from
    if hidden_from(t, e.x, e.y):
        return False             # a star fort quadrant facing away / the basilica
    if _m.hypot(e.x - t.x, e.y - t.y) + night_shield_extra(e, t) > \
            (w.get("range_cm") or 0) + (e.speed or 0):
        return False
    arcs = w.get("arcs") or []
    h = _m.radians(e.heading)
    cross = _m.cos(h) * (t.y - e.y) - _m.sin(h) * (t.x - e.x)
    if arcs == ["left"]:
        return cross > 0
    if arcs == ["right"]:
        return cross < 0
    turn = e.turn_angle or 0
    for dh in (0, -turn, turn):
        turned = e if not dh else _dc_replace(e, heading=(e.heading + dh) % 360)
        if check_weapon_in_arc(turned, w, t.x, t.y):
            return True
    return False


def mount_hits(e: Ship, w: dict, t: Ship) -> float:
    """Expected hits of enemy `e`'s battery / lance mount `w` on `t` as it
    stands (its position and heading): batteries on the real Gunnery table
    (`battery_hits`, To do 30: the aspect, the Armour facing `e` would hit,
    holofield / shadowfield shifts; To do 8 a: a 6+ prow really is safer than a
    5+ side); lances by their own rules (`combat.lance_expected`: phantom
    lances, pulsars, bio-plasma, zzapp gunz, holofield / shadowfield saves). A
    crippled `e` fires at half strength."""
    f = 1.0 if w.get("warp_cannon") else hull_save_factor(t)
    from .necrons import veil_hidden
    if veil_hidden(t):
        f *= p_sum_at_most(2, max(0, min(10, e.leadership or 0)))   # its target priority test
    if w.get("weapon_type") == "lance":
        # each faction's lance rules, the holofield / shadowfield saves
        # (combat.lance_expected, next turn's shot: crippling halves it)
        from .combat import lance_expected
        return lance_expected(e, w, t, now=False)[0] * f
    from .necrons import tesla_share_weapon
    return battery_hits(e, tesla_share_weapon(e, w), t) * f   # Tesla: one arc's share


def mount_bypass(e: Ship, w: dict, t: Ship) -> float:
    """The part of mount_hits that bypasses shields (Tyranid bio-plasma,
    Necron particle whips' 6s)."""
    if w.get("weapon_type") != "lance":
        return 0.0
    from .combat import lance_expected
    return lance_expected(e, w, t, now=False)[1] * (
        1.0 if w.get("warp_cannon") else hull_save_factor(t))


def hull_save_factor(t: Ship) -> float:
    """The share of hits that get past a hull save the ship always has: a
    Necron reactive hull ("RH 4+": a save on 4+, 2+ when braced) or Tyranid
    bonded exo-plating (4+). 1 for everyone else. (Brace's own 4+ is priced
    separately, `ai_player.brace_value`.)"""
    rules = t.special_rules or []
    rh = next((int(r.split(":")[1]) for r in rules if r.startswith("reactive_hull:")), None)
    if rh is not None:
        need = 2 if t.special_order == "brace_for_impact" else rh
        return (need - 1) / 6.0
    if "bonded_exo_plating" in rules:
        return 0.5
    return 1.0


def enemy_fire_plan(gs, player: int, exclude: str = "", moved: Optional[Ship] = None) -> dict:
    """Where the enemy's guns are expected to go in its next turn, assuming it
    focuses fire (owner: optimal play concentrates, it doesn't split): each
    enemy battery / lance mount goes wholly to the ship of `player` it adds the
    most expected VP against (`_mount_bears`; batteries on the Gunnery table, 0.5 a
    lance, scaled to the Armour facing it would hit, mount_hits; that enemy
    ship's first mount on a target loses the target's shields), given the
    hits already planned on it: value per hit up to the
    hits it has left, plus half its value times P(those hits finish it).
    Biggest mounts are placed first. Returns {ship id: expected hits}.
    `exclude`: a ship of ours taken off the table (it disengages), so the
    guns that would have gone to it pick other targets. `moved`: a copy of one
    of our ships somewhere else, in its place (where it could be after its move)."""
    from .geometry import current_shields
    bms = gs.get_blast_markers()
    ours = [(moved if moved is not None and s.id == moved.id else s) for s in gs.get_ships()
            if s.player == player and not s.is_destroyed and not s.is_disengaged
            and s.id != exclude]
    planned = {t.id: 0.0 for t in ours}
    shields = {t.id: current_shields(t, bms) for t in ours}
    firing = set()                     # (enemy id, target id) pairs already shooting

    def value(t, h):
        # h expected hull hits by their value (damage_vp: the thresholds and
        # the finishing chance after this turn of fire; it was a flat share a
        # hit and half the ship for a kill)
        _NEXT_TURN_GUARD.on = True
        try:
            return damage_vp(t, gs, h)
        finally:
            _NEXT_TURN_GUARD.on = False
    mounts = []
    for e in gs.get_ships():
        if e.player == player or e.is_destroyed or e.is_disengaged:
            continue
        for w in e.weapons:
            wt = w.get("weapon_type")
            if wt not in ("battery", "lance"):
                continue
            h = (w.get("strength") or 0) * (lance_p(w) if wt == "lance" else BATTERY_HITS_PER_FP)
            if h > 0:
                mounts.append((h, e, w))
    mounts.sort(key=lambda m: -m[0])
    for _h, e, w in mounts:
        best, best_t, best_dh = (-1.0, 0.0), None, 0.0
        for t in ours:
            if not _mount_bears(e, w, t):
                continue
            h = mount_hits(e, w, t)          # on the Armour facing it would hit
            byp = mount_bypass(e, w, t)
            dh = h if (e.id, t.id) in firing else past_shields(h - byp, shields[t.id]) + byp
            gain = value(t, planned[t.id] + dh) - value(t, planned[t.id])
            # a mount that bears fires at something: by VP, ties (nothing to
            # gain anywhere) by the hull hits it would do
            if (gain, dh) > best:
                best, best_t, best_dh = (gain, dh), t, dh
        if best_t is not None:
            if (e.id, best_t.id) not in firing:
                firing.add((e.id, best_t.id))
            planned[best_t.id] += best_dh
    return planned


def shifted_fire_loss(ship: Ship, gs) -> float:
    """Expected VP the rest of `ship`'s fleet loses in the enemy's next turn
    if `ship` leaves the table: the enemy's guns that would have fired at it
    pick other targets (enemy_fire_plan with and without it; each ship's
    hits valued by damage_vp, as the plan values them)."""
    with_it = enemy_fire_plan(gs, ship.player)
    without = enemy_fire_plan(gs, ship.player, exclude=ship.id)
    _NEXT_TURN_GUARD.on = True
    try:
        out = 0.0
        for t in gs.get_ships():
            if t.id == ship.id or t.id not in without:
                continue
            a, b = with_it.get(t.id, 0.0), without[t.id]
            if b > a + 1e-9:
                out += damage_vp(t, gs, b) - damage_vp(t, gs, a)
        return max(0.0, out)
    finally:
        _NEXT_TURN_GUARD.on = False


def incoming_hits(ship: Ship, gs) -> float:
    """Expected hits the enemy's guns put on `ship` in their next turn when it
    focuses fire (enemy_fire_plan). An enemy between two of our ships can
    turn port guns on one and starboard guns on the other, never both on one
    (owner)."""
    return enemy_fire_plan(gs, ship.player).get(ship.id, 0.0)


# ── Risk preference (owner, To do 2) ─────────────────────────────────────────
# With a turn limit the AI plays for the win, not for expected VP: behind
# with few turns left it gambles, ahead it plays safe. Choices with uncertain
# outcomes are compared by their certainty equivalent: the sure VP change
# worth the same chance of winning (the expert search uses the same spread,
# lookahead_ai.win_score).

def outcome_sigma(turns_left: int, mean_value: float, activity: float,
                  total_pts: float) -> float:
    """Spread of the final VP margin from the fighting still to come: a turn's
    swing is lumpy (a ship of value V dies or it doesn't: variance about V x
    its expected VP), so variance ~ turns left x mean ship value x both sides'
    expected VP a turn (`activity`), floored at 2% of the points on the table
    (the dice never vanish)."""
    sigma = math.sqrt(max(0, turns_left) * max(0.0, mean_value) * max(0.0, activity))
    return max(sigma, 0.02 * (total_pts or 1))


def game_risk(gs, player: int):
    """(margin, sigma) for `player` with a turn limit, else None: the VP margin
    so far (victory_points, s.38) and the spread of the turns left
    (outcome_sigma, activity from both fleets' expected hits next shooting
    phase at each target's value per hit)."""
    limit = getattr(gs, "turn_limit", None)
    if not limit:
        return None
    # cached on the game state alone (table_key, plus what victory points
    # read beyond the ships): every risk-adjusted value asks it, a Brace
    # several times, and it sums both fleets' fire
    key = (table_key(gs), player, repr(getattr(gs, "slave_vp", None)),
           repr(getattr(gs, "kill_credit", None)),
           # scenario points change in place (the stamp sees only the dict)
           repr(getattr(gs, "scenario_state", None)))
    cache = gs.__dict__.setdefault("_game_risk_cache", {})
    if key in cache:
        return cache[key]
    if len(cache) > 500:
        cache.clear()
    val = _game_risk(gs, player, limit)
    cache[key] = val
    return val


def _game_risk(gs, player: int, limit):
    from .victory_points import calculate_victory_points
    vp = calculate_victory_points(gs)
    enemy = 3 - player
    margin = vp[player]["total"] - vp[enemy]["total"]
    from .scenarios import scenario_margin_vp
    margin += scenario_margin_vp(gs, player)     # e.g. Domination points (To do 2)
    ships = [s for s in gs.get_ships() if not s.is_destroyed and not s.is_disengaged]
    total = sum(s.points_value or 0 for s in gs.get_ships()) or 1
    mean_value = (sum(s.points_value or 0 for s in ships) / len(ships)) if ships else 0.0
    by_id = {s.id: s for s in ships}
    activity = 0.0
    for side in (player, enemy):
        for sid, hits in fleet_hits_on(gs, side).items():
            t = by_id.get(sid)
            if t is not None:
                activity += hits * value_per_hit(t, gs)
    turns_left = max(0, limit - gs.turn_number + 1)
    return margin, outcome_sigma(turns_left, mean_value, activity, total)


def certainty_equivalent(gs, player: int, outcomes) -> float:
    """The sure VP change worth the same as a gamble `outcomes` [(chance, VP
    change for `player`)], given the game state: its expected value without a
    turn limit; with one, the VP change d with P(win | margin + d) equal to the
    gamble's expected chance of winning (normal approximation, game_risk).
    Behind, a gamble is worth more than its average; ahead, less."""
    ev = sum(p * d for p, d in outcomes)
    risk = game_risk(gs, player)
    if risk is None:
        return ev
    from statistics import NormalDist
    margin, sigma = risk
    nd = NormalDist()
    total_p = sum(p for p, _d in outcomes) or 1.0
    win = sum(p * nd.cdf((margin + d) / sigma) for p, d in outcomes) / total_p
    win = min(1 - 1e-12, max(1e-12, win))
    return sigma * nd.inv_cdf(win) - margin


def retreat_incoming_hits(ship: Ship, gs) -> float:
    """`incoming_hits` after the ship's best withdrawing move this turn: a full
    move (its normal speed) straight ahead, or turning its full turn angle
    left or right after its minimum distance before turning (s.10); Eldar
    (MMS) their two turn-and-move legs at their facing's speed; kept on its
    table; the least of those and where it stands. A pure function of the
    state (the moved copies are never written back: `enemy_fire_plan(moved=)`)."""
    from .movement import get_effective_speed, turn_distance
    from .low_orbit import bounds_for
    now = incoming_hits(ship, gs)
    foes = [e for e in gs.get_ships() if e.player != ship.player and not e.is_destroyed
            and not e.is_disengaged and e.status == "active"]
    if not foes or "immobile" in (ship.special_rules or []):
        return now
    reach = get_effective_speed(ship, "")[1]
    if reach <= 0:
        return now
    td = min(reach, turn_distance(ship, ""))
    ta = ship.turn_angle or 0
    r = ship.base_radius
    x0, y0, x1, y1 = bounds_for(ship.y, gs.table_width, gs.table_height)
    from . import eldar
    speeds = eldar.ship_speeds(ship) if "eldar_mms" in (ship.special_rules or []) else None
    ends = []
    turns = (0.0, ta, -ta) if ta else (0.0,)
    if speeds:
        # Eldar (MMS): two moves, each a turn on the spot then a move at the
        # speed its new facing to the sunward edge gives (the second move
        # comes before the enemy's turn)
        edge = eldar.sunward_edge()
        for t1 in turns:
            for t2 in turns:
                h, x, y = (ship.heading or 0.0), ship.x, ship.y
                for t in (t1, t2):
                    h = (h + t) % 360.0
                    d = eldar.speed_for(speeds, h, edge)
                    x += d * math.cos(math.radians(h))
                    y += d * math.sin(math.radians(h))
                ends.append((x, y, h))
    else:
        for turn in turns:
            h0 = math.radians(ship.heading or 0.0)
            x = ship.x + td * math.cos(h0)
            y = ship.y + td * math.sin(h0)
            h1 = h0 + math.radians(turn)
            ends.append((x + (reach - td) * math.cos(h1), y + (reach - td) * math.sin(h1),
                         math.degrees(h1) % 360.0))
    best = now
    for x, y, h in ends:
        x = min(x1 - r, max(x0 + r, x))
        y = min(y1 - r, max(y0 + r, y))
        moved = _dc_replace(ship, x=x, y=y, heading=h)
        best = min(best, enemy_fire_plan(gs, ship.player, moved=moved).get(ship.id, 0.0))
    return best


def disengage_gain(ship: Ship, gs, ld: int, contribution: float,
                   fire_outcomes=None) -> float:
    """Expected VP gained by trying to disengage now (s.37, VP s.38) instead of
    fighting on for another turn. Staying risks the enemy's next turn
    (incoming_hits as a Poisson count): destroyed -> the full value, newly
    crippled -> 25%. Leaving concedes 10% (25% if crippled, which a crippled
    ship concedes anyway). Either way the ship's guns are lost this turn (a
    failed test also forbids firing), worth `contribution`.
    Leaving also moves the enemy's guns onto the rest of the fleet
    (`shifted_fire_loss`), counted with the VP conceded.
    gain = P(pass) x (risk avoided - extra VP conceded) - contribution. With a
    turn limit the risk is the certainty equivalent of staying (owner: play
    for the win; certainty_equivalent)."""
    v = ship_value(ship, gs)
    # VP terms by damage only: a Necron capital ship conserving power counts as
    # crippled for everything but scoring (`Ship.damage_crippled`, update 59)
    crippled = ship.damage_crippled
    # Staying isn't standing still: a ship that doesn't leave still makes its
    # move, so the risk of staying is the enemy's fire after its best
    # withdrawing move (or where it stands, if less): the Eldar leaving bug,
    # fast, fragile ships priced at the enemy's whole fleet where they stood
    # fled the table in turns 3-5
    lam = retreat_incoming_hits(ship, gs)
    left = max(1, ship.hits_remaining)
    p_kill = _poisson_at_least(lam, left)
    from .scenarios import kill_bonus_vp, warp_loss_chance
    bonus = kill_bonus_vp(gs, ship)
    risk = p_kill * (v * (0.75 if crippled else 1.0) + bonus)
    if not crippled:
        to_cripple = left - ship.hits_max // 2
        if to_cripple > 0:
            risk += max(0.0, _poisson_at_least(lam, to_cripple) - p_kill) * 0.25 * v
    extra = 0.0 if crippled else 0.10 * v
    from .dark_eldar import greed_binds
    if greed_binds(gs, ship):
        extra = v                          # Insatiable Greed: leaving counts destroyed
    # The enemy's guns don't go away with the ship: those that would have
    # fired at it pick other targets in its fleet (owner: values from the
    # rules; it was counted as risk avoided outright)
    shifted = shifted_fire_loss(ship, gs)
    extra += shifted
    # Warp Storm: a ship that leaves may be lost in the warp at the end (the
    # full value instead of the 10% / 25% it concedes)
    q_warp = warp_loss_chance(gs, ship)
    extra += q_warp * v * (0.75 if crippled else 0.90)
    # Kill the Admiral (owner): a flagship that leaves the table loses the
    # admiral, and the game, as surely as one destroyed
    from .scenarios import admiral_bonus_vp
    extra += admiral_bonus_vp(gs, ship)
    p_pass = p_sum_at_most(2, ld) if ld > 1 else 0.0
    if "necron" in ship.special_rules:
        p_pass = 1.0                       # Without a Trace: no test needed
    from .movement import sirens_summon
    if sirens_summon(ship, gs):
        p_pass = 0.0                       # Siren's Summon: no Leadership tests
    esc = _remastered_escort_terms(ship, gs, lam)
    if esc is not None:
        # Remastered escort VP (p.121): staying risks VP only if the whole
        # squadron dies; leaving concedes 25% of the squadron (crippled) or 10%
        p_wipe, v_sq, crippled = esc
        risk = p_wipe * v_sq
        extra = (0.25 if crippled else 0.10) * v_sq
        if not crippled and greed_binds(gs, ship):
            extra = v_sq                   # Insatiable Greed
        extra += shifted
        if getattr(gs, "turn_limit", None):
            fire = fire_outcomes or [(1.0, contribution)]
            dmg = [(p_wipe, -v_sq), (1 - p_wipe, 0.0)]
            stay = certainty_equivalent(gs, ship.player,
                                        [(q1 * q2, d1 + d2) for q1, d1 in dmg for q2, d2 in fire])
            go = certainty_equivalent(gs, ship.player,
                                      [(p_pass, -extra)] + [((1 - p_pass) * q, d) for q, d in dmg])
            return go - stay
        return p_pass * (risk - extra) - contribution
    if getattr(gs, "turn_limit", None):
        # Owner: play for the win. Staying is a gamble (destroyed, crippled or
        # untouched), leaving a sure loss: compared by certainty equivalent,
        # so a fleet behind near the end fights on and one ahead leaves.
        p_crip = 0.0
        if not crippled and left - ship.hits_max // 2 > 0:
            p_crip = max(0.0, _poisson_at_least(lam, left - ship.hits_max // 2) - p_kill)
        loss_kill = v * (0.75 if crippled else 1.0) + bonus
        dmg = [(p_kill, -loss_kill), (p_crip, -0.25 * v), (1 - p_kill - p_crip, 0.0)]
        # The guns given up are a gamble too (To do 2): staying is both
        # gambles together; trying gives a sure -extra on a pass and the damage
        # without firing on a failure (a failed test forbids firing, s.37)
        fire = fire_outcomes or [(1.0, contribution)]
        stay = certainty_equivalent(gs, ship.player,
                                    [(q1 * q2, d1 + d2) for q1, d1 in dmg for q2, d2 in fire])
        go = certainty_equivalent(gs, ship.player,
                                  [(p_pass, -extra)] + [((1 - p_pass) * q, d) for q, d in dmg])
        return go - stay
    return p_pass * (risk - extra) - contribution


def _remastered_escort_terms(ship: Ship, gs, lam: float):
    """(P(the whole squadron dies next enemy turn), the squadron's value,
    crippled?) for an escort in a squadron under the Remastered escort VP
    option, else None. Each surviving member dies with the chance this ship
    does (`lam` hits on it; independence assumed)."""
    if not getattr(gs, "rule_remastered_escort_vp", False) or ship.ship_type != "escort" \
            or not ship.squadron_id:
        return None
    sq = [s for s in gs.get_ships() if s.squadron_id == ship.squadron_id
          and s.player == ship.player]
    alive = [s for s in sq if not s.is_destroyed and not s.is_disengaged]
    dead = sum(1 for s in sq if s.is_destroyed or s.hits_remaining <= 0)
    p_one = _poisson_at_least(lam, max(1, ship.hits_remaining))
    v_sq = sum(ship_value(s, gs) for s in sq)
    return p_one ** max(1, len(alive)), v_sq, dead >= (len(sq) + 1) // 2


def added_vp(target: Ship, gs, committed: float, hits: float, shields: bool = True) -> float:
    """Expected VP that `hits` more hits add to a target that already has
    `committed` expected hits planned on it this phase: shields take the first
    hits (direct fire; ordnance ignores shields, s.11 / s.15: shields=False),
    then damage_vp's thresholds (destroy, cripple)."""
    from .geometry import current_shields
    sh = current_shields(target, gs.get_blast_markers()) if shields else 0
    before = past_shields(committed, sh)               # E[max(0, H - shields)]
    after = past_shields(committed + hits, sh)
    return damage_vp(target, gs, after) - damage_vp(target, gs, before)


class _OrdnanceRules:
    """Stand-in marker for turret_hit_on: the launcher's rules (Eldar stealth,
    Dark Eldar flickerfields) on a torpedo or craft."""
    def __init__(self, rules, kind="torpedo_standard"):
        self.special_rules = list(rules or [])
        self.ordnance_type = kind


def craft_turret_p(target: Ship, rules=None, gs=None) -> float:
    """Chance one of `target`'s turret dice destroys one of our attack craft
    (4+, Ork 5+, Eldar turrets +1; our Eldar stealth / Dark Eldar flickerfields
    +2, at most 6+; misses re-rolled by Tau tracking systems in range, with the
    game state)."""
    from .ordnance import turret_hit_on, turret_kill_p
    return turret_kill_p(target, turret_hit_on(target, _OrdnanceRules(rules, "bomber")), gs)


def torpedo_salvo_hits(strength: int, target: Ship, gs, from_xy, rules=None,
                       otype: str = "torpedo_standard") -> float:
    """Expected hits (torpedoes ignore shields) of a torpedo salvo of `strength` reaching
    `target`: its turrets (plus massed turrets) shoot torpedoes down first,
    each success one torpedo (Ork turrets 5+), then each torpedo hits its
    Armour facing the launcher's side."""
    return sum(k * q for k, q in enumerate(torpedo_salvo_pmf(strength, target, gs, from_xy,
                                                             rules, otype)))


def torpedo_threat_vp(ship: Ship, gs) -> float:
    """Expected VP the ship's torpedo launchers could take off its enemies next
    turn: each launcher at the enemy in its arc within its torpedoes' speed
    plus the ship's move where a salvo is worth most (`torpedo_salvo_hits`
    over every outcome of a random strength, `combat.strength_outcomes`; each
    hit by value_per_hit), counted like `ship_threat_vp`'s guns."""
    from .combat import check_weapon_in_arc, strength_outcomes
    foes = [t for t in gs.get_ships() if t.player != ship.player and not t.is_destroyed
            and not t.is_disengaged and t.status not in ("drifting_hulk", "burning_hulk")]
    total = 0.0
    for w in ship.weapons:
        if w.get("weapon_type") != "torpedo":
            continue
        reach = (w.get("torpedo_speed") or 30) + (ship.effective_speed or 0)
        best = 0.0
        for t in foes:
            if not check_weapon_in_arc(ship, w, t.x, t.y) or ship.distance_to(t) > reach:
                continue
            h = sum(p * torpedo_salvo_hits(v, t, gs, (ship.x, ship.y), ship.special_rules)
                    for v, p in strength_outcomes(w) if v > 0)
            best = max(best, h * value_per_hit(t, gs))
        total += best
    return total


def torpedo_salvo_pmf(strength: int, target: Ship, gs, from_xy, rules=None,
                      otype: str = "torpedo_standard") -> List[float]:
    """P(k hits), k = 0..strength, of a torpedo salvo reaching `target`, exact:
    the turret dice (plus massed turrets) each shoot one torpedo down on their
    roll, binomially, never more than the salvo; each torpedo left then hits
    its Armour facing the launcher's side (`torpedo_p_hit`: re-rolls, leech /
    plasma kinds), binomially."""
    from .ordnance import ordnance_turrets, get_massed_turret_bonus, turret_hit_on
    from .ordnance import turret_kill_p
    n = max(0, int(round(strength)))
    shots = ordnance_turrets(target, gs) + get_massed_turret_bonus(target, gs.get_ships())
    p_turret = turret_kill_p(target, turret_hit_on(target, _OrdnanceRules(rules)), gs)
    armour = target.armor_vs(*from_xy)
    if "mucous_membrane" in target.special_rules:
        armour = min(6, armour + 1)         # Tyranid Mucous Membrane
    ph = torpedo_p_hit(armour, rules, otype)
    out = [0.0] * (n + 1)
    for kills, qk in enumerate(binomial_pmf(max(0, int(shots)), p_turret)):
        left = max(0, n - kills)
        for h, qh in enumerate(binomial_pmf(left, ph)):
            out[h] += qk * qh
    return out


def strike_group_hits(n_fighters: int, n_bombers: int, target: Ship, gs,
                      f_save: int = 0, b_save: int = 0, extra_cap: int = 0,
                      b_reroll: bool = False) -> float:
    """Expected bomber hits of a wave on `target` (waves.wave_split_value with
    the target's turrets, massed turrets, CAP (+ `extra_cap` interceptors met
    on the way) and Armour)."""
    from .waves import wave_plan_inputs, wave_split_value
    inp = wave_plan_inputs(target, gs)
    p = (7 - (5 if inp.get("ork") else 4)) / 6.0
    t = inp["turrets"]
    return wave_split_value(n_fighters, n_bombers, t, t + inp["massed"],
                            inp["cap"] + extra_cap, inp["armour"], p, f_save, b_save,
                            inp["cap_save"], b_reroll=b_reroll)


def split_wave_survival(shots, groups: int = 2) -> list:
    """Chance each of `groups` waves survives the enemy guns on the way
    (strike_timeline "shots": one weapon's weighted dice in one shooting
    phase). One hit removes a whole wave (s.25), but each weapon fires at one
    marker, so splitting spreads the shots: the biggest go one to each wave in
    turn (the enemy shares its fire to remove as much as it can)."""
    load = [0.0] * max(1, groups)
    for n in sorted(shots or [], reverse=True):
        i = min(range(len(load)), key=lambda g: load[g])
        load[i] += n
    return [(5 / 6) ** (d * ENEMY_FIRE_AT_WAVE) for d in load]


def interception_cases(tl: dict) -> list:
    """[(probability, extra interceptors)] a strike meets on the way, from its
    strike_timeline: the target's reactive CAP and other enemy carriers'
    launches (REACTIVE_CAP_WEIGHT), enemy fighters already flying
    (AIRBORNE_INTERCEPT_WEIGHT); every mix of the two. Each interceptor meets
    the wave's lead like CAP (s.19 / s.25)."""
    react = tl.get("reactive_cap", 0) + tl.get("reactive_intercept", 0)
    air = tl.get("airborne_intercept", 0)
    r_cases = ([(REACTIVE_CAP_WEIGHT, react), (1 - REACTIVE_CAP_WEIGHT, 0)]
               if react else [(1.0, 0)])
    a_cases = ([(AIRBORNE_INTERCEPT_WEIGHT, air), (1 - AIRBORNE_INTERCEPT_WEIGHT, 0)]
               if air else [(1.0, 0)])
    return [(pr * pa, er + ea) for pr, er in r_cases for pa, ea in a_cases]


# Owner: damage sooner beats damage later (the target can dodge, repair, be
# finished by something else or fire back meanwhile; an earlier kill silences
# its guns sooner). Each ordnance phase of delay costs this factor.
PHASE_DISCOUNT = 0.85


def phase_weight(k: int) -> float:
    """Weight of a hit k ordnance phases from now (0 = this phase): x
    PHASE_DISCOUNT per phase, and x LATER_TURN_WEIGHT from the next game turn
    on (k >= 2: where the target will be is a guess by then). E.g. 1, 0.85,
    0.36, 0.31: 2 hits on a side within reach (2 x 0.85) beat 3 on the rear
    after a loop two phases longer (3 x 0.31)."""
    return PHASE_DISCOUNT ** k * (LATER_TURN_WEIGHT if k >= 2 else 1.0)


def travel_discount(dist: float, speed: float) -> float:
    """Ordnance aimed further away is worth less: the target moves, more
    turrets, fighters and blast markers on the way. 1 within one move, x
    PHASE_DISCOUNT per extra move."""
    import math as _m
    moves = max(1, _m.ceil(dist / max(1.0, speed)))
    return PHASE_DISCOUNT ** (moves - 1)


def hull_hits_vp(target: Ship, gs, committed: float, hits: float) -> float:
    """`hits` more expected ordnance hits on `target` (shields don't stop
    ordnance, s.11 / s.15), after `committed`: what they add to `damage_vp`
    (the thresholds they cross and the next turn's finishing chance; owner:
    no flat share a hit, it was 0.8 of the ship's value a hit on top). The
    scale raids, bombers, crits' extra damage and fires are compared on."""
    return added_vp(target, gs, committed, hits, shields=False)


def plan_strike_targets(gs, player: int) -> dict:
    """Targets for `player`'s ship-attacking craft in flight (bombers, assault
    boats, multi-role craft; not on CAP), by expected VP with focus (owner):
    each wave (or lone squadron) goes to the enemy ship it adds the most to,
    counting what earlier groups are planned to do there, valued when it lands
    (strike_timeline: arrival phase, enemy guns on the way, the raid's repair
    window, every interception case on the way: reactive CAP and intercept,
    fighters already flying). Fighters in a wave follow it. Returns
    {marker id: target ship id}."""
    import math as _m
    from .models import OrdnanceMarker
    from .ordnance import craft_roles, attacks_ships
    from .waves import (expected_survivors, raid_squadron_value, bomber_squadron_value,
                        wave_plan_inputs, bombers_reroll)
    own = [OrdnanceMarker.from_dict(o) for o in gs.ordnance
           if o["owner_player"] == player and not o.get("cap_ship_id")]
    groups = {}
    for m in own:
        groups.setdefault(m.wave_id or m.id, []).append(m)
    enemies = [e for e in gs.get_ships() if e.player != player and not e.is_destroyed
               and not e.is_disengaged and e.status not in ("drifting_hulk", "burning_hulk")]
    plan, committed = {}, {}
    order = sorted(groups.values(), key=lambda g: -len(g))
    for g in order:
        if not any(attacks_ships(m.ordnance_type) for m in g):
            continue
        lead = g[0]
        speed = min((m.speed or 20) for m in g)
        f = sum(1 for m in g if craft_roles(m.ordnance_type) == ("fighter",))
        b = sum(1 for m in g if set(craft_roles(m.ordnance_type)) == {"bomber"})
        a = sum(1 for m in g if set(craft_roles(m.ordnance_type)) == {"assault_boat"})
        mr = [m for m in g if len(craft_roles(m.ordnance_type)) > 1
              and attacks_ships(m.ordnance_type)]
        best, best_t, best_hits = 0.0, None, 0.0
        for e in enemies:
            # Valued when it lands (To do 2): arrival phase, enemy guns on the way,
            # the raid's repair window; routes round obstacles (owner)
            route = best_route(lead.x, lead.y, e.x, e.y, gs, "craft", speed, target=e)
            d = _m.hypot(e.x - lead.x, e.y - lead.y) or 1.0
            tl = strike_timeline(lead.x, lead.y, speed, e, gs, player,
                                 max(1.0, route[2] / d), gs.active_player == player)
            if tl is None:
                continue
            if any("impaler" in (m.special_rules or []) for m in g):
                # Impalers are removed at the start of their owner's turn (lack
                # of fuel, Xenos p.5): in our ordnance phase they have this
                # one and the enemy's left, in the enemy's only that one
                if tl["phase"] > (1 if gs.active_player == player else 0):
                    continue
            c = committed.get(e.id, 0.0)
            # every interception case on the way: the target's reactive CAP,
            # other carriers' launches, fighters already flying (as planned
            # strikes, _strike_option)
            cases = interception_cases(tl)
            hits = v = 0.0
            if b:
                for w, ec in cases:
                    h = strike_group_hits(f, b, e, gs, extra_cap=ec,
                                          b_reroll=bombers_reroll(lead.special_rules))
                    hits += w * h
                    v += w * (hull_hits_vp(e, gs, c, h) if h else 0.0)
            if a or mr:
                inp = wave_plan_inputs(e, gs)
                p = craft_turret_p(e, lead.special_rules)
                n = a + len(mr)
                through = sum(w * expected_survivors(n, inp["turrets"] + inp["massed"],
                                                     inp["cap"] + ec, p) for w, ec in cases)
                per = raid_squadron_value(e, gs, player, lead.special_rules or [],
                                          end_phases=tl["end_phases"])
                if mr and getattr(gs, "rule_hit_and_run", True):
                    per_mr = max(per, bomber_squadron_value(e, gs))
                else:
                    per_mr = bomber_squadron_value(e, gs)
                v += through * ((a * per + len(mr) * per_mr) / max(1, n))
            v *= route[1] * tl["survival"] * phase_weight(tl["phase"])
            if v > best:
                best, best_t, best_hits = v, e, hits
        if best_t is None:
            continue
        committed[best_t.id] = committed.get(best_t.id, 0.0) + best_hits
        for m in g:
            plan[m.id] = best_t.id
    return plan


def _gun_hits(s: Ship, w: dict, e: Ship) -> float:
    """One battery / lance mount's expected hits on `e` from where both stand:
    batteries on the Gunnery table (`battery_hits`), lances 0.5 each (4+);
    crippled ships at half strength."""
    if w.get("weapon_type") == "lance":
        from .combat import lance_expected
        return lance_expected(s, w, e, now=False)[0]
    return battery_hits(s, w, e)


def fleet_hits_on(gs, player: int) -> Dict[str, float]:
    """Expected hits `player`'s batteries / lances in reach (range + the firing
    ship's move) could put on each enemy ship next shooting phase (batteries on the
    Gunnery table, `_gun_hits`; 0.5 a lance), before shields."""
    import math as _m
    ours = [s for s in gs.get_ships() if s.player == player
            and not s.is_destroyed and not s.is_disengaged]
    out = {}
    for e in gs.get_ships():
        if (e.player == player or e.is_destroyed or e.is_disengaged
                or e.status in ("drifting_hulk", "burning_hulk")):
            continue
        hits = 0.0
        for s in ours:
            d = _m.hypot(s.x - e.x, s.y - e.y) + _ns(s, e)      # Night Shields
            for w in s.weapons:
                wt = w.get("weapon_type")
                if wt not in ("battery", "lance") or d > (w.get("range_cm") or 0) + (s.speed or 0):
                    continue
                hits += _gun_hits(s, w, e)
        out[e.id] = hits
    return out


def explosion_position_vp(ship: Ship, x: float, y: float, gs, enemy_plan: Dict[str, float],
                          our_hits: Dict[str, float]) -> float:
    """Owner: catastrophic damage and positioning. Net expected VP of the ship
    ending its move at (x, y), from explosions alone:
      - risk: any other ship, friend or foe, that may be destroyed before our
        next move and blow up with this ship inside its 3D6cm radius (our ships
        at the hits the enemy can focus on them, enemy_fire_plan; enemies at
        half the hits our fleet can put on them, fleet_hits_on);
      - opportunity: this ship itself, if it is likely to be destroyed, blowing
        up among enemies (good) or friends (bad) (death_explosion_vp), so a
        wounded ship gains by hugging enemy ships and keeping away from its own.
    Escorts never explode."""
    import math as _m
    from .geometry import current_shields
    shields = current_shields(ship, gs.get_blast_markers())
    probe = ship if (ship.x, ship.y) == (x, y) else _dc_replace(ship, x=x, y=y)
    risk = 0.0
    for o in gs.get_ships():
        if o.id == ship.id or o.is_destroyed or o.is_disengaged:
            continue
        pp, pw = explosion_odds(o)
        if not pp and not pw:
            continue
        lam = enemy_plan.get(o.id, 0.0) if o.player == ship.player else 0.5 * our_hits.get(o.id, 0.0)
        pd = poisson_at_least(lam, max(1, o.hits_remaining))
        if pd <= 0.001:
            continue
        d = _m.hypot(o.x - x, o.y - y)
        p_in = 1.0 - p_sum_at_most(3, max(0, _m.ceil(d) - 1))
        if p_in <= 0:
            continue
        # each blast it may make (blast_kinds), exactly: the hull hits past
        # our shields (or not, for a bio-plasma detonation), capped at what
        # we have left, each count by its value (hits_vp)
        def hull_vp(kind):
            pmf = ship_blast_pmf(kind, o.hits_max, (o.x, o.y), probe, shields)
            return sum(q * hits_vp(ship, gs, min(k, ship.hits_remaining))
                       for k, q in enumerate(pmf) if k > 0)
        risk += pd * p_in * sum(p * hull_vp(kind) for p, kind in blast_kinds(o) if p)
    lam_me = enemy_plan.get(ship.id, 0.0)
    pd_me = poisson_at_least(lam_me, max(1, ship.hits_remaining))
    bonus = 0.0
    if pd_me > 0.01:
        bonus = pd_me * death_explosion_vp(ship, gs, ship.player, at=(x, y))
    return bonus - risk


def fleet_focus_targets(gs, player: int) -> list:
    """Enemy ships ranked for the fleet to concentrate on (owner: focus fire,
    easier targets first): for each enemy, the expected hits the fleet's
    batteries / lances could put on it next turn (within range + the firing
    ship's move; batteries on the Gunnery table, 0.5 a lance), and
    the VP those hits add through its shields and damage thresholds
    (added_vp). Easier (low Armour / shields) and damaged ships rank first.
    Returns [(VP, enemy ship), ...] best first."""
    import math as _m
    ours = [s for s in gs.get_ships() if s.player == player
            and not s.is_destroyed and not s.is_disengaged]
    ranked = []
    for e in gs.get_ships():
        if (e.player == player or e.is_destroyed or e.is_disengaged
                or e.status in ("drifting_hulk", "burning_hulk")):
            continue
        hits = 0.0
        for s in ours:
            d = _m.hypot(s.x - e.x, s.y - e.y) + _ns(s, e)      # Night Shields
            for w in s.weapons:
                wt = w.get("weapon_type")
                if wt not in ("battery", "lance") or d > (w.get("range_cm") or 0) + (s.speed or 0):
                    continue
                h = _gun_hits(s, w, e)
                hits += h
        if hits > 0:
            ranked.append((added_vp(e, gs, 0.0, hits), e))
    ranked.sort(key=lambda t: -t[0])
    return ranked


def _ship_hits_on(s: Ship, e: Ship) -> float:
    """Expected hits ship `s`'s batteries / lances could put on enemy `e` next
    turn (within range + its move), as fleet_focus_targets counts them."""
    import math as _m
    d = _m.hypot(s.x - e.x, s.y - e.y) + _ns(s, e)          # Night Shields
    hits = 0.0
    for w in s.weapons:
        wt = w.get("weapon_type")
        if wt not in ("battery", "lance") or d > (w.get("range_cm") or 0) + (s.speed or 0):
            continue
        hits += _gun_hits(s, w, e)
    return hits


def fleet_focus_assignment(gs, player: int) -> dict:
    """Several focus targets (owner: focus fire, easier targets first; To do 1):
    each of our ships is given the enemy where its guns add the most VP
    (added_vp, through shields and damage thresholds) on top of what the ships
    already given to that enemy are expected to do. Biggest batteries choose
    first, then every ship reconsiders once with the others fixed. So fire
    piles onto a ship near a threshold, and moves to a second target once the
    first is covered or out of a ship's reach. {ship id: enemy id}; ships that
    reach no enemy are left out (they plan against their nearest enemy)."""
    ours = [s for s in gs.get_ships() if s.player == player
            and not s.is_destroyed and not s.is_disengaged]
    foes = [e for e in gs.get_ships() if e.player != player and not e.is_destroyed
            and not e.is_disengaged and not e.is_hulk]
    contrib = {s.id: {e.id: h for e in foes for h in [_ship_hits_on(s, e)] if h > 0}
               for s in ours}
    by_id = {e.id: e for e in foes}
    order = sorted((s for s in ours if contrib[s.id]),
                   key=lambda s: -max(contrib[s.id].values()))
    assign, load = {}, {e.id: 0.0 for e in foes}

    def pick(sid):
        return max(contrib[sid], key=lambda eid: (
            added_vp(by_id[eid], gs, load[eid], contrib[sid][eid]), contrib[sid][eid]))
    for s in order:
        eid = pick(s.id)
        assign[s.id] = eid
        load[eid] += contrib[s.id][eid]
    for s in order:                       # one round of second thoughts
        old = assign[s.id]
        load[old] -= contrib[s.id][old]
        eid = pick(s.id)
        assign[s.id] = eid
        load[eid] += contrib[s.id][eid]
    return assign


def position_exposure_hits(ship: Ship, x: float, y: float, heading: float, gs) -> float:
    """Expected hits the enemy's guns could put on `ship` if it ended its move
    at (x, y) and the enemy focused on it: every enemy battery / lance mount
    that could bear there (_mount_bears), on the Armour facing it would hit at
    our end heading (mount_hits, To do 8 a), less its shields once per enemy
    (`past_shields`: a volley averaging below them still gets some through)."""
    from .geometry import current_shields
    moved = _dc_replace(ship, x=x, y=y, heading=heading)
    shields = current_shields(ship, gs.get_blast_markers())
    total = 0.0
    for e in gs.get_ships():
        if e.player == ship.player or e.is_destroyed or e.is_disengaged:
            continue
        bearing = [w for w in e.weapons if w.get("weapon_type") in ("battery", "lance")
                   and _mount_bears(e, w, moved)]
        hits = sum(mount_hits(e, w, moved) for w in bearing)
        bypass = sum(mount_bypass(e, w, moved) for w in bearing)   # never stopped by shields
        total += past_shields(hits - bypass, shields) + bypass   # E[max(0, H - shields)]
    return total


def ordnance_path_survival(x1: float, y1: float, x2: float, y2: float, gs,
                           kind: str = "torpedo") -> float:
    """Chance ordnance flying straight from (x1, y1) to (x2, y2) gets there,
    as the engine resolves it (ordnance.check_ordnance_vs_phenomena,
    check_ordnance_vs_blast; s.11 and Celestial Phenomena):
      torpedoes: a planet, asteroid field or warp rift on the way destroys
        them (they detonate on it); a gas / dust cloud on a 6; blast markers
        on a 6 (seeking torpedoes on 5+);
      attack craft ("craft"): an asteroid field or gas / dust cloud on a 6
        (dust: owner ruling), a warp rift outright, blast markers on a 6;
        planets don't harm them.
    Each kind of hazard is rolled once along the path (one test per move)."""
    from .los import _line_intersects_circle, _line_intersects_rect
    from .geometry import line_touches_trefoil
    p = 1.0
    for ph in gs.get_phenomena():
        t = ph.phenomenon_type
        if "planet" in t and ph.radius > 0:
            hit = _line_intersects_circle(x1, y1, x2, y2, ph.x, ph.y, ph.radius)
        else:
            hit = _line_intersects_rect(x1, y1, x2, y2, ph.x - ph.width / 2,
                                        ph.y - ph.height / 2, ph.x + ph.width / 2,
                                        ph.y + ph.height / 2)
        if not hit:
            continue
        if t == "warp_rift":
            return 0.0
        if kind == "craft":
            if t in ("asteroid_field", "gas_dust_cloud"):     # dust: owner ruling
                p *= 5 / 6
        else:
            if "planet" in t or t == "asteroid_field":
                return 0.0
            if t == "gas_dust_cloud":
                p *= 5 / 6
    if any(line_touches_trefoil(x1, y1, x2, y2, b.x, b.y, b.heading)
           for b in gs.get_blast_markers()):
        p *= (4 / 6) if kind == "seeking" else (5 / 6)
    return p


def _harmful_obstacles(x1, y1, x2, y2, gs, kind: str):
    """Obstacles on the segment that can destroy `kind` of ordnance, each as a
    list of detour waypoints just outside it (asteroid field / warp rift / dust
    corners, either side of a planet or blast marker)."""
    import math as _m
    from .los import _line_intersects_circle, _line_intersects_rect
    from .geometry import line_touches_trefoil, BLAST_MARKER_RADIUS_CM
    margin = 3.0
    dx, dy = x2 - x1, y2 - y1
    L = _m.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    out = []
    for ph in gs.get_phenomena():
        t = ph.phenomenon_type
        planet = "planet" in t and ph.radius > 0
        if kind == "craft" and t not in ("asteroid_field", "warp_rift", "gas_dust_cloud"):
            continue
        if kind != "craft" and not (planet or t in ("asteroid_field", "warp_rift",
                                                    "gas_dust_cloud")):
            continue
        if planet:
            if not _line_intersects_circle(x1, y1, x2, y2, ph.x, ph.y, ph.radius):
                continue
            r = ph.radius + margin
            out.append([(ph.x + nx * r, ph.y + ny * r), (ph.x - nx * r, ph.y - ny * r)])
        else:
            hw, hh = ph.width / 2, ph.height / 2
            if not _line_intersects_rect(x1, y1, x2, y2, ph.x - hw, ph.y - hh,
                                         ph.x + hw, ph.y + hh):
                continue
            out.append([(ph.x + sx * (hw + margin), ph.y + sy * (hh + margin))
                        for sx in (-1, 1) for sy in (-1, 1)])
    for b in gs.get_blast_markers():
        if line_touches_trefoil(x1, y1, x2, y2, b.x, b.y, b.heading):
            r = BLAST_MARKER_RADIUS_CM + margin
            out.append([(b.x + nx * r, b.y + ny * r), (b.x - nx * r, b.y - ny * r)])
    return out


def attack_survival(target, gs) -> float:
    """Chance ordnance survives the moment it attacks `target`, as
    ordnance_movement._resolve_ship_contacts rolls it: destroyed on a 6 when
    the target has Miasma of Pestilence (Nurgle boon: ordnance attacking it
    counts as passing through blast markers), or under the Modern / Remastered
    blast marker rules when the target is in contact with blast markers."""
    if target is None:
        return 1.0
    if "miasma" in (getattr(target, "special_rules", None) or []):
        return 5 / 6
    from .optional_rules import blast_rules, in_blast_contact
    if blast_rules() != "standard" and in_blast_contact(target, gs.get_blast_markers(),
                                                         gs.get_ships()):
        return 5 / 6
    return 1.0


def best_route(x1: float, y1: float, x2: float, y2: float, gs, kind: str = "craft",
               speed: float = 20.0, max_turn: float = None, target=None):
    """Owner: attack craft (and, within their turns, torpedoes that can turn)
    may fly round obstacles. The best of the straight line, detours via a
    waypoint just outside each harmful obstacle on it, and detours of those
    detours (an obstacle on either leg gets its own waypoints, so a field
    behind a field is flown round too: two waypoints at most), scored by
    ordnance_path_survival x travel_discount(length). Attack craft turn freely
    (max_turn None); turning torpedoes only where every turn is at most
    `max_turn` degrees; standard torpedoes pass max_turn=0 (straight only).
    Returns (value 0-1, survival, length, first waypoint or None); craft
    re-plan every move, so they follow the rest of the route as they go."""
    import math as _m
    at_target = attack_survival(target, gs)    # Miasma / blast contact at the target

    def score(pts):
        if max_turn is not None:
            for a, b, c in zip(pts, pts[1:], pts[2:]):
                h1 = _m.degrees(_m.atan2(b[1] - a[1], b[0] - a[0]))
                h2 = _m.degrees(_m.atan2(c[1] - b[1], c[0] - b[0]))
                if abs((h2 - h1 + 180) % 360 - 180) > max_turn:
                    return None
        surv, length = at_target, 0.0
        for a, b in zip(pts, pts[1:]):
            surv *= ordnance_path_survival(a[0], a[1], b[0], b[1], gs, kind)
            length += _m.hypot(b[0] - a[0], b[1] - a[1])
        return surv * travel_discount(length, speed), surv, length

    start, end = (x1, y1), (x2, y2)
    v, surv, length = score([start, end])
    best = (v, surv, length, None)
    if surv >= at_target or max_turn == 0:
        return best

    def waypoints(a, b):
        return [w for group in _harmful_obstacles(a[0], a[1], b[0], b[1], gs, kind)
                for w in group]
    for w1 in waypoints(start, end):
        routes = [[start, w1, end]]
        routes += [[start, w1, w2, end] for w2 in waypoints(w1, end)]
        routes += [[start, w0, w1, end] for w0 in waypoints(start, w1)]
        for pts in routes:
            r = score(pts)
            if r is not None and r[0] > best[0] + 1e-9:
                best = (r[0], r[1], r[2], pts[1])
    return best


# ── Leading torpedo targets (owner) ─────────────────────────────────────────
# A straight salvo moves its speed in our ordnance phase, sits there while the
# enemy moves (a ship moving into it is attacked, s.15) and moves again in the
# enemy's ordnance phase. Where the target can be by then follows from its
# movement rules (s.10: at least half speed, straight for 10cm (cruisers) /
# 15cm (battleships) / 0 (escorts) before its one turn; s.7: Burn Retros drops
# the minimum and the distance before turning, at most half speed; All Ahead
# Full adds 4D6cm, no turn).

TORP_CONTACT_HALF_W = 1.25        # half the torpedo marker's width (geometry)
# Chance a target that could dodge does (it has other aims too): judgement
DODGE_WEIGHT = 0.5
# A catch on the salvo's second turn counts at this weight: the target sees it
# coming and its course after this move is a guess (judgement)
LATER_TURN_WEIGHT = 0.5


def seg_first_contact(x0, y0, x1, y1, cx, cy, radius):
    """Fraction t in [0, 1] along (x0, y0)->(x1, y1) where a point first comes
    within `radius` of (cx, cy), or None."""
    dx, dy = x1 - x0, y1 - y0
    fx, fy = x0 - cx, y0 - cy
    a = dx * dx + dy * dy
    c = fx * fx + fy * fy - radius * radius
    if c <= 0:
        return 0.0
    if a <= 1e-12:
        return None
    b = 2 * (fx * dx + fy * dy)
    disc = b * b - 4 * a * c
    if disc < 0:
        return None
    t = (-b - disc ** 0.5) / (2 * a)
    return t if 0.0 <= t <= 1.0 else None


def path_touches(path, px, py, radius) -> bool:
    """True if the polyline `path` passes within `radius` of (px, py)."""
    if len(path) == 1:
        return (path[0][0] - px) ** 2 + (path[0][1] - py) ** 2 <= radius * radius
    return any(seg_first_contact(a[0], a[1], b[0], b[1], px, py, radius) is not None
               for a, b in zip(path, path[1:]))


def turn_distance(ship) -> float:
    """Straight distance before a turn (s.10): battleships 15cm, other capital
    ships (all cruisers) 10cm, escorts any point."""
    if ship.ship_type == "escort":
        return 0.0
    return 15.0 if ship.ship_type == "battleship" else 10.0


class _Path(list):
    """A sampled move: a polyline with a prior weight."""
    weight = 1.0


# Prior on a sampled normal move: holding course vs each of the four turns
# (judgement; owner: a receding target sits between closing and abeam, which
# needs ships to hold course more often than any one turn)
MOVE_TURN_WEIGHTS = (0.4, 0.15)


def enemy_move_samples(ship):
    """Polylines for `ship`'s next movement: (normal, dodge). Normal moves go
    half to full speed, turning up to its turn angle after its turning
    distance; dodges need a special order: Burn Retros (0 to half speed, turn
    at once) or All Ahead Full (straight, +4D6cm: five bands of the roll, `aaf_p`)."""
    import math as _m
    spd = ship.effective_speed or 0
    start = (ship.x, ship.y)
    if ship.is_hulk or spd <= 0:
        return [_Path([start])], []
    ta = getattr(ship, "turn_angle", 45) or 45
    dt = turn_distance(ship)

    def poly(dist, turn, turn_at):
        h = _m.radians(ship.heading)
        first = min(dist, turn_at)
        p1 = (ship.x + first * _m.cos(h), ship.y + first * _m.sin(h))
        rest = dist - first
        if rest <= 0:
            return _Path([start, p1])
        h2 = h + _m.radians(turn)
        return _Path([start, p1, (p1[0] + rest * _m.cos(h2), p1[1] + rest * _m.sin(h2))])
    normal = []
    for d in sorted({spd / 2.0, 0.75 * spd, float(spd)}):
        for turn in (-ta, -ta / 2.0, 0.0, ta / 2.0, ta):
            if turn and d <= dt:
                continue
            normal.append(poly(d, turn, dt))
            normal[-1].weight = MOVE_TURN_WEIGHTS[0 if not turn else 1]
    dodge = [poly(d, turn, 0.0) if d else _Path([start])
             for d in (0.0, spd / 4.0, spd / 2.0) for turn in (-ta, 0.0, ta)
             if d or not turn]
    # All Ahead Full: straight, +4D6cm, rolled after the order, so the dodge is
    # its spread, not its average: five bands of the 4D6 total, each at its
    # mean and with its probability (`aaf_p`; the users combine them into one
    # outcome, the player doesn't choose the roll)
    for extra, prob in AAF_BANDS:
        path = poly(spd + extra, 0.0, spd + extra)
        path.aaf_p = prob
        dodge.append(path)
    return normal, dodge


MINE_PHASES = 4      # ordnance phases a laid mine is followed (to the end of the next game turn)


def mine_value(x: float, y: float, gs, player: int, n: int = 1, phage: bool = False) -> float:
    """Expected VP of `n` mines laid at (x, y) by `player` (s.17, owner:
    computed, not half a hit): each moves exactly 10cm straight at the nearest
    enemy vessel in every ordnance phase (ours first, then the enemy's after
    its move, then ours again...), and attacks the ship it contacts at once,
    also a ship that moves into it: 8D6 against its Armour facing the mine,
    4D6 if one of its turrets hits (`mine_attack_dice`), shields ignored.
    The target's moves are `enemy_move_samples`' normal moves at their
    weights, its second move the same again; followed for MINE_PHASES
    ordnance phases, each contact at `phase_weight` (later is less likely and
    less certain); each mine's hits added after the earlier ones
    (`hull_hits_vp(committed=)`). Not counted: fighters removing it, the
    nearest enemy changing on the way, a contact beyond the horizon."""
    enemies = [e for e in gs.get_ships() if e.player != player and not e.is_destroyed
               and not e.is_disengaged and e.status == "active"]
    if not enemies or n <= 0:
        return 0.0
    t = min(enemies, key=lambda e: (math.hypot(e.x - x, e.y - y), e.id))
    r = t.base_radius + 1.0                          # contact: base + the marker's half width
    normal, _dodge = enemy_move_samples(t)
    tot_w = sum(pth.weight for pth in normal) or 1.0
    p_contact = [0.0] * MINE_PHASES
    for pth in normal:
        w = pth.weight / tot_w
        mx, my = x, y
        sx, sy = t.x, t.y
        ex, ey = pth[-1]
        dx, dy = ex - sx, ey - sy
        hit_k = None
        for k in range(MINE_PHASES):
            # the mine moves 10cm at the target (ours k even, the enemy's odd)
            d = math.hypot(sx - mx, sy - my)
            if d - r <= 10.0:
                hit_k = k
                break
            mx += (sx - mx) / d * 10.0
            my += (sy - my) / d * 10.0
            if k % 2 == 0:
                # the enemy moves before its ordnance phase: into the mine?
                nx, ny = sx + dx, sy + dy
                if _seg_dist(mx, my, sx, sy, nx, ny) <= r:
                    hit_k = k + 1
                    break
                sx, sy = nx, ny
        if hit_k is not None:
            p_contact[hit_k] += w
    hits = mine_attack_dice(t) * p_hit(t.armor_vs(x, y))
    reach = sum(phase_weight(k) * p for k, p in enumerate(p_contact))
    if phage:
        # Tyranid phage mines: each hull hit a Fire critical, not damage
        # (Xenos p.103): the exact number of hits over the dice, each count's
        # fires valued by the burn model (fire_value)
        dice_n = max(1, round(mine_attack_dice(t)))
        pmf = binomial_pmf(dice_n, p_hit(t.armor_vs(x, y)))
        per_mine = sum(q * fire_value(t, gs, k) for k, q in enumerate(pmf) if k)
        return n * reach * per_mine
    value = 0.0
    for i in range(n):
        value += reach * hull_hits_vp(t, gs, i * hits, hits)
    return value


def _aaf_bands():
    """(mean extra cm, probability) for 4D6 in five bands: 4-9, 10-12, 13-15,
    16-18, 19-24."""
    from itertools import product as _prod
    counts = {}
    for r in _prod(range(1, 7), repeat=4):
        counts[sum(r)] = counts.get(sum(r), 0) + 1
    out = []
    for lo, hi in ((4, 9), (10, 12), (13, 15), (16, 18), (19, 24)):
        n = sum(counts[v] for v in range(lo, hi + 1))
        mean = sum(v * counts[v] for v in range(lo, hi + 1)) / n
        out.append((mean, n / 6 ** 4))
    return out


AAF_BANDS = _aaf_bands()


def torpedo_path_survival(x1, y1, x2, y2, gs, kind: str = "torpedo",
                          half_w: float = TORP_CONTACT_HALF_W) -> float:
    """ordnance_path_survival for a torpedo marker's full width: the worst of
    its centre line and its two edges (a field the edge clips still stops it)."""
    import math as _m
    d = _m.hypot(x2 - x1, y2 - y1)
    if d <= 1e-9:
        return ordnance_path_survival(x1, y1, x2, y2, gs, kind)
    nx, ny = -(y2 - y1) / d * half_w, (x2 - x1) / d * half_w
    return min(ordnance_path_survival(x1 + ox, y1 + oy, x2 + ox, y2 + oy, gs, kind)
               for ox, oy in ((0.0, 0.0), (nx, ny), (-nx, -ny)))


# ── Armour-facing approaches for turning salvos (owner) ─────────────────────
# Tau missiles, Leadership-guided and boarding torpedoes can turn up to 45
# degrees at the start of each move after launch (s.16; Tau missiles every
# move), and roll against the Armour facing they hit. Firing off to the side
# or taking a detour so the salvo comes in on a weaker facing (abeam on most
# Imperial ships, the rear on Ork cruisers) can be worth the longer flight.

# Contact weight by ordnance phase from now: phase_weight (sooner is better)
APPROACH_TURN_STEPS = (-1.0, -0.5, 0.0, 0.5, 1.0)


def _predicted_positions(target, our_phase: bool):
    """Target copies at the start of each of the next four ordnance phases:
    its weighted mean end after each of its next moves (enemy_move_samples),
    facing along its course. If it is our ordnance phase it hasn't moved yet:
    [now, after 1 move, after 1 move, after 2 moves]; in the enemy's phase it
    already has: [now, now, after 1, after 1]."""
    import math as _m
    paths = enemy_move_samples(target)[0]
    wsum = sum(p.weight for p in paths) or 1.0
    ex = sum(p.weight * p[-1][0] for p in paths) / wsum
    ey = sum(p.weight * p[-1][1] for p in paths) / wsum
    mv = 0.75 * (target.effective_speed or 0)
    h = _m.radians(target.heading)
    e1 = _dc_replace(target, x=ex, y=ey)
    e2 = _dc_replace(target, x=ex + mv * _m.cos(h), y=ey + mv * _m.sin(h))
    return [target, e1, e1, e2] if our_phase else [target, target, e1, e1]


def approach_plan(x, y, heading, speed, target, gs, player, strength,
                  arc_half=45.0, turn_now=True, max_turn=45.0, p_turn=1.0,
                  our_phase=True, boarding=False, tau=False, friends=(),
                  committed=0.0, lengths=None, max_moves=4):
    """Best path for a salvo at (x, y) that can turn, against `target`: the
    first move's heading (within `arc_half` of `heading`; at launch the arc,
    in flight the 45-degree turn, `turn_now` False when it may not turn this
    phase), then a turn of up to `max_turn` at the start of each later move,
    four moves deep. Each path is followed to its first contact with the
    target where it will be (`_predicted_positions`); the hits roll against
    the Armour facing that contact (torpedoes use the facing they hit, s.15),
    after turrets. Friendly ships touched first take hits and cost their VP
    (owner: friendly fire is negative VP), except for boarding torpedoes.
    Value = VP x path survival x phase_weight (owner: sooner beats later;
    1, 0.85, 0.36, 0.31 by ordnance phase) x p_turn per turn made (Leadership-
    guided torpedoes test to turn) x 5/6 per later phase for Tau missiles
    (strength lost on 1s) x 1/2 for boarding torpedoes (raids, as marker_hits).
    `lengths`: move lengths to try (Tau missiles choose 20-40cm each move;
    others move their speed). `max_moves`: 1 for a torpedo bomber salvo,
    removed at the end of the phase it is fired in (s.21). Returns {"heading", "length" (the first move's),
    "value", "hits", "armour", "phase"} or None."""
    import math as _m
    positions = _predicted_positions(target, our_phase)
    rt = target.base_radius + TORP_CONTACT_HALF_W
    phase_w = tuple(phase_weight(k) for k in range(4))     # owner: sooner is better
    if turn_now:
        firsts = sorted({round(heading + arc_half * f, 1) for f in (-1, -2 / 3, -1 / 3, 0,
                                                                     1 / 3, 2 / 3, 1)})
        # also straight at where it is and where it will be
        for p in positions:
            bearing = _m.degrees(_m.atan2(p.y - y, p.x - x))
            diff = (bearing - heading + 180) % 360 - 180
            if abs(diff) <= arc_half:
                firsts.append(round(heading + diff, 1))
        firsts = sorted(set(firsts))
    else:
        firsts = [heading]
    best = None

    lengths = tuple(lengths or (speed,))

    max_len = max(lengths)
    mid_len = sorted(lengths)[len(lengths) // 2]

    def walk(px, py, h, k, turns, left, lost):
        # Full choice of move lengths on the first two moves; later ones (a
        # guess anyway) at the middle length, to keep the search small
        for ln in (lengths if k <= 1 else (mid_len,)):
            if k == 0:
                first_len[0] = ln
            step(px, py, h, k, turns, left, lost, ln)

    def step(px, py, h, k, turns, left, lost, ln):
        nonlocal best
        if k >= max_moves or left <= 0:
            return
        rad = _m.radians(h)
        qx, qy = px + ln * _m.cos(rad), py + ln * _m.sin(rad)
        surv = torpedo_path_survival(px, py, qx, qy, gs)
        tgt = positions[k]
        t_hit = seg_first_contact(px, py, qx, qy, tgt.x, tgt.y, rt)
        seq = []
        for f in friends:
            t = seg_first_contact(px, py, qx, qy, f.x, f.y, f.base_radius + TORP_CONTACT_HALF_W)
            if t is not None and (t_hit is None or t < t_hit):
                seq.append((t, f))
        for _t, f in sorted(seq, key=lambda c: c[0]):
            hh = left * p_hit(f.armor_vs(px, py))
            lost += added_vp(f, gs, 0.0, hh, shields=False)
            left -= hh
        if t_hit is not None and left > 0:
            if t_hit <= 1e-9 and k > 0:
                # The target moved onto the waiting salvo (s.15): it meets the
                # salvo with the side it was moving with, seen from where the
                # salvo sits as the target's base first touches it
                th = _m.radians(tgt.heading)
                tgt = _dc_replace(tgt, x=px - rt * _m.cos(th), y=py - rt * _m.sin(th))
                back = (px, py)
            else:
                cx, cy = px + (qx - px) * t_hit, py + (qy - py) * t_hit
                back = (cx - _m.cos(rad), cy - _m.sin(rad))   # just before contact
            arm = tgt.armor_vs(*back)
            s_eff = left * ((5 / 6) ** k if tau else 1.0)
            hits = torpedo_salvo_hits(s_eff, tgt, gs, back)
            v = added_vp(target, gs, committed, hits, shields=False)
            if boarding:
                v *= 0.5
            v = (v - lost) * surv_acc[0] * surv * phase_w[k] * (p_turn ** turns)
            # ties: the earlier hit, then the heading nearest the target's bearing
            dev = abs((first[0] - bearing0 + 180) % 360 - 180)
            key = (round(v, 6), -k, -dev)
            if best is None or key > best["_key"]:
                best = {"heading": first[0] % 360, "length": first_len[0], "value": v,
                        "hits": hits, "armour": arm, "phase": k, "_key": key}
            return
        if surv <= 0 or k + 1 >= max_moves:
            return                                   # dies on the way / out of moves
        nxt = positions[k + 1]
        if _m.hypot(nxt.x - qx, nxt.y - qy) > (max_moves - 1 - k) * max_len + rt:
            return                                   # can no longer reach it
        surv_acc[0] *= surv
        steps = APPROACH_TURN_STEPS if k == 0 else (-1.0, 0.0, 1.0)
        for f in (steps if max_turn > 0 else (0.0,)):
            d = f * max_turn
            walk(qx, qy, h + d, k + 1, turns + (1 if d else 0), left, lost)
        surv_acc[0] /= surv

    surv_acc = [1.0]
    first_len = [lengths[0]]
    bearing0 = _m.degrees(_m.atan2(target.y - y, target.x - x))
    for h0 in firsts:
        first = [h0]
        walk(x, y, h0, 0, 0, float(strength), 0.0)
    if best is not None:
        best.pop("_key", None)
    return best


def salvo_approach(marker, gs, target=None, our_phase=None):
    """approach_plan for a salvo already in flight (the AI's in-flight turn):
    a turn of up to 45 degrees now, Tau missiles 20-40cm a move, Leadership-
    guided salvos at the launcher's Ld odds per later turn. The target: the
    one given; else its planned target (marker.torp_target_id) while that is
    in play and the salvo can still reach it; else the enemy ship the salvo is
    worth most against with the turns it can actually make (each enemy
    through approach_plan, so one behind it or out of its 45-degree turns
    scores nothing). The plan carries "target" (its ship id). None if no
    enemy can be reached."""
    if target is not None:
        return _salvo_plan(marker, gs, target, our_phase)
    ships = [s for s in gs.get_ships() if not s.is_destroyed and not s.is_disengaged]
    enemies = [s for s in ships if s.player != marker.owner_player and not s.is_hulk]
    kept = next((s for s in enemies if s.id == getattr(marker, "torp_target_id", "")), None)
    if kept is not None:
        plan = _salvo_plan(marker, gs, kept, our_phase)
        if plan is not None and plan["value"] > 0:
            return plan
    best = None
    for e in enemies:
        if kept is not None and e.id == kept.id:
            continue
        plan = _salvo_plan(marker, gs, e, our_phase)
        if plan is not None and plan["value"] > 0 and (best is None
                                                       or plan["value"] > best["value"]):
            best = plan
    return best


def _salvo_plan(marker, gs, target, our_phase=None):
    """salvo_approach against one target."""
    from .ordnance import is_boarding_torpedo
    ships = [s for s in gs.get_ships() if not s.is_destroyed and not s.is_disengaged]
    if our_phase is None:
        our_phase = gs.active_player == marker.owner_player
    boarding = is_boarding_torpedo(marker)
    tau = marker.ordnance_type == "torpedo_guided"
    p_turn = 1.0
    if marker.ordnance_type == "torpedo_guided_ld":
        launcher = next((s for s in ships if s.id == marker.launched_by), None)
        if launcher is None:
            return None
        p_turn = p_sum_at_most(2, min(10, launcher.leadership or 8))
    friends = [] if boarding else [
        s for s in ships if s.player == marker.owner_player
        and s.id not in (marker.launch_exempt_ships or [])]
    plan = approach_plan(marker.x, marker.y, marker.heading, marker.speed or 30.0, target, gs,
                         marker.owner_player, marker.strength, arc_half=45.0,
                         p_turn=p_turn, our_phase=our_phase, boarding=boarding, tau=tau,
                         friends=friends, lengths=(20.0, 30.0, 40.0) if tau else None,
                         max_moves=1 if "limited_fuel" in (marker.special_rules or []) else 4)
    if plan is not None:
        plan["target"] = target.id
    return plan


# ── Strikes valued when they land (To do 2) ─────────────────────────────────
# Owner discussion (HANDOFF "Ordnance strike planning"): a strike is worth what
# it does when the wave arrives, discounted by how long that takes, after the
# losses on the way, with its crits valued at the right point in the turn.

# Chance the enemy spends a gun that could hit our wave on it rather than on
# one of our ships (judgement; it only does when that beats its ship shot)
ENEMY_FIRE_AT_WAVE = 0.5
# Chance a loaded enemy carrier puts its fighters on CAP for the target before
# our wave arrives, when it has an ordnance phase to do it in (judgement)
REACTIVE_CAP_WEIGHT = 0.5
# Chance enemy fighters already flying free go for our wave when they can
# reach it (they need no launch; as our own free fighters, 0.75: judgement)
AIRBORNE_INTERCEPT_WEIGHT = 0.75


def _positions_through(target, our_phase: bool, phases: int):
    """_predicted_positions extended to `phases` ordnance phases: after the
    second move the target keeps going along its course, a mean move per turn."""
    import math as _m
    pos = list(_predicted_positions(target, our_phase))
    mv = 0.75 * (target.effective_speed or 0)
    h = _m.radians(target.heading)
    while len(pos) < phases:
        last = pos[-1]
        # it moves before the enemy's ordnance phases: odd ones when it is our phase now
        moves = (len(pos) % 2 == 1) if our_phase else (len(pos) % 2 == 0)
        pos.append(_dc_replace(last, x=last.x + (mv * _m.cos(h) if moves else 0.0),
                                       y=last.y + (mv * _m.sin(h) if moves else 0.0)))
    return pos[:phases]


def strike_timeline(x: float, y: float, speed: float, target: Ship, gs, player: int,
                    route_ratio: float = 1.0, our_phase: bool = True, max_phases: int = 8):
    """When and how a wave launched from (x, y) at `speed` meets `target`:
    attack craft move in both players' ordnance phases (s.15), flying at the
    target where it will be (`_positions_through`), the route `route_ratio`
    times the straight line. Returns {"phase": k (0 = this ordnance phase),
    "end_phases": damage control phases a raid's crits face before the target
    next shoots (1 landing in our turn, 2 in the enemy's), "survival": the
    chance no enemy gun removes the wave on the way (s.25 / s.30: one hit, a
    6, removes the whole wave; batteries on the Ordnance column; each enemy
    shooting phase before arrival, from the enemy's predicted positions,
    weapons in range of the wave there, out of arc at half weight, x
    ENEMY_FIRE_AT_WAVE), "reactive_cap": fighter squadrons the target could
    put on CAP before arrival (its own loaded bays, when an enemy ordnance
    phase comes first), "reactive_intercept": fighter squadrons other loaded
    enemy carriers could launch at the waiting wave in an enemy ordnance phase
    up to arrival (owner: reactive intercept is a strategy too),
    "airborne_intercept": enemy fighters already flying free that could reach
    it by then}, or None if the wave can't reach it in `max_phases`."""
    import math as _m
    from .combat import ordnance_fire_dice, check_weapon_in_arc
    rt = target.base_radius
    tpos = _positions_through(target, our_phase, max_phases)
    k = None
    for j, p in enumerate(tpos):
        if _m.hypot(p.x - x, p.y - y) * route_ratio <= (j + 1) * speed + rt:
            k = j
            break
    if k is None:
        return None
    # Enemy shooting phases before arrival: after each of its moves, i.e. before
    # the enemy's ordnance phases (odd j when we launch in our own phase)
    enemy_js = [j for j in range(1, k + 1) if (j % 2 == 1) == our_phase]
    enemies = [e for e in gs.get_ships() if e.player != player and not e.is_destroyed
               and not e.is_disengaged and not e.is_hulk]
    epos = {e.id: _positions_through(e, our_phase, max(k + 1, 1)) for e in enemies}
    dice = 0.0
    shots = []          # one enemy weapon's shot in one shooting phase: weighted dice
    for j in enemy_js:
        p = tpos[j]
        d = _m.hypot(p.x - x, p.y - y) * route_ratio or 1.0
        f = min(1.0, j * speed / d)
        wx, wy = x + (p.x - x) * f, y + (p.y - y) * f     # where the wave waits
        for e in enemies:
            ep = epos[e.id][min(j, len(epos[e.id]) - 1)]
            for w in e.weapons:
                if w.get("weapon_type") not in ("battery", "lance"):
                    continue
                if _m.hypot(wx - ep.x, wy - ep.y) > (w.get("range_cm") or 0):
                    continue
                n = ordnance_fire_dice(ep, w, wx, wy, gs, w.get("strength") or 0)
                n *= (1.0 if check_weapon_in_arc(ep, w, wx, wy) else 0.5)
                dice += n
                if n > 0:
                    shots.append(n)
    survival = (5 / 6) ** (dice * ENEMY_FIRE_AT_WAVE)
    cap = 0
    # The enemy launches at the end of its shooting phase and moves its ordnance
    # first in its own ordnance phase (s.15), so arriving in its phase is too late
    enemy_ord_before = any((j % 2 == 1) == our_phase for j in range(0, k + 1))
    if enemy_ord_before and target.ordnance_loaded_craft:
        from .ordnance import craft_roles, craft_stats, bay_launch_capacity
        bays = [w for w in target.weapons if w.get("weapon_type") == "launch_bay"]
        if any("fighter" in craft_roles(craft_stats(ct, bays)[0])
               for w in bays for ct in w.get("craft_types", [])):
            cap = bay_launch_capacity(target, bays, None)[0]
    # Reactive intercept (owner: a strategy too): any other loaded enemy carrier
    # whose fighters can reach the waiting wave in an enemy ordnance phase up to
    # arrival launches them at it; each meets the wave's lead like CAP (s.19 /
    # s.25). Fighters move their speed in the phase they launch (s.15)
    from .ordnance import craft_roles, craft_stats, bay_launch_capacity
    intercept = 0
    for e in enemies:
        if e.id == target.id or not e.ordnance_loaded_craft:
            continue
        bays = [w for w in e.weapons if w.get("weapon_type") == "launch_bay"]
        fspeed = max((craft_stats(ct, bays)[1] or 0) for w in bays
                     for ct in w.get("craft_types", [])
                     if "fighter" in craft_roles(craft_stats(ct, bays)[0])) if any(
            "fighter" in craft_roles(craft_stats(ct, bays)[0])
            for w in bays for ct in w.get("craft_types", [])) else 0
        if not fspeed:
            continue
        for j in range(0, k + 1):
            if (j % 2 == 1) != our_phase:
                continue                       # not an enemy ordnance phase
            p = tpos[j]
            d = _m.hypot(p.x - x, p.y - y) * route_ratio or 1.0
            f = min(1.0, j * speed / d)
            wx, wy = x + (p.x - x) * f, y + (p.y - y) * f
            ep = epos[e.id][min(j, len(epos[e.id]) - 1)]
            if _m.hypot(wx - ep.x, wy - ep.y) <= fspeed:
                intercept += bay_launch_capacity(e, bays, None)[0]
                break
    # Enemy fighters already in flight (free, not on CAP) that can reach the
    # waiting wave by an enemy ordnance phase up to arrival: they move in every
    # ordnance phase (s.15) and need no launch (owner: enemy carriers' fighters
    # threaten our strikes; strike outside their umbrella)
    from .models import OrdnanceMarker
    airborne = 0
    for o in gs.ordnance:
        if o["owner_player"] == player or o.get("cap_ship_id"):
            continue
        m = OrdnanceMarker.from_dict(o)
        if "fighter" not in craft_roles(m.ordnance_type):
            continue
        for j in range(0, k + 1):
            if (j % 2 == 1) != our_phase:
                continue
            p = tpos[j]
            d = _m.hypot(p.x - x, p.y - y) * route_ratio or 1.0
            f = min(1.0, j * speed / d)
            wx, wy = x + (p.x - x) * f, y + (p.y - y) * f
            if _m.hypot(wx - m.x, wy - m.y) <= (m.speed or 20) * (j + 1):
                airborne += 1
                break
    landed_ours = (k % 2 == 0) == our_phase
    return {"phase": k, "end_phases": 1 if landed_ours else 2, "survival": survival,
            "shots": shots,
            "reactive_cap": cap, "reactive_intercept": intercept,
            "airborne_intercept": airborne}


# ── Coordinated strikes: the turret split (owner) ───────────────────────────
def turret_split_gain(target: Ship, gs, torp_strength: float, fighters: int, bombers: int,
                      f_save: int = 0, b_save: int = 0, from_xy=None) -> float:
    """Extra expected hits when a torpedo / missile salvo and an attack craft
    wave reach `target` in the same phase (owner; s.28): its turrets fire at
    attack craft or at torpedoes and mines in a phase, not both, so it saves
    them for whichever they would stop more of and the other gets through
    without shoot-down losses. Our gain is the smaller of the two turret
    savings. (Bombers' attacks are still reduced by turrets either way: only
    the shoot-down roll is blocked, owner ruling.) Ork turrets fire at
    everything (ork_turrets): no gain."""
    from .waves import wave_plan_inputs, wave_split_value
    if "ork_turrets" in target.special_rules or torp_strength <= 0 or bombers <= 0:
        return 0.0
    inp = wave_plan_inputs(target, gs)
    t, shots = inp["turrets"], inp["turrets"] + inp["massed"]
    if shots <= 0:
        return 0.0
    p = (7 - (5 if inp.get("ork") else 4)) / 6.0
    xy = from_xy or (target.x - 10.0, target.y)
    torp_full = torp_strength * p_hit(target.armor_vs(*xy))
    torp_saved = torp_full - torpedo_salvo_hits(torp_strength, target, gs, xy)
    craft_saved = (wave_split_value(fighters, bombers, t, 0, inp["cap"], inp["armour"], p,
                                    f_save, b_save, inp["cap_save"])
                   - wave_split_value(fighters, bombers, t, shots, inp["cap"], inp["armour"], p,
                                      f_save, b_save, inp["cap_save"]))
    return max(0.0, min(torp_saved, craft_saved))


# ── Firepower by range bracket (To do 8 f, owner) ───────────────────────────
# Owner: fight in the bracket where our guns beat theirs, fleet vs fleet and
# ship vs ship. 0-15cm is its own bracket mostly for Ork Heavy Gunz (and the
# Gunnery table's left shift), 45-60 for Chaos long guns, 60-150 for
# artillery such as the Nova Cannon (30cm minimum). The table is measured, not
# scripted: consumers (the range-band goal of To do 11 a, kiting in 8 c) read
# where our expected VP beats theirs.
RANGE_BRACKETS = ((0.0, 15.0), (15.0, 30.0), (30.0, 45.0), (45.0, 60.0), (60.0, 150.0))
_BRACKET_HEADINGS = tuple(range(0, 360, 45))


class _BareState:
    """Just enough game state for the Gunnery table's column shifts between
    two ships on an empty table (range shifts, no blast markers / terrain)."""
    def __init__(self, ships):
        self._ships = ships

    def get_blast_markers(self):
        return []

    def get_phenomena(self):
        return []

    def get_ships(self):
        return self._ships


def nova_expected_hits(dist: float, target: Ship, gs=None) -> float:
    """Expected hits of a Nova Cannon shot aimed at `target` `dist` away, as
    `combat.resolve_nova_cannon` resolves it: a direct hit (1 in 3 on the
    scatter die) puts the template on the target, D6 hits; otherwise it
    scatters 1D6 (to 45cm), 2D6 (to 60cm) or 3D6cm: D6 hits if the target's base
    still touches the centre hole, 1 if it touches the template. 0 outside
    30-150cm. Shields still stop the hits (owner ruling). A Dark Eldar target
    (with the game state): a shadowfield save against each hit (owner ruling,
    `rule_shadowfield_nova`), or with that switch off XR's +1D6cm scatter
    even on a 'Hit'."""
    from .dark_eldar import has_shadowfield, shadowfield_need_vs, p_shadowfield
    from .geometry import NOVA_CANNON_TEMPLATE_RADIUS_CM as TR, \
        NOVA_CANNON_CENTER_HOLE_RADIUS_CM as CR
    if dist < 30 or dist > 150:
        return 0.0
    n = 1 if dist <= 45 else 2 if dist <= 60 else 3
    r = target.base_radius

    def scattered(k):
        """Expected hits after a scatter of kD6cm (the direction is random,
        so only the distance matters)."""
        dist_p = {0: 1.0}
        for _ in range(k):
            nxt = {}
            for s, p in dist_p.items():
                for f in range(1, 7):
                    nxt[s + f] = nxt.get(s + f, 0.0) + p / 6.0
            dist_p = nxt
        centre = sum(p for s, p in dist_p.items() if s <= CR + r)
        edge = sum(p for s, p in dist_p.items() if CR + r < s <= TR + r)
        return centre * 3.5 + edge * 1.0
    if gs is not None and has_shadowfield(target):
        if getattr(gs, "rule_shadowfield_nova", True):
            keep = 1.0 - p_shadowfield(shadowfield_need_vs(gs, target, "nova"))
            return keep * ((1 / 3) * 3.5 + (2 / 3) * scattered(n))
        return (1 / 3) * scattered(1) + (2 / 3) * scattered(n + 1)     # XR
    return (1 / 3) * 3.5 + (2 / 3) * scattered(n)


def past_shields(lam: float, shields: int) -> float:
    """Expected hits past `shields` when the hits are a Poisson count with mean
    `lam`: E[max(0, H - shields)]. Shields stop the first hits each turn, but
    a ship whose average is below its target's shields still gets some through
    on the turns it rolls well."""
    s = max(0, int(shields or 0))
    if s == 0:
        return max(0.0, lam)
    if lam <= 0:
        return 0.0
    p = math.exp(-lam)
    short = 0.0
    for k in range(s):
        short += (s - k) * p
        p *= lam / (k + 1)
    return max(0.0, lam - s + short)


def ship_bracket_raw(a: Ship, b: Ship, dist: float, heading_b: float, heading_a: float) -> float:
    """Expected hits (before shields) of `a`'s direct fire on `b` at `dist`,
    `a` at the origin facing `heading_a`, `b` on its x axis facing `heading_b`:
    batteries on the real Gunnery table with its range shifts (and Ork Heavy
    Gunz' close value), lances 0.5, the Nova Cannon (nova_expected_hits; not
    when crippled). Ordnance isn't counted (it launches once and flies)."""
    from .combat import check_weapon_in_arc, expected_hits, weapon_disabled_by_crit
    # shallow copies (read only: the weapon lists are shared, never changed);
    # deep to_dict / from_dict copies here were ~40% of AI move planning
    tb = _dc_replace(b, x=dist, y=0.0, heading=float(heading_b))
    ta = _dc_replace(a, x=0.0, y=0.0, heading=float(heading_a), special_order="")
    gs = _BareState([ta, tb])
    hits = 0.0
    for w in ta.weapons:
        wt = w.get("weapon_type")
        if wt not in ("battery", "lance", "nova_cannon") or weapon_disabled_by_crit(ta, w):
            continue
        if not check_weapon_in_arc(ta, w, tb.x, tb.y):
            continue
        if wt == "nova_cannon":
            if not ta.is_crippled:
                hits += nova_expected_hits(dist, tb, gs)
            continue
        if dist + _ns(ta, tb) > (w.get("range_cm") or 0):       # Night Shields
            continue
        hits += expected_hits(ta, w, tb, gs)
    return hits


def _bracket_state(s: Ship) -> tuple:
    """What a ship's bracket values depend on (its guns and their state)."""
    return (s.id, s.ship_class, s.hits_remaining, s.hits_max, s.status, s.shields_max,
            tuple(sorted(c.get("crit_type", "") for c in s.critical_damage)),
            tuple(s.special_rules), s.speed, s.special_order,
            tuple((w.get("name"), w.get("weapon_type"), w.get("strength"), w.get("penalty"),
                   w.get("range_cm"),
                   w.get("range"), tuple(w.get("arcs") or ())) for w in s.weapons))


_BRACKET_CACHE: Dict[tuple, float] = {}


def ship_bracket_hits(a: Ship, b: Ship, dist: float, shields: bool = True) -> float:
    """Expected hits `a` puts on `b` at `dist`, on average over b's facing,
    `a` turned to bring its best guns to bear; with `shields`, past b's
    shields (past_shields), else before them. Cached by both ships' state:
    the value doesn't depend on where they are, so a phase's candidate moves
    share it."""
    key = (_bracket_state(a), _bracket_state(b), round(dist, 3), shields)
    hit = _BRACKET_CACHE.get(key)
    if hit is not None:
        return hit
    if len(_BRACKET_CACHE) > 20000:
        _BRACKET_CACHE.clear()
    val = _ship_bracket_hits(a, b, dist, shields)
    _BRACKET_CACHE[key] = val
    return val


def _ship_bracket_hits(a: Ship, b: Ship, dist: float, shields: bool) -> float:
    total = 0.0
    sh = b.effective_shields or 0
    for hb in _BRACKET_HEADINGS:
        best = 0.0
        for ha in _BRACKET_HEADINGS:
            lam = ship_bracket_raw(a, b, dist, hb, ha)
            best = max(best, past_shields(lam, sh) if shields else lam)
        total += best
    return total / len(_BRACKET_HEADINGS)


def bracket_matchup(a: Ship, b: Ship) -> List[Tuple[Tuple[float, float], float, float]]:
    """Ship vs ship, per range bracket: [((lo, hi), VP a does to b, VP b does
    to a) per shooting phase, past shields], at each bracket's middle
    distance."""
    out = []
    for lo, hi in RANGE_BRACKETS:
        d = (lo + hi) / 2.0
        out.append(((lo, hi), ship_bracket_hits(a, b, d) * value_per_hit(b, None),
                    ship_bracket_hits(b, a, d) * value_per_hit(a, None)))
    return out


def fleet_bracket_table(gs, player: int) -> List[Tuple[Tuple[float, float], float, float]]:
    """Fleet vs fleet, per range bracket: [((lo, hi), our VP, their VP)] per
    shooting phase, on average (owner): each side's fire spread evenly over
    the other's ships, each target's shields taken once against all of it
    (shields stop the first hits of a turn, whoever fires them)."""
    ours = [s for s in gs.get_ships() if s.player == player and not s.is_destroyed
            and not s.is_disengaged]
    theirs = [s for s in gs.get_ships() if s.player != player and not s.is_destroyed
              and not s.is_disengaged]
    table = []
    for lo, hi in RANGE_BRACKETS:
        d = (lo + hi) / 2.0
        sides = []
        for shooters, targets in ((ours, theirs), (theirs, ours)):
            vp = 0.0
            for t in targets:
                lam = sum(ship_bracket_hits(a, t, d, shields=False)
                          for a in shooters) / max(1, len(targets))
                vp += past_shields(lam, t.effective_shields or 0) * value_per_hit(t, None)
            sides.append(vp)
        table.append(((lo, hi), sides[0], sides[1]))
    return table


def best_bracket(table) -> Tuple[float, float]:
    """The bracket where our expected VP beats theirs by most."""
    return max(table, key=lambda r: r[1] - r[2])[0]


def _salvo_attack_hits(strength: float, ship: Ship, x: float, y: float,
                       rules=None) -> Tuple[float, float]:
    """(expected hits, strength left) of a salvo of `strength` attacking `ship`
    from (x, y): turrets kill first (4+, worse against Eldar / Dark Eldar
    salvos), then each point hits on the facing it touches (Dark Eldar plasma
    and Eldar torpedoes re-roll misses); hits and kills are spent, the misses
    carry on (s.17)."""
    from .ordnance import turret_hit_on
    p_t = max(0, 7 - turret_hit_on(ship, _OrdnanceRules(rules))) / 6.0
    through = max(0.0, strength - p_t * ship.effective_turrets)
    hits = through * torpedo_p_hit(ship.armor_vs(x, y), rules)
    return hits, max(0.0, through - hits)


def _parked_on(lead, ship: Ship) -> bool:
    """A torpedo bomber wave whose lead sits on a ship's base: a salvo placed
    there is in contact and attacks it at once (owner ruling, s.21)."""
    return math.hypot(ship.x - lead.x, ship.y - lead.y) <= ship.base_radius + TORP_CONTACT_HALF_W


def _bomber_salvo_value(gs, group, player: int, heading: float) -> float:
    """Expected VP for `player` of a torpedo bomber wave's salvo placed at its
    lead and moving `heading` (s.21): it attacks every ship it touches along
    its move, the ships it is placed on first (owner ruling: friends too,
    the fire-through-allies exception covers only ships firing torpedoes),
    then those along the lane, nearest first, carrying on with what misses
    (s.17). Enemy hits count for us, ours against us (owner: friendly fire is
    negative VP)."""
    from .ordnance import TORPEDO_SPEED_DEFAULT
    lead = group[0]
    tiger = "tiger_shark" in lead.special_rules
    reach = 40.0 if tiger else float(TORPEDO_SPEED_DEFAULT)
    strength = 2 * len(group) * (5 / 6 if tiger else 1.0)
    rad = math.radians(heading)
    ex, ey = lead.x + reach * math.cos(rad), lead.y + reach * math.sin(rad)
    touched = []
    for s in gs.get_ships():
        if s.is_destroyed or s.is_disengaged:
            continue
        if _parked_on(lead, s):
            touched.append((-1.0, s))
            continue
        if _seg_dist(s.x, s.y, lead.x, lead.y, ex, ey) <= s.base_radius + TORP_CONTACT_HALF_W:
            along = (s.x - lead.x) * math.cos(rad) + (s.y - lead.y) * math.sin(rad)
            if along > 0:
                touched.append((along, s))
    total = 0.0
    for _, s in sorted(touched, key=lambda t: t[0]):
        if strength <= 0:
            break
        hits, strength = _salvo_attack_hits(strength, s, lead.x, lead.y, lead.special_rules)
        v = hull_hits_vp(s, gs, 0.0, hits)
        total += v if s.player != player else -v
    return total


SALVO_HEADINGS = 24          # headings tried for a salvo placed on its target


def torpedo_bomber_heading(gs, group, player: int, target: Ship) -> float:
    """The heading for a torpedo bomber wave's salvo aimed at `target`.
    Off the target: straight at it (ships don't move in the ordnance phase).
    Parked on it (the AI flies its waves onto their target so contact is
    certain next ordnance phase, owner ruling s.21): the placement attack
    happens whatever the facing, so the heading is the one whose carry-on
    does most (a second enemy in the lane, never a friend)."""
    lead = group[0]
    if not _parked_on(lead, target):
        return math.degrees(math.atan2(target.y - lead.y, target.x - lead.x))
    return max((k * 360.0 / SALVO_HEADINGS for k in range(SALVO_HEADINGS)),
               key=lambda h: _bomber_salvo_value(gs, group, player, h))


def torpedo_bomber_flight_target(gs, group, player: int) -> str:
    """The enemy ship a torpedo bomber wave (or lone squadron) in flight
    flies at (s.18): the target the strike planner launched it at while
    that ship is still in play (`_strike_option` chose it with the whole
    timeline), otherwise a new one by the VP of its salvo there (2 a squadron, Tiger Sharks 5/6 of
    it through; turret kills 4+ each, the facing it comes from) x
    `phase_weight` of the ordnance phases before the salvo can be fired
    with the ship in reach (it flies its speed a phase, then fires from up
    to a salvo move away; landing on the ship makes contact certain, owner
    ruling s.21). A ship destroyed, hulked or gone is never kept. Hulks are left
    out (judgement: a ship in play is worth more). Not counted: interceptors
    and guns on the way (judgement). "" when no enemy ship is left."""
    from .ordnance import TORPEDO_SPEED_DEFAULT
    lead = group[0]
    tiger = "tiger_shark" in lead.special_rules
    reach = 40.0 if tiger else float(TORPEDO_SPEED_DEFAULT)
    speed = min((m.speed or 20) for m in group)
    strength = 2 * len(group) * (5 / 6 if tiger else 1.0)
    kept = gs.get_ship_by_id(lead.craft_target_id) if lead.craft_target_id else None
    if (kept is not None and kept.player != player and not kept.is_destroyed
            and not kept.is_disengaged and kept.status not in ("drifting_hulk", "burning_hulk")):
        return kept.id
    best, best_v = "", -1.0
    for e in gs.get_ships():
        if (e.player == player or e.is_destroyed or e.is_disengaged
                or e.status in ("drifting_hulk", "burning_hulk")):
            continue
        gap = math.hypot(e.x - lead.x, e.y - lead.y) - e.base_radius - reach
        k = 0 if gap <= 0 else int(math.ceil(gap / speed))
        hits, _left = _salvo_attack_hits(strength, e, lead.x, lead.y, lead.special_rules)
        v = hull_hits_vp(e, gs, 0.0, hits) * phase_weight(k)
        if v > best_v:
            best, best_v = e.id, v
    return best


def torpedo_bomber_target(gs, group, player: int):
    """(VP, ship) for a torpedo bomber wave's salvo this phase (s.21: 2 a
    squadron; Tiger Sharks a Tau missile salvo, 40cm, 5/6 of it through): the
    enemy ship within the salvo's move where the salvo does most expected VP
    (`_bomber_salvo_value` along `torpedo_bomber_heading`: turret kills 4+
    each, the facing it hits, the ships it is placed on attacked first,
    friends against us), or None when none is in reach. Shared by the AI and
    the "Auto (best)" choice."""
    from .ordnance import TORPEDO_SPEED_DEFAULT
    lead = group[0]
    tiger = "tiger_shark" in lead.special_rules
    reach = 40.0 if tiger else float(TORPEDO_SPEED_DEFAULT)
    best = None
    for e in gs.get_ships():
        if e.player == player or e.is_destroyed or e.is_disengaged:
            continue
        if math.hypot(e.x - lead.x, e.y - lead.y) > reach + e.base_radius:
            continue
        v = _bomber_salvo_value(gs, group, player,
                                torpedo_bomber_heading(gs, group, player, e))
        if best is None or v > best[0]:
            best = (v, e)
    return best


ARMAMENT_CRITS = ("dorsal_armament", "port_armament", "starboard_armament", "prow_armament")

FIRE_HORIZON = 4            # end phases a fire's burn is followed (judgement)


class _FireGuard(threading.local):
    active = False


_FIRE_GUARD = _FireGuard()


def _fire_end_phases(gs) -> int:
    """End phases left for a fire to burn in: FIRE_HORIZON, cut by the game's
    turn limit (IGOUGO: both players' end phases each game turn; AA: one a
    round)."""
    n = FIRE_HORIZON
    limit = getattr(gs, "turn_limit", None)
    if limit:
        per = 1 if getattr(gs, "turn_system", "igougo") == "aa" else 2
        n = min(n, max(1, (limit - gs.turn_number) * per + 1))
    return n


def fire_burn_dist(ship: Ship, gs, fires: int, repair_first: bool = True) -> dict:
    """{total burn damage: chance} for `fires` fires on the ship over the end
    phases left (exact, To do 30): each end phase damage control rolls a D6
    per remaining hit (halved, rounding up, while a blast marker touches it
    now: judgement, the first end phase only; +4 at the Craftworld forges; a
    Big Mek's extra die), each 6 (4+ Necrons / Mad Meks) putting out one fire
    (fires first: the AI and Auto repair them first, repair_value), then each
    fire still burning deals a hit (Appendix 3, Fire!; past a reactive hull /
    bonded exo-plating save, hull_save_factor), which takes a die off the
    next end phase. `repair_first=False`: this end phase's dice are already
    spent (repair_value). The ship burning out ends it."""
    from .geometry import count_blast_markers_touching
    from .end_phase import _forge
    if fires <= 0 or ship.status in ("drifting_hulk", "burning_hulk"):
        return {0: 1.0}
    rules = ship.special_rules or []
    need = 4 if ("mad_meks" in rules or "necron" in rules) else 6
    q = (7 - need) / 6.0
    save = hull_save_factor(ship)
    forge = _forge(ship, gs)
    halve = not forge and count_blast_markers_touching(ship, gs.get_blast_markers()) > 0
    extra = (4 if forge else 0) + (1 if "big_mek" in rules else 0)
    h0 = max(0, ship.hits_remaining)
    states = {(fires, h0): 1.0}
    for phase in range(_fire_end_phases(gs)):
        nxt: dict = {}
        for (f, h), pr in states.items():
            if f == 0 or h <= 0:
                nxt[(f, h)] = nxt.get((f, h), 0.0) + pr
                continue
            if phase == 0 and not repair_first:
                left = [(f, 1.0)]
            else:
                n = h + extra
                if halve and phase == 0:
                    n = (n + 1) // 2
                left = {}
                for k, pk in enumerate(binomial_pmf(n, q)):
                    left[max(0, f - k)] = left.get(max(0, f - k), 0.0) + pk
                left = list(left.items())
            for f2, pf in left:
                for d, pd in enumerate(binomial_pmf(f2, save)):
                    key = (f2, max(0, h - d))
                    nxt[key] = nxt.get(key, 0.0) + pr * pf * pd
        states = nxt
    out: dict = {}
    for (f, h), pr in states.items():
        out[h0 - h] = out.get(h0 - h, 0.0) + pr
    return out


def fire_value(ship: Ship, gs, change: int = 1, repair_first: bool = True) -> float:
    """Expected VP of `change` more fires on the ship (negative: fires put
    out), against the fires it already has: the burn damage with them less
    the burn without, each exact total valued as hull hits (hits_vp: the
    cripple / destroy thresholds and the finishing chance). More fires already burning, fewer
    hits left or a blast marker in contact all make one more fire worth
    more (owner question)."""
    have = sum(1 for c in ship.critical_damage if c.get("crit_type") == "fire")
    after = max(0, have + change)
    if _FIRE_GUARD.active:
        # valued inside another fire's value (hull hits -> an explosion's
        # ordnance -> an Impaler's Fire crit...): the flat half a hit a fire,
        # to break the loop (judgement)
        return 0.5 * change * value_per_hit(ship, gs)
    _FIRE_GUARD.active = True
    try:
        def worth(n):
            # each exact burn total by its value (hits_vp; it was valued as a
            # Poisson mean, whose tail reached thresholds the burn can't)
            return sum(p * hits_vp(ship, gs, int(round(d)))
                       for d, p in fire_burn_dist(ship, gs, n, repair_first).items() if d)
        return worth(after) - worth(have)
    finally:
        _FIRE_GUARD.active = False



def repair_value(ship: Ship, crit: dict, gs) -> float:
    """Expected VP of repairing one critical hit now (damage control, s.36;
    To do 11 e). Fire: the burn it would still do, exactly (fire_value:
    this end phase and the later ones, against the fires left). Armament: what those
    weapons threaten at the next shooting phases (hit_and_run.
    armament_threat_value, the raid model, from the enemy's side). Shields
    Every other crit (engines, thrusters, Leadership losses...): its effect
    measured on the ship (`hit_and_run.crit_effect_value`), as if repaired."""
    ct = crit.get("crit_type", "")
    if ct == "fire":
        # the fire put out now: it would burn this end phase and later ones
        return max(0.0, -fire_value(ship, gs, -1, repair_first=False))
    if ct in ARMAMENT_CRITS:
        # valued as if repaired: the raid model counts a location already
        # knocked out as worth nothing
        from .hit_and_run import armament_threat_value
        fixed = _dc_replace(ship, critical_damage=[
            c for c in ship.critical_damage if c is not crit])
        return armament_threat_value(fixed, ct, gs, 3 - ship.player)
    # every other crit: its effect measured on the ship (speed, turns,
    # shields, Leadership...) by hit_and_run.crit_effect_value, from the
    # enemy's side, with the ship as it would be repaired
    from .hit_and_run import crit_effect_value
    fixed = _dc_replace(ship, critical_damage=[
        c for c in ship.critical_damage if c is not crit])
    return crit_effect_value(fixed, ct, gs, 3 - ship.player)


def boarding_gain(ship: Ship, enemy: Ship, gs) -> float:
    """A boarding action's expected VP (`boarding_vp`) less what the ship gives up:
    it may not fire or launch ordnance this turn (s.32), worth its guns' value
    (`ai_rerolls.firepower_swing`). Nicassar and Eldar Ghostships never initiate
    boarding (0). One for the AI's declaration and for a magno-tracktor beam's stop."""
    from .ai_rerolls import firepower_swing
    if "nicassar" in " ".join(ship.special_rules) or "frail_crew" in ship.special_rules \
            or "ghostship" in ship.special_rules:
        return 0.0
    return boarding_vp(ship, enemy, gs) - firepower_swing(ship, gs)


BOARD_CRITS = {1: (5, 5), 2: (5, 4), 3: (6, 3), 4: (6, 2)}   # s.32 (winner, loser)


def boarding_vp(attacker: Ship, target: Ship, gs) -> float:
    """Expected VP for the attacker's side of a boarding action now (s.32;
    To do 8 h): both D6 rolls enumerated with the modifiers resolve_boarding
    uses (troop ratings, crew bonuses, crippled / special orders / blast
    markers); the loser takes the difference in damage (hull_hits_vp: full
    value a hit, thresholds), each side's crit chance by the result table,
    each crit valued as the engine rolls it on the ship's own table
    (`hit_and_run.boarding_crit_value`: escorts 1 damage, a D6 on the raid
    critical table, Haemonculi Fires and Pain Frenzy's re-roll for crits a
    Dark Eldar ship inflicts; owner, To do 33: it was a flat hit), a draw
    (grapple) counts nothing, Dark Eldar slave VP for the hits each side
    inflicts. Tyranids (and an Infested Space Station) roll 2D6 and keep the
    highest. Knights of Titan and Mechanicus re-rolls aren't counted; a
    crit's extra damage is valued on the ship as it stands, before the
    boarding damage that comes with it."""
    from .boarding import (troop_rating, _troop_advantage_bonus, _crew_damage_bonus,
                           _get_ship_modifier)
    a_rating = troop_rating(attacker, attacker.is_grappled)
    d_rating = troop_rating(target, target.is_grappled, defending=True)
    a_bonus = _get_ship_modifier(target, gs, attacker.special_rules) + _troop_advantage_bonus(a_rating, d_rating) \
        + _crew_damage_bonus(attacker)
    d_bonus = _get_ship_modifier(attacker, gs, target.special_rules) + _troop_advantage_bonus(d_rating, a_rating) \
        + _crew_damage_bonus(target)
    from .hit_and_run import boarding_crit_value
    # crits: the loser's is inflicted by the winner (Haemonculi, Pain Frenzy);
    # the winner's own crit check has no inflicter (boarding._boarding_crit_check)
    crit_t_lose = boarding_crit_value(target, gs, attacker.player, attacker.special_rules)
    crit_a_win = boarding_crit_value(attacker, gs, target.player)
    crit_a_lose = boarding_crit_value(attacker, gs, target.player, target.special_rules)
    crit_t_win = boarding_crit_value(target, gs, attacker.player)
    # Dark Eldar slave-taking (Xenos p.4): +5 VP to the Dark Eldar player for
    # each hit its side inflicts in a boarding action (the +100 for Bridge
    # Smashed can't come from a boarding crit's D6 on the standard table)
    from .dark_eldar import is_dark_eldar
    slaves_a = 5.0 if is_dark_eldar(attacker) else 0.0
    slaves_t = 5.0 if is_dark_eldar(target) else 0.0

    def p_at_least(t):
        return 1.0 if t is None or t <= 1 else max(0.0, (7 - t) / 6.0)

    # each side's roll: a D6, or 2D6 picking the highest for Tyranids and an
    # Infested Space Station (boarding._rolls_2d6): P(k) = (2k - 1) / 36
    from .boarding import _rolls_2d6

    def dist(ship):
        if _rolls_2d6(ship):
            return [(k, (2 * k - 1) / 36.0) for k in range(1, 7)]
        return [(k, 1 / 6.0) for k in range(1, 7)]
    total = 0.0
    for a, pa in dist(attacker):
        for d, pd in dist(target):
            w = pa * pd * 36.0          # the loop's weight against the 1 / 36 below
            diff = (a + a_bonus) - (d + d_bonus)
            if diff == 0:
                continue
            win, lose = BOARD_CRITS.get(min(abs(diff), 5), (None, 0))
            p_win_crit = 0.0 if win is None else p_at_least(win)
            p_lose_crit = 1.0 if lose == 0 else p_at_least(lose)
            if diff > 0:
                total += w * (hull_hits_vp(target, gs, 0.0, diff) + p_lose_crit * crit_t_lose
                              - p_win_crit * crit_a_win
                              + slaves_a * min(diff, max(0, target.hits_remaining)))
            else:
                total -= w * (hull_hits_vp(attacker, gs, 0.0, -diff) + p_lose_crit * crit_a_lose
                              - p_win_crit * crit_t_win
                              + slaves_t * min(-diff, max(0, attacker.hits_remaining)))
    # Dark Eldar shadowfields (Remastered switch): one save against a fresh
    # boarding attempt; a saved one is not fought
    from .dark_eldar import shadowfield_need_vs, p_shadowfield
    if not attacker.is_grappled:
        total *= 1.0 - p_shadowfield(shadowfield_need_vs(gs, target, "board"))
    return total / 36.0


def ram_vp(rammer: Ship, target: Ship, gs) -> float:
    """Expected VP of a ram that connects (s.12; To do 8 h), as
    combat.resolve_ram resolves it from the rammer's current position: the
    rammer's starting hits in D6 against the Armour of the facing it strikes,
    the target's starting hits back (half, rounding up, unless front to front
    or a defence) against the rammer's prow Armour; shields stop neither."""
    from .models import Arc
    t_arc = target.get_arc_for_bearing(target.bearing_to(rammer.x, rammer.y))
    t_armour = target.armor_for_arc(t_arc)
    r_arc = rammer.get_arc_for_bearing(rammer.bearing_to(target.x, target.y))
    head_on = t_arc == Arc.FRONT and r_arc == Arc.FRONT
    back = target.hits_max if (head_on or target.ship_type == "defense") else \
        (target.hits_max + 1) // 2
    dealt = rammer.hits_max * p_hit(t_armour)
    taken = back * p_hit(rammer.armor_prow_value)
    # Dark Eldar shadowfields (Remastered switch): a saved ramming attempt
    # misses and neither ship takes damage
    from .dark_eldar import shadowfield_need_vs, p_shadowfield
    land = 1.0 - p_shadowfield(shadowfield_need_vs(gs, target, "ram"))
    return land * (hull_hits_vp(target, gs, 0.0, dealt) - hull_hits_vp(rammer, gs, 0.0, taken))


def minefield_risk_vp(ship: Ship, x: float, y: float, gs) -> float:
    """Expected VP the enemy's minefields take off `ship` if it ends its move
    at (x, y) (Rulebook p.67, src/minefields.py), in the enemy's next ordnance
    phase: inside a field (its base touching it), detected on a 5+ with the
    modifiers and hit by a mine at once; within 30cm of an edge, detected, a mine
    placed at the edge point nearest it, which reaches it that same phase if
    within its 10cm move (owner ruling 1). A mine attack: `mine_attack_dice`
    dice against its Armour facing the mine, shields ignored, each hull hit by
    `hull_hits_vp` (phage mines: each hit a Fire, `fire_value`). A negative
    energy veil is never detected. Not counted: later phases (the mine left
    on the table, the ship moving on)."""
    from .minefields import minefields, owner_of, kind_of, distance_to_edge, edge_point, \
        detect_modifier, DETECT_NEED, DETECT_RANGE
    if "negative_energy_veil" in (ship.special_rules or []):
        return 0.0
    fields = [p for p in minefields(gs) if owner_of(p) != ship.player]
    if not fields:
        return 0.0
    probe = ship if (ship.x, ship.y) == (x, y) else _dc_replace(ship, x=x, y=y)
    total = 0.0
    for p in fields:
        hw, hh = (p.width or 0) / 2.0, (p.height or 0) / 2.0
        r = ship.base_radius
        inside = abs(x - p.x) <= hw + r and abs(y - p.y) <= hh + r
        if not inside and distance_to_edge(p, x, y) > DETECT_RANGE:
            continue
        need = DETECT_NEED - detect_modifier(gs, p, probe)
        p_det = max(0.0, min(1.0, (7 - need) / 6.0))
        if p_det <= 0:
            continue
        if inside:
            mx, my = p.x, p.y
        else:
            mx, my = edge_point(p, x, y)
            if math.hypot(mx - x, my - y) - r > 10.0:
                continue                       # its first 10cm move falls short
        hits = mine_attack_dice(probe) * p_hit(probe.armor_vs(mx, my))
        if kind_of(p) == "phage":
            v = hits * fire_value(probe, gs, 1)          # each hull hit a Fire
        else:
            v = hull_hits_vp(probe, gs, 0.0, hits)
        total += p_det * v
    return total
