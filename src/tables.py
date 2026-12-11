"""BFG:XR Table Lookups - Gunnery, Critical Hits, Catastrophic Damage"""

# Gunnery table structure (6 columns, 0-5):
#   Col 0: Initial Firepower (= the FP value itself, leftmost)
#   Col 1: Defenses (ships that moved <5cm)
#   Col 2: Closing Capital Ships
#   Col 3: Closing Escorts / Moving Away Capital Ships
#   Col 4: Moving Away Escorts / Abeam Capital Ships
#   Col 5: Abeam Escorts / Ordnance Waves (rightmost)
#
# Left shift past col 0 = return FP value (can't get better)
# Right shift past col 5 = return 0 (can't hit)
#
# Array stores columns 1-5 (indices 0-4).
# Column 0 is simply the FP key.

GUNNERY_TABLE = {
    1:  [1, 1, 1, 0, 0],
    2:  [2, 1, 1, 1, 0],
    3:  [3, 2, 2, 1, 1],
    4:  [4, 3, 2, 1, 1],
    5:  [5, 4, 3, 2, 1],
    6:  [5, 4, 3, 2, 1],
    7:  [6, 5, 4, 2, 1],
    8:  [7, 6, 4, 3, 2],
    9:  [8, 6, 5, 3, 2],
    10: [9, 7, 5, 4, 2],
    11: [10, 8, 6, 4, 2],
    12: [11, 8, 6, 4, 2],
    13: [12, 9, 7, 5, 3],
    14: [13, 10, 7, 5, 3],
    15: [14, 11, 8, 5, 3],
    16: [14, 11, 8, 6, 3],
    17: [15, 12, 9, 6, 3],
    18: [16, 13, 9, 6, 4],
    19: [17, 13, 10, 7, 4],
    20: [18, 14, 10, 7, 4],
}

# Column indices (0-5)
COL_INITIAL_FP = 0          # FP value itself (leftmost, shift cap)
COL_DEFENSES = 1            # array[0]
COL_CLOSING_CAPITAL = 2     # array[1]
COL_CLOSING_ESCORT = 3      # array[2] (also Moving Away Capital)
COL_MOVING_AWAY_ESCORT = 4  # array[3] (also Abeam Capital)
COL_ABEAM_ESCORT = 5        # array[4] (also Ordnance)


def get_gunnery_column(target_type: str, target_aspect: str,
                       is_ordnance: bool = False) -> int:
    """
    Returns the column index (0-5) for the gunnery table.
    target_type: "capital", "escort", "defense", "ordnance"
    target_aspect: "closing", "moving_away", "abeam"
    """
    if is_ordnance or target_type == "ordnance":
        return COL_ABEAM_ESCORT  # col 5

    if target_type == "defense":
        return COL_DEFENSES  # col 1

    if target_type == "capital":
        if target_aspect == "closing":
            return COL_CLOSING_CAPITAL      # col 2
        elif target_aspect == "moving_away":
            return COL_CLOSING_ESCORT       # col 3 (shared with closing escort)
        elif target_aspect == "abeam":
            return COL_MOVING_AWAY_ESCORT   # col 4 (shared with moving away escort)
        return COL_CLOSING_CAPITAL

    if target_type == "escort":
        if target_aspect == "closing":
            return COL_CLOSING_ESCORT       # col 3 (shared with moving away capital)
        elif target_aspect == "moving_away":
            return COL_MOVING_AWAY_ESCORT   # col 4 (shared with abeam capital)
        elif target_aspect == "abeam":
            return COL_ABEAM_ESCORT         # col 5 (shared with ordnance)
        return COL_CLOSING_ESCORT

    return COL_CLOSING_CAPITAL  # fallback



def lookup_gunnery_dice(firepower: int, column: int, shifts: int = 0) -> int:
    """
    Look up how many dice to roll on the gunnery table.
    firepower: effective FP (after halving, cripple, etc.)
    column: base column index (0-5) from get_gunnery_column
    shifts: net column shifts (negative = left/better, positive = right/worse)
    Returns number of dice to roll (minimum 0).
    """
    if firepower <= 0:
        return 0

    # Handle FP > 20: split into 20 + remainder
    if firepower > 20:
        dice_20 = lookup_gunnery_dice(20, column, shifts)
        dice_rem = lookup_gunnery_dice(firepower - 20, column, shifts)
        return dice_20 + dice_rem

    fp = min(20, max(1, firepower))

    # Apply shifts to column
    final_col = column + shifts

    # Left shift past col 0 (Initial FP) = return the FP value itself
    if final_col <= COL_INITIAL_FP:
        return fp

    # Right shift past col 5 (Abeam Escort / Ordnance) = 0 dice
    if final_col > COL_ABEAM_ESCORT:
        return 0

    # Convert column index (1-5) to array index (0-4)
    array_idx = final_col - 1
    return GUNNERY_TABLE[fp][array_idx]


