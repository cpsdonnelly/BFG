"""Fleet list loader — reads fleet JSON files and instantiates Ship objects."""
import datetime
import json
import os
from typing import List, Dict

from .models import Ship

# Keys in fleet JSON that are fleet-file-specific, not Ship dataclass fields.
# spawn_* position keys get mapped to the Ship's x/y/heading fields.
_SPAWN_KEY_MAP = {
    "spawn_x": "x",
    "spawn_y": "y",
    "spawn_heading": "heading",
}

# All keys that must be stripped before passing to Ship(**d).
_FLEET_ONLY_KEYS = set(_SPAWN_KEY_MAP.keys())

# Ship dataclass field names (determined at import time from the class signature).
_SHIP_FIELDS: set = {
    f for f in Ship.__dataclass_fields__  # type: ignore[attr-defined]
}


def load_fleet_file(path: str) -> dict:
    """Load and return raw fleet JSON as a dict."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def fleet_to_ships(fleet_data: dict, player: int, seat: str = "",
                   used: set = None) -> List[Ship]:
    """
    Convert a loaded fleet dict into a list of Ship objects assigned to `player`.

    Fleet JSON may contain spawn_x/spawn_y/spawn_heading keys that map to the
    Ship's x/y/heading fields.  Any other unrecognised keys are silently dropped
    so that forward-compatible fleet files don't crash the loader.
    """
    ships: List[Ship] = []
    # team play (To do 22): `seat` controls these ships; `used` (shared by a
    # team's fleets) keeps the ids unique across the team
    used = set() if used is None else used
    for i, raw in enumerate(fleet_data.get("ships", [])):
        d: dict = {}

        # Map spawn_* → x/y/heading; keep the rest if they are real Ship fields.
        for k, v in raw.items():
            if k in _SPAWN_KEY_MAP:
                d[_SPAWN_KEY_MAP[k]] = v
            elif k in _SHIP_FIELDS:
                d[k] = v
            # Drop unrecognised fleet-file-only keys silently.

        d["player"] = player
        if seat:
            d["controller"] = seat
            # two team members' files may use the same squadron names
            if d.get("squadron_id"):
                d["squadron_id"] = f"{seat}:{d['squadron_id']}"
        # The fleet builder saves no ids (To do 32: such a fleet crashed the game
        # at start): a stable one from the player and the ship's place in the
        # file, so a seeded game and its replay give the ships the same ids
        if not d.get("id") or d["id"] in used:
            base = d.get("id") or f"p{seat or player}_s{i + 1}"
            n, sid = 1, base
            while sid in used:
                n += 1
                sid = f"{base}_{n}"
            d["id"] = sid
        used.add(d["id"])
        # The fleet's list (s.4), kept on each ship as a rule tag so the game
        # can check where its commander may go (commanders.py, To do 29)
        main_list = fleet_data.get("fleet_list") or ""
        if main_list:
            rules = list(d.get("special_rules") or [])
            if not any(r.startswith("fleet_list:") for r in rules):
                d["special_rules"] = rules + [f"fleet_list:{main_list}"]
        if "phage_mines" in (d.get("special_rules") or []):
            _phage_launchers(d)
        if (raw.get("fleet_list") or "").startswith("webway:"):
            # a Webway Portal reserve (Xenos p.12): starts off the table and
            # arrives through the Tormentor's portal (dark_eldar.webway_arrivals)
            d["status"], d["is_disengaged"] = "reserve", True
            d["special_rules"] = list(d.get("special_rules") or []) + ["webway_reserve"]
        ships.append(Ship(**d))

    if fleet_data.get("fleet_list") == "rt_wolf_pack":
        # "Pirate escort squadrons follow the convoy-ship rules for Leadership,
        # orders, and deployment; a squadron may be exempted for 1 Fortune"
        # (05_rogue-traders.md): Ld 7 for every check and test, +3D6cm on All
        # Ahead Full (src/fortune.py charges the exemption)
        from .fortune import PIRATE_ESCORTS, EXEMPT
        for sh in ships:
            if sh.ship_class in PIRATE_ESCORTS and EXEMPT not in (sh.upgrades or []):
                sh.special_rules = list(sh.special_rules) + ["convoy_rules"]
                sh.leadership, sh.leadership_table = 7, ""
    if fleet_data.get("fleet_list") == "chaos_khorne":
        # the Berzerker Fleet's boon: every Mark-of-Khorne ship (src/chaos_boons.py)
        for sh in ships:
            if "mark:khorne" in sh.special_rules and "berzerker_tide" not in sh.special_rules:
                sh.special_rules = list(sh.special_rules) + ["berzerker_tide"]
    for sh in ships:
        if "daemonship" in sh.special_rules and "ds_warp" not in sh.special_rules:
            # "all daemonships begin off the table" (src/daemonships.py)
            sh.special_rules = list(sh.special_rules) + ["ds_warp"]
            sh.status = "reserve"
    return ships


def _phage_launchers(d: dict) -> None:
    """Phage mines (Xenos p.103): "a ship's launch bays also count as mine
    launchers": one mine launcher per set of launch glands, of its strength and
    arcs, sharing the glands' load (`Ship.mark_launched`)."""
    weapons = list(d.get("weapons") or [])
    if any(w.get("weapon_type") == "mine_launcher" for w in weapons):
        return
    for w in [w for w in weapons if w.get("weapon_type") == "launch_bay"]:
        weapons.append({"name": f"{w.get('name', 'Launch glands')} (phage mines)",
                        "weapon_type": "mine_launcher", "strength": w.get("strength", 1),
                        "range_cm": 0, "arcs": list(w.get("arcs") or []), "mine_speed": 10})
    d["weapons"] = weapons


