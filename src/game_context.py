"""BFG:XR — GameContext: shared state and helper methods for all panels."""
from .tk_compat import tk
from typing import Optional, TYPE_CHECKING

from .models import Ship

if TYPE_CHECKING:
    from .movement_panel import MovementPanel
    from .ordnance_panel import OrdnancePanel


class GameContext:
    """
    Shared state and helper methods injected into each panel via composition.
    Holds all cross-panel dependencies so panels never import each other directly.
    """

    def __init__(self, tc, gs, dice, board, root, log_widget: tk.Text):
        self.tc = tc
        self.gs = gs
        self.dice = dice
        self.board = board
        self.root = root
        self._log_widget = log_widget

        # Panel references — wired by GamePanel after construction
        self.movement: Optional["MovementPanel"] = None
        self.ordnance: Optional["OrdnancePanel"] = None
        self.combat = None          # CombatPanel (brace decisions before attacks)

        # LAN multiplayer transport (GameServer or GameClient, or None for local play)
        self.network = None
        # Local player number for multiplayer (1 or 2); None for local/AI play
        self.local_player: Optional[int] = None

        # Returns True while human game actions must be ignored (AI's turn,
        # AI thinking, game over). Replaced by GamePanel.
        self.actions_locked = lambda: False

        # The questions asked of a player during play (prompts.Prompter: best
        # answers, no window; GamePanel puts in TkPrompter for the dialogs)
        from .prompts import Prompter
        self.prompt = Prompter()

    def is_ai_controlled(self, player: int, ship=None) -> bool:
        """True if the AI makes this player's decisions (AI-vs-AI included); in
        a team game, those of `ship`'s team member when given (To do 22)."""
        from .teams import is_ai
        return is_ai(self.gs, player, ship)

    def magno_choice(self, ship, target) -> bool:
        """A magno-tracktor beam locking on: the human is asked whether to stop and
        board ("Auto" is the AI's reading, troop rating); the AI just answers."""
        from .boarding import troop_rating
        best = troop_rating(ship) >= troop_rating(target, defending=True)
        if self.is_ai_controlled(ship.player, ship):
            return best
        return self.prompt.yes_no(
            "Magno-tracktor beam",
            f"{ship.name} has moved into base contact with {target.name}.\n"
            f"Stop here and board it?", best)

    # ── Logging ──────────────────────────────────────────────────────────────

    def log(self, text: str):
        """Append one line to the game log widget, after any lines the engine
        reported since (GameState.report: hits, damage, disengaging)."""
        lines = self.gs.take_screen_lines() if hasattr(self.gs, "take_screen_lines") else []
        self._log_widget.config(state=tk.NORMAL)
        for line in lines:
            self._log_widget.insert(tk.END, line + "\n")
        self._log_widget.insert(tk.END, text + "\n")
        self._log_widget.see(tk.END)
        self._log_widget.config(state=tk.DISABLED)

    def log_lines(self, lines):
        """Append multiple lines to the game log widget."""
        for line in lines:
            self.log(line)

    # ── Ship destruction ──────────────────────────────────────────────────────

    def check_destruction(self, ship: Ship):
        """Handle ship destruction: escorts place blast markers, capitals roll catastrophic."""
        ship = self.gs.get_ship_by_id(ship.id)
        if not ship or ship.hits_remaining > 0:
            return
        if ship.status != "active":
            return  # already a hulk or removed (e.g. boarded to 0: no catastrophic roll)
        from .combat import resolve_catastrophic
        result = resolve_catastrophic(ship, self.dice, self.gs)
        self.log(f"  {ship.name}: {result}")
        self.board.redraw()

    # ── Ship picker ───────────────────────────────────────────────────────────

    def pick_ship(self, ships: list, title: str) -> Optional[Ship]:
        """Show a modal list dialog and return the selected Ship, or None (which
        ship to act with: window navigation; a decision inside an action asks
        ctx.prompt.pick_ship, which is recorded)."""
        return pick_ship_dialog(self.root, ships, title)


def pick_ship_dialog(root, ships: list, title: str):
    """Show a modal list dialog and return the selected Ship, or None."""
    if len(ships) == 1:
        return ships[0]

    dialog = tk.Toplevel(root)
    dialog.title(title)
    dialog.geometry("350x400")
    dialog.transient(root)

    tk.Label(dialog, text=title,
             font=("Consolas", 10, "bold")).pack(pady=5)

    selected = [None]
    listbox = tk.Listbox(dialog, font=("Consolas", 9), height=15)
    listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    for s in ships:
        status = " [CRIPPLED]" if s.is_crippled else ""
        order = f" ({s.special_order})" if s.special_order != "none" else ""
        listbox.insert(tk.END, f"{s.name} ({s.ship_class}){status}{order}")

    def on_select():
        sel = listbox.curselection()
        if sel:
            selected[0] = ships[sel[0]]
        dialog.destroy()

    listbox.bind("<Double-Button-1>", lambda e: on_select())
    tk.Button(dialog, text="Select", command=on_select,
              font=("Consolas", 10)).pack(pady=5)

    root.wait_window(dialog)
    return selected[0]
