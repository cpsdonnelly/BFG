# Game record format (version 1)

The replay standard (To do 21). One JSON object per game, written by
`tools/headless_runner.py --record DIR` (`src/game_record.py`) and replayed by
`tools/replay_verify.py` (`src/replay_verify.py`). The golden games
(`tools/golden.py`) are kept in this format, gzipped, in `golden/`. The Rust port
must read these files and replay every golden game to the same check points.

A record holds everything a replay needs and nothing tied to Python: plain JSON
numbers, strings, lists and objects. Field names are stable within a version;
a reader refuses a record of another version (`game_record.check`).

## Top level

| Field | Type | Meaning |
|---|---|---|
| `format` | string | always `"bfgxr-game-record"` |
| `version` | integer | `1` |
| `meta` | object | how the game was made: fleets, difficulty, turn system, turn limit, scenario, rules (the runner's arguments); informative only |
| `seed` | integer or null | the game's dice seed (informative: a replay takes `rolls`, not the generator) |
| `start` | object | the state at the start of turn 1 (below) |
| `rolls` | list | every roll from the start, in order (below) |
| `roll_offset` | integer | how many rolls the game made before the start (deployment, pre-battle steps); events' `roll` fields count from the game's first roll, so subtract it |
| `events` | list | every decision event from the start, in order (below) |
| `marks` | list | a check point at the end of each phase (below) |
| `result` | object | `winner` (1, 2 or null), `reason`, `turns` (the final turn number), `hash` (the final state's hash) |

## `start`

Every field of `GameState` (`src/game_state.py`) as JSON: the ships (`ships`, a
list of ship objects, `Ship.to_dict`), ordnance, blast markers, phenomena, the
log, the table, the turn system and its settings, the optional rules
(`rule_*`), the scenario and its state, sub-plots, the team rosters, the turn
number, phase and active player. Taken after deployment, the sub-plots and the
pre-battle rolls, just before the first turn begins.

## `rolls`

Each roll is `[kind, count, values, description, source]`:

- `kind`:
  - `"d6"`: one or more D6 (a 2D6 roll is two D6; a D3 is one D6, halved
    rounding up by the engine);
  - `"2d6sum"`: a 2D6 total a player typed in (one value);
  - `"angle"`: a random direction in degrees, 0-360 (one value, a number);
  - `"draw"`: a random pick of one of `count` things (one value, 0 to count-1;
    the engine's seeded choices, e.g. a team member);
  - `"unit"`: a random number from 0 up to 1 (one value);
- `count`: how many dice (for `"draw"`, how many things to pick from);
- `values`: the faces, a list of integers for `"d6"`; a single number for the
  other kinds;
- `description`: what the roll was for, in words (for people; a reader may
  ignore it);
- `source`: `"auto"` (the generator) or `"manual"` (a player's own dice).

A replay hands these back in order; a roll asked for with another kind or count
than the next one in the list is a divergence.

## `events`

Each event is an object with these fields, then its own data:

| Field | Meaning |
|---|---|
| `n` | its number in the game's event list |
| `kind` | what happened (below) |
| `depth` | 0 for a call made directly by a player (or the game flow); more when made inside another recorded call. A replay repeats depth 0 only |
| `seat` | true for a player's own decision; false for something the game flow did by itself |
| `turn`, `phase`, `player` | the game turn, phase and active player when it happened |
| `roll` | how many rolls the game had made by then (counting from the game's first roll) |

No event's own data uses these names (`recorder.RESERVED`).

### Kinds a replay plays back

- **Actions** (`act_*`, `order`, `order_reroll`, `aaf`, `mark_moved`,
  `plan_orders`, `declare_ram`, `resolve_ram`, `declare_boarding`, `disengage`,
  `reroll`, `rok_drift` ...): one recorded game action each, with the ids and
  values it was called with (`actions.replay_event` lists them all). A ship's
  move (`act_move`) carries its full movement result.
- **`prompt`**: a player's answer to a question (`title`, `ask`, `answer`).
- **`end_choice`**: an end-phase decision (`what`: teleport, raid_brace,
  repair; `ship`, `by`, `answer`).
- **`decide`**: a decision taken inside the game flow or inside another recorded
  action (`what`, e.g. `brace`; `by`, the deciding player; the ids it concerns;
  `answer`; `flow`: true when a replay asks for it again and reads it back).
- **Off-turn ordnance**: an `offturn` event (`by`) starts a block of a player's
  ordnance actions taken in the enemy's ordnance phase (torpedo bombers, missile
  moves); the block's events carry `"offturn": player`.
- **Alternate activation**: `aa_first` (`first`: the edge holder took the first
  activation), `aa_decline` (the player passed), `aa_activated` (`unit`: the
  unit just activated, after its actions), `aa_step` (`step`: the end of a
  player's command or ordnance step).

Events of other kinds (`move`, `fire`, `launch`, `brace`, `act_hits` ... at
depth 1) describe what happened inside an action; a replay doesn't play them
but they are kept for people and for checking.

## `marks`

One check point at the end of each phase (IGOUGO: each player's movement,
shooting, ordnance and end phase; alternate activation: each phase of the round
and each player's end step). Each is:

| Field | Meaning |
|---|---|
| `turn`, `phase`, `player`, `where` | where it was taken |
| `rolls` | rolls made since the start |
| `hash` | a hash of the state the rules act on (ships, ordnance, blast markers, phenomena, scenario state, sub-plots, turn, phase, active player; not the log) |
| `ships` | per ship id: `[x, y, heading, hits, status, critical hits, its own hash]`, positions rounded to 0.001 |
| `parts` | a hash each of the ordnance, blast markers, phenomena, scenario state and sub-plots |

Hashes are the first 16 (state) or 10 (parts, ships) hex digits of SHA-256 over
the JSON of the data with sorted keys (Python's `json.dumps(..., sort_keys=True)`).
The port needs the same serialisation to compare hashes; where it can't, it
compares the `ships` summaries instead.

## Replaying

1. Refuse a record of another `format` or `version`.
2. Build the state from `start`.
   Preserve its AI/human seat settings; the headless verifier schedules
   recorded actions for both players without changing who the record says is AI.
3. Take dice from `rolls` in order.
4. Play every phase: each player's actions from their depth-0 seat events
   (in alternate activation, in the order recorded, with the `aa_*` events
   saying who passes, who activates which unit, who goes first); end-phase
   decisions from `end_choice`; questions from `prompt`; the game flow's own
   decisions from `decide` events with `flow` true and the off-turn ordnance
   blocks. Consult no AI.
5. At the end of each phase compare with the next mark. The first mark that
   differs (or a roll, question or decision the record doesn't have next) is
   the divergence: report its turn, phase, player and roll position, and which
   ships or parts differ.
