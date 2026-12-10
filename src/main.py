"""BFG:XR Simulator - Main Entry Point"""
import sys
import os
import tkinter as tk
from tkinter import filedialog
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import Phenomenon
from src.game_state import GameState
from src.board_view import BoardView
from src.dice import DiceRoller
from src.turn_controller import TurnController
from src.fleet_loader import (load_fleet_file, fleet_to_ships, roll_starting_leadership,
                               get_available_fleets, get_fleet_info,
                               find_unofficial_ships)
from src.fleet_builder import FleetBuilderWindow





def _apply_rules(gs, setup):
    """Apply optional rule settings from setup dict to GameState."""
    for key in ("rule_fighting_sunward", "rule_solar_flares", "rule_radiation_bursts",
                 "rule_boarding", "rule_ramming", "rule_teleport", "rule_hit_and_run",
                 "rule_turret_suppression_remastered", "rule_subplots", "rule_tracking_marks",
                 "rule_shadowfield_teleport", "rule_shadowfield_ram_board",
                 "rule_shadowfield_nova", "rule_shadowfield_remastered", "rule_dying_race",
                 "allow_movement_pass",
                 "turn_limit", "ftl_available_turn", "scenario_mode",
                 "scenario_attacker", "attacker_by_rating", "artefact_submode",
                 "ai_player", "ai_difficulty", "ai_spectator", "ai_difficulty_p1",
                 "spectator_auto", "points_limit"):
        if key in setup:
            setattr(gs, key, setup[key])
    # Place artefact token at board centre for race mode
    if setup.get("scenario_mode") == "capture_artefact" and setup.get("artefact_submode") == "race":
        gs.artefact_token_pos = (gs.table_width / 2, gs.table_height / 2)


def _choose_gift(root, ship_dict) -> int:
    """Vault of Technology rolled a 6: the owner picks one of Gifts 1-5, with
    the "Auto (best)" button taking the AI's pick (Advanced Shields)."""
    from src.booklet_options import MECHANICUS_GIFTS
    from src.choice_dialog import choose
    opts = [(f"{n}. {name}", n) for n, name, _, _ in MECHANICUS_GIFTS[:5]]
    return choose(root, "Vault of Technology",
                  f"{ship_dict['name']} rolled a 6: choose a Gift", opts, 4) or 4


def _fleet_info(path):
    """get_fleet_info, or a blank one for no fleet (a scenario side whose
    forces arrive during the game)."""
    if not path:
        return {"fleet_name": "No fleet", "faction": "", "description": "", "total_points": "0"}
    return get_fleet_info(path)


def _resolve_scenario_fleets(setup: dict, seed: int) -> None:
    """The set-up's fleet choices made into files (src/scenario_forces.py):
    "random" built by the AI list builder at the side's points limit (seeded
    by the game's seed), "none" no fleet. Changes setup in place."""
    import random as _random
    from .scenario_forces import resolve_choices
    from .scenarios import SCENARIOS
    from .demo import random_fleet_file
    mode = setup.get("scenario_mode", "standard")
    att = None if setup.get("attacker_by_rating") else setup.get("scenario_attacker", 1)
    rng = _random.Random(seed)
    files = resolve_choices(mode if mode in SCENARIOS else "standard",
                            setup.get("points_limit", 1000), att,
                            {1: setup.get("p1_fleet"), 2: setup.get("p2_fleet")},
                            lambda pts: random_fleet_file(rng, pts))
    setup["p1_fleet"], setup["p2_fleet"] = files[1], files[2]


def _load_fleet_checked(path: str, player: int, root):
    """Load fleet and warn via messagebox if any ship classes are not in the catalog."""
    from tkinter import messagebox
    if not path:
        return []                       # no fleet (scenario_forces.FLEET_NONE)
    fleet_data = load_fleet_file(path)
    unofficial = find_unofficial_ships(fleet_data)
    if unofficial:
        messagebox.showwarning(
            "Unofficial Ships Detected",
            f"The following ship class(es) in player {player}'s fleet are not in "
            f"the official catalog or homebrew catalog:\n\n"
            + "\n".join(f"  • {sc}" for sc in unofficial)
            + "\n\nThey will be loaded with default stats.",
            parent=root,
        )
    return fleet_to_ships(fleet_data, player)


