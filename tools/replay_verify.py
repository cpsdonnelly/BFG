"""Verify game records (To do 21): replay each from its start state, rolls and
decisions and report the first divergence.

    python tools/replay_verify.py records/game_1.json [more.json ...]

Records come from `tools/headless_runner.py --record DIR`."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main(paths) -> int:
    from src.replay_verify import replay, report
    bad = 0
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
        out = replay(rec)
        print(f"{os.path.basename(p)}: {report(out)}")
        bad += 0 if out["ok"] else 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
