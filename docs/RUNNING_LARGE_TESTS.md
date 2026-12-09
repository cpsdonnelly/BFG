# Running large tests on your own computer

Any test of more than a dozen games runs faster on your computer than in a cloud session
(more cores, nothing else running). The engine needs only **Python 3.11 or newer**; nothing to
install, no window (it plays without Tk).

## One-time set-up

1. Install Python 3.11+ (python.org; on Windows tick "Add python.exe to PATH").
2. Get the code (in a terminal / PowerShell):

       git clone https://github.com/cpsdonnelly/BFG.git
       cd BFG
       git checkout claude/battlefleet-gothic-simulator-3sUkl

   Already cloned: `cd BFG`, then `git fetch origin` and
   `git checkout claude/battlefleet-gothic-simulator-3sUkl` and `git pull`.

## Each time

1. Update: `git pull`.
2. Run the command Claude gives you, from the `BFG` folder. For the alternate activation
   comparison (To do 13):

       python tools/aa_compare.py --games 20

   (On some Macs / Linux the command is `python3`.) It uses every core; each game takes
   2-6 minutes on one core, so 160 games on 8 cores take about 1.5-2 hours. Progress lines
   show each cell starting and finishing. Stopped part-way? Run the same command again:
   finished cells are skipped.

   **Re-running after a `git pull` (new code):** finished cells are reused, so start a fresh
   output folder, e.g. `python tools/aa_compare.py --games 20 --out aa_compare_out_2` (or delete
   the `aa_compare_out` folder first). Paste the old `aa_compare_results.md` before re-running:
   the new run writes over it.
3. Leave the computer awake (no sleep) until it says `Summary written to ...`.

## What to send back

- **`aa_compare_results.md`** (in the `BFG` folder): paste its contents into the chat. It has
  the commit the games ran on, the machine's cores, each cell's wins / VP margin / turns /
  errors, every game's margin, and the ships that left the table. That is all Claude needs.
- Only if Claude asks: the `aa_compare_out` folder zipped (every game's final state and log,
  for looking into a particular game).
- Anything odd you noticed (errors printed, a cell much slower than the others).

## Other large runs

`tools/headless_runner.py` runs any batch (`--games N --procs <cores> --fleet1 ... --fleet2 ...
[--system aa --order-mode ...] --json results.json`); Claude will give the exact command and
say which file to send back.
