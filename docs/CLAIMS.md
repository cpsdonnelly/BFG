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
| Rulings 17 Dec | The owner's answers of 3 Dec and rulings of 17 Dec (A2, B1, B8, B13, B14, C20, C28, C29, C41, C47 and the earlier Change verdicts): record them and make the engine match | active | claude/battlefleet-gothic-simulator-3sUkl | 2026-12-17 |
| 7 | Set-up dialogs (minimal Tk): built 2026-12-11 for Escalating, Navigate the Storm's rifts, Destroy the Docks, the Convoy, Surprise Attack's alert units, the Planetary / Craftworld patrols' spot and facing, and The Bait's reinforcement spot after turn 1; still open: The Bait's pursued unit (OPEN_QUESTIONS Q8), and the blocked items in docs/TODO.md 7 | next | claude/battlefleet-gothic-simulator-3sUkl | 2026-12-11 |
| 9 | Leftovers shelved for the owner and set-up dialogs | next | claude/battlefleet-gothic-simulator-3sUkl | 2026-12-09 |
| Audit | Independent general code audit and findings report | done | copilot/independent-project-audit | 2026-12-10 |
| 4, 5 | Leftovers waiting on the owner (docs/OPEN_QUESTIONS.md Q2-Q5) and the radical Ordo Xenos's reserve | next | claude/battlefleet-gothic-simulator-3sUkl | 2026-12-03 |
| 33 | The remaining guessed AI values | next | claude/battlefleet-gothic-simulator-3sUkl | 2026-11-26 |
| 18 | Remaining code-structure follow-ups | active | copilot/independent-project-audit | 2026-12-11 |
| 19 (AI leftover) | Tyranid next-turn instinctive-behaviour move valuation | done | copilot/independent-project-audit | 2026-12-11 |
| 21 | Human-seat golden replay coverage and decision audit | done | copilot/independent-project-audit | 2026-12-11 |
| 37 | Cowardly AI: prevent fleets and ships leaving the table too readily | done | copilot/independent-project-audit | 2026-12-10 |
| 34 | Strategy planner follow-ups: easy AI, squadron plans, strategy horizon, VP move scoring, carried plans | done | copilot/independent-project-audit | 2026-12-10 |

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
| Catalogue batch: BFG Magazine 11-19 (BFG-Scenarios phase 1, not an extraction) | BFG Magazine 11-19 | 21 catalogue entries in cpsdonnelly/BFG-Scenarios (merged to main 2026-12-10) | catalogue | released | claude/blissful-meitner-4kdr30 | 2026-12-10 |
| Catalogue batch: Fanatic Magazine and Fanatic Online (BFG-Scenarios phase 1, not an extraction) | Fanatic Magazine 1-10, Fanatic Online | 11 catalogue entries in cpsdonnelly/BFG-Scenarios (merged to main 2026-12-10) | catalogue | released | claude/blissful-meitner-4kdr30 | 2026-12-10 |
| Catalogue batch: Project Distant Darkness (BFG-Scenarios phase 1, not an extraction) | Project Distant Darkness (3 files) | 28 catalogue entries in cpsdonnelly/BFG-Scenarios (merged to main 2026-12-11) | catalogue | released | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| Catalogue batch: Warp Storm and Planet Killer (BFG-Scenarios phase 1, not an extraction) | Warp Storm (two parts), Planet Killer 1 | 10 catalogue entries in cpsdonnelly/BFG-Scenarios (merged to main 2026-12-11) | catalogue | released | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| Catalogue batch: Warp Rift (BFG-Scenarios phase 1, not an extraction) | Warp Rift (about 50 files) | 55 catalogue entries in cpsdonnelly/BFG-Scenarios (merged to main 2026-12-11) | catalogue | released | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| Reconcile the Tactica Voidis overlap at PDF p.75 and p.84 (my tv-points-of-interest and tv-star-fort-assault against the BBGM batch's tv-bbgm-* entries; read-only on their file, reconciliation notes in review/) (BFG-Scenarios phase 1, not an extraction) | Tactica Voidis | review note in cpsdonnelly/BFG-Scenarios review/ and any fixes to my own tv-* entries | catalogue | released (done, no duplicate; review/tactica_voidis_overlap_2026-12-11.md, BFG-Scenarios main 1837320) | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| Scan the Tactica Voidis text-image pages outside the BBGM range (PDF p.1-72 and p.94-end, about 200 pages with no text layer, OCR in ocr_pages/) for scenarios the catalogue does not yet hold; read-only on the other session's files (BFG-Scenarios phase 1, not an extraction) | Tactica Voidis | new catalogue entries in cpsdonnelly/BFG-Scenarios, data/tactica_voidis_scan.json, and a review note | catalogue | released (done; 3 gaps found, 1 new revised entry, rest shelved in review/tactica_voidis_scan_2026-12-11.md, BFG-Scenarios main 512a85c) | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| Booklet cross-check entries (in_booklet yes, short) for the booklet's scenarios with no catalogue entry (Tactica overlap item T5), plus image checks of Tactica PDF p.25 and p.260 and the Ork raid pages (T3, T6) (BFG-Scenarios phase 1, not an extraction) | Booklet scenarios | new entries in cpsdonnelly/BFG-Scenarios, data/booklet_crosscheck.json; review note | catalogue | released (done; 17 booklet entries, Ork and Bait image checks; BFG-Scenarios main 6b02f06) | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| S-WR1 Warp Rift shortlist extraction (BFG-Scenarios, extracted/warp_rift_shortlist/) | Warp Rift 38, 41, 42, 43, 47 | The Trap, Commerce Raiders, Kill the Hive, The Eisner Incident, The Shattered Gate | build | active | claude/battlefleet-gothic-simulator-3sUkl | 2026-12-11 Build not finished: 5 scenarios, owner questions Q9-Q13 (docs/OPEN_QUESTIONS.md) block most set-up and end conditions. |
| S-WR2 extraction (BFG-Scenarios, extracted/warp_rift_a/; parallel sub-workers of one session, scale-up ordered by the owner 2026-12-11) | Warp Rift entries 1-27 of data/warp_rift.json | all catalogued scenarios in that source that are not booklet scenarios | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-WR3 extraction (BFG-Scenarios, extracted/warp_rift_b/; parallel sub-workers of one session, scale-up ordered by the owner 2026-12-11) | Warp Rift entries 28-55 of data/warp_rift.json (excluding the five in S-WR1) | all catalogued scenarios in that source that are not booklet scenarios | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-DD extraction (BFG-Scenarios, extracted/distant_darkness/; parallel sub-workers of one session, scale-up ordered by the owner 2026-12-11) | Project Distant Darkness (28) | all catalogued scenarios in that source that are not booklet scenarios | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-NS extraction (BFG-Scenarios, extracted/nemesis_starblade/; parallel sub-workers of one session, scale-up ordered by the owner 2026-12-11) | Book of Nemesis and Starblade (22) | all catalogued scenarios in that source that are not booklet scenarios | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-TP extraction (BFG-Scenarios, extracted/tournament_advanced/; parallel sub-workers of one session, scale-up ordered by the owner 2026-12-11) | Tournament Mission Pack and Advanced Scenarios (24) | all catalogued scenarios in that source that are not booklet scenarios | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-MA extraction (BFG-Scenarios, extracted/bfg_magazine_a/; parallel sub-workers of one session, scale-up ordered by the owner 2026-12-11) | BFG Magazine 1-10 (19) | all catalogued scenarios in that source that are not booklet scenarios | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-MB extraction (BFG-Scenarios, extracted/bfg_magazine_b/; parallel sub-workers of one session, scale-up ordered by the owner 2026-12-11) | BFG Magazine 11-19 and Fanatic (32) | all catalogued scenarios in that source that are not booklet scenarios | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-IW extraction (BFG-Scenarios, extracted/invasion_storm_tv/; parallel sub-workers of one session, scale-up ordered by the owner 2026-12-11) | Invasion, 2002 Annual, Warp Storm, Planet Killer, Tactica Voidis new and BBGM (35) | all catalogued scenarios in that source that are not booklet scenarios | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| Read-only image checks: Warp Rift 27 p.31 (Jump Gate Anomaly, shelved T7) and the last pages of Warp Rift 20, 22, 29, 30, 32 (index page counts). No edits to S-WR2 or S-WR3 files (BFG-Scenarios, review note only) | Warp Rift 20, 22, 27, 29, 30, 32 | review note in cpsdonnelly/BFG-Scenarios review/ | catalogue | released (done; all five last pages art or adverts, WR27 p31 is a sector map; BFG-Scenarios review/warp_rift_page_checks_2026-12-11.md) | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| S-DG diagram extraction (BFG-Scenarios, extracted/<bundle>/diagrams/ plus a Diagram section in each extracted file; parallel sub-workers of one session, owner request 2026-12-11) | all nine extracted bundles | cropped deployment diagrams and text transcriptions for every extracted scenario that prints a map | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-SH ship stats extraction (BFG-Scenarios, extracted/ships/; parallel sub-workers of one session, owner request 2026-12-11) | catalogue/ships_to_revisit.md sections A to R | verbatim ship profiles and special rules for every ship the zines print or the scenarios need | build | unclaimed | copilot/scenario-audit | 2026-12-11 |
| S-SH2 ship sweep (BFG-Scenarios, extracted/ships/; every ship profile in the library not yet extracted, including ships not on the worklist; parallel sub-workers of one session, owner request 2026-12-11) | all publications under sources/ | verbatim ship profiles and special rules for any ship the zines print that has no file yet | extract | Claude (taken over from Copilot on the owner's say-so, 2026-12-12; idle since 2026-12-11) | claude/blissful-meitner-4kdr30 | 2026-12-12 |
| R1 map redraw (BFG-Scenarios, extracted/redrawn/; clean black-and-white redraws in the booklet style from the S-DG crops; read-only on S-DG's files; owner request 2026-12-11) | The 11 shortlisted scenarios that print a map: The Trap, The Siege, Commerce Raiders, Cadian Line, Kill the Hive, Tearing the Flanks, The Shattered Gate, The Eisner Incident, Treasure Fleet, Patrol War, They Come Only to Murder | one redrawn PNG each plus a review item per redraw | redraw | released (done; 10 shortlist maps redrawn, 11 images; M12 found the Murder entry has no diagram; BFG-Scenarios review/map_redraw_R1_review.md) | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| R2 map redraw (BFG-Scenarios, extracted/redrawn/) | BFG Magazine 1-19 maps not in R1 (bfg_magazine_a and bfg_magazine_b) | redrawn PNGs and review items | redraw | released (done; 19 maps redrawn in R2, 3 Elaysion campaign maps skipped, items N1-N9 in review/map_redraw_R2_review.md) | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| R3 map redraw (BFG-Scenarios, extracted/redrawn/) | Distant Darkness, Invasion, Warp Storm, Planet Killer, Tactica Voidis maps not in R1 | redrawn PNGs and review items | redraw | released (done; 17 maps redrawn in R3a and R3b; Callavell and 11 booklet-variant maps left, items O1-O11 and P1-P9 in review/map_redraw_R3_review.md) | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| R4 map redraw (BFG-Scenarios, extracted/redrawn/) | Book of Nemesis, Starblade, Tournament Mission Pack, Advanced Scenarios maps not in R1 | redrawn PNGs and review items | redraw | released (done; 24 tp/adv maps in R4c, items R1-R8 in map_redraw_R4_review.md; 83 maps total redrawn) | claude/blissful-meitner-4kdr30 | 2026-12-11 |
| R5 map redraw (BFG-Scenarios, extracted/redrawn/) | Warp Rift maps (warp_rift_a and warp_rift_b) not in R1 | redrawn PNGs and review items | redraw | released (done; 19 Warp Rift maps, items V1-V13 in map_redraw_R5_review.md; 102 maps redrawn in all) | claude/blissful-meitner-4kdr30 | 2026-12-11 |

Unclaimed, in the agreed order: none (18's leftovers are active on this branch).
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
- 2026-12-11, copilot/independent-project-audit: To do 19's Tyranid next-turn instinctive-
  behaviour AI leftover; `_move_score` discounts the candidate-end free-move gain over
  Instinctive Behaviour, in exact move-score units. Other To do 19 gaps remain.
- 2026-12-10, copilot/independent-project-audit: Independent code audit and report
  (`docs/INDEPENDENT_CODE_AUDIT_2026-12-10.md`); phase undo now restores the seeded
  non-dice RNG cursor.
- 2026-12-10, copilot/independent-project-audit: To do 35 parts a-c; search budgets count
  deterministic work units, clock cutoffs and AI set-order ties removed. Shared AI/cosmetic
  RNG stream replay coupling documented and deferred per owner choice.
- 2026-12-10, copilot/independent-project-audit: To do 34; exact VP-per-firepower movement
  scoring completed, including easy candidates, shared/carried plans and strategy horizons.
- 2026-12-10, copilot/independent-project-audit: To do 37; cowardly AI disengagement follow-ups
  hardened, including state-pure escort-squadron off-table caching.
- 2026-12-11, copilot/independent-project-audit: To do 21's human-seat replay follow-up; added
  an IGOUGO human-vs-AI golden and preserved the original seat configuration during replay.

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
