"""Compare alternate activation's three ordering systems against IGOUGO (To do 13).

Runs every cell (a matchup x a turn system) with tools/headless_runner.py, then
writes one summary, `aa_compare_results.md`, to send back. Uses every core by
default; a cell already finished (its results JSON exists) is skipped, so a run
that was stopped can be started again with the same command.

    python tools/aa_compare.py                       # the default comparison
    python tools/aa_compare.py --games 20 --seed 1 --procs 8
    python tools/aa_compare.py --summary-only        # just rebuild the summary
    python tools/aa_compare.py --systems fixed_initiative,bag,bag_adjusted \
        --aa delayed_damage=true --out aa_compare_delayed   # an AA setting on

Matchups are "name=fleet1:fleet2" with the fleets in data/fleets/ (player 1
first); the default is the owner's test pairs with the biggest initiative gaps.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYSTEMS = ("igougo", "fixed_initiative", "bag", "bag_adjusted")
LABEL = {"igougo": "IGOUGO (baseline)", "fixed_initiative": "System 1 (fixed initiative)",
         "bag": "System 2 (bag)", "bag_adjusted": "System 3 (adjusted bag)"}
DEFAULT = ["sm_nid=owner_space_marines_1000.json:owner_tyranid_hive_980.json",
           "sm_orks=owner_space_marines_1000.json:owner_orks_980.json"]


def run_cell(out, name, f1, f2, system, games, seed, procs, aa=()):
    js = os.path.join(out, f"{name}_{system}.json")
    if os.path.exists(js):
        print(f"{name} {system}: done already", flush=True)
        return
    cmd = [sys.executable, os.path.join(ROOT, "tools", "headless_runner.py"), "--no-display",
           "--games", str(games), "--procs", str(procs), "--seed", str(seed),
           "--fleet1", os.path.join(ROOT, "data", "fleets", f1),
           "--fleet2", os.path.join(ROOT, "data", "fleets", f2), "--json", js]
    cmd += ["--system", "igougo"] if system == "igougo" else \
        ["--system", "aa", "--order-mode", system] + [x for kv in aa for x in ("--aa", kv)]
    env = dict(os.environ, BFG_DUMP_STATE=os.path.join(out, f"{name}_{system}"),
               PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    t0 = time.time()
    print(f"{name} {system}: {games} games ...", flush=True)
    with open(os.path.join(out, f"{name}_{system}.log"), "w", encoding="utf-8") as log:
        rc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    print(f"{name} {system}: finished in {time.time() - t0:.0f}s"
          + (f" (FAILED, exit code {rc}: see the summary)" if rc else ""), flush=True)


def _log_tail(out, name, system, n=12) -> list:
    """The last lines of a cell's log, for the summary when the cell failed."""
    try:
        with open(os.path.join(out, f"{name}_{system}.log"), encoding="utf-8",
                  errors="replace") as f:
            return [x.rstrip() for x in f.readlines()[-n:]]
    except OSError:
        return ["(no log: the cell never started)"]