def export_fleet_with_damage(ships: List["Ship"], player: int, filepath: str) -> None:
    """Export a fleet JSON including current damage state for campaign/scenario use."""
    fleet_ships = []
    for s in ships:
        if s.player != player or s.is_destroyed:
            continue
        entry: Dict = {
            "ship_class": s.ship_class,
            "name": s.name,
            "faction": s.faction,
            "is_flagship": s.is_flagship,
            "admiral_type": s.admiral_type,
            "rerolls_remaining": s.rerolls_remaining,
            "own_rerolls": s.own_rerolls,
            "squadron_id": s.squadron_id,
            "spawn_x": s.x,
            "spawn_y": s.y,
            "spawn_heading": s.heading,
            "points_value": s.points_value,
            "upgrades": list(s.upgrades),
            "weapons": list(s.weapons),
            "special_rules": list(s.special_rules),
            # Damage state
            "hits_remaining": s.hits_remaining,
            "critical_damage": list(s.critical_damage),
            "ordnance_loaded_torps": s.ordnance_loaded_torps,
            "ordnance_loaded_craft": s.ordnance_loaded_craft,
            "ordnance_loaded_mines": s.ordnance_loaded_mines,
        }
        fleet_ships.append(entry)
    data = {
        "fleet_name": f"Campaign Fleet (Player {player})",
        "exported": datetime.datetime.now().isoformat(timespec="seconds"),
        "ships": fleet_ships,
    }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def find_unofficial_ships(fleet_data: dict) -> List[str]:
    """Return ship_class names in fleet_data that are not in the official or homebrew catalog."""
    from .ship_catalog import find_ship_class
    from .homebrew_catalog import get_homebrew_ship
    unofficial: List[str] = []
    for raw in fleet_data.get("ships", []):
        sc = raw.get("ship_class", "")
        if sc and not find_ship_class(sc) and not get_homebrew_ship(sc):
            unofficial.append(sc)
    return unofficial


def get_available_fleets(fleets_dir: str = "data/fleets") -> List[str]:
    """Return sorted list of absolute paths to all .json fleet files in fleets_dir."""
    if not os.path.isdir(fleets_dir):
        return []
    return sorted(
        os.path.join(fleets_dir, fn)
        for fn in os.listdir(fleets_dir)
        if fn.endswith(".json")
    )


def get_fleet_info(path: str) -> Dict[str, str]:
    """Return a summary dict with fleet_name, faction, description, total_points."""
    try:
        data = load_fleet_file(path)
    except (OSError, json.JSONDecodeError):
        return {"fleet_name": os.path.basename(path), "faction": "unknown",
                "description": "", "total_points": "?"}
    return {
        "fleet_name": data.get("fleet_name", os.path.basename(path)),
        "faction": data.get("faction", "unknown"),
        "description": data.get("description", ""),
        "total_points": str(data.get("total_points", "?")),
    }


