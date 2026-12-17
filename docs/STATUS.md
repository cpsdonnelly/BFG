# Session status and history

## 2026-12-17 (claude/battlefleet-gothic-simulator-3sUkl): the owner's 3 Dec answers and 17 Dec rulings

- Recorded: docs/RULINGS.md "Owner rulings (2026-12-17)", with a correction to the 3 Dec record (it
  listed several Change verdicts as confirmed). Readings R1, R3, R4, R5, R7, R8, R10 left
  UNCONFIRMED_READINGS. CLAUDE.md's Webway question closed.
- Built (engine): C1 a Rok drifting off the table disengages (and the AI prices it); C26 Tesla Pylons'
  +50% rounds up; C29 Ambush allows Brace; C45 Fleet Defence Turrets stem to stem; C47 the 15cm speed
  floor for every Speed reduction; B1 a single Fortress's charging template where its player chooses;
  B8 a Fortress crippled while charging loses the shot; C28 Domination's objective placement chosen
  off the 180 x 120cm table. Already right: A2, B13, B14, C20, C24, C41's CAP timing, C44.
- Not built: C41's first half (resilient squadrons stopping; docs/TODO.md 9).
- Tests: tests/test_rulings_2026_12_17.py; tests/test_bakka.py updated (stem to stem). Golden: only
  scenario_ambush changed (the defender may Brace in the attacker's first turn), re-recorded with
  `tools/golden.py generate --only scenario_ambush`; it replays exactly.
- The owner then asked to stop coding and write notes on ruling confusions: docs/RULING_CONFUSIONS.md
  (seven numbering schemes; the wrong 3 Dec record; reviewer verdicts vs owner rulings; two conflicts
  with the booklet change log, C3 and C4; stale notes; where rulings live; what is still open).
- Not checked: the new prompts (Blackstone template, Domination placement) in a real window.
- Owner, later the same day: keep the 2 Dec rulings on booklet-issues C3 and C4 over the booklet
  change log. Recorded in RULINGS.md, RULING_CONFUSIONS.md (section 4 resolved) and OPEN_QUESTIONS
  ("For the booklet"). No code change: the engine already follows them.

## 2026-12-13 HANDOVER (read this first): To do 7 set-up dialogs, bots' work merged, S-WR1 claimed

**Start here.** Read CLAUDE.md, then `git fetch origin` and read docs/CLAIMS.md on EVERY branch
(`origin/claude/*`, `origin/copilot/*`, `origin/main`). Work on `claude/battlefleet-gothic-simulator-3sUkl`
only. Merges to `main` are the owner's call (CLAIMS rule 4): do not push to `main` without asking.

**Repo state.** Our branch is in sync with origin. `main` contains the 2026-12-11 integration (the audit
refactors, the fan-zine bundles, the claims) and later bot pushes (R5 redraws). Pytest 2310 passed;
golden 53 of 53 replay exactly (last run on the integrated tree).

**Built this session (To do 7, set-up dialogs; every one a minimal prompt through a `GameFlow._..._hook`
method, Auto first, recorded like every hook, validated with Auto as the fallback):**
Escalating divisions and starting markers; Navigate the Storm's rifts; Destroy the Docks' satellites and
asteroid fields; the Convoy's contact markers and entry point; Surprise Attack's full-alert units;
Planetary / Craftworld patrols: the attacker's spot and the defender's facing (`deployment.place_group` applies
the facing); The Bait's reinforcements on a long edge after turn 1 (reading R52). Tests:
tests/test_set_up_choices.py. Readings R47-R52 in docs/UNCONFIRMED_READINGS.md.

**Open, for the owner (answers go in docs/OPEN_QUESTIONS.md):**
- Q8: who picks The Bait's pursued unit (the booklet doesn't say). Not built.
- Q9-Q13: the S-WR1 (Warp Rift shortlist) questions for the five scenarios: blocking set-up and end conditions.
- Hot-seat hidden information: the decoy and the human-vs-human hidden mode "wait for online play" in the
  notes; that was a label, not a recorded ruling. Hot-seat play shares one screen, so the Escalating
  divisions prompt (and any hidden choice) is visible to whoever is at the keyboard. Decide: a
  pass-the-screen step for hot-seat, or wait for online play.
- Wrongly pushed to `main`: `f0327bf` (the S-WR1 claim). Revert it on `main` if the owner wants; it is harmless.
- R51: the window's rotation has no effect on a patrol once its facing is set (a window limitation).

**Not checked:** the set-up dialogs have never been driven in the real Tk window (only the GUI sweep, which
passes); `tools/refactor_check.sh` (16 games) was not run after the integration; the Parol's Bait long-edge rule
(only The Bait's text has it).

**Claims (ours, on our branch):** To do 7 active (remaining: Q8 and the blocked items in docs/TODO.md 7).
S-WR1 build active, blocked on Q9-Q13 (not built). To do 9, 4/5, 33: next.

**Other bots (as of this handover):**
- `copilot/independent-project-audit`: To do 18 still marked active, but its TODO says nothing is open. Stale;
  it should be released. Its 49 commits (refactors, human-seat golden) are merged.
- `copilot/scenario-audit`: S-SH2 ship sweep in progress by another worker ("Copilot (onepangaean)"); leave it.
- `claude/blissful-meitner-4kdr30`: R4 map redraw active; R5 released on `main`.
- Unclaimed build-stage bundles (extracted, waiting for a simulator session): S-WR2, S-WR3, S-DD, S-NS, S-TP,
  S-MA, S-MB, S-IW, S-DG, S-SH. Take one with the owner's go-ahead and claim it before starting.

**Environment notes.** Default `python3` has no tkinter: use `/usr/bin/python3.12` under `xvfb-run -a`.
Spectator GUI checks take a difficulty argument (`normal`). Pytest takes about 2 minutes, golden verify a few.
A leftover git worktree from an earlier session is at `/tmp/claude-0/-home-user-BFG/0df8a3c8-e094-59d7-8dc2-e2ee0d45ae32/scratchpad/wt13`
(detached HEAD, not ours to delete without checking).

## 2026-12-11 (integration to main): the bots' branches merged, checked

- Merged into `main`: `copilot/independent-project-audit` (the refactors to 18, 19, 21, 34, 37; the
  human-seat golden), `copilot/scenario-audit` (the extracted fan-zine bundles under scenarios/fanzine/)
  and `claude/blissful-meitner-4kdr30` (claims only; already contained). The two claims tables and the
  status file had conflicts; both sides were kept, and the stale "7, 9, 24" rows dropped.
- Brief check on the merged code: `pytest -q` 2310 passed; `tools/golden.py verify` 53 of 53 replay
  exactly; one seeded AI game with `--replay-check` replays the same (284 rolls); flake8 (E9,F) clean on
  src/; every relative import in src/ resolves (under /usr/bin/python3.12: only the browser-only `js`
  module in web_api.py, which is on hold); no function removed by the refactor is still referenced
  (`_NodeCount` was the only one, private); all 59 tools/gui_checks scripts run under xvfb (the two
  spectators need a difficulty argument: `normal`).
- Not checked: the real windows by hand; the refactor was not compared game-by-game beyond the golden set
  (tools/refactor_check.sh, 16 games, was not run).

## 2026-12-11 (claude/battlefleet-gothic-simulator-3sUkl, later still 6): To do 7, The Bait's reinforcements

- After turn 1 the Bait's reinforcing groups can enter on a long edge, 0, half or the full reach from
  their short edge (reach 30cm per turn after the first; reading R52). `scenarios.bait_long_edge_options`,
  `place_arrival_long`, `bait_arrival_spot`; the window's `GameFlow._bait_arrival_hook` (index 0 = the
  usual short edge; AI and Auto take it). Turn 1 has no choice.
- Tests: tests/test_set_up_choices.py. pytest 2286 passed; 52 of 52 golden games replay exactly. Not
  checked in a real window.
- Still open in To do 7: The Bait's pursued unit (OPEN_QUESTIONS Q8, the booklet doesn't say who picks)
  and the blocked items.

## 2026-12-11 (claude/battlefleet-gothic-simulator-3sUkl, later still 5): To do 7, the patrols' facing

- The defender picks the facing (eight headings, Auto = towards the enemy) of every Planetary /
  Craftworld patrol group at set-up (`planet_scenarios.choose_patrol_facings`; Craftworld too).
  `scenarios.group_facing` looks it up by the group's key and `DeploymentState.place_group` applies it,
  so every placement path takes it (window, Auto-Place, AI). Reading R51: the window's rotation has no
  effect on a set patrol.
- Tests: tests/test_set_up_choices.py (35). pytest 2283 passed; 52 of 52 golden games replay exactly.
  Not checked in a real window.

## 2026-12-11 (claude/battlefleet-gothic-simulator-3sUkl, later still 4): To do 7, the attacker's patrol spots

- Planetary Assault and Craftworld Assault: the attacker picks a spot for each patrol group it
  places (`planet_scenarios.choose_patrol_anchors`, `patrol_anchor_spots`, `_patrol_anchor_hook`;
  Craftworld uses the same). The group's members keep the automatic column's spacing around the
  spot (`patrol_offsets`); the legal check is the booklet's 30cm from every edge and out of the
  phenomena (reading R50). Auto keeps the column; the AI always gets Auto.
- Not built: the defender's facing of each patrol (booklet: "facing a direction of the defender's
  choice, regardless of who placed them"). Deployment headings come from `deployment.group_headings`
  by the group's centre only, so the facing needs the group's key there; it's the next step.
- Tests: tests/test_set_up_choices.py (32 tests). pytest 2280 passed; 52 of 52 golden games replay
  exactly. Not checked in a real window.

## 2026-12-11 (claude/battlefleet-gothic-simulator-3sUkl, later still 3): To do 7, the set-up dialogs

