"""Necron rules (bfgxr/rules/10_necrons.md, Xenos pp.38-51; CLAUDE.md To do 14),
pure logic. First slice, not wired into the catalog or game yet: reactive
hulls and Brace for Impact, Deadly Awakening (alert levels, awakening,
power conservation), the inertialess drive's All Ahead Full, and the Necron
weapons' core rules (nightmare field, star pulse generator, particle whip,
lightning arc, portals). Readings to confirm with the owner are marked
"reading"."""
import re
from typing import Iterable, List, Optional

from .order_rules import NECRON_FORBIDDEN_ORDERS, order_allowed as _order_allowed

# --- Reactive hulls -------------------------------------------------------------


def parse_reactive_hull(raw: str) -> Optional[int]:
    """'RH 4+' -> 4 (escorts 6+, cruisers 5+, battleships 4+ in the profiles)."""
    m = re.fullmatch(r"\s*RH\s*(\d)\s*\+\s*", raw or "")
    return int(m.group(1)) if m else None


def hull_save(base_save: int, braced: bool) -> int:
    """The reactive hull save, used wherever a Brace for Impact save could be
    (incl. against hit-and-run attacks); on Brace for Impact it improves to 2+
    (replacing Brace's usual 4+)."""
    return 2 if braced else base_save


def armour_when_braced(armour: int, braced: bool) -> int:
    """Brace for Impact compromises their stealth: Armour falls to 4+."""
    return 4 if braced else armour


HULK_ARMOUR = 4          # Without a Trace: Necron hulks have 4+ Armour

# Necrons ignore leadership, damage and movement penalties from solar flares,
# radiation, gas clouds and blast markers; they repair critical damage on 4+
REPAIR_ON = 4

FORBIDDEN_ORDERS = NECRON_FORBIDDEN_ORDERS


def order_allowed(order: str, tomb_complex: bool = False) -> bool:
    rules = ("necron", "tomb_complex") if tomb_complex else ("necron",)
    return _order_allowed(order, rules)


# --- Deadly Awakening -----------------------------------------------------------
AWAKEN_LD = {1: 10, 2: 9, 3: 8, 4: 7, 5: 0}      # alert level -> Ld required
MAX_ALERT = 5


def starting_alert(enemy_points_on_table: int, necron_points_on_table: int,
                   hostile_specials: int = 0) -> int:
    """Alert level 1 (the author's confirmation), +2 if the opposing fleet
    starts with more points on the table, +1 per hostile Space Hulk, Proteus
    Hive Ship, Planet Killer or Activated Blackstone Fortress (reading: +1 each,
    capped at 5)."""
    lvl = 1
    if enemy_points_on_table > necron_points_on_table:
        lvl += 2
    return min(MAX_ALERT, lvl + max(0, hostile_specials))


# Escalating Threat (Xenos p.39): "the presence of a hostile Space Hulk,
# Proteus Hive Ship, Planet Killer, or Activated Blackstone Fortress" raises
# the starting alert level (catalog classes)
HOSTILE_SPECIAL_CLASSES = ("Chaos Space Hulk", "Ork Space Hulk", "Proteus Class Hive Ship",
                           "The Planet Killer", "Activated Blackstone Fortress")


def hostile_specials(gs, player: int) -> int:
    """How many of those the Necron player's enemies have on the table."""
    return sum(1 for s in gs.get_ships() if s.player != player and not s.is_destroyed
               and not s.is_disengaged and s.ship_class in HOSTILE_SPECIAL_CLASSES)


def raise_alert(gs, player: int, n: int = 0) -> int:
    """The Necron player's alert level (GameState.necron_alert), set to its
    starting level the first time it is needed (points on the table, hostile
    specials), then raised by `n` (unsaved hits / raids), max 5. Returns it."""
    al = dict(getattr(gs, "necron_alert", None) or {})
    key = str(player)
    if key not in al:
        def worth(p):
            return sum(s.points_value or 0 for s in gs.get_ships()
                       if s.player == p and not s.is_destroyed)
        al[key] = starting_alert(worth(3 - player), worth(player), hostile_specials(gs, player))
    al[key] = min(MAX_ALERT, al[key] + max(0, n))
    gs.necron_alert = al
    return al[key]


