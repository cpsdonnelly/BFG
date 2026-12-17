"""BFG:XR Combat System - Shooting phase resolution"""
import math
from .decoy import true_viewed as _true_viewed
import random  # noqa: F401 (tests patch it)
import re
from typing import List, Dict, Tuple, Optional
from .models import Ship, BlastMarker, Arc, SpecialOrder, armament_halved
from .game_state import GameState
from .tables import (lookup_gunnery_dice, get_gunnery_column, CRITICAL_HITS,  # noqa: F401 (re-exported)
                     lookup_catastrophic)
from .dice import DiceRoller
from .rng import cosmetic_heading
from . import recorder as _rec
from .geometry import (current_shields,
                       EXPLOSION_BLAST_OFFSET_CM,
                       NOVA_CANNON_TEMPLATE_RADIUS_CM,
                       NOVA_CANNON_CENTER_HOLE_RADIUS_CM)
from .los import check_los_ships


class ShotResult:
    """Result of a single weapon firing."""
    def __init__(self, weapon_name: str, weapon_type: str):
        self.weapon_name = weapon_name
        self.weapon_type = weapon_type
        self.dice_rolled: List[int] = []
        self.reroll_dice: List[int] = []
        self.hits = 0
        self.hits_on_shields = 0
        self.hits_on_hull = 0
        self.critical_results: List[Dict] = []
        self.brace_saves = 0
        self.description = ""
        self.hits_by_ship: Dict[str, int] = {}  # ship_id → hits for squadron fire
        self.bypass_hits = 0     # hits that ignore shields (Necron particle whips' 6s)



# Necron Power Relays Damaged (Appendix 3, results 2 / 3): the ship's
# lightning arcs and particle whips can't fire at targets in that arc
RELAY_CRIT_ARC = {"port_relays": Arc.LEFT.value, "starboard_relays": Arc.RIGHT.value}


def relays_block(ship: Ship, weapon: Dict, target_arc: str) -> bool:
    """A Necron ship's port / starboard power relays damaged: its lightning arc
    or particle whip can't fire at a target in that arc until repaired."""
    if not (weapon.get("lightning_arc") or weapon.get("particle_whip")):
        return False
    return any(RELAY_CRIT_ARC.get(c.get("crit_type")) == target_arc
               for c in (ship.critical_damage or []))


def check_weapon_in_arc(ship: Ship, weapon: Dict, target_x: float, target_y: float) -> bool:
    """Check if target is within the weapon's fire arc (and not in an arc
    whose Necron power relays are damaged)."""
    target_arc = ship.get_target_arc(target_x, target_y)
    if relays_block(ship, weapon, target_arc.value):
        return False
    weapon_arcs = weapon.get("arcs", [])
    # Launch bays and some weapons have no arc restriction
    if not weapon_arcs:
        return True
    return target_arc.value in weapon_arcs


NIGHT_SHIELD_CM = 10.0


def night_shield_extra(attacker, target, teleport: bool = False) -> float:
    """Dark Eldar Tormentor Night Shields (Xenos p.11): "Any enemy ship
    targeting a Tormentor counts as being 10cm further away than it actually is
    for the purposes of determining range and effects of all shooting and
    teleport attacks"."""
    if target is None or attacker is None:
        return 0.0
    if getattr(attacker, "player", None) == getattr(target, "player", None):
        return 0.0
    rules = getattr(target, "special_rules", None) or []
    if "night_shields" in rules:
        return NIGHT_SHIELD_CM
    if "refit:refraction_shield" in rules and not teleport:
        # Refraction Shield (Xenos refit): "treat it as 10cm further away ... for
        # the purposes of measuring range for direct fire weapons"
        return NIGHT_SHIELD_CM
    return 0.0


def shooting_distance(attacker, target, teleport: bool = False) -> float:
    """The range from `attacker` to `target` for shooting and teleports
    (Night Shields add 10cm; a Refraction Shield 10cm for shooting only)."""
    return attacker.distance_to(target) + night_shield_extra(attacker, target, teleport)


def check_weapon_in_range(ship: Ship, weapon: Dict,
                          target_x: float, target_y: float, target=None) -> bool:
    """Check if target is within weapon range (`target`, the ship, adds its
    Night Shields)."""
    dist = math.sqrt((ship.x - target_x)**2 + (ship.y - target_y)**2) \
        + night_shield_extra(ship, target)
    from .chapter_tactics import weapon_range
    w_range = weapon_range(ship, weapon)     # Dark Age Plasma Batteries: 45cm
    if w_range == 0:
        return True  # torpedoes/bays don't have a direct fire range
    return dist <= w_range


def get_column_shifts(ship: Ship, target_ship: Ship,
                      blast_markers: List[BlastMarker],
                      phenomena: list = None,
                      all_ships: list = None,
                      weapon: Optional[Dict] = None) -> int:
    """Calculate gunnery column shifts for weapons batteries."""
    from .chapter_tactics import dark_age_batteries, siege_alone_shift
    dist = shooting_distance(ship, target_ship)
    shifts = 0

    # Range modifiers (Dark Age Plasma Batteries: no shift beyond 30cm).
    # Fighting Sunward (s.40): firing towards the sunward edge doubles them
    from .optional_rules import sunward_edge
    edge = sunward_edge()
    from .celestial import is_sunward
    rng = 2 if edge and is_sunward(ship, target_ship, edge) else 1
    from .optional_rules import shared_asteroid_field
    in_field = shared_asteroid_field(ship, target_ship, phenomena) is not None \
        if phenomena else False
    if dist < 15 and not in_field:     # s.39: no close range shift inside an asteroid field
        shifts -= rng  # left shift (better)
    elif (dist > 30 and not (weapon and dark_age_batteries(ship, weapon))
          and "fraal_targeting" not in ship.special_rules       # Fra'al targeting matrix
          and "refit:turbo_weapons" not in ship.special_rules):  # Turbo Weapons refit
        shifts += rng  # right shift (worse)

    # Siege Cannons: macrobatteries fired on their own shift right
    if weapon:
        shifts += siege_alone_shift(ship, weapon)
    # Low orbit (s.39): all gunnery weapons there shift one column right
    from .low_orbit import gunnery_shift
    shifts += gunnery_shift(ship)

    # LoS-based shifts (blast markers and dust clouds in line of fire)
    phenomena = phenomena or []
    los = check_los_ships(ship, target_ship, phenomena, blast_markers)
    # Optional Modern / Remastered blast markers (s.11): targets in contact count
    # as behind them, and in Remastered a firing ship in contact shifts too
    from .optional_rules import blast_gunnery_shift
    # Owner ruling: blast markers and dust clouds in the way give one shift
    # between them (los column_shifts is 0 or 1); in contact (Modern /
    # Remastered) it is still at most one
    line = los.get("column_shifts", 0)
    if "refit:piercing_ammo" in ship.special_rules and not los.get("dust_clouds_crossed"):
        line = 0             # Piercing Ammunition (Xenos refit): no shift for blast markers
    shifts += blast_gunnery_shift(ship, target_ship, line, blast_markers, all_ships)

    # Targeting matrix upgrade (Imperial Mars)
    if "targeting_matrix" in ship.special_rules:
        shifts -= 1
    # Tyranid Vanguard Link (Xenos p.103): pyro-acid batteries shift left near
    # a vessel with Pheromone Sprayers
    from .tyranids import vanguard_link_shift
    shifts += vanguard_link_shift(ship, weapon, all_ships)

    # Eldar (MMS p.4): holofields force a right shift, not under 15cm; Eldar
    # weapons batteries gain a left shift
    if ("holofield" in target_ship.special_rules and dist >= 15
            and not (weapon and weapon.get("lightning_arc"))):
        shifts += 1                    # lightning arcs ignore holofields' gunnery effects
    if weapon and weapon.get("eldar_battery"):
        shifts -= 1
    # Dark Eldar (Xenos p.5): shadowfields one right shift; their gunnery
    # weapons an automatic left shift
    from .dark_eldar import has_shadowfield
    if has_shadowfield(target_ship):
        shifts += 1
    if weapon and weapon.get("de_battery"):
        shifts -= 1

    # Pleasure Fleet of Slaanesh, Veil of Lust: an automatic right shift
    if "veil_of_lust" in target_ship.special_rules:
        shifts += 1
    # Craftworld Assault: a ship docked at the forges has their netherfield
    # (owner ruling, XR Xenos p.32: one more right shift for all gunnery)
    from .craftworld import forge_fields
    if forge_fields(target_ship):
        shifts += 1
    # Plague Fleet of Nurgle, Miasma of Pestilence: no left shift within 15cm
    if "miasma" in target_ship.special_rules and dist < 15:
        shifts += rng

    # Advanced Shields (Mechanicus Gift): a right shift while its shields are up
    if ("advanced_shields" in target_ship.special_rules
            and current_shields(target_ship, blast_markers or []) > 0):
        shifts += 1

    # Tau tracking systems aura - ignore >30cm penalty
    if dist > 30 and _has_tracking_support(ship, all_ships):
        shifts -= 1  # cancel the >30cm right shift

    return shifts


def check_los_clear(ship: Ship, target_ship: Ship,
                    phenomena: list = None,
                    blast_markers: list = None,
                    ships: list = None) -> dict:
    """Check if line of sight is clear between attacker and target. ships: the
    ships on the table, so hulks block lines of fire (s.34)."""
    phenomena = phenomena or []
    blast_markers = blast_markers or []
    return check_los_ships(ship, target_ship, phenomena, blast_markers, ships)


def _has_tracking_support(ship: Ship, all_ships: list = None) -> bool:
    """
    Check if this Tau ship is within range of a tracking system (Tau faction
    rules: "any Tau vessel within 10cm of a ship/station with tracking
    systems"; 20cm for the Custodian and the Orbital City). Checks the ship
    itself AND nearby friendly ships with tracking systems; it works even while
    the source is braced. Non-Tau ships never benefit.
    """
    if not (ship.faction or "").startswith("tau"):
        return False
    # Check self
    for rule in ship.special_rules:
        if rule.startswith("tracking_systems"):
            return True

    # Check nearby allies
    if all_ships:
        for s_dict in all_ships:
            ally = Ship.from_dict(s_dict) if isinstance(s_dict, dict) else s_dict
            if ally.id == ship.id or ally.player != ship.player:
                continue
            if ally.is_destroyed:
                continue
            for rule in ally.special_rules:
                if rule.startswith("tracking_systems"):
                    # Parse range from rule name (e.g. "tracking_systems_20")
                    parts = rule.split("_")
                    try:
                        ts_range = int(parts[-1])
                    except (ValueError, IndexError):
                        ts_range = 10
                    dist = ship.distance_to(ally)
                    if dist <= ts_range:
                        return True
    return False


_DICE_EXPR = re.compile(r"^(\d*)D([36])([+-]\d+)?$")


def is_dice_value(text: str) -> bool:
    """A random value printed as dice, e.g. D6, D6+1, 2D6+6, D3+3."""
    return bool(_DICE_EXPR.match((text or "").replace(" ", "").upper()))


def dice_value_average(text: str) -> int:
    """Rounded-down average of a dice value (for AI estimates and labels only)."""
    n, sides, add = _DICE_EXPR.match(text.replace(" ", "").upper()).groups()
    return int((int(n or 1) * (int(sides) + 1) / 2) + int(add or 0))


def dice_distribution(text: str) -> List[Tuple[int, float]]:
    """Every value of a dice expression with its probability, e.g. "D6+1" ->
    [(2, 1/6) ... (7, 1/6)]. A D3 is a D6 halved, rounding up."""
    n, sides, add = _DICE_EXPR.match(text.replace(" ", "").upper()).groups()
    n, add = int(n or 1), int(add or 0)
    faces = [1, 2, 3] if sides == "3" else [1, 2, 3, 4, 5, 6]
    dist = {0: 1.0}
    for _ in range(n):
        nxt: Dict[int, float] = {}
        for total, p in dist.items():
            for f in faces:
                nxt[total + f] = nxt.get(total + f, 0.0) + p / len(faces)
        dist = nxt
    return [(max(0, t + add), p) for t, p in sorted(dist.items())]


def strength_outcomes(weapon: Dict) -> List[Tuple[int, float]]:
    """A weapon's firepower / strength outcomes [(value, chance)]: its printed
    value, or every result of a random one (strength_dice), less a space hulk
    crit's `penalty` (never below zero)."""
    text = weapon.get("strength_dice")
    if text and is_dice_value(text):
        pen = int(weapon.get("penalty", 0) or 0)
        out: Dict[int, float] = {}
        for v, p in dice_distribution(text):
            k = max(0, v - pen)
            out[k] = out.get(k, 0.0) + p
        return sorted(out.items())
    return [(weapon.get("strength", 0) or 0, 1.0)]


def dice_value_mean(text: str) -> float:
    """The exact average of a dice value (D6+1 = 4.5; `dice_value_average`
    rounds down for labels and integer stats)."""
    return sum(v * p for v, p in dice_distribution(text))


def dice_value_max(text: str) -> int:
    n, sides, add = _DICE_EXPR.match(text.replace(" ", "").upper()).groups()
    return int(n or 1) * int(sides) + int(add or 0)


def roll_dice_value(text: str, dice: DiceRoller, label: str = "") -> int:
    """Roll a value printed as dice. Owner ruling: random Ork firepower and
    strength are rolled when they are used."""
    n, sides, add = _DICE_EXPR.match(text.replace(" ", "").upper()).groups()
    n = int(n or 1)
    if sides == "6":
        total = sum(dice.roll_d6(n, f"{label} ({text})"))
    else:
        total = sum(dice.roll_d3(f"{label} ({text})") for _ in range(n))
    return max(0, total + int(add or 0))