def roll_starting_leadership(gs, dice, ai_dice=None) -> List[str]:
    """Core rules s.3 / Appendix 4: before the game, each booklet ship rolls a
    D6 on its faction's Leadership column. Escorts roll once per squadron and
    share the result; capital ships always roll individually. Ships without a
    Leadership table (homebrew, older fleet files) keep their saved value.

    ai_dice: roller for AI-controlled ships (so the human isn't asked to roll
    for them in manual or mixed dice mode); defaults to `dice`.
    """
    from .booklet_ships import LEADERSHIP_TABLES
    groups: Dict[tuple, List[int]] = {}
    for i, s in enumerate(gs.ships):
        # Chaos Space Marine crews: the Astartes column, or +1 to a commander's
        # fixed Leadership (max 10) (Veterans of the Long War)
        if "csm_crew" in s.get("special_rules", []):
            if s.get("leadership_table"):
                s["leadership_table"] = "Astartes"
            elif s.get("leadership"):
                s["leadership"] = min(10, s["leadership"] + 1)
        if not s.get("leadership_table"):
            continue
        if s.get("ship_type") == "escort" and s.get("squadron_id"):
            key = (s["player"], "squadron", s["squadron_id"])
        else:
            key = (s["player"], "ship", s["id"])
        groups.setdefault(key, []).append(i)

    logs = []
    for (player, _, _), indices in groups.items():
        first = gs.ships[indices[0]]
        tables = [gs.ships[i]["leadership_table"] for i in indices]
        # Dominion: rapid strike vessels squadroned with Space Marine escorts use
        # the Space Marine table
        key = "Astartes" if "Astartes" in tables else first["leadership_table"]
        table = LEADERSHIP_TABLES.get(key, LEADERSHIP_TABLES["Default"])
        from .teams import is_ai
        ai = is_ai(gs, player, Ship.from_dict(first))
        roller = ai_dice if (ai and ai_dice is not None) else dice
        names = ", ".join(gs.ships[i]["name"] for i in indices)
        roll = roller.roll_d6(1, f"Starting Leadership for {names} "
                                 f"({key} table)")[0]
        ld = table[roll - 1]
        # A Freebooter Kaptin adds +1 to the rolled Ld of the ship or
        # squadron he leads (owner ruling)
        # ... and a secondary commander adds +1 to a maximum ("ld_bonus:1:9")
        bonuses = [r.split(":") for i in indices
                   for r in gs.ships[i].get("special_rules", []) if r.startswith("ld_bonus:")]
        if bonuses:
            b = max(bonuses, key=lambda x: int(x[1]))
            cap = int(b[2]) if len(b) > 2 else 10
            ld = max(ld, min(cap, ld + int(b[1])))
        # Imperial Renegade cruisers subtract 1 from their rolled Leadership
        ld -= sum(-int(r.split(":")[1]) for i in indices[:1]
                  for r in gs.ships[i].get("special_rules", []) if r.startswith("ld_rolled:"))
        ld = max(0, ld)
        for i in indices:
            gs.ships[i]["leadership"] = ld
        gs.__dict__.pop("_stamp_memo", None)    # records changed in place
        logs.append(f"{names}: Leadership {ld} (rolled {roll})")
    # An Ork Space Hulk's fixed Ld 6 (not rolled): a Freebooter Kaptin's +1
    # still applies ("adds +1 Ld (to 7)", Xenos p.69)
    for s in gs.ships:
        if "space_hulk" in s.get("special_rules", []) and not s.get("leadership_table"):
            b = [r.split(":") for r in s.get("special_rules", []) if r.startswith("ld_bonus:")]
            if b and "hulk_ld_bonus_done" not in s["special_rules"]:
                s["leadership"] = min(10, (s.get("leadership") or 0) + int(b[0][1]))
                s["special_rules"] = list(s["special_rules"]) + ["hulk_ld_bonus_done"]
                logs.append(f"{s['name']}: Leadership {s['leadership']} (Freebooter Kaptin)")
    # "+1 Ld at all times (max 10)": Sensors (Emperor, Oberon) and the grand
    # cruisers' Comms Uplink, added after the roll or a commander's own Ld
    for s in gs.ships:
        bonus = sum(int(r.split(":")[1]) for r in s.get("special_rules", [])
                    if r.startswith("ld_always:"))
        if bonus:
            s["leadership"] = min(10, s["leadership"] + bonus)
            logs.append(f"{s['name']}: Leadership {s['leadership']} (+{bonus} at all times)")
    return logs


def pre_battle_rolls(gs, dice, ai_dice=None, choose_gift=None):
    """The rolls each ship makes before the battle, after its Leadership: torpedo
    types (Anointed / Refitted / Looted), the Mechanicus Vault of Technology,
    Lord Admiral Rath's Pride of Bakka refits. `ai_dice` rolls for AI ships;
    `choose_gift(ship_dict)` is a human's Gift choice on a 6. Returns log lines."""
    from .ordnance import roll_torpedo_types
    from .mechanicus import roll_vault_of_technology
    from .refits import pride_of_bakka
    logs = list(roll_torpedo_types(gs, dice, ai_dice=ai_dice))
    logs += roll_vault_of_technology(gs, dice, ai_dice=ai_dice, choose_fn=choose_gift)
    logs += pride_of_bakka(gs, dice, ai_dice=ai_dice)
    from .inquisition import purgator_leadership
    logs += purgator_leadership(gs)             # a radical Hereticus Purgator vessel
    return logs

