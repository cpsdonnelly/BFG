"""The Ork Rok (Xenos p.72, 11_orks.md) and the Kroot Warsphere (Xenos p.98,
12_tau-allies.md), whose "movement and damage rules are identical": "moves
exactly 10cm straight each turn; may not turn or use Burn Retros or Come to New
Heading. On All Ahead Full it moves an extra 2D6cm in any direction at the end
of its move; if that shifts it 10cm or more in a new direction, that becomes its
heading ... Crippled Roks and Roks in blast markers do not slow." "Each
critical hit instead inflicts +1 point of damage ... At 0 damage it breaks up
with no Catastrophic Damage roll: replace it with four blast markers." Both
pass All Ahead Full automatically (the Rok by 'Ere We Go!, the Warsphere by its
omni-directional thrusters). Pure logic; the engine calls these."""
import math

from . import recorder as _rec

# the Stryxis Caravan Vessel moves and takes damage "as the Ork Rok / Kroot
# Warsphere" (05_rogue-traders.md)
ROK_UNITS = ("Ork Rok", "Kroot Warsphere", "Stryxis Caravan Vessel")
RULE = "rok_movement"
DRIFT_TURN_CM = 10.0          # a drift of 10cm or more sets the new heading


def is_rok(ship) -> bool:
    return RULE in (getattr(ship, "special_rules", None) or [])


# The Nicassar Caravan (Xenos p.95, 12_tau-allies.md): "Moves exactly 10cm in
# any direction each movement phase and never needs to turn; not slowed by
# blast markers, celestial phenomena, or being crippled; cannot use All Ahead
# Full, Burn Retros, or Come to New Heading ... Distributed Systems: a critical
# hit instead inflicts one extra point of damage; at zero hits it is replaced by
# four blast markers centred on where it was destroyed (no catastrophic damage
# roll)". Built as one free turn of any angle before it moves (its direction),
# then exactly 10cm straight.
CARAVAN_UNITS = ("Nicassar Caravan",)
CARAVAN_RULE = "caravan_movement"


def is_caravan(ship) -> bool:
    return CARAVAN_RULE in (getattr(ship, "special_rules", None) or [])


# The Activated Blackstone Fortress (Rulebook p.69, 06_support-assets.md): "It
# can move up to 10cm in any direction in each of its movement phases; it does
# not need to turn" (rule `free_direction`): as the Caravan, its direction is a
# turn of any angle before it moves, then up to 10cm straight.
FREE_DIRECTION_RULE = "free_direction"


def turns_before_moving(ship) -> bool:
    """Moves in any direction (a free turn of any angle before moving, none
    after): the Caravan and the Activated Blackstone Fortress."""
    rules = getattr(ship, "special_rules", None) or []
    return CARAVAN_RULE in rules or FREE_DIRECTION_RULE in rules


def breaks_up(ship) -> bool:
    """Rok / Warsphere / Caravan damage: each critical hit +1 damage, four
    blast markers at 0 hits, no Catastrophic Damage roll."""
    return is_rok(ship) or is_caravan(ship)


def fixed_ten(ship) -> bool:
    """Moves exactly its speed, never slowed (Roks, Warspheres, Caravans)."""
    return is_rok(ship) or is_caravan(ship)


@_rec.logged("rok_drift", lambda r, A: (A["gs"], dict(
    ship=A["ship_id"], direction=A["direction"], distance=A["distance"])))
def drift(gs, ship_id: str, direction: float, distance: float, log=None) -> None:
    """All Ahead Full's extra 2D6cm "in any direction at the end of its move":
    the whole distance in `direction` (degrees, the engine's frame); a shift of
    10cm or more turns it to face that way. It doesn't stop at the table edge
    (owner review C1, s.37: "any vessel that moves off of the table edge during
    play for any reason counts as being disengaged"): drifting off disengages it,
    as a move off the table does (or destroys it where the scenario says so)."""
    ship = gs.get_ship_by_id(ship_id)
    if ship is None or distance <= 0:
        return
    r = math.radians(direction)
    ship.x = ship.x + distance * math.cos(r)
    ship.y = ship.y + distance * math.sin(r)
    turned = distance >= DRIFT_TURN_CM - 1e-9
    if turned:
        ship.heading = direction % 360
    gs.update_ship(ship)
    (log or gs.add_log)(f"  {ship.name} drifts {distance:g}cm at {direction % 360:.0f} deg"
                        + (" and faces that way" if turned else ""))
    from .disengage import check_off_table, process_involuntary_disengage
    if check_off_table(ship, gs.table_width, gs.table_height):
        from .scenarios import off_table_destroyed, record_exit
        record_exit(gs, ship)
        if off_table_destroyed(gs, ship):
            ship.status = "destroyed"
            ship.hits_remaining = 0
            gs.update_ship(ship)
            gs.add_log(f"{ship.name} drifted off the wrong table edge: destroyed")
            return
        process_involuntary_disengage(ship, gs)


def forbidden_orders(ship) -> tuple:
    """Special orders the unit may never use (Roks / Warspheres / space hulks:
    Burn Retros and Come to New Heading; the Caravan All Ahead Full too)."""
    rules = getattr(ship, "special_rules", None) or []
    out = ()
    if is_rok(ship) or "space_hulk" in rules or is_caravan(ship):
        out = ("burn_retros", "come_to_new_heading")
    if is_caravan(ship):
        out += ("all_ahead_full",)
    return out
