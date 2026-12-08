"""BFG:XR Terrain Effects - Asteroid fields, dust clouds, warp rifts, tabletop effects"""
import math
import random  # noqa: F401 (tests patch it)
from typing import List, Dict
from .models import Ship, Phenomenon
from .game_state import GameState
from .dice import DiceRoller
from .geometry import current_shields


def check_ship_terrain_contact(ship: Ship, phenomena: List[Phenomenon]) -> List[Dict]:
    """
    Check if a ship is in contact with any terrain features.
    Returns list of {phenomenon, type, effects}.
    """
    contacts = []
    for p in phenomena:
        if _ship_contacts_phenomenon(ship, p):
            effects = get_phenomenon_effects(p)
            contacts.append({
                "phenomenon": p,
                "type": p.phenomenon_type,
                "effects": effects,
            })
    return contacts


def _ship_contacts_phenomenon(ship: Ship, p: Phenomenon) -> bool:
    """Check if a ship's base contacts a phenomenon."""
    r = ship.base_radius
    if "planet" in p.phenomenon_type and p.radius > 0:
        dist = math.sqrt((ship.x - p.x)**2 + (ship.y - p.y)**2)
        return dist <= p.radius + r
    else:
        # Rectangle check with base radius
        return (abs(ship.x - p.x) <= p.width / 2 + r and
                abs(ship.y - p.y) <= p.height / 2 + r)


def get_phenomenon_effects(p: Phenomenon) -> Dict:
    """Get the gameplay effects of a phenomenon type."""
    effects = {
        "blocks_los": False,
        "blocks_torpedoes": False,
        "destroys_attack_craft_on_6": False,
        "destroys_attack_craft": False,
        "speed_reduction": 0,
        "gunnery_shift": 0,  # right column shifts
        "shields_as_blast": False,  # treated as blast marker for shields
        "navigation_test": False,
        "navigation_dice": 2,  # 2D6 or 3D6
        "damage_on_fail": "D6",
        "max_fire_range": None,
        "half_firepower": False,
        "no_fire_if_crippled": False,
    }

    ptype = p.phenomenon_type

    if ptype == "asteroid_field":
        effects["blocks_los"] = True
        effects["blocks_torpedoes"] = True
        effects["destroys_attack_craft_on_6"] = True
        effects["navigation_test"] = True
        effects["navigation_dice"] = 2  # 3D6 if on AAF
        effects["damage_on_fail"] = "D6"
        effects["max_fire_range"] = 10  # can only fire within 10cm inside
        effects["half_firepower"] = True
        effects["no_fire_if_crippled"] = True

    elif ptype == "gas_dust_cloud":
        effects["shields_as_blast"] = True
        effects["speed_reduction"] = 5
        effects["gunnery_shift"] = 1

    elif ptype == "warp_rift":
        effects["blocks_los"] = True
        effects["blocks_torpedoes"] = True
        effects["destroys_attack_craft"] = True
        effects["navigation_test"] = True
        effects["navigation_dice"] = 3  # always 3D6
        effects["damage_on_fail"] = "lost_in_warp"

    elif "planet" in ptype:
        effects["blocks_los"] = True
        effects["blocks_torpedoes"] = True

    return effects


