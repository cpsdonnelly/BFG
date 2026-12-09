"""Rogue Trader Fortune (05_rogue-traders.md): "the commander has a Fortune
rating that works in parallel to the points limit; refits, special vessels,
etc. carry a Fortune cost, and the total cannot exceed the rating."

Rating: the Warrant of Trade origin's base (an option on the fleet commander,
`WARRANTS`), plus 1 for each point of the Rogue Trader convoy ships' transport
capacity (sloops' halves rounded down on the total; a Man O' War's Cargo
Module counts), raised by half (rounded down) under an Imperial Trade Mandate
or halved (rounded up) under a Ministorum Bequest; Exiled from Power adds 1
for each non-Rogue-Trader capital ship.
Spent: options with a Fortune cost (Man O' War chassis, shields, prow lances, an
extra port / starboard set, Bond-Captains), the hired classes' costs in the
Rogue Trader lists (`CLASS_FORTUNE`), refits (a Man O' War's first in each
category 1, the second 2 ...; a Carrack's 1), Xenos Cutter squadrons in a
Fleet Detachment (1 for 1-3 ships, 2 for 4-6), the Wolf-Pack's xenos escort
squadrons (1 each); Self-Promotion: each non-Rogue-Trader capital ship 1.

Readings (docs/RULINGS.md): only the Rogue Trader lists' own ships count (a
Detachment's host fleet doesn't); "non-Rogue-Trader" means allies of
convenience (Demiurg / Kroot mercenaries, xenos), not the classes that "count
as Rogue Trader vessels"; every Rogue Trader convoy ship's transport counts,
Escort Carriers and Convoy Monitors included; the pirate strike cruiser's
refits cost no Fortune (none is given). Not built: a Wolf-Pack escort
squadron's exemption is charged here (1 a squadron); the convoy-ship rules
it lifts are applied at fleet load (`fleet_loader`: Ld 7, +3D6cm on All Ahead
Full; deployment as other escorts, reading). Pure logic."""
from __future__ import annotations

from typing import Dict, List, Optional

RT_LISTS = ("rt_detachment", "rt_expedition", "rt_wolf_pack")
MOW = "Rogue Trader Man O' War (base Brig)"
WARRANT = "Warrant of Trade: "
WARRANTS = {
    "Exiled from Power": 1,
    "Imperial Trade Mandate": 3,
    "Recognition of Service": 5,
    "Cloak and Dagger Scheme": 5,
    "Ministorum Bequest": 7,
    "Self-Promotion": 9,
}
CLASS_FORTUNE = {
    "Rogue Trader Escort Carrier": 2, "Rogue Trader Convoy Monitor": 2,
    "Lunar Cruiser": 1, "Carnage Cruiser": 1, "Tyrant Cruiser": 1, "Murder Cruiser": 1,
    "Slaughter Cruiser": 1, "Strike Cruiser": 2,
    "Stronghold Commerce Vessel": 2, "Bastion Commerce Vessel": 1,
    "Citadel Commerce Vessel": 1, "Kroot Warsphere": 1,
}
# classes in the Rogue Trader lists that "count as Rogue Trader vessels"
# the Wolf-Pack's pirate escorts (convoy-ship rules unless their squadron is exempt)
PIRATE_ESCORTS = ("Rogue Trader Escort Carrier", "Rogue Trader Convoy Monitor",
                  "Infidel Raider", "Havoc Raider", "Iconoclast Destroyer",
                  "Rogue Trader Sloop", "Rogue Trader Caravel")
EXEMPT = "Pirate escort: acts as a normal escort"
COUNT_AS_RT = {"Lunar Cruiser", "Carnage Cruiser", "Tyrant Cruiser", "Murder Cruiser",
               "Slaughter Cruiser", "Strike Cruiser"}


def exemption_options(row: dict) -> List[Dict]:
    if row.get("name") not in PIRATE_ESCORTS:
        return []
    return [{"name": EXEMPT, "description": "1 Fortune a squadron (Wolf-Pack): the squadron's "
             "members act as normal escorts, not under the convoy-ship rules (Ld 7, +3D6cm "
             "on All Ahead Full).", "points_cost": 0, "effect": {}, "restrictions": []}]


def warrant_options(faction: str) -> List[Dict]:
    """The Warrant of Trade origin, chosen on the fleet commander's ship."""
    if faction != "Rogue Traders":
        return []
    from .booklet_options import commander_names
    need = "requires_any:" + "|".join(commander_names("Rogue Traders"))
    return [{"name": f"{WARRANT}{w}", "description": f"Free: the fleet's Fortune rating "
             f"{base}" + {"Exiled from Power": "; +1 for each non-Rogue-Trader capital ship",
                          "Imperial Trade Mandate": "; convoy ships' Fortune +50%",
                          "Recognition of Service": "; Men O' War: no Xenos refits, a third "
                                                    "Imperial one",
                          "Cloak and Dagger Scheme": "; Men O' War: no Imperial refits, a "
                                                     "third Xenos one",
                          "Ministorum Bequest": "; convoy ships' Fortune halved",
                          "Self-Promotion": "; each non-Rogue-Trader capital ship costs 1"}[w]
             + ".", "points_cost": 0, "effect": {}, "restrictions": ["group:rt_warrant", need]}
            for w, base in WARRANTS.items()]


