"""Step through a recorded game (To do 17, a minimal Tk viewer; the full one is
built in the browser).

    python tools/replay_viewer.py records/game_1.json      (or golden/<name>.json.gz)

The record (docs/RECORD_FORMAT.md) is replayed once, with no AI, keeping the
state at each phase check point; the window then shows the board at any check
point (Previous / Next, or the slider) with the game's log up to there."""
import gzip
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def load(path: str) -> dict:
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def collect(record: dict):
    """[(label, snapshot, log length)] at the start and at each check point,
    and the verifier's result."""
    from src import game_record
    from src.replay_verify import replay
    frames = []
    orig = game_record.GameRecord.mark

    def mark(self, gs, where):
        orig(self, gs, where)
        m = self.marks[-1]
        frames.append((f"turn {m['turn']}, {m['phase']}, player {m['player']} ({where})",
                       gs.to_snapshot(), len(gs.log)))
    game_record.GameRecord.mark = mark
    try:
        out = replay(record)
    finally:
        game_record.GameRecord.mark = orig
    start = dict(record["start"])
    frames.insert(0, ("start of the game", start, len(start.get("log") or [])))
    return frames, out


def main(path: str) -> None:
    import tkinter as tk
    from src.board_view import BoardView
    from src.game_state import GameState
    from src.replay_verify import report
    record = load(path)
    frames, out = collect(record)
    final_log = frames[-1][1].get("log") or []
    root = tk.Tk()
    gs = GameState()
    gs.restore_snapshot(frames[0][1])
    board = BoardView(root, gs)
    root.title(f"Replay - {os.path.basename(path)}")
    ctl = tk.Toplevel(root)
    ctl.title("Replay controls")
    ctl.geometry("+20+20")
    pos = tk.IntVar(value=0)
    # one slim row (step, slider, the details toggle); the details (the replay's
    # verdict and the log) show and hide (owner: keep the controls out of the way)
    row = tk.Frame(ctl)
    row.pack(fill=tk.X, padx=4, pady=2)
    details = tk.Frame(ctl)
    label = tk.Label(details, text="", font=("Consolas", 9, "bold"), anchor=tk.W)
    label.pack(fill=tk.X, padx=2)
    tk.Label(details, text=report(out).splitlines()[0], font=("Consolas", 8), anchor=tk.W,
             fg="#2a7" if out["ok"] else "#c33").pack(fill=tk.X, padx=2)
    log = tk.Text(details, width=90, height=24, font=("Consolas", 8))
    shown = [False]
    step = tk.Label(row, text="", font=("Consolas", 8), width=7)

    def toggle(*_a):
        if shown[0]:
            details.pack_forget()
            more.config(text="Details \u25bc")
        else:
            details.pack(fill=tk.BOTH, expand=True)
            more.config(text="Details \u25b2")
        shown[0] = not shown[0]

    def show(*_a):
        i = max(0, min(len(frames) - 1, pos.get()))
        name, snap, n = frames[i]
        gs.restore_snapshot(snap)
        board.redraw()
        label.config(text=f"{i} / {len(frames) - 1}: {name}")
        step.config(text=f"{i}/{len(frames) - 1}")
        ctl.title(f"Replay {i}/{len(frames) - 1}: {name}")
        log.config(state=tk.NORMAL)
        log.delete("1.0", tk.END)
        log.insert("1.0", "\n".join(final_log[:n][-400:]))
        log.see(tk.END)
        log.config(state=tk.DISABLED)

    def go(d):
        pos.set(max(0, min(len(frames) - 1, pos.get() + d)))
        show()
    tk.Button(row, text="<", width=2, command=lambda: go(-1)).pack(side=tk.LEFT)
    tk.Button(row, text=">", width=2, command=lambda: go(1)).pack(side=tk.LEFT, padx=2)
    step.pack(side=tk.LEFT)
    tk.Scale(row, from_=0, to=len(frames) - 1, orient=tk.HORIZONTAL, variable=pos,
             command=show, showvalue=False, length=260).pack(side=tk.LEFT, fill=tk.X,
                                                               expand=True, padx=4)
    more = tk.Button(row, text="Details \u25bc", font=("Consolas", 8), command=toggle)
    more.pack(side=tk.LEFT)
    log.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
    for w in (root, ctl):            # keys: Left / Right step, D shows / hides the details
        w.bind("<Left>", lambda _e: go(-1))
        w.bind("<Right>", lambda _e: go(1))
        w.bind("<d>", toggle)
    show()
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
