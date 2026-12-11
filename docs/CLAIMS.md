# Task claims

Owner: several Claude Code sessions (the owner's and collaborators') may work on this
repository at once through GitHub. Each session claims the task it is working on plus a few
to do next, so no two sessions start the same work. Task numbers are the To do IDs in
`docs/TODO.md`.

## Rules

1. Before starting a task, fetch the latest `docs/CLAIMS.md` from every working branch
   (`git fetch origin` and read it there) and check nobody else holds it.
2. Claim it here with your session's branch name and the date, commit and push at once.
   Hold one task "active" and at most three "next".
3. A claim may be taken over only with the owner's say-so, or when it hasn't moved for a
   week (note it here).
4. Work on your own branch; open a pull request to merge; the owner approves merges to
   `main`.
5. Shared status files (`docs/STATUS.md`, `docs/TODO.md`): add only your own dated section
   or edit only your own task's lines, to keep merges simple.
6. When a task is finished: move it to "Done" below, move its lines from `docs/TODO.md` to
   `docs/TODO_DONE.md`, and promote your next claim to active.
7. Every pull request runs the full test suite, and for AI changes one seeded game with
   `--replay-check` (replays must stay exact).

## Claimed

| Task | What | Status | Branch | Since |
| --- | --- | --- | --- | --- |
| 7 | Set-up dialogs (minimal Tk): built 2026-12-11 for Escalating, Navigate the Storm's rifts, Destroy the Docks (satellites, fields), the Convoy, Surprise Attack's alert units, and the attacker's spot for each Planetary Assault / Craftworld patrol; still open: the defender's facing of patrols (needs the group key in deployment.group_headings), The Bait's pursued unit (OPEN_QUESTIONS Q8), the reinforcements' choice after turn 1, and the blocked items in docs/TODO.md 7 | active | claude/battlefleet-gothic-simulator-3sUkl | 2026-12-11 |
| 9 | Leftovers shelved for the owner and set-up dialogs | next | claude/battlefleet-gothic-simulator-3sUkl | 2026-12-09 |
| 4, 5 | Leftovers waiting on the owner (docs/OPEN_QUESTIONS.md Q2-Q5) and the radical Ordo Xenos's reserve | next | claude/battlefleet-gothic-simulator-3sUkl | 2026-12-03 |
| 33 | The remaining guessed AI values | next | claude/battlefleet-gothic-simulator-3sUkl | 2026-11-26 |

## Scenario bundles (fan-zine scenarios: extract -> build -> AI)

Each bundle moves through three stages, each claimed separately: `extract` (the
extraction session: scans to `scenarios/fanzine/<bundle>/<name>.md`, see
`docs/BRIEFING_SCENARIO_EXTRACTION.md`), `build` (a simulator session: engine, tests,
playable by humans) and `AI` (a simulator session: objectives in expected VP, played to game
over in both turn systems). A stage starts when the previous one is merged; on finishing a
stage set the row to the next stage, `unclaimed`.

The extraction session's agreements with the owner are in
`docs/SCENARIO_EXTRACTION_AGREEMENTS.md`: extraction happens in `cpsdonnelly/BFG-Scenarios`; this table is the one claims
list for all three stages; the `BFG-Scenarios` copy of a bundle is the master until it merges
here, then `scenarios/fanzine/` here is (fixes and owner rulings only here); build sessions
read the scenario's entry in `BFG-Scenarios/catalogue/scenarios.md` (its XR dependencies and
conflicts) before building it.

| Bundle | Source | Scenarios | Stage | Status | Branch | Since |
| --- | --- | --- | --- | --- | --- | --- |

Unclaimed, in the agreed order: 35 (machine-independent AI thinking, owner 2026-12-02: parts a-c, see docs/TODO.md), 34 (strategy planner follow-ups), 18's leftovers, 21 (the replay standard).
Fixed by the owner, not to be claimed early: 20 (Rust port), 23 (online play), 12 and 1
(ML-trained AI; on hold).

## Done

- 2026-12-11, claude/battlefleet-gothic-simulator-3sUkl: To do 24's list builder: Warrant of
  Rogue Trader commanders, joining detachments (Inquisitor, Rogue Trader commander). Shelved: the
  Wolf-Pack Warrant (OPEN_QUESTIONS Q7); still open in docs/TODO.md 24: the window button (To do
  26), reserve ships' own options, squadron formations (To do 28), commander placement (To do 29),
  upgrades by role; a kept move trial's picks are unlogged.

- 2026-12-10, claude/battlefleet-gothic-simulator-3sUkl: To do 24's Warrant of Trade on
  the Rogue Trader lists' commander (the Wolf-Pack gap above is open).

- 2026-12-10, claude/battlefleet-gothic-simulator-3sUkl: To do 32's Ork magno-tracktor beam
  and To do 24's reserves (leftovers in docs/TODO.md 24 and 32, unclaimed).

- 2026-12-03, claude/battlefleet-gothic-simulator-3sUkl: To do 14 Eldar and Necron gaps
  (small leftovers in docs/TODO.md 14, unclaimed).

- 2026-12-03, claude/battlefleet-gothic-simulator-3sUkl: To do 19 Dark Eldar and Tyranid
  gaps (one small AI leftover in docs/TODO.md 19, unclaimed).

- 2026-12-02, claude/battlefleet-gothic-simulator-3sUkl: To do 36 scenario fleets (small
  leftovers in docs/TODO.md 36, unclaimed).

- 2026-12-01, claude/battlefleet-gothic-simulator-3sUkl: To do 22 team play (small leftovers
  listed in docs/TODO.md 22, unclaimed).

- 2026-11-26, claude/battlefleet-gothic-simulator-3sUkl: To do 33's four must-fixes (all
  re-added, Brace incl. squadrons).