def summary(out, matchups, systems=SYSTEMS, aa=()) -> str:
    lines = ["# Alternate activation comparison results", "",
             f"Machine: {os.cpu_count()} cores; Python {sys.version.split()[0]}.", ""]
    try:
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True).stdout.strip()
        lines += [f"Code: commit {head}.", ""]
        if aa:
            lines += ["AA settings: " + ", ".join(aa) + ".", ""]
    except OSError:
        pass
    for name, f1, f2 in matchups:
        lines += [f"## {name}: {f1} (player 1) v {f2}", "",
                  "| System | Games | P1 wins | P2 wins | Other | Mean VP margin (P1 - P2) | "
                  "Mean turns | Errors |", "|---|---|---|---|---|---|---|---|"]
        failed = []
        for s in systems:
            js = os.path.join(out, f"{name}_{s}.json")
            if not os.path.exists(js):
                lines.append(f"| {LABEL[s]} | not run | | | | | | |")
                failed.append(s)
                continue
            with open(js, encoding="utf-8") as f:
                res = json.load(f)
            n = len(res)
            w1 = sum(1 for r in res if r["winner"] == 1)
            w2 = sum(1 for r in res if r["winner"] == 2)
            margin = sum(r["vp1"] - r["vp2"] for r in res) / max(1, n)
            turns = sum(r["turns"] for r in res) / max(1, n)
            errs = sum(1 for r in res if r.get("errors"))
            lines.append(f"| {LABEL[s]} | {n} | {w1} | {w2} | {n - w1 - w2} | {margin:+.0f} | "
                         f"{turns:.1f} | {errs} |")
        lines.append("")
        for s in failed:
            lines += [f"- {LABEL[s]} gave no results; the end of its log:", "", "```"]
            lines += _log_tail(out, name, s) + ["```", ""]
        for s in systems:
            js = os.path.join(out, f"{name}_{s}.json")
            if os.path.exists(js):
                with open(js, encoding="utf-8") as f:
                    res = json.load(f)
                lines.append(f"- {LABEL[s]} margins: "
                             + ", ".join(f"{r['vp1'] - r['vp2']:+d}" for r in res))
                for r in res:
                    if r.get("errors"):
                        lines.append(f"  - seed {r['seed']} errors: {r['errors']}")
        # how the AI used System 3's choices, and ships that left the table
        passes = choices = delayed = 0
        left = {1: 0, 2: 0}
        games = 0
        for d in glob.glob(os.path.join(out, f"{name}_*_[0-9]*.json")):
            try:
                with open(d, encoding="utf-8") as f:
                    st = json.load(f)
            except (OSError, ValueError):
                continue
            games += 1
            log = [str(x) for x in st.get("log", [])]
            if f"{name}_bag_adjusted_" in os.path.basename(d):
                passes += sum(1 for x in log if "[AA]" in x and "passes" in x)
                choices += sum(1 for x in log if "edge choice" in x)
            delayed += sum(1 for x in log if "(delayed damage)" in x)
            for sh in st.get("ships", []):
                if sh.get("status") == "disengaged":
                    left[sh["player"]] = left.get(sh["player"], 0) + 1
        lines += ["", f"- System 3: {passes} passes, {choices} edge choices in all.",
                  f"- Delayed damage: {delayed} activations fired as at the start of the phase.",
                  f"- Ships disengaged over all {games} games: player 1 {left[1]}, "
                  f"player 2 {left[2]}.", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matchup", action="append", default=[], metavar="NAME=F1:F2")
    ap.add_argument("--games", type=int, default=20)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--procs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--out", default=os.path.join(ROOT, "aa_compare_out"))
    ap.add_argument("--summary-only", action="store_true")
    ap.add_argument("--systems", default=",".join(SYSTEMS),
                    help="comma-separated: igougo, fixed_initiative, bag, bag_adjusted")
    ap.add_argument("--aa", action="append", default=[], metavar="KEY=VALUE",
                    help="an alternate activation setting, e.g. delayed_damage=true")
    a = ap.parse_args()
    matchups = []
    for m in a.matchup or DEFAULT:
        name, _, pair = m.partition("=")
        f1, _, f2 = pair.partition(":")
        matchups.append((name, f1, f2))
    systems = [x.strip() for x in a.systems.split(",") if x.strip() in SYSTEMS]
    os.makedirs(a.out, exist_ok=True)
    if not a.summary_only:
        for name, f1, f2 in matchups:
            for s in systems:
                run_cell(a.out, name, f1, f2, s, a.games, a.seed, a.procs, a.aa)
    text = summary(a.out, matchups, systems, a.aa)
    path = os.path.join(ROOT, "aa_compare_results.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print("\n" + text + f"\n\nSummary written to {path}")


if __name__ == "__main__":
    main()