- Built (each a minimal prompt through a `GameFlow._..._hook` method, Auto first, recorded like
  every hook, validated with Auto as the fallback): Destroy the Docks' asteroid fields
  (`destroy_docks.field_spots` / `field_choice`, the attacker first); the Convoy's contact markers
  (the attacker's, `convoy_narrative.marker_candidates` / `marker_choice`) and the defender's entry
  point (`entry_choice`); Surprise Attack's full-alert units (`scenarios.alert_units`, the
  defender's D3; Auto keeps the old ordering, ties in fleet order, so Auto is unchanged).
- Readings R47 to R49 (docs/UNCONFIRMED_READINGS.md). Question Q8 (docs/OPEN_QUESTIONS.md): who
  picks The Bait's pursued unit; the booklet doesn't say.
- Not built, and why: attacker-placed Planetary Assault / Craftworld patrols need the deployment
  screen to let the attacker place the defender's ships (a window change, not a set-up dialog);
  the reinforcements' choice after turn 1 (not yet looked at); the rest of To do 7's list are
  blocked or belong to the AI.
- Tests: tests/test_set_up_choices.py (about 30 tests). pytest 2275 passed; 52 of 52 golden games
  replay exactly. Not checked in a real window.

## 2026-12-11 (claude/battlefleet-gothic-simulator-3sUkl, later still 2): To do 7, Escalating starting markers

- A human places the starting contact marker: one of six spread-out legal spots (30cm from
  every edge, 60cm from the enemy's marker; `escalating.start_candidates`), or Auto, which keeps the
  dice roll as before (`escalating.choose_start`, `GameFlow._marker_choice_hook`). A human's pick
  rolls no marker dice, so the dice stream differs only for that choice, and replays read the
  recorded answer.
- Tests: tests/test_set_up_choices.py. pytest 2265 passed; 52 of 52 golden games replay exactly.
  Not checked in a real window.

## 2026-12-11 (claude/battlefleet-gothic-simulator-3sUkl, later still): To do 7, Destroy the Docks' satellites

- The defender's eight satellites are chosen by a human, one slot at a time, from the three
  types (the booklet's "any mix"); "Auto" keeps the mix this module used before. Through
  `destroy_docks.satellite_choice` and `GameFlow._satellite_choice_hook` (recorded like every
  hook). A value that isn't one of the three types is Auto.
- Not done: the fields and the placement of satellites (automatic, as before).
- Tests: tests/test_set_up_choices.py. pytest 2261 passed; 52 of 52 golden games replay exactly.
  Not checked in a real window.

## 2026-12-11 (claude/battlefleet-gothic-simulator-3sUkl, later): To do 7, Navigate the Storm's rifts

- A human places each warp rift by picking one of six legal spots (the best first, each at
  least 10cm from the others): `navigate_storm.candidate_spots` / `choose_spot`, through
  `GameFlow._rift_choice_hook` (Auto = the AI's best spot). Scoring moved to `_scored_spots`,
  shared by the AI's `rift_spot`, so both use one set of legality rules.
- Tests: tests/test_set_up_choices.py (divisions and rifts). pytest 2259 passed; 52 of 52
  golden games replay exactly (incl. both storm games). Not checked in a real window (same
  prompt as the other choices).

## 2026-12-11 (claude/battlefleet-gothic-simulator-3sUkl): To do 7, Escalating divisions

- A human chooses Escalating Engagement's divisions at set-up: "Auto" (the AI's split), or
  the number of divisions (1 to 5) and then the division of each unit, dearest first. Minimal
  Tk prompts through `GameFlow._division_choice_hook` (recorded like every `_hook`, so replays
  read the answer back). `escalating.choose_divisions` validates it (`division_errors`: every
  unit once, 1-5 divisions, none empty); a bad split falls back to Auto. The AI is never asked.
- Open in To do 7: the starting markers are still placed automatically (the booklet's
  placement; reading kept), and the other set-up dialogs listed in docs/TODO.md 7.
- Tests: tests/test_escalating_divisions.py (12 with the Escalating tests); pytest 2256 passed.
  Full golden verify (2026-12-11): 52 of 52 replay exactly.
- Not run: a real Tk window (the prompt is the same `choose` every edge choice uses; a
  xvfb check is still worth doing before the merge).

## 2026-12-10 (claude/battlefleet-gothic-simulator-3sUkl, later still): To do 24, detachments

- The AI list builder now takes a joining fleet detachment (`ListBuilder._pick_detachment`,
  half the builds, logged; `DETACHMENT_CHANCE`). The Inquisitorial Fleet Detachment gets its
  1-3 Inquisitors (one, a non-Lord, placed before the fill: `_add_inquisitors`, the points
  kept back by `_reserve`); the Rogue Trader Fleet Detachment gets its Rogue Trader as the
  fleet commander, who also counts as the joined fleet's required commander (booklet, 05
  Fleet Detachment; the validator now counts him in `fleet_lists.fleet_list_errors`).
- Repair can drop ships, so a valid fleet is refilled once after repair (kept only if still
  valid). Attempts prefer the valid fleet with the fewest points unspent (a valid build within
  50 points of full stops the attempts). A build that stays invalid with a detachment is retried
  without one (`build` / `_attempts`).
- The commander step no longer shares a ship with an option it conflicts with (`ship_option_errors`).
- Sweep, every fleet list at 1000pts, seeds 1-2: 0 invalid builds (baseline also 0); 17 of 56
  take a detachment; mean 995 pts (baseline 966); 0 under 900 (baseline 5). Dominion, 30 seeds:
  0 invalid (baseline 0).
- Tests: pytest 2248 passed. The carrier-heavy test now pins "no detachment": its seed's fleet
  changed with the detachment branch, and the Emperor build is unchanged without one.
- Not done: detachments in the window (the demo's builder button, To do 26); the Wolf-Pack
  Warrant gap for a Space Marine pirate captain (entry below; still a design call).
- Golden games run 2026-12-11 (`tools/golden.py verify`): 52 of 52 replay exactly, after the
  validator change (fleets with a Rogue Trader detachment and no own commander).

## 2026-12-10 (claude/battlefleet-gothic-simulator-3sUkl, later): To do 24, Rogue Trader lists build

- Fixed: the AI list builder never took the Warrant of Trade origin, so every Rogue Trader
  force it built broke `fortune.fortune_errors` (rt_expedition and most of rt_wolf_pack).
  `ListBuilder._add_warrant` now picks one (free, random among the options the ship's checks
  accept) on the commander's ship, right after the commander option. Test added in
  tests/test_list_builder.py. 1000pts: both lists build clean for seeds 1-4.
- Still open (To do 24): Wolf-Pack at 1500pts, seed 2, still misses the Warrant. The pirate
  Captain there sits on a Space Marine Strike Cruiser entry; `fortune.warrant_options` offers the
  Warrant only to ships whose own entry is Rogue Traders, and the catalog attaches options per
  entry, not per fleet list. Fix needs a decision (offer the Warrant on any commander ship of an
  RT list, which touches the catalog, the window and the fleet builder). The same gap blocks a
  human player from taking it there.
- Also open: `ListBuilder._moves` builds trial fleets with `_add_commander(log=False)`; a kept
  trial's commander and Warrant picks are never logged (To do 31). Pre-existing for the commander.
- Tests: pytest 2245 passed; flake8 E9,F clean. No golden run (no rules change to games).

## 2026-12-11: To do 18 movement-distance validation helper

- Extracted the final speed, minimum-movement, and under-5cm defense checks from
  `_validate_movement` into `_validate_movement_distance`, preserving existing messages and
  exact distance thresholds.
- Consolidated the two turn-completion checks in `_finalize_turn`, preserving angle tolerance,
  error text and turn counts.
- Extracted the turn-start checks into `_turn_start_error`, preserving the precedence of turn
  limits, order restrictions and minimum-distance errors.
- Validation: 2,267 tests passed, source lint passed, and whitespace checks passed.

## 2026-12-11: To do 18 produced special-rule coverage

- Added the reverse check to `tests/test_special_rule_tags.py`: every special-rule tag
  exposed by the ship catalog or its upgrades must have an engine-code reference, including
  parser and prefix-based readers. Ten current upgrade tags have no reader and are explicitly
  tracked rather than given guessed behavior.
- Validation: 2,267 tests passed, source lint passed, and whitespace checks passed.

## 2026-12-11: To do 18 ordnance contact helpers

- Extracted the optional blast-marker / Miasma ordnance-loss pass from
  `_resolve_ship_contacts` into `_remove_blast_contact_ordnance`; it preserves wave-level
  rolls, removals, and log ordering.
- Extracted the s.28 turret-defence choice and ship refresh into `_choose_turret_defence`.
- Extracted CAP and turret resolution against incoming attack-craft waves into
  `_resolve_attack_craft_waves`, preserving wave plans and spent-marker handling.
- Extracted per-salvo torpedo contact resolution into `_resolve_torpedo_contact`, retaining
  first-contact ordering, attack state, and carry-through behavior.
- Extracted bomber attacks against their wave's assigned ship into
  `_resolve_bomber_contact`.
- Extracted minefield detonation and its first eligible ship contact into
  `_resolve_mine_field_contact`.
- Extracted assault-boat raid resolution into `_resolve_assault_boat_contact`, preserving the
  optional hit-and-run gate and wave target.
- Validation: 2,266 tests passed, source lint passed, and whitespace checks passed.

## 2026-12-11: To do 18 damage resolution helper

- Extracted shield bypass, overloaded capacitor discards, and shield absorption from
  `_apply_damage` into `_resolve_shield_hits`; hit counts, roll order, logs, and summary
  fields are preserved.
- Extracted reactive hull, bonded exo-plating, Foresight, and Brace saves into
  `_resolve_damage_saves`, preserving their order and the reported save count.
- Extracted hulks' catastrophic-damage re-resolution into `_apply_hulk_damage`, preserving
  the hulk branch's handling of zero and positive hull damage.
- Extracted ship hull hit application, critical effects, destruction, and crippling into
  `_apply_ship_hull_damage`.
- Validation: 2,266 tests passed, source lint passed, and whitespace checks passed.

## 2026-12-11: To do 18 movement validation helper

- Extracted the early Space Hulk and free-direction movement-sequence restrictions from
  `validate_movement` into `_special_move_sequence_error`; validation order and messages
  are preserved.
- Validation: 2,266 tests passed, source lint passed, and whitespace checks passed.

## 2026-12-11: To do 19 Tyranid next-turn instinct valuation

- `_move_score` now discounts an uncontrolled Tyranid ship's next-turn free-move versus
  Instinctive Behaviour gain at the candidate end position. Synapse creatures and controlled
  units add no term; the calculation reuses existing exact candidate scoring and phase
  discounts.
- Validation: 2,266 tests passed, source lint passed, and the seeded replay matched exactly
  (284 rolls).

## 2026-12-11: To do 18 move-score helper module

- Moved the firepower-unit conversion helpers into `ai_move_score.py`; `ai_player` continues
  to expose the same helper names for existing callers.
- Validation: 2,265 tests passed, source lint passed, and the seeded replay matched (284 rolls).

## 2026-12-11: To do 18 move score terms

- `_move_score` now records its contributions in order and accumulates them without changing
  their evaluation or addition order.
- Validation: 2,265 tests passed; source lint passed; seeded game and replay matched (284 rolls).

## 2026-12-11: To do 18 critical-entry conditional effect

- Bridge Smashed entries now carry the normal Leadership loss and Demiurg damage alternative.
- Validation: 2,265 tests passed; source lint passed.

## 2026-12-11: To do 18 critical-entry commander effect

- Critical-table entries that kill the commander now carry `commander_slain`; the shared
  effect handler applies the entry metadata.
- Validation: 2,264 tests passed; source lint passed.

## 2026-12-11: To do 18 critical-entry rule removal

- Eldar Field Generators and Dark Eldar / Tormentor Shadowfield entries now carry the
  special rule removed by the critical effect.
- Validation: 2,263 tests passed; source lint passed.

## 2026-12-11: To do 18 scenario end-check dispatch

- `scenario.check_scenario_end`'s mode ladder is now the table `SCENARIO_END_CHECKS` (one function per mode); bodies moved unchanged. First step of the `ScenarioDef` registry; the ladders in `game_panel`, `board_view`, `end_phase_panel`, `disengage` and `ai_player` remain.
- Validation: 2261 tests passed.

## 2026-12-11: To do 18 critical-entry leadership effects

- Eldar Infinity Circuit and Dark Eldar Control Circuit entries now carry their Leadership
  loss in `ld_loss`; the shared critical-effect handler applies that table data.
- Validation: 2,262 tests passed and source lint passed. `tools/refactor_check.sh` completed,
  but its hashes are not reproducible because the runner leaves AI choices unseeded.

## 2026-12-11: To do 18 special-rule tag test

- `tests/test_special_rule_tags.py`: every tag tested with `"tag" in ship.special_rules` must appear elsewhere in `src/` or the data (so something produces it). Only `gate_reserve` (set through `scenario_state` for now) is allowed. The reverse direction (produced, never checked) is not tested: the tags are also read by the AI and the UI by other patterns.
- Validation: 2259 tests passed.

## 2026-12-11: To do 18 critical table dispatch

- Replaced the critical-table tag if-chain with an ordered dispatch table, preserving the
  existing precedence when multiple tags are present.
- Validation: 2,260 tests passed and source lint passed. The refactor-check output was
  inconclusive because repeated runs of the same source produce different hashes with
  unseeded AI choices.

## 2026-12-11: To do 18 campaign hull repair rules

- Moved the campaign hull-repair eligibility check into `campaign.hull_repair_possible`, shared
  by the repair action and UI; repair costs now display and apply from `CampaignState`.
- Validation: 2259 tests passed; `flake8 --select=E9,F src/` passed; the real repair dialog
  under Xvfb repaired 3/8 HP to the 4/8 cripple threshold and spent 10 points.

## 2026-12-11: To do 18 asteroid-field fire strength

- Removed UI-side asteroid-field halving before combat resolution. The combat engine already
  applies the rule per weapon, so the duplicate halving made strength 6 resolve as 2 instead
  of 3; launch dialogs still label the half-strength restriction.
- Added an action-level regression test for firing at a squadron inside the field.
- Validation: 2258 tests passed; `flake8 --select=E9,F src/` passed; the real fire dialog under
  Xvfb resolved an FP6 battery at FP3.

## 2026-12-11: To do 18 ordnance launch previews

- Ordnance launch previews and combined strength now use the engine's torpedo, mine, and
  bay launch calculations, including the shared armament-halved rule.
- Validation: 2257 tests passed; `flake8 --select=E9,F src/` passed.

## 2026-12-11: To do 21 human-seat replay coverage

- Added `golden/human_igougo.json.gz`, a scripted human-vs-AI game that records a human
  movement action and an unanswered-movement prompt; replay preserves the recorded AI/human
  configuration while executing each seat from its recorded events.
- Added a regression test for the golden's human action and prompt. The focused golden replay
  matches all four phase checkpoints and the final state exactly.
- Validation: 2255 tests passed; `flake8 --select=E9,F` passed for changed Python files;
  focused golden verification matched 4 phase checkpoints and 2 rolls.

## 2026-12-11: To do 18 special-order rule dispatch

- Centralized the existing Eldar MMS and Necron special-order restrictions in
  `src/order_rules.py`; the controller and faction helpers now share the same eligibility
  logic and error reasons.
- Added focused coverage for both controller rejection paths and the Necron Tomb Complex
  exception.
- Validation: 2256 tests passed; `flake8 --select=E9,F` passed; all 16 refactor-check game
  hashes matched the baseline at `5799bcf`.

## 2026-12-10 (latest) handoff for the next session: magno-tracktor beam and list-builder reserves

**Start here.** Read CLAUDE.md, docs/CLAIMS.md, then this entry. Built this session (all pushed, merged to `main`):
- To do 32's Ork magno-tracktor beam: done (details in the next entry). Not exercised in a golden game or a window yet: run `tools/golden.py verify` and one GUI move with an Ork fleet taking the option before relying on it.
- To do 24's reserves: `list_builder.ListBuilder._add_reserves` (s.4 quota, `RESERVE_CHANCE` 0.5). Sweep (every list, 1500pts, 3 seeds): no new invalid builds; `rt_expedition` and `rt_wolf_pack` fail to build a valid fleet with or without reserves (a likely small fix). Reserve ships take options only from the joined list (the booklet also allows their own list's refits).
- Tests: `pytest -q` 2243 pass. No seeded replay-check game or golden run this session.

**Next, in order** (non-AI first): To do 24's detachments and the two failing lists; To do 7's set-up dialogs (minimal Tk) and gaps; then 9; then the AI items (33, 34 is claimed by `copilot/independent-project-audit`). Fixed by the owner: Rust port (20), online play (23), ML AI (12, 1). Claim the task in docs/CLAIMS.md first.

## 2026-12-10 (claude/battlefleet-gothic-simulator-3sUkl): Ork magno-tracktor beam

Option in `booklet_options.ork_profile_options`; `orks.magno_stop` (called from `actions.apply_move`) cuts a validated move at the first enemy base the path touches and `declare_boarding` follows. Default choice: expected VP of the boarding less the fire given up, above 0 (`ai_hazards.boarding_gain`; no dice, so replays stay exact). A human is asked whether to stop (`GameContext.magno_choice`); the decision is kept in the move's record. Full pytest passes (2242); golden games not rerun (no fleet uses the option yet).

## 2026-12-10: strategy planner easy-AI follow-up

- Claimed To do 34 and added strategy first moves to the easy AI's greedy candidate set.
  Very easy remains unchanged. Added a focused strategy test.
- Added real-turn strategy carry-over and shared simulated plans for squadron mates.
- Added three-turn horizons for flank and kite strategies; closer strategies remain at two.
- Validation: 2249 tests passed; `git diff --check` passed; one seeded AI game and replay
  matched exactly (219 rolls).

## 2026-12-10: To do 34 exact VP move scoring

- Removed the one-VP-per-hit floor from VP-to-firepower movement terms. The move score now
  converts with exact `FP_HITS * value_per_hit`; zero-value hits contribute zero rather than
  inventing a firepower unit.
- Validation: 2253 tests passed; `flake8 --select=E9,F src/` passed; seeded seed-1
  replay matched exactly (284 rolls).

## 2026-12-10: To do 37 cowardly AI hardening

- Claimed and completed the remaining cowardly-AI follow-up: off-table squadron values now
  use a full game-state cache stamp, preventing stale results after mate damage.
- Added a focused regression test for mate-damage cache invalidation.
- Validation: 2254 tests passed; `flake8 --select=E9,F src/` passed; seeded seed-1 replay
  matched exactly (284 rolls).


## 2026-12-10: independent code audit and To do 35

- Read all repository Markdown before reviewing the implementation. The independent audit
  report is `docs/INDEPENDENT_CODE_AUDIT_2026-12-10.md`; phase undo now restores the
  game-scoped non-dice RNG cursor.
- To do 35 (owner-approved parts a-c): removed wall-clock minimax cutoffs, replaced turn
  nodes with deterministic work units, and fixed AI tie/iteration choices that depended on
  hash-set order. Updated `docs/AI_DESIGN.md` and `docs/AI_DECIDES.md`.
- Validation: 2243 tests passed; the seeded AI game and replay check matched exactly (310
  rolls); `flake8 --select=E9,F src/` passed.
- Per owner choice, the shared AI/cosmetic RNG stream replay compatibility issue is documented
  but deferred. Current next work remains Claude's claimed To do 7/9/32/24 items.



## 2026-12-10 (latest): handoff - To do 21 done, small non-AI gaps, window panels

**Start here (next session).** Read CLAUDE.md, then this entry, docs/CLAIMS.md, docs/TODO.md.
Owner wants non-AI tasks before AI tweaking. Shelve anything needing the owner's input into
docs/UNCONFIRMED_READINGS.md (built readings, R1-R46 now) or docs/OPEN_QUESTIONS.md (Q1-Q6).

Done since 2026-12-09:
- **To do 13 (AA order systems):** comparisons in docs/measurements/aa_order_systems_2026-12-09.md
  (Space Marines v Tyranids / Orks, 20 games a cell; AA tilts to the faster fleet; the owner's
  "delayed damage" experiment, an AA setting, all damage in the end phase between two repair
  steps; AA now always has two repair steps). The Ork tilt and cowardly Eldar: To do 37 (AI).
- **To do 7:** Orbit Lost, barrage bombs' assault points, Snakebites' bombardment point,
  Planetary Assault patrols placed by the attacker, Fleet Engagement's alternating
  deployment, The Gauntlet's Running Battle (mode `gauntlet_running`), the Decoy / Mimic Drive
  (src/decoy.py: per-thread viewer; the AI sees the disguise, rules use the real ship). Fixed:
  The Gauntlet's convoy never deployed (a fleet with nothing to deploy stalled the AI
  deployment).
- **To do 21 (replay standard) done:** docs/RECORD_FORMAT.md; src/game_record.py
  (`headless_runner --record`), src/replay_verify.py + tools/replay_verify.py (no AI consulted,
  `replay.NO_AI`), AA replays (`replay.AAReplaySeat`), flow decisions and every GameState hook
  recorded (`recorder.decide`, `recorded_hook`), tests/test_game_record.py, the 52 golden games
  (tools/golden.py, golden/; all replay exactly). Many recording gaps fixed (see commits).
  Behaviour change: AI ships Brace vs rams / use Ld re-rolls on the expert's worker thread too.
- **To do 17 done:** the window saves a game record at game over (saves/records/);
  tools/replay_viewer.py (minimal Tk); random maps use the recorded dice.
- **Others:** To do 15 and 36 done; Ork soopa boostas, zzapp gunz swaps, grabbin' klaws; the
  Rogue Trader on the dearest man o' war; Q6 (secondary commanders at deployment) asked.
- **Window (owner):** side panel hides (F9), every pop-up has a "Hide" button to a tab
  (src/tk_peek.py), the viewer's controls are a slim bar. Rule in docs/RULINGS.md.

Next (owner's order, non-AI first): To do 7's set-up dialogs (minimal Tk, with the hide
button), the Ork magno-tracktor beam, To do 24's reserves / detachments; then the Rust port
(To do 20: replay reader first, then the engine to golden parity). AI work after: To do 37,
33, 34. Testing: one pytest run per slice; `tools/golden.py verify` (~15 min) after a rules
change; ordnance sweep after ordnance changes; GUI checks with /usr/bin/python3.12 under xvfb.

## 2026-12-09: To do 5 nearly done

- Built (tests; seeded check games replay exactly): every Appendix 2 refit (Jink Engines,
  Evasive Jets, Gravity Anchor included); Reload Ordnance while haunting; Rogue Trader Fortune
  (Warrant of Trade, rating, every cost), a Detachment's men o' war counted in the joined fleet
  by chassis, the pirate strike cruiser's refits, Wolf-Pack pirate escorts under the convoy-ship
  rules; the Planet Killer exterminating planets (and its Exterminator nomination fixed: it
  had looked for "Planet Killer", not "The Planet Killer"; Abaddon's must-ride check too); the
  Blackstones' combined Super Mega-Death Shot and the shot in Exterminatus; the Kroot
  Warsphere's landing. 2210 tests.
- Later the same day: the AI orbiting a friendly space hulk; star forts' re-rolls (and the
  commander aboard), docking (halt, Burn Retros, the piers' repairs and reloads) and the
  basilica under every quadrant's orders. 2214 tests.
- Left in To do 5, all waiting on the owner (docs/OPEN_QUESTIONS.md): ground facilities and the
  Tomb Complex's craft, a star fort boarding ships, a Ramilies replacing a planet. To do 4: the
  radical Ordo Xenos's xenos reserve (fleet-builder reserve lists), daemonhosts (no cost).
  Next in the agreed order: To do 13 (a small comparison of the AA order systems).

## 2026-12-08: To do 4 nearly done

- Built (each with tests; seeded check games replay exactly): Ork Mob Rule and clan
  authority over further ships (Big / Mega Boss slots, no mixed-clan squadrons, re-rolls only
  within a clan); the Berzerker Tide's extra attack craft; Mark of Chaos Undivided before plain
  Leadership tests; Abaddon's "You Have Failed Me" (`src/abaddon.py`); Lord Admiral Rath (the
  Pride of Bakka's random refits, bought re-rolls, battleship, 1500pts) with the Imperial Ship
  and Weapon Refit effects (`src/refits.py`); Kor'O'Mesme's Superior Pilots and Logic Engines;
  the Dominus Astra and the Se'arle O'Mesme; the Inquisition's Secret Ploys per Ordo,
  gun-cutter swap, radical Hereticus Purgator and Malleus Marks; the AI's Mob Rule pass
  chances and its re-rolls weighing Abaddon's wrath. Daemonship fixes (spectral ships don't
  repair or burn; edge-to-edge aura and reach; a capital-ship anchor). The headless runner now
  makes the window's pre-battle rolls (torpedo types, Vault of Technology, Rath, the Purgator's
  -2 Ld: `fleet_loader.pre_battle_rolls`). 2188 tests.
- New readings for the owner: docs/OPEN_QUESTIONS.md (the Tide's extra craft, Abaddon's wrath,
  the radical Inquisitors' costs).
- Also (later the same day): Appendix 2's Engine and Xenos refits (all but Evasive Jets,
  Gravity Anchor, Jink Engines) and buying them: Man O' War (two), Carrack (one), Xenos
  Cutters (one of 10pts or less), the radical Ordo Xenos (one Xenos refit). 2192 tests.
- Left in To do 4: the radical Ordo Xenos's xenos reserves; Malleus daemonhosts (no cost in
  the booklet). To do 5: the three engine refits above, and the other leftovers in TODO.md 5.
  Then To do 13.

