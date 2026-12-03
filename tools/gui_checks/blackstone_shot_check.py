"""The Activated Blackstone's Super Mega-Death Shot in the window: the human's
charge prompt (answered through GamePanel's hook), the charging template drawn
on the board, and the disrupt prompt for a capital ship touching it."""
import os, sys, tempfile, tkinter as tk
from tkinter import messagebox
sys.path.insert(0, "/home/user/BFG"); os.chdir(tempfile.mkdtemp())
from src.models import Ship
from src.game_state import GameState
from src.dice import DiceRoller
from src.turn_controller import TurnController
from src.board_view import BoardView
from src.game_panel import GamePanel
from src.ship_catalog import find_ship_class
from src import blackstone as bs
for n in ("showinfo", "showwarning", "showerror"): setattr(messagebox, n, lambda *a, **k: None)
root = tk.Tk(); gs = GameState(); gs.dice_mode = "auto"
d = find_ship_class("Activated Blackstone Fortress").to_ship_dict(name="Fortress", player=1,
                                                                    ship_id="b")
d.update(x=20.0, y=60.0)
gs.add_ship(Ship.from_dict(d))
gs.add_ship(Ship(id="k", name="Cruiser", ship_class="T", faction="chaos", player=2,
                 ship_type="cruiser", base_size="small", x=60.0, y=90.0, heading=0.0, speed=20,
                 turn_angle=45, shields_max=2, armor_prow="5+", armor_side="5+", turrets=2,
                 hits_max=8, leadership=8, weapons=[], special_rules=[], upgrades=[],
                 critical_damage=[], points_value=180))
tc = TurnController(gs, DiceRoller(mode="auto")); tc.start_game()
board = BoardView(root, gs); f = tk.Frame(board.side_panel); f.pack()
panel = GamePanel(f, tc, board, root)
asked = []
def choose(title, text, options, best):
    asked.append(title)
    return 0.0 if title == "Super Mega-Death Shot" else True
panel.ctx.prompt.choose = choose
panel.ctx.is_ai_controlled = lambda p, s=None: False
gs.mds_charge_hook(gs.get_ship_by_id("b")) == 0.0 and bs.begin_charge(gs, "b", 0.0)
board.redraw(); root.update()
drawn = len(board.canvas.find_all())
k = gs.get_ship_by_id("k"); k.y = 61.0; gs.update_ship(k)
bs.after_move(gs, DiceRoller(mode="auto"), "k")
ok = (asked == ["Super Mega-Death Shot", "Disrupt the charge"]
      and bs.charge_state(gs.get_ship_by_id("b")) is None and drawn > 0)
print("prompts:", asked, "| canvas items:", drawn)
print("RESULT:", "OK" if ok else "FAIL")
root.destroy()
sys.exit(0 if ok else 1)