def _rt_rows(rows: List[dict], main_key: Optional[str]) -> List[dict]:
    return [r for r in rows if (r.get("list") or main_key) in RT_LISTS]


def _warrant(rows) -> Optional[str]:
    for r in rows:
        for u in r.get("upgrades", []):
            if u.startswith(WARRANT):
                return u[len(WARRANT):]
    return None


def _non_rt_capitals(rows) -> int:
    return sum(1 for r in rows if r["entry"].ship_type in ("cruiser", "battleship")
               and r["entry"].faction != "rogue_traders"
               and r["entry"].ship_class not in COUNT_AS_RT)


def _transport(rows) -> int:
    total = 0.0
    for r in rows:
        if r["entry"].faction != "rogue_traders":
            continue
        rules = list(r["entry"].special_rules or [])
        by = {u.name: u for u in r["entry"].upgrades_available}
        for u in r.get("upgrades", []):
            rules += list((by[u].effect or {}).get("add_special_rules", []) if u in by else [])
        total += sum(float(x.split(":", 1)[1]) for x in rules if x.startswith("transport:"))
    return int(total)                      # sloops' halves round down on the total


def rating(rows: List[dict], main_key: Optional[str] = None) -> int:
    rt = _rt_rows(rows, main_key)
    w = _warrant(rt)
    convoy = _transport(rt)
    if w == "Imperial Trade Mandate":
        convoy = convoy * 3 // 2
    elif w == "Ministorum Bequest":
        convoy = -(-convoy // 2)
    extra = _non_rt_capitals(rt) if w == "Exiled from Power" else 0
    return WARRANTS.get(w or "", 0) + convoy + extra


def _refit_category(name: str) -> Optional[str]:
    from .refits import IMPERIAL_TABLES, XENOS_TABLES
    plain = name.split("refit: ", 1)[-1]
    for cat, table in IMPERIAL_TABLES + XENOS_TABLES:
        if any(n == plain for n, _r in table.values()):
            return cat
    return None


def spent(rows: List[dict], main_key: Optional[str] = None) -> int:
    rt = _rt_rows(rows, main_key)
    total = 0
    for r in rt:
        e = r["entry"]
        by = {u.name: u for u in e.upgrades_available}
        total += CLASS_FORTUNE.get(e.ship_class, 0)
        if e.ship_class == MOW:
            # "A Man O' War with 8+ Hits may take an extra P/S weapon set for
            # +2 Fortune": sets beyond its chassis' own
            from .man_o_war import chassis_of
            sets = sum(1 for u in r.get("upgrades", []) if u.startswith("MoW P/S set:"))
            own = 2 if chassis_of(r.get("upgrades")) in ("grand", "line") else 1
            total += 2 * max(0, sets - own)
        cats: Dict[str, int] = {}
        for u in r.get("upgrades", []):
            opt = by.get(u)
            total += getattr(opt, "fortune", 0) or 0
            if "refit: " in u and not u.startswith(("Radical", "Pirate")):
                cat = _refit_category(u) or "?"
                cats[cat] = cats.get(cat, 0) + 1
                total += cats[cat]          # the first in a category 1, the second 2 ...
    if _warrant(rt) == "Self-Promotion":
        total += _non_rt_capitals(rt)
    squads: Dict[str, List[dict]] = {}
    for r in rt:
        if r.get("squadron_id") and r["entry"].ship_type == "escort" \
                and (r["entry"].faction not in ("rogue_traders", "chaos")
                     or r["entry"].ship_class == "Xenos Cutter"):     # xenos escorts
            squads.setdefault(r["squadron_id"], []).append(r)
    wolf = (main_key == "rt_wolf_pack")
    if wolf:
        # an exempted pirate escort squadron: 1 Fortune
        total += len({r.get("squadron_id") or id(r) for r in rt
                      if EXEMPT in r.get("upgrades", [])})
    for members in squads.values():
        cutters = all(m["entry"].ship_class == "Xenos Cutter" for m in members)
        if wolf:
            total += 1                       # a xenos escort squadron: 1 Fortune each
        elif cutters:
            total += 1 if len(members) <= 3 else 2
    return total


def fortune_errors(rows: List[dict], main_key: Optional[str]) -> List[str]:
    rt = _rt_rows(rows, main_key)
    if not rt:
        return []
    errors = []
    if _warrant(rt) is None:
        errors.append("A Rogue Trader force needs a Warrant of Trade origin (an option on "
                      "its fleet commander's ship): it sets the Fortune rating.")
    have, used = rating(rows, main_key), spent(rows, main_key)
    if used > have:
        errors.append(f"Fortune: {used} spent, the rating is {have}.")
    w = _warrant(rt)
    for r in rt:
        if r["entry"].ship_class != MOW:
            continue
        refits = [u for u in r.get("upgrades", []) if "refit: " in u]
        imp = [u for u in refits if u.startswith("Imperial refit")]
        xen = [u for u in refits if u.startswith("Xenos refit")]
        if w == "Recognition of Service" and xen:
            errors.append("Recognition of Service: Men O' War may not take Xenos refits.")
        if w == "Cloak and Dagger Scheme" and imp:
            errors.append("Cloak and Dagger Scheme: Men O' War may not take Imperial refits.")
        most = 3 if w in ("Recognition of Service", "Cloak and Dagger Scheme") else 2
        if len(refits) > most:
            errors.append(f"A Man O' War takes up to {most} Special Refits ({len(refits)}).")
    return errors
