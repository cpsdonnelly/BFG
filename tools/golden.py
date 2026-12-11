"""The golden games (To do 21): short records covering every owner fleet in
both turn systems, every booklet scenario, and a scripted human seat. The Rust
port must replay every one identically.

    python tools/golden.py generate [--only NAME ...] [--procs N]  # (re)record, then verify
    python tools/golden.py verify   [--only NAME ...]              # replay the kept records

Records live in golden/<name>.json.gz (gzip JSON). `generate` replaces them:
run it after a rules change that is meant to change games, then `verify`
must pass; `verify` alone checks the engine still plays them exactly."""
import argparse
import gzip
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "golden")
F = "data/fleets/owner_{}.json"
FLEETS = ["gothic_1000", "chaos_1000", "eldar_1000", "dark_eldar_1000", "orks_980",
          "space_marines_1000", "tau_merchant_1000", "necrons_1000", "mechanicus_1000",
          "tyranid_hive_980", "bakka_1000", "dark_eldar_succubi_990", "necrons_war_1000",
          "tau_protector_980", "tyranid_vanguard_1000", "mechanicus_novas_990",
          "tyranid_gestating_990", "dark_eldar_tortures_1000"]


def specs():
    """[(name, runner args)]: fleet and scenario games, team games, and a human-seat game."""
    out = []
    n = len(FLEETS)
    for system, turns, shift in (("igougo", 6, 1), ("aa", 3, 2)):
        for i in range(0, n, 2):
            a, b = FLEETS[i], FLEETS[(i + shift) % n if shift > 1 else (i + 1) % n]
            out.append((f"{system}_{a}_v_{b}",
                        ["--fleet1", F.format(a), "--fleet2", F.format(b),
                         "--system", system, "--turns", str(turns), "--seed", str(i + 1)]))
    from src.scenarios import SCENARIOS
    for k, mode in enumerate(sorted(SCENARIOS)):
        out.append((f"scenario_{mode}", ["--scenario", mode, "--turns", "6",
                                         "--seed", str(100 + k)]))
    out.append(("igougo_no_advanced_rules", ["--rules", "none", "--turns", "6", "--seed", "7"]))
    # team play (To do 22): two players a side, each their own fleet
    for system, turns in (("igougo", 6), ("aa", 3)):
        out.append((f"team_{system}",
                    ["--fleet1", F.format("gothic_1000") + "," + F.format("space_marines_1000"),
                     "--fleet2", F.format("chaos_1000") + "," + F.format("orks_980"),
                     "--system", system, "--turns", str(turns), "--seed", "11"]))
    out.append(("human_igougo", []))
    return out


def _generate(name, args):
    d = tempfile.mkdtemp()
    if name == "human_igougo":
        cmd = [sys.executable, os.path.join(ROOT, "tools", "human_golden.py"), d]
    else:
        cmd = [sys.executable, os.path.join(ROOT, "tools", "headless_runner.py"), "--no-display",
               "--games", "1", "--procs", "1", "--record", d] + args
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT, timeout=1800)
    files = [f for f in os.listdir(d) if f.endswith(".json")]
    if not files:
        return name, f"no record ({r.stdout[-300:]} {r.stderr[-300:]})"
    with open(os.path.join(d, files[0]), encoding="utf-8") as fh:
        rec = json.load(fh)
    rec["meta"]["golden"] = name
    rec["meta"]["args"] = args
    os.makedirs(OUT, exist_ok=True)
    with gzip.open(os.path.join(OUT, f"{name}.json.gz"), "wt", encoding="utf-8") as fh:
        json.dump(rec, fh, separators=(",", ":"))
    return name, None


def _verify(name):
    """Each record replays in its own process (engine state starts clean)."""
    code = ("import sys, gzip, json; sys.path.insert(0, %r)\n"
            "from src.replay_verify import replay, report\n"
            "rec = json.load(gzip.open(%r, 'rt', encoding='utf-8'))\n"
            "out = replay(rec)\nprint(report(out))\nsys.exit(0 if out['ok'] else 1)\n"
            % (ROOT, os.path.join(OUT, f"{name}.json.gz")))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                       cwd=tempfile.mkdtemp(), timeout=1800,
                       env={**os.environ, "BFG_FAST": "1"})
    text = (r.stdout.strip() or r.stderr.strip()[-600:])
    return name, r.returncode == 0, text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("generate", "verify", "list"))
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    todo = [(n, s) for n, s in specs() if not a.only or any(o in n for o in a.only)]
    if a.what == "list":
        for n, s in todo:
            print(n, " ".join(s))
        return 0
    if a.what == "generate":
        with ThreadPoolExecutor(a.procs) as ex:
            for name, err in ex.map(lambda t: _generate(*t), todo):
                print(f"recorded {name}" + (f": FAILED {err}" if err else ""), flush=True)
    names = [n for n, _ in todo if os.path.exists(os.path.join(OUT, f"{n}.json.gz"))]
    bad = 0
    with ThreadPoolExecutor(a.procs) as ex:
        for name, ok, text in ex.map(_verify, names):
            bad += 0 if ok else 1
            print(f"{name}: {text}", flush=True)
    print(f"{len(names) - bad} of {len(names)} golden games replay exactly")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