# Critical Hits Table (2D6)
CRITICAL_HITS = {
    2:  {"name": "Dorsal Armament Damaged", "extra_damage": 0, "crit_type": "dorsal_armament", "repairable": True},
    3:  {"name": "Starboard Armament Damaged", "extra_damage": 0, "crit_type": "starboard_armament", "repairable": True},
    4:  {"name": "Port Armament Damaged", "extra_damage": 0, "crit_type": "port_armament", "repairable": True},
    5:  {"name": "Prow Armament Damaged", "extra_damage": 0, "crit_type": "prow_armament", "repairable": True},
    6:  {"name": "Engine Room Damaged", "extra_damage": 1, "crit_type": "engine_room", "repairable": True},
    7:  {"name": "Fire!", "extra_damage": 0, "crit_type": "fire", "repairable": True},
    8:  {"name": "Thrusters Damaged", "extra_damage": 1, "crit_type": "thrusters_damaged", "repairable": True},
    9:  {"name": "Bridge Smashed", "extra_damage": 0, "crit_type": "bridge_smashed",
         "repairable": False, "commander_slain": True, "ld_loss": 3,
         "ld_loss_unless_special_rule": "demiurg_commerce",
         "conditional_extra_damage": {"special_rule": "demiurg_commerce", "amount": 1}},
    10: {"name": "Shields Collapse", "extra_damage": 0, "crit_type": "shields_collapse", "repairable": False},
    11: {"name": "Hull Breach", "extra_damage": "D3", "crit_type": "hull_breach", "repairable": False},
    12: {"name": "Bulkhead Collapse", "extra_damage": "D6", "crit_type": "bulkhead_collapse", "repairable": False},
}

# Eldar Critical Hits Table (Appendix 3; update 62: XR's, Xenos p.17, in place of
# MMS p.5): all Corsair and Craftworld Eldar vessels
ELDAR_CRITICAL_HITS = {
    2:  {"name": "Infinity Circuit Damaged", "extra_damage": 0, "crit_type": "infinity_circuit", "repairable": True,
         "ld_loss": 1},
    3:  {"name": "Keel Armament Damaged", "extra_damage": 0, "crit_type": "keel_armament", "repairable": True},
    4:  {"name": "Prow Armament Damaged", "extra_damage": 0, "crit_type": "prow_armament", "repairable": True},
    5:  {"name": "Mast Lines Severed", "extra_damage": 0, "crit_type": "mast_lines", "repairable": True},
    6:  {"name": "Mainsail Scarred", "extra_damage": 0, "crit_type": "mainsail_scarred", "repairable": True},
    7:  {"name": "Superstructure Damaged", "extra_damage": 1, "crit_type": "eldar_superstructure", "repairable": True},
    8:  {"name": "Mainsail Shredded", "extra_damage": 0, "crit_type": "mainsail_shredded", "repairable": True},
    9:  {"name": "Infinity Circuit Smashed", "extra_damage": 1, "crit_type": "infinity_circuit_smashed",
         "repairable": False, "ld_loss": 3, "commander_slain": True},
    10: {"name": "Field Generators Destroyed", "extra_damage": 0, "crit_type": "field_generators",
         "repairable": False, "remove_special_rule": "holofield"},
    11: {"name": "Hull Breach", "extra_damage": "D3", "crit_type": "hull_breach", "repairable": False},
    12: {"name": "Bulkhead Collapse", "extra_damage": "D6", "crit_type": "bulkhead_collapse", "repairable": False},
}