def main():
    # Launch setup dialog
    root = tk.Tk()
    from .tk_peek import install as _peek_install
    _peek_install()        # every pop-up window can be hidden and shown again
    root.withdraw()  # hide main window during setup

    setup = _show_setup_dialog(root)
    if setup is None:
        root.destroy()
        return
    # The game's seed (To do 17): every roll from here on comes from it and is
    # recorded (dice.DiceSource), so the game can be replayed
    import secrets
    from .dice import start_game_dice
    seed = setup.get("seed") or secrets.randbits(31)
    start_game_dice(seed)
    if not setup.get("teams") and setup.get("mode") in ("demo", "blank", "editor"):
        _resolve_scenario_fleets(setup, seed)
    from .recorder import start_recording
    start_recording()                            # and every player's decisions

    if setup["mode"] == "demo":
        p1_info = _fleet_info(setup["p1_fleet"])
        p2_info = _fleet_info(setup["p2_fleet"])
        gs = GameState(
            game_name="fleet_battle",
            table_width=setup.get("width", 120),
            table_height=setup.get("height", 120),
            player1_name=p1_info["fleet_name"],
            player2_name=p2_info["fleet_name"],
            player1_faction=p1_info["faction"],
            player2_faction=p2_info["faction"],
            player1_color="red",
            player2_color="blue",
            points_limit=int(p1_info["total_points"]) if p1_info["total_points"].isdigit() else 1000,
            dice_mode=setup.get("dice_mode", "mixed"),
            sunward_edge=setup.get("sunward", "north"),
        )
        _apply_rules(gs, setup)
        if setup.get("teams"):
            # team play (To do 22): every member's own fleet, on its side
            from .teams import load_team_fleets
            gs.teams = setup["teams"]
            for ship in load_team_fleets(gs, load_fleet_file):
                gs.add_ship(ship)
        else:
            for ship in _load_fleet_checked(setup["p1_fleet"], 1, root):
                gs.add_ship(ship)
            for ship in _load_fleet_checked(setup["p2_fleet"], 2, root):
                gs.add_ship(ship)

        if setup.get("terrain") == "random":
            from .map_maker import generate_random_map
            gs.battlezone = int(setup.get("battlezone", 4))     # Hidden Base (Tormentor)
            dice = DiceRoller(mode="auto")
            phenomena = generate_random_map(
                gs.table_width, gs.table_height,
                setup.get("battlezone", 4), dice)
            for p in phenomena:
                gs.add_phenomenon(Phenomenon.from_dict(p))
        elif setup.get("terrain") == "demo":
            gs.add_phenomenon(Phenomenon(
                id="asteroid1", phenomenon_type="asteroid_field",
                x=25, y=60, width=20, height=15))
            gs.add_phenomenon(Phenomenon(
                id="dust1", phenomenon_type="gas_dust_cloud",
                x=95, y=55, width=18, height=12))
            gs.add_phenomenon(Phenomenon(
                id="planet1", phenomenon_type="planet_medium",
                x=60, y=60, radius=5))
        # else: blank board

    elif setup["mode"] == "blank":
        p1_info = _fleet_info(setup["p1_fleet"])
        p2_info = _fleet_info(setup["p2_fleet"])
        gs = GameState(
            game_name="custom_game",
            table_width=setup.get("width", 120),
            table_height=setup.get("height", 120),
            player1_name=p1_info["fleet_name"],
            player2_name=p2_info["fleet_name"],
            player1_faction=p1_info["faction"],
            player2_faction=p2_info["faction"],
            player1_color="red",
            player2_color="blue",
            dice_mode=setup.get("dice_mode", "mixed"),
            sunward_edge=setup.get("sunward", "north"),
        )
        _apply_rules(gs, setup)
        for ship in _load_fleet_checked(setup["p1_fleet"], 1, root):
            gs.add_ship(ship)
        for ship in _load_fleet_checked(setup["p2_fleet"], 2, root):
            gs.add_ship(ship)

    elif setup["mode"] == "editor":
        # Launch map editor first
        editor_root = tk.Toplevel(root)
        from .map_editor import MapEditor
        editor = MapEditor(
            editor_root,
            table_width=setup.get("width", 120),
            table_height=setup.get("height", 120),
            sunward=setup.get("sunward", "north"))
        editor_root.mainloop()

        # Get map from editor
        map_phenomena = editor.get_phenomena()
        map_settings = editor.get_map_settings()
        editor_root.destroy()
        if editor.cancelled:
            root.destroy()
            return

        # Create game with editor map
        p1_info = _fleet_info(setup["p1_fleet"])
        p2_info = _fleet_info(setup["p2_fleet"])
        gs = GameState(
            game_name="custom_game",
            table_width=map_settings["table_width"],
            table_height=map_settings["table_height"],
            player1_name=p1_info["fleet_name"],
            player2_name=p2_info["fleet_name"],
            player1_faction=p1_info["faction"],
            player2_faction=p2_info["faction"],
            player1_color="red",
            player2_color="blue",
            points_limit=int(p1_info["total_points"]) if p1_info["total_points"].isdigit() else 1000,
            dice_mode=setup.get("dice_mode", "mixed"),
            sunward_edge=map_settings["sunward_edge"],
        )
        _apply_rules(gs, setup)
        for ship in _load_fleet_checked(setup["p1_fleet"], 1, root):
            gs.add_ship(ship)
        for ship in _load_fleet_checked(setup["p2_fleet"], 2, root):
            gs.add_ship(ship)
        for p in map_phenomena:
            gs.add_phenomenon(Phenomenon.from_dict(p))

    else:
        gs = GameState(
            game_name="custom_game",
            table_width=120, table_height=120,
            dice_mode="mixed",
        )
        p1_fleet = setup.get("p1_fleet")
        p2_fleet = setup.get("p2_fleet")
        if p1_fleet:
            for ship in _load_fleet_checked(p1_fleet, 1, root):
                gs.add_ship(ship)
        if p2_fleet:
            for ship in _load_fleet_checked(p2_fleet, 2, root):
                gs.add_ship(ship)

    # Create turn controller and dice
    gs.game_seed = seed
    from .dice import mode_for
    dice = DiceRoller(mode=mode_for(gs), root=root)
    from .chapter_tactics import apply_fleet_tactics
    for line in apply_fleet_tactics(gs):          # Space Marine Chapter tactics
        gs.add_log(line)
    for line in roll_starting_leadership(gs, dice, ai_dice=DiceRoller(mode="auto")):
        gs.add_log(line)
    from .fleet_loader import pre_battle_rolls
    # torpedo types, the Vault of Technology, Rath's Pride of Bakka
    for line in pre_battle_rolls(gs, dice, ai_dice=DiceRoller(mode="auto"),
                                 choose_gift=lambda s: _choose_gift(root, s)):
        gs.add_log(line)
    tc = TurnController(gs, dice)

    # Show main window
    root.deiconify()
    board = BoardView(root, gs)

    game_frame = tk.Frame(board.side_panel, bg="#1a1a2e")
    game_frame.pack(fill=tk.BOTH, expand=True)
    board.info_text.config(height=10)

    from .game_panel import GamePanel
    GamePanel(game_frame, tc, board, root)  # registers its own Tk callbacks

    # Favourite fleets (To do 27): quitting offers to save the fleets played
    root._bfg_fleet_files = {1: setup.get("p1_fleet"), 2: setup.get("p2_fleet")}
    root._bfg_fleet_names = {1: gs.player1_name, 2: gs.player2_name}

    def _on_close():
        from .favourites_ui import offer_favourites
        offer_favourites(root, root._bfg_fleet_files, root._bfg_fleet_names,
                         on_done=root.destroy)
    root.protocol("WM_DELETE_WINDOW", _on_close)

    root.mainloop()