def _zzapp_firepower(attacker: Ship, weapon: Dict, dice: DiceRoller, gs) -> int:
    """The firepower of a zzapp gun printed with dice (only those: a zzapp gun
    with a fixed value, e.g. the Onslaught option's FP1, isn't rolled):
    rolled with D6s so the actual dice are seen (a D3 is a D6 halved,
    rounding up); a 1 on any of them puts a blast marker in contact with the
    ship's rear arc, once a turn."""
    n, sides, add = _DICE_EXPR.match(weapon["strength_dice"].replace(" ", "").upper()).groups()
    raw = dice.roll_d6(int(n or 1), f"{attacker.name} {weapon['name']} ({weapon['strength_dice']})")
    total = sum(raw) if sides == "6" else sum((r + 1) // 2 for r in raw)
    if 1 in raw and gs is not None:
        done = gs.__dict__.setdefault("_zzapp_blast", set())
        key = (gs.turn_number, attacker.id)
        if key not in done:
            done.add(key)
            back = math.radians(attacker.heading + 180)
            _place_shield_impacts(attacker, 1, gs, origin=(attacker.x + 50 * math.cos(back),
                                                           attacker.y + 50 * math.sin(back)))
            gs.add_log(f"  {attacker.name}'s zzapp gunz overload: a blast marker at its stern")
    return max(0, total + int(add or 0))


def weapon_fire_pool(attacker: Ship, weapon: Dict, w_idx: int, target_dist: float,
                     dice: DiceRoller, gs=None) -> Tuple[int, Optional[str], Optional[str]]:
    """Firepower/strength available to this weapon for a shot at a target
    target_dist away: (pool, range_mode, error).

    The first shot of the turn fixes the pool:
      - random values (strength_dice: the few weapons printed with dice, e.g.
        an Onslaught's Gunz FP D6+1; most Gunz are fixed) are rolled now, when
        the weapon is used (owner ruling);
      - Heavy Gunz use their bracketed value within 15cm, else the first value.
    Later shots (split fire) use what is left in attacker.weapons_remaining.
    Owner ruling on splitting Heavy Gunz: fire shared between targets uses the
    worse value, so once a shot used the within-15cm value ("close" mode) the
    rest may only go at targets within 15cm. Fire at the further target first
    to split at the 15cm+ value.
    Returns a printed value before crippled/special-order halving."""
    key = str(w_idx)
    remaining = (attacker.weapons_remaining or {}).get(key)
    mode = (attacker.weapon_pool_mode or {}).get(key)
    close = weapon.get("strength_close")
    if remaining is not None:
        if close is not None and mode == "close" and target_dist >= 15:
            return 0, mode, (f"{weapon['name']} already fired with their within-15cm "
                             f"firepower; when splitting between near and far targets, "
                             f"fire at the far target first (worse firepower is shared).")
        return remaining, mode, None
    if weapon.get("strength_dice"):
        if weapon.get("zzapp"):
            return _zzapp_firepower(attacker, weapon, dice, gs), None, None
        rolled = roll_dice_value(weapon["strength_dice"], dice,
                                 f"{attacker.name} {weapon['name']}")
        from .ork_clans import reroll_random            # Bad Moons, More Dakka!
        rolled = reroll_random(attacker, weapon, rolled, dice, gs,
                               f"{attacker.name} {weapon['name']}")
        return max(0, rolled - weapon.get("penalty", 0)), None, None   # space hulk crits
    if close is not None:
        if target_dist < 15:
            return close, "close", None
        return weapon["strength"], "long", None
    return weapon["strength"], None, None


def shot_weapon(weapon: Dict, strength: int) -> Dict:
    """Weapon dict for one shot with its firepower already decided."""
    d = {k: v for k, v in weapon.items() if k not in ("strength_close", "strength_dice")}
    d["strength"] = strength
    return d


def gunnery_kind(weapon: Dict) -> tuple:
    """Which gunnery weapon type a battery is, for s.13: a ship's macrobatteries
    of one type firing at one target total their firepower into one Gunnery
    table roll, while distinct types (a strike cruiser's bombardment cannon,
    a Kustom Kannon, Eldar or lightning-arc batteries) roll separately."""
    return (weapon.get("hits_on"), weapon.get("crit_on", 6), bool(weapon.get("eldar_battery")),
            bool(weapon.get("lightning_arc")), bool(weapon.get("kustom_kannon")))


def _braced(ship) -> bool:
    """On Brace for Impact (a star fort's basilica: when any quadrant is)."""
    from .star_forts import under_order
    return under_order(ship, SpecialOrder.BRACE_FOR_IMPACT.value)


def combined_battery(attacker: Ship, shots: List[Dict], target: Ship) -> Dict:
    """Owner ruling, s.13: every macrobattery of one gunnery type a ship fires
    at one target makes ONE Gunnery table roll on their total firepower.
    `shots` are the weapons with their firepower for this shot decided
    (shot_weapon); each is reduced by its own modifiers (orders, crippling,
    Brace), as capital ships in a squadron halve individually, then totalled
    (standing ruling: two FP3 on Burn Retros make 2 + 2 = 4). Escorts are the
    exception (s.8, Shooting by Squadrons): total first, then halve.
    Returns one weapon dict for resolve_batteries / fire_at_squadron."""
    if len(shots) == 1:
        return shots[0]
    d = {k: v for k, v in shots[0].items() if k not in ("strength_close", "strength_dice")}
    d["name"] = " + ".join(w.get("name", "battery") for w in shots)
    if attacker.ship_type == "escort":
        d["strength"] = sum(battery_base_firepower(attacker, w, target) for w in shots)
        d["combined_fp"] = effective_battery_firepower(attacker, d, target)
    else:
        d["combined_fp"] = sum(effective_battery_firepower(attacker, w, target) for w in shots)
    d["strength"] = d["combined_fp"]
    d["combined_of"] = len(shots)
    return d


def resolve_battery_group(attacker: Ship, target: Ship, shots: List[Dict], dice,
                          blast_markers, lock_on: bool = False, phenomena: list = None,
                          all_ships: list = None, no_column_shifts: bool = False,
                          group: List[Ship] = None, apply_hits=None,
                          range_cap: Optional[float] = None):
    """Fire a ship's macrobatteries of one gunnery type at one target as one
    attack (s.13, combined_battery). A target in a squadron of 2+ is fired on
    as the squadron, hits nearest first through apply_hits(ship, n) (s.8).
    `blast_markers` are the ones in play now (s.11: markers come into effect
    at once), or those from before the volley when different gunnery weapon
    types fire simultaneously. Returns (ShotResult, hits applied per ship id
    or None for a single target, whose hits the caller applies)."""
    weapon = combined_battery(attacker, shots, target)
    if group is not None and len(group) > 1:
        return fire_at_squadron(attacker, weapon, target, group, dice, apply_hits, lock_on,
                                blast_markers, phenomena, all_ships,
                                no_column_shifts=no_column_shifts, range_cap=range_cap)
    return resolve_batteries(attacker, target, weapon, dice, blast_markers, lock_on,
                             phenomena, all_ships, no_column_shifts=no_column_shifts), None


def battery_base_firepower(attacker: Ship, weapon: Dict,
                           target: Optional[Ship] = None) -> int:
    """Printed firepower for this shot. Ork Heavy Gunz have two values: the
    first at 15cm or more, the second (in brackets, "strength_close") within
    15cm (Ork faction rules). Range is measured as for the gunnery range shift."""
    close = weapon.get("strength_close")
    if close is not None and target is not None and shooting_distance(attacker, target) < 15:
        return close
    return weapon["strength"]


def effective_battery_firepower(attacker: Ship, weapon: Dict,
                                target: Optional[Ship] = None) -> int:
    """Return the effective firepower of a battery weapon after all modifiers."""
    if "combined_fp" in weapon:        # combined_battery: already totalled after modifiers
        return weapon["combined_fp"]
    from .chapter_tactics import reduce_for_movement_order, lightning_vanguard
    fp = battery_base_firepower(attacker, weapon, target)
    if attacker.is_crippled:
        fp = attacker.crippled_value(fp)
    if attacker.special_order in (
        SpecialOrder.ALL_AHEAD_FULL.value,
        SpecialOrder.BURN_RETROS.value,
        SpecialOrder.COME_TO_NEW_HEADING.value,
    ):
        # Lightning Thrusters: a vanguard cruiser on All Ahead Full fires its
        # macrobatteries at full effectiveness unless it turned this move
        from .tyranids import tenacity_full      # Tyranid Tenacity: full strength
        if not (attacker.special_order == SpecialOrder.ALL_AHEAD_FULL.value
                and lightning_vanguard(attacker) and attacker.turns_used_this_turn == 0) \
                and not tenacity_full(attacker, weapon):
            fp = reduce_for_movement_order(attacker, fp, gunnery=True)
    if _braced(attacker):
        fp = (fp + 1) // 2
    if armament_halved(attacker):
        fp = (fp + 1) // 2         # Navigate the Storm: recovering from the warp
    if any(c.get("crit_type") == "station_batteries_half" for c in attacker.critical_damage):
        fp = (fp + 1) // 2         # a star fort quadrant's Macrobatteries Damaged
    if target is not None and _in_field_together(attacker, target):
        fp = (fp + 1) // 2         # s.39: firing inside an asteroid field, half firepower
    return fp


def _in_field_together(a: Ship, b: Ship) -> bool:
    from .optional_rules import shared_asteroid_field, phenomena
    phen = phenomena()
    return bool(phen) and shared_asteroid_field(a, b, phen) is not None


def _battery_orientation(attacker: Ship, target: Ship, weapon: Optional[Dict],
                         target_type: str) -> str:
    """The target's aspect on the Gunnery table. Necron lightning arcs (Xenos
    p.40) treat every non-defence target as closing."""
    if weapon and weapon.get("lightning_arc") and target_type != "defense":
        return "closing"
    return attacker.get_target_orientation(target)


def gunnery_target_type(ship: Ship) -> str:
    """Gunnery table target type for a ship: capital, escort or defense.

    A ship that moved less than 5cm in its last movement phase (for any
    reason) counts as Defenses (core rules s.10, Movement).
    """
    if ship.last_move_cm is not None and ship.last_move_cm < 5:
        return "defense"
    if ship.ship_type in ("battleship", "cruiser"):
        return "capital"
    if ship.ship_type == "escort":
        return "escort"
    return "defense"


@_rec.logged("fire", lambda r, A: (_rec.current_gs(), dict(
    ship=A["attacker"].id, target=A["target"].id, what="battery", hits=r.hits,
    weapon=_rec.weapon_label(A["attacker"], A["weapon"]), lock_on=A["lock_on"])))
def resolve_batteries(attacker: Ship, target: Ship, weapon: Dict,
                      dice: DiceRoller, blast_markers: List[BlastMarker],
                      lock_on: bool = False,
                      phenomena: list = None,
                      all_ships: list = None,
                      no_column_shifts: bool = False) -> ShotResult:
    """Resolve a weapons battery attack."""
    from .dark_eldar import mimic_reveal
    mimic_reveal(_rec.current_gs(), attacker.id)       # firing reveals a mimic engine
    result = ShotResult(weapon["name"], "battery")
    firepower = effective_battery_firepower(attacker, weapon, target)

    if firepower <= 0:
        result.description = f"{weapon['name']}: no firepower available"
        return result

    # Determine target type for gunnery table
    target_type = gunnery_target_type(target)

    # Determine orientation (Necron lightning arcs: every non-defence target closing)
    target_orientation = _battery_orientation(attacker, target, weapon, target_type)

    # Get column and shifts
    column = get_gunnery_column(target_type, target_orientation)
    shifts = 0 if no_column_shifts else get_column_shifts(
        attacker, target, blast_markers, phenomena, all_ships, weapon)

    # Look up dice count
    num_dice = lookup_gunnery_dice(firepower, column, shifts)

    if num_dice <= 0:
        result.description = f"{weapon['name']}: FP {firepower}, 0 dice to roll"
        return result

    # Roll dice (bombardment cannons / killkannons always hit on 4+)
    armor = weapon.get("hits_on") or target.armor_vs(attacker.x, attacker.y)

    result.dice_rolled = dice.roll_d6(
        num_dice,
        f"{attacker.name} batteries vs {target.name} "
        f"(FP {firepower}, {target_orientation} {target_type}, need {armor}+)")

    result.hits = sum(1 for d in result.dice_rolled if d >= armor)

    # Lock On rerolls
    if lock_on and result.hits < num_dice:
        misses = [d for d in result.dice_rolled if d < armor]
        if misses:
            result.reroll_dice = dice.roll_d6(
                len(misses), f"{attacker.name} Lock On rerolls")
            extra_hits = sum(1 for d in result.reroll_dice if d >= armor)
            result.hits += extra_hits

    col_desc = f"col {column}" + (f" shifted {shifts:+d}" if shifts else "")
    result.description = (
        f"{weapon['name']}: FP {firepower} vs {target_orientation} {target_type} "
        f"({col_desc}) = {num_dice} dice vs {armor}+ = {result.hits} hits")

    return result


def resolve_siege_cannons(attacker: Ship, target: Ship, macro_weapons: List[Dict],
                          bc_weapons: List[Dict], dice: DiceRoller,
                          blast_markers: List[BlastMarker], lock_on: bool = False,
                          phenomena: list = None, all_ships: list = None,
                          no_column_shifts: bool = False) -> Tuple[ShotResult, ShotResult]:
    """Siege Cannons Chapter tactic: a battle barge or strike cruiser firing its
    macrobatteries and bombardment cannons together adds both firepowers and
    looks up the to-hit rolls on the gunnery table. Rolls in excess of the
    bombardment cannons' firepower are made by the macrobatteries (vs Armour),
    the rest by the bombardment cannons (4+, crits on 4+).
    Returns (macrobattery result, bombardment cannon result)."""
    macro = ShotResult("Macrobatteries (Siege Cannons)", "battery")
    bc = ShotResult("Bombardment cannons (Siege Cannons)", "battery")
    macro_fp = sum(effective_battery_firepower(attacker, w, target) for w in macro_weapons)
    bc_fp = sum(effective_battery_firepower(attacker, w, target) for w in bc_weapons)
    target_type = gunnery_target_type(target)
    orientation = attacker.get_target_orientation(target)
    column = get_gunnery_column(target_type, orientation)
    shifts = 0 if no_column_shifts else get_column_shifts(
        attacker, target, blast_markers, phenomena, all_ships)
    num = lookup_gunnery_dice(macro_fp + bc_fp, column, shifts)
    macro_rolls = max(0, num - bc_fp)
    bc_rolls = num - macro_rolls
    armour = target.armor_vs(attacker.x, attacker.y)
    for res, n, need in ((macro, macro_rolls, armour), (bc, bc_rolls, 4)):
        if n <= 0:
            continue
        res.dice_rolled = dice.roll_d6(n, f"{attacker.name} {res.weapon_name} vs "
                                          f"{target.name} (need {need}+)")
        res.hits = sum(1 for d in res.dice_rolled if d >= need)
        if lock_on and res.hits < n:
            misses = n - res.hits
            res.reroll_dice = dice.roll_d6(misses, f"{attacker.name} Lock On rerolls")
            res.hits += sum(1 for d in res.reroll_dice if d >= need)
    col_desc = f"col {column}" + (f" shifted {shifts:+d}" if shifts else "")
    macro.description = (f"Siege Cannons: FP {macro_fp}+{bc_fp} vs {orientation} {target_type} "
                         f"({col_desc}) = {num} dice: {macro_rolls} macrobattery vs {armour}+ "
                         f"= {macro.hits} hits")
    bc.description = f"  {bc_rolls} bombardment cannon dice vs 4+ = {bc.hits} hits"
    return macro, bc


def resolve_combined_batteries(primary_attacker: Ship,
                               contributions: List[Tuple[Ship, Dict]],
                               target: Ship,
                               dice: DiceRoller,
                               blast_markers: List[BlastMarker],
                               lock_on: bool = False,
                               phenomena: list = None,
                               all_ships: list = None,
                               no_column_shifts: bool = False) -> ShotResult:
    """Pool battery firepower from multiple squadron ships into one gunnery roll.

    contributions: list of (attacker_ship, battery_weapon_dict) pairs all firing
    at `target`.  Firepower is summed after per-ship modifiers; orientation, column
    shifts, and armour facing are taken from `primary_attacker`.
    """
    contributors = [a.name for a, _ in contributions]
    result = ShotResult(f"Squadron fire ({', '.join(contributors)})", "battery")

    # Escorts total their firepower first and then halve it (rounding up);
    # capital ships halve individually (s.8, Shooting by Squadrons)
    escorts = [(a, w) for a, w in contributions if a.ship_type == "escort"]
    others = [(a, w) for a, w in contributions if a.ship_type != "escort"]
    total_fp = sum(effective_battery_firepower(a, w, target) for a, w in others)
    if escorts:
        esc_fp = sum(battery_base_firepower(a, w, target) for a, w in escorts)
        lead = escorts[0][0]
        if lead.special_order in (SpecialOrder.ALL_AHEAD_FULL.value,
                                  SpecialOrder.BURN_RETROS.value,
                                  SpecialOrder.COME_TO_NEW_HEADING.value):
            esc_fp = (esc_fp + 1) // 2
        if lead.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
            esc_fp = (esc_fp + 1) // 2
        total_fp += esc_fp
    if total_fp <= 0:
        result.description = "Combined squadron fire: no firepower available"
        return result

    target_type = gunnery_target_type(target)

    target_orientation = primary_attacker.get_target_orientation(target)
    column = get_gunnery_column(target_type, target_orientation)
    shifts = (0 if no_column_shifts
              else get_column_shifts(primary_attacker, target, blast_markers,
                                     phenomena, all_ships))
    num_dice = lookup_gunnery_dice(total_fp, column, shifts)

    if num_dice <= 0:
        result.description = (
            f"Squadron batteries: pooled FP {total_fp}, 0 dice to roll")
        return result

    armor = target.armor_vs(primary_attacker.x, primary_attacker.y)

    result.dice_rolled = dice.roll_d6(
        num_dice,
        f"Squadron fire vs {target.name} "
        f"(pooled FP {total_fp}, {target_orientation} {target_type}, need {armor}+)")
    result.hits = sum(1 for d in result.dice_rolled if d >= armor)

    if lock_on and result.hits < num_dice:
        misses = [d for d in result.dice_rolled if d < armor]
        if misses:
            result.reroll_dice = dice.roll_d6(
                len(misses), "Squadron Lock On rerolls")
            result.hits += sum(1 for d in result.reroll_dice if d >= armor)

    col_desc = f"col {column}" + (f" shifted {shifts:+d}" if shifts else "")
    result.description = (
        f"Squadron fire [{', '.join(contributors)}]: "
        f"pooled FP {total_fp} vs {target_orientation} {target_type} "
        f"({col_desc}) = {num_dice} dice vs {armor}+ = {result.hits} hits")

    return result


def ordnance_fire_dice(attacker: Ship, weapon: Dict, x: float, y: float, gs,
                       avail: int) -> int:
    """Dice a direct-fire weapon rolls at an ordnance marker (s.30): gunnery
    on the Ordnance column with range, blast marker and special-rule shifts
    (no target aspect); lances their firepower."""
    wtype = weapon.get("weapon_type", "")
    if wtype == "lance":
        return avail
    if wtype != "battery":
        return 0
    from .tables import lookup_gunnery_dice, COL_ABEAM_ESCORT
    from .los import check_los
    dist = math.hypot(x - attacker.x, y - attacker.y)
    shifts = -1 if dist < 15 else (
        1 if dist > 30 and "refit:turbo_weapons" not in attacker.special_rules else 0)
    shifts += check_los(attacker.x, attacker.y, x, y, gs.get_phenomena(),
                        gs.get_blast_markers()).get("column_shifts", 0)
    if "targeting_matrix" in attacker.special_rules:
        shifts -= 1
    return lookup_gunnery_dice(avail, COL_ABEAM_ESCORT, shifts)


def fire_at_ordnance(attacker: Ship, weapon: Dict, marker_id: str, gs, dice,
                     avail: int) -> Dict:
    """Shoot one weapon at an enemy marker (s.30): 6+ to hit (bombardment
    cannons 4+); one hit removes the marker, or its whole wave. Returns
    {"dice", "hits", "removed": [ids]}."""
    m = next((o for o in gs.ordnance if o["id"] == marker_id), None)
    if m is None:
        return {"dice": 0, "hits": 0, "removed": []}
    n = ordnance_fire_dice(attacker, weapon, m["x"], m["y"], gs, avail)
    if n <= 0:
        return {"dice": 0, "hits": 0, "removed": []}
    need = weapon.get("hits_on") or (4 if "ordnance_shots_4plus" in attacker.special_rules else 6)
    rolls = dice.roll_d6(n, f"{weapon['name']} vs {m['ordnance_type']} ({need}+ to hit)")
    hits = sum(1 for r in rolls if r >= need)
    removed = []
    if hits:
        from .waves import whole_wave_ids
        removed = list(whole_wave_ids(gs, marker_id))
        gs.ordnance = [o for o in gs.ordnance if o["id"] not in set(removed)]
    return {"dice": n, "hits": hits, "removed": removed}


def disruptor_vs_ordnance(ship: Ship, marker_id: str, gs, dice) -> bool:
    """Pthuxutl disruptor cannon (05_rogue-traders.md): it "may fire on any
    ordnance marker or wave that attacks the ship, making a single roll
    to-hit immediately before turrets are fired". Readings: the roll needs a
    6, as any shot at ordnance (s.30); a hit removes the marker or its whole
    wave; once per attack, whether or not the cannon fired this turn, unless
    a critical hit has silenced it; it always fires (it costs nothing).
    Returns True if the attacking ordnance is gone."""
    w = next((w for w in ship.weapons if w.get("disruptor_cannon")), None)
    if w is None or ship.status != "active" or weapon_disabled_by_crit(ship, w):
        return False
    m = next((o for o in gs.ordnance if o["id"] == marker_id), None)
    if m is None or m.get("owner_player") == ship.player:
        return False
    roll = dice.roll_d6(1, f"{ship.name} disruptor cannon vs {m['ordnance_type']} (6 to hit)")[0]
    if roll < 6:
        gs.add_log(f"  {ship.name}'s disruptor cannon misses the incoming ordnance ({roll})")
        return False
    from .waves import whole_wave_ids
    gone = set(whole_wave_ids(gs, marker_id))
    gs.ordnance = [o for o in gs.ordnance if o["id"] not in gone]
    gs.add_log(f"  {ship.name}'s disruptor cannon destroys the incoming ordnance "
               f"({len(gone)} marker(s))")
    return True


def cutting_beam_firepower(ship: Ship, dist: float) -> int:
    """Demiurg cutting beam (lance, 15cm, front): FP 1 + each blast marker the
    ship collected in its movement phase, at most 8; beyond 15cm two markers
    are expended to reach 30cm and the rest add firepower."""
    markers = ship.collected_blast_markers
    if dist > 15:
        markers -= 2
    return min(8, 1 + max(0, markers))


@_rec.logged("fire", lambda r, A: (_rec.current_gs(), dict(
    ship=A["attacker"].id, target=A["target"].id, what="lance", hits=r.hits,
    weapon=_rec.weapon_label(A["attacker"], A["weapon"]), lock_on=A["lock_on"])))
def resolve_lances(attacker: Ship, target: Ship, weapon: Dict,
                   dice: DiceRoller, lock_on: bool = False, gs=None) -> ShotResult:
    """Resolve a lance weapon attack."""
    from .dark_eldar import mimic_reveal
    mimic_reveal(_rec.current_gs(), attacker.id)
    result = ShotResult(weapon["name"], "lance")
    strength = lance_strength(attacker, target, weapon, weapon["strength"])
    # Low orbit (s.39): lances need a 4+ to fire at all
    from .low_orbit import needs_fire_roll
    if strength > 0 and needs_fire_roll(attacker):
        r = dice.roll_d6(1, f"{attacker.name} {weapon['name']} fires in low orbit on 4+")[0]
        if r < 4:
            result.description = f"{weapon['name']}: fails to fire in low orbit (rolled {r})"
            return result

    if strength <= 0:
        result.description = f"{weapon['name']}: no strength available"
        return result

    # Lances hit on 4+ regardless of armor (Ork Zzapp Gunz on 5+); Tyranid
    # bio-plasma hits targets more than 15cm away only on a 6 (Xenos p.106)
    need = weapon.get("hits_on", 4)
    if weapon.get("bio_plasma") and shooting_distance(attacker, target) > 15:
        need = 6
    result.dice_rolled = dice.roll_d6(
        strength, f"{attacker.name} lances vs {target.name} (need {need}+)")

    if weapon.get("de_phantom"):
        # Dark Eldar phantom lances (Xenos p.5): 1 hit on a 4, 2 on 5+
        def _de_value(d):
            return 2 if d >= need + 1 else (1 if d >= need else 0)
        result.hits = sum(_de_value(d) for d in result.dice_rolled)
        misses = [d for d in result.dice_rolled if d < need]
        if lock_on and misses:
            result.reroll_dice = dice.roll_d6(len(misses), f"{attacker.name} Lock On re-rolls")
            result.hits += sum(_de_value(d) for d in result.reroll_dice)
        result.hits -= _holofield(attacker, target, result.hits, dice)
        result.hits -= _shadowfield(target, result.hits, dice, gs, attacker)
        result.description = (f"{weapon['name']}: Str {strength} vs {target.name} = "
                              f"{result.hits} hits")
        return result

    if weapon.get("pulsar") or weapon.get("phantom"):
        result.hits = _eldar_lance_hits(attacker, target, weapon, result, dice, need,
                                        lock_on)
        result.hits -= _holofield(attacker, target, result.hits, dice)
        result.hits -= _shadowfield(target, result.hits, dice, gs, attacker)
        result.description = (f"{weapon['name']}: Str {strength} vs {target.name} = "
                              f"{result.hits} hits")
        return result

    result.hits = sum(1 for d in result.dice_rolled if d >= need)

    # Lock On rerolls
    if lock_on and result.hits < strength:
        misses = [d for d in result.dice_rolled if d < need]
        if misses:
            result.reroll_dice = dice.roll_d6(
                len(misses), f"{attacker.name} Lock On lance rerolls")
            extra_hits = sum(1 for d in result.reroll_dice if d >= need)
            result.hits += extra_hits

    if weapon.get("warp_cannon"):
        # Activated Blackstone warp cannons: past shields, holofields, reactive
        # hulls and every other special defence (Brace still saves)
        result.bypass_hits = result.hits
        result.description = (f"{weapon['name']}: Str {strength} warp cannons vs {target.name} "
                              f"({need}+) = {result.hits} hits (ignore shields and defences)")
        return result
    if weapon.get("bio_plasma"):
        # Bio-plasma passes through shields; holofields and other defences work
        result.hits -= _holofield(attacker, target, result.hits, dice)
        result.hits -= _shadowfield(target, result.hits, dice, gs, attacker)
        result.bypass_hits = result.hits
        result.description = (f"{weapon['name']}: Str {strength} bio-plasma vs {target.name} "
                              f"({need}+) = {result.hits} hits (ignore shields)")
        return result
    if weapon.get("particle_whip") or weapon.get("shield_bypass_6"):
        # 6s bypass shields and holofields (anything but Brace); also a
        # Mechanicus Experimental Ship's dorsal / prow lances
        result.bypass_hits = sum(1 for d in list(result.dice_rolled) + list(result.reroll_dice)
                                 if d == 6)
    result.hits -= _holofield(attacker, target, result.hits - getattr(result, "bypass_hits", 0),
                              dice)
    saved = _shadowfield(target, result.hits, dice, gs, attacker)
    if saved:
        result.hits -= saved
        result.bypass_hits = min(getattr(result, "bypass_hits", 0), result.hits)
    if weapon.get("ether_cannon") and result.hits > 0 and gs is not None:
        ether_overload(attacker, target, dice, gs)
    result.description = (
        f"{weapon['name']}: Str {strength} lances vs {target.name} "
        f"(4+) = {result.hits} hits")

    return result


ETHER_TAG = "ether_used:"


def ether_overload(attacker: Ship, target: Ship, dice: DiceRoller, gs) -> bool:
    """The Fra'al Ether Cannon (05_rogue-traders.md): "once per turn, after at
    least one hit and before damage, roll a D6, and if it beats the target's
    starting shield value, overload all its shields (place blast markers) then
    apply damage". The markers go in contact as shield impacts (one per shield
    still up). Returns True if the shields were overloaded."""
    a = gs.get_ship_by_id(attacker.id) or attacker
    tag = f"{ETHER_TAG}{gs.turn_number}"
    if tag in (a.special_rules or []):
        return False
    a.special_rules = [r for r in (a.special_rules or []) if not r.startswith(ETHER_TAG)] + [tag]
    gs.update_ship(a)
    roll = dice.roll_d6(1, f"{attacker.name} Ether Cannon: beat {target.name}'s starting "
                           f"shields ({target.shields_max})")[0]
    if roll <= (target.shields_max or 0):
        gs.add_log(f"  Ether Cannon: rolled {roll}, {target.name}'s shields hold")
        return False
    t = gs.get_ship_by_id(target.id) or target
    up = current_shields(t, gs.get_blast_markers())
    if up > 0:
        _place_shield_impacts(t, up, gs, origin=(attacker.x, attacker.y), attacker_key=attacker.id)
    gs.add_log(f"  Ether Cannon: rolled {roll}, {target.name}'s shields OVERLOAD "
               + (f"({up} blast marker(s))" if up else "(already down)"))
    return True


def lance_strength(attacker: Ship, target: Ship, weapon: Dict, strength: int,
                   now: bool = True) -> int:
    """A lance's strength as it fires: the Demiurg cutting beam by range, then
    halved (rounding up) for crippling, movement orders, Brace, Navigate the
    Storm's recovery and firing inside an asteroid field (s.39). now=False:
    a shot next turn (the AI's threat estimates), crippling only (this
    turn's orders will have ended)."""
    if weapon.get("cutting_beam"):
        strength = cutting_beam_firepower(attacker, shooting_distance(attacker, target))
    if attacker.is_crippled:
        strength = attacker.crippled_value(strength)
    if not now:
        return strength
    from .tyranids import tenacity_full
    if attacker.special_order in (
        SpecialOrder.ALL_AHEAD_FULL.value,
        SpecialOrder.BURN_RETROS.value,
        SpecialOrder.COME_TO_NEW_HEADING.value,
    ) and not tenacity_full(attacker, weapon):      # Tyranid Tenacity: full strength
        from .refits import motion_tracking
        mt = motion_tracking(attacker, strength)    # Motion-Tracking Targeters (refit)
        strength = mt if mt is not None else (strength + 1) // 2
    if _braced(attacker):
        strength = (strength + 1) // 2
    if armament_halved(attacker):
        strength = (strength + 1) // 2     # Navigate the Storm: recovering from the warp
    if _in_field_together(attacker, target):
        strength = (strength + 1) // 2     # s.39: firing inside an asteroid field
    return strength


def lance_die_hits(weapon: Dict, need: Optional[int] = None) -> float:
    """Expected hits from one lance die, by the weapon's own rules (as
    resolve_lances rolls them): 4+ (or `hits_on`, Ork zzapp gunz 5+); Dark
    Eldar phantom lances 1 hit on the need, 2 above it; Eldar phantom lances 1
    on the need to 5, 2 on a 6; pulsars a hit and up to two follow-ups."""
    if need is None:
        need = weapon.get("hits_on") or 4
    if need > 6:
        return 0.0
    p = (7 - need) / 6.0
    if weapon.get("de_phantom"):
        return 1 / 6.0 + 2 * (6 - need) / 6.0
    if weapon.get("phantom"):
        return (6 - need) / 6.0 + 2 / 6.0
    if weapon.get("pulsar"):
        return p + p * p + p ** 3
    return p


def lance_expected(attacker: Ship, weapon: Dict, target: Ship,
                   now: bool = True) -> Tuple[float, float]:
    """(expected hits, the part that bypasses shields) of a lance weapon fired
    from where `attacker` stands at `target`, as resolve_lances resolves it
    (To do 30, owner: each faction's lance rules): its strength as it fires
    (lance_strength, a random strength over its outcomes), the per-die value
    (lance_die_hits), Tyranid bio-plasma only on a 6 beyond 15cm and wholly past
    shields, Necron particle whips' 6s past shields, then the holofield save by
    range (on the hits that aren't bypassing, all of them for bio-plasma) and
    the shadowfield save. Lock On's re-rolls and low orbit's 4+ to fire aren't
    counted. now=False: a shot next turn (lance_strength)."""
    outcomes = strength_outcomes(weapon)
    dist = shooting_distance(attacker, target)
    need = weapon.get("hits_on") or 4
    if weapon.get("bio_plasma") and dist > 15:
        need = 6
    per_die = lance_die_hits(weapon, need)
    if weapon.get("bio_plasma"):
        bypass_die = per_die
    elif weapon.get("particle_whip") or weapon.get("shield_bypass_6"):
        bypass_die = 1 / 6.0 if need <= 6 else 0.0
    else:
        bypass_die = 0.0
    n = sum(q * lance_strength(attacker, target, weapon, v, now) for v, q in outcomes)
    if weapon.get("warp_cannon"):
        return n * per_die, n * per_die          # past shields and every defence
    hits, bypass = n * per_die, n * bypass_die
    if weapon.get("ether_cannon") and (target.shields_max or 0) > 0:
        # its D6 beats the starting shields: they overload, its hits go past
        p = max(0.0, 6 - target.shields_max) / 6.0
        bypass = bypass + (hits - bypass) * p
    if "holofield" in (target.special_rules or []):
        from .eldar import p_holofield_save
        keep = 1.0 - p_holofield_save(dist)
        if weapon.get("bio_plasma"):
            hits *= keep
            bypass *= keep
        else:
            hits = bypass + (hits - bypass) * keep
    from .dark_eldar import shadowfield_need
    sf = shadowfield_need(target)
    if sf is not None:
        keep = 1.0 - (7 - sf) / 6.0
        hits *= keep
        bypass *= keep
    return hits, bypass


def _shadowfield(target: Ship, hits: int, dice: DiceRoller, gs=None, attacker=None) -> int:
    """Dark Eldar shadowfields (Xenos p.5) against lance hits: 2+, +1 per
    tracking mark, at most 6+; with the game state each save places a blast
    marker in contact (Remastered switch)."""
    from .dark_eldar import shadowfield_saves
    origin = (attacker.x, attacker.y) if attacker is not None else None
    return shadowfield_saves(dice, target, hits, "lances", gs, origin)


def _holofield(attacker: Ship, target: Ship, hits: int, dice: DiceRoller) -> int:
    """Eldar holofields (MMS p.4) against lances and other direct attacks off
    the gunnery table: a save per hit by range (5+ beyond 30cm, 6+ at 15-30cm,
    none under 15cm); a saved hit is thwarted (no blast marker, no damage)."""
    if hits <= 0 or "holofield" not in (target.special_rules or []):
        return 0
    from .eldar import holofield_saves
    return holofield_saves(dice, hits, shooting_distance(attacker, target),
                           f"{target.name} holofield")


def _eldar_lance_hits(attacker: Ship, target: Ship, weapon: Dict, result, dice: DiceRoller,
                      need: int, lock_on: bool) -> int:
    """Pulsar lances (MMS p.4): a hit gives another attack, and a second hit a
    third (at most three hits a shot); on Lock On only the first miss is
    re-rolled. Phantom lances: 1 hit on a 4 or 5, 2 on a 6 (Lock On re-rolls
    misses as usual)."""
    if weapon.get("phantom"):
        def value(d):
            return 2 if d >= 6 else (1 if d >= need else 0)
        hits = sum(value(d) for d in result.dice_rolled)
        misses = [d for d in result.dice_rolled if d < need]
        if lock_on and misses:
            result.reroll_dice = dice.roll_d6(len(misses), f"{attacker.name} Lock On re-rolls")
            hits += sum(value(d) for d in result.reroll_dice)
        return hits
    hits = 0
    rerolled = False
    for d in result.dice_rolled:
        if d < need and lock_on and not rerolled:
            rerolled = True
            d = dice.roll_d6(1, f"{attacker.name} Lock On re-roll (first miss)")[0]
        if d < need:
            continue
        hits += 1
        for _k in range(2):                  # the follow-up attacks
            if dice.roll_d6(1, f"{attacker.name} pulsar follow-up (need {need}+)")[0] < need:
                break
            hits += 1
    return hits


@_rec.logged("fire", lambda r, A: (A["game_state"], dict(
    ship=A["attacker"].id, at=[A["target_x"], A["target_y"]], what="nova_cannon", result=r)))
def resolve_nova_cannon(attacker: Ship, target_x: float, target_y: float,
                        dice: DiceRoller, game_state: GameState) -> Dict:
    """
    Resolve a nova cannon shot.
    Returns dict with hits per ship and blast marker placements.
    """
    dist = math.sqrt((attacker.x - target_x)**2 + (attacker.y - target_y)**2)

    # Cannot fire if crippled or on special orders other than Lock On/Reload/None
    if attacker.is_crippled:
        return {"error": "Crippled ships cannot fire nova cannon"}

    if attacker.special_order not in (SpecialOrder.NONE.value,
                                      SpecialOrder.LOCK_ON.value,
                                      SpecialOrder.RELOAD_ORDNANCE.value):
        return {"error": f"Cannot fire nova cannon on {attacker.special_order}"}

    if dist < 30 or dist > 150:
        return {"error": f"Target at {dist:.1f}cm, nova cannon range is 30-150cm"}
    from .low_orbit import needs_fire_roll
    if needs_fire_roll(attacker):
        r = dice.roll_d6(1, f"{attacker.name} nova cannon fires in low orbit on 4+")[0]
        if r < 4:
            return {"error": f"the nova cannon fails to fire in low orbit (rolled {r})"}

    # Scatter
    if dist <= 45:
        scatter_dice = 1
    elif dist <= 60:
        scatter_dice = 2
    else:
        scatter_dice = 3

    # Dark Eldar shadowfields, XR (Xenos p.5): aimed at a shadowfielded ship,
    # the nova cannon scatters +1D6cm, even on a 'Hit' (reading: the ship whose
    # base the aim point is on, else the nearest within the template). Owner
    # ruling 2026-12-03: replaced by a shadowfield save against each nova
    # cannon hit (`rule_shadowfield_nova`, on by default; off: XR)
    from .dark_eldar import has_shadowfield, shadowfield_need_vs, shadowfield_saves
    sf_save = getattr(game_state, "rule_shadowfield_nova", True)
    near = [s for s in game_state.get_ships() if not s.is_destroyed and math.hypot(
        s.x - target_x, s.y - target_y) <= s.base_radius + NOVA_CANNON_TEMPLATE_RADIUS_CM]
    aimed = min(near, key=lambda s: math.hypot(s.x - target_x, s.y - target_y), default=None)
    shadow = aimed is not None and has_shadowfield(aimed) and not sf_save

    is_hit = dice.roll_scatter(f"Nova cannon scatter ({scatter_dice}D6 if miss)")

    result = {"hit": False, "scatter_distance": 0, "template_x": target_x,
              "template_y": target_y, "ship_hits": {}, "blast_markers": []}

    if shadow:
        game_state.add_log(f"  {aimed.name} shadowfield: the nova cannon scatters +1D6cm")
        scatter_dice = scatter_dice + 1 if not is_hit else 1
        is_hit = False

    if not is_hit:
        scatter_roll = dice.roll_d6(scatter_dice, "Scatter distance")
        scatter_dist = sum(scatter_roll)
        scatter_angle = dice.roll_scatter_direction()

        # Move template
        rad = math.radians(scatter_angle)
        result["template_x"] = target_x + scatter_dist * math.cos(rad)
        result["template_y"] = target_y + scatter_dist * math.sin(rad)
        result["scatter_distance"] = scatter_dist

    # Check what the template hits (5cm diameter circle, 1.2cm center hole)
    template_x = result["template_x"]
    template_y = result["template_y"]
    template_radius = NOVA_CANNON_TEMPLATE_RADIUS_CM
    center_radius = NOVA_CANNON_CENTER_HOLE_RADIUS_CM

    any_ship_hit = False
    for s in game_state.get_ships():
        if s.is_destroyed:
            continue
        base_r = s.base_radius
        dist_to_template = math.sqrt((s.x - template_x)**2 + (s.y - template_y)**2)

        if dist_to_template <= center_radius + base_r:
            # Base touches center hole: D6 hits ignoring armor
            hits = sum(dice.roll_d6(1, f"Nova cannon D6 hits on {s.name} (center)"))
            result["ship_hits"][s.id] = {"hits": hits, "ignores_armor": True}
            any_ship_hit = True
        elif dist_to_template <= template_radius + base_r:
            # Base touches template: 1 automatic hit
            result["ship_hits"][s.id] = {"hits": 1, "ignores_armor": True}
            any_ship_hit = True

    if sf_save:
        for sid, hd in result["ship_hits"].items():
            s = game_state.get_ship_by_id(sid)
            if s is not None and shadowfield_need_vs(game_state, s, "nova") is not None:
                saved = shadowfield_saves(dice, s, hd["hits"], "nova cannon", game_state,
                                          (template_x, template_y))
                if saved:
                    game_state.add_log(f"  {s.name} shadowfield saves {saved} nova "
                                       f"cannon hit(s)")
                    hd["hits"] -= saved

    if not any_ship_hit:
        # Place blast marker at template center
        result["blast_markers"].append((template_x, template_y))

    result["hit"] = any_ship_hit or is_hit
    return result


def offer_brace(game_state: GameState, ship: Ship, attacker_key: str,
                attacker_name: str, expected: float) -> bool:
    """A ship about to take damage may Brace for Impact before the damage is
    rolled (s.7). The game sets game_state.brace_hook (asks the player, or the
    AI for its own ships); without it only a ship already braced counts.
    Returns True if the ship is braced."""
    fresh = game_state.get_ship_by_id(ship.id) or ship
    if fresh.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
        return True
    hook = getattr(game_state, "brace_hook", None)
    if hook is None or fresh.status != "active" or fresh.is_destroyed:
        return False
    from .aa_turn import brace_is_reactive
    if not brace_is_reactive(game_state):
        return False                # AA: Brace is a command-phase order
    from .scenarios import orders_forbidden, BRACE
    if orders_forbidden(game_state, fresh, BRACE):
        return False
    return bool(hook(fresh, attacker_key, attacker_name, expected))


SHIELD_IMPACT_OFFSET_CM = 1.2      # marker centre beyond the base edge (touching)
SHIELD_IMPACT_SPACING_CM = 2.2     # marker centres closer than this overlap


def _place_shield_impacts(target: Ship, n: int, game_state: GameState,
                          origin: Optional[Tuple[float, float]] = None,
                          attacker_key: str = "") -> None:
    """Shield impacts (s.11): one blast marker touching the target's base per
    hit blocked, as close as possible to the origin of the attack, fanned out
    so markers don't overlap. Avoid overlapping other blast markers and
    touching nearby ships not in base contact; if forced to choose, overlap
    other blast markers first. No fixed limit per turn."""
    from .geometry import BLAST_MARKER_RADIUS_CM, BASE_CONTACT_MARGIN_CM
    r = target.base_radius + SHIELD_IMPACT_OFFSET_CM
    a0 = (math.atan2(origin[1] - target.y, origin[0] - target.x)
          if origin else math.radians(target.heading))
    step = 2 * math.asin(min(1.0, (SHIELD_IMPACT_SPACING_CM / 2) / r))
    n_slots = max(1, int(2 * math.pi / step))
    order = [0]
    for k in range(1, n_slots // 2 + 1):
        order += [k, -k]
    angles = [a0 + k * step for k in order][:n_slots]
    others = [s for s in game_state.get_ships()
              if s.id != target.id and not s.is_disengaged and s.status != "destroyed"
              and math.hypot(s.x - target.x, s.y - target.y)
              > s.base_radius + target.base_radius + BASE_CONTACT_MARGIN_CM]
    turn_label = f"shield_impact_t{game_state.turn_number}"
    placed_now = []
    for j in range(n):
        existing = game_state.get_blast_markers()

        def spot(a):
            return (target.x + r * math.cos(a), target.y + r * math.sin(a))

        def overlaps(xy, markers):
            return any(math.hypot(xy[0] - m.x, xy[1] - m.y) < SHIELD_IMPACT_SPACING_CM - 1e-3
                       for m in markers)

        # Remastered spill-over limit (optional, s.11): one round of shooting by
        # a ship or squadron touches at most the target and one other ship;
        # ships in base contact with (or overlapping) the target are exempt.
        spill = getattr(game_state, "rule_remastered_spillover", False)
        key = (game_state.turn_number, game_state.current_phase, attacker_key)
        touched = game_state.__dict__.setdefault("_spillover_touched", {}).setdefault(key, set())

        def touching_ids(xy):
            return {s.id for s in others
                    if math.hypot(xy[0] - s.x, xy[1] - s.y) <= s.base_radius + BLAST_MARKER_RADIUS_CM}

        def touches_others(xy):
            """A spot to avoid: it touches a ship it shouldn't. Normally any other
            ship; with the spill-over limit, any but the one other ship this
            round may touch (the first one touched becomes it)."""
            ids = touching_ids(xy)
            if spill and attacker_key and ids:
                return not (ids <= touched or (not touched and len(ids) == 1))
            return bool(ids)

        free = [a for a in angles if not overlaps(spot(a), placed_now)]
        best = (next((a for a in free if not overlaps(spot(a), existing)
                      and not touches_others(spot(a))), None)
                or next((a for a in free if not touches_others(spot(a))), None)
                # spill-over limit: overlap this round's markers rather than touch
                # a forbidden ship
                or (next((a for a in angles if not touches_others(spot(a))), None)
                    if spill and attacker_key else None)
                or next(iter(free), None))
        if best is None:
            best = angles[j % len(angles)]
        bx, by = spot(best)
        if spill and attacker_key:
            touched.update(touching_ids((bx, by)))
        bm = BlastMarker(
            id=f"bm_{target.id}_t{game_state.turn_number}_{j}_{game_state.next_serial()}",
            x=bx, y=by, source=turn_label,
            heading=(math.degrees(best) + 180) % 360)
        game_state.add_blast_marker(bm)
        placed_now.append(bm)


def expected_hits(attacker: Ship, weapon: Dict, target: Ship, gs=None) -> float:
    """Rough number of hits a weapon will score on a target (for deciding
    whether to brace before the attack is rolled, and the AI's targeting).
    With the game state, batteries take their column shifts (range, blast
    markers / dust in the line of fire or in contact, s.11 / s.13); lances
    don't use the gunnery table, so blast markers don't affect them. A random
    value (strength_dice, e.g. Gunz FP D6+6) isn't known until the weapon
    fires (owner ruling), so it counts the expected hits over every outcome:
    the Gunnery table isn't linear, so that isn't the hits at the average."""
    wtype = weapon.get("weapon_type", "")
    outcomes = strength_outcomes(weapon)
    if wtype == "lance":
        return lance_expected(attacker, weapon, target)[0]    # each faction's lance rules
    if wtype != "battery":
        return 0.0
    column = get_gunnery_column(gunnery_target_type(target),
                                _battery_orientation(attacker, target, weapon,
                                                     gunnery_target_type(target)))
    shifts = 0
    if gs is not None:
        shifts = get_column_shifts(attacker, target, gs.get_blast_markers(),
                                   gs.get_phenomena(), gs.get_ships(), weapon)
    need = weapon.get("hits_on") or target.armor_vs(attacker.x, attacker.y)
    total = 0.0
    for v, p in outcomes:
        fp = effective_battery_firepower(attacker, {**weapon, "strength": v}, target)
        total += p * lookup_gunnery_dice(fp, column, shifts)
    return total * max(0, 7 - need) / 6


def apply_damage(target: Ship, hits: int, dice: DiceRoller, game_state: GameState,
                 *args, **kwargs) -> Dict:
    """Apply hits to a ship (`_apply_damage`) and credit the attacker
    (`attacker_key`: a ship, or an ordnance marker credited to the ship that
    launched it) with the target newly crippled or destroyed
    (`GameState.kill_credit`)."""
    from .star_forts import is_basilica, basilica_damage, quadrant_of, hidden_from
    if "ds_spectral" in (target.special_rules or []):
        return {"shield_hits": 0, "hull_hits": 0, "brace_saves": 0, "crits": [],
                "destroyed": False, "crippled": False, "blast_markers_placed": 0,
                "unused_hits": hits}           # a spectral daemonship can't be harmed
    if quadrant_of(target) is not None and game_state is not None \
            and not game_state.__dict__.get("_sf_spread"):
        # a star fort: an attack (or an area effect: a nova cannon, an
        # explosion) falls only on the quadrant facing where it comes from
        src = kwargs.get("origin")
        if src is None and kwargs.get("attacker_key"):
            a = game_state.get_ship_by_id(kwargs["attacker_key"])
            src = (a.x, a.y) if a is not None else None
        if src is not None and hidden_from(target, src[0], src[1]):
            return {"shield_hits": 0, "hull_hits": 0, "brace_saves": 0, "crits": [],
                    "destroyed": False, "crippled": False, "blast_markers_placed": 0,
                    "unused_hits": hits}
    if is_basilica(target) and game_state is not None:
        # "damage that would hit the Basilica is instead distributed by the
        # opposing player among the remaining quadrants"
        return basilica_damage(game_state, dice, target, hits, *args, **kwargs)
    was_crippled, was_alive = target.damage_crippled, target.hits_remaining > 0
    result = _apply_damage(target, hits, dice, game_state, *args, **kwargs)
    key = kwargs.get("attacker_key", "")
    if key and game_state is not None:
        by = key
        if game_state.get_ship_by_id(key) is None:
            m = next((o for o in game_state.ordnance if o.get("id") == key), None)
            by = (m or {}).get("launched_by") or ""
        fresh = game_state.get_ship_by_id(target.id) or target
        shooter = game_state.get_ship_by_id(by) if by else None
        if shooter is not None and shooter.player != fresh.player:
            credit = getattr(game_state, "kill_credit", None)
            if credit is not None:
                if was_alive and fresh.hits_remaining <= 0:
                    credit.append({"by": by, "target": fresh.id, "kind": "destroyed"})
                elif not was_crippled and fresh.damage_crippled:
                    credit.append({"by": by, "target": fresh.id, "kind": "crippled"})
    return result


def _friendly_attack(gs, target: Ship, attacker_key: str) -> bool:
    """The attack came from the target's own side (a ship, or ordnance it
    launched): e.g. Necrons firing on their own hulks don't raise the alert."""
    if not attacker_key or gs is None:
        return False
    by = attacker_key
    if gs.get_ship_by_id(by) is None:
        m = next((o for o in gs.ordnance if o.get("id") == by), None)
        if m is not None:
            return m.get("owner_player") == target.player
        return False
    return gs.get_ship_by_id(by).player == target.player


def _report_damage(gs, target: Ship, hits: int, summary: dict):
    """The on-screen line for one attack's hits on a ship (owner: the log
    must say when a ship is hit), written before its crits / crippling."""
    if hits <= 0 or target.status in ("drifting_hulk", "burning_hulk"):
        return
    parts = []
    if summary.get("shield_hits"):
        parts.append(f"{summary['shield_hits']} on shields")
    saved = summary.get("brace_saves", 0)
    if saved:
        parts.append(f"{saved} saved")
    hull = summary.get("hull_hits", 0) - summary.get("unused_hits", 0)
    parts.append(f"{hull} damage" if hull else "no damage")
    left = max(0, target.hits_remaining)
    gs.report(f"{target.name} takes {hits} hit{'' if hits == 1 else 's'}: " + ", ".join(parts)
              + (" - reduced to 0" if summary.get("destroyed")
                 else f" ({left}/{target.hits_max} hits left)"))


def _resolve_shield_hits(target: Ship, remaining_hits: int, bypass_hits: int,
                         dice: DiceRoller, game_state: GameState,
                         ignores_shields: bool, rolled_to_hit: bool
                         ) -> Tuple[int, int, int, int]:
    """Resolve shield-bypassing hits, capacitor discards, and shield absorption."""
    bypass = max(0, min(bypass_hits, remaining_hits))
    remaining_hits -= bypass
    shield_absorb = 0
    capacitor_discards = 0
    if not ignores_shields:
        available_shields = current_shields(target, game_state.get_blast_markers())
        if ("overloaded_shields" in target.special_rules and rolled_to_hit
                and available_shields > 0 and remaining_hits > 0):
            rolls = dice.roll_d6(available_shields,
                                 f"{target.name} Overloaded Shield Capacitors (6s discard hits)")
            capacitor_discards = min(remaining_hits, sum(1 for r in rolls if r == 6))
            if capacitor_discards:
                remaining_hits -= capacitor_discards
                game_state.add_log(f"{target.name}: Overloaded Shield Capacitors discard "
                                   f"{capacitor_discards} hit(s)")
        shield_absorb = min(remaining_hits, available_shields)
        remaining_hits -= shield_absorb
    remaining_hits += bypass
    return remaining_hits, bypass, shield_absorb, capacitor_discards


def _resolve_damage_saves(target: Ship, remaining_hits: int, hits: int,
                          dice: DiceRoller, game_state: GameState,
                          target_braced: bool, rolled_to_hit: bool,
                          attacker_key: str, bypass: int
                          ) -> Tuple[int, bool, bool, int]:
    """Apply special defence saves, Foresight, and Brace in their original order."""
    brace_saves = 0
    # Activated Blackstone warp cannons: no reactive hull or exo-plating save
    # ("any other special defences"); Brace is still allowed.
    shooter = game_state.get_ship_by_id(attacker_key) if (
        bypass > 0 and game_state is not None and attacker_key) else None
    warp = (shooter is not None and "warp_cannons" in (shooter.special_rules or [])) or \
        bool(game_state is not None and game_state.__dict__.get("_ignore_defences"))
    # Necron reactive hulls: a save on each hit wherever a Brace save could be
    # used, 6+ / 5+ / 4+ by hull size, 2+ when braced (replacing Brace's usual 4+).
    rh = None if warp else next((int(r.split(":", 1)[1]) for r in target.special_rules
                                 if r.startswith("reactive_hull:")), None)
    if rh is not None and remaining_hits > 0:
        from .necrons import hull_save
        need = hull_save(rh, target_braced)
        rolls = dice.roll_d6(remaining_hits, f"{target.name} reactive hull save ({need}+)")
        saves = sum(1 for r in rolls if r >= need)
        brace_saves = saves
        remaining_hits -= saves
        target_braced = False             # its save replaces Brace's

    # Tyranid bonded exo-plating (Kraken, Carnivore; Xenos p.114): a 4+ save
    # wherever a Brace save could be used, and unaffected by Brace.
    if "bonded_exo_plating" in target.special_rules and remaining_hits > 0 and not warp:
        rolls = dice.roll_d6(remaining_hits, f"{target.name} bonded exo-plating save (4+)")
        saves = sum(1 for r in rolls if r >= 4)
        brace_saves = saves
        remaining_hits -= saves
        target_braced = False

    # Eldar Seer Council: Foresight braces the commander's ship after the hits
    # are rolled, once a battle.
    foresight = False
    if not target_braced and remaining_hits > 0 and rolled_to_hit:
        from .eldar import use_foresight
        foresight = use_foresight(game_state, target, hits)
        if foresight:
            target_braced = True

    # Brace saves (4+ per hull hit only, not shield hits).
    if target_braced and remaining_hits > 0:
        saves = 0
        for _ in range(remaining_hits):
            save_roll = dice.roll_d6(1, f"{target.name} Brace save (4+)")
            if save_roll[0] >= 4:
                saves += 1
        # Heed the Machine Spirit: a braced capital ship may test on Ld 7
        # (ignoring modifiers); if passed, one failed save succeeds. Once per
        # attacker per turn.
        failed = remaining_hits - saves
        from .chapter_tactics import machine_spirit_ship
        key = attacker_key or "?"
        from .movement import sirens_summon
        if (failed > 0 and machine_spirit_ship(target)
                and key not in (target.machine_spirit_used_vs or [])
                and not sirens_summon(target, game_state)):
            target.machine_spirit_used_vs = list(target.machine_spirit_used_vs or []) + [key]
            ld_roll = dice.roll_2d6(f"{target.name} Heed the Machine Spirit (Ld 7)")
            if ld_roll <= 7:
                saves += 1
                game_state.add_log(f"  {target.name}: Heed the Machine Spirit passed "
                                   f"({ld_roll}) — one failed save succeeds")
            else:
                game_state.add_log(f"  {target.name}: Heed the Machine Spirit failed ({ld_roll})")
        brace_saves = saves
        remaining_hits -= saves

    return remaining_hits, target_braced, foresight, brace_saves


def _apply_hulk_damage(target: Ship, summary: Dict, dice: DiceRoller,
                       game_state: GameState) -> bool:
    """Resolve the catastrophic result for a hulk hit, if this target is a hulk."""
    if target.status not in ("drifting_hulk", "burning_hulk"):
        return False
    if summary["hull_hits"] > 0:
        target.hits_remaining = 0
        game_state.report(f"{target.name} (hulk) takes {summary['hull_hits']} "
                          f"damage: rolls on the Catastrophic Damage table again")
        summary["catastrophic"] = resolve_catastrophic(target, dice, game_state)
        summary["destroyed"] = target.status == "destroyed"
    return True


def _apply_ship_hull_damage(target: Ship, summary: Dict, dice: DiceRoller,
                            game_state: GameState, crit_on: int, auto_crit: bool,
                            no_crits: bool, ghost_light: bool, foresight: bool,
                            origin: Optional[Tuple[float, float]], attacker_key: str,
                            gunnery: bool) -> None:
    """Apply hull hits, critical effects, destruction, and crippling to a ship."""
    was_crippled = target.is_crippled
    hull_hits_applied = 0
    for _ in range(summary["hull_hits"]):
        hull_hits_applied += 1
        target.hits_remaining -= 1

        if target.hits_remaining <= 0:
            summary["destroyed"] = True
            break

        if no_crits or ghost_light:
            continue                   # Tyranid feeder tendrils / Stryxis Ghost-Light: no crits
        # Critical hit check: D6 per hull hit, 6 = crit (crit_on 4 for
        # bombardment cannons and killkannons).
        if auto_crit:
            is_crit = True             # vortex torpedoes: every hit is a critical hit
        else:
            crit_roll = dice.roll_d6(1, f"Crit check for hit on {target.name}"
                                     + (f" ({crit_on}+)" if crit_on != 6 else ""))
            is_crit = crit_roll[0] >= crit_on
            if is_crit and foresight:
                # Foresight's "re-roll criticals" (owner ruling 2026-12-03):
                # a critical check die that scores a critical is re-rolled.
                crit_roll = dice.roll_d6(1, f"Foresight: crit check re-rolled on {target.name}")
                is_crit = crit_roll[0] >= crit_on
        if is_crit and not uses_crit_table(target):
            # Small escorts/defenses take +1 damage instead of a critical.
            target.hits_remaining -= 1
            game_state.report(f"  Critical on {target.name}: +1 damage")
            if target.hits_remaining <= 0:
                summary["destroyed"] = True
                break
        elif is_crit:
            fires = sum(1 for c in target.critical_damage if c.get("crit_type") == "fire")
            if roll_critical_hit(target, dice, game_state, summary, origin=origin):
                summary["destroyed"] = True
                break
            new = sum(1 for c in target.critical_damage
                      if c.get("crit_type") == "fire") - fires
            if new > 0:
                from .inquisition import purgator_fires
                if purgator_fires(game_state, attacker_key, target):
                    # A Purgator vessel's Fire critical causes two Fires; the
                    # bonus Fire causes no more.
                    add_fire_crits(target, new, game_state, write=False)
                    summary.setdefault("crits", []).append("Fire! (Purgator)")
            if gunnery and _pyro_acid_attacker(game_state, attacker_key):
                # Pyro-acid batteries (Xenos p.107) add a Fire to each critical.
                add_fire_crits(target, 1, game_state, write=False)
                summary.setdefault("crits", []).append("Fire! (pyro-acid)")

    if summary["destroyed"]:
        summary["unused_hits"] = summary["hull_hits"] - hull_hits_applied

    if not was_crippled and target.is_crippled and not summary["destroyed"]:
        summary["crippled"] = True
        game_state.report(f"  {target.name} is now CRIPPLED")


def _apply_damage(target: Ship, hits: int, dice: DiceRoller,
                 game_state: GameState,
                 ignores_shields: bool = False,
                 target_braced: bool = False,
                 crit_on: int = 6,
                 attacker_key: str = "",
                 origin: Optional[Tuple[float, float]] = None,
                 auto_crit: bool = False,
                 rolled_to_hit: bool = True,
                 bypass_hits: int = 0,
                 gunnery: bool = False,
                 no_crits: bool = False) -> Dict:
    """
    Apply hits to a ship, handling shields, damage, crits. auto_crit: every
    hull hit is a critical hit, with no D6 check (vortex torpedoes).
    Shields are reduced by blast markers already touching the ship.
    Brace saves apply only to hull damage (not shield hits).
    Returns summary dict.
    """
    summary = {
        "shield_hits": 0, "hull_hits": 0, "brace_saves": 0,
        "crits": [], "destroyed": False, "crippled": False,
        "blast_markers_placed": 0,
        "unused_hits": 0,   # hits left over because the ship was destroyed first
    }

    remaining_hits = hits
    if gunnery and hits > 0 and game_state is not None:
        # Dark Eldar shadowfields (Xenos p.5): a gunnery hit places a tracking
        # mark (once per attacking ship or squadron), even if saved by bracing
        from .dark_eldar import add_tracking_mark
        add_tracking_mark(game_state, target, game_state.get_ship_by_id(attacker_key)
                          if attacker_key else None)
    # Eldar are Fragile (MMS p.4): critical hits on 5+ (Ghostships excepted)
    from .eldar import crit_threshold
    crit_on = min(crit_on, crit_threshold(target))
    summary["attacker_key"] = attacker_key

    # Stryxis Ghost-Light weapons (05_rogue-traders.md) never inflict critical
    # damage: the firer's hits that meet shields as normal (a ram's don't)
    _src = game_state.get_ship_by_id(attacker_key) if (
        attacker_key and game_state is not None and not ignores_shields) else None
    ghost_light = _src is not None and "ghost_light" in (_src.special_rules or [])
    remaining_hits, bypass, shield_absorb, capacitor_discards = _resolve_shield_hits(
        target, remaining_hits, bypass_hits, dice, game_state, ignores_shields, rolled_to_hit)
    summary["shield_hits"] = shield_absorb
    summary["blast_markers_placed"] = shield_absorb
    if capacitor_discards:
        summary["capacitor_discards"] = capacitor_discards

    remaining_hits, target_braced, foresight, brace_saves = _resolve_damage_saves(
        target, remaining_hits, hits, dice, game_state, target_braced,
        rolled_to_hit, attacker_key, bypass)
    summary["brace_saves"] = brace_saves

    # Apply hull damage
    summary["hull_hits"] = max(0, remaining_hits)
    if remaining_hits > 0 and "necron" in target.special_rules and rolled_to_hit \
            and not _friendly_attack(game_state, target, attacker_key):
        # Escalating Threat: an unsaved hit from an enemy ship or ordnance raises
        # the Necron fleet's alert level (max 5)
        from .necrons import raise_alert
        raise_alert(game_state, target.player, remaining_hits)       # reading: each hit

    # Owner ruling: a hulk that takes at least one point of damage rolls on
    # the Catastrophic Damage table again (no critical hits on a hulk).
    if not _apply_hulk_damage(target, summary, dice, game_state):
        _apply_ship_hull_damage(target, summary, dice, game_state, crit_on, auto_crit,
                                no_crits, ghost_light, foresight, origin, attacker_key, gunnery)

    _report_damage(game_state, target, hits, summary)

    # Place blast markers for SHIELD hits only (not hull damage), s.11
    if summary["blast_markers_placed"] > 0:
        _place_shield_impacts(target, summary["blast_markers_placed"], game_state, origin,
                              attacker_key)

    demiurg_leadership(target)
    game_state.update_ship(target)
    return summary




def _pyro_acid_attacker(game_state: GameState, attacker_key: str) -> bool:
    """A Tyranid ship's gunnery is its pyro-acid batteries (their only
    gunnery weapon)."""
    shooter = game_state.get_ship_by_id(attacker_key) if attacker_key else None
    return shooter is not None and "tyranid" in shooter.special_rules and any(
        w.get("pyro_acid") for w in shooter.weapons)


def demiurg_leadership(ship: Ship) -> None:
    """Demiurg commerce vessels lose 1 Ld per point of damage suffered, to a
    minimum of Ld 5, from their nominal (automated) Ld."""
    rule = next((r for r in ship.special_rules if r.startswith("nominal_ld:")), None)
    if rule is None:
        return
    nominal = int(rule.split(":", 1)[1])
    ship.leadership = max(5, nominal - max(0, ship.hits_max - ship.hits_remaining))


def roll_critical_hit(target: Ship, dice: DiceRoller, game_state: GameState,
                      summary: Optional[Dict] = None, reroll_fn=None,
                      origin: Optional[Tuple[float, float]] = None) -> bool:
    """Roll 2D6 on the critical hits table for a ship that uses it, apply the
    result (cascading, extra damage) and any torpedo-launcher explosion.
    Changes target in place (the caller writes it back). True if the ship is
    reduced to 0. A space hulk rolls on its own table instead
    (`space_hulks.roll_hulk_crit`: no extra damage; `origin`, where the attack
    came from, decides which weapons face the attacker)."""
    from .space_hulks import is_hulk_ship, roll_hulk_crit
    if is_hulk_ship(target):
        if "hulk_mad_meks" in target.special_rules and \
                dice.roll_d6(1, f"{target.name} Mad Meks: a 6 ignores the critical")[0] == 6:
            game_state.report(f"  {target.name}'s Mad Meks ignore the critical hit")
            return False
        hook = getattr(game_state, "hulk_crit_hook", None)
        choose = (lambda opts, best: hook(target, opts, best)) if hook is not None else None
        what = roll_hulk_crit(target, dice, game_state, origin, choose)
        game_state.report(f"  Space hulk critical on {target.name}: {what}")
        if summary is not None:
            summary.setdefault("crits", []).append(what)
        return False
    crit_2d6 = dice.roll_2d6(f"Critical hit on {target.name}")
    from .ork_clans import deathskulls_crit
    crit_2d6 = deathskulls_crit(target, crit_2d6, game_state)
    crit_data = _resolve_crit_cascade(crit_2d6, target, game_state)
    if _tzeentch_reroll(target, crit_2d6, crit_data, game_state, summary):
        crit_2d6 = dice.roll_2d6(f"Critical hit on {target.name} (Mark of Tzeentch re-roll)")
        crit_data = _resolve_crit_cascade(crit_2d6, target, game_state)
    elif reroll_fn is not None and reroll_fn(crit_2d6, crit_data):
        # e.g. Dark Eldar Pain Frenzy against a crippled ship: the second stands
        crit_2d6 = dice.roll_2d6(f"Critical hit on {target.name} (Pain Frenzy re-roll)")
        crit_data = _resolve_crit_cascade(crit_2d6, target, game_state)
    if crit_data is None:
        game_state.add_log(f"Critical on {target.name}: rolled {crit_2d6}, "
                           f"all results cascaded, no effect")
        return False
    extra = crit_data["extra_damage"]
    if extra == "D3":
        extra = dice.roll_d3("Hull Breach extra damage")
    elif extra == "D6":
        extra = sum(dice.roll_d6(1, "Bulkhead Collapse extra damage"))
    if crit_data["crit_type"] == "thorax_armament" and "extremely_ponderous" in target.special_rules:
        # Proteus (Xenos p.110): a thorax crit falls on the keel weapons on 1-3,
        # the dorsal ones on 4-6
        r = dice.roll_d6(1, f"{target.name} thorax critical: 1-3 keel, 4-6 dorsal")[0]
        side = "keel" if r <= 3 else "dorsal"
        crit_data = {**crit_data, "crit_type": f"{side}_armament",
                     "name": f"Thorax ({side.title()}) Armament Wounded"}
    if crit_data["crit_type"] == "spores_injured" and "extremely_ponderous" in target.special_rules:
        crit_data = {**crit_data, "crit_type": "spores_injured_1",
                     "name": "Spore Cysts Injured (-1)"}      # Proteus: only -1 each
    target.critical_damage.append({
        "crit_type": crit_data["crit_type"],
        "description": crit_data["name"],
        "repairable": crit_data["repairable"],
        "turn_inflicted": game_state.turn_number,
    })
    if summary is not None:
        summary.setdefault("crits", []).append(crit_data["name"])
    game_state.report(f"  CRITICAL HIT on {target.name}: {crit_data['name']}")
    if crit_data["crit_type"] == "massive_haemorrhage":
        haemorrhage_spray(target, dice, game_state)
    if crit_data["crit_type"] in ("basilica_breached", "reactor_struck"):
        # a star fort: every other quadrant takes the same extra damage
        from .star_forts import crit_extras
        crit_extras(game_state, dice, target, crit_data["crit_type"], extra)
    if isinstance(extra, int) and extra > 0:
        target.hits_remaining = max(0, target.hits_remaining - extra)
        game_state.report(f"    Extra damage: {extra} HP")
        if target.hits_remaining <= 0:
            return True
    if crit_data["crit_type"] == "reactor_struck":
        # "Roll again on this table and apply the result" (the quadrant hit)
        return roll_critical_hit(target, dice, game_state, summary, origin=origin)
    if apply_crit_effects(target, crit_data, game_state):
        return True
    if mine_launcher_crit(target, crit_data["crit_type"], dice, game_state):
        return True
    return torpedo_launcher_crit(target, crit_data["crit_type"], dice, game_state, summary)


def haemorrhage_spray(source: Ship, dice: DiceRoller, game_state: GameState) -> None:
    """Massive Haemorrhage (Tyranid critical hit 12, Xenos p.107): a bio-plasma
    attack with Strength 1 at every other ship and ordnance marker within
    2D6cm; holofields and similar defences don't help. Readings: a ship is hit
    on 4+ (within 15cm, as bio-plasma), past its shields; an ordnance marker
    is removed on 4+."""
    radius = dice.roll_2d6(f"{source.name} massive haemorrhage radius (2D6cm)")
    game_state.add_log(f"  {source.name} sprays ichor {radius}cm")
    for o in game_state.get_ships():
        if (o.id == source.id or o.is_disengaged or o.status == "destroyed"
                or o.distance_to(source) > radius):
            continue
        if dice.roll_d6(1, f"Haemorrhage bio-plasma vs {o.name} (4+)")[0] >= 4:
            game_state.add_log(f"    {o.name} hit by the haemorrhage")
            apply_damage(o, 1, dice, game_state, ignores_shields=True, rolled_to_hit=False,
                         attacker_key=source.id, origin=(source.x, source.y))
    keep = []
    for m in game_state.ordnance:
        if math.hypot(m["x"] - source.x, m["y"] - source.y) <= radius \
                and dice.roll_d6(1, "Haemorrhage vs ordnance (4+)")[0] >= 4:
            game_state.add_log("    an ordnance marker is destroyed by the haemorrhage")
            continue
        keep.append(m)
    game_state.ordnance = keep


def apply_crit_effects(target: Ship, crit_data: Dict, game_state: GameState) -> bool:
    """A critical hit's effects beyond its record and extra damage, shared by
    gunnery / ordnance crits (`roll_critical_hit`) and hit-and-run raids:
    Leadership losses (`ld_loss`; Bridge Smashed -3 or the Demiurg's extra
    damage instead) and lost rules (Eldar Holofield destroyed). Changes target
    in place. True if the ship is reduced to 0."""
    ld_loss = crit_data.get("ld_loss", 0)
    if crit_data.get("ld_loss_unless_special_rule") in target.special_rules:
        ld_loss = 0
    if ld_loss:
        # Table entries encode the loss; repair handling remains type-specific.
        target.leadership = max(1, target.leadership - ld_loss)
    remove_rule = crit_data.get("remove_special_rule")
    if remove_rule is None and crit_data["crit_type"] == "holofield_destroyed":
        remove_rule = "holofield"
    if remove_rule:
        target.special_rules = [r for r in target.special_rules if r != remove_rule]
    if crit_data.get("commander_slain") and "commander_slain" not in target.special_rules:
        # Bridge Smashed and the alien tables' result 9 (update 62): the commander
        # aboard is killed for scoring and its re-rolls are lost for the rest of
        # the battle, even if the crit is later repaired
        target.special_rules = list(target.special_rules) + ["commander_slain"]
    conditional_damage = crit_data.get("conditional_extra_damage")
    if (conditional_damage
            and conditional_damage["special_rule"] in target.special_rules):
        damage = conditional_damage["amount"]
        target.hits_remaining = max(0, target.hits_remaining - damage)
        game_state.add_log(f"  {target.name} (Demiurg): Bridge Smashed deals "
                           f"{damage} extra damage")
        if target.hits_remaining <= 0:
            return True
    return False


def mine_launcher_crit(target: Ship, crit_type: str, dice: DiceRoller,
                       game_state: GameState) -> bool:
    """s.17: a ship whose mine launchers' location suffers critical damage
    takes an extra D3 damage as some mines explode. True if reduced to 0."""
    if not any(w.get("weapon_type") == "mine_launcher" and weapon_in_crit_slot(w, crit_type)
               for w in target.weapons):
        return False
    n = dice.roll_d3(f"{target.name} mines explode in their launchers (D3)")
    game_state.add_log(f"  {target.name}'s mines explode: {n} extra damage")
    target.hits_remaining = max(0, target.hits_remaining - n)
    return target.hits_remaining <= 0


def _tzeentch_reroll(target: Ship, roll: int, crit_data: Optional[Dict],
                     game_state: GameState, summary: Optional[Dict]) -> bool:
    """Mark of Tzeentch: the marked ship may re-roll a Critical Hits result it
    suffers or inflicts (the second stands). One re-roll per critical; the
    target's owner is asked first. GameState.crit_reroll_hook(player, text) ->
    bool asks a human owner; the AI (or no hook) re-rolls its own ship's 9+
    and an enemy's 5 or less."""
    attacker = None
    key = (summary or {}).get("attacker_key")
    if key:
        attacker = game_state.get_ship_by_id(key)
    name = crit_data["name"] if crit_data else "no effect"
    for ship, own in ((target, True), (attacker, False)):
        if ship is None or "mark:tzeentch" not in ship.special_rules:
            continue
        ai = game_state.ai_spectator or game_state.ai_player == ship.player
        hook = getattr(game_state, "crit_reroll_hook", None)
        best = roll >= 9 if own else roll <= 5          # the AI's choice
        if hook is not None and not ai:
            use = hook(ship.player, f"{target.name} critical hit: {name} (rolled {roll}). "
                                    f"Re-roll it with {ship.name}'s Mark of Tzeentch?", best)
        else:
            use = best
        if use:
            game_state.add_log(f"{ship.name}: Mark of Tzeentch re-rolls the critical ({name})")
            return True
    return False


ARMAMENT_CRIT_TYPES = ("dorsal_armament", "starboard_armament", "port_armament", "prow_armament")


def weapon_in_crit_slot(weapon: Dict, crit_type: str) -> bool:
    """Is this weapon knocked out by an armament critical of crit_type? By its
    name (Port / Starboard / Prow / Dorsal ...) or, failing that, its arcs
    (left only = port, right only = starboard, front only = prow, left + front
    + right = dorsal), the same slots the crit cascade checks."""
    name = (weapon.get("name") or "").lower()
    arcs = weapon.get("arcs") or []
    word = {"dorsal_armament": "dorsal", "port_armament": "port",
            "starboard_armament": "starboard", "prow_armament": "prow",
            "keel_armament": "keel", "thorax_armament": "thorax"}.get(crit_type)
    if word is None:
        return False
    if word in name:
        return True
    if crit_type == "thorax_armament":
        # the Proteus's thorax crit lands on its keel or dorsal weapons
        return "keel" in name or "dorsal" in name
    if any(w in name for w in ("dorsal", "port", "starboard", "prow")):
        return False                         # named for another location
    if crit_type == "port_armament":
        return arcs == ["left"]
    if crit_type == "starboard_armament":
        return arcs == ["right"]
    if crit_type == "prow_armament":
        return arcs == ["front"]
    return "left" in arcs and "front" in arcs and "right" in arcs


def weapon_disabled_by_crit(ship: Ship, weapon: Dict) -> bool:
    """Is this weapon out of action because of an armament critical hit? (Also
    a Kustom Kannon's gun mode once its shared load is spent: it needs Reload
    Ordnance after firing in either mode.)"""
    if weapon.get("kustom_kannon") and weapon.get("weapon_type") == "battery" \
            and not ship.ordnance_loaded_torps:
        return True
    from .campaign_scenarios import weapon_blocked
    if weapon_blocked(ship, weapon):
        return True
    from .blackstone import held
    if held(ship):
        return True          # Blackstone charging / firing its shot, or disrupted
    crits = {c.get("crit_type") for c in ship.critical_damage}
    # Necron crits (Appendix 3): main capacitors silence lightning arcs, power
    # flow disrupted both lightning arcs and particle whips
    if weapon.get("lightning_arc") and crits & {"main_capacitors", "power_flow"}:
        return True
    if weapon.get("particle_whip") and "power_flow" in crits:
        return True
    # Space Station crits (Appendix 3): lances, the weapon batteries, ordnance
    wt = weapon.get("weapon_type")
    if "station_lances" in crits and wt == "lance":
        return True
    if "station_batteries" in crits and wt == "battery":
        return True
    if "station_bays" in crits and wt in ("launch_bay", "torpedo", "mine_launcher"):
        return True
    if "eldar_mms" in ship.special_rules and sum(
            1 for c in ship.critical_damage if c.get("crit_type") == "prow_armament") >= 2:
        # Eldar (XR table, crit 4): a second prow hit disables the port and
        # starboard weapons as well, until it is repaired
        if weapon_in_crit_slot(weapon, "port_armament") or \
                weapon_in_crit_slot(weapon, "starboard_armament"):
            return True
    return any(weapon_in_crit_slot(weapon, c.get("crit_type", ""))
               for c in ship.critical_damage)


def spend_kustom_kannon(ship: Ship, weapon: Dict, game_state) -> None:
    """After its gun mode fires, the Kustom Kannon must be reloaded (the torps
    mode unloads it by launching)."""
    if weapon.get("kustom_kannon") and weapon.get("weapon_type") == "battery":
        fresh = game_state.get_ship_by_id(ship.id) or ship
        fresh.ordnance_loaded_torps = False
        game_state.update_ship(fresh)


def _torpedo_crit_location(ship: Ship) -> set:
    """Armament crit results that hit a ship's torpedo launchers."""
    locs = set()
    for w in ship.weapons:
        if w.get("weapon_type") != "torpedo":
            continue
        arcs = w.get("arcs", [])
        if "left" in arcs and "front" in arcs and "right" in arcs:
            locs.add("dorsal_armament")
        elif "front" in arcs:
            locs.add("prow_armament")
        elif "left" in arcs:
            locs.add("port_armament")
        elif "right" in arcs:
            locs.add("starboard_armament")
    return locs


def torpedo_launcher_crit(target: Ship, crit_type: str, dice: DiceRoller,
                          game_state: GameState, summary: Optional[Dict] = None) -> bool:
    """A ship carrying unused melta torpedoes that suffers a critical hit to its
    torpedo launcher location takes D3 extra Fire critical hits; unused vortex
    torpedoes deal D3 extra damage and an automatic critical hit (s.16). The
    salvo isn't lost when they explode (owner ruling): only firing it ends the
    risk. Inferno torpedoes (Ordo Hereticus) inflict D6 Fire results every time.
    True if the ship is reduced to 0."""
    if crit_type not in _torpedo_crit_location(target):
        return False
    from .ordnance import unused_once_torpedoes, ship_torpedo_types
    if "inferno" in ship_torpedo_types(target):
        # Inferno Torpedoes: a torpedo-launcher critical inflicts D6 Fire results
        n = dice.roll_d6(1, f"{target.name} inferno torpedoes ignite (D6 Fire)")[0]
        game_state.add_log(f"  {target.name}'s inferno torpedoes ignite: {n} Fire critical hit(s)")
        add_fire_crits(target, n, game_state, write=False)
    unused = unused_once_torpedoes(target)
    for kind in ("melta", "vortex"):
        if kind not in unused:
            continue
        n = dice.roll_d3(f"{target.name} unused {kind} torpedoes explode (D3)")
        if kind == "melta":
            game_state.add_log(f"  {target.name}'s unused melta torpedoes explode: "
                               f"{n} Fire critical hit(s)")
            add_fire_crits(target, n, game_state, write=False)
        else:
            game_state.add_log(f"  {target.name}'s unused vortex torpedoes explode: "
                               f"{n} extra damage and a critical hit")
            target.hits_remaining = max(0, target.hits_remaining - n)
            if target.hits_remaining <= 0:
                return True
            if roll_critical_hit(target, dice, game_state, summary):
                return True
    return False


def add_fire_crits(target: Ship, n: int, game_state: GameState, write: bool = True) -> None:
    """n automatic Fire critical hits (melta torpedoes), even on ships whose
    critical hit table has no Fire result."""
    for _ in range(n):
        target.critical_damage.append({
            "crit_type": "fire", "description": "Fire!", "repairable": True,
            "turn_inflicted": game_state.turn_number})
    if write:
        # add the fires to the stored ship's own list (the caller's copy may be
        # stale: copying its whole list back could drop newer crits)
        fresh = game_state.get_ship_by_id(target.id) or target
        if fresh is not target and fresh.critical_damage is not target.critical_damage:
            for _ in range(n):
                fresh.critical_damage.append({
                    "crit_type": "fire", "description": "Fire!", "repairable": True,
                    "turn_inflicted": game_state.turn_number})
        game_state.update_ship(fresh)


def add_thrusters_crits(target: Ship, n: int, game_state: GameState) -> None:
    """n automatic Thrusters Damaged critical hits with no extra damage (Dark
    Eldar leech torpedoes, Xenos p.5), even on ships whose table has none."""
    fresh = game_state.get_ship_by_id(target.id) or target
    # A fresh list: copies of a ship may share one (models.ship_copy)
    crits = list(fresh.critical_damage) + [
        {"crit_type": "thrusters_damaged", "description": "Thrusters Damaged",
         "repairable": True, "turn_inflicted": game_state.turn_number} for _ in range(n)]
    fresh.critical_damage = crits
    target.critical_damage = list(crits)
    game_state.update_ship(fresh)


# Orientation difficulty (from attacker's perspective): lower = easier to target = better column
# If attacker picks difficulty D, eligible ships are those with difficulty ≤ D
ORIENTATION_DIFFICULTY = {"closing": 0, "moving_away": 1, "abeam": 2}


def eligible_orientations(chosen: str) -> List[str]:
    """Return all orientations an attacker can score hits on when targeting `chosen`."""
    max_diff = ORIENTATION_DIFFICULTY.get(chosen, 2)
    return [o for o, d in ORIENTATION_DIFFICULTY.items() if d <= max_diff]


def allocate_squadron_hits(dice_values: List[int], ships: List[Ship],
                           armor_of, apply_hits) -> Dict[str, int]:
    """Core rules s.8, Shooting at Squadrons: hits go to the nearest eligible
    ship until it is destroyed (critical damage included), then the next
    nearest takes the remaining hits, and so on. Mixed armour: roll against the
    lowest Armour and allocate the dice one at a time, lowest rolls first, each
    to the nearest ship it can hit.

    ships: eligible squadron members, nearest first.
    armor_of(ship): the armour a die must equal or beat to hit that ship.
    apply_hits(ship, n): applies n hits and returns (unused_hits, destroyed).
    A ship that survives keeps the dice given to it.
    Returns hits applied per ship id.
    """
    alive = list(ships)
    buckets: Dict[str, List[int]] = {sh.id: [] for sh in ships}

    def allocate(dice):
        for d in sorted(dice):
            target = next((sh for sh in alive if d >= armor_of(sh)), None)
            if target is not None:
                buckets[target.id].append(d)

    allocate(dice_values)
    applied: Dict[str, int] = {}
    for ship in list(ships):
        dice = sorted(buckets[ship.id])
        if not dice:
            continue
        unused, destroyed = apply_hits(ship, len(dice))
        consumed = len(dice) - unused
        applied[ship.id] = consumed
        if destroyed:
            alive.remove(ship)
            allocate(dice[consumed:])       # leftover dice move on
    return applied


def squadron_group(target: Ship, all_ships: List[Ship]) -> List[Ship]:
    """The squadron a target belongs to, as fired upon (core rules s.8): the
    living members chain-coherent with it. A ship not in a squadron, or one
    that has broken formation, is just itself."""
    if not target.squadron_id:
        return [target]
    members = [s for s in all_ships
               if s.squadron_id == target.squadron_id and s.player == target.player
               and not s.is_destroyed and not s.is_disengaged and s.status == "active"]
    if len(members) <= 1:
        return [target]
    from .squadron import get_coherency_components
    groups, _ = get_coherency_components(members)
    for group in groups:
        if any(m.id == target.id for m in group):
            return group
    return [target]


def squadron_fire_preview(attacker: Ship, weapon: Dict, group: List[Ship],
                          orientation: Optional[str] = None,
                          phenomena: list = None, blast_markers: list = None,
                          range_cap: Optional[float] = None) -> Dict:
    """Which members of a targeted squadron this weapon can hit, and why not.

    Returns {"eligible": [ships nearest first], "ineligible": [(ship, reason)]}.
    A member is eligible if it is in arc, in range and line of sight, and (for
    gunnery, when an orientation is given) not presenting a harder aspect than
    the one fired at (core rules s.8).
    """
    allowed = eligible_orientations(orientation) if orientation else None
    from .chapter_tactics import weapon_range
    max_range = weapon_range(attacker, weapon) or 999
    if range_cap is not None:
        max_range = min(max_range, range_cap)
    eligible, ineligible = [], []
    for m in sorted(group, key=attacker.distance_to):
        aspect = attacker.get_target_orientation(m)
        if allowed is not None and aspect not in allowed:
            reason = f"{aspect.replace('_', ' ')}: harder than {orientation.replace('_', ' ')}"
        elif not check_weapon_in_arc(attacker, weapon, m.x, m.y):
            reason = "out of arc"
        elif attacker.distance_to(m) > max_range:
            reason = "out of range"
        elif not check_los_clear(attacker, m, phenomena or [], blast_markers or []).get("clear", True):
            reason = "no line of sight"
        else:
            eligible.append(m)
            continue
        ineligible.append((m, reason))
    return {"eligible": eligible, "ineligible": ineligible}


def eligible_squadron_targets(attacker: Ship, weapon: Dict, group: List[Ship],
                              orientation: Optional[str] = None,
                              phenomena: list = None, blast_markers: list = None,
                              range_cap: Optional[float] = None) -> List[Ship]:
    """Members of a targeted squadron this weapon can hit, nearest first."""
    return squadron_fire_preview(attacker, weapon, group, orientation, phenomena,
                                 blast_markers, range_cap)["eligible"]


def fire_at_squadron(attacker: Ship, weapon: Dict, target: Ship, group: List[Ship],
                     dice: DiceRoller, apply_hits, lock_on: bool = False,
                     blast_markers: list = None, phenomena: list = None,
                     all_ships: list = None, no_column_shifts: bool = False,
                     range_cap: Optional[float] = None, gs=None):
    """Fire one battery or lance weapon at the squadron `target` belongs to.

    A Leadership test can't pick out one ship in a squadron (s.8): picking a
    member declares the squadron as the target and that ship's aspect as the
    aspect fired at. Hits then go nearest-first via allocate_squadron_hits;
    apply_hits(ship, n) -> (unused_hits, destroyed).
    Returns (ShotResult, hits applied per ship id).
    """
    is_battery = weapon.get("weapon_type") == "battery"
    orientation = attacker.get_target_orientation(target) if is_battery else None
    eligible = eligible_squadron_targets(attacker, weapon, group, orientation,
                                         phenomena, blast_markers, range_cap)
    if not eligible:
        eligible = [target]
    if is_battery:
        sr = resolve_batteries_vs_squadron(
            attacker, weapon, gunnery_target_type(target), orientation, eligible,
            dice, blast_markers or [], lock_on, phenomena, all_ships, no_column_shifts)
        applied = allocate_squadron_hits(sr.dice_rolled, eligible,
                                         lambda m: sr.armors[m.id], apply_hits)
    else:
        # Lances hit on 4+ whatever the armour, so every hit can go to any ship
        sr = resolve_lances(attacker, eligible[0], weapon, dice, lock_on, gs)
        applied = allocate_squadron_hits([4] * sr.hits, eligible, lambda m: 4, apply_hits)
    sr.hits = sum(applied.values())
    return sr, applied


_ASPECT_ORDER = ("closing", "moving_away", "abeam")       # easiest to hardest


def plan_squadron_volley(contributions: List[Tuple[Ship, Dict]], targets: List[Ship],
                         blast_markers: list, phenomena: list = None,
                         all_ships: list = None, no_column_shifts: bool = False,
                         aspect_choice: Optional[Dict[tuple, str]] = None) -> Dict:
    """Plan combined squadron battery fire (s.8, Shooting by Squadrons) at one
    ship or at a squadron (`targets`, the target's squadron group).

    Members that see the target(s) from different aspects or ranges work out
    their firepower separately (one gunnery lookup per group); the dice are
    then combined into one attack per set of target ships and Armour values
    they need. Against a squadron, each group of attackers seeing a different
    mix of target aspects chooses the aspect it fires at (`aspect_choice`:
    {view key: aspect}; default the hardest aspect present, so every ship it
    can see is eligible) and can only hit ships presenting that aspect or an
    easier one.

    Returns {"attacks": [{"dice", "eligible" (nearest first), "armors" {id:
    armour}, "label"}], "views": {view key: [aspects present]}, "skipped":
    [(attacker, weapon, reason)]}."""
    aspect_choice = aspect_choice or {}
    groups: Dict[tuple, Dict] = {}
    views: Dict[tuple, List[str]] = {}
    skipped = []
    for attacker, weapon in contributions:
        aspects = {m.id: attacker.get_target_orientation(m) for m in targets}
        view = tuple(sorted(aspects.items()))
        present = sorted(set(aspects.values()), key=_ASPECT_ORDER.index)
        views[view] = present
        chosen = aspect_choice.get(view) or present[-1]
        eligible = eligible_squadron_targets(attacker, weapon, targets, chosen,
                                             phenomena, blast_markers)
        if not eligible:
            skipped.append((attacker, weapon, "no target it can hit"))
            continue
        shifts = (0 if no_column_shifts else
                  get_column_shifts(attacker, eligible[0], blast_markers, phenomena,
                                    all_ships, weapon))
        column = get_gunnery_column(gunnery_target_type(eligible[0]), chosen)
        armors = tuple((m.id, weapon.get("hits_on") or m.armor_vs(attacker.x, attacker.y))
                       for m in eligible)
        key = (column, shifts, tuple(m.id for m in eligible), armors)
        g = groups.setdefault(key, {"members": [], "eligible": eligible, "column": column,
                                    "shifts": shifts, "aspect": chosen})
        g["members"].append((attacker, weapon))

    attacks: Dict[tuple, Dict] = {}
    for (column, shifts, ids, armors), g in groups.items():
        members = g["members"]
        escorts = [(a, w) for a, w in members if a.ship_type == "escort"]
        others = [(a, w) for a, w in members if a.ship_type != "escort"]
        fp = sum(effective_battery_firepower(a, w, g["eligible"][0]) for a, w in others)
        if escorts:
            # Escorts total their firepower first, then halve it (rounding up)
            esc = sum(battery_base_firepower(a, w, g["eligible"][0]) for a, w in escorts)
            lead = escorts[0][0]
            if lead.special_order in (SpecialOrder.ALL_AHEAD_FULL.value,
                                      SpecialOrder.BURN_RETROS.value,
                                      SpecialOrder.COME_TO_NEW_HEADING.value):
                esc = (esc + 1) // 2
            if lead.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
                esc = (esc + 1) // 2
            fp += esc
        n = lookup_gunnery_dice(fp, column, shifts) if fp > 0 else 0
        if n <= 0:
            continue
        a = attacks.setdefault((ids, armors), {"dice": 0, "eligible": g["eligible"],
                                                "armors": dict(armors), "parts": []})
        a["dice"] += n
        a["parts"].append(f"{', '.join(m.name for m, _ in members)}: FP{fp} "
                          f"{g['aspect'].replace('_', ' ')} col {column}"
                          f"{f' {shifts:+d} shift' if shifts else ''} -> {n} dice")
    out = []
    for a in attacks.values():
        need = sorted(set(a["armors"].values()))
        a["label"] = (f"{a['dice']} dice vs {'/'.join(f'{x}+' for x in need)} "
                      f"({'; '.join(a['parts'])})")
        out.append(a)
    return {"attacks": out, "views": views, "skipped": skipped}


def volley_expected_hits(plan: Dict) -> float:
    """Rough expected hits of a planned volley: each attack's dice against the
    Armour of the nearest ship it can hit (hits go nearest first, s.8)."""
    total = 0.0
    for a in plan["attacks"]:
        need = a["armors"][a["eligible"][0].id] if a["eligible"] else 6
        total += a["dice"] * max(1, 7 - need) / 6.0
    return total


def best_aspect_choice(contributions, targets, blast_markers, phenomena=None,
                       all_ships=None, no_column_shifts: bool = False) -> Dict[tuple, str]:
    """"Best for expected hits" (Combine Squadron Fire against a squadron): for
    each group of firers that sees a mix of target aspects, the aspect that gives
    the volley the most expected hits (volley_expected_hits). A harder aspect
    lets the group hit more of the squadron; an easier one gives more dice on
    the gunnery table but fewer ships it can hit. Views are improved one at a
    time, twice over. Returns {view key: aspect}."""
    kw = dict(no_column_shifts=no_column_shifts)
    views = plan_squadron_volley(contributions, targets, blast_markers, phenomena,
                                 all_ships, **kw)["views"]
    choice = {v: present[-1] for v, present in views.items()}
    for _ in range(2):
        for v, present in views.items():
            if len(present) < 2:
                continue
            best_a, best_h = choice[v], -1.0
            for a in present:
                trial = {**choice, v: a}
                h = volley_expected_hits(plan_squadron_volley(
                    contributions, targets, blast_markers, phenomena, all_ships,
                    aspect_choice=trial, **kw))
                if h > best_h + 1e-9:
                    best_a, best_h = a, h
            choice[v] = best_a
    return choice


def resolve_squadron_volley(plan: Dict, targets: List[Ship], dice: DiceRoller,
                            apply_hits, lock_on: bool = False,
                            game_state: Optional[GameState] = None) -> Dict[str, int]:
    """Roll and apply a planned volley. Against one ship, every attack's hits
    are applied together; against a squadron each attack (a set of target
    ships and scores) resolves separately with hits allocated nearest first.
    Blast markers placed by one attack don't make the target harder to hit
    for the others: every group's column shifts were worked out from the
    markers before the volley (plan_squadron_volley). Shields knocked down by
    one attack stay down for the rest (owner ruling). apply_hits(ship, n) ->
    (unused, destroyed). Returns hits applied per ship id."""
    applied: Dict[str, int] = {}
    rolled = []
    for a in plan["attacks"]:
        need = min(a["armors"].values())
        ds = dice.roll_d6(a["dice"], f"Squadron volley: {a['label']}")
        if lock_on and any(d < need for d in ds):
            ds = [dice.roll_d6(1, "Lock On re-roll")[0] if d < need else d for d in ds]
        rolled.append((a, ds))
    if len(targets) == 1:
        t = targets[0]
        hits = sum(1 for a, ds in rolled for d in ds if d >= a["armors"][t.id])
        if hits:
            apply_hits(t, hits)
            applied[t.id] = hits
    else:
        for a, ds in rolled:
            got = allocate_squadron_hits(ds, a["eligible"], lambda m, a=a: a["armors"][m.id],
                                         apply_hits)
            for k, v in got.items():
                applied[k] = applied.get(k, 0) + v
    return applied


@_rec.logged("fire", lambda r, A: (_rec.current_gs(), dict(
    ship=A["attacker"].id, targets=[s.id for s in A["eligible_ships"]],
    aspect=A["chosen_orientation"], weapon=_rec.weapon_label(A["attacker"], A["weapon"]),
    what="battery_vs_squadron", hits=r.hits)))
def resolve_batteries_vs_squadron(
        attacker: Ship, weapon: Dict, target_type: str,
        chosen_orientation: str, eligible_ships: List["Ship"],
        dice: "DiceRoller", blast_markers: List,
        lock_on: bool = False, phenomena: list = None,
        all_ships: list = None, no_column_shifts: bool = False) -> "ShotResult":
    """Fire a battery weapon at a group of squadron ships (hit-allocation rules).

    chosen_orientation: the orientation the attacker declared ("closing", "moving_away",
        or "abeam").  Only ships presenting that orientation or an easier one are eligible.
    eligible_ships: filtered to range + arc + orientation, sorted nearest-first.

    Rolls the dice only. The caller allocates them with allocate_squadron_hits,
    using result.armors, because overflow to the next ship depends on how the
    damage (shields, brace saves, critical hits) resolves on each one.
    """
    result = ShotResult(weapon.get("name", "Battery"), "battery")
    if not eligible_ships:
        result.description = "no eligible targets"
        return result

    fp = effective_battery_firepower(attacker, weapon, eligible_ships[0])
    if fp <= 0:
        result.description = "no firepower"
        return result

    column = get_gunnery_column(target_type, chosen_orientation)
    if no_column_shifts:
        shifts = 0
    else:
        shifts = get_column_shifts(attacker, eligible_ships[0], blast_markers,
                                   phenomena, all_ships, weapon)
    num_dice = lookup_gunnery_dice(fp, column, shifts)

    raw_dice = dice.roll_d6(num_dice, f"Sqn fire {weapon['name']} FP{fp}")

    def armor_for(ship: "Ship") -> int:
        return weapon.get("hits_on") or ship.armor_vs(attacker.x, attacker.y)

    armors = {s.id: armor_for(s) for s in eligible_ships}
    min_armor = min(armors.values()) if armors else 7

    if lock_on:
        final_dice = [dice.roll_d6(1, "Lock On reroll")[0] if d < min_armor else d
                      for d in raw_dice]
        result.reroll_dice = [r for r, d in zip(final_dice, raw_dice) if r != d]
    else:
        final_dice = list(raw_dice)

    result.dice_rolled = final_dice
    result.armors = armors
    result.description = (
        f"{attacker.name} fires {weapon['name']} FP{fp} at squadron "
        f"[{chosen_orientation} col {column}]: {num_dice} dice {sorted(final_dice)}"
    )
    return result


_RAM_SIZE_RANK = {"escort": 1, "cruiser": 2, "battleship": 3, "defense": 4}


def ram_ld_dice(rammer_type: str, target_type: str, target=None, gs=None) -> int:
    """Return number of d6 to roll for the ramming leadership test.

    Target larger → 1D6 (easier); same size → 2D6; target smaller → 3D6 (harder).
    Defences count as the largest type (most immobile). A target behind
    Dark Eldar shadowfields: +2D6 (Xenos p.5), unless the owner's Remastered
    switch (`rule_shadowfield_ram_board`, on by default) replaces it with one
    save against the ram (owner ruling 2026-12-03).
    """
    r = _RAM_SIZE_RANK.get(rammer_type, 2)
    t = _RAM_SIZE_RANK.get(target_type, 2)
    n = 1 if t > r else (3 if t < r else 2)
    from .dark_eldar import has_shadowfield
    if target is not None and has_shadowfield(target) and not (
            gs is not None and getattr(gs, "rule_shadowfield_ram_board", True)):
        n += 2
    return n


@_rec.logged("ram", lambda r, A: (A["game_state"], dict(
    ship=A["rammer"].id, target=A["target"].id, result=r)))
def resolve_ram(rammer: Ship, target: Ship, dice: DiceRoller,
                game_state: GameState) -> Dict:
    """Resolve ramming damage for both ships.

    Damage ignores shields on both sides.  The caller is responsible for calling
    check_destruction / resolve_catastrophic after this returns.
    Returns a summary dict with rolls and hits for both ships.
    """
    # Determine which armor face of the target the rammer struck
    target_bearing_to_rammer = target.bearing_to(rammer.x, rammer.y)
    target_arc = target.get_arc_for_bearing(target_bearing_to_rammer)
    target_armor = target.armor_for_arc(target_arc)
    target_facing = ("prow" if target_arc == Arc.FRONT
                     else "rear" if target_arc == Arc.REAR and target.armor_rear else "side")

    # Front-to-front: rammer is in target's front arc AND target is in rammer's front
    rammer_bearing_to_target = rammer.bearing_to(target.x, target.y)
    rammer_arc = rammer.get_arc_for_bearing(rammer_bearing_to_target)
    front_to_front = (target_arc == Arc.FRONT and rammer_arc == Arc.FRONT)

    if front_to_front or target.ship_type == "defense":
        n_rammer_dice = target.hits_max
    else:
        n_rammer_dice = (target.hits_max + 1) // 2
    rammer_armor = rammer.armor_prow_value

    # Dark Eldar shadowfields (Remastered, owner ruling 2026-12-03; XR: none):
    # one save against the ramming attempt; if it succeeds the ram misses and
    # neither ship takes damage (reading), else the damage is not saved
    from .dark_eldar import shadowfield_attempt_saved
    if shadowfield_attempt_saved(game_state, dice, target, "ram", f"ram by {rammer.name}",
                                 (rammer.x, rammer.y)):
        return {"target_facing": target_facing, "front_to_front": front_to_front,
                "target_rolls": [], "target_hits": 0, "rammer_rolls": [],
                "rammer_hits": 0, "shadowfield_saved": True}

    # Both ships face damage: each may brace before the dice are rolled (s.7;
    # the ram's Leadership test has already been passed)
    target_braced = offer_brace(game_state, target, rammer.id, f"{rammer.name} (ram)",
                                rammer.hits_max * max(0, 7 - target_armor) / 6)
    rammer_braced = offer_brace(game_state, rammer, target.id, f"{target.name} (ram)",
                                n_rammer_dice * max(0, 7 - rammer_armor) / 6)
    target = game_state.get_ship_by_id(target.id) or target
    rammer = game_state.get_ship_by_id(rammer.id) or rammer

    # --- Damage to target ---
    n_target_dice = rammer.hits_max
    target_rolls = dice.roll_d6(n_target_dice, f"Ram: {rammer.name} hits {target.name}")
    target_raw_hits = sum(1 for r in target_rolls if r >= target_armor)
    if target_raw_hits > 0:
        apply_damage(target, target_raw_hits, dice, game_state, ignores_shields=True,
                     target_braced=target_braced, attacker_key=rammer.id)

    # --- Counter-damage to rammer ---
    rammer_rolls = dice.roll_d6(n_rammer_dice, f"Ram counter: {target.name} hits {rammer.name}")
    rammer_raw_hits = sum(1 for r in rammer_rolls if r >= rammer_armor)
    if rammer_raw_hits > 0:
        rammer = game_state.get_ship_by_id(rammer.id) or rammer
        apply_damage(rammer, rammer_raw_hits, dice, game_state, ignores_shields=True,
                     target_braced=rammer_braced, attacker_key=target.id)

    game_state.add_log(
        f"  RAM: {rammer.name} ({n_target_dice}d6 vs {target_armor}+) → "
        f"{target_raw_hits} hits on {target.name} [{target_facing}]; "
        f"{target.name} counter ({n_rammer_dice}d6 vs {rammer_armor}+) → "
        f"{rammer_raw_hits} hits on {rammer.name}")

    return {
        "target_facing": target_facing,
        "front_to_front": front_to_front,
        "target_rolls": target_rolls,
        "target_hits": target_raw_hits,
        "rammer_rolls": rammer_rolls,
        "rammer_hits": rammer_raw_hits,
    }


def uses_crit_table(ship: Ship) -> bool:
    """Escorts and defenses with fewer than 3 starting hits don't roll on the
    Critical Hits table: a critical hit is 1 extra point of damage instead."""
    from .roks import breaks_up
    if breaks_up(ship):
        return False          # Rok / Warsphere / Caravan: each critical hit +1 damage instead
    return not (ship.ship_type in ("escort", "defense") and ship.hits_max < 3)


def becomes_blast_marker(ship: Ship) -> bool:
    """Escorts, and defenses with fewer than 3 starting hits, are replaced by a
    blast marker at 0 hits; they never roll catastrophic damage or become hulks."""
    from .roks import breaks_up
    return ship.ship_type == "escort" or breaks_up(ship) or (
        ship.ship_type == "defense" and ship.hits_max < 3)


def replace_with_blast_marker(ship: Ship, game_state: GameState) -> None:
    """Remove a destroyed escort (or small defense) and leave a blast marker."""
    ship.status = "destroyed"
    ship.hits_remaining = 0
    game_state.update_ship(ship)
    game_state.report(f"  {ship.name} DESTROYED (replaced with a blast marker)")
    marker_id = f"wreck_{ship.id}"
    from .roks import breaks_up
    if breaks_up(ship):
        # a Rok / Warsphere / Caravan breaks up: four blast markers (reading: on the
        # edge of its base, one each way)
        for i in range(4):
            mid = f"{marker_id}_{i}"
            if any(bm["id"] == mid for bm in game_state.blast_markers):
                continue
            a = math.radians(90 * i + 45)
            game_state.add_blast_marker(BlastMarker(
                id=mid, x=ship.x + ship.base_radius * math.cos(a),
                y=ship.y + ship.base_radius * math.sin(a), source="destroyed_escort",
                heading=cosmetic_heading(game_state)))
        return
    if not any(bm["id"] == marker_id for bm in game_state.blast_markers):
        game_state.add_blast_marker(BlastMarker(
            id=marker_id, x=ship.x, y=ship.y, source="destroyed_escort",
            heading=cosmetic_heading(game_state)))


@_true_viewed
def resolve_catastrophic(ship: Ship, dice: DiceRoller, game_state: GameState) -> str:
    """Roll on catastrophic damage table for a destroyed capital ship."""
    from .aa_turn import defer_catastrophic
    if defer_catastrophic(game_state, ship):
        return "destroyed in the end phase (delayed damage)"
    from .star_forts import quadrant_of, quadrant_lost, is_basilica
    if quadrant_of(ship) is not None:
        return quadrant_lost(game_state, dice, ship)      # a star fort quadrant
    if is_basilica(ship):
        return "basilica"                                  # destroyed with its last quadrant
    from .fire_ships import destroyed_by_damage
    if destroyed_by_damage(game_state, dice, ship):
        return "escort_destroyed"            # a fire ship detonated instead (on a 6)
    if becomes_blast_marker(ship):
        replace_with_blast_marker(ship, game_state)
        return "escort_destroyed"

    if "catastrophic_3d6" in ship.special_rules:
        # Mercury: 3D6 instead of 2D6, any result over 12 counts as 12
        roll = min(12, sum(dice.roll_d6(3, f"Catastrophic Damage for {ship.name} (3D6)")))
    else:
        roll = dice.roll_2d6(f"Catastrophic Damage for {ship.name}")
    result = lookup_catastrophic(roll, ship)
    game_state.report(f"Catastrophic Damage on {ship.name}: {result} (rolled {roll})")
    from .space_hulks import is_hulk_ship, hulk_catastrophe
    if is_hulk_ship(ship) and hulk_catastrophe(game_state, ship, result, dice):
        return result

    from .necrons import conserving_power
    if result in ("drifting_hulk", "burning_hulk") and conserving_power(ship):
        # Necron Power Conservation (Xenos p.39): a ship still conserving power
        # "will automatically phase out if turned into a drifting or burning
        # hulk; simply remove them instead" (scored as destroyed, no hulk)
        ship.status = "destroyed"
        ship.hits_remaining = 0
        game_state.update_ship(ship)
        game_state.report(f"  {ship.name} phases out instead of becoming a hulk")
        return "phased_out"

    if result == "drifting_hulk":
        ship.status = "drifting_hulk"
        ship.hits_remaining = 0
        game_state.update_ship(ship)
        game_state.report(f"  {ship.name} is now a DRIFTING HULK")

    elif result == "burning_hulk":
        ship.status = "burning_hulk"
        ship.hits_remaining = 0
        game_state.update_ship(ship)
        game_state.report(f"  {ship.name} is now a BURNING HULK")

    elif result in ("plasma_drive_overload", "warp_drive_implosion",
                    "biological_eruption", "bioplasma_detonation"):
        ship.status = "destroyed"
        ship.hits_remaining = 0
        game_state.update_ship(ship)
        resolve_explosion(ship, result, dice, game_state)

    return result


def resolve_explosion(ship: Ship, result: str, dice: DiceRoller,
                      game_state: GameState) -> List[str]:
    """Plasma drive overload or warp drive implosion centred on `ship`.

    Places blast markers, destroys ordnance in the 3D6cm radius, and hits
    every ship inside it with lance shots. A ship the blast destroys rolls
    its own catastrophic damage, so explosions can chain. Returns the log
    lines (also written to the game log).
    """
    lines: List[str] = []

    def log(msg):
        lines.append(msg)
        game_state.add_log(msg)

    if result in ("biological_eruption", "bioplasma_detonation"):
        return _tyranid_explosion(ship, result, dice, game_state, log, lines)

    strength = (ship.hits_max // 2 if result == "plasma_drive_overload"
                else ship.hits_max)
    blast_radius = sum(dice.roll_d6(3, "Explosion blast radius"))
    log(f"  EXPLOSION: {blast_radius}cm radius, "
        f"{strength} lance shots, {strength} blast markers")

    for i in range(strength):
        angle = (360 / strength) * i
        game_state.add_blast_marker(BlastMarker(
            id=f"explosion_{ship.id}_{i}",
            x=ship.x + EXPLOSION_BLAST_OFFSET_CM * math.cos(math.radians(angle)),
            y=ship.y + EXPLOSION_BLAST_OFFSET_CM * math.sin(math.radians(angle)),
            source="explosion", heading=angle))

    surviving = [o for o in game_state.ordnance
                 if math.hypot(o["x"] - ship.x, o["y"] - ship.y) > blast_radius]
    if len(surviving) < len(game_state.ordnance):
        log(f"  {len(game_state.ordnance) - len(surviving)} ordnance marker(s) "
            f"destroyed in the blast")
        game_state.ordnance = surviving

    for other_id in [s.id for s in game_state.get_ships()]:
        # Re-read each ship: a chained explosion may already have hit it
        other = game_state.get_ship_by_id(other_id)
        # Hulks in the blast are hit too (they re-roll catastrophic damage)
        if (not other or other.id == ship.id or other.status == "destroyed"
                or other.is_disengaged
                or (other.is_destroyed
                    and other.status not in ("drifting_hulk", "burning_hulk"))):
            continue
        dist = ship.distance_to(other)
        if dist > blast_radius:
            continue
        # The blast radius is known: ships caught in it may brace before the
        # lance shots are rolled (s.7)
        braced = offer_brace(game_state, other, ship.id, f"{ship.name} exploding",
                             strength * 0.5)
        other = game_state.get_ship_by_id(other.id) or other
        lance_dice = dice.roll_d6(
            strength, f"Explosion lance hits on {other.name} (4+)")
        hits = sum(1 for d in lance_dice if d >= 4)
        log(f"  {other.name} within blast radius ({dist:.1f}cm): {hits} hit(s)")
        if hits:
            apply_damage(other, hits, dice, game_state, target_braced=braced, rolled_to_hit=False,
                         attacker_key=ship.id, origin=(ship.x, ship.y))
            victim = game_state.get_ship_by_id(other.id)
            # A hulk already re-rolled inside apply_damage
            if victim and victim.hits_remaining <= 0 and victim.status == "active":
                log(f"  {victim.name} is destroyed by the explosion!")
                log(f"  {victim.name}: "
                    f"{resolve_catastrophic(victim, dice, game_state)}")
    return lines


def _tyranid_explosion(ship: Ship, result: str, dice: DiceRoller, game_state: GameState,
                       log, lines: List[str]) -> List[str]:
    """A Tyranid bio-ship's death (Xenos p.107). Biological eruption: blast
    markers equal to half its starting hits and a pyro-acid attack (gunnery,
    firepower = its starting damage) at every target within 3D6cm. Bio-plasma
    detonation: blast markers equal to its starting hits and a bio-plasma
    attack (Strength = half its starting damage; 4+, beyond 15cm only a 6, as
    bio-plasma) that shields don't stop. Holofields and similar defences give
    no protection. Readings: the gunnery dice come from the Gunnery table at
    the target's type and aspect from the dead ship, with no column shifts;
    ordnance in the radius isn't removed (the table doesn't say so)."""
    from .tables import get_gunnery_column, lookup_gunnery_dice
    eruption = result == "biological_eruption"
    markers = ship.hits_max // 2 if eruption else ship.hits_max
    strength = ship.hits_max if eruption else ship.hits_max // 2
    radius = sum(dice.roll_d6(3, "Bio-ship death radius (3D6cm)"))
    log(f"  {'BIOLOGICAL ERUPTION' if eruption else 'BIO-PLASMA DETONATION'}: "
        f"{radius}cm radius, {'firepower' if eruption else 'Strength'} {strength}, "
        f"{markers} blast markers")
    for i in range(markers):
        angle = (360 / max(1, markers)) * i
        game_state.add_blast_marker(BlastMarker(
            id=f"explosion_{ship.id}_{i}",
            x=ship.x + EXPLOSION_BLAST_OFFSET_CM * math.cos(math.radians(angle)),
            y=ship.y + EXPLOSION_BLAST_OFFSET_CM * math.sin(math.radians(angle)),
            source="explosion", heading=angle))
    for other_id in [s.id for s in game_state.get_ships()]:
        other = game_state.get_ship_by_id(other_id)
        if (not other or other.id == ship.id or other.status == "destroyed"
                or other.is_disengaged
                or (other.is_destroyed
                    and other.status not in ("drifting_hulk", "burning_hulk"))):
            continue
        dist = ship.distance_to(other)
        if dist > radius:
            continue
        braced = offer_brace(game_state, other, ship.id, f"{ship.name} dying",
                             strength * 0.5)
        other = game_state.get_ship_by_id(other.id) or other
        armour = other.armor_vs(ship.x, ship.y)
        if eruption:
            col = get_gunnery_column(gunnery_target_type(other),
                                     ship.get_target_orientation(other))
            n = lookup_gunnery_dice(strength, col)
            rolls = dice.roll_d6(n, f"Pyro-acid eruption vs {other.name} ({armour}+)")
            hits = sum(1 for d in rolls if d >= armour)
        else:
            need = 4 if dist <= 15 else 6
            rolls = dice.roll_d6(strength, f"Bio-plasma detonation vs {other.name} ({need}+)")
            hits = sum(1 for d in rolls if d >= need)   # shields don't protect
        log(f"  {other.name} within {radius}cm ({dist:.1f}cm): {hits} hit(s)")
        if hits:
            apply_damage(other, hits, dice, game_state, target_braced=braced,
                         rolled_to_hit=False, ignores_shields=not eruption,
                         attacker_key=ship.id, origin=(ship.x, ship.y))
            victim = game_state.get_ship_by_id(other.id)
            if victim and victim.hits_remaining <= 0 and victim.status == "active":
                log(f"  {victim.name} is destroyed by the death of {ship.name}!")
                log(f"  {victim.name}: {resolve_catastrophic(victim, dice, game_state)}")
    return lines


def _resolve_crit_cascade(roll_2d6: int, ship: Ship,
                           game_state: GameState) -> Optional[Dict]:
    """
    Resolve a critical hit with cascade rules.
    - If the rolled crit can't apply (no weapons in that slot), cascade to next highest
    - If an unrepairable crit already exists at that location, cascade to next highest
    - Ablative Prow Armor: ignore prow armament crits entirely (don't cascade)
    Returns the resolved crit data dict, or None if all cascaded off the table.
    """
    # Armament crit types (in table order by roll value)
    ARMAMENT_CRITS = {"dorsal_armament", "starboard_armament",
                      "port_armament", "prow_armament", "keel_armament",
                      "station_lances", "station_batteries", "station_bays",
                      "station_batteries_half",
                      # Tyranids: thorax weapons; spore cysts on a ship with none
                      "thorax_armament", "spores_injured", "spores_ruptured"}
    from .tables import crit_table_for
    table = crit_table_for(ship)

    test_roll = roll_2d6
    while test_roll <= 12:
        crit_data = table.get(test_roll)
        if crit_data is None:
            test_roll += 1
            continue

        crit_type = crit_data["crit_type"]

        # Special: Ablative Prow Armor ignores prow armament crits entirely
        if (crit_type == "prow_armament" and
                "ablative_prow_armor" in ship.special_rules):
            game_state.add_log(
                "  Prow Armament crit ignored (Ablative Prow Armor)")
            return None  # absorbed, not cascaded

        # Check if armament slot exists on this ship
        if crit_type in ARMAMENT_CRITS:
            if not ship.has_armament_slot(crit_type):
                game_state.add_log(
                    f"  {crit_data['name']}: no matching weapons, cascading up")
                test_roll += 1
                continue

        # Check if unrepairable crit already exists at this location
        if not crit_data["repairable"]:
            already_has = any(
                c.get("crit_type") == crit_type
                for c in ship.critical_damage)
            if already_has:
                game_state.add_log(
                    f"  {crit_data['name']}: already present (unrepairable), cascading up")
                test_roll += 1
                continue

        # This crit can apply
        if test_roll != roll_2d6:
            game_state.add_log(
                f"  Crit cascaded from {(table.get(roll_2d6) or {}).get('name', roll_2d6)} "
                f"to {crit_data['name']}")
        return crit_data

    return None  # cascaded off the top of the table




ARMAGEDDON_RANGE = 90.0


def armageddon_ready(ship: Ship) -> Optional[str]:
    """None if the Planet Killer's Armageddon Gun may fire now, else why not:
    not crippled, not on All Ahead Full / Burn Retros / Brace, loaded."""
    if ship.is_crippled:
        return "the Planet Killer is crippled"
    if ship.special_order in (SpecialOrder.ALL_AHEAD_FULL.value, SpecialOrder.BURN_RETROS.value,
                              SpecialOrder.BRACE_FOR_IMPACT.value):
        return "it is on All Ahead Full, Burn Retros or Brace for Impact"
    if "armageddon_broken" in ship.special_rules:
        return "the gun has shut down for the battle"
    if "armageddon_spent" in ship.special_rules:
        return "it needs Reload Ordnance"
    return None


def armageddon_recharging(ship) -> bool:
    """A Reload Ordnance check now risks the Armageddon Gun (Imperium p.24,
    07_chaos.md "Recharge"): the gun is spent and still working (reloading
    only torpedoes carries no risk)."""
    rules = getattr(ship, "special_rules", None) or []
    return "armageddon_spent" in rules and "armageddon_broken" not in rules


def armageddon_reload_dice(ship: Ship, d: Tuple[int, int], dice: DiceRoller, gs) -> None:
    """The Reload Ordnance check's two dice while the gun recharges: "On a
    double 6 it malfunctions (a critical hit on the Planet Killer, and the gun
    is useless for the rest of the battle); on any other double it may fire
    only once more, then shuts down for the battle." Reading: every roll made
    for the check counts (a re-rolled check too), passed or failed. `ship` is
    changed in place and written back."""
    if not armageddon_recharging(ship) or d[0] != d[1]:
        return
    if d[0] == 6:
        ship.special_rules = [r for r in ship.special_rules if r != "armageddon_last"] \
            + ["armageddon_broken"]
        gs.report(f"{ship.name}: double 6 recharging the Armageddon Gun: it MALFUNCTIONS "
                  f"(useless for the battle) and the ship takes a critical hit")
        roll_critical_hit(ship, dice, gs)
    elif "armageddon_last" not in ship.special_rules:
        ship.special_rules = list(ship.special_rules) + ["armageddon_last"]
        gs.report(f"{ship.name}: a double recharging the Armageddon Gun: it may fire only "
                  f"once more")
    gs.update_ship(ship)


def armageddon_path(ship: Ship, gs) -> Tuple[float, float, float, float, bool]:
    """(x0, y0, x1, y1, blocked): the template's centre track from the ship's
    stem straight ahead 90cm, stopping where it first meets a phenomenon that
    blocks line of sight (planets, moons, asteroid fields)."""
    from .los import check_los
    from .low_orbit import in_low_orbit
    rng = 60.0 if in_low_orbit(ship) else ARMAGEDDON_RANGE   # "only 60cm" on low orbit
    h = math.radians(ship.heading)
    x0 = ship.x + ship.base_radius * math.cos(h)
    y0 = ship.y + ship.base_radius * math.sin(h)
    phen = gs.get_phenomena()
    step, d = 0.5, 0.0
    while d < rng:
        nd = min(rng, d + step)
        ax, ay = x0 + d * math.cos(h), y0 + d * math.sin(h)
        bx, by = x0 + nd * math.cos(h), y0 + nd * math.sin(h)
        if not check_los(ax, ay, bx, by, phen).get("clear", True):
            return x0, y0, ax, ay, True
        d = nd
    return x0, y0, x0 + d * math.cos(h), y0 + d * math.sin(h), False


def resolve_armageddon_gun(ship: Ship, gs, dice: DiceRoller) -> Dict:
    """The Planet Killer's Armageddon Gun (07_chaos.md): the nova cannon
    template moved 90cm straight ahead from the stem. A ship whose base the
    centre hole passes over takes D6 hits, any other the template crosses 1;
    shields apply; ordnance it touches is removed; blocked, it stops and
    leaves D6 blast markers at the contact point. It then needs Reload
    Ordnance (`armageddon_spent`). Returns {"hits": {ship id: n}, "blocked",
    "path"} or {"error"}. On the low orbit table its range is 60cm and in
    Exterminatus a template reaching the planet edge destroys the planet
    (`planet_scenarios.armageddon_exterminates`)."""
    from .geometry import (NOVA_CANNON_TEMPLATE_RADIUS_CM as TR,
                           NOVA_CANNON_CENTER_HOLE_RADIUS_CM as CR)
    from .models import BlastMarker
    why = armageddon_ready(ship)
    if why:
        return {"error": why}
    x0, y0, x1, y1, blocked = armageddon_path(ship, gs)

    def seg(px, py):
        dx, dy = x1 - x0, y1 - y0
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L))
        return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))
    hits = {}
    for s in gs.get_ships():
        if s.id == ship.id or s.is_destroyed or s.is_disengaged:
            continue
        d = seg(s.x, s.y)
        if d <= s.base_radius + CR:
            hits[s.id] = dice.roll_d6(1, f"Armageddon Gun: centre over {s.name} (D6 hits)")[0]
        elif d <= s.base_radius + TR:
            hits[s.id] = 1
    gs.ordnance = [o for o in gs.ordnance if seg(o["x"], o["y"]) > TR + 1.0]
    if blocked:
        n = dice.roll_d6(1, "Armageddon Gun blocked: D6 blast markers")[0]
        for i in range(n):
            gs.add_blast_marker(BlastMarker(id=f"armageddon_{gs.next_serial()}_{i}",
                                            x=x1 + (i - n / 2) * 1.0, y=y1))
    # Dark Eldar shadowfields (owner, as nova cannon shots: `rule_shadowfield_nova`;
    # reading): a save against each hit
    from .dark_eldar import shadowfield_saves, shadowfield_need_vs
    for sid in list(hits):
        t = gs.get_ship_by_id(sid)
        need = shadowfield_need_vs(gs, t, "nova")
        if need is not None:
            hits[sid] -= shadowfield_saves(dice, t, hits[sid], "the Armageddon Gun", gs,
                                           (ship.x, ship.y), need)
            if hits[sid] <= 0:
                del hits[sid]
    for sid, n in hits.items():
        t = gs.get_ship_by_id(sid)
        apply_damage(t, n, dice, gs, target_braced=t.special_order
                     == SpecialOrder.BRACE_FOR_IMPACT.value, attacker_key=ship.id,
                     origin=(x0, y0))
    fresh = gs.get_ship_by_id(ship.id)
    fresh.special_rules = list(fresh.special_rules) + ["armageddon_spent"]
    if "armageddon_last" in fresh.special_rules:
        # a double on an earlier recharge: this was its last shot
        fresh.special_rules = [r for r in fresh.special_rules if r != "armageddon_last"] \
            + ["armageddon_broken"]
        gs.add_log(f"{ship.name}'s Armageddon Gun shuts down for the battle")
    gs.update_ship(fresh)
    gs.add_log(f"{ship.name} fires the Armageddon Gun"
               + (" (blocked)" if blocked else "") + f": {len(hits)} ship(s) hit")
    from .planet_scenarios import armageddon_exterminates
    if armageddon_exterminates(gs, ship, (x0, y0, x1, y1)):
        st = dict(gs.scenario_state or {})
        st["planet_destroyed"] = True
        gs.scenario_state = st
        gs.add_log(f"[Exterminatus] {ship.name}'s Armageddon Gun strikes the planet: it is "
                   f"destroyed!")
    return {"hits": hits, "blocked": blocked, "path": (x0, y0, x1, y1)}