# Dark Eldar Critical Hits Table (Appendix 3, Xenos p.6); "ld_loss" for
# Commanders Slain (never repaired); Control Circuit's -1 is given back when
# repaired ("ld_repairable")
DARK_ELDAR_CRITICAL_HITS = {
    2:  {"name": "Control Circuit Damaged", "extra_damage": 0, "crit_type": "control_circuit", "repairable": True,
         "ld_loss": 1},
    3:  {"name": "Keel Armament Damaged", "extra_damage": 0, "crit_type": "keel_armament", "repairable": True},
    4:  {"name": "Prow Armament Damaged", "extra_damage": 0, "crit_type": "prow_armament", "repairable": True},
    5:  {"name": "Graviton Harness Severed", "extra_damage": 0, "crit_type": "graviton_harness", "repairable": True},
    6:  {"name": "Bladevanes Scarred", "extra_damage": 0, "crit_type": "bladevanes", "repairable": True},
    7:  {"name": "Superstructure Damaged", "extra_damage": 0, "crit_type": "de_superstructure", "repairable": True},
    8:  {"name": "Thrusters Damaged", "extra_damage": 1, "crit_type": "thrusters_damaged", "repairable": True},
    9:  {"name": "Commanders Slain", "extra_damage": 0, "crit_type": "commanders_slain",
         "repairable": False, "ld_loss": 1, "commander_slain": True},
    10: {"name": "Shadowfield Generators Destroyed", "extra_damage": 0, "crit_type": "shadowfield_destroyed",
         "repairable": False, "remove_special_rule": "shadowfield"},
    11: {"name": "Hull Breach", "extra_damage": "D3", "crit_type": "hull_breach", "repairable": False},
    12: {"name": "Bulkhead Collapse", "extra_damage": "D6", "crit_type": "bulkhead_collapse", "repairable": False},
}


# Necron Critical Hits Table (Appendix 3, Xenos p.41); "ld_loss" is a Leadership
# penalty applied each time, never removed during the game (even when repaired)
NECRON_CRITICAL_HITS = {
    2:  {"name": "Port Power Relays Damaged", "extra_damage": 0, "crit_type": "port_relays", "repairable": True},
    3:  {"name": "Starboard Power Relays Damaged", "extra_damage": 0, "crit_type": "starboard_relays", "repairable": True},
    4:  {"name": "Main Capacitors Damaged", "extra_damage": 0, "crit_type": "main_capacitors", "repairable": True},
    5:  {"name": "Power Flow Disrupted", "extra_damage": 0, "crit_type": "power_flow", "repairable": True},
    6:  {"name": "Main Drive Damaged", "extra_damage": 0, "crit_type": "main_drive", "repairable": True, "ld_loss": 1},
    7:  {"name": "Impulse Power Disrupted", "extra_damage": 0, "crit_type": "impulse_power", "repairable": True, "ld_loss": 1},
    8:  {"name": "Inertialess Drive Damaged", "extra_damage": 0, "crit_type": "inertialess_drive", "repairable": True, "ld_loss": 1},
    9:  {"name": "Monument Damaged", "extra_damage": 0, "crit_type": "monument",
         "repairable": True, "ld_loss": 2, "commander_slain": True},
    10: {"name": "Command Core Damaged", "extra_damage": 0, "crit_type": "command_core", "repairable": True, "ld_loss": 3},
    11: {"name": "Power Surge", "extra_damage": "D3", "crit_type": "power_surge", "repairable": False, "ld_loss": 2},
    12: {"name": "Power Core Ruptured", "extra_damage": "D6", "crit_type": "power_core", "repairable": False, "ld_loss": 2},
}


# Space Station Critical Hits (Appendix 3, Rulebook p.62): high orbit
# defences with 3 or more starting hits
SPACE_STATION_CRITICAL_HITS = {
    2:  {"name": "Lances Damaged", "extra_damage": 0, "crit_type": "station_lances", "repairable": True},
    3:  {"name": "Lances Damaged", "extra_damage": 0, "crit_type": "station_lances", "repairable": True},
    4:  {"name": "Main Armament Damaged", "extra_damage": 0, "crit_type": "station_batteries", "repairable": True},
    5:  {"name": "Ordnance Bays Hit", "extra_damage": 0, "crit_type": "station_bays", "repairable": True},
    6:  {"name": "Reactors Damaged", "extra_damage": 1, "crit_type": "station_reactors", "repairable": True},
    7:  {"name": "Fire!", "extra_damage": 0, "crit_type": "fire", "repairable": True},
    8:  {"name": "Orbit Lost", "extra_damage": 1, "crit_type": "orbit_lost", "repairable": True},
    9:  {"name": "Orbit Lost", "extra_damage": 1, "crit_type": "orbit_lost", "repairable": True},
    10: {"name": "Shields Collapse", "extra_damage": 0, "crit_type": "shields_collapse", "repairable": False},
    11: {"name": "Hull Breach", "extra_damage": "D3", "crit_type": "hull_breach", "repairable": False},
    12: {"name": "Bulkhead Collapse", "extra_damage": "D6", "crit_type": "bulkhead_collapse", "repairable": False},
}


