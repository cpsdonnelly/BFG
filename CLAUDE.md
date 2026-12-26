# BFG:XR Simulator

A digital play aid for Battlefleet Gothic: Extended Rules (BFG:XR). The desktop app is
Tkinter (`python run.py`); the rules engine is pure Python in `src/`.

**Frozen (owner, 17 Dec 2026): make no code changes to this simulator.** The game is now Battlefleet on Spawn,
`@thepangaean/battlefleet`. This repo stays in use for two things: `bfgxr/` is the rules authority, and
`scenarios/fanzine/` holds the scenario texts. Docs and rulings may still be updated. The current state of the whole
project is in `HANDOFF.md` in https://github.com/cpsdonnelly/test.

Owner: keep this file small; it is read in full every session. Detail lives in `docs/`
and is read only when the work needs it:
- `docs/RULINGS.md`: every owner ruling and the notes per rules area (Brace, faction rules,
  ship options and commanders, blast markers, squadron fire, waves, fleet lists, torpedo
  types, engine gaps, booklet update 62, answered questions). Read the section for the area
  you change before changing it.
- `docs/TODO.md`: the open To do items only (numbers are IDs cited in code);
  `docs/TODO_DONE.md` every item in full, built work included, for revisions. When an
  item is finished, move its lines from TODO.md to TODO_DONE.md.
- `docs/STATUS.md`: session status and history, latest first.
- `docs/AI_DECIDES.md`: how the AI decides, in detail; `docs/AI_DESIGN.md` the plain-language
  design (keep both in step with the code).
- `docs/HANDOFF.md`: longer design notes on the simulator.
STATUS, TODO, CLAIMS and HANDOFF describe the simulator before the freeze. They are records, not instructions.

## Rules source of truth

- **`bfgxr/` is the rules authority.** Read `bfgxr/CLAUDE.md` before changing any rule or ship
  stat. It is an export of the BFG:XR companion booklet: `bfgxr/rules/` (one Markdown file
  per section) and `bfgxr/data/ships.json`. Never edit those generated files by hand; the
  `.docx` in `bfgxr/source/` is the master. `bfgxr/CHANGES.md` lists what each export changed
  (read it after every new export; after one, diff the built catalog, since notes text is
  matched in code). Sections are numbered in `bfgxr/rules/00_core-rules.md`.
- Never invent rules, stats or values. If the booklet doesn't cover something, say so and
  ask the owner. Owner rulings fill gaps: `docs/RULINGS.md`.
- `data/rules_cheatsheet.txt` and `data/*.csv` are an older hand-written summary; `bfgxr/`
  wins where they disagree.
- The ship catalog (`src/ship_catalog.py`) is built at import from `bfgxr/data/ships.json` by
  `src/booklet_ships.py`. Ships using rules the engine can't play yet carry
  `entry.unsupported` reasons and are greyed out in the fleet builder.

## Standing owner instructions (short form; details in docs/RULINGS.md)

- Report, don't ask for approval (2026-12-10): do the work, tell the owner what was done
  for review; if something is unclear, say what, shelve it (OPEN_QUESTIONS / UNCONFIRMED_
  READINGS) and return later.
- A disabled optional rule is off for players and the AI alike (never valued or attempted).
- Compute values from the rules, exactly where possible; no guessed weights where the rules
  give an answer, no sampling where an exact answer costs about the same.
- Every AI choice is in expected VP; the player prompts' "Auto" picks what the AI would
  (labelled "Auto", never "best").
- Replays must stay exact (seeded dice, recorded decisions, caches that depend on the state
  only). Slow thinking is acceptable for the master AI; broken replays are not.
- Victory points and scenario win conditions matter more than pure elimination.
- Mines ignore shields: every mine (ship-launched, orbital, minefield attacks on detected
  ships); see `bfgxr/CLAUDE.md` ("Mines ignore shields", update 63).
- Dark Eldar shadowfields (2026-12-03): tracking marks off by default; Remastered's save vs
  teleport raids, one save vs a ram / boarding attempt (no +2D6 ram dice), a save per
  nova cannon hit (no extra scatter), and the rest of Remastered's text (a blast marker per
  save; every strength weapon and raid), each a switch (XR when off). Eldar and Dark Eldar
  fighters use MMS's 4+ save per enemy wave; Dark Eldar bombers re-roll attacks as Eldar.