def resolve_asteroid_navigation(ship: Ship, dice: DiceRoller,
                                 gs: GameState,
                                 on_aaf: bool = False) -> Dict:
    """
    Resolve a ship navigating through an asteroid field.
    Requires Ld test (3D6 if on AAF). Escorts can re-roll.
    On failure: D6 damage (shields block normally, no blast markers).
    """
    num_dice = 3 if on_aaf else 2
    from .subplots import leadership as _sp_ld
    if "tyranid" not in ship.special_rules and "auto_ld_tests" not in ship.special_rules \
            and "refit:mgdf" not in ship.special_rules \
            and not (ship.ship_type == "escort" and (
                "chapter_tactic:shadow_engines" in ship.special_rules
                or "eldar_mms" in ship.special_rules)):
        from .movement import sirens_summon as _siren
        if not _siren(ship, gs):
            from .chaos_undivided import before_test as _undivided
            _undivided(gs, ship, "asteroid navigation")
    ld = _sp_ld(gs, ship)            # Fleet Experience / Blood Bond
    if "tyranid" in ship.special_rules:
        ld = 10                      # Tyranid navigation: always Ld 10 (Xenos p.105)

    if "auto_ld_tests" in ship.special_rules or "refit:mgdf" in ship.special_rules:
        # (also a Magneto-Gravitic Deflector Field, Xenos refit)
        gs.add_log(f"  {ship.name} navigates the asteroid field (automatic pass)")
        return {"passed": True, "roll": 0, "needed": ld, "damage": 0}
    # Shadow Engines: escort squadrons automatically pass to navigate asteroids;
    # so do Eldar escorts (MMS p.3)
    if ship.ship_type == "escort" and ("chapter_tactic:shadow_engines" in ship.special_rules
                                       or "eldar_mms" in ship.special_rules):
        gs.add_log(f"  {ship.name} navigates the asteroid field (Shadow Engines)")
        return {"passed": True, "roll": 0, "needed": ld, "damage": 0}

    from .movement import sirens_summon
    siren = sirens_summon(ship, gs)
    if siren:
        # Siren's Summon: a forced Leadership test fails (no re-rolls)
        gs.add_log(f"  {ship.name} fails asteroid navigation (Siren's Summon)")
        roll, passed = 0, False
    else:
        roll = sum(dice.roll_d6(num_dice,
            f"{ship.name} asteroid navigation ({num_dice}D6 vs Ld {ld})"))
        passed = roll <= ld

    result = {"passed": passed, "roll": roll, "needed": ld, "damage": 0}

    # Escorts can re-roll on failure
    if siren:
        pass
    elif not passed and (ship.ship_type == "escort" or "eldar_mms" in ship.special_rules):
        # escorts may re-roll; so do Eldar capital ships (MMS p.3)
        gs.add_log(f"  {ship.name} failed but escorts may re-roll")
        roll2 = sum(dice.roll_d6(num_dice,
            f"{ship.name} asteroid re-roll ({num_dice}D6 vs Ld {ld})"))
        passed = roll2 <= ld
        result["roll"] = roll2
        result["passed"] = passed
        if passed:
            gs.add_log(f"  Re-roll passed ({roll2} vs Ld {ld})")
    elif not passed:
        from .movement import fleet_reroll_offered
        if fleet_reroll_offered(gs, ship, "asteroid navigation", roll, ld):
            roll2 = sum(dice.roll_d6(num_dice,
                f"{ship.name} asteroid fleet re-roll ({num_dice}D6 vs Ld {ld})"))
            from .abaddon import after_reroll
            passed = after_reroll(gs, dice, ship, {"passed": roll2 <= ld})["passed"]
            result["roll"], result["passed"] = roll2, passed

    if not passed:
        # The Leadership test is failed: the ship may brace before the damage
        # is rolled (s.7)
        from .combat import offer_brace
        braced = offer_brace(gs, ship, "asteroid_field", "an asteroid field", 3.5 / 2)
        fresh = gs.get_ship_by_id(ship.id)
        if fresh is not None:          # keep a new brace when this copy is saved
            ship.special_order = fresh.special_order
            ship.previous_order = fresh.previous_order
            ship.brace_set_on_turn = fresh.brace_set_on_turn
            ship.brace_failed_vs = fresh.brace_failed_vs
        # D6 damage, shields block normally, no blast markers from shields
        dmg_roll = dice.roll_d6(1, f"Asteroid damage on {ship.name}")[0]
        result["damage"] = dmg_roll
        gs.add_log(
            f"  {ship.name} fails asteroid navigation! "
            f"Takes {dmg_roll} asteroid damage")

        # Apply damage (shields absorb but no blast markers placed)
        shields = current_shields(ship, gs.get_blast_markers())
        absorbed = min(dmg_roll, shields)
        hull_dmg = max(0, dmg_roll - absorbed)
        if hull_dmg > 0 and braced:
            saves = sum(1 for d in dice.roll_d6(hull_dmg, f"{ship.name} Brace saves (4+)")
                        if d >= 4)
            gs.add_log(f"  Brace saves: {saves} of {hull_dmg}")
            hull_dmg -= saves
        if hull_dmg > 0:
            gs.add_log(f"  {absorbed} absorbed by shields, {hull_dmg} hull damage")
            # normal damage: each point takes its critical check (owner: any
            # damage can cause a crit, raids and boarding aside)
            from .combat import apply_damage
            apply_damage(ship, hull_dmg, dice, gs, ignores_shields=True, rolled_to_hit=False)

        # Speed reduction: ship is forced back 5cm along reverse heading
        result["speed_reduction"] = 5
        reverse_rad = math.radians((ship.heading + 180) % 360)
        ship.x = max(0, min(gs.table_width, ship.x + 5 * math.cos(reverse_rad)))
        ship.y = max(0, min(gs.table_height, ship.y + 5 * math.sin(reverse_rad)))
        gs.add_log(f"  {ship.name} pushed back 5cm by asteroid impact")
        gs.update_ship(ship)
    else:
        gs.add_log(
            f"  {ship.name} navigates asteroids successfully "
            f"({roll} vs Ld {ld})")

    return result