def nightmare_targets(ship: Ship, gs) -> List[List[Ship]]:
    """The units a nightmare field may target: each enemy capital ship and each
    enemy escort squadron (as a list of its ships, nearest first) within 20cm
    (to the base, as the star pulse generator)."""
    from .necrons import FIELD_RANGE
    seen, out = set(), []
    for t in sorted(gs.get_ships(), key=lambda t: ship.distance_to(t)):
        if (t.player == ship.player or t.is_destroyed or t.is_disengaged
                or t.status != "active" or ship.distance_to(t) > FIELD_RANGE + t.base_radius):
            continue
        if t.ship_type == "escort" and t.squadron_id:
            if t.squadron_id in seen:
                continue
            seen.add(t.squadron_id)
            unit = [t] + [o for o in gs.get_ships() if o.id != t.id and o.player == t.player
                          and o.squadron_id == t.squadron_id and not o.is_destroyed
                          and not o.is_disengaged]
        else:
            unit = [t]
        out.append(unit)
    return out


def nightmare_field_error(ship: Ship) -> Optional[str]:
    from .necrons import field_usable
    if not field_usable(ship.is_crippled, ship.special_order or ""):
        return "a nightmare field can't be used while crippled or on special orders other than Lock On"
    if any(c.get("crit_type") == "monument" for c in ship.critical_damage):
        return "Monument damaged: no nightmare field until repaired"
    return None


