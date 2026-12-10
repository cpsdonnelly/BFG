"""Hide and show pop-up windows (owner, 2026-12-10: menus mustn't take up the
board; each can be tucked away and brought back). Minimal Tk, like the rest of
the window before the port.

`install()` makes every `tk.Toplevel` the game opens a `PeekToplevel`: a small
"Hide" button in its top-right corner withdraws it to a little always-on-top tab
("Show: <title>"); the tab brings it back where it was, with its modal grab if
it had one. Tooltips and other undecorated windows are left alone."""
import tkinter as tk

_BaseToplevel = tk.Toplevel


class PeekToplevel(_BaseToplevel):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._peek_tab = None
        self.after_idle(self._add_hide_button)

    def _add_hide_button(self):
        try:
            if not self.winfo_exists() or self.overrideredirect():
                return                      # a tooltip, or already gone
        except tk.TclError:
            return
        b = tk.Button(self, text="Hide ▼", font=("Consolas", 7), padx=2, pady=0,
                      relief=tk.FLAT, bg="#d8d8e0", command=self.peek_hide)
        b.place(relx=1.0, x=-2, y=2, anchor="ne")   # over the layout, not in it
        self.bind("<Destroy>", self._peek_gone, add="+")

    def peek_hide(self):
        """Tuck the window away: a small tab brings it back."""
        if self._peek_tab is not None:
            return
        grabbed = False
        try:
            grabbed = self.grab_current() is self
            if grabbed:
                self.grab_release()
            x, y = self.winfo_rootx(), self.winfo_rooty()
        except tk.TclError:
            x, y = 40, 40
        self.withdraw()
        tab = _BaseToplevel(self.master)
        tab.overrideredirect(True)
        try:
            tab.attributes("-topmost", True)
        except tk.TclError:
            pass
        tab.geometry(f"+{max(0, x)}+{max(0, y)}")
        title = self.title() or "window"
        tk.Button(tab, text=f"▲ Show: {title[:40]}", font=("Consolas", 8),
                  bg="#ffe9a8", command=lambda: self.peek_show(grabbed)).pack()
        self._peek_tab = tab

    def peek_show(self, grab: bool = False):
        tab, self._peek_tab = self._peek_tab, None
        if tab is not None:
            try:
                tab.destroy()
            except tk.TclError:
                pass
        try:
            self.deiconify()
            self.lift()
            if grab:
                self.grab_set()
        except tk.TclError:
            pass

    def _peek_gone(self, event):
        if event.widget is self and self._peek_tab is not None:
            try:
                self._peek_tab.destroy()
            except tk.TclError:
                pass
            self._peek_tab = None


def install() -> None:
    """Every Toplevel the game opens from now on can be hidden (tk.Toplevel is
    looked up when a window is made, so the modules need no change)."""
    tk.Toplevel = PeekToplevel