def resolve_warp_rift_navigation(ship: Ship, dice: DiceRoller,
                                  gs: GameState) -> Dict:
    """
    Resolve a ship entering a warp rift.
    3D6 Ld test. Pass: reposition 2D6x10cm away. Fail: lost in warp.
    Eldar (MMS p.3) test at -2 Ld (Slaanesh), and once lost come home only on a
    3+ (permanently lost on 1-2).
    """
    eldar = "eldar_mms" in ship.special_rules
    from .subplots import leadership as _sp_ld
    if "tyranid" not in ship.special_rules:
        from .movement import sirens_summon as _siren
        if not _siren(ship, gs):
            from .chaos_undivided import before_test as _undivided
            _undivided(gs, ship, "warp rift navigation")
    ld = (10 if "tyranid" in ship.special_rules else _sp_ld(gs, ship)) - (2 if eldar else 0)
    from .movement import fleet_reroll_offered, sirens_summon
    siren = sirens_summon(ship, gs)
    if siren:
        # Siren's Summon: a forced Leadership test fails
        gs.add_log(f"  {ship.name} fails warp rift navigation (Siren's Summon)")
        roll, passed = 0, False
    else:
        roll = sum(dice.roll_d6(3, f"{ship.name} warp rift navigation (3D6 vs Ld {ld})"))
        passed = roll <= ld
    if not passed and not siren and fleet_reroll_offered(gs, ship, "warp rift navigation", roll, ld):
        roll = sum(dice.roll_d6(3, f"{ship.name} warp rift fleet re-roll (3D6 vs Ld {ld})"))
        from .abaddon import after_reroll
        passed = after_reroll(gs, dice, ship, {"passed": roll <= ld})["passed"]

    result = {"passed": passed, "roll": roll, "needed": ld}

    if passed:
        # Reposition 2D6 x 10cm away
        dist_dice = dice.roll_d6(2, "Reposition distance (2D6 x 10cm)")
        reposition_dist = sum(dist_dice) * 10
        # A random direction (a game roll: from the dice, so it is recorded)
        angle = dice.roll_direction(f"{ship.name} warp rift reposition direction")
        new_x = ship.x + reposition_dist * math.cos(math.radians(angle))
        new_y = ship.y + reposition_dist * math.sin(math.radians(angle))
        # Clamp to table
        new_x = max(5, min(gs.table_width - 5, new_x))
        new_y = max(5, min(gs.table_height - 5, new_y))

        ship.x = new_x
        ship.y = new_y
        gs.update_ship(ship)

        result["new_position"] = (new_x, new_y)
        result["distance"] = reposition_dist
        gs.add_log(
            f"  {ship.name} navigates warp rift! "
            f"Repositioned {reposition_dist}cm to ({new_x:.0f}, {new_y:.0f})")
    elif getattr(gs, "scenario_mode", "") == "navigate_storm":
        from .navigate_storm import lose_ship
        lose_ship(gs, ship)
    else:
        # Lost in warp
        ship.status = "disengaged"
        ship.is_disengaged = True
        gs.update_ship(ship)
        gs.add_log(
            f"  {ship.name} LOST IN THE WARP! "
            f"(rolled {roll} vs Ld {ld})")
        # Post-game: D6: 1=destroyed, 2-6=disengaged
        result["post_game_note"] = (
            "Roll D6 after game: 1-2=lost permanently, 3-6=temporarily lost (Eldar)" if eldar
            else "Roll D6 after game: 1=destroyed permanently, 2-6=temporarily lost")

    return result


