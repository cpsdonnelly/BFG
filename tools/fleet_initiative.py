"""Alternate activation (To do 13): each owner fleet's mean initiative as a game sets
it up (Leadership rolled, squadrons formed, commander placed), averaged over seeds
1-4. The pair with the biggest gap is the test matchup for comparing the ordering
systems (the edge, and System 3's bands, come from that gap).

    python3 tools/fleet_initiative.py
"""
import glob
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["BFG_FAST"] = "1"

from src.game_state import GameState                                        # noqa: E402
from src.dice import DiceRoller, start_game_dice                             # noqa: E402
from src.fleet_loader import load_fleet_file, fleet_to_ships, roll_starting_leadership  # noqa
from src.squadrons import ai_form_squadrons                                  # noqa: E402
from src.commanders import ai_place_commander                                # noqa: E402
from src import activation as act                                            # noqa: E402

SEEDS = (1, 2, 3, 4)


def fleet_initiative(path: str):
    """(mean initiative over SEEDS, per seed, mean number of units)."""
    means, nunits = [], []
    for seed in SEEDS:
        random.seed(seed)
        start_game_dice(seed)
        gs = GameState()
        gs.game_seed, gs.dice_mode, gs.ai_spectator = seed, "auto", True
        for sh in fleet_to_ships(load_fleet_file(path), 1):
            gs.add_ship(sh)
        dice = DiceRoller(mode="auto")
        roll_starting_leadership(gs, dice, ai_dice=dice)
        ai_form_squadrons(gs, 1)
        ai_place_commander(gs, 1, dice)
        us = act.units(gs, 1)
        means.append(act.fleet_mean(us))
        nunits.append(len(us))
    return sum(means) / len(SEEDS), means, sum(nunits) / len(SEEDS)


def main():
    out = {os.path.basename(f): fleet_initiative(f)
           for f in sorted(glob.glob(os.path.join(ROOT, "data/fleets/owner_*.json")))}
    for name, (m, ms, n) in sorted(out.items(), key=lambda kv: kv[1][0]):
        print(f"{m:6.2f}  units {n:4.1f}  {ms}  {name}")
    lo = min(out.items(), key=lambda kv: kv[1][0])
    hi = max(out.items(), key=lambda kv: kv[1][0])
    print(f"\nbiggest gap: {hi[0]} ({hi[1][0]:.2f}) v {lo[0]} ({lo[1][0]:.2f}): "
          f"{hi[1][0] - lo[1][0]:.2f}")


if __name__ == "__main__":
    main()
