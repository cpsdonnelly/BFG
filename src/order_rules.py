"""Faction-specific special-order restrictions shared by the engine and rules helpers."""
from typing import Iterable, Optional

ELDAR_ALLOWED_ORDERS = ("all_ahead_full", "come_to_new_heading", "lock_on",
                        "reload_ordnance", "brace_for_impact", "none", "")
NECRON_FORBIDDEN_ORDERS = ("reload_ordnance",)


def order_error(order: str, special_rules: Optional[Iterable[str]]) -> str:
    """Return a faction restriction reason for an order, or an empty string."""
    rules = set(special_rules or ())
    if "eldar_mms" in rules and order == "burn_retros":
        return "Eldar may not use Burn Retros (MMS p.3)"
    if ("necron" in rules and "tomb_complex" not in rules
            and order in NECRON_FORBIDDEN_ORDERS):
        return "Necron ships may not use Reload Ordnance (Xenos p.39)"
    return ""


def order_allowed(order: str, special_rules: Optional[Iterable[str]]) -> bool:
    """Whether an order passes the faction-specific restrictions."""
    rules = set(special_rules or ())
    if "eldar_mms" in rules and order not in ELDAR_ALLOWED_ORDERS:
        return False
    return not order_error(order, special_rules)