def resolve_nightmare_field(ship: Ship, gs, dice: DiceRoller, target_id: str) -> Dict:
    """A Necron nightmare field (Xenos p.40): every enemy attack craft and
    boarding torpedo within 20cm is destroyed on 4+ (each marker, waves
    included), then the target (an enemy capital ship or escort squadron
    within 20cm) takes a Leadership test: failed, -1 Ld for the rest of the
    game and no special orders, Brace included, until after the end of its
    next turn (`necrons.strike_with_nightmare`). Readings: no line of sight
    needed (Remastered: an area effect); the test uses the target's own Ld.
    Returns {"failed": bool, "ordnance_destroyed": n} or {"error": ...}."""
    import math as _m
    from .necrons import FIELD_RANGE, field_ordnance_kills, nightmare_field, \
        strike_with_nightmare
    from .ordnance import CRAFT_STATS
    why = nightmare_field_error(ship)
    if why:
        return {"error": why}
    unit = next((u for u in nightmare_targets(ship, gs) if any(t.id == target_id for t in u)),
                None)
    if unit is None:
        return {"error": "the nightmare field's target must be an enemy capital ship or "
                         "escort squadron within 20cm"}
    out = {"failed": False, "ordnance_destroyed": 0}
    boarding = ("torpedo_boarding", "torpedo_boarding_guided")
    near = [o for o in gs.ordnance if o.get("owner_player") != ship.player
            and (o.get("ordnance_type") in CRAFT_STATS or o.get("ordnance_type") in boarding)
            and _m.hypot(o["x"] - ship.x, o["y"] - ship.y) <= FIELD_RANGE]
    gone = {m["id"] for m in field_ordnance_kills(dice, near, f"{ship.name} nightmare field")}
    if gone:
        gs.ordnance = [o for o in gs.ordnance if o["id"] not in gone]
        out["ordnance_destroyed"] = len(gone)
        gs.report(f"{ship.name} nightmare field destroys {len(gone)} attack craft / "
                  f"boarding torpedo marker(s)")
    target = unit[0]
    if nightmare_field(dice, target.leadership or 0):
        out["failed"] = True
        strike_with_nightmare(gs, unit, own_turn=gs.active_player == target.player)
        gs.report(f"{ship.name} nightmare field: {target.name}"
                  + (" and its squadron" if len(unit) > 1 else "")
                  + " fail the Leadership test: -1 Ld, no special orders until after the "
                    "end of their next turn")
    else:
        gs.report(f"{ship.name} nightmare field: {target.name} passes its Leadership test")
    return out