## 2026-12-04: the Ramilies Star Fort and the Fortress-Monastery (To do 5)

- Both playable (`src/star_forts.py`): four quadrant ships plus the basilica, split at the
  start of the game; facing for attacks, ordnance, teleports and area effects; blast markers
  on a quadrant and its neighbours; the quadrant crit table and the station catastrophe;
  rotation (an option); neighbour-only massed turrets; only space hulks board them; 0-1 in
  every Navy / Space Marine list (2000+pts). Also new: s.36's D6 blast markers cleared from
  each stationary defence's base. 2143 tests; check games (Ramilies IGOUGO and AA,
  Fortress-Monastery): replays exact. Leftovers in docs/TODO.md 5.
- Correction: the Rogue Trader refit tables are in Appendix 2 (only their effects aren't
  built); the open question was withdrawn.
- Next: To do 4 (daemonships, Ordos, Inquisitors, Veteran Bond-Captains; audit its text
  against the code first), or Appendix 2's refits if the owner prefers.

## 2026-12-03: more of To do 5

- Built: the Planet Killer's recharge malfunction (doubles on the Reload Ordnance dice), the
  Fra'al Battlecruiser (Ether Cannon, battleship turns, flees when crippled), the Pthuxutl
  disruptor cannon (a 6+ shot at incoming ordnance), the Stryxis Caravan Vessel (Rok rules,
  Ghost-Light weapons), the Fire Ship (detonation, AI move term), Terminus Est (Hives of Nurgle
  markers, Miasma) and the Rogue Trader Man O' War configuration (options, list sections by
  chassis). Each with tests and a seeded check game (replays exact). 2135 tests pass.
- Blocked on missing rules (docs/OPEN_QUESTIONS.md): ground facilities (Necron Pylon, Tomb
  Complex, Air Base, Defence Laser Silo, Missile Silo). (Correction: the Rogue Trader refit
  tables are in Appendix 2; only their effects are unbuilt, docs/TODO.md 5.)
- Next in To do 5: the Ramilies Star Fort and the Fortress-Monastery (quadrants: separate
  damage, their crit tables, split orders, rotation, docking, boarding), a large job for a
  fresh session; then To do 4. The remaining unsupported units are only those, the ground
  facilities and the Tomb Complex's craft.

## 2026-12-03: owner review of the open questions

- The review's verdicts are in docs/RULINGS.md ("Owner review of the open questions");
  docs/OPEN_QUESTIONS.md now holds only what is still open plus the list of changes.
- Blackstone shot reworked: direction chosen when it fires (AI: the best line then); the
  charging template sits on the fortress (single-fortress placement pending the owner);
  ordnance meets it anywhere along its move. Check games IGOUGO and AA: replays exact, the
  shots now hit.
- Built from the review: the defender's edge choice (Rescue, Line Breaker, Alien
  Intervention), Cruiser Clash's alternating deployment, the Dying Race's flight target, and
  the deployment fix (bases never overlap; every booklet scenario now deploys cleanly over 3
  seeds and both sides, 59 failures before). C18 was already built. 2102 tests pass; seeded
  check games replay exactly.
- Still open for the owner: docs/OPEN_QUESTIONS.md (A1, A2, B1 placement, B8, B13, B14,
  C26, C29, the new squadron reading). Next: back to To do 5 (the Necron Pylon).

## 2026-12-03: Nicassar Caravan and Rig, Activated Blackstone (To do 5)