def resolve_gas_dust_contact(ship: Ship, dice: DiceRoller,
                              gs: GameState) -> Dict:
    """
    Resolve a ship in contact with gas/dust cloud.
    Same effect as a single blast marker: -5cm speed,
    shieldless ships take 1 damage on D6=6.
    """
    result = {"speed_penalty": 5, "damage": 0}
    if "demiurg_commerce" in ship.special_rules or "necron" in ship.special_rules:
        return {"speed_penalty": 0, "damage": 0}      # Absorber fields / Necrons: immune
    if "eldar_mms" in ship.special_rules or "refit:nav_shields" in ship.special_rules:
        # Navigational Shields (refit): no speed loss to clouds;
        # Eldar suffer no movement penalties for celestial phenomena (MMS p.3);
        # the cloud's other effects (as a blast marker) still apply
        result["speed_penalty"] = 0

    # Shieldless means no shields at all or collapsed, not merely knocked down
    # Dark Eldar Spectral Plating (Xenos p.5): never damaged by gas clouds
    from .dark_eldar import spectral_or_polarized
    if ship.effective_shields == 0 and not spectral_or_polarized(ship):
        roll = dice.roll_d6(1, f"{ship.name} dust cloud damage (no shields, 6=1 damage)")[0]
        if roll == 6:
            result["damage"] = 1
            gs.add_log(f"  {ship.name} takes 1 damage from gas/dust cloud")
            from .combat import apply_damage
            apply_damage(ship, 1, dice, gs, ignores_shields=True, rolled_to_hit=False)

    return result


def resolve_post_move_terrain(gs: GameState, ship_id: str, dice: DiceRoller,
                              on_aaf: bool = False, log=None) -> None:
    """Resolve the asteroid / warp rift / dust cloud tests a move flagged
    (`movement.execute_movement` sets `in_asteroid_field`, `in_warp_rift`,
    `in_dust_cloud`) and clear the flags. Shared by the human move dialogs and
    the AI (whose moves used to leave the flags unresolved). A ship reduced to
    0 by asteroids rolls on the Catastrophic Damage table."""
    log = log or (lambda msg: None)

    def _clear(flag):
        u = gs.get_ship_by_id(ship_id)
        if u:
            u.special_rules = [r for r in u.special_rules if r != flag]
            gs.update_ship(u)
        return u

    updated = gs.get_ship_by_id(ship_id)
    if updated is not None and "ds_spectral" in updated.special_rules:
        for f in ("in_asteroid_field", "in_warp_rift", "in_dust_cloud"):
            _clear(f)
        return                      # a spectral daemonship ignores celestial phenomena
    if not updated or updated.is_disengaged:
        if updated:
            for f in ("in_asteroid_field", "in_warp_rift", "in_dust_cloud"):
                _clear(f)
        return
    if "in_asteroid_field" in (updated.special_rules or []):
        nav = resolve_asteroid_navigation(updated, dice, gs, on_aaf)
        if not nav["passed"]:
            log(f"  {updated.name}: asteroid damage {nav['damage']} HP!")
            sh = gs.get_ship_by_id(ship_id)
            if sh and sh.hits_remaining <= 0 and sh.status == "active":
                from .combat import resolve_catastrophic
                log(f"  {sh.name}: {resolve_catastrophic(sh, dice, gs)}")
        updated = _clear("in_asteroid_field")
    if updated and updated.status == "active" and \
            "in_warp_rift" in (updated.special_rules or []):
        nav = resolve_warp_rift_navigation(updated, dice, gs)
        if not nav["passed"]:
            log(f"  {updated.name}: LOST IN THE WARP!")
        else:
            pos = nav.get("new_position", (0, 0))
            log(f"  {updated.name}: emerged at ({pos[0]:.0f}, {pos[1]:.0f})")
        updated = _clear("in_warp_rift")
    if updated and "in_dust_cloud" in (updated.special_rules or []):
        if not updated.is_disengaged:
            resolve_gas_dust_contact(updated, dice, gs)
        _clear("in_dust_cloud")
    for f in ("in_asteroid_field", "in_warp_rift"):
        _clear(f)