# Star Fort / Fortress-Monastery Critical Hits Table (Appendix 3, Imperium
# p.88 / p.147): rolled by each quadrant (src/star_forts.py); 11 and 12 also
# hit every other quadrant (`star_forts.crit_extras`), 12 rolls again
STATION_QUADRANT_CRITICAL_HITS = {
    2:  {"name": "Lances Damaged", "extra_damage": 0, "crit_type": "station_lances", "repairable": True},
    3:  {"name": "Lances Damaged", "extra_damage": 0, "crit_type": "station_lances", "repairable": True},
    4:  {"name": "Macrobatteries Damaged", "extra_damage": 0, "crit_type": "station_batteries_half",
         "repairable": True},
    5:  {"name": "Launch Bays Damaged", "extra_damage": 0, "crit_type": "station_bays", "repairable": True},
    6:  {"name": "Reactors Damaged", "extra_damage": 1, "crit_type": "station_reactors", "repairable": True},
    7:  {"name": "Fire!", "extra_damage": 0, "crit_type": "fire", "repairable": True},
    8:  {"name": "Hull Breach", "extra_damage": "D3", "crit_type": "quadrant_breach", "repairable": True},
    9:  {"name": "Command Tower Destroyed", "extra_damage": 0, "crit_type": "command_tower",
         "repairable": False, "ld_loss": 2},
    10: {"name": "Shields Collapse", "extra_damage": 0, "crit_type": "shields_collapse", "repairable": False},
    11: {"name": "Basilica Breached", "extra_damage": "D3", "crit_type": "basilica_breached",
         "repairable": False},
    12: {"name": "Reactor Struck", "extra_damage": "D6", "crit_type": "reactor_struck", "repairable": False},
}


# Tormentor Spire Critical Hits Table (Xenos p.12; 08_dark-eldar.md), used
# instead of the Dark Eldar table. The station's weapon results reuse the
# Space Station crit types (batteries, phantom lances, ordnance by weapon type);
# Solar Collector Scarred halves every weapon (models.armament_halved);
# Superstructure and Polarization Field Offline act at the start of its turns
# (dark_eldar.tormentor_turn_start)
TORMENTOR_CRITICAL_HITS = {
    2:  {"name": "Control Circuit Damaged", "extra_damage": 0, "crit_type": "control_circuit", "repairable": True,
         "ld_loss": 1},
    3:  {"name": "Weapon Batteries Damaged", "extra_damage": 0, "crit_type": "station_batteries", "repairable": True},
    4:  {"name": "Phantom Lances Damaged", "extra_damage": 0, "crit_type": "station_lances", "repairable": True},
    5:  {"name": "Ordnance Bays Damaged", "extra_damage": 0, "crit_type": "station_bays", "repairable": True},
    6:  {"name": "Solar Collector Scarred", "extra_damage": 0, "crit_type": "solar_collector", "repairable": True},
    7:  {"name": "Superstructure Damaged", "extra_damage": 1, "crit_type": "tormentor_superstructure", "repairable": True},
    8:  {"name": "Polarization Field Offline", "extra_damage": 0, "crit_type": "polarization_offline", "repairable": True},
    9:  {"name": "Bridge Smashed", "extra_damage": 1, "crit_type": "bridge_smashed",
         "repairable": False, "commander_slain": True, "ld_loss": 3,
         "ld_loss_unless_special_rule": "demiurg_commerce",
         "conditional_extra_damage": {"special_rule": "demiurg_commerce", "amount": 1}},
    10: {"name": "Shadowfield Generators Destroyed", "extra_damage": 0, "crit_type": "shadowfield_destroyed",
         "repairable": False, "remove_special_rule": "shadowfield"},
    11: {"name": "Hull Breach", "extra_damage": "D3", "crit_type": "hull_breach", "repairable": False},
    12: {"name": "Bulkhead Collapse", "extra_damage": "D6", "crit_type": "bulkhead_collapse", "repairable": False},
}