- The Nicassar Caravan plays (exactly 10cm in any direction, chosen as a turn before it
  moves; never slowed; no AAF / Burn Retros / CtNH; Distributed Systems like a Rok), the Rig
  as an immobile defence, Natural Spacefarers (+1 Ld, max 10) for every Nicassar unit. The AI
  no longer picks orders a Rok, hulk or Caravan can't use. Readings in docs/RULINGS.md.
  2087 tests pass; seeded check game (Tau + Caravan + Rig vs Orks, seed 1): replay exact.
- The Activated Blackstone Fortress plays (up to 10cm any direction, no special orders,
  other Ld tests passed, no crew, warp cannons past shields and every special defence but
  Brace); not its Super Mega-Death Shot. 2091 tests pass; check game Gothic + Blackstone vs
  Necrons (seed 1): replay exact.
- The Super Mega-Death Shot (`src/blackstone.py`): charge two turns with its direction set,
  fire in the third; the swept template, centre hole, escorts / ordnance destroyed while
  charging, capital ships disrupting; prompts, AI, board drawing. 2098 tests; seeded games
  Gothic + Blackstone vs Orks in IGOUGO and AA: replays exact. Readings to confirm in
  docs/RULINGS.md ("Activated Blackstone Fortress"). Not built: combining fortresses,
  Exterminatus.
- Next in To do 5: the Necron Pylon, the Tomb Complex's
  craft, the Planet Killer's reload malfunction, fortress and single-ship weapons; then 4.

## Handoff, 2026-12-03 late (read this first; end of a long session)

State: branch claude/battlefleet-gothic-simulator-3sUkl, everything committed and pushed,
2082 tests pass, booklet export 19 (update 63). Active claim: To do 4 and 5 (docs/CLAIMS.md).
To do 14 is closed (small leftovers in docs/TODO.md 14). Owner rulings from this session are
the newest sections of docs/RULINGS.md (read them before touching those areas):
- Dark Eldar shadowfields: tracking marks off by default; Remastered's saves (teleports, one
  save vs a ram / boarding attempt replacing XR's +2D6 ram dice, a save per nova cannon hit
  replacing the extra scatter, every strength weapon and raid, a blast marker per save),
  each a switch. Dark Eldar bombers re-roll attacks like Eldar.
- Eldar and Dark Eldar fighters: MMS 4+ save once per enemy wave; fighters take turns.
- Seer Council Foresight ("re-roll criticals" = re-roll a crit die that scores).
- Own hulks: only Necrons and Mechanicus fire on their own side's hulks, each only at its own
  kind's; every faction may fire on enemy hulks.
- Space hulk crits: lances only in high-energy systems (1-2), never weapons clusters (3-4).
- No guessed AI weights (owner): the weapons-cluster pick is computed from threat values.

Built this session for To do 4 / 5 (details in the dated sections below and TODO_DONE.md 5):
Ork Roks and Kroot Warspheres (src/roks.py, the Warsphere's scalable hits), Space Hulks
Chaos and Ork (src/space_hulks.py: movement, orders, crit table, catastrophic -> asteroid
field / warp rift that catches ships, fleet rules, Ork commanders, own gravity well and
orbits), the Big Mek's hit restore (every ship), high orbit free turns for every ship and
the AI using them (movement.free_orbit_turn, AIPlayer._with_orbit_turns).

Open questions for the owner (also in the dated sections): the Ork Hulk's "Default Leadership
6" read as fixed Ld 6; the Mechanicus own-hulk rule applied to every Mechanicus ship (it sits
under Sacred Technology, whose first sentence is about reserves).

Found, not yet looked into: a seeded Planetary Assault (seed 3, owner_orks_980 attacking)
deploys a Basha Lite Kroozer 0.5cm from an Onslaught (pre-existing, same without this work).