class AlertTracker:
    """The fleet's alert level: +1 whenever an enemy ship or ordnance marker
    inflicts an unsaved hit (or hit-and-run raid) on a Necron vessel, max 5."""

    def __init__(self, level: int = 1):
        self.level = max(1, min(MAX_ALERT, level))

    def unsaved_hit(self, n: int = 1) -> None:
        self.level = min(MAX_ALERT, self.level + max(0, n))

    def ld_required(self) -> int:
        return AWAKEN_LD[self.level]

    def may_awaken(self, effective_ld: int) -> bool:
        """At the start of each Necron turn a capital ship whose Ld, with the
        modifiers that would apply to its command checks (e.g. Enemy Contacts),
        equals or exceeds the threshold may awaken."""
        return effective_ld >= self.ld_required()


def conserving_power(ship) -> bool:
    """Capital ships start conserving power: they act as if crippled for all
    game purposes except scoring, until they awaken. Reinforcements arriving
    after the first turn are always awakened."""
    rules = getattr(ship, "special_rules", None) or []
    return ("necron" in rules and getattr(ship, "ship_type", "") != "escort"
            and "necron_awake" not in rules)


def lightning_arc_free(gs, attacker, weapon, target) -> bool:
    """Lightning Arc (Xenos p.40): one "with multiple firing arcs may split
    its firepower between them (in any proportions) without requiring a
    target priority test. In this case, it must shoot the closest valid target
    in each arc." True when `target` is the closest valid enemy (active, in
    range, in line of sight) in its own arc of a multi-arc lightning arc, so
    no test is needed (reading: also when all the firepower goes to one arc)."""
    if not weapon.get("lightning_arc") or len(weapon.get("arcs") or []) < 2:
        return False
    arc = attacker.get_target_arc(target.x, target.y).value
    best = closest_in_arcs(gs, attacker, weapon).get(arc)
    return best is not None and best.id == target.id


def closest_in_arcs(gs, attacker, weapon) -> dict:
    """{arc: the closest valid enemy (active, in range and line of sight, the
    weapon able to fire there)} for each of the weapon's firing arcs."""
    from .combat import check_weapon_in_arc, check_los_clear, shooting_distance
    from .chapter_tactics import weapon_range
    rng = weapon_range(attacker, weapon) or 0
    out = {}
    for e in gs.get_ships():
        from .eldar import dying_race_disabled
        if (e.player == attacker.player or e.status != "active" or e.is_destroyed
                or e.is_disengaged or dying_race_disabled(gs, e)
                or not check_weapon_in_arc(attacker, weapon, e.x, e.y)
                or shooting_distance(attacker, e) > rng):
            continue
        if not check_los_clear(attacker, e, gs.get_phenomena(), gs.get_blast_markers(),
                               gs.ships).get("clear", True):
            continue
        arc = attacker.get_target_arc(e.x, e.y).value
        cur = out.get(arc)
        if cur is None or (shooting_distance(attacker, e), e.id) < \
                (shooting_distance(attacker, cur), cur.id):
            out[arc] = e
    return out


def tesla_pylons(ship, weapon) -> bool:
    return bool(weapon.get("lightning_arc")) and \
        "tesla_pylons" in (getattr(ship, "special_rules", None) or [])


