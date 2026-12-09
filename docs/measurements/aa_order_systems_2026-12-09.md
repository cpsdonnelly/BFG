# Alternate activation: the three ordering systems compared (To do 13, 2026-12-09)

A small first comparison on the current engine (owner: "now, small"). Not a verdict: four
games per system and matchup; per the AA notes no system or band table is settled here.

## Set-up

- Matchups chosen by the biggest gap in mean initiative between the owner's 1000pt fleets
  (`tools/fleet_initiative.py`: Ld rolled, squadrons formed, commander placed, seeds 1-4):
  Space Marines (13.95) v Tyranid Hive (8.6), gap about 5.4; Eldar (13.4) v Orks (8.7), gap
  about 4.7. Both put System 3 in its top band (gap 3+: the edge holder chooses the first side
  each phase and has extra dice), the edge holder being player 1 in both.
- `tools/headless_runner.py --system aa --order-mode {fixed_initiative,bag,bag_adjusted}
  --games 4 --seed 1`, normal AI both sides, every advanced rule on, 12 rounds. The same seeds
  for each system (the dice part ways after the first different activation).

## Results (player 1 holds the edge)

Space Marines v Tyranid Hive (gap 5.1-5.7):

| System | SM wins | Mean VP margin | Margins |
|---|---|---|---|
| 1 fixed initiative | 4 / 4 | +280 | +244, +218, +262, +397 |
| 2 bag | 3 / 4 | +62 | -34, +183, +85, +14 |
| 3 adjusted bag | 2 / 4 | -11 | -222, -102, +60, +220 |

System 3's choices: the Space Marines took the first shooting activation every phase, gave the
first movement activation away every phase, and passed about 22 times a game in movement (to
move after the Tyranids).

Eldar v Orks (gap 3.6-4.7):

| System | Eldar wins | Mean VP margin | Margins |
|---|---|---|---|
| 1 fixed initiative | 0 / 4 | -222 | -284, -472, -1, -131 |
| 2 bag | 0 / 4 | -165 | -31, -467, -92, -71 |
| 3 adjusted bag | 2 / 4 | -92 | +20, -295, +2, -97 |

**This matchup measures an AI problem, not the systems:** the Eldar fleet leaves the table
early (one game ended in round 3 with almost the whole fleet disengaged). It does the same in
IGOUGO (two seeded games: 7 and 8 of 14 ships disengaged, only one disengage test each; the
rest moved off the table edge, and an escort off the table forces its squadron to try to
disengage). To be fixed before Eldar results mean anything.

## Reading

- System 1 gives the faster fleet a large, steady advantage (it shoots first with every unit
  and always moves last): 4 / 4 and +280 VP for the Space Marines.
- Systems 2 and 3 are much closer, and four games can't tell them apart (System 3's margins
  span -222 to +220). System 3 not beating the plain bag for the edge holder here is not
  evidence; if larger runs show it too, the AI's System 3 choices (first-form judgement:
  take the first shot, give the first move away, pass to move late) are the first suspect,
  before the band table.
- Next, with the owner's go-ahead: 16+ games per system and matchup (about 2 hours a matchup);
  the escort-splitting question (the same lists with escorts in pairs / 3s / 6s, System 3).
