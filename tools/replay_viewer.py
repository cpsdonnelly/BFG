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
    pos = tk.IntVar(value=0)
    label = tk.Label(ctl, text="", font=("Consolas", 10, "bold"))
    label.pack(fill=tk.X, padx=6, pady=4)
    tk.Label(ctl, text=report(out).splitlines()[0], font=("Consolas", 8),
             fg="#2a7" if out["ok"] else "#c33").pack(fill=tk.X, padx=6)
    log = tk.Text(ctl, width=90, height=24, font=("Consolas", 8))

    def show(*_a):
        i = max(0, min(len(frames) - 1, pos.get()))
        name, snap, n = frames[i]
        gs.restore_snapshot(snap)
        board.redraw()
        label.config(text=f"{i} / {len(frames) - 1}: {name}")
        log.config(state=tk.NORMAL)
        log.delete("1.0", tk.END)
        log.insert("1.0", "\n".join(final_log[:n][-400:]))
        log.see(tk.END)
        log.config(state=tk.DISABLED)

    row = tk.Frame(ctl)
    row.pack(fill=tk.X, padx=6)
    tk.Button(row, text="< Previous", command=lambda: (pos.set(pos.get() - 1), show())
              ).pack(side=tk.LEFT)
    tk.Button(row, text="Next >", command=lambda: (pos.set(pos.get() + 1), show())
              ).pack(side=tk.LEFT, padx=4)
    tk.Scale(row, from_=0, to=len(frames) - 1, orient=tk.HORIZONTAL, variable=pos,
             command=show, showvalue=False, length=420).pack(side=tk.LEFT, fill=tk.X,
                                                               expand=True, padx=6)
    log.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)
    show()
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
