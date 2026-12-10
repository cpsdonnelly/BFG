"""Team game set-up (To do 22), a minimal Tk dialog (owner: the full window is
built once, in the browser). Each side gets 1-3 members; each member a fleet,
human or AI and an AI difficulty; the team leader is the member whose
commander has the highest Leadership unless one is chosen (owner). Returns the
`GameState.teams` spec, or None when cancelled."""
from typing import List, Optional

from .tk_compat import tk

DIFFICULTIES = ("very_easy", "easy", "normal", "hard", "expert", "master")
MAX_MEMBERS = 3


def ask_teams(parent, fleets: List[str], choices=None) -> Optional[dict]:
    """choices(side) -> the fleet files offered to that side's members (the
    set-up's fleet selector filters, To do 36); default: every fleet."""
    from .teams import make_teams
    import os
    dlg = tk.Toplevel(parent)
    dlg.title("Team game")
    dlg.transient(parent)
    out = {}
    rows = {1: [], 2: []}
    names = [os.path.basename(f) for f in fleets]
    by_name = dict(zip(names, fleets))
    side_names = {}
    for side in (1, 2):
        offered = [os.path.basename(f) for f in (choices(side) if choices else fleets)
                   if f in fleets]
        side_names[side] = offered or names

    def add_row(side, frame, default_fleet, ai):
        if len(rows[side]) >= MAX_MEMBERS:
            return
        r = tk.Frame(frame)
        r.pack(fill=tk.X, pady=1)
        tag = f"{side}{chr(ord('a') + len(rows[side]))}"
        tk.Label(r, text=f"Member {tag}", width=10, anchor=tk.W).pack(side=tk.LEFT)
        fv = tk.StringVar(value=default_fleet)
        tk.OptionMenu(r, fv, *side_names[side]).pack(side=tk.LEFT)
        av = tk.BooleanVar(value=ai)
        tk.Checkbutton(r, text="AI", variable=av).pack(side=tk.LEFT)
        dv = tk.StringVar(value="normal")
        tk.OptionMenu(r, dv, *DIFFICULTIES).pack(side=tk.LEFT)
        rows[side].append((tag, fv, av, dv))

    for side in (1, 2):
        box = tk.LabelFrame(dlg, text=f"Team {side}")
        box.pack(fill=tk.X, padx=8, pady=4)
        inner = tk.Frame(box)
        inner.pack(fill=tk.X)
        default = side_names[side][0] if side == 1 else side_names[side][-1]
        add_row(side, inner, default, side == 2)
        add_row(side, inner, default, side == 2)
        tk.Button(box, text="Add member",
                  command=lambda s=side, f=inner: add_row(s, f, side_names[s][0], s == 2)
                  ).pack(anchor=tk.W)
    lead = {1: tk.StringVar(value="auto"), 2: tk.StringVar(value="auto")}
    lf = tk.Frame(dlg)
    lf.pack(fill=tk.X, padx=8)
    for side in (1, 2):
        tk.Label(lf, text=f"Team {side} leader:").pack(side=tk.LEFT)
        tk.OptionMenu(lf, lead[side], "auto", *[f"{side}{c}" for c in "abc"]).pack(side=tk.LEFT)
    tk.Label(dlg, text="Leader \"auto\": the member whose commander has the highest Leadership.\n"
                       "Each member has their own fleet, commander and re-rolls.",
             justify=tk.LEFT).pack(padx=8, anchor=tk.W)

    def ok():
        members = {}
        for side in (1, 2):
            members[side] = [{"id": tag, "name": f"Player {tag}", "fleet": by_name[fv.get()],
                              "ai": bool(av.get()), "difficulty": dv.get()}
                             for tag, fv, av, dv in rows[side]]
        leaders = {s: (lead[s].get() if lead[s].get() != "auto"
                       and any(m["id"] == lead[s].get() for m in members[s]) else "")
                   for s in (1, 2)}
        out["teams"] = make_teams(members[1], members[2], leaders)
        dlg.destroy()

    bar = tk.Frame(dlg)
    bar.pack(fill=tk.X, padx=8, pady=6)
    tk.Button(bar, text="Start team game", command=ok).pack(side=tk.LEFT)
    tk.Button(bar, text="Cancel", command=dlg.destroy).pack(side=tk.LEFT, padx=6)
    dlg.grab_set()
    parent.wait_window(dlg)
    return out.get("teams")
