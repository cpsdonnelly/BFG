# Alternate activation: the three ordering systems compared (To do 13, 2026-12-09)

A small first comparison on the current engine (owner: "now, small"), with IGOUGO as the
baseline. Not a verdict: four games per system and matchup; per the AA notes no system or
band table is settled here.

## Set-up

- Matchups chosen by the biggest gaps in mean initiative between the owner's 1000pt fleets
  (`tools/fleet_initiative.py`: Ld rolled, squadrons formed, commander placed, seeds 1-4):
  Space Marines (13.95) v Tyranid Hive (8.6), gap about 5.4; Space Marines v Orks (8.7),
  gap about 5.25. System 3 is in its top band in every game (gap 3+: the edge holder chooses
  the first side each phase and has extra dice); the Space Marines (player 1) hold the edge.
- Owner (2026-12-09): the Space Marines only, as the Eldar AI leaves the table too readily to
  give meaningful results yet (To do 37; the first runs, Eldar v Orks, are not used).
- `tools/headless_runner.py [--system aa --order-mode {fixed_initiative,bag,bag_adjusted}]
  --games 4 --seed 1`, normal AI both sides, every advanced rule on, 12 turns / rounds; the
  same seeds in each column (the dice part ways once the play differs). Code of commit
  54c933c (the disengage fix included).

## Results: 20 games per cell (commit 7035f78, run 2026-12-09)

Run here with `tools/aa_compare.py --games 20` (4 cores, about 2.5 hours); seeds 1-20, the
same in every column. "±" is one standard error of the mean margin.

Space Marines v Tyranid Hive:

| System | SM wins | Mean VP margin | Mean turns |
|---|---|---|---|
| IGOUGO (baseline) | 13 / 20 | +66 ± 38 | 13.0 |
| 1 fixed initiative | 16 / 20 | +238 ± 52 | 11.2 |
| 2 bag | 19 / 20 | +198 ± 31 | 11.2 |
| 3 adjusted bag | 19 / 20 | +208 ± 25 | 11.5 |

Space Marines v Orks (one IGOUGO game drawn):

| System | SM wins | Mean VP margin | Mean turns |
|---|---|---|---|
| IGOUGO (baseline) | 8 / 20 | -12 ± 20 | 13.0 |
| 1 fixed initiative | 16 / 20 | +159 ± 38 | 11.6 |
| 2 bag | 15 / 20 | +81 ± 40 | 11.8 |
| 3 adjusted bag | 18 / 20 | +103 ± 30 | 12.4 |

No errors in any of the 160 games. System 3: about 27 passes and 22 edge choices a game.
Ships disengaged (all 80 games of a matchup, SM / other side): Tyranids 49 / 269, Orks
125 / 231.

### Reading (20 games)

- IGOUGO is close to even: Space Marines slightly ahead of the Tyranids (+66 ± 38), level
  with the Orks (-12 ± 20).
- Every AA system shifts results clearly towards the faster fleet: about +130 to +170 VP over
  IGOUGO against the Tyranids, +95 to +170 against the Orks; win rates 75-95%.
- System 1 gives the largest mean swing in both matchups but is the least steady against the
  Tyranids (the widest spread, 4 losses).
- Systems 2 and 3 cannot be told apart: +198 v +208 and +81 v +103, well within one
  standard error of each other. System 3 has the smaller spread and the most wins (19 / 20,
  18 / 20). Its extra dice and first-side choice add little over a plain bag at these gaps.
- AA games are shorter (11-12 turns against 13): the faster fleet ends them sooner.
- The four-game run below is kept for the record; the 20-game run supersedes it.

## Earlier results: 4 games per cell (commit 54c933c; player 1, the Space Marines, holds the edge)

Space Marines v Tyranid Hive (gap 5.0-5.7):

| System | SM wins | Mean VP margin | Margins |
|---|---|---|---|
| IGOUGO (baseline) | 2 / 4 | -40 | -55, -174, +55, +15 |
| 1 fixed initiative | 4 / 4 | +319 | +413, +388, +230, +246 |
| 2 bag | 2 / 4 | +69 | -75, +183, +205, -37 |
| 3 adjusted bag | 3 / 4 | +163 | +246, -120, +220, +305 |

Space Marines v Orks (gap 4.2-5.2):

| System | SM wins | Mean VP margin | Margins |
|---|---|---|---|
| IGOUGO (baseline) | 2 / 4 | +22 | +155, -14, +50, -104 |
| 1 fixed initiative | 3 / 4 | +154 | -60, +76, +391, +209 |
| 2 bag | 3 / 4 | +198 | +198, +495, -173, +270 |
| 3 adjusted bag | 4 / 4 | +242 | +94, +400, +324, +151 |

System 3's choices: the Space Marines took the first shooting activation each phase, gave the
first movement activation away, and passed about 26 times a game in movement (to move last).

## Reading (4 games)

- IGOUGO is even in both matchups (2 / 4 each, small margins): the two pairings are fair
  fights without alternate activation.
- Every AA system moves results towards the faster fleet: by +109 to +359 VP on the mean
  margin over IGOUGO here.
- System 1 gives the edge holder the biggest, steadiest swing against the slow Tyranids (4 / 4,
  +319); against the Orks it is in line with the others.
- Systems 2 and 3: System 3 ahead of System 2 in both matchups (+163 v +69, +242 v +198), the
  direction its design intends, but four games are too few to call; margins span about 500 VP
  within a column.
- The earlier System 3 result below the bag (first run, old code) is not repeated here.
- Next, with the owner's go-ahead: 16+ games per system and matchup (about 2 hours a
  matchup) to separate Systems 2 and 3; the escort-splitting question; Eldar once To do 37 is
  fixed.
