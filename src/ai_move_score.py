"""Move-score unit conversions shared by movement and other AI planners."""

from .ai_hazards import BATTERY_HITS_PER_FP
from .models import Ship


def _move_fp_unit(target: Ship, gs) -> float:
    """Expected VP represented by one battery firepower point against target."""
    from .ai_hazards import value_per_hit
    return BATTERY_HITS_PER_FP * max(0.0, value_per_hit(target, gs))


def _move_vp_to_fp(vp: float, target: Ship, gs) -> float:
    """Express expected VP in the move score's firepower units."""
    unit = _move_fp_unit(target, gs)
    return vp / unit if unit > 0 else 0.0