def _show_setup_dialog(root) -> Optional[dict]:
    """Show game setup dialog. Returns config dict or None if cancelled."""
    result = [None]

    dialog = tk.Toplevel(root)
    dialog.title("BFG:XR - Game Setup")
    from .tk_scroll import scroll_body, fit_height
    dialog.geometry(f"560x{fit_height(dialog, 760)}")
    dialog.minsize(480, 360)
    dialog.protocol("WM_DELETE_WINDOW", lambda: (result.__setitem__(0, None), dialog.destroy()))

    tk.Label(dialog, text="BATTLEFLEET GOTHIC: XR",
             font=("Consolas", 14, "bold")).pack(pady=10)
    tk.Label(dialog, text="Game Setup",
             font=("Consolas", 10)).pack()

    body = scroll_body(dialog)

    # Board size
    size_frame = tk.Frame(body)
    size_frame.pack(pady=5, padx=20, fill=tk.X)
    tk.Label(size_frame, text="Board size (cm):", font=("Consolas", 9)).pack(side=tk.LEFT)
    width_var = tk.StringVar(value="120")
    height_var = tk.StringVar(value="120")
    tk.Entry(size_frame, textvariable=width_var, width=5, font=("Consolas", 10)).pack(side=tk.LEFT, padx=3)
    tk.Label(size_frame, text="x", font=("Consolas", 9)).pack(side=tk.LEFT)
    tk.Entry(size_frame, textvariable=height_var, width=5, font=("Consolas", 10)).pack(side=tk.LEFT, padx=3)

    # Sunward edge
    sun_frame = tk.Frame(body)
    sun_frame.pack(pady=3, padx=20, fill=tk.X)
    tk.Label(sun_frame, text="Sunward edge:", font=("Consolas", 9)).pack(side=tk.LEFT)
    sunward_var = tk.StringVar(value="north")
    for edge in ["north", "south", "east", "west"]:
        tk.Radiobutton(sun_frame, text=edge.capitalize(), variable=sunward_var,
                       value=edge, font=("Consolas", 8)).pack(side=tk.LEFT, padx=3)

    # Dice mode
    dice_frame = tk.Frame(body)
    dice_frame.pack(pady=3, padx=20, fill=tk.X)
    tk.Label(dice_frame, text="Dice mode:", font=("Consolas", 9)).pack(side=tk.LEFT)
    dice_var = tk.StringVar(value="mixed")
    for mode in [("Mixed", "mixed"), ("Auto", "auto"), ("Manual", "manual")]:
        tk.Radiobutton(dice_frame, text=mode[0], variable=dice_var,
                       value=mode[1], font=("Consolas", 8)).pack(side=tk.LEFT, padx=3)

    # Terrain
    terrain_frame = tk.Frame(body)
    terrain_frame.pack(pady=5, padx=20, fill=tk.X)
    tk.Label(terrain_frame, text="Terrain:", font=("Consolas", 9, "bold")).pack(anchor=tk.W)
    terrain_var = tk.StringVar(value="demo")
    for label, val in [("Demo terrain (asteroid, dust, planet)", "demo"),
                       ("Random generation", "random"),
                       ("Blank board", "blank")]:
        tk.Radiobutton(terrain_frame, text=label, variable=terrain_var,
                       value=val, font=("Consolas", 8)).pack(anchor=tk.W)

    # Battlezone (for random)
    bz_frame = tk.Frame(body)
    bz_frame.pack(pady=3, padx=20, fill=tk.X)
    tk.Label(bz_frame, text="Battlezone (for random):", font=("Consolas", 9)).pack(side=tk.LEFT)
    bz_var = tk.StringVar(value="4")
    for i, name in [(1, "Flare"), (2, "Mercurial"), (3, "Inner"),
                    (4, "Primary"), (5, "Outer"), (6, "Deep Space")]:
        tk.Radiobutton(bz_frame, text=name, variable=bz_var,
                       value=str(i), font=("Consolas", 7)).pack(side=tk.LEFT)

    # Fleet selection
    fleets_frame = tk.Frame(body)
    fleets_frame.pack(pady=5, padx=20, fill=tk.X)
    tk.Label(fleets_frame, text="Fleet Lists:", font=("Consolas", 9, "bold")).pack(anchor=tk.W)

    # Favourites first, with a star (To do 27)
    from .favourites import favourite_fleets
    favs = favourite_fleets()
    available_fleets = favs + get_available_fleets("data/fleets")
    fleet_labels = {p: ("\u2605 " if p in favs else "") + get_fleet_info(p)["fleet_name"]
                    for p in available_fleets}
    # Scenario fleets (src/scenario_forces.py): a random fleet built at the
    # side's points limit, or no fleet (a side whose forces arrive in game)
    from .scenario_forces import FLEET_RANDOM, FLEET_NONE
    saved_fleets = list(available_fleets)
    available_fleets = available_fleets + [FLEET_RANDOM, FLEET_NONE]
    fleet_labels[FLEET_RANDOM] = "Random (AI list builder, the side's points limit)"
    fleet_labels[FLEET_NONE] = "No fleet (forces arrive during the game)"

    # The demo: the owner's 1000pt Gothic Sector fleet against his Tau Merchant
    # fleet (the old 800pt demo fleets are gone)
    def _default(name, fallback):
        return next((p for p in available_fleets if os.path.basename(p) == name), fallback)
    _imp_default = _default("owner_gothic_1000.json", saved_fleets[0] if saved_fleets else "")
    _tau_default = _default("owner_tau_merchant_1000.json",
                            saved_fleets[-1] if saved_fleets else "")

    p1_fleet_var = tk.StringVar(value=_imp_default)
    p2_fleet_var = tk.StringVar(value=_tau_default)

    fleet_menus = []                 # (OptionMenu, its variable, player)

    def _make_fleet_row(parent, label_text, fleet_var, player=1):
        row = tk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        tk.Label(row, text=label_text, font=("Consolas", 9), width=10, anchor=tk.W).pack(side=tk.LEFT)
        if available_fleets:
            opt = tk.OptionMenu(row, fleet_var, *available_fleets,
                                command=lambda _: None)
            opt.config(font=("Consolas", 8), width=28)
            opt["menu"].config(font=("Consolas", 8))
            # Update OptionMenu display to show fleet_name not path
            for i, path in enumerate(available_fleets):
                opt["menu"].entryconfig(i, label=fleet_labels.get(path, os.path.basename(path)))
            opt.pack(side=tk.LEFT, padx=3)
            fleet_menus.append((opt, fleet_var, player))
        else:
            tk.Label(row, text="No fleet files found in data/fleets/",
                     font=("Consolas", 8), fg="#cc4444").pack(side=tk.LEFT)

        def _browse(fv=fleet_var):
            path = filedialog.askopenfilename(
                parent=dialog, title="Select Fleet File",
                initialdir="data/fleets",
                filetypes=[("Fleet JSON", "*.json"), ("All Files", "*")])
            if path:
                fv.set(path)
        tk.Button(row, text="Browse...", font=("Consolas", 8),
                  command=_browse).pack(side=tk.LEFT, padx=3)

        def _open_builder(fv=fleet_var, edit=False):
            def on_save(_data, saved_path):
                if saved_path not in available_fleets:      # a new fleet joins the menus
                    saved_fleets.append(saved_path)
                    available_fleets.insert(len(saved_fleets) - 1, saved_path)
                    fleet_labels[saved_path] = get_fleet_info(saved_path)["fleet_name"]
                    _fleet_cache.pop(saved_path, None)
                    _refresh_fleet_menus()
                fv.set(saved_path)
            path = fv.get()
            load = path if edit and path and os.path.exists(path) else None
            FleetBuilderWindow.open(dialog, on_save=on_save, load_path=load)
        tk.Button(row, text="Build...", font=("Consolas", 8),
                  command=_open_builder).pack(side=tk.LEFT, padx=3)
        # owner (To do 36): open the chosen fleet to edit it, save it or save it as new
        tk.Button(row, text="Edit...", font=("Consolas", 8),
                  command=lambda: _open_builder(edit=True)).pack(side=tk.LEFT, padx=3)

    _make_fleet_row(fleets_frame, "Player 1:", p1_fleet_var, 1)
    _make_fleet_row(fleets_frame, "Player 2:", p2_fleet_var, 2)

    # Fleet selector filters (To do 36): fleets with scenario units (minefields,
    # defence stations, transports) hidden by default; only the fleets valid
    # for the chosen scenario on request (each player's side)
    _fleet_cache = {}

    def _fleet_data(path):
        if path not in _fleet_cache:
            try:
                _fleet_cache[path] = load_fleet_file(path)
            except Exception:
                _fleet_cache[path] = None
        return _fleet_cache[path]

    show_units_var = tk.BooleanVar(value=False)
    valid_only_var = tk.BooleanVar(value=False)
    filt_row = tk.Frame(fleets_frame)
    filt_row.pack(anchor=tk.W)

    def _fleet_choices(player):
        from .scenario_fleets import has_scenario_units, fleet_errors
        from .scenarios import SCENARIOS
        out = []
        mode = _scenario_now[0]() if _scenario_now else "standard"
        side = _side_now[0](player) if _side_now else None
        for path in saved_fleets:
            data = _fleet_data(path)
            if data is None:
                continue
            if not show_units_var.get() and has_scenario_units(data):
                continue
            if valid_only_var.get():
                m = mode if mode in SCENARIOS else "confrontation"
                sides = [side] if side else ["attacker", "defender"]
                if all(fleet_errors(data, m, sd, _agreed_now[0]()) for sd in sides):
                    continue
            out.append(path)
        return out + [FLEET_RANDOM, FLEET_NONE]

    def _refresh_fleet_menus(*_a):
        for opt, var, player in fleet_menus:
            menu = opt["menu"]
            menu.delete(0, "end")
            for path in _fleet_choices(player):
                menu.add_command(label=fleet_labels.get(path, os.path.basename(path)),
                                 command=lambda v=var, p=path: v.set(p))

    _scenario_now, _side_now, _agreed_now = [], [], [lambda: 1000]
    tk.Checkbutton(filt_row, text="Show fleets with scenario units", variable=show_units_var,
                   font=("Consolas", 8), command=_refresh_fleet_menus).pack(side=tk.LEFT)
    tk.Checkbutton(filt_row, text="Only fleets valid for the chosen scenario",
                   variable=valid_only_var, font=("Consolas", 8),
                   command=_refresh_fleet_menus).pack(side=tk.LEFT, padx=6)
    tk.Label(fleets_frame,
             text="Fleet files live in data/fleets/ — copy or create JSON files there to add fleets.",
             font=("Consolas", 7), fg="#888888", wraplength=480, justify=tk.LEFT).pack(anchor=tk.W)

    # Optional rules
    rules_frame = tk.Frame(body)
    rules_frame.pack(pady=5, padx=20, fill=tk.X)
    tk.Label(rules_frame, text="Optional Rules:", font=("Consolas", 9, "bold")).pack(anchor=tk.W)

    rule_vars = {}
    rules_list = [
        ("fighting_sunward", "Fighting Sunward (double range shifts)", False),
        ("solar_flares", "Solar Flares", False),
        ("radiation_bursts", "Radiation Bursts", False),
        ("boarding", "Boarding Actions", False),
        ("ramming", "Ramming", False),
        ("teleport", "Teleport Attacks (not Tau)", False),
        ("hit_and_run", "Hit and Run Raids", False),
        ("turret_suppression_remastered",
         "Turret Suppression: Remastered mode (default: XR — fighters give 3 fixed attacks)", False),
        ("subplots", "Sub-plots (booklet p.80: each player rolls one)", False),
        ("dying_race", "Eldar Dying Race (MMS optional, with your opponent's agreement: "
         "+2 hits, disabled at 2 hits)", False),
        ("tracking_marks", "Dark Eldar shadowfield tracking marks (XR rule, off by owner "
         "ruling: shadowfields always save on 2+)", False),
        ("shadowfield_teleport", "Dark Eldar shadowfields save against teleport attacks "
         "(Remastered; off: XR, no protection)", True),
        ("shadowfield_ram_board", "Dark Eldar shadowfields: one save against a ram or boarding "
         "attempt, replacing XR's +2D6 ram Leadership dice (Remastered; off: XR)", True),
        ("shadowfield_nova", "Dark Eldar shadowfields save against each nova cannon hit, "
         "replacing XR's +1D6cm scatter (owner ruling; off: XR)", True),
        ("shadowfield_remastered", "Dark Eldar shadowfields, Remastered: a blast marker in "
         "contact for each save; saves against every strength-based weapon and hit-and-run "
         "attack (off: XR)", True),
    ]
    # Owner request: one switch for all the advanced rules (not the Remastered
    # suppression mode, which is a choice of version rather than a rule)
    advanced_keys = ("fighting_sunward", "solar_flares", "radiation_bursts", "boarding",
                     "ramming", "teleport", "hit_and_run", "subplots")
    all_var = tk.BooleanVar(value=False)

    def _set_all():
        for k in advanced_keys:
            rule_vars[k].set(all_var.get())

    def _sync_all(*_a):
        all_var.set(all(rule_vars[k].get() for k in advanced_keys))
    tk.Checkbutton(rules_frame, text="All advanced rules on / off", variable=all_var,
                   command=_set_all, font=("Consolas", 8, "bold")).pack(anchor=tk.W)
    for key, label, default in rules_list:
        var = tk.BooleanVar(value=default)
        rule_vars[key] = var
        tk.Checkbutton(rules_frame, text=label, variable=var, command=_sync_all,
                       font=("Consolas", 8)).pack(anchor=tk.W, padx=(12, 0))

    # Movement enforcement setting
    movement_frame = tk.Frame(body)
    movement_frame.pack(pady=5, padx=20, fill=tk.X)
    tk.Label(movement_frame, text="Movement Enforcement:",
             font=("Consolas", 9, "bold")).pack(anchor=tk.W)
    allow_pass_var = tk.BooleanVar(value=False)
    tk.Checkbutton(movement_frame,
                   text="Allow movement pass (players may skip moving ships without penalty)",
                   variable=allow_pass_var,
                   font=("Consolas", 8)).pack(anchor=tk.W)
    tk.Label(movement_frame,
             text="Default OFF: ending the movement phase with unmoved ships is blocked.",
             font=("Consolas", 7), fg="#888888").pack(anchor=tk.W)

    # Turn limit and FTL charge
    turn_frame = tk.Frame(body)
    turn_frame.pack(pady=4, padx=20, fill=tk.X)
    tk.Label(turn_frame, text="Game Options:", font=("Consolas", 9, "bold")).pack(anchor=tk.W)

    tl_row = tk.Frame(turn_frame)
    tl_row.pack(anchor=tk.W)
    tk.Label(tl_row, text="Turn Limit:", font=("Consolas", 8)).pack(side=tk.LEFT)
    turn_limit_var = tk.StringVar(value="5")
    tk.Entry(tl_row, textvariable=turn_limit_var, width=4,
             font=("Consolas", 9)).pack(side=tk.LEFT, padx=3)
    tk.Label(tl_row, text="(blank = unlimited, default 5)",
             font=("Consolas", 7), fg="#888888").pack(side=tk.LEFT)

    ftl_row = tk.Frame(turn_frame)
    ftl_row.pack(anchor=tk.W)
    tk.Label(ftl_row, text="FTL Charge Turn:", font=("Consolas", 8)).pack(side=tk.LEFT)
    ftl_turn_var = tk.StringVar(value="")
    tk.Entry(ftl_row, textvariable=ftl_turn_var, width=4,
             font=("Consolas", 9)).pack(side=tk.LEFT, padx=3)
    tk.Label(ftl_row, text="(blank = FTL always available)",
             font=("Consolas", 7), fg="#888888").pack(side=tk.LEFT)

    # Scenario mode
    scen_frame = tk.LabelFrame(body, text="Scenario Mode", font=("Consolas", 9, "bold"),
                                padx=8, pady=4)
    scen_frame.pack(fill=tk.X, padx=20, pady=4)
    scenario_var = tk.StringVar(value="standard")

    scenario_options = [
        ("standard",          "Standard (all ships / turn limit)"),
        ("kill_admiral",      "Kill the Admiral (destroy enemy flagship)"),
        ("destroy_ship",      "Destroy / Protect a Ship"),
        ("capture_artefact",  "Capture the Artefact"),
        ("cruiser_clash",     "Cruiser Clash (booklet p.84: 8 turns, damage points)"),
        ("chance_encounter",  "Chance Encounter (booklet p.88: stop the flagship, 6 turns)"),
        ("the_bait",          "The Bait (booklet p.86: lure the pursuers into reinforcements)"),
        ("parols_bait",       "Parol's Bait (campaign p.87: The Bait variant, Orks pursue)"),
        ("raiders",           "The Raiders (booklet p.91: raid a larger fleet, 8 turns)"),
        ("blockade_run",      "Blockade Run (booklet p.92: break through, 6 turns)"),
        ("daemon_blockade",   "Daemon Blockade (campaign p.93: Blockade Run with daemon mines)"),
        ("rearguard",         "Rearguard Attack (booklet p.97: reinforcements, 8 turns)"),
        ("alien_intervention", "Alien Intervention (booklet p.103: allies arrive, 8 turns)"),
        ("surprise_attack",   "Surprise Attack (booklet p.104: defenders on standby)"),
        ("navigate_storm",    "Navigate the Storm (booklet p.98: warp rifts, exit point)"),
        ("destroy_docks",     "Destroy the Docks (booklet p.99: orbital raid, 8 turns)"),
        ("convoy_narrative",  "Convoy (booklet p.94: contact markers, deadfall torpedoes)"),
        ("gauntlet",          "The Gauntlet (campaign p.96: Convoy variant, Ork escorts move on)"),
        ("gauntlet_running",  "The Gauntlet: Running Battle (p.96, optional: the table scrolls)"),
        ("exterminatus",      "Exterminatus! (booklet p.101: low orbit, destroy the planet)"),
        ("planetary_assault", "Planetary Assault (booklet p.105: low orbit, assault points)"),
        ("craftworld_assault", "Craftworld Assault (campaign p.113: Eldar craftworld, assault points)"),
        ("pelucidar",         "The Defence of Pelucidar (campaign p.111: Orks arrive, +2000 VP)"),
        ("macharia",          "Macharia's End (campaign p.112: stop the Planet Killer)"),
        ("escalating_engagement", "Escalating Engagement (booklet p.107: contact markers)"),
        ("fleet_engagement",  "Fleet Engagement (booklet p.108: formations, set-ups A-D)"),
        ("confrontation",     "Confrontation (booklet p.117: attacker first, VP)"),
        ("line_breaker",      "Line Breaker (booklet p.118: defence platforms)"),
        ("ambush",            "Ambush (booklet p.119: defender caught unawares)"),
        ("convoy_matched",    "Convoy (booklet p.120: escort the convoy off the far edge)"),
        ("space_assault",     "Space Assault (booklet p.121: space station)"),
        ("rescue",            "Rescue (booklet p.122: defending flagship at the centre)"),
        ("warp_storm",        "Warp Storm (booklet p.123: corner divisions)"),
        ("planet_strike",     "Planet Strike (booklet p.124: bombard the planet)"),
        ("domination",        "Domination (booklet p.125: objectives, 10 points)"),
    ]
    for val, lbl in scenario_options:
        tk.Radiobutton(scen_frame, text=lbl, variable=scenario_var, value=val,
                       font=("Consolas", 8)).pack(anchor=tk.W)

    tk.Label(scen_frame,
             text="For Destroy/Protect and Capture modes, set objective ship ID in-game\n"
                  "via the settings panel after starting.",
             font=("Consolas", 7), fg="#888888", justify=tk.LEFT).pack(anchor=tk.W)

    # Capture artefact sub-options
    artefact_frame = tk.Frame(scen_frame)
    artefact_frame.pack(anchor=tk.W, padx=10)
    artefact_submode_var = tk.StringVar(value="race")
    tk.Label(artefact_frame, text="Sub-mode:", font=("Consolas", 7)).pack(side=tk.LEFT)
    tk.Radiobutton(artefact_frame, text="Race (neutral token)",
                   variable=artefact_submode_var, value="race",
                   font=("Consolas", 7)).pack(side=tk.LEFT)
    tk.Radiobutton(artefact_frame, text="Carrier Escape",
                   variable=artefact_submode_var, value="carrier_escape",
                   font=("Consolas", 7)).pack(side=tk.LEFT)

    scenario_attacker_var = tk.StringVar(value="1")
    att_row = tk.Frame(scen_frame)
    att_row.pack(anchor=tk.W, padx=10)
    tk.Label(att_row, text="Attacker:", font=("Consolas", 7)).pack(side=tk.LEFT)
    tk.Radiobutton(att_row, text="Player 1", variable=scenario_attacker_var,
                   value="1", font=("Consolas", 7)).pack(side=tk.LEFT)
    tk.Radiobutton(att_row, text="Player 2", variable=scenario_attacker_var,
                   value="2", font=("Consolas", 7)).pack(side=tk.LEFT)
    tk.Radiobutton(att_row, text="Attack ratings (roll)", variable=scenario_attacker_var,
                   value="rating", font=("Consolas", 7)).pack(side=tk.LEFT)
    # The agreed points limit and each side's limit (scenario_forces)
    pts_row = tk.Frame(scen_frame)
    pts_row.pack(anchor=tk.W, padx=10)
    tk.Label(pts_row, text="Points limit (agreed):", font=("Consolas", 7)).pack(side=tk.LEFT)
    points_var = tk.StringVar(value="1000")
    tk.Entry(pts_row, textvariable=points_var, width=6,
             font=("Consolas", 8)).pack(side=tk.LEFT, padx=4)
    sides_label = tk.Label(scen_frame, text="", font=("Consolas", 7), fg="#446688",
                           justify=tk.LEFT, wraplength=470)
    sides_label.pack(anchor=tk.W, padx=10)

    def _agreed() -> int:
        v = points_var.get().strip()
        return int(v) if v.isdigit() and int(v) > 0 else 1000

    def _show_sides(*_a):
        from .scenario_forces import describe
        from .scenarios import SCENARIOS
        mode = scenario_var.get()
        sides_label.config(text=describe(mode, _agreed()) if mode in SCENARIOS else "")
    scenario_var.trace_add("write", _show_sides)
    points_var.trace_add("write", _show_sides)
    _show_sides()
    # the fleet selector's "valid for the chosen scenario" filter reads these
    _scenario_now.append(lambda: scenario_var.get())
    _side_now.append(lambda p: None if scenario_attacker_var.get() == "rating" else (
        "attacker" if int(scenario_attacker_var.get()) == p else "defender"))
    _agreed_now[0] = _agreed
    for v in (scenario_var, points_var, scenario_attacker_var):
        v.trace_add("write", lambda *_a: valid_only_var.get() and _refresh_fleet_menus())
    _refresh_fleet_menus()

    # AI opponent
    ai_frame = tk.LabelFrame(body, text="AI Opponent", font=("Consolas", 9, "bold"),
                              padx=8, pady=4)
    ai_frame.pack(fill=tk.X, padx=20, pady=4)
    # One choice (owner: "AI opponent" and "Spectator" could both be ticked)
    ai_mode_var = tk.StringVar(value="none")
    for lbl, val in (("No AI (players take turns at this screen)", "none"),
                     ("AI opponent (controls Player 2)", "opponent"),
                     ("Spectator mode (AI controls both players)", "spectator")):
        tk.Radiobutton(ai_frame, text=lbl, variable=ai_mode_var, value=val,
                       font=("Consolas", 8)).pack(anchor=tk.W)
    diff_levels = [("Very easy", "very_easy"), ("Easy", "easy"), ("Normal", "normal"), ("Hard", "hard"),
                   ("Expert", "expert"), ("Master", "master")]
    diff_row = tk.Frame(ai_frame)
    diff_row.pack(anchor=tk.W, padx=10)
    tk.Label(diff_row, text="Player 2 AI:", font=("Consolas", 8)).pack(side=tk.LEFT)
    ai_diff_var = tk.StringVar(value="normal")
    for lbl, val in diff_levels:
        tk.Radiobutton(diff_row, text=lbl, variable=ai_diff_var, value=val,
                       font=("Consolas", 8)).pack(side=tk.LEFT, padx=4)
    # Spectator mode: Player 1's AI may play at another difficulty (owner:
    # useful for testing the AI)
    diff1_row = tk.Frame(ai_frame)
    diff1_row.pack(anchor=tk.W, padx=10)
    tk.Label(diff1_row, text="Player 1 AI:", font=("Consolas", 8)).pack(side=tk.LEFT)
    ai_diff1_var = tk.StringVar(value="normal")
    diff1_buttons = [tk.Radiobutton(diff1_row, text=lbl, variable=ai_diff1_var, value=val,
                                    font=("Consolas", 8)) for lbl, val in diff_levels]
    for b in diff1_buttons:
        b.pack(side=tk.LEFT, padx=4)

    spectator_auto_var = tk.BooleanVar(value=True)
    spectator_auto_cb = tk.Checkbutton(
        ai_frame, text="Spectator: auto-roll every dice pop-up and answer every prompt",
        variable=spectator_auto_var, font=("Consolas", 8))
    spectator_auto_cb.pack(anchor=tk.W, padx=10)

    def _ai_mode_changed(*_a):
        state = tk.NORMAL if ai_mode_var.get() == "spectator" else tk.DISABLED
        for b in diff1_buttons + [spectator_auto_cb]:
            b.config(state=state)
    ai_mode_var.trace_add("write", _ai_mode_changed)
    _ai_mode_changed()
    tk.Label(ai_frame,
             text="Very easy: simpler choices (random targets...)  Easy: best expected VP, no lookahead  "
                  "Normal: looks 1 turn ahead  "
                  "Hard: 3 turns  Expert: 5 turns  Master: 10 turns or to the game's end "
                  "(slower each step)",
             font=("Consolas", 7), fg="#888888", justify=tk.LEFT,
             wraplength=440).pack(anchor=tk.W)

    def _get_rules():
        rules = {f"rule_{k}": v.get() for k, v in rule_vars.items()}
        rules["allow_movement_pass"] = allow_pass_var.get()
        tl = turn_limit_var.get().strip()
        rules["turn_limit"] = int(tl) if tl.isdigit() else None
        ftl = ftl_turn_var.get().strip()
        rules["ftl_available_turn"] = int(ftl) if ftl.isdigit() else None
        rules["scenario_mode"] = scenario_var.get()
        att = scenario_attacker_var.get()
        rules["attacker_by_rating"] = att == "rating"
        rules["scenario_attacker"] = 1 if att == "rating" else int(att)
        rules["artefact_submode"] = artefact_submode_var.get()
        rules["points_limit"] = _agreed()
        # In carrier_escape mode, enforce FTL charge of at least 3 if not set
        if (rules["scenario_mode"] == "capture_artefact"
                and rules["artefact_submode"] == "carrier_escape"
                and rules["ftl_available_turn"] is None):
            rules["ftl_available_turn"] = 3
        spectator = ai_mode_var.get() == "spectator"
        rules["ai_spectator"] = spectator
        rules["ai_player"] = 2 if ai_mode_var.get() != "none" else None
        rules["ai_difficulty"] = ai_diff_var.get()
        rules["ai_difficulty_p1"] = ai_diff1_var.get() if spectator else None
        rules["spectator_auto"] = spectator_auto_var.get()
        return rules

    def _get_fleets():
        return {"p1_fleet": p1_fleet_var.get(), "p2_fleet": p2_fleet_var.get()}

    def _rules_ok() -> bool:
        """Owner request: a fleet relying on an optional rule that is switched
        off (assault boats / Impalers without hit-and-run, portals or a Soopa
        Tellyporta without teleports, boarding upgrades without boarding) is
        flagged before the game starts: switch the rules on, start anyway, or go
        back (src/fleet_rule_check.py)."""
        from .fleet_rule_check import fleet_rule_warnings, warning_text
        from .fleet_loader import load_fleet_file, fleet_to_ships
        enabled = {k: v.get() for k, v in rule_vars.items()}
        found = {}
        from .scenario_forces import choice_errors
        att = scenario_attacker_var.get()
        errs = choice_errors(scenario_var.get(), _agreed(), None if att == "rating" else int(att),
                             {1: p1_fleet_var.get(), 2: p2_fleet_var.get()})
        if errs:
            from tkinter import messagebox
            messagebox.showerror("Fleets", "\n".join(errs), parent=dialog)
            return False
        for p, var in ((1, p1_fleet_var), (2, p2_fleet_var)):
            if var.get() in (FLEET_RANDOM, FLEET_NONE):
                continue
            try:
                ships = fleet_to_ships(load_fleet_file(var.get()), p)
            except Exception:
                continue                  # an unreadable fleet is reported later
            w = fleet_rule_warnings(ships, enabled)
            if w:
                found[p] = w
        if not found:
            return True
        from tkinter import messagebox
        answer = messagebox.askyesnocancel(
            "Fleet uses optional rules that are off",
            warning_text(found) + "\n\nAre you sure you want to start with these rules "
            "off? Those weapons and upgrades will do nothing.\n\n"
            "Yes: turn those rules on and start\nNo: start anyway, rules off\n"
            "Cancel: go back to the set-up", parent=dialog)
        if answer is None:
            return False
        if answer:
            for warns in found.values():
                for key in warns:
                    if key in rule_vars:
                        rule_vars[key].set(True)
            _sync_all()
        return True

    # Buttons
    def start_demo():
        if not _rules_ok():
            return
        result[0] = {
            "mode": "demo",
            "width": float(width_var.get()),
            "height": float(height_var.get()),
            "sunward": sunward_var.get(),
            "dice_mode": dice_var.get(),
            "terrain": terrain_var.get(),
            "battlezone": int(bz_var.get()),
            **_get_rules(),
            **_get_fleets(),
        }
        dialog.destroy()

    def start_blank():
        if not _rules_ok():
            return
        result[0] = {
            "mode": "blank",
            "width": float(width_var.get()),
            "height": float(height_var.get()),
            "sunward": sunward_var.get(),
            "dice_mode": dice_var.get(),
            **_get_rules(),
            **_get_fleets(),
        }
        dialog.destroy()

    def start_editor():
        result[0] = {
            "mode": "editor",
            "width": float(width_var.get()),
            "height": float(height_var.get()),
            "sunward": sunward_var.get(),
            "dice_mode": dice_var.get(),
            **_get_rules(),
            **_get_fleets(),
        }
        dialog.destroy()

    def start_quick_demo():
        """To do 26: the quick demo, a Cruiser Clash on random terrain with
        the fleets (saved or random) and the mode chosen here (src/demo.py);
        the board, dice and advanced rules come from the set-up above."""
        from .demo import demo_setup, RANDOM
        dlg = tk.Toplevel(dialog)
        dlg.title("Quick Demo")
        dlg.transient(dialog)
        tk.Label(dlg, text="Cruiser Clash on random terrain", font=("Consolas", 10, "bold")
                 ).pack(padx=10, pady=6)
        choices = [RANDOM] + saved_fleets
        names = {RANDOM: "Random fleet (AI list builder, 1000pts)",
                 **{p: fleet_labels.get(p, os.path.basename(p)) for p in available_fleets}}
        picks = []
        for label, default in (("Your fleet (Player 1):", p1_fleet_var.get()),
                               ("Opponent (Player 2):", p2_fleet_var.get())):
            row = tk.Frame(dlg)
            row.pack(fill=tk.X, padx=10, pady=2)
            tk.Label(row, text=label, font=("Consolas", 9), width=22, anchor=tk.W).pack(side=tk.LEFT)
            var = tk.StringVar(value=default if default in choices else RANDOM)
            opt = tk.OptionMenu(row, var, *choices)
            opt.config(font=("Consolas", 8), width=34)
            for i, c in enumerate(choices):
                opt["menu"].entryconfig(i, label=names[c])
            opt.pack(side=tk.LEFT)
            picks.append(var)
        mode_var = tk.StringVar(value="vs_ai")
        for lbl, val in (("Player vs AI", "vs_ai"), ("Player vs Player", "hot_seat"),
                         ("AI vs AI", "spectator")):
            tk.Radiobutton(dlg, text=lbl, variable=mode_var, value=val,
                           font=("Consolas", 9)).pack(anchor=tk.W, padx=14)
        diff_var = tk.StringVar(value=ai_diff_var.get())
        drow = tk.Frame(dlg)
        drow.pack(anchor=tk.W, padx=14, pady=2)
        tk.Label(drow, text="AI:", font=("Consolas", 8)).pack(side=tk.LEFT)
        for lbl, val in diff_levels:
            tk.Radiobutton(drow, text=lbl, variable=diff_var, value=val,
                           font=("Consolas", 8)).pack(side=tk.LEFT)

        def go():
            base = {"width": float(width_var.get()), "height": float(height_var.get()),
                    "sunward": sunward_var.get(), "dice_mode": dice_var.get(),
                    **{k: v for k, v in _get_rules().items()
                       if not k.startswith("ai_") and k not in ("scenario_mode",)}}
            setup = demo_setup(picks[0].get(), picks[1].get(), mode_var.get(),
                               diff_var.get(), base=base)
            p1_fleet_var.set(setup["p1_fleet"])
            p2_fleet_var.set(setup["p2_fleet"])
            if not _rules_ok():
                return
            setup.update({k: v for k, v in _get_rules().items() if k.startswith("rule_")})
            result[0] = setup
            dlg.destroy()
            dialog.destroy()
        brow = tk.Frame(dlg)
        brow.pack(pady=8)
        tk.Button(brow, text="Start", command=go, bg="#336633", fg="white",
                  font=("Consolas", 10, "bold")).pack(side=tk.LEFT, padx=4)
        tk.Button(brow, text="Cancel", command=dlg.destroy,
                  font=("Consolas", 9)).pack(side=tk.LEFT, padx=4)

    def start_team():
        """Team play (To do 22): several players a side, each with their own
        fleet, AI or human (src/team_setup_ui.py); the board, dice and rules
        come from the set-up above."""
        from .team_setup_ui import ask_teams
        teams = ask_teams(dialog, saved_fleets, choices=_fleet_choices)   # the filters
        if not teams:
            return
        result[0] = {
            "mode": "demo",
            "width": float(width_var.get()),
            "height": float(height_var.get()),
            "sunward": sunward_var.get(),
            "dice_mode": dice_var.get(),
            "terrain": terrain_var.get(),
            "battlezone": int(bz_var.get()),
            **_get_rules(),
            "ai_player": None, "ai_spectator": False,
            "p1_fleet": teams["1"]["seats"][0]["fleet"],
            "p2_fleet": teams["2"]["seats"][0]["fleet"],
            "teams": teams,
        }
        dialog.destroy()

    btn_frame = tk.Frame(dialog)
    btn_frame.pack(pady=15)
    tk.Button(btn_frame, text="Team Game...",
              command=start_team,
              font=("Consolas", 10)).pack(pady=3, fill=tk.X)
    tk.Button(btn_frame, text="Quick Demo...",
              command=start_quick_demo,
              bg="#334466", fg="white",
              font=("Consolas", 10, "bold")).pack(pady=3, fill=tk.X)
    tk.Button(btn_frame, text="Start Game",
              command=start_demo,
              bg="#336633", fg="white",
              font=("Consolas", 10, "bold")).pack(pady=3, fill=tk.X)
    tk.Button(btn_frame, text="Open Map Editor",
              command=start_editor,
              bg="#335533", fg="white",
              font=("Consolas", 9)).pack(pady=3, fill=tk.X)
    tk.Button(btn_frame, text="Start Game, No Terrain",
              command=start_blank,
              font=("Consolas", 9)).pack(pady=3, fill=tk.X)
    tk.Button(btn_frame, text="Cancel",
              command=lambda: (result.__setitem__(0, None), dialog.destroy()),
              font=("Consolas", 9)).pack(pady=3)

    root.wait_window(dialog)
    return result[0]


if __name__ == "__main__":
    main()