# Tyranid Critical Hits Table (Appendix 3, Xenos p.107). Deep Wound "functions
# exactly like a Fire critical hit"; Massive Haemorrhage's 2D6cm bio-plasma
# spray isn't built yet (its D6 damage is)
TYRANID_CRITICAL_HITS = {
    2:  {"name": "Spore Cysts Injured", "extra_damage": 0, "crit_type": "spores_injured", "repairable": True},
    3:  {"name": "Starboard Armament Wounded", "extra_damage": 0, "crit_type": "starboard_armament", "repairable": True},
    4:  {"name": "Port Armament Wounded", "extra_damage": 0, "crit_type": "port_armament", "repairable": True},
    5:  {"name": "Prow Armament Wounded", "extra_damage": 0, "crit_type": "prow_armament", "repairable": True},
    6:  {"name": "Thorax Armament Wounded", "extra_damage": 1, "crit_type": "thorax_armament", "repairable": True},
    7:  {"name": "Deep Wound!", "extra_damage": 0, "crit_type": "fire", "repairable": True},
    8:  {"name": "Discharge Vents Wounded", "extra_damage": 1, "crit_type": "discharge_vents", "repairable": True},
    9:  {"name": "Synapse Link Severed", "extra_damage": 0, "crit_type": "synapse_severed",
         "repairable": True, "commander_slain": True},
    10: {"name": "Spore Cysts Ruptured", "extra_damage": 0, "crit_type": "spores_ruptured", "repairable": False},
    11: {"name": "Severe Wound", "extra_damage": "D3", "crit_type": "severe_wound", "repairable": False},
    12: {"name": "Massive Haemorrhage", "extra_damage": "D6", "crit_type": "massive_haemorrhage", "repairable": False},
}


_CRIT_TABLE_RULES = (
    ("tormentor_crits", TORMENTOR_CRITICAL_HITS),
    ("station_quadrant_crits", STATION_QUADRANT_CRITICAL_HITS),
    ("space_station_crits", SPACE_STATION_CRITICAL_HITS),
    ("eldar_mms", ELDAR_CRITICAL_HITS),
    ("necron", NECRON_CRITICAL_HITS),
    ("dark_eldar", DARK_ELDAR_CRITICAL_HITS),
    ("tyranid", TYRANID_CRITICAL_HITS),
)


def crit_table_for(ship) -> dict:
    """The critical hits table a ship rolls on (Appendix 3 / 5)."""
    rules = getattr(ship, "special_rules", None) or []
    for tag, table in _CRIT_TABLE_RULES:
        if tag in rules:
            return table
    return CRITICAL_HITS


# Boarding Action Results Table
# diff: score difference between winner and loser
# winner_crit: minimum 1D6 roll for winner to suffer a crit (None = no crit check)
# loser_crit: minimum 1D6 roll for loser to suffer a crit (0 = auto-crit)
BOARDING_RESULTS = {
    1: {"winner_crit": 5, "loser_crit": 5},
    2: {"winner_crit": 5, "loser_crit": 4},
    3: {"winner_crit": 6, "loser_crit": 3},
    4: {"winner_crit": 6, "loser_crit": 2},
    5: {"winner_crit": None, "loser_crit": 0},  # None=no check, 0=auto
}


# Catastrophic Damage Table (2D6)
CATASTROPHIC_DAMAGE = {
    (2, 6):  "drifting_hulk",
    (7, 8):  "burning_hulk",
    (9, 11): "plasma_drive_overload",
    (12, 12): "warp_drive_implosion",
}


# Tyranid Catastrophic Damage Table (Xenos p.107, Appendix 3): a drifting
# carcass and death throes move and leave blast markers as hulks do (death
# throes re-roll on this table like a burning hulk, a 2-7 replacing it)
TYRANID_CATASTROPHIC_DAMAGE = {
    (2, 7):  "drifting_hulk",
    (8, 9):  "burning_hulk",
    (10, 11): "biological_eruption",
    (12, 12): "bioplasma_detonation",
}


def lookup_catastrophic(roll_2d6, ship=None):
    """Look up catastrophic damage result from a 2D6 roll (a Tyranid ship's
    on its own table)"""
    table = (TYRANID_CATASTROPHIC_DAMAGE
             if ship is not None and "tyranid" in (ship.special_rules or [])
             else CATASTROPHIC_DAMAGE)
    for (low, high), result in table.items():
        if low <= roll_2d6 <= high:
            return result
    return "drifting_hulk"