def tesla_share_weapon(ship, weapon) -> dict:
    """For estimates of one target's hits: a Tesla Pylons lightning arc fires
    one arc's share at it ((FP x 1.5, rounded down) / arcs, rounded down);
    any other weapon as it is."""
    if not tesla_pylons(ship, weapon) or weapon.get("strength_dice"):
        return weapon
    arcs = max(1, len(weapon.get("arcs") or ["front"]))
    return dict(weapon, strength=(int(weapon.get("strength", 0) or 0) * 3 // 2) // arcs)


def tesla_plan(gs, ship, weapon, pool: int) -> list:
    """Reciprocating Tesla Pylons (Xenos p.43): "increases its total lightning
    arc firepower by 50%, but must divide its firepower equally between each
    firing arc (rounding down), even if a given arc has no possible targets.
    Apply this effect before any other modifications." [(target, firepower)]:
    each arc's share at the closest valid target in that arc (a lightning arc
    needs no target priority test for it); an arc with no target loses its
    share. The +50% rounds up (owner review C26, 2026-12-03: XR rounds weapon
    values up elsewhere), the split between arcs down as printed. Reading:
    arcs sharing a closest target fire one attack at it."""
    arcs = list(weapon.get("arcs") or ["front"])
    share = ((pool * 3 + 1) // 2) // len(arcs)
    closest = closest_in_arcs(gs, ship, weapon)
    plan = {}
    for a in arcs:
        t = closest.get(a)
        if t is not None and share > 0:
            plan[t.id] = (t, plan.get(t.id, (t, 0))[1] + share)
    return list(plan.values())


def _own_hulk_kind(ship) -> str:
    """Whose own hulks may be fired on: "necron" (Without a Trace, Xenos p.39),
    "mechanicus" (Sacred Technology, 02_adeptus-mechanicus.md), else ""."""
    if "necron" in (getattr(ship, "special_rules", None) or []):
        return "necron"
    if getattr(ship, "faction", "") == "adeptus_mechanicus":
        return "mechanicus"
    return ""


def own_hulks_for(gs, attacker) -> list:
    """The friendly hulks a ship may pick as targets, after a passed target
    priority check: Necrons, "other friendly Necron ships may fire upon it"
    (Xenos p.39); Mechanicus, "A destroyed Mechanicus vessel left as a hulk may
    be fired on by friendly Mechanicus ships via a target priority leadership
    test (not by non-Mechanicus ships)". Other factions never fire on their
    own hulks."""
    kind = _own_hulk_kind(attacker)
    if not kind:
        return []
    return [s for s in gs.get_ships() if s.player == attacker.player and s.id != attacker.id
            and s.status in ("drifting_hulk", "burning_hulk") and _own_hulk_kind(s) == kind]


def arrive_awake(gs, ship) -> None:
    """Scenario Reinforcements (Xenos p.39): "Necron capital ships which
    arrive as reinforcements after the first turn of the game are always
    treated as awakened, regardless of the fleet's alert level". Call as the
    ship is placed (it is written back by the caller)."""
    from .dark_eldar import _first_game_turn       # both first turns (IGOUGO), round 1 (AA)
    if not _first_game_turn(gs) and conserving_power(ship):
        ship.special_rules = list(ship.special_rules) + ["necron_awake"]
        gs.add_log(f"{ship.name} arrives as a reinforcement after the first turn: awakened")


def vp_multiplier(ship) -> float:
    """Awakened Necron capital ships are worth double VP (hulks included)."""
    rules = getattr(ship, "special_rules", None) or []
    return 2.0 if "necron_awake" in rules else 1.0


# --- Inertialess drive (All Ahead Full) ----------------------------------------


def inertialess_extra(d6: int) -> int:
    """All Ahead Full: D6 x 10cm more movement instead of the usual bonus."""
    return 10 * d6


def inertialess_turns(distance_cm: float) -> int:
    """...and a turn for every 20cm travelled (reading: full 20cm stretches)."""
    return int(distance_cm // 20)


# --- Weapons --------------------------------------------------------------------
FIELD_RANGE = 20.0          # nightmare field, star pulse generator
FIELD_ORDNANCE_KILL = 4     # markers within 20cm destroyed on 4+, each one


def field_usable(crippled: bool, order: str) -> bool:
    """Nightmare fields and star pulse generators: not while crippled (power
    conservation counts as crippled) or on any special order but Lock On."""
    return not crippled and order in ("", "none", "lock_on")


def nightmare_field(dice, target_ld: int) -> bool:
    """The target (capital ship or escort squadron within 20cm) takes a
    Leadership test; True when it fails: -1 Ld for the rest of the game and no
    special orders (Brace included) until after the end of its next turn."""
    return sum(dice.roll_d6(2, f"Nightmare field Ld test (Ld {target_ld})")) > target_ld


def field_ordnance_kills(dice, markers: Iterable, label: str) -> List:
    """Each enemy marker within 20cm (each of a wave's too) is destroyed on 4+;
    the nightmare field takes only attack craft and boarding torpedoes, the
    star pulse generator any ordnance (the caller filters). Returns the
    markers destroyed."""
    markers = list(markers)
    if not markers:
        return []
    rolls = dice.roll_d6(len(markers), f"{label}: ordnance within 20cm (4+ destroyed)")
    return [m for m, r in zip(markers, rolls) if r >= FIELD_ORDNANCE_KILL]


def star_pulse_hits(dice, armours: List[int]) -> List[bool]:
    """One roll to hit against the nearest Armour of each non-Necron ship
    within 20cm."""
    if not armours:
        return []
    rolls = dice.roll_d6(len(armours), "Star pulse generator")
    return [r >= a for r, a in zip(rolls, armours)]


def particle_whip(dice, strength: int, need: int = 4):
    """A lance whose 6s bypass shields (and holofields, shadowfields, anything
    but Brace). Returns (hits, bypassing hits)."""
    rolls = dice.roll_d6(strength, f"Particle whip ({need}+, 6s bypass shields)")
    return sum(1 for r in rolls if r >= need), sum(1 for r in rolls if r == 6)


LIGHTNING_ARC_ASPECT = "closing"      # all non-defence targets count as closing


def portal_strength(strength: int, halvings: int) -> int:
    """Portals are halved like direct fire (crippled, special orders) but round
    down, not up."""
    for _ in range(halvings):
        strength //= 2
    return strength


# Portals may be used against targets with more hits than the attacker, and
# while crippled or on special orders (unlike teleport attacks)
PORTAL_IGNORES_HITS_LIMIT = True


# --- Nightmare field: its effect on the target (Xenos p.40) -----------------
# A failed test: -1 Ld for the rest of the game, and it (or its squadron) can't
# use special orders, Brace included, "until after the end of its next turn".
# Kept as the rule "nightmare_struck:<n>": n of the target player's end phases
# still to pass (1 when struck in the enemy's turn, 2 in its own: AA rounds).
NIGHTMARE_RULE = "nightmare_struck:"


def nightmare_blocked(ship) -> bool:
    return any(r.startswith(NIGHTMARE_RULE) for r in getattr(ship, "special_rules", None) or [])


def strike_with_nightmare(gs, ships, own_turn: bool) -> None:
    """Apply a failed nightmare field test to the target (the first ship) and
    its squadron: the target's Ld -1 (an escort squadron's shared Ld: every
    member), every one barred from special orders."""
    n = 2 if own_turn else 1
    first = True
    for s in ships:
        fresh = gs.get_ship_by_id(s.id)
        if fresh is None:
            continue
        if first or fresh.ship_type == "escort":
            fresh.leadership = max(0, (fresh.leadership or 0) - 1)
        first = False
        fresh.special_rules = [r for r in fresh.special_rules if not r.startswith(NIGHTMARE_RULE)] \
            + [f"{NIGHTMARE_RULE}{n}"]
        gs.update_ship(fresh)


def end_of_turn_nightmare(gs, player: int) -> None:
    """At the end of a player's turn its nightmare-struck ships count down."""
    for d in gs.ships:
        if d.get("player") != player:
            continue
        rules = d.get("special_rules") or []
        out = []
        for r in rules:
            if r.startswith(NIGHTMARE_RULE):
                left = int(r.split(":")[1]) - 1
                if left > 0:
                    out.append(f"{NIGHTMARE_RULE}{left}")
            else:
                out.append(r)
        if out != rules:
            d["special_rules"] = out


# --- Shroud / Reaper systems (Xenos p.43-45) -------------------------------

def veil_hidden(ship) -> bool:
    """A negative energy veil while conserving power: it "cannot be fired upon
    unless the attacker first passes a target priority check (even if it is
    the closest, or only, target)"."""
    return "negative_energy_veil" in (getattr(ship, "special_rules", None) or []) \
        and conserving_power(ship)


def enemy_contacts(gs, ship) -> bool:
    """Enemy Contacts (s.6) for this ship's command check: an enemy ship on
    special orders, a negative energy veil's ship never counting, nor a ship
    with a Signal Jamming Array (Xenos refit) and its squadron."""
    ships = gs.get_ships()
    jammed = {s.squadron_id or s.id for s in ships if "refit:signal_jamming" in s.special_rules}
    return any(s.player != ship.player and not s.is_destroyed and not s.is_disengaged
               and (s.special_order or "none") not in ("none", "")
               and "negative_energy_veil" not in s.special_rules
               and (s.squadron_id or s.id) not in jammed
               for s in ships)


def nebuloscope_bonus(gs, ship) -> int:
    """Nebuloscope pylons: every vessel in the fleet gains an extra +1 from
    Enemy Contacts (once, however many pylons), not while the pylons' ship is
    crippled by damage (conserving power is fine)."""
    return int(any(s.player == ship.player and "nebuloscope_pylons" in s.special_rules
                   and not s.is_destroyed and not s.is_disengaged and s.status == "active"
                   and not s.damage_crippled for s in gs.get_ships()))