def resolve_star_pulse(ship: Ship, gs, dice: DiceRoller) -> Dict:
    """A Necron star pulse generator (Xenos p.40): a single roll to hit
    against the nearest Armour of each non-Necron ship within 20cm, and every
    enemy ordnance marker within 20cm destroyed on 4+ (each one, waves
    included). Not while crippled (power conservation counts) or on any order
    but Lock On. Hits are applied as normal hits (reading: shields stop them).
    Returns {"hits": {ship id: 1}, "ordnance_destroyed": n} or {"error": ...}."""
    from .necrons import field_usable, FIELD_RANGE, star_pulse_hits, field_ordnance_kills
    if not field_usable(ship.is_crippled, ship.special_order or ""):
        return {"error": "a star pulse generator can't fire while crippled or on special "
                         "orders other than Lock On"}
    targets = [t for t in gs.get_ships() if "necron" not in t.special_rules
               and not t.is_destroyed and not t.is_disengaged
               and ship.distance_to(t) <= FIELD_RANGE + t.base_radius]
    out = {"hits": {}, "ordnance_destroyed": 0}
    rolls = star_pulse_hits(dice, [t.armor_vs(ship.x, ship.y) for t in targets])
    for t, hit in zip(targets, rolls):
        if hit:
            fresh = gs.get_ship_by_id(t.id)
            apply_damage(fresh, 1, dice, gs, attacker_key=ship.id, origin=(ship.x, ship.y))
            gs.update_ship(fresh)
            out["hits"][t.id] = 1
            gs.add_log(f"{ship.name} star pulse hits {t.name}")
    import math as _m
    near = [o for o in gs.ordnance if o.get("owner_player") != ship.player
            and _m.hypot(o["x"] - ship.x, o["y"] - ship.y) <= FIELD_RANGE]
    gone = {m["id"] for m in field_ordnance_kills(dice, near, f"{ship.name} star pulse")}
    if gone:
        gs.ordnance = [o for o in gs.ordnance if o["id"] not in gone]
        out["ordnance_destroyed"] = len(gone)
        gs.add_log(f"{ship.name} star pulse destroys {len(gone)} ordnance marker(s)")
    return out
