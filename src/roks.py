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

ROK_UNITS = ("Ork Rok", "Kroot Warsphere")
RULE = "rok_movement"
DRIFT_TURN_CM = 10.0          # a drift of 10cm or more sets the new heading


def is_rok(ship) -> bool:
    return RULE in (getattr(ship, "special_rules", None) or [])


@_rec.logged("rok_drift", lambda r, A: (A["gs"], dict(
    ship=A["ship_id"], direction=A["direction"], distance=A["distance"])))
def drift(gs, ship_id: str, direction: float, distance: float, log=None) -> None:
    """All Ahead Full's extra 2D6cm "in any direction at the end of its move":
    the whole distance in `direction` (degrees, the engine's frame), stopping
    at the table edge (reading); a shift of 10cm or more turns it to face
    that way."""
    ship = gs.get_ship_by_id(ship_id)
    if ship is None or distance <= 0:
        return
    r = math.radians(direction)
    rad = ship.base_radius
    ship.x = max(rad, min(gs.table_width - rad, ship.x + distance * math.cos(r)))
    ship.y = max(rad, min(gs.table_height - rad, ship.y + distance * math.sin(r)))
    turned = distance >= DRIFT_TURN_CM - 1e-9
    if turned:
        ship.heading = direction % 360
    gs.update_ship(ship)
    (log or gs.add_log)(f"  {ship.name} drifts {distance:g}cm at {direction % 360:.0f} deg"
                        + (" and faces that way" if turned else ""))
