"""Team play (To do 22): the setup wizard's "Team Game..." opens the team dialog;
"Start team game" returns a demo set-up carrying the teams (two members a side,
Team 2 the AI), and the game's fleets load per member.
Run: xvfb-run -a /usr/bin/python3.12 tools/gui_checks/team_setup_check.py"""
import os
import sys
import tkinter as tk

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import src.main as M  # noqa: E402

FLEETS = ["data/fleets/owner_gothic_1000.json", "data/fleets/owner_bakka_1000.json",
          "data/fleets/owner_tau_merchant_1000.json"]
M.get_available_fleets = lambda _d: list(FLEETS)


def _walk(w):
    yield w
    for c in w.winfo_children():
        yield from _walk(c)


def _press(root, text):
    for w in _walk(root):
        if isinstance(w, tk.Button) and w.cget("text") == text:
            w.invoke()
            return True
    return False


root = tk.Tk()
root.withdraw()
root.after(300, lambda: _press(root, "Team Game..."))
root.after(900, lambda: _press(root, "Start team game"))
setup = M._show_setup_dialog(root)
ok = bool(setup) and bool(setup.get("teams"))
teams = (setup or {}).get("teams") or {}
ok &= [s["id"] for s in teams.get("1", {}).get("seats", [])] == ["1a", "1b"]
ok &= all(s["ai"] for s in teams.get("2", {}).get("seats", []))
ok &= not any(s["ai"] for s in teams.get("1", {}).get("seats", []))
print("set-up:", setup and setup.get("mode"), "team 1:", [s["id"] for s in teams.get("1", {}).get("seats", [])])
if ok:
    from src.game_state import GameState
    from src.teams import load_team_fleets, is_team_game
    from src.fleet_loader import load_fleet_file
    gs = GameState()
    gs.teams = teams
    for sh in load_team_fleets(gs, load_fleet_file):
        gs.add_ship(sh)
    ok &= is_team_game(gs) and {s.controller for s in gs.get_ships()} == {"1a", "1b", "2a", "2b"}
    print("ships per member:", {c: sum(1 for s in gs.get_ships() if s.controller == c)
                                for c in ("1a", "1b", "2a", "2b")})
root.destroy()
print("RESULT:", "ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
