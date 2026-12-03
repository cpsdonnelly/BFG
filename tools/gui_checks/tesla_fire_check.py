"""Reciprocating Tesla Pylons in the real Fire dialog (Xenos p.43): a lightning
arc FP4 (L/F/R) becomes FP6, 2 an arc, each share at the closest target in
its arc; the arc with no target loses its share. Run under xvfb-run with a
Python that has tkinter."""
import os, sys, tempfile, tkinter as tk
from tkinter import messagebox
sys.path.insert(0, "/home/user/BFG"); os.chdir(tempfile.mkdtemp())
from src.models import Ship
import src.choice_dialog as _cd_yn
_cd_yn.yes_no = lambda root, title, text, best: False
from src.game_state import GameState
from src.dice import DiceRoller
from src.turn_controller import TurnController
from src.board_view import BoardView
from src.game_panel import GamePanel
from src import combat_panel
from src.combat_dialog import _FireDialog
for n in ("showinfo", "showwarning", "showerror"): setattr(messagebox, n, lambda *a, **k: None)
messagebox.askyesno = lambda *a, **k: False
combat_panel.messagebox = messagebox
ARC = {"name": "Lightning Arc", "weapon_type": "battery", "lightning_arc": True, "strength": 4,
       "range_cm": 30, "arcs": ["left", "front", "right"]}
def ship(id, x, y, player=2, **kw):
    b = dict(id=id, name=id, ship_class="T", faction="imperial_navy_gothic", player=player,
             ship_type="cruiser", base_size="small", x=x, y=y, heading=180.0, speed=20,
             turn_angle=45, shields_max=0, armor_prow="5+", armor_side="5+", turrets=1,
             hits_max=8, leadership=7, weapons=[], special_rules=[], upgrades=[],
             critical_damage=[])
    b.update(kw); return Ship(**b)
root = tk.Tk(); gs = GameState(); gs.dice_mode = "auto"
gs.add_ship(ship("nec", 50.0, 50.0, player=1, heading=0.0, weapons=[ARC],
                 special_rules=["necron", "necron_awake", "tesla_pylons"]))
gs.add_ship(ship("Front", 70.0, 50.0))
gs.add_ship(ship("Side", 50.0, 68.0))
tc = TurnController(gs, DiceRoller(mode="auto")); tc.start_game()
gs.current_phase = "shooting"
board = BoardView(root, gs); f = tk.Frame(board.side_panel); f.pack()
panel = GamePanel(f, tc, board, root)
logs = []
enemies = [s for s in gs.get_ships() if s.player == 2]
dlg = _FireDialog(panel.combat, gs.get_ship_by_id("nec"), enemies, None, False, False,
                  gs.get_blast_markers(), [(0, ARC)])
dlg.run(); root.update()
orig = dlg._log
dlg._log = lambda m: (logs.append(m), orig(m))
dlg._fire_all()
shots = [m for m in logs if "Tesla Pylons: FP" in m]
print("\n".join(shots))
att = gs.get_ship_by_id("nec")
ok = (len(shots) == 2 and all("FP2" in m for m in shots)
      and {m.split(" at ")[1].split(" ")[0] for m in shots} == {"Front", "Side"}
      and att.weapons_remaining.get("0") == 0)
print("RESULT:", "OK" if ok else "FAIL")