Next (To do 5, in this order unless the owner says otherwise): the Nicassar Caravan, the
Activated Blackstone Fortress (warp cannons, movement), the Necron Pylon, the Tomb Complex's
craft, the Planet Killer's reload malfunction, fortress weapons (Ramilies, Fortress-
Monastery), single-ship weapons (Pthuxutl disruptor cannon, Fra'al ether cannon, Stryxis);
then To do 4 (daemonships, Ordos, Inquisitors, Veteran Bond-Captains; its text repeats
itself: audit it against the code first, as To do 14's was).

Working notes: build check fleets in the scratchpad by copying an owner fleet and adding
catalog ships with `to_ship_dict` (fleet_list "" to skip list checks); the headless runner
takes `--rules` lists (e.g. without celestial effects to watch a unit); `BFG_DUMP_STATE`
dumps the final state with the log for checking what a unit did.



## 2026-12-03 (later): To do 14 started

- Eldar bombers re-roll their number of attacks (MMS p.4, read through s.27's "bombers able
  to re-roll their number of attacks": 4 when suppressed, XR mode); human prompt with
  "Auto", the AI by expected VP, every AI bomber value counts it (TODO_DONE.md 14,
  `tests/test_eldar_ordnance.py`). To do 14's open list trimmed: the old MMS crit items were
  replaced by update 62's table (built), stealth in the AI was built.
- Eldar fighters (MMS p.4) and, by owner ruling, Dark Eldar Raptors: a 4+ save against each
  enemy wave met, fighters taking turns to intercept (docs/RULINGS.md, "Eldar and Dark Eldar fighters").
  Ordnance sweep 5602 cases pass.
- Owner rulings, Dark Eldar shadowfields (docs/RULINGS.md, "Dark Eldar shadowfields"): tracking marks
  off by default; Remastered's save against teleport raids and one save against a ram /
  boarding attempt, each with a switch (set-up and Advanced settings); the AI values them;
  assault-boat raid values now count the save. Seeded Dark Eldar check game: replay exact.
- Owner answers (2026-12-03): the shadowfield save replaces XR's +2D6 ram dice and the
  nova cannon's extra scatter (new switch `rule_shadowfield_nova`; reading to confirm: a save
  per nova hit); Dark Eldar bombers re-roll their attacks; the fighter readings confirmed.
- Remastered shadowfield text (owner supplied): a blast marker in contact per save, saves
  against every strength weapon (Tyranid claws / tendrils) and every raid (Necron portals,
  tendril raids), one switch `rule_shadowfield_remastered`; Armageddon Gun hits saved like
  nova. Holofields checked against the MMS text: already matching, nothing left in To do 14.
- To do 14 continued: Necron power relays crits (lightning arcs / whips can't fire into that
  arc), the starting alert's hostile specials and an early-hit fix, Eldar Kinship reserves
  2:1 with a Hero; To do 14's open list rewritten from a code audit (docs/TODO.md 14).
- Ghostships that fail a special order may only move in their following turn (MMS p.20), the
  AI pricing the risk; AA now counts down nightmare-struck ships each round (they never
  expired there).
- The AI's Eldar moves on Come to New Heading use its extra turn after the second move.
- The Seer Council's Foresight built (owner: "re-roll criticals" = re-roll a critical check
  die that scores a critical): an automatic retroactive Brace once a battle, prompt with
  "Auto", the AI by the Brace's value.
- Necron rules: conserving ships phase out instead of becoming hulks, reinforcements after the
  first game turn arrive awake, firing on own hulks after a target priority test (players
  only; the AI doesn't yet), friendly hits no longer raise the alert.
- Lightning arcs: the closest target in each of their arcs needs no target priority test
  (players may split the firepower; the AI splits by expected VP).
- Reciprocating Tesla Pylons built (+50%, equal shares per arc at each arc's closest target,
  resolved automatically in the Fire dialog and by the AI); `fire_weapons(pools=)` lets one
  attack use part of a weapon's firepower (recorded, replays exact).
- Tesla Pylons in the AI's estimates and kept out of squadron volleys; the AI shoots its own
  Necron hulks when the blast would fall among enemies (after the target priority test).
- The AI's disengage value now counts the enemy's fire moving onto the rest of the fleet
  (every faction); Necrons no longer phase out undamaged light ships early. An escort's
  move off the table edge is valued as its squadron leaving (the rest must try too).
- The optional Eldar Dying Race built (set-up switch, off by default). The Tomb Complex / Pylon
  moved to To do 5 and the Harvest Monument placement to To do 29.
- The move dialog shows the Eldar MMS movement help (speeds by the sun, two moves, orders).
- The AI now values awakened Necron ships at their double VP (as targets and its own).
- To do 14 closed (leftovers in docs/TODO.md 14); To do 4 and 5 claimed.
- To do 5: Ork Roks and Kroot Warspheres playable (10cm straight, AAF drift in any direction,
  crits as damage, four blast markers at 0; the Warsphere's double troops and its 6-16
  hit scalable profile with the 10+ hit extras).
- Space Hulks (Chaos, Ork) playable: movement, orders, never crippled, their crit table and
  catastrophic results (asteroid field / warp rift); the Chaos Hulk's fleet rules, the Ork
  Hulk's commanders and kustoms, the Big Mek's hit restore (every ship); the AI's
  weapons-cluster pick computed (no guessed weights); lances only in high-energy systems.
  A hulk's warp rift catches ships at once. High orbit's free turns built for every ship (the
  AI doesn't plan with them yet). A hulk's own gravity well and stationary orbits round it
  (ships move with it) built.
- The AI plans high orbit's free turns. Found (not caused by this work, same game without
  it): a seeded Planetary Assault (seed 3, the owner's Ork fleet as attacker) deploys a Basha
  Lite Kroozer 0.5cm from an Onslaught ("too close", min 2.5cm); the fleet also lacks the
  scenario's transports. To look into.
- Own-hulk fire: Necrons and Mechanicus only (owner reminder; Mechanicus' Sacred
  Technology), each at its own kind's hulks.

## Handoff, 2026-12-03 (read this first; written at the end of a long session)

State: branch claude/battlefleet-gothic-simulator-3sUkl, everything committed and pushed,
1993 tests pass, booklet export 19 (update 63) installed. Active claim: To do 14 (Eldar /
Necron gaps), not started yet. Read docs/RULINGS.md's newest sections before touching any of
the areas below (many owner rulings came in this session).

Finished this session (details in the dated sections below, TODO_DONE.md 19, TODO.md 36):
- To do 19 closed: Tyranid death blasts in the AI; Infested Space Station; Mimic Engine
  (free 15cm move, torpedo launch rule C1); the Tormentor Spire (crits, Night Shields in
  every range check incl. the AI's estimates and search sim, Polarization Field, docking,
  Webway Portal reserves at 50% incl. options, Hidden Base); Tyranid biomorph effects,
  Pheromone Rage, ordnance swarms (scored as bought mines), the AI's 2D6 boarding odds and
  synapse control by expected VP (its set-up cached per state: was ~4s a creature).
- Minefields (`src/minefields.py`): Minefield / Spore Field / Deathseed as tagged asteroid
  fields (detection in the owner's ordnance phase, mines move that phase, ships inside hit),
  placed at deployment (gravity wells allowed); orbital mines / Orbital Defence Spores
  (+Antibodies) / Deathseed Mines as markers in a gravity well; their VP (cost) when removed;
  the AI's move score and deployment price enemy minefields / mines.
- Placement rule (owner): orbital mines and high orbit defences go in a planet's gravity well
  between the objective and the enemy zone (`minefields.defence_placements`; Destroy the
  Docks, Line Breaker, Space Assault keep their own).
- Scenario fleets (To do 36): scenario units, per-side points (`scenario_forces.py`), fleet
  checks per scenario/side (`scenario_fleets.py`, incl. the Support Assets' unit limits),
  builder scenario view + Save As New, set-up filters + Edit..., rolled D6x10 defence points
  bought at deployment (`defence_purchase.py`, AI: random, spend the most).
- Headless runner plays booklet scenarios (`--scenario --points --attacker`, fleets `random`
  / `none`). Pelucidar's Ork arrivals and Navigate the Storm checked.
- docs/BOOKLET_ISSUES.txt went to the booklet session; its answers came back as update 63.

Discovered and fixed on the way: Surprise Attack standby ships had no default heading and
large standby squadrons (>9) couldn't be placed (AI / Auto-Place deployment stopped);
loading a fleet in the builder skipped Support Assets as "unknown ships".

Still open (owner questions first):
- CLAUDE.md open question 4 (pinned): Webway reserves' VP, half or full cost.
- To do 36 leftovers: the set-up filters don't cover team games.
- To do 19 leftover: valuing next turn's Instinctive Behaviour in Tyranid move scores.
- Readings the owner hasn't confirmed: swarm placement (4cm apart at the zone front),
  Polarization Field Offline drifting each turn, Tormentor docking tests at the turn's
  start, Archon on the Tormentor = +2 on Ld 8, odd half-costs round up (Webway).
- Booklet side (pending wording): A2 gas clouds and ordnance, A3 Bridge Smashed cross-
  reference; B3 is the exporter's.
- Next by the agreed order: To do 14 (claimed), then 4/5, 13, 7/9, 21; To do 35 unclaimed.

Working notes: don't edit code while a headless check game runs (its replay workers load
the new code and the replay line vanishes); the headless runner's grep hides tracebacks,
check the full output when a line is missing. A check game is ~200s, ~400s with replay.

## Handoff, 2026-12-02 (read this first)

Done this session (each recorded where noted): the four must-fixes (To do 33, docs/TODO.md
33); CLAUDE.md split into docs/RULINGS.md, STATUS.md, AI_DECIDES.md, TODO.md (open items) and
TODO_DONE.md (full history); the task claims system (docs/CLAIMS.md, CLAIMS_TEMPLATE.md) and
the scenario-extraction briefing (docs/BRIEFING_SCENARIO_EXTRACTION.md; the extraction
session works in cpsdonnelly/BFG-Scenarios, docs/SCENARIO_EXTRACTION_AGREEMENTS.md);
both Claude branches merged into main (pull request #3, after the full test, ordnance and
GUI sweeps); team play (To do 22, done but its small leftovers); owner answers to open
questions 1 and 3 (built, docs/RULINGS.md); most of To do 19 (Tyranid and Dark Eldar
gaps); the AI search's time guard fixed (below); To do 35 added. Tests: 1931 pass.
Machines: a fresh container may lack pytest / flake8 (`python3 -m pip install pytest
flake8`) and Tk (`apt-get install -y python3-tk`; the GUI checks run with
/usr/bin/python3.12 under xvfb-run).
Next for this branch (docs/CLAIMS.md): finish To do 19 (its last paragraph in TODO.md),
then 14, 33; To do 35 is unclaimed.

## 2026-12-03: To do 19 finished

The last pieces: the Tyranid biomorphs' effects, Pheromone Rage, ordnance swarms (scored as
bought mines, owner), the AI's boarding odds with the 2D6 and its synapse control order by
expected VP (its movement set-up cached per state: a Hive game 213s, as before), the
Support Assets' unit limits, the AI deploying out of reach of enemy mines. Checked: Gothic v
Tyranid Hive (seed 1, normal, every advanced rule), the Hive won 513-100 in 13 turns,
replay identical. Tests: 1993 pass. Next: To do 14 (Eldar and Necron gaps).

## 2026-12-02: minefields (owner rulings; To do 19)

Minefield, Spore Field and Deathseed Minefield as minefields (`src/minefields.py`): an
asteroid field tagged with its owner; detection in the owner's ordnance phase (inside: a
mine attack at once; within 30cm: a mine at the nearest edge point, moving that phase);
D6 blast markers cleared each end phase; placed at deployment (an edge within 15cm of any
feature, gravity wells allowed, owner correction), the AI between its objective and the
enemy zone, players through the recorded prompt. Orbital mines (and Orbital Defence
Spores, Deathseed Mines) laid round the largest planet, 5 VP each when removed. The AI
prices enemy minefields in its move score (`ai_hazards.minefield_risk_vp`). Checked:
Surprise Attack (Gothic v Chaos, seed 5): the defender bought orbital mines, a platform
and a minefield; the minefield detected two cruisers twice and placed mines; replay
identical. Tests: 1981 pass.

## 2026-12-02: the Tormentor Spire (To do 19)

Playable (crit table, Night Shields, Polarization Field, its weapons, Ld 8, the Archon),
docking (Ld tests at the turn's start, +2D6 repairs and a free reload, the AI by expected
VP) and the Webway Portal reserves (half cost, one per three, from turn 2 on a 5+). Checked:
Gothic v Dark Eldar with a Tormentor (seed 2) and with Webway reserves (seed 3, 8 turns):
the portal rolled three times (1, 2, 2), nothing arrived; replays identical. Arrivals,
docking and repairs covered by `tests/test_tormentor.py`, `tests/test_webway.py`. Owner
questions: options' cost and VP of Webway reserves (docs/TODO.md 19). Tests: 1972 pass.

## 2026-12-02: the Mimic Engine's free move (To do 19)

After deployment, before the first turn, each Dark Eldar ship (a squadron together) may
make a basic move up to 15cm: stay, or turn 0 / 45 / 90 either way and move 5 / 10 / 15cm.
The AI picks by its move score and keeps a hidden ship hidden; a player picks through the
recorded prompt. The AI's free defence purchase (owner): random valid defences spending as
much of the rolled points as possible. Checked: Gothic v Dark Eldar (seed 1, normal, every
advanced rule): free moves made, Gothic won 810-48 in 6 turns, replay identical. Tests:
1961 pass.

## 2026-12-02: owner rulings C1, C3, C4, C6; Surprise Attack deployment fix

- C1 Mimic Engine: a launch is allowed when the first enemy ship on the path may be
  targeted (the 30cm is the hidden rule's own). C3: the D6x10 defence points are rolled and
  bought at deployment (`src/defence_purchase.py`, recorded prompt, AI: dearest that fits,
  placeholder in To do 33). C4 / C6 recorded (as built). docs/RULINGS.md.
- Found and fixed: Surprise Attack's standby ships had no default heading, so the AI's and
  Auto-Place's deployment failed the "abeam of the planet" check and stopped
  (`scenarios.auto_heading`). Checked: Surprise Attack headless (Gothic v Chaos, seed 5,
  4 turns): defences rolled (80pts) and bought, deployment clean, replay identical.
  Tests: 1957 pass.

## 2026-12-02: booklet export 19 (update 63) installed

The answers to docs/BOOKLET_ISSUES.txt. Catalog diff: only the Deathseed Minefield (50 ->
40pts). Built: Tau barred from all five orbital stations; Planetary Assault's transports from
the attacker's own fleet; rolled D6x10 defence points never assumed (fleet builder box); the
Mimic Engine's 30cm from the launcher (window and AI); a test that the commander's VPs score
once. Mines already ignored shields. Details: docs/RULINGS.md "Booklet update 63".
Checked: Gothic v Dark Eldar (seed 1, normal, every advanced rule), Gothic won 607-95 in 8
turns, replay identical. Tests: 1954 pass.

## 2026-12-02: scenario fleets (To do 36, owner)

Built: scenario units (minefields, defence stations, transports) by scenario, not fleet list
(`src/scenario_fleets.py`); each scenario checks the selected fleets at its start; fleet
builder: show scenario units, a scenario + side with its rules and check, Save / Save As
New, loading keeps Support Assets; set-up: Edit... per fleet, hide fleets with scenario
units (default), only fleets valid for the chosen scenario. Checked: the builder and the
set-up window under xvfb (Navigate the Storm: only the convoy fleet offered to the
defender, none of the saved 1000pt fleets to the 750pt attacker). Tests: 1951 pass.
Readings for the owner in docs/TODO.md 36.

## 2026-12-02: scenario points limits per side; Infested Space Station (owner)

- Owner rulings (docs/RULINGS.md): defence stations are left to scenarios (no fleet list
  offers them); scenarios where the sides have different points limits must be handled.
- Built: `src/scenario_forces.py`, each booklet scenario's attacker / defender limits from its
  Forces paragraph and the agreed limit (`GameState.points_limit`); the set-up has "Points
  limit (agreed)" and shows both sides' limits; fleet choices "Random (AI list builder, the
  side's points limit)" and "No fleet (forces arrive during the game)"; a fleet over its
  side's limit is warned of at the game's start. The headless runner plays booklet scenarios
  (`--scenario`, `--points`, `--attacker`, `--fleetN random|none`).
- Checked: Pelucidar headless (no Ork fleet; Orks arrived each turn, D6 + turn); the set-up
  window under xvfb (Navigate the Storm shows 750 / 1000); Navigate the Storm headless, a
  random 750pt attacker v Gothic 1000 plus 10 transport capacity (seed 4, every advanced
  rule, 6 turns): played to the end, replay identical. Tests: 1944 pass.
- Infested Space Station playable (To do 19); checked in a Hive fleet game, replay identical.

## 2026-12-02: Tyranid death blasts in the AI; torpedoes at a hidden Mimic ship (To do 19)

- The AI values a Tyranid bio-ship's death as the engine resolves it (`ai_hazards.blast_kinds`,
  `blast_hull_pmf`, `blast_vp`): the biological eruption a gunnery attack at its starting
  hits against each target's type, aspect and Armour, past the shields; the bio-plasma
  detonation half its starting hits at 4+ (a 6 beyond 15cm) ignoring shields; no ordnance
  swept. Used in kill values, hulk shots (the Tyranid re-roll table), explosion positioning
  and the search's sim (`SimShip.tyranid`). Other factions' values unchanged.
- A human's torpedo launch whose straight path first meets a Mimic-hidden ship is refused in
  the launch dialog before anything is rolled (`dark_eldar.mimic_launch_blocked`, reading).
- Tests: 1938 pass. Checked: Gothic v Tyranid Hive (seed 1, normal, every advanced rule),
  to the end in 219s (the Hive won 648-100, 13 turns), its replay identical.

## 2026-12-02: a replay risk found and fixed (AI search time guard)

A Gothic v Dark Eldar check game (seed 1, normal) replayed differently (roll 78). Cause: each
AI search decision also had a time guard (`lookahead_ai.TIME_BUDGET_FOR`, 2s at normal)
besides its deterministic node budget; on a slow machine decisions took 2.0-2.2s
(`BFG_SEARCH_STATS=1`), so where the guard cut depended on timing and the replay chose
differently. Fix: the guard is now only a last resort (30s normal / hard, 60s expert, 150s
master), so the node budget always decides. Re-check: the same game (same final state),
replay identical. Built the same day: Living Barrier, spore clouds as blast markers, phage
mines (engine and AI), the Tyranid Catastrophic Damage table, Massive Haemorrhage, the
Mimic Engine's protection (To do 19, see docs/TODO.md).
Moved out of CLAUDE.md (owner: keep CLAUDE.md small, it is read every session). The latest session first; CLAUDE.md keeps a short summary.

### Session status (details in docs/HANDOFF.md)

Latest (Dark Eldar values, the special orders audit, computed values, the hull-hit scale and
the strategy planner's first slice; all committed, 1902 tests pass (+ test_must_fixes), the ordnance sweep 5579
cases pass):
- Owner rulings: raid modifiers cancel (D6 + 1 - 1 = D6, "Owner ruling: raid modifiers
  cancel"); Come to New Heading never halves ordnance (s.7); Subjugation torpedoes are the
  Raider's ("frigate" = Raider); the AA round is now Command, Movement, Shooting, Ordnance
  A, Ordnance B, End by default (`phase_order` "ordnance_last", To do 13); shadowfield
  tracking marks can be turned off (`GameState.rule_tracking_marks`, setup and Advanced).
- Crew values per interaction (owner question): the Dark Eldar crews priced per raid,
  Impaler and boarding (see "Dark Eldar crews"); found and built on the way: Haemonculi
  boarding crits are Fires (`boarding._haemonculi_fire`), and `add_fire_crits` no longer
  adds a Fire twice through a shared crit list.
- Fire crits valued exactly (owner: several fires are likelier to outlast repairs):
  `ai_hazards.fire_burn_dist` / `fire_value` over the end phases left, for every Fire crit
  and for putting one out (`repair_value`); a thread-local guard (`_FIRE_GUARD`) stops the
  recursion through explosions and Impaler crits (nested calls fall back to half a hit).
- Dark Eldar movement and torpedoes in the AI (owner questions): one turning-distance rule,
  `movement.turn_distance(ship, order)`, shared by the engine, dialogs and every AI planner
  incl. the expert's sim (before, the AI gave Dark Eldar capital ships 10cm before turning);
  25% / 50% moves for ships with no minimum move; automatic passes (`ai_player.auto_pass`);
  torpedo loads by expected VP (`_torpedo_kind_by_value`: plasma, boarding, leech).
- Special orders audit (owner: "were you lazy with the other orders too?"; yes, several
  shortcuts, all fixed): one pass chance for every order and Brace from the engine's own
  rule (`movement.command_check_ld`, replacing five hand copies that each missed modifiers);
  All Ahead Full and Come to New Heading halve batteries and lances only (AAF halved
  everything, CtNH the whole arc score); Lock On's re-roll gain is 1 - p a die by the
  weapon's real to-hit (was a flat 0.5); `_pick_special_order` compares every order's
  pass-weighted expected VP on one scale (Burn Retros used to win whenever it beat its own
  cost; Reload was compared unweighted); Reload's torpedo value is the salvo's real hits
  after turrets (`torpedo_salvo_hits`); Brace's odds use the same rule. Games: Gothic v the
  third Dark Eldar fleet lost by 744, then 262 and 440 as these went in (AA: lost by 189);
  every game replayed exactly.
- The owner's third Dark Eldar list (`owner_dark_eldar_succubi_990.json`, 990, valid).
- Guesses replaced by computed values (owner: "bad and lazy judgement calls"):
  - Crit effects: `hit_and_run.crit_effect_value` applies the crit to a copy of the ship by
    the engine's own rules (its record, `combat.apply_crit_effects`) and compares the copy's
    exchange with our fleet (`_exchange`: its speed, turns, shields and guns as the engine
    reads them; the target attacks or evades, whichever is better for it) at each of its
    shooting phases to `CRIT_HORIZON`, x the chance the system is still down
    (`p_system_down`: exact repair chain, the system works again only when every crit of
    that type is repaired, so a second Thrusters hit adds more than the first with few
    repair dice), x `phase_weight`; Leadership losses by the Brace they cost; a commander
    killed adds his VPs. Used for every crit but armament (kept: `armament_threat_value`)
    and fires (`fire_value`): Thrusters, Engine Room, Shields Collapse, Bridge Smashed (it
    was 0.5 hit / a share of the ship's value), in raids, Impalers, boarding values and
    damage control (`repair_value`). Extra damage is `hull_hits_vp` (it was a flat hit plus
    "half the ship if it may finish it"). Leech torpedoes: the effect over the salvo's
    exact hit distribution (`torpedo_salvo_pmf`; `torpedo_salvo_hits` is now its exact mean).
  - Re-rolls: `ai_rerolls.firepower_outcomes` from exact volley distributions
    (`ai_hazards.weapon_hit_pmf`: the Gunnery table's dice, each faction's lance rules,
    saves; `volley_hull_pmf` past shields; `hits_vp`: the VP of exactly k hull hits), not
    0.6 a battery point and a linear kill chance; `importance` is what passing gains for
    each test (Brace's own price given it passes, a warp rift's lost ship, asteroid D6
    damage past shields, `disengage_gain`, target priority: best target less the closest,
    the order's value from the AI's plan or `_order_value`, a guided salvo turning vs
    straight); the flagship's 1.5x and "5% of the ship for other orders" are gone. Burn
    Retros costs its guns at full less at half, exactly (`firepower_outcomes(halve=True)`).
  - Mines: `ai_hazards.mine_value` follows each mine 10cm an ordnance phase at the nearest
    enemy over its sampled moves (contact as it moves into the mine too), 8D6 / 4D6 on its
    Armour facing the mine, for `MINE_PHASES` 4; the AI lays mines when that is worth
    anything (it was "an enemy within 60cm") and Reload Ordnance values next turn's mines
    the same (it was half a hit a launcher). A receding enemy 40cm off is never caught.
  - Found on the way: a recursion (a crit's extra damage -> an explosion -> the ordnance it
    sweeps -> an Impaler's crit), cut in `plasma_ordnance_vp` (not re-entered).
- The hull-hit scale (owner: "do the fix first", To do 33's largest item), built: a hull
  hit short of a cripple or kill is worth what it adds to the chance the enemy's fire
  cripples or destroys the ship by the end of the game (s.38 scores nothing until a
  threshold), the rule escorts already used. `ai_hazards.hits_vp(target, gs, k)`: the
  thresholds k hits cross now (destroyed: value, kill bonus, its fire, its explosion;
  crippled: a quarter and half its fire) plus `_future_loss` at `_future_fire` (next turn
  the fire that can reach it, `_fire_on`; later turns, to the turn limit or `FUTURE_TURNS`
  6, its share of the enemy fleet's guns, torpedoes and bays at `AIR_THREAT_WEIGHT`;
  undiscounted, VP are scored at the end). `value_per_hit` is now one hit's `hits_vp`
  (the shared value `static_value_per_hit` only inside its own computation);
  `damage_vp` is the Poisson count over `hits_vp`; `hull_hits_vp` lost its 0.8 share a
  hit (it is `added_vp`); explosions, the enemy fire plan, Brace's losses, bomber
  squadrons (exact binomial over the D6 of attacks), fires (exact burn totals; they were
  valued as Poisson means) and crits' extra damage (exact, D3 / D6 too) all on it; the
  move hazard's x1.5 / x2.5 weights and "half a hit a shield down" replaced (hull hits,
  and the enemy fire past the lowered shields); shot_vp's 0.1 share for hits on shields
  and "a crit ~ a hit" (`critical_hit_value` now) gone; the `max(1.0, vph)` floors gone
  from the value functions. The enemy fire plan values its shots with the future starting
  the turn after them (`_NEXT_TURN_GUARD`, they'd be counted twice), and a mount that
  bears fires even when nothing is gained (ties by hits). Loops cut: a ship's threat
  isn't re-entered (`_THREAT_GUARD`), nor a death explosion inside another
  (`_BOOM_GUARD`). Caches: `hits_vp` / `damage_vp` / explosions by `_state_stamp`
  (worked out once per set of stored ship records, `update_ship` replaces a record);
  an easy-AI movement phase 14.8s against 12.3s before (seeded games replay exactly; the
  search's cut is now a node budget, so slower values can't change a replay). Consequences, all by the rules: damage on a ship nothing
  can follow up is worth little (a 12-hit, 4-shield Emperor facing two gunships barely
  cares about a 1.2-hit salvo), a ship doomed anyway gains little from protection, the
  last turn's sub-threshold damage is worth less. Tests whose scenes had no guns or no
  points (they relied on the old floors) got a distant gunship (`conftest.make_gunship`)
  or points. Still on the old unit: the move score's firepower units, converted with
  `FP_HITS * max(1.0, value_per_hit(...))` in `ai_player` (about 25 places); still to
  convert to VP (To do 34). Games: Gothic v Dark Eldar 742-126 and 438-111, both replayed.
  Not proven better in play than the old flat value: telling them apart needs ~100 paired
  games (same seeds, sides swapped), not 3; owner: pinned, not worth it for now (the old
  value is still in the code, `static_value_per_hit`, if the comparison is ever run).
- The strategy planner, first slice (To do 34, owner: "a list of strategies all ships try
  out and then evaluate", for every ship, not Dark Eldar flanking alone): flank left /
  right, hold the band, kite, close, screen and the edge, each followed for two turns in
  the search's sim; the deterministic node budget. Games: Gothic v Dark Eldar 262-105
  (Gothic) and 165-342 (Dark Eldar), both replayed exactly, ~136s a game (too few games
  to credit the planner with the Dark Eldar win).
- The owner's four must-fixes (To do 33): BUILT, REVERTED, NOW ALL RE-ADDED one at a time (owner: "do that then", re-add
  one at a time). The code is back at the planner commit's state (0159146); the full change is
  kept as `docs/patches/must_fixes_todo33.patch` (`git apply` it, or take pieces; it includes
  `tests/test_must_fixes.py`). Why: with it, a normal Gothic v Dark Eldar game (seed 1,
  `--rules all`) ran past the runner's 600s limit after 3 turns (~160s a whole game before),
  and seed 1's replay diverged. Findings so far (fixes tried, NOT proven, all in the patch):
  (1) `ai_hazards.game_risk` is uncached and sums both fleets' fire (`fleet_hits_on`: 82,878
  calls, 379s in a 3-turn profile); Brace now values itself several times (with / without
  the order cost, the re-roll's gain), each doing two certainty equivalents, so it is called
  far more; cached on the state in the patch, still slow and still diverging after that.
  (2) `boarding_vp` 5x slower (each crit valued in full, 4 a call, in move scoring with
  boarding on); cached on a 2cm grid in the patch (warm 0.25ms vs 6.5ms before).
  (3) `next_order` (an AI order plan, ~0.2s a ship) cached once a turn first: order-dependent,
  so replays diverged; keyed on the state in the patch.
  (4) Found: `_state_stamp`'s memo trusts the records' ids, which Python reuses for new
  records (stale stamp, different in each process): the patch keeps the records alive in
  the memo. Possibly a real, older replay risk for every stamp-keyed cache (hits_vp,
  damage_vp...); worth its own check on the reverted code.
  NOTE for profiling: cProfile sees only the main thread; the movement search runs on a
  worker (`threading.setprofile` with a cProfile per thread, as in the profiling done here).
  RE-ADDED so far (each checked with one seed-1 game + replay, `tests/test_must_fixes.py`):
  (a) boarding crits + the stamp memo fix: 168s, replay same; (b) Dark Eldar raids (keel
  bays, salvo hits, superstructure): 160s, same; (c) the re-roll lift (orders and Brace,
  hand-added without the order cost) + the game_risk cache: 190s (~20% slower), same.
  (d) Brace's forbidden order and the Leadership crits' order cost (owner: option 5 with
  his feedback, "carry over last turn's calculation"): `GameState.planned_orders` {ship id:
  [order, gain VP]} written by `AIPlayer._plan_orders` (its movement / AA command phase)
  through a recorded action, `actions.store_order_plan` (replayed: a movement phase
  replayed from its record has no AI planning), and carried over until the ship's next
  plan, so a brace in its own movement phase (torpedoes after a failed Burn Retros), the
  enemy's movement (rams) or shooting all read a value at most about half a turn old;
  `ai_player.next_order_vp`: that gain at the pass chance from the ship's Ld NOW
  (`_pass_chance`, so a Bridge Smashed since counts), 0 on the last turn, braced or
  fleeing ships; no plan yet (turn 1 before it moved, a human's ship): the better of
  `lock_on_estimate` (each battery / lance's re-roll gain, hits x (1 - p), on the nearest
  enemy in arc and range now) and, with its ordnance spent (torpedo boats, carriers),
  Reload Ordnance (`_reload_value`; owner), and a human's "Auto" runs the full AI order choice
  (`next_order(full=True)`, rare; owner: the master AI always uses this slower, fresher
  value for its own braces and the Leadership crits it inflicts, `master_ai`); Leadership crits: `hit_and_run._order_loss` (the gain x
  the pass-chance drop). In AA the order a command-phase Brace gives up is this round's,
  counted the same. Since: (i) built, a squadron braces together (s.8), so its brace
  costs every member's halved fire and its one order (`ai_player.squadron_order_vp`: of the
  orders its members planned, the one worth most summed over them, at the pass chance of
  the member with the best Ld; `brace_value(group=)`, passed by `CombatPanel.
  _brace_before_attack`); not yet: the gain side still counts the saves on the attacked
  ship's hits only. (ii) dropped, it was a mistake: the lost order is valued against not
  bracing, where the guns are whole, so its gain at full guns is right; the brace's halved
  guns are already its own cost term (no double count either way). Check game (seed 1, normal): 143s, replay
  same, the same final state as before it (no squadron braced in that game).
  Master AI (owner: slow thinking is fine, broken replays are not): the fresh plan costs
  0.1-0.8s a call, once per Brace (twice with a re-roll) and once per Leadership crit
  valued (`_order_loss`, once per crit); checked: a 4-turn master game, seed 1, Gothic v
  Dark Eldar, 402s, its replay identical. Fixed on the way: `game_risk`'s cache missed scenario points
  changed in place (`scenario_state` in its key). Check game (seed 1, normal): 151s, replay
  same (Gothic won 517-18; the (c) game was 190s, so (d) costs nothing).
  All four must-fixes are back in (1907 tests pass).
  Still open: the other guessed values in To do 33.
  Planner follow-ups (To do 34): the easy AI tries no strategies, squadrons don't plan one
  heading, plans aren't carried between turns.

Previous session (owner fleets, Tyranids, Kill the Admiral, owner UI and rules reports; all
committed, 1802 tests pass, the ordnance sweep 5579 cases pass). Since: the Eldar either/or
ships, and To do 30's first slice (the AI's 0.35 rule of thumb replaced by the Gunnery
table, see To do 30):
- Done: Tyranids PLAYABLE (To do 19); Kill the Admiral AI (To do 7); booklet update 62
  (result 9 kills the commander on alien tables, Eldar on XR's crit table); the owner's Tau
  Protector, Ork and Necron fleets as files (To do 25; only Eldar left); owner UI reports (map
  editor, spectator auto-roll, deployment in any order with undo, hits and disengages in the
  on-screen log); rules / AI from the owner's questions: high orbit and asteroid fields
  (parking, tests along the path, fire inside a field, torpedoes launched inside detonate,
  craft roll moving out, a wave once), the Impaler (raids or crit by expected VP with a human
  prompt, slaves only after it connects, prow damage with its crit check), slave VP in the
  AI's boarding value, escort damage valued by the finishing chance and escort kills by the
  squadron's score, every point of damage taking its critical check.
- Eldar (the owner's last fleet, `owner_eldar_1000.json`, `tests/test_eldar_fleets.py`): the
  Corsair and Craftworld fleet lists (`fleet_list_data_other.ELDAR_LISTS`: Void Dragon with a
  Hero / High Admiral (`class_needs_option`), Void Stalkers one per full 1000pts (reading),
  Supernovas one per two cruisers, Wyrmships per Dragonship, Dragonships per two
  Wraithships, Ghostships 0-3, the specials 0-1 (Bahzhakhain and Wild Serpent over 1000pts),
  each the other's reserves, a commander over 750pts and a Dragon Prince / High Admiral over
  2000 (`commander_upgrade`)); `booklet_options.eldar_options`: Shadow / Dragon Prince,
  Admiral / High Admiral (Ld 9 / 10, 1 re-roll; the Ld 10s +1 in boarding,
  `eldar_bodyguard`), Hero +50, extra re-rolls / Farseers, Gryphon Knights 0-3 (MMS: a command
  check even after one has failed, `TurnController.checks_blocked`), Farseers 0-3 (a ship
  re-roll), Aspect Warriors (+1 boarding and raids), Seer Council (offered, Foresight not
  modelled); commanders never on Ghostships. AI fixes found by the games: an Eldar move was
  scored where its first leg ended, so second legs carried escorts off the table on turn 2
  (`_eldar_moves` now scores the end of both moves, MMS makes both in the movement phase);
  holofields in the AI's damage estimate (`mount_hits`: the lance save by range, one column
  shift against gunnery as `HOLOFIELD_SHIFT` 0.7, judgement). The five either/or Craftworld
  ships (Dragonship, Wraithship, Ghost Dragon, Ghost Wraith, Shadowhunter) are playable now:
  one weapon choice per location is a required option (`booklet_options.ELDAR_CONFIGS` /
  `eldar_configurations`, groups `eldar_prow` / `eldar_keel`; the Dragonship's and Wraithship's
  boarding torpedoes and Vampires +10 are their own keel choices); Ghostships (MMS p.20,
  `ghostship` rule): enemy boarding and raids +1 (`boarding._get_ship_modifier`,
  `hit_and_run._RAID_DEFENSE_PENALTY`), never initiate boarding or teleports, crits on 6
  (Fragile ignored); the Shadowhunter's shots at ordnance hit on 4+ (`ordnance_shots_4plus`,
  `combat.fire_at_ordnance` and the AI's value). Not yet: "a Ghostship which fails a special
  order may only move in the following turn". A Craftworld test fleet of all five played the
  Gothic fleet to game over and replayed (`tests/test_eldar_fleets.py`). Still open: the Seer
  Council's Foresight; XR's Corsair / Craftworld movement differences (MMS used).
- Raised this session, still open (see each section): the AI's capital squadrons by a draw, not
  expected VP, and re-formed escort squadrons' Ld after the roll (To do 28); exact hit counts in place of Poisson (To do 30); the Necron AI phasing small ships out early; Reciprocating Tesla Pylons (offered,
  not modelled); the Harvest Monument's "largest capital ship" placement (To do 29); high
  orbit's free turns; the AI never parks in a field in high orbit; escort disengage values
  still per ship (not by squadron); an Incubi raid's 2D6-best not in the slave-taking
  comparison; Kill the Admiral in the expert search's leaf. (The AI now deploys its own
  ships, To do 28's first slice.)

Previous session (Dark Eldar and owner UI reports; 1691 tests, the sweep 5250 cases):
- Done: Dark Eldar PLAYABLE (To do 19 slices 1-3: catalog, Kabal Variants, Raiders list,
  shadowfields, flickerfields, crit table, movement, Spectral Plating, plasma / leech torps,
  Impalers incl. fuel and own launch pool, Pain Frenzy, Incubi, Wych Cult, slave-taking with
  a human prompt, Insatiable Greed, Pain Frenzy in full: +1 boarding crew, +1 raids, and
  the re-roll of a raid / boarding crit / Impaler crit against a crippled ship (a Wych Cult
  counts enemy capital ships as crippled), `dark_eldar.pain_frenzy_applies`); the owner's Dark Eldar fleet `owner_dark_eldar_1000.json`
  (990, valid). Owner UI reports fixed: deployment faces the enemy by default, rotate
  buttons, right-click turns a placed ship, Undo Last Group; setup's AI mode is one choice,
  Player 1's own spectator difficulty, "All advanced rules" switch; a fleet relying on an
  optional rule that is off is flagged at Start Game (`fleet_rule_check.py`); the fleet
  builder shows a ship card (stats, every weapon with range / firepower / arcs / special
  flags, rules, options) for the selected catalog or fleet ship (`fleet_builder.ship_card`,
  `weapon_line`). Headless runner: `--rules all` by default, `--difficulty1`, sub-plots
  rolled. General AI fixes: squadrons take one command check (s.8, with a squadron re-roll),
  out-of-formation ships get no order, a squadron is under fire if any member touches a blast
  marker; coherency term and same-ordnance base contact bonus per mate in the chain;
  combined waves of the same ordnance; legal Come to New Heading for ships with no turning
  distance; the move picker no longer falls back off the table; flickerfields / Eldar
  stealth / plasma re-rolls in every AI ordnance value; Insatiable Greed in disengaging.
- Owner UI reports (latest), fixed: the map editor (empty strip above the board, Done
  button off a 768px screen, the X left the program waiting; windows now fit the screen);
  spectator mode's "auto-roll every pop-up" (`GameState.spectator_auto`, setup and
  Settings checkbox, on by default: dice by `dice.mode_for`, prompts take "Auto" and
  notices go to the log, `TkPrompter(root, gs)`, the fleets auto-deploy); deployment in
  any order (`DeploymentState.select_group`), taking back any placed group
  (`unplace_group`), Ctrl+Z, Start over, the panel taking the whole side panel; the
  on-screen log shows hits, damage, crippling, crits, destruction, hulks and disengaging
  (`GameState.report` queues a line, `GameContext.log` shows the queue first; AI shots
  through the shooting actions' default log; `combat._report_damage`).
- Problems found, still open: the AI plays Dark Eldar badly (it backs fragile ships off the
  enemy guns until they leave the table; loses ~650-950 VP to the Gothic fleet; needs
  multi-turn planning, and its hit values ignore shadowfield saves); torpedo salvos are not
  combined by the AI; the contact bonus is a flat 0.5 a mate, not priced by what combining
  gains; the AI doesn't form squadrons (To do 28; owner: same-ordnance escorts together).
- Escort damage short of a kill (owner): an escort's hits that leave it alive score nothing
  themselves (escorts aren't crippled; the squadron is scored as a unit), so the AI values
  them by what they add to the chance it is finished off later:
  `ai_hazards.escort_hits_vp(target, gs, k)` = value x (P(finished from its new hits) - P(from
  now)), the killing hit the whole escort; `finish_chance` from the fire its enemies can bring
  next shooting phase (`_mount_bears` / `mount_hits`, hull saves, past shields; Poisson;
  undiscounted, judgement; cached by both sides' state). Used by gunnery (`damage_vp`'s
  per-hit term for escorts), bombers (`hull_hits_vp`: no flat share a hit on escorts), raids
  and crits on ships off the crit table (`raid_result_value`, `crit_roll_value`) and the
  Impaler's two raids. So against a 2-hit escort at a plain 4+ two raids (25% kill now) beat
  the certain single hit unless our guns are sure to finish it.
  Owner correction: an escort kill isn't worth the escort either, as escorts are scored by
  squadron (s.38: nothing until half are gone, a quarter then, everything when the last goes;
  Remastered: only the whole squadron). `ai_hazards.escort_kill_vp`: the change in the
  squadron's expected score, i.e. the threshold the loss crosses now plus how much likelier the
  squadron becomes to be crippled / wiped out by its enemies' next turn of fire (shared between
  the escorts left, `_fire_on`; a Poisson-binomial over them; one turn, undiscounted,
  judgement; a lone escort is a squadron of one). Used for an escort's kill in `damage_vp` (so
  gunnery, bombers) and `escort_hits_vp` (raids, crits, the Impaler); escorts get no
  individual "crippled" term. Capital ships keep their own value. Not changed: disengage
  values for escorts (`disengage_gain`, its Remastered special case aside).
- Slave-taking (owner check): a raid's +5 VP, an Impaler's D6 x 5 VP (a braced target saves
  on 4+, a single attack) and boarding's +5 a hit / +100 Bridge Smashed are built
  (`dark_eldar.take_slaves`, `impaler_slaves`, `boarding_slave_vp`); a human is asked with
  "Auto" (`GameState.slave_hook`), the AI and "Auto" take slaves when they are worth more than
  the attack in expected VP (`wants_slaves`: a raid against `raid_squadron_value`, an Impaler
  against `waves.impaler_value`, both now priced as above). The AI's boarding value now adds
  the slave VP for the hits each side inflicts (`ai_hazards.boarding_vp`). Not yet: an Incubi
  crew's 2D6-best raid in the raid's value when weighing slaves.
- Impaler choice (owner question): after its D6 connects, two hit-and-run raids (a D6 each)
  or one critical hit (2D6 on the target's table, a Fire with Haemonculi, 1 damage on a ship
  off the table) by expected VP (`dark_eldar.impaler_effect_values` / `choose_impaler_effect`;
  Pain Frenzy's re-roll counted; two raids on a small escort valued together, it dies once);
  a human is asked with "Auto" (`GameState.impaler_hook`, `GameFlow._impaler_hook`); the AI's
  strike values use the same (`waves.impaler_value`; the crit was valued as one raid result
  before). Shared: `hit_and_run.crit_type_value`, `crit_roll_value`, `critical_hit_value`.
  Fixed on the way: a silenced weapon on a crippled ship now counts at half strength
  (`armament_threat_value`; it was full, so raids on crippled ships were over-valued).
- Dark Eldar crews (owner question, how strong): the AI's raid values now count Incubi's
  2D6-choose-one (both results against a crippled ship) and Pain Frenzy's re-roll for assault
  boats too (`dark_eldar.raid_value`, used by `waves.raid_squadron_value` and
  `impaler_effect_values`; only the Impaler counted the re-roll before, Incubi nowhere).
  Wych Cult (owner check): "the ship and its ordnance count all enemy capital ships as
  crippled for the purpose of Pain Frenzy and boarding modifiers" (capital ships only, not
  escorts): its Pain Frenzy re-rolls of raids, boarding crits and the Impaler's crit were
  built (`dark_eldar.pain_frenzy_applies`, in the engine and every AI value); the boarding
  modifier (+2 against a crippled ship) wasn't, now `boarding._get_ship_modifier(...,
  opponent_rules)` for both sides of a boarding action and the AI's `boarding_vp`.
  An Impaler hitting an undamaged Lunar, expected VP: none 23.3, Wych Cult 28.8, Incubi
  28.8, Haemonculi 22.4 (its forced Fire, 11.2, is worth less than a random crit, 18.7, so
  the AI takes the two raids; the coven's value is its +1 hit); crippled Lunar: Incubi 41.4.
  An assault boat raid: 7.6 / Wych 12.6 / Incubi 12.6. The owner's second Dark Eldar list,
  `owner_dark_eldar_tortures_1000.json` (1000, valid): a Torture with launch bays, Incubi and
  the Dread Archon + 2 re-rolls, a Torture with the Impaler bay, a Wych Cult and a Dracon, 3
  torpedo Raiders, 4 Impaler Corsairs (owner: one Raider dropped and the Dracon added, from
  1015). The first Dark Eldar fleet now has 4 Corsairs and 7 torpedo Raiders (4 + 3) instead of
  6 Corsairs (owner; same 990, and four 2-hit escorts a squadron as core p.58 says).
  "-1 to enemy raids" rules in the booklet (owner question): Space Marines (and Chaos Space
  Marine crews, which use their rules), Mega Armoured Boarding Parties, Incubi, every Tyranid
  ship, all in the engine, and Mucous Membrane (Tyranid biomorph, built since: assault boats,
  Impalers included, a further -1 to raids against it (`hit_and_run.ASSAULT_BOAT_RAID` tag on
  their raids; teleport values pass `assault_boat=False`), bombers one attack fewer
  (Fighta-Bommerz keep their minimum of one, reading), torpedoes count its Armour +1, max 6+;
  the AI's bomber, torpedo and raid values see it, not yet the wave planner's split;
  `tests/test_mucous_wych.py`); not yet: the Infested
  Space Station (unplayable), Deathskulls (+1 or -1 to raids they suffer; clan not built);
  XR's Aspect Warriors -1 isn't MMS's, so not applied.
- Haemonculi Coven in boarding (found missing, now built): a critical hit a Dark Eldar ship
  with Haemonculi inflicts via a boarding action is a Fire, no crit-type roll
  (`boarding._haemonculi_fire`; reading: any Haemonculi ship among the boarders); the
  Impaler half was already built. Fixed on the way: `combat.add_fire_crits` added the Fire
  twice when the caller's ship copy shared its crit list with the stored ship.
- Fire crits valued exactly (owner question, To do 30): `ai_hazards.fire_burn_dist` follows
  the burn over the end phases left (`FIRE_HORIZON` 4, judgement, cut by the turn limit):
  damage control's D6 a remaining hit (halved touching a blast marker in the first one, +4
  at the forges, a Big Mek's die, 4+ for Necrons / Mad Meks) puts fires out first, each fire
  still burning deals a hit past any reactive hull / exo-plating save and costs a die next
  time; `fire_value` = the burn with the new fire less without, as hull hits
  (`hull_hits_vp`), so a fire is worth more on a damaged or already burning ship. Used for
  every Fire crit (`hit_and_run.crit_type_value`: Impaler, raids, boarding values) and for
  putting one out (`repair_value`; it was a flat 0.5 / 1.5 hits). E.g. the Haemonculi
  Impaler Fire: 8.7 VP on an undamaged Lunar, 47.1 on a crippled one (the best option
  there). Not counted: the crit check each point of fire damage takes. The owner's third
  Dark Eldar list, `owner_dark_eldar_succubi_990.json` (990, valid): the Dread Archon on a
  launch-bay Torture, two Impaler Succubi with Wych Cults, 6 torpedo and 3 gun Raiders.
- The AI and Dark Eldar movement / torpedoes (owner questions): the turning distance is one
  rule, `movement.turn_distance(ship, order)` (Burn Retros, low orbit, Dark Eldar none; Necron
  AAF 20cm; Quest +5; Extra Discharge Vents -5), used by the engine, the move dialogs, the
  flee planner and every AI planner incl. the expert search (`SimShip.turn_dist`); before,
  the AI's candidates gave Dark Eldar capital ships 10cm before turning. Ships with no
  minimum move also get 25% / 50% moves in the candidate grid. Orders passed automatically
  (`ai_player.auto_pass`: Dark Eldar Come to New Heading, Orks' All Ahead Full) count at a
  pass chance of 1 in `_order_value` / `_ctnh_gain`, and Come to New Heading's cost halves
  only batteries and lances (s.7), never torpedoes or bays. Torpedo loads by expected VP
  (`AIPlayer._torpedo_kind_by_value`, among `ordnance.torpedo_kind_options` when no
  once-a-game / guided / short burn load is chosen): standard (plasma re-rolls) by hull hits,
  boarding a raid a hit (Chaos too; off with hit-and-run), leech a Thrusters Damaged a hit
  (half a hit, judgement, no damage); plasma wins against ordinary targets (5/9 against 5+,
  a hit worth more than a raid), boarding / leech where raids or crits are worth more.
- Shadowfield tracking marks can be turned off (owner): `GameState.rule_tracking_marks`
  (on by default, the booklet rule), a checkbox in the setup wizard's Optional Rules (not part
  of "All advanced rules") and in the in-game Advanced settings (turning it off clears marks
  already placed); off, `dark_eldar.add_tracking_mark` places none, so a shadowfield always
  saves on 2+; the AI's shadowfield values read the same marks, so they follow it
  (`tests/test_dark_eldar_rules.py`).
- Dark Eldar not yet: the Mimic Engine, the Tormentor Spire, Superstructure Damaged's turn
  roll, Only the Strong May Lead. AI value gaps (found pricing the crews for the owner):
  `ai_hazards.boarding_vp` values a boarding crit at a flat hit, so Pain Frenzy's crit
  re-roll and the Haemonculi Fire aren't in it; enemy raids on a Dark Eldar ship are worth
  0 to the AI (control circuit, graviton harness, bladevanes and ordnance-only armament
  results value nothing in `raid_result_value`), so the Incubi's -1 to enemy raids isn't
  priced either. Both are owner must-fixes in To do 33.
- Next (owner order): Tyranids (To do 19; playable now, slices 1-3 built, gaps listed there), then the other owner fleets' gaps (Tau Protector
  done: `owner_tau_protector_980.json`; Orks done: `owner_orks_980.json`; Necrons done:
  `owner_necrons_1000.json` and `owner_necrons_war_1000.json` (the owner's coin for the War
  refit, both saved); Eldar next; To do 25).
- Necron gaps built (`tests/test_necron_dynasty.py`): the Harvest and Dynasty fleet lists
  (`fleet_list_data_other.NEC_LISTS`: Monuments only in Harvest, Necron Lords, the Lord's
  vessel upgrades, Crypteks and Shroud refits only in Dynasty via `list_options`; tombship /
  grand harvest ratios, escorts 0-12 each, at least one capital ship, `min_capital`);
  `booklet_options.necron_options`: the Shroud's free Dynasty refits (War +2 hits +1 turret for
  the veil, Khopesh lightning arc L/R + whip, Cartouche arc FP8 + whip, both whips one FP2,
  each removing the nebuloscope pylons), the Lord's vessel's Bloodswarm Nanoscarabs (+1 to its
  portal raids, `hit_and_run._RAID_ATTACK_BONUS`), Reciprocating Tesla Pylons (offered, not
  modelled yet) and Nightmare Field (tombship / grand harvest ship; the Sepulchre's comes
  free), Crypteks (+1 Ld, 0-2, re-roll +15); the nightmare field in play
  (`combat.resolve_nightmare_field`, `actions.fire_nightmare_field`, the Fire dialog, the AI's
  `_nightmare_target`: P(fail) x the unit's points; enemy attack craft and boarding torpedoes
  within 20cm die on 4+; a failed Ld test: -1 Ld and no orders, Brace included, until after
  the end of its next turn, `necrons.strike_with_nightmare` / `end_of_turn_nightmare` through
  `scenarios.orders_forbidden`; readings: no line of sight or target priority, the target's
  own Ld, no Monument damaged); the negative energy veil (`negative_energy_veil` from the notes:
  no Enemy Contacts from it, `necrons.enemy_contacts` in `do_command_check`; not detected by
  mines; while conserving power, fired on only after a passed target priority test,
  `veil_hidden` in the Fire dialog and the AI's `_veil_filter`, and never the forced closest
  target) and nebuloscope pylons (+1 more Enemy Contacts for the fleet, `nebuloscope_bonus`).
  AI fixes found by the games: the AI's hit estimates now count reactive hull and bonded
  exo-plating saves (`ai_hazards.hull_save_factor` in `mount_hits`) and a veiled ship's target
  priority test, and `disengage_gain` scores by damage, not power conservation (conserving
  Necrons phased out at once). Still open: the Necron AI phases small ships out early (an
  undamaged Shroud leaves on turn 2-3 against a full enemy fleet; one-turn horizon), Tesla
  Pylons, the Harvest Monument's "largest capital ship" placement (To do 29).
- Ork gaps built (`src/orks.py`, `tests/test_ork_options.py`): the Kustom force field option
  (`booklet_options.ork_profile_options`, from "Kustom force field +Npts": -1 shield, +D3
  shields rolled at the start of each game turn, reading: rolled up front rather than "when
  first attacked", `roll_force_fields` from `TurnController.begin_phase` / `AATurn`,
  `Ship.effective_shields`); the Onslaught's free zzapp gun (gunz to FP2, a 30cm FP1 front
  zzapp gun; the squadron-must-match rule isn't checked); looted vessels: an Ork list's
  reserves (`looted_reserves`) become looted when the fleet is saved (`orks.loot` from
  `FleetBuilderWindow._save_fleet`: Ork Leadership table, orders, boarding and turrets
  (`ere_we_go`, `ork_crew`, `ork_turrets`), lances to zzapp gunz, attack craft to fighta-
  bommerz / assault boats, a nova cannon to a killkannon 30cm FP6 front), cruisers only and
  no nova cannon upgrades (`looted_errors`), and a failed command check costs a looted ship
  a hit on 1-3 (`own_goal` in `do_command_check`; not yet the other Leadership tests:
  disengage, navigation). Not yet: soopa boostas, grabbin' klaws, magno-tracktor beams,
  the other ships' zzapp gunz swaps.
- Tau Tracking Systems (found while building To do 28's buff placement; they had engine
  code but no ship carried the rule): `booklet_ships` reads them from the notes
  (`tracking_systems_<range>`: Messenger 10cm, Custodian and Orbital City 20cm; the Hero and
  Protector say "no tracking systems"); a Tau vessel within range (itself included) re-rolls
  missed turret dice (`ordnance.turret_reroll` / `turret_kill_p` in `turret_dice`, the AI's
  torpedo and craft turret estimates with the game state) and ignores the beyond-30cm gunnery
  shift (`combat._has_tracking_support`, now Tau vessels only, as the rule says); the owner's
  Tau Merchant (Messenger) and Protector (Custodian) fleet files rebuilt with it
  (`tests/test_tau_tracking.py`). Not yet: the wave planner's turret maths
  (`waves.wave_split_value`) with the re-roll.
- Tau Protector gaps built: the Emissary's Bor'kan / Sa'cea configurations (ion cannons for
  the hooks, free; a prow gravitic launcher for the launch bays, free) and Deflector +10
  (`booklet_options.tau_profile_options`); the mine swap now offered to the Emissary (a light
  cruiser in the Tau list's Kor'or'vesh Cruisers category, update 58 ruling; never with the
  launcher swap, `group:emissary_bays`); Deflectors as a rule (`deflector`, from "6+D" armour
  or "Has a Deflector"): a prow critical takes the front back to the side Armour until
  repaired (`Ship.armor_prow_value`) (`tests/test_tau_emissary.py`). Not yet: the Hero's and
  Protector's own swaps (ion cannons for railguns; the Protector's prow railguns to FP4 for
  45cm ion cannons), the Explorer's Bor'kan configuration.

Earlier work: To do 17 / 18 shooting actions and replay (the AI's attacks and every human
shooting dialog as recorded actions; `src/fire_volley.py`), the ordnance phase (AI
and every human dialog) and the end phase's decisions as recorded actions, so every phase
replays from the record. Owner report (To do 32): the setup wizard's start buttons, the
fleet builder's Save / Validate and the ship Edit dialog's lower options were cut off the
screen; fixed (scrolling dialogs, buttons always shown, options under headings, live fleet
check), builder-saved fleets crashing the game, Auto-Place breaking squadrons, the missing
Mechanicus refits; six of the owner's fleets built as files. Next: alternate activation's
per-unit phases; owner since: "try to get the other factions playable", so next is
To do 19 (Dark Eldar first; plan in To do 19), then Tyranids, then the gaps in the owner's
other fleets (see docs/HANDOFF.md "Status at a glance"). Booklet installed: zip 14 (CHANGES.md update 60; rules files: Dark Eldar 08, Eldar 09,
Necrons 10, Orks 11, Tau 12, Tyranids 13, scenarios 14, campaigns 15, appendices 16-22; the
owner's sign-off answers are `bfgxr/notes/OWNER_SIGNOFF_answers.md`). Tests: 1600 pass (BFG_SWEEP=1 adds ~4,650 ordnance cases); all
GUI checks pass (`xvfb-run -a /usr/bin/python3.12 tools/gui_checks/<x>.py`; spectator checks
take a difficulty, e.g. `gui_spectator_demo.py normal` / `expert`; scenarios
`gui_spectator_scenario.py igougo|aa <scenario> [subplots]`). After every new export, diff the
built catalog (dump every entry's stats, rules, weapons and options before and after): notes
text is matched in code, and a reworded note silently drops an option.

Finished (humans and the AI, IGOUGO and alternate activation; each section above and To do
item below says how):
- Every core rules section the engine plays; all optional rules (boarding, ramming, teleports,
  hit-and-run, s.40 celestial effects, Remastered blast markers / suppression / escort VP).
- Ten factions playable: Imperial Navy, Chaos, Mechanicus, Space Marines (+ Venerable Strike
  Cruisers), Inquisition / Grey Knights, Orks, Tau (+ Demiurg), Rogue Traders, Eldar MMS v2.0
  (all 24 ships), Necrons (the six mobile ships); fleet lists for every faction now.
- Commanders (fleet, secondary, named), refits, gifts, marks, kustoms, bought torpedo types,
  mines, torpedo bombers.
- 31 booklet scenarios (To do 7): the nine matched-play ones, the introductory, raid and battle
  scenarios, low orbit with Exterminatus! and Planetary Assault, the campaign set pieces (The
  Defence of Pelucidar, Macharia's End, Craftworld Assault) and variants (The Gauntlet,
  Parol's Bait, Daemon Blockade); sub-plots incl. the faction ones (not the Decoy).
- Alternate activation (all three order systems, To do 13); the expected-VP AI (easy, normal,
  expert search); "Auto (best)" on every player prompt; To do 2, 3 and 6.

Built since the code review (`docs/CODE_REVIEW_PLAN.md`; details in To do 15-18):
- To do 15 done; To do 16 done (headless runner `--no-display`, ~650 games / hour on 4 cores).
- To do 17: seeded, recorded dice and AI randomness, decision events, complete snapshots;
  AI-vs-AI games replay exactly; movement phases replay from recorded actions.
- To do 18 in progress: `prompts.py` (every question through `ctx.prompt`), `game_flow.py`
  (the turn flow, `GamePanel(GameFlow)`), `headless_game.py`, `tk_compat.py`, `actions.py`
  (movement actions), `replay.py`, `tools/refactor_check.sh`.
- Owner ruling s.11 / s.13 (combined macrobattery rolls, markers at once, mixing gunnery
  types) built.
Still true from the review:
- Game modes: hot seat, player vs AI (the AI is always Player 2), AI vs AI spectator (each
  player its own difficulty, `GameState.difficulty_for`). Two sides only (`3 - player` ~100 times); team play is To do 22.
- Structure (To do 18's remaining items): string-keyed ladders, ~170 special-rule tag checks,
  `ai_player.py` ~4,700 lines, some rules in UI files, judgement weights scattered. The
  "0.35 per firepower point" rule of thumb is gone (To do 30, see there).
- Language (To do 20): a full port to Rust in its own branch, Python retired once it replays
  every golden game, is the third-last task, online play (To do 23) the second last; the ML-trained AI (To do 12, then
  1) is the last, on the faster engine.

Next: the "Agreed order" at the top of the To do list.