## Running and testing

- `python run.py` starts the desktop game (needs Tk; on Debian/Ubuntu `apt install python3-tk`).
- `pytest -q` runs the test suite; it does not need Tk. It also never imports the Tkinter
  files, so check they compile: `flake8 --select=E9,F src/` (plain `--select=F` misses
  syntax errors).
- The Tkinter panels can't be unit-tested here; drive the real `GamePanel` under `xvfb-run`
  with a Python that has tkinter when a change touches UI flow.

### How much to test (owner: keep it lean)

- One full `pytest -q` run per slice (about 50s), not test files one by one first; only on a
  failure, run the failing files alone. Read only the last lines of the output.
- The headless runner plays with every advanced rule on by default (`--rules all`, or
  `none` / a list); `tools/refactor_check.sh` uses `--rules none`. One seeded game with
  `--replay-check` checks a change to the AI (`tools/headless_runner.py --no-display
  --games 1 --procs 1 --seed 1 --replay-check`, ~160s a game, ~320s with the replay);
  ask the owner before longer runs.
- `tools/refactor_check.sh` (16 games, minutes) only for pure refactors.
- Owner (2026-12-09): for any test of more than a dozen games, tell the owner how to run it on
  their own computer (faster) and what to send back: `docs/RUNNING_LARGE_TESTS.md`
  (`tools/aa_compare.py` writes one summary, `aa_compare_results.md`, to paste back).
- GUI / spectator games only when a change touches the game flow or the window, at most one
  or two. The full GUI sweep only before a merge to main.
- The ordnance coverage sweep (`BFG_SWEEP=1 pytest -q tests/test_ordnance_coverage.py`,
  ~70s) after any change to ordnance and before a merge.
- The golden games (To do 21, `tools/golden.py verify`, about 15 minutes on 3 cores) after a
  rules change and before a merge: every one must replay exactly. A change meant to alter
  games: `tools/golden.py generate` (records again, then verifies). Format: docs/RECORD_FORMAT.md.

## Code layout

- Pure-logic engine (no Tk, unit-tested): `models.py`, `game_state.py`, `movement.py`,
  `combat.py`, `ordnance.py`, `end_phase.py`, `boarding.py`, `hit_and_run.py`,
  `turn_controller.py`, `scenario.py`, `victory_points.py`, `geometry.py`, `ai_player.py`,
  `lookahead_ai.py`, and friends; the game flow in `game_flow.py`, recorded actions in
  `actions.py`, replay in `replay.py`, a window-free game in `headless_game.py`.
- Tkinter UI: `game_panel.py` (game flow, AI driver), `board_view.py`, and the
  `*_panel.py` / `*_dialog.py` / `*_ui.py` mixins.
- On hold: the browser client (`web/`, `src/web_*.py`, `netlify.toml`) and LAN multiplayer
  (`network.py`). Don't extend them unless asked.

## Conventions that have caused bugs

- `GameState` stores ships and ordnance as dicts. `get_ships()` / `get_ship_by_id()` return
  copies. Re-read a ship right before changing it and write it back with `gs.update_ship()`.
  Saving an old copy silently undoes newer changes (this caused the fleet re-roll and
  chain-explosion bugs).
- Shields: always use `geometry.current_shields(ship, blast_markers)`. It covers the Shields
  Collapse crit, crippling and blast markers in one place.
- Threads: only the Tk main thread may touch widgets, `ctx.log()` or `board.redraw()`. The
  expert AI search runs on a worker thread that must not call Tk; the main thread polls it.
- Human input during the AI's turn is blocked through `GameContext.actions_locked()`.
- Caches must be pure functions of the game state, never call order (replays); the
  `_state_stamp` memo keeps its records alive (Python reuses ids).
- Tests: use `tests/conftest.py`'s `DiceStub` with realistic die values listed roll by roll,
  and assert every roll was consumed (`dice._idx == len(rolls)`). Impossible rolls (a 12 on
  a D6) once hid a real bug. Set a ship's fields before `make_gs` (it stores copies).

## Git

`main` is the branch to use. Branches holding a `DEPRECATED.txt` are dead. The owner's December rulings and the last
code from before the freeze are on `claude/battlefleet-gothic-simulator-3sUkl` until the owner approves merging it.
