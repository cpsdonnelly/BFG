# Handoff brief, December 2026 (old record)

> Do not follow this. The simulator is frozen; the current handoff is HANDOFF.md in https://github.com/cpsdonnelly/test.

> Latest handoff (2026-12-03): the top of docs/STATUS.md ("Handoff, 2026-12-03"). This file keeps the longer design notes; its own sections are older.


> Where CLAUDE.md's old sections went (owner: CLAUDE.md kept small): "Owner rulings" and the
> rules-area notes -> docs/RULINGS.md; "Session status" -> docs/STATUS.md; "AI: how it
> decides" -> docs/AI_DECIDES.md; "To do" -> docs/TODO.md (open items) and docs/TODO_DONE.md (full history). References below to those
> CLAUDE.md sections mean those files.


## Status at a glance (latest; the dated sections below are history)

Latest (details in CLAUDE.md "Session status", first block; 1902 tests, the sweep 5579
cases): owner rulings (raid modifiers cancel; Come to New Heading never halves ordnance;
Subjugation torpedoes are the Raider's; the AA round's default is Command, Movement,
Shooting, Ordnance A, Ordnance B, End; shadowfield tracking marks can be turned off; off by default since 2026-12-03, docs/RULINGS.md);
Haemonculi boarding crits are Fires; Fire crits valued by their exact burn
(`ai_hazards.fire_burn_dist`); one turning-distance rule (`movement.turn_distance`, Dark
Eldar turn at once in every AI planner); torpedo loads by expected VP; and the special
orders audit (owner: "were you lazy with the other orders too?"): one pass chance from the
engine's own rule (`movement.command_check_ld`), All Ahead Full / Come to New Heading
halving guns only, Lock On's exact re-roll gain, every order compared by pass-weighted
expected VP, Reload's exact salvo hits. The owner's third Dark Eldar fleet
(`owner_dark_eldar_succubi_990.json`). The Dark Eldar still lose to the Gothic fleet (by
262-744 in IGOUGO, 189 in AA). Since (owner: "bad and lazy judgement calls"): crit
effects measured on a copy of the ship (`hit_and_run.crit_effect_value`, exact repair chain
`p_system_down`), re-roll values computed per test from exact volley distributions
(`ai_hazards.weapon_hit_pmf` / `volley_hull_pmf` / `hits_vp`), mines followed to contact
(`ai_hazards.mine_value`), Burn Retros' exact cost; a recursion found and cut
(`plasma_ordnance_vp`). Since (owner: "do the fix first, then the planner"): the
hull-hit scale (`ai_hazards.hits_vp`: thresholds and the finishing chance over the rest of
the game; CLAUDE.md session status), then the planner's first slice (To do 34:
`src/strategies.py`, strategy roots followed for two turns in the search, a deterministic
node budget). Games: the hull-hit scale 742-126 and 438-111 (Gothic over Dark Eldar), the
planner 262-105 (Gothic) and 165-342 (Dark Eldar), all replayed exactly; normal ~136s a
game now. Owner questions answered this session: search depth vs the value horizon (the
depth is turns of moves played out; a hit's value is a formula assuming enemy fire to the
turn limit or 6 turns, the same at every level; CLAUDE.md "AI difficulty"); whether the
new scale is better than the old flat value (better by the rules' reasoning, not proven in
play: ~100 paired games, not 3; owner: pinned, not worth it now). Then the owner's four
must-fixes (CLAUDE.md To do 33) were built, REVERTED (games 4x slower, a replay
divergence; the change is `docs/patches/must_fixes_todo33.patch`; the findings and the
one-at-a-time plan are in CLAUDE.md's session status) and all four re-added since, (d) in a cheaper form. As built: a commander re-roll in
every order's and Brace's pass chance (`ai_rerolls.with_reroll`), Brace paying for the order
it forbids next turn (`ai_player.next_order_vp`), boarding crits on the target's own table
(`hit_and_run.boarding_crit_value`), raids on Dark Eldar ships valued for keel armament,
superstructure strain and Leadership losses' orders. Cost: the test suite takes ~90s (it
was ~60s): each brace worth trying now values the ship's next order, an AI order plan.
Open: whether the value horizon should shrink with the difficulty (CLAUDE.md Open
questions 2, unanswered); the remaining guessed values (To do 33); the planner's follow-ups (To do 34: easy
AI, squadron headings, plans carried between turns, the move score's firepower units in
VP). Must-fixes (a)-(d) all re-added (CLAUDE.md session status; (d): the AI's last order plan stored as `GameState.planned_orders`, recorded and replayed, read by Brace and Leadership crits); a squadron's brace costs its one order and every member's fire; the master AI's fresh plan replays (checked); next: team play (To do 22).

Earlier: Since then (see CLAUDE.md "Session status", latest): asteroid fields / high orbit, the
Impaler and slave-taking rulings, escort values by squadron, critical checks on every point
of damage; raid modifiers cancel (owner ruling; D6 + 1 - 1 = D6). Next: Eldar.

Necrons (latest): the owner's Dynasty fleet is built and plays (`owner_necrons_1000.json`,
`owner_necrons_war_1000.json`): Harvest / Dynasty lists, Shroud refits, Lord's vessel
upgrades, Crypteks, the nightmare field, bloodswarm, the negative energy veil and nebuloscope
pylons (CLAUDE.md "Necron gaps built"). Next in the owner's order: Eldar (commanders and the
Corsair / Craftworld fleet lists).

Latest owner UI reports (fixed; details in CLAUDE.md "Session status"): the map editor's
blank strip and off-screen Done button; spectator "auto-roll every pop-up" (on by default;
the fleets also deploy themselves); deployment in any order with undo / take back / start
over and a full-height panel; the on-screen log reports every hit, damage, crit, crippling,
destruction, hulk and disengage (`GameState.report`). Since (owner): the AI deploys its own
ships (To do 28), buff ships (synapse, tracking systems, Fleet Defence Turrets) deploy with a
group each and move to cover friends (`src/buffs.py`); squadron rules in one place
(`src/squadrons.py`) with organisers for the AI and players (fleet builder: squadron
selected / leave / auto escort squadrons; deployment: capital squadrons before placing, any
ship of a squadron next). Details in CLAUDE.md To do 28. Still to do (owner: noted): the AI squadrons
capital ships by a coin-flip-style draw, not by expected VP (combined fire and one command
check against lost flexibility); escort squadrons that break the rules are re-formed by the
AI at game start, in the window possibly after the Ld roll, so the new squadron's ships keep
their separate Ld instead of one shared roll (valid squadrons are never touched). Formations
by armament (`src/formations.py`) since; owner answered: a Dark Eldar squadron keeps core
p.58's four 2-hit escorts (his first fleet now has 4 Corsairs and 7 torpedo Raiders). Then To do 26 (Quick Demo: Cruiser Clash on
random terrain, fleets saved or random, the mode; `src/demo.py`) and 27 (favourite fleets on
quitting or at game over, `src/favourites.py`) built as minimal Tk versions. Then the owner's strategy notes:
CAP against torpedoes (a CAP fighter removes a whole salvo, one squadron of a wave: the AI's
salvo values count the CAP left, bays launch before torpedoes, waves are credited with the
torpedoes they unlock, and the moving player chooses craft-first or torpedoes-first contact),
Dark Eldar raid values with Incubi and Pain Frenzy for assault boats, AA Impalers' two moves,
the second Mechanicus fleet (four nova Lunars, 990). The owner's second Dark Eldar
list now costs 1000 (one Raider dropped, a Dracon added); the AA ordnance speed boost from the parent's move is an
open idea. Details in CLAUDE.md ("AI: how it decides", Dark Eldar notes, To do 13).

Finished (playable for humans and the AI, IGOUGO and alternate activation):
- Every core rules section the engine plays, all optional rules (boarding, ramming, teleports,
  hit-and-run, s.40 celestial effects, Remastered blast markers / suppression / escort VP).
- Factions: Imperial Navy, Chaos, Mechanicus, Space Marines (+ Venerable Strike Cruisers),
  Inquisition / Grey Knights, Orks, Tau (+ Demiurg, Kroot partly), Rogue Traders, Eldar (MMS
  v2.0, all 24 ships), Necrons (the six mobile ships). Fleet lists for the first eight.
- Fleet / secondary / named commanders, refits, gifts, marks, kustoms, bought torpedo types,
  mines, torpedo bombers.
- 31 booklet scenarios and the sub-plots (Decoy aside).
- Alternate activation (all three order systems), the expected-VP AI (easy, normal, expert),
  an "Auto" button on every player prompt (owner: labelled only "Auto", never "best").
- To do 15 (code review rules bugs): done.
- To do 16 (performance, headless runner): done. 4 v 4 movement phase 0.85s -> 0.28s;
  `tools/headless_runner.py` (`--no-display` needs no Tk or xvfb; `--replay-check`;
  ~650 games an hour on 4 cores; seeded games repeat exactly with `PYTHONHASHSEED=0`).
- To do 17 (recording / replay), mostly done: seeded recorded dice (`dice.DiceSource`, typed
  dice recorded too), seeded AI / cosmetic randomness (`rng.game_random`), decision events
  (`recorder`, with call depth and player-vs-flow marking), complete snapshots, saved with the
  game; AI-vs-AI games replay exactly from the roll record in both turn systems; movement
  phases replay from the recorded actions (`replay.ReplaySeat`).
- To do 18 (structure), in progress: questions through `ctx.prompt` (`prompts.py`), the turn
  flow out of the window (`game_flow.GameFlow`; `headless_game.HeadlessGame` runs it with no
  window), the action layer for movement (`actions.py`), `tools/refactor_check.sh` (16 seeded
  games; a pure refactor must not change their final-state hashes).
- Owner ruling s.11 / s.13 built (latest): a ship's macrobatteries of one gunnery type at one
  target make one combined roll; blast markers count at once for later attacks; mixing
  gunnery types may fire together (Fire dialog checkbox, AI by value).
- Merged into main (PR #2).

Needs more work (next first):
00. Owner's latest task: make the other factions playable. STATUS: Dark Eldar done and
   playable (details below); Tyranids playable too (slices 1-3, `src/tyranids.py`, the
   owner's three Tyranid fleets as files; gaps and readings in CLAUDE.md To do 19's Tyranid
   plan); next the owner fleets' gaps (Tau Protector, Orks, Necrons, Eldar). Open problems: the
   AI's Dark Eldar play (backs off until it leaves the table), torpedo salvo combining, the
   contact bonus priced by its gain, AI squadron forming (To do 28). Dark Eldar (0 / 7 ships
   playable) first, then Tyranids (0 / 9), then the catalog gaps blocking the owner's other
   fleets (Tau Protector, Orks, Necrons, Eldar; `docs/OWNER_FLEETS.md`). The Dark Eldar
   plan, in three slices with the hooks to use, is in CLAUDE.md To do 19. Slice 1 (catalog
   and fleet building) is built: `dark_eldar` / `shadowfield` rules and weapon flags
   (`de_battery`, `de_phantom`), Kabal Variants (`booklet_options.dark_eldar_options`, a
   `required_group:` restriction: exactly one), Dread Archon / re-rolls / Dracons / crew
   upgrades, the craft (Raptor, Razorwing, Slavebringer, Voidraven), plasma torpedoes
   re-rolling misses and leech torpedoes (Thrusters Damaged crits), the Raiders list
   (`dark_eldar_raiders`, `escorts_per_capital` 3, Mortalis one per three cruisers,
   Archon always required) (`tests/test_dark_eldar_catalog.py`). Slice 2 (combat and
   movement) is built too, `src/dark_eldar.py` + `tests/test_dark_eldar_rules.py`:
   shadowfields' right shift (`combat.get_column_shifts`), tracking marks
   (`Ship.tracking_marks`, one per attacking ship / squadron, placed by `apply_damage(...,
   gunnery=True)`, which every gunnery path now passes: `actions.apply_hits`, the Fire
   dialog, squadron fire; cleared in `end_phase.remove_brace_orders`), the 2+ (+1 a mark,
   max 6+) save against lances (`combat._shadowfield`), torpedoes of every kind (before
   boarding raids), bombers, mines and assault boat raids; ram tests +2D6
   (`ram_ld_dice(..., target)`), nova cannon +1D6 scatter even on a Hit (reading: aimed at
   the ship whose base the aim point is on, else the nearest under the template); their
   gunnery left shift (`de_battery`), phantom lances 1 hit on a 4 / 2 on 5+ (`de_phantom`);
   flickerfields (`ordnance.turret_hit_on` +2, not mines, max 6+); no minimum speed or
   turning distance, Come to New Heading passed automatically; Spectral Plating (no blast
   marker / cloud damage); the crit table (`tables.DARK_ELDAR_CRITICAL_HITS`: Control
   Circuit -1 Ld given back on repair, `end_phase._on_repaired`; Graviton Harness no turns;
   Bladevanes -5cm; Commanders Slain -1 Ld; Shadowfield Generators Destroyed removes the
   rule). Not yet: Superstructure Damaged's D6 per turn (1-2: a hit; Eldar have the same
   gap), the AI's values ignoring shadowfield saves. Slice 3 built
   (`tests/test_dark_eldar_special.py`): Impalers (craft "impaler", an assault boat 30cm 4+
   resilient from an impaler bay; `dark_eldar.resolve_impaler`: D6, 1 nothing, damage if >=
   Armour, then a crit vs capital ships / two raids vs escorts (judgement for the attacker's
   choice), Haemonculi make it a Fire, Brace 4+ per effect; removed at the start of the
   owner's turn, `TurnController.begin_phase`; not yet a launch capacity separate from bays),
   Pain Frenzy (+1 boarding crew, +1 raids; not yet the re-roll vs crippled ships), Incubi
   (enemy raids -1; not yet the 2D6 choose), Wych Cult (doubles troops), slave-taking
   (`take_slaves` in `resolve_raids`: +5 VP instead of a raid, Impalers D6x5, boarding +5 a
   hit / +100 Bridge Smashed; `GameState.slave_vp`, added as scenario VP; a human is asked
   via `GameState.slave_hook` (not wired to a dialog yet: humans get the expected-value
   choice), the AI takes slaves when they beat the raid's expected VP), Insatiable Greed
   (`victory_points._insatiable_greed`; the AI's `disengage_gain` knows it,
   `dark_eldar.greed_binds`). Dark Eldar are PLAYABLE now (off `UNBUILT_FACTION_RULES`; the
   Tormentor Spire still unsupported; the Transport has no cost). The owner's fleet:
   `data/fleets/owner_dark_eldar_1000.json` (990, valid). Not yet: the Mimic Engine, the
   Tormentor Spire, Only the Strong May Lead. Slave-taking asks a human (`GameFlow.
   _slave_hook`, "Take slaves / Attack" with Auto). AI problems found in headless games
   against the Gothic fleet (the Dark Eldar lose ~20-990): two general AI bugs, fixed: (1)
   Come to New Heading moves for ships with no turning distance (every escort, Dark Eldar)
   put both turns back to back, which the engine merges into one illegal turn, and the AI
   then fell back to a straight move that could leave the table (`_ctnh_moves` now needs
   movement between the turns, `_plan_move_toward` keeps only legal ones; the Navy's Cobras
   hit this too); (2) the move picker started its best score at -1, so when every move
   scored below -1 it took the straight-ahead fallback, often off the table (now -inf). Also
   no edge-trap penalty for Dark Eldar (no minimum move). Still open (AI play, not rules):
   the AI backs its fast, fragile Dark Eldar away from the Imperial guns every turn until
   they are pinned on an edge and leaving scores best, so they rarely fight; a one-turn
   horizon can't plan "strike and fall back" (it needs the expert / multi-turn planning,
   To do 14 in the port), and its hit values don't count the shadowfield saves yet.
   Owner's Dark Eldar checklist (checked, `tests/test_dark_eldar_checks.py`): Ld on the
   Eldar column (7-10), yes; Dark Eldar gunnery left shift and phantom lances (1 on a 4, 2
   on 5+), yes; Spectral Plating, yes (no blast marker or cloud damage roll); shadowfields,
   yes. Fixed from the list: Voidraven salvos lost the Dark Eldar rule (no plasma re-roll,
   no flickerfields; `fire_torpedo_bombers` keeps it); Impalers shared the fleet's launch
   bay pool (now their own, `ordnance.fleet_craft_slots(..., impaler=)` / `impaler_bays`);
   the AI valued an Impaler as one plain raid (`waves.impaler_value`: 5/6 x a crit or two
   raids + the damage chance); the AI's turret maths ignored Eldar stealth / flickerfields
   for craft and torpedoes (`ai_hazards.craft_turret_p`, `torpedo_salvo_hits(rules=)`).
   General AI fixes from the list (every faction): squadrons now take ONE command check
   (s.8; before, each escort tested its own order, so a squadron could be split and a fail
   by any member ended the fleet's orders): `AIPlayer._issue_squadron_order` through
   `TurnController.issue_squadron_order`, a failed check re-rolled for the squadron
   (`reroll_squadron_order`, recorded and replayed), ships out of formation get no order;
   a squadron is under fire if any member touches a blast marker (was the leader only);
   the AI keeps squadrons in coherency (`_coherency_term`: an end more than 15cm from every
   other member costs `COHERENCY_WEIGHT` 3.0 and more the further, judgement; "squadron"
   and "squadron contact" move goals so stragglers can rejoin) and members with ordnance
   gain `CONTACT_WEIGHT` 0.5 for base contact; after launching, members in contiguous base
   contact combine their strike craft into one wave at the target most of them chose,
   placed at the member furthest from it (`_combine_squadron_waves`, `actions.place_craft`;
   s.15). Reload Ordnance: valued per ship (`_reload_value`), now taken once for a squadron,
   with a commander re-roll by importance (`should_reroll`). Not yet: combining torpedo
   salvos, the Impaler under the hit-and-run toggle (it is an assault boat, so off with
   raids; owner question).
   Owner request, built: a fleet relying on an optional rule that is off is flagged when
   the game starts (`src/fleet_rule_check.py`, `main._show_setup_dialog._rules_ok`): bays
   carrying only assault boats / Impalers or bought assault boats, Incubi (hit and run);
   portals, a Soopa Tellyporta, honour guards (teleport + hit and run); Mega Armoured
   Boarding Parties, a Wych Cult, a Plague Ark (boarding). Innate faction bonuses (Space
   Marine teleport assault, crew raid bonuses) aren't flagged. "Yes" turns those rules on
   and starts, "No" starts anyway, "Cancel" goes back (`tests/test_fleet_rule_check.py`,
   `tools/gui_checks/fleet_rules_warning_check.py`). Not yet: the same check when a fleet
   is loaded in the fleet builder (it doesn't know the game's rules yet).
   Flickerfields on every Dark Eldar torpedo and attack craft, Impalers included, not on
   mines (owner): the engine already gave Impalers the +2 (the marker carries the
   launcher's `dark_eldar` rule; `ordnance.turret_hit_on`), now tested; fixed the AI's
   side of it: its threat model for incoming ordnance counted its turrets at 4+ against
   every torpedo and craft (`ai_hazards._turret_kills(ship, marker)` now uses
   `turret_hit_on`, so Eldar stealth and flickerfields count), and an incoming Impaler is
   valued as one (`marker_hits`: survives the turrets, then 5/6 for its crit plus the hull
   hit chance; other assault boats now survive turrets by their real hit roll).
   Owner (all Dark Eldar ordnance but mines has flickerfields: fighters, bombers, torpedo
   bombers, assault boats, Impalers; Raptors and Impalers are resilient 4+; Impalers out of
   fuel at the start of the owner's turn): every craft type checked by test (turrets need
   6+, saves Raptor / Impaler 4+). Fixed: the fuel removal never ran in alternate
   activation (`dark_eldar.remove_spent_impalers`, now called by `TurnController.
   begin_phase` and `AATurn._start_round` for both players); the AI only plans an Impaler
   strike that lands before the fuel runs out (this ordnance phase or the enemy's next;
   in flight, in the enemy's phase only that one: `_strike_option`,
   `ai_hazards.plan_strike_targets`).
   Owner: plasma torpedoes re-roll misses (checked for ship-launched salvos and Voidraven
   salvos; leech and boarding don't); the AI now counts the re-roll (and Eldar's) in every
   torpedo value (`ai_hazards.torpedo_p_hit` in `torpedo_salvo_hits`, `marker_hits`,
   `_salvo_attack_hits` for torpedo bomber salvos, which also use the flickerfield turret
   chance now). Owner ruling: Impalers count as a special type of assault boat (so they stay
   off with the hit-and-run toggle; the question is closed).
   Owner: the base contact bonus is only for squadron mates armed with the same ordnance,
   and grows with the number in contact: `ai_player.ordnance_kinds` ("torpedo", "impaler",
   "craft"), `_coherency_term` counts the same-kind mates in the contact chain from the end
   point, CONTACT_WEIGHT 0.5 each (judgement); the "squadron contact" goal aims beside the
   nearest same-ordnance mate; `_combine_squadron_waves` merges Impalers only with Impalers
   and other craft only with other craft. Squadrons by ordnance (the AI forming them) is in
   To do 28. Not yet: torpedo salvos combined, the bonus priced by what combining gains.
   Pain Frenzy completed (owner check): against a crippled enemy vessel (a Wych Cult: any
   enemy capital ship) Dark Eldar may re-roll a hit-and-run raid (`hit_and_run.
   resolve_raids`, their ordnance too), a boarding critical hit (`boarding._frenzy_crit_roll`,
   `inflicted_by`) or an Impaler critical hit (`combat.roll_critical_hit(reroll_fn=)`); a
   human is asked through the raid re-roll prompt (now titled "Raid re-roll (Wings of Fury /
   Pain Frenzy)"), the AI and Auto by `best_raid_reroll` for D6 results and, for the
   Impaler's 2D6 crit, when its extra damage is below a fresh roll's average
   (`dark_eldar.frenzy_crit_reroll`, judgement) (`tests/test_dark_eldar_special.py`).
   Incubi built (`hit_and_run.resolve_raids`: 2D6 per raid, the better by
   `raid_result_value`, both against a crippled ship) and Superstructure Damaged
   (`dark_eldar.superstructure_strain`, called by `actions.apply_move`: a D6 per turn
   command, 1-2 one damage). Dark Eldar still open: Mimic Engine, Tormentor Spire, Only the
   Strong May Lead, squadron sizes 2-6.
   Owner report: the fleet builder's armament / stats were hard to see; now a ship card
   (`fleet_builder.ship_card` / `weapon_line`, a read-only text box under the catalog) shows
   the selected catalog ship, or the selected fleet ship with its options applied: points,
   hits, speed, turns, shields, Armour, turrets, Ld, every weapon (range, FP / S, arcs,
   craft types, special flags), rules and options. Not yet: a GUI check that clicks rows.
   Owner: the tester plays with every advanced rule on: `tools/headless_runner.py --rules`
   now defaults to "all" (the set-up's eight: sunward, flares, bursts, boarding, ramming,
   teleport, hit and run, sub-plots; `ADVANCED_RULES`), "none" or a list; it now rolls the
   sub-plots before the first turn as the window does (`_roll_subplots`). The refactor check
   passes `--rules none` (its saved results were recorded with the rules off).
   Owner UI report (same session), done: deployment headings default to facing the enemy's
   zone ("auto"; `deployment.facing_enemy` / `placement_heading`; Auto-Place used 0 degrees,
   along the table, and took a scenario's 0-degree facing for none), rotate buttons, right-
   click a placed ship to turn it 45 degrees (`DeploymentState.rotate_placed`), "Undo Last
   Group" to re-place (`undo_group`); the setup wizard's AI choice is one radio (no AI / AI
   opponent / spectator; both could be ticked before), with Player 1's own difficulty in
   spectator mode (`GameState.ai_difficulty_p1`, `difficulty_for`; headless runner
   `--difficulty1`), and an "All advanced rules on / off" switch (sunward, flares, bursts,
   boarding, ramming, teleport, hit and run, sub-plots) (`tests/test_deployment_headings.py`).
0. To do 32 (owner report, playability), DONE: the owner couldn't play from `run.py`. Checked,
   all software problems (as found): the setup wizard (540x680, needs ~1820px, no scrollbar) hides its Start
   buttons; the fleet builder (1000 wide, needs ~1320) never draws Load / Save / Validate,
   so fleet-list restrictions seem not to work and fleets can't be saved; ship options and
   commanders (nova cannon refit, 45cm guns, admirals, re-rolls) exist only in the ship Edit
   dialog (double-click), which nothing points to and which is cut off too (680 tall, needs
   ~1080); with "No fleet list" it shows every list's options (kept: s.4). Windows fixed: scrolling setup and Edit dialogs with their buttons
   always shown, the builder's buttons first on its top row, "Add with options...", options
   under headings, the fleet list's rules checked live (`src/tk_scroll.py`,
   `tools/gui_checks/layout_check.py`). Also fixed: builder-saved fleets crashed the game
   (no ship ids), Auto-Place broke a 4-escort squadron's coherency, the Mechanicus refits
   weren't offered. Six of the owner's thirteen fleets are files (`data/fleets/owner_*`,
   `tools/build_owner_fleets.py`, lists in `docs/OWNER_FLEETS.md`); the other seven wait on
   catalog gaps (Dark Eldar / Tyranids, Tau Protector, Orks, Necrons, Eldar). Space Marines:
   all five strike cruisers take the Secondary Shield (owner: no limit); fixed, a variant's
   lost Tactical Flexibility now goes on the ship's own value (VP), not only the fleet
   total; every owner fleet's ship values add up to its total. Still open from the report:
   the AI doesn't deploy its own ships (press Auto-Place; To do 28). Details in CLAUDE.md
   To do 32.
1. To do 17 / 18: shooting actions done (the AI's attacks, `actions.fire_weapons` and
   friends; the Fire dialog's volley as `actions.fire_volley` on `src/fire_volley.py`;
   shooting phases replay; the Combine Squadron Fire, Fire at Squadron and Fire at Ordnance
   dialogs are actions too); the ordnance phase as actions, AI and human dialogs, and replayed;
   the end phase's decisions (teleport, raid brace, repair) as recorded `end_choice` events
   through one path for the AI, humans and a replay (`GameFlow._end_choice`,
   `replay.EndChoices`), so every phase replays (Space Marines v Orks with boarding /
   teleports / rams, `tests/test_headless_game.py`). Next: alternate activation's per-unit
   phases; then human games replay in full (seats as recorded); then the replay viewer. Found, not changed (changes AI play): AI ships meet ordnance they moved
   into only after the whole AI movement phase, a human's after each move (s.15).
1b. Built since: To do 24 / 31 (the AI list builder, `src/list_builder.py`,
   `tools/random_fleet.py`; 168 random fleets across every list keep their rules), the
   window-free fleet model (`src/fleet_model.py`), hard = a one-turn lookahead and expert
   three (owner), the shortcut audit's fixes (CLAUDE.md To do 30).
2. The rest of To do 18's plan items (tag constants and coverage test, crit-effect tables,
   one `order_allowed`, `ScenarioDef` registry, `ai_player.py` split, `mount_expected_hits` with
   To do 30's exact cached distributions (first slice built: `ai_hazards.battery_hits` on the
   real Gunnery table replaces the 0.35 rule of thumb, `BATTERY_HITS_PER_FP` 0.176 where the
   target isn't known, `past_shields` for exposure and the expert's sim; see CLAUDE.md To do
   30; next: exact counts in place of `poisson_at_least`, the wave chain by DP) (owner: exact wherever possible, DP for chains such
   as waves through CAP and turrets), `ai/weights.py`, rules out of the UI, long functions).
3. Then the agreed order in CLAUDE.md "To do": 25 (fleet building completeness, the owner's
   1000pt fleets as tests), 26-27 (demo rework, favourite fleets), 24 + 31 (AI list builder,
   random-choice log), 28-29 (AI deployment, commander placement), 22 (team play), 19 (Dark
   Eldar, Tyranids), 14 (Eldar / Necron gaps), 4-5, 13, 11 / 10 e / 8, 7 / 9, 21 (replay as the
   comparison standard), third last 20 (port, Rust), second last 23 (online play), last 12
   then 1 (ML AI, on hold until the owner says, kept separate from the current AI).

Owner decisions this session worth knowing:
- Online play (To do 23): peer-to-peer lockstep; online dice default "cheat-proof"
  (commit-reveal per roll from hash chains), "shared seed" an option; typed dice off by
  default online; a disconnect pauses (no automatic forfeit), resumable; play by mail with
  shared seed (default) or a signing dice service.
- Exact solutions over sampling wherever an exact answer costs about the same (To do 30).
- Team play design (To do 22); Meteor Storm wrecks roll catastrophic damage after deployment.

Owner decisions (latest): steps 5-8 are 25, 24/31, 28/29, then 26/27 (minimal Tk only);
the long-term window is the browser (Rust to WebAssembly), Tk for development only; Python
retired once the Rust port replays every golden game; Rust determinism designed in (libm or
fixed point, no HashMap order, single-threaded state, recorded seeded RNG); deeper AI (11,
10 e, 8) and the AI file split move into the port, exact hit odds (30) stay now; a small AA
system comparison now, big runs after the port; team play rulings in To do 22; the Decoy
with per-player visibility in the engine (CLAUDE.md "To do").
Owner questions: the last round is answered and built (CLAUDE.md "Owner rulings: answers to
the open questions, round 2": halving, low orbit facing, the forges' fields, sign-off 2 / 10 /
16 / 54 / 55 / 63-66), and so is the torpedo bomber salvo placed on a ship (CLAUDE.md "Owner
ruling: torpedo bomber salvos placed on a ship": it attacks at once, turrets first, then
carries on reduced; friends too; no launch arc; the AI parks its waves on their target and
aims the carry-on, `ai_hazards.torpedo_bomber_heading`; a wave whose target is gone re-targets
by value, `torpedo_bomber_flight_target`; AI waves fire in either player's ordnance phase; Tau
missiles, Tiger Shark salvos included, move 20-40cm in both phases; turning salvos re-target
through `approach_plan`, within their real turns). No questions open. Code review and plans: `docs/CODE_REVIEW_PLAN.md`.

Checking a change: `pytest -q` (1600 pass; `BFG_SWEEP=1` for the full ordnance sweep); `flake8 --select=E9,F src/`; GUI checks under
`xvfb-run -a /usr/bin/python3.12 tools/gui_checks/<x>.py` (spectators take a difficulty);
`tools/refactor_check.sh > after.txt` and diff with the last baseline for refactors (the
baseline changes whenever a rules fix changes play; regenerate it then).

Read this first, then `CLAUDE.md` (the living source: every owner ruling, conventions, module
notes) and `bfgxr/CLAUDE.md` (rules authority). This file is a snapshot at the end of a long
session.

## Workflow rules (owner's standing instructions)

- Branch `claude/battlefleet-gothic-simulator-3sUkl`; commit and push there
  (`git push -u origin claude/battlefleet-gothic-simulator-3sUkl`). `main` untouched.
  **No pull requests unless asked.**
- Commit trailers: the `Co-Authored-By:` and `Claude-Session:` lines from the session reminder.
  No model identifiers in commits or code.
- `bfgxr/` is the rules authority. Each new booklet zip the owner sends **replaces `bfgxr/`
  wholesale** (extract into the scratchpad, `diff -rq`, read the new part of `CHANGES.md`,
  diff `data/ships.json` by ship, then `rm -rf bfgxr && cp -a <new> bfgxr`). Never hand-edit it.
  The current install is zip 14 (CHANGES.md: update 60).
- **Never invent rules.** If the booklet is silent or ambiguous, ask the owner (AskUserQuestion
  works well), then record the answer under the matching heading in `CLAUDE.md`.
- Check what an audit or helper agent reports against the booklet yourself before acting on it.
- Owner style: short directives ("go", "continue", "yes"). Finish each turn with what is left and
  a proposed next step; ask about readings rather than guess. They answer rules questions
  precisely and sometimes paste sourcebook text.
- Web client and LAN multiplayer are on hold.

## Testing

- `pytest -q` (here: `/root/.local/share/uv/tools/pytest/bin/python -m pytest -q`): **1334
  tests pass** at handoff. `tests/conftest.py` `DiceStub` with realistic rolls
  listed one by one; assert `dice._idx == len(rolls)`.
- `flake8 --select=E9,F src/` (pytest never imports the Tk files).
- GUI checks drive the real panels: `xvfb-run -a /usr/bin/python3.12 tools/gui_checks/<name>.py`
  (that Python has tkinter; it has no pytest). Run the ones touching what you changed; full AI
  games: `gui_spectator_demo.py normal` (or `expert`), `gui_spectator_orks.py normal`,
  `gui_spectator_sm.py normal`, `gui_ai_check.py` (its
  "Traceback ... boom" is a deliberate crash test). New this session: `torpedo_types_check`,
  `fleet_list_check`, `wave_check`, `combined_fire_check`; later: `combine_capital_check`,
  `best_split_check`, `combine_split_check`, `cap_wave_check`, `teleport_ai_check`,
  `remastered_suppression_check`.

## Where things stand

`CLAUDE.md` is the single current source; this file no longer keeps copies of it (they
drifted). Read there: "Session status", "AI: how it decides (expected VP)" (everything the AI
does, with the judgement weights to tune; its first part, "Fleet strategy", lists the owner's
matchup doctrine and what of it is built or planned), "To do" (agreed order, items 1-34), "Open questions"
(two open) and every owner ruling. `docs/AI_DESIGN.md` describes the whole AI,
built and planned, in plain language (keep it in step with CLAUDE.md). This file keeps the history: owner guidance in their words,
design notes, booklet export notes and the session log.

## Earlier in the session (history; all committed and pushed)

- Hulks drift only in their owner's phase; "+D6cm on AAF" sources stack (Sigils of Quickening).
- Chapter tactics: all ten checked against the booklet; Wings of Fury re-roll is the owner's
  choice per raid.
- Torpedo types (s.16): short burn, barrage bombs, guided (Ld test, fleet re-roll, enemy player
  picks the ship that tries to take control), seeking, melta, vortex (one salvo per ship per
  game; launcher-crit explosions don't use the salvo up), inferno; Navy / Chaos / Mechanicus /
  Ork / Inquisition purchase options and game-start rolls. Melta: escorts' fires repair
  normally, hulks become burning hulks. Fix: torpedoes now attack ships anywhere along their
  move.
- Ork torpedo launcha swaps; Inquisitorial Cruiser refits, Inquisitor Lord (+re-rolls).
- Booklet exports 8, 13 and 15 installed (capital-ship-only torpedo upgrades, Chaos boarding
  torps, Space Marine battle barge sections, Demiurg fixed Ld and Bridge Smashed rule).
- **Fleet lists** (s.4) for all factions in the fleet builder (`src/fleet_lists.py`,
  `src/fleet_list_data_other.py`): list choice, list costs, section limits and ratios,
  per-points limits on the fleet's actual total, reserves, detachments, list-only options,
  towed escorts and gravitic hooks. Owner rulings recorded in CLAUDE.md.
- **Waves of attack craft** (s.25, `src/waves.py`): launch as a wave, move as one, lead-first
  ordnance interactions, one turret roll per wave, fighter turret suppression, whole wave
  removed; craft orders and splitting.
- **Venerable Strike Cruisers** (Imperium p.137): 17 designed catalog entries with all design
  options; each hangar halved separately; Ablative Prow Armour now read from profiles.
- **Shooting by Squadrons** (s.8, `combat.plan_squadron_volley`): groups by aspect, range and
  armour; squadron vs squadron with aspect choice. Fix: the Combine Squadron Fire dialog had
  crashed whenever it was opened.
- Squadron volley ruling: shields knocked down by one group stay down; only column shifts
  ignore blast markers placed during the volley.
- Torpedo rulings applied: guided (re-roll on the test, enemy chooses the ship that tries to
  take control, AI uses guided), exploding melta/vortex salvos not used up, melta burns hulks.
- **Fleet commanders for every faction** (`booklet_options.COMMANDERS`, `ORK_BOSSES`,
  `fleet_commander_options`): Navy Admirals, Chaos Lord/Warmaster, Archmagos, Tau Kor'el/Kor'O,
  Rogue Trader captains, Ork Bosses with titles (Kaptin +1 Ld). Fleet lists check the required
  commander (`fleet_lists._attach_commanders`: 750+, Explorator 1000+, Orks one per 500pts,
  RT detachment always) and a Tau Custodian needs a Kor'O. Values for the Archmagos and Tau
  re-roll costs and Ork Boss Ld came from the owner; export 31 confirms them.

- **Commander re-rolls on more Leadership tests** (Brace for Impact, target priority, asteroid
  and warp rift navigation; `movement.fleet_reroll_offered`, `GameState.ld_reroll_hook`) and
  **secondary commanders** for Navy, Chaos and Mechanicus with ship/squadron-only re-rolls
  (`Ship.own_rerolls`, `booklet_options.SECONDARY`, `fleet_max:` option restriction).

## Owner guidance on AI play (from the end of this session)

(History: the owner's guidance in their words. What was built from it is described in
CLAUDE.md "AI: how it decides"; open points are in its "To do".)

- **AI re-rolls:** holding one back is right, but only so it can be spent on something
  important. Replace the fixed "2+ left" rule (`GamePanel._ld_reroll_hook`, `_guided_reroll`,
  AI command checks) with an importance score. Important examples from the owner: a failed
  test (e.g. Lock On, target priority) on a ship that could finish off an enemy ship or push it
  past its cripple threshold, especially when it is one of the last ships still to shoot; also
  think of others (Brace for Impact on a ship about to be destroyed or crippled; disengaging a
  crippled ship worth many VP; the flagship's own checks; asteroid / warp rift tests that
  risk losing a ship). Spend the last re-roll only on high-importance tests.
- **Commander's ship (owner ruling, booklet updates 33-34):** re-rolls are lost when the
  commander's ship is destroyed as well as on Bridge Smashed: **done in code** (fleet and
  secondary commanders, tested). The opponent scores the commander's cost; it is in the
  ship's `points_value`, which `victory_points` scores (tested). For the AI:
  protecting the commander's ship matters (keep it out of harm, brace it), and when that
  ship is about to be lost its remaining re-rolls should be spent rather than wasted.

- **Hazard avoidance (owner, this session):** the AI should avoid asteroid fields, dust
  clouds, blast markers, and incoming torpedoes and mines, with a threat level per hazard
  (one mine is more dangerous than one torpedo salvo).
- **Optional blast markers (owner, this session): done.** Advanced settings "Blast marker
  rules": XR standard / Modern / Remastered (`GameState.blast_marker_rules`,
  `src/optional_rules.py`). Modern: a target in contact counts as behind its markers (at least
  one right shift for gunnery), ordnance attacking a ship in contact rolls as if moving
  through them (6 = destroyed, a wave rolls once), and a ship overlapping the base of a ship
  in contact counts as in contact (no cascade). Remastered adds: a firing ship in contact
  shifts right (lances and nova cannon unaffected: they don't use the gunnery table).
  Whole-base contact already holds (contact ignores arcs). Not modelled: Remastered's
  spill-over limit (markers from one round touching at most two ships), and overlapping
  bases for shields / speed / Leadership (only gunnery and ordnance use it so far).

- **Destroying incoming threats (owner, this session):** fighters should go after incoming
  mines (and other dangerous ordnance); when no fighters will reach a mine in time, or there
  are none, weigh shooting it with a ship's main armament. **Done (first version):**
  `ai_hazards.marker_threat_vp` scores each enemy marker or wave by the VP it threatens
  (worst ship it can reach); AI fighters intercept the most threatening ordnance in reach
  (`ordnance.ai_craft_target`, nearest on a tie); before each battery / lance shot the AI
  compares shooting the nearest enemy marker in arc (P(a 6) x its threat, a third of that
  if a friendly fighter can reach it this ordnance phase; `AIPlayer._ordnance_shot`) with its
  best ship shot, and fires at the marker when that is worth more (`combat.fire_at_ordnance`,
  now also used by the player's Fire at Ordnance dialog).
- **Fighters do the most good (owner, this session): done.** A fighter removes one marker
  it meets (s.19): a whole torpedo salvo however strong, one mine, or one squadron of a wave
  (lead first, s.25). `ordnance.plan_fighter_intercepts` allocates the fleet's fighters
  greedily by VP saved (`ai_hazards.intercept_gain`: one fighter per salvo or mine, one per
  squadron of a wave; half value if only reachable next phase; resilient craft half); a
  spare fighter with nothing useful in reach advances on the nearest enemy ship instead of
  doubling up on a covered target.
- **Combat air patrol vs strikes (owner, this session: tricky trade-off, think it through).**
  **First version built** (`AIPlayer._bay_allocation` / `_strike_option` / `_launch_defence`):
  per launching ship, greedy over its slots in expected VP (step 3 below, one ship at a time);
  CAP on the friendly ship a threat is closing on (within its move + 15cm; the fighters must
  reach that ship), free fighters at 0.75 within their reach, otherwise the strike's marginal
  value; threats our fighters already target count as covered. Not yet: fleet-wide allocation
  across carriers, option value of keeping bays loaded, CAP against bomber waves the enemy may
  launch next (reactive CAP). Plan:
  1. *Launch slots*: each ship with loaded bays offers squadrons of the craft types it can
     launch (bay strength, fleet craft limit s.15). Launching uses the bays up until Reload
     Ordnance, so a slot also has an option value: keeping it loaded keeps next turn's choice
     open (higher when the enemy is still out of reach or its ordnance hasn't launched yet).
  2. *Three uses, one currency (expected VP)*:
     - CAP fighters on ship S: VP saved = sum over enemy ordnance / waves that can reach S
       before our next ordnance phase of P(the CAP squadron stops it) x `marker_threat_vp`,
       with diminishing returns (one CAP squadron meets one enemy squadron or salvo; check
       s.26 for how many it can engage). A ship with many shields / turrets needs it less;
       the flagship counts its commander value (ai_hazards.ship_value).
     - Free fighters: the same saving for ordnance they can reach in their move (no
       double move risk), plus escorting our own bombers (fewer of them lost).
     - Bombers / assault boats offensively: expected VP on the best enemy ship in reach
       after its turrets and the interceptions its fighters / CAP are likely to make
       (ai_hazards.shot_vp style, with ship_attack_plan's suppression maths).
  3. *Allocation*: greedy across the fleet: list every slot x use with its marginal value,
     take the best, update what it covers (a threat already stopped is worth nothing to the
     next fighter; a target already likely dead to the next bomber), repeat; keep a slot
     loaded when its best use is worth less than its option value. Many enemy mines /
     torpedoes push value to CAP and free fighters; a weak enemy screen pushes it to strikes.
  4. *Tests*: lots of incoming mines -> CAP / fighters chosen; no enemy ordnance and a
     crippled enemy in reach -> bombers; mixed -> both, fighters first on the threatened
     ship.

- **Turret priorities (owner, this session):** checked against s.28 and the Ork rules and
  fixed: the split now works both ways and covers mines (mines were exempt, torpedoes didn't
  block anti-craft fire); it resets every phase for every ship (it used to last until the
  ship's own next turn); Ork turrets hit on 5+ with no split. When both kinds attack a ship in
  one phase it chooses (AI: expected hits saved; human: prompt). Owner ruling: bomber attack
  reduction still applies after turrets fired at torpedoes / mines. Also fixed: a bomber's
  expected attacks are E[max(0, D6 - turrets)] in the AI maths (was 3.5 - turrets).

### AI design (plan agreed in principle; build in this order)

One common currency: **expected victory points**, so hazards, targets and re-rolls compare.
A ship's "value at risk" is its VP (points value, x1.25 venerable, its commander's cost and
re-rolls included; the flagship counts double while the fleet still has re-rolls to lose).

1. **Hazards: done (first version).** `ai_hazards.move_hazard_vp` scores every movement
   candidate of the normal and expert AI (`AIPlayer._position_penalty` with the ship and its
   path, converted at 0.35 expected hits per point of in-arc firepower). Mines (20cm reach if
   it's the nearest enemy), torpedoes (next move line, turrets first), bombers / assault
   boats in reach, asteroid fields, warp rifts, dust clouds, blast markers crossed and shields
   lost to markers at the end. Hits near the cripple / kill thresholds weigh more. Since
   done: guided / seeking torpedo turn cones (`_torpedo_heading`) and the Burn Retros
   decision by expected VP (`_burn_retros_worth_it`).
   Original plan: (`ai_hazards.py`, used by every movement candidate, along the whole path,
   not just the end point). Threat = expected damage x the ship's VP per hit, plus speed or
   firing losses where they matter. From the rules, not invented weights:
   - mines: 8D6 vs Armour, ignoring shields, moving 10cm towards the nearest enemy every
     ordnance phase, so a mine's reach next phase is a 10cm (+ base) circle around it;
   - torpedoes: strength dice vs Armour, ignoring shields, along their next move line (speed);
     guided / seeking salvos get a turn cone; boarding torpedoes as raids;
   - attack craft heading for the ship: bombers' expected attacks after turrets;
   - asteroid fields: P(fail the Ld test) x D6 damage (shields stop it), escorts' re-roll;
   - warp rifts: P(fail) x the ship;
   - dust clouds: -5cm, and 1/6 damage only without shields;
   - blast markers: -5cm speed, shields down while touching, 1/6 damage to shieldless ships.
   So a mine (8 dice) weighs more than a 2-6 strength salvo, as the owner expects.
2. **Re-roll importance: done (first version).** `ai_rerolls.should_reroll` replaces the
   "2+ left" rule in `GamePanel._ld_reroll_hook`, the guided-torpedo re-roll and the AI's own
   failed special orders (it never re-rolled those before). Bars: 45 VP for the last
   re-roll, 25 with two, 15 with three, 10 with more; everything goes once the commander's
   ship is about to be lost (`commander_in_danger`). Brace scores lack the attack's expected
   hits when asked through the generic hook (default 2).
   Original plan: score each failed test by the VP it swings (finishing or crippling
   a target, a Brace that saves a ship, a navigation test that risks it, disengaging a
   crippled ship, the flagship's own tests); spend when the score clears a bar that rises as
   re-rolls run out (the last one only on the biggest swings); spend everything left when
   the commander's ship is about to be lost.
3. **Targeting by expected VP: done for single weapons.** `AIPlayer._pick_target` (normal
   and up) takes the target with the most marginal expected VP (`ai_hazards.shot_vp`:
   expected hits from `combat.expected_hits`, shields first, Poisson spread for P(kill) /
   P(cripple), a little per hull hit, a little for shields knocked down), counting the
   expected hits already committed to each target this phase (`_committed`), so it stops
   firing at a ship that is probably dead. Since done: combined squadron fire for the AI
   (`_squadron_volleys`) and hulks (`_hulk_shot`; Holding the Field VP still not counted).
   Since done too: the "Best for expected hits" default (`combat.best_aspect_choice`). Fixed: the AI now takes the target priority test (s.13) like the
   player's Fire dialog (`AIPlayer._enforce_target_priority`: nearest visible enemy unless
   the test is passed, once per ship per turn; re-rolls by importance); it used to fire at
   any target in arc.
   Original plan: per weapon / combined squadron fire, expected hits ->
   P(kill), P(cripple) -> expected VP; prefer finishing and crippling, avoid overkill
   (stop committing fire once the target is likely dead), don't spread too thin; hulks are
   targets when worth it (a re-rolled catastrophic result can hurt nearby enemies; no VP
   for a hulk already scored). The Combine Squadron Fire dialog gets a "Best for expected
   hits" default from the same scorer.
4. **Commander's ship: done (first version).** Its movement candidates add the enemy direct
   fire that could reach the end point next turn (`AIPlayer._flagship_exposure_vp`, weapons
   within range + the enemy's speed, arcs ignored, half weight), and it braces at a sixth of
   its hits instead of a quarter while it still has re-rolls (`ai_should_brace`). Not yet:
   keeping escorts near it.
   Original plan: movement scores its exposure (enemy firepower that can reach it) at
   a higher weight, it braces earlier, and the AI keeps escorts near it.

## Readings to confirm (my choices; the owner answered the open ones, see "Owner answers" above)

- Resilient squadrons don't stop or split off a wave (s.23); CAP fighters intercept a wave's
  squadrons in order after its turret roll (order of turrets vs CAP not stated).
- Melta / vortex launcher location taken from the torpedo weapon's arc.
- Sensors (Emperor, Oberon, both Mechanicus versions) and the grand cruisers' Comms Uplink:
  "+1 Ld at all times (max 10)" is added after the starting roll **and** after a commander's
  own Ld (a Fleet Admiral's Ld 9 on an Emperor becomes 10) (`ld_always:1`,
  `fleet_loader.roll_starting_leadership`). It stacks with a secondary commander's +1.
- Bakka "Mechanicus cruisers" for battlecruiser places: the four Mechanicus cruisers
  (Dictator, Gothic, Lunar, Tyrant) at their Explorator list costs, not the light cruisers.
- Fleet Defence Turrets: a crippled ship still gives its +1 (only base-contact massed turrets
  say crippled ships can't contribute); hulks don't. Distance is base edge to base edge.
- Master of the Fleet with only Space Marine Battle Barges (no Ultima or Venerable Battle
  Barge): any battle barge counts as the Chapter flagship.
- Emergency Energy Reserves "reduce by 25% (round down)": the 25% loss is rounded down
  (shields 2 stay 2, firepower 8 becomes 6), like "half rounding up" keeps the larger value.
  Its "Speed cannot drop below 15cm" applies while crippled, after a Thrusters crit too.
- Mark of Tzeentch AI: re-rolls a critical of 9+ on its own ship and 5 or less on an enemy.
- Troop rating: doubling / halving applies to hits remaining, the turrets added after
  ("after any other modifiers"); halving rounds up.
- Navy profile refits with no "one of" wording (Mercury's two, Tyrant's two, Mars / Overlord's
  two) may all be taken together; the grand cruisers' "may buy one of" is one only.

## Booklet export bug to report (both fixed in export update 60, checked 2026-12-02)

- `ships.json` `profile_from` is still cut off for the three Grey Knights escorts
  ("Space Marine Nova (p", "... Gladius (p", "... Hunter (p"). The game doesn't use the field.

- Eldar keel launch bays ("Keel Launch Bays S4 (Darkstar ASF 30cm, ...)") come out
  `unparsed`: the parser doesn't know the Keel location (the engine reads them from the raw
  text, `booklet_ships._eldar_bays`).

## Booklet zip 13 (updates 46-55, installed last)

Installed per the zip's HANDOFF_README. Catalog diff (stats, rules, weapons, options, notes,
Ld table, unsupported of every entry): the 195 existing entries are unchanged; 34 new ones,
Eldar 24 (MMS v2.0, update 49) and Necrons 10 (update 48), all unsupported
(`booklet_ships.UNBUILT_FACTION_RULES` plus the parser's own reasons: "Weapons Battery",
Pulsar / Phantom Lances, Eldar torpedoes, Necron weapons, three-speed movement, points "-" for
the Eldar Transport). Update 46 (Man O' War prow lances FP3) is in the Man O' War
configuration text, which isn't built (To do 5), so no entry changed. Update 47 (space hulk
rules) likewise (To do 5). Rules files renumbered (Eldar 08, Necrons 09, Orks 10, Tau 11,
scenarios 12, campaigns 13, appendices 14-20); no code opens them by name, docstrings and
CLAUDE.md updated. Built: the factions (Eldar roll the Eldar column; Necrons Default, since
Appendix 4 has no Necron column although the owner ruling says "Necron column"), the Necron
commanders with the Obelisk ruling (`booklet_options.NECRON_COMMANDERS`). AA files now in
`docs/`: the order-systems notes moved to `docs/AA_ORDER_SYSTEMS_NOTES.md`, the working notes
are `docs/AA_ACTIVATION_NOTES.md` (the path the zip's readme names), the draft PDF beside them.
CLAUDE.md: To do 9 has the Remastered escort squadron VP option, To do 14 is Eldar and Necrons.

## Booklet zip 12 (updates 44-45)

Catalog diff: only the Citadel's base (now 60mm, large). Done: the Expedition's Bastion is 255
(was 225); Demiurg Hired Reserves (`fleet_lists.DEMIURG_HIRED`, a reserve-only list of Bastion
255 / Citadel 185 offered to every list that takes reserves except Orks, Bakka, the Expedition
and the War Host; counted as cruiser reserves at the list's normal ratio, Dominion included).
Already matching: the Bastion's modular bays (one mode per turn, Reload Ordnance after either).
Not yet: the Bastion's mines as a third mode (mine launcher swaps don't exist yet), the Tau
Orbital City's hook rules (not playable), the Mercenaries rule.

## Booklet zip 11 (updates 39-43)

Table cells now use sourcebook wording. Code matches notes text in places, so the built
catalog was diffed before and after: five matches broke (Exorcist macrobattery refit, Terror
Ship launcha, Fra'al targeting matrix, battle barge and Vanguard torpedo swaps) and now
accept both wordings. Real changes: Onslaught Attack Ship speed 20cm, turrets 2; Ork Rok turns
"Special". Scenario maps redrawn (Cruiser Clash zones, Domination 5 objectives, Surprise
Attack alert area): scenarios aren't laid out by the game yet. **After every export, diff the
built catalog** (a script that dumps every entry's stats, rules, weapons and options).

## Booklet zip 10 (updates 37-38)

Faction sections and appendices now use sourcebook wording; 46 American spellings became
British (Armor -> Armour). The built catalog (stats, weapons, rules, options) is identical
before and after, so no code matched the old spellings. Rule changes, none of them modelled
yet (notes for when they are):
- Inquisitorial Fleet Detachment retinue (+15): only an Inquisitorial cruiser or a vessel
  embarking an Inquisitor of any rank.
- Daemonship materialising: no special orders, Brace for Impact included, until the END of
  its next turn.
- Ramilies / Fortress-Monastery: nova cannon / Armageddon gun D6 hits go against the quadrant
  most under the centre hole; quadrants are crippled at 6 Damage Points.
- Battlefleet Cadia: ships with a veteran captain must be squadroned; a captain may go on an
  escort squadron (whole squadron gets the bonus, lost if the marked escort is destroyed).
- Nicassar Caravan moves exactly 10cm in any direction each movement phase (still listed as
  unsupported special movement).
- Support Assets: "all must be the same type" applies only to Blackstone Fortresses (the
  engine doesn't check support asset limits).

## Booklet export 36

Updates 32-36: scenario/campaign restorations (capital ships count ½ transport capacity in
Planetary Assault / Craftworld assault), the re-roll correction above, lance values are
"firepower" everywhere, scenario and campaign wording (Extended Duty -1 to command checks
for Lock On / Reload Ordnance; campaign crippled ships -1 Ld min 6; Planetary / Craftworld
Assault subtract 1 per 500 defender VP or portion). Scenarios and campaigns aren't modelled
in detail, so these are notes for when they are.

## Booklet export 31 (CHANGES.md updates 16-31)

Done from it: commander needed for **more than 750 points** (core s.5; lists with their own
wording keep it); re-rolls lost only on Bridge Smashed; venerable strike cruisers from any
grand cruiser / battlecruiser / heavy cruiser ("non-unique" removed); Bakka escorts (Havoc,
Viper, Firestorm, Sword), Bakka battleships and Endurance/Defiant limits "or portion thereof";
Ork Bosses one per 500pts or portion; Tau Messengers per 500 or portion; Relictor in the 13th
Black Crusade; 178 booklet ships (3 Notable Xenos cutters, Courier Transport). The Archmagos /
Tau re-roll costs and the Ork Boss rules match what was built.

**Still to do from it (read the CHANGES.md entry before each):**
- Navy (update 17): **profile refits done** (`booklet_options.navy_refit_options`, each
  matched on its note text: Victory / Mercury / Dauntless torpedoes, Lunar / Tyrant /
  Armageddon nova cannon, macrobattery range and firepower changes, Targeting Matrix, Extra
  Turrets, grand cruisers' one of Prow Torps / Comms Uplink / Improved Thrusters, Cobra
  improved sensor array, assault boats +5), Mercury 3D6 catastrophic and Sensors +1 Ld.
  Not yet: torpedo bomber purchases ("TB 20cm +Npts", Navy, Mechanicus, Chaos: torpedo
  bombers can't fire their salvo yet, s.21), the Cobra's "whole squadron must match".
  **Bakka done:** starred classes +1 Turret (`fleet_lists.list_stat_changes`, applied when the
  fleet builder saves a ship taken from the Bakka list), Veteran Captains instead of Strategic
  Commanders (`list_options` / `list_excludes`), Fleet Defence Turrets on Navy capital ships
  (-2 Turrets, +1 massed turret to friendly ships within 15cm including itself, max +3,
  `ordnance.get_massed_turret_bonus`), Mechanicus cruisers in the battlecruiser places at
  Explorator costs. No mine launcher upgrade exists to remove. Still to do: Lord Admiral Rath
  (named commander, random Pride of Bakka refits). **Armageddon done:** Master of the Fleet
  (on the Battle Barge) may be the commander; no Chapter tactics (`list_excludes`) and no
  Tactical Flexibility (`no_tactical_flexibility`: its Strike Cruiser Variants pay full
  price, in the fleet total and the saved ship's points). Admirals already go on Navy
  capital ships only; no Space Marine ship has torpedo upgrades, and power rams don't exist.
- Space Marines (18): **done:** Dominion nova cannons one per 1000pts or portion, Navy lists
  one per 500 (`nova_per_points`, refits counted); Sword RSV; Dominion reserves (Navy: big
  ships per 3 strike cruisers, cruisers per 2, no escorts; Mechanicus normally at 3:1; both
  counted against the battle barge and 0-10 strike cruiser limits); Crusade 0-10 strike
  cruisers; mixed RSV + Space Marine escort squadrons roll on the Astartes table; Space Marine
  Captains (Dominion, 25, Astartes table) and veteran honour guards (+10, Crusade / Dominion,
  `group:honour_guard` with the Terminator one); Master of the Fleet on any Space Marine
  capital ship, but on a battle barge if there is one, the Chapter flagship (Ultima or a
  Venerable Battle Barge) if present (`fleet_option_errors`); specialist torpedoes (strike
  cruiser +5 / +10 less Tactical Flexibility, needs the prow torpedo variant; battle barges
  +5 / +10; Vanguard free / +5); Chapter tactics only in Space Marine fleets
  (`fleet_lists.option_allowed`). Not yet: mine launcher swaps (Navy, Crusade, Dominion),
  the -1 Ld for a mixed squadron whose Space Marine members are all destroyed, allies of
  convenience effects (attack rating), the Fortress-Monastery.
- Mechanicus (19): **done:** Mechanicus Gifts, one per capital ship
  (`booklet_options.MECHANICUS_GIFTS`): Emergency Energy Reserves (`Ship.crippled_value`:
  crippled loses 25%, the loss rounded down; speed floor 15cm), Fleet Defence Turrets,
  Advanced Engines (+5cm, `secondary_reactors` +2D6 AAF), Advanced Shields (Overloaded
  Shield Capacitors in `combat.apply_damage`, not for explosions; right column shift while
  shields are up), Advanced Weapons (Targeting Matrix, +1 dorsal lance FP), Vault of
  Technology (`mechanicus.roll_vault_of_technology` at game start; a 6 lets the owner choose,
  the AI takes Advanced Shields). Omnissiah's Victory needs 1000+pts. Already true: ordinary
  torpedoes alongside refitted ones, escort classes mixing in squadrons. Not modelled:
  Quest for Knowledge, The Prize, Experimental Ship, Sacred Technology (campaign / scenario).
- Rogue Traders (20-21): **done:** Notable Xenos cutter profiles in every list with xenos
  cutters (35 per ship, +30 per squadron: `fleet_lists.notable_xenos_cost`, saved on the
  squadron's first ship), cutters squadron only with their own type, Pthuxutl not with Ork
  vessels, Fra'al Raider not with Imperial Navy vessels, the Fra'al targeting matrix
  (`fraal_targeting`: every target closing, no right shift beyond 30cm); Wolf-Pack limits
  "(or portion thereof)". Not modelled: Man O' War configuration (the example builds aren't
  ships), Business as Usual and High-Risk Convoys (scenarios), the Nekulli's "opposing
  Tyranids" limit (no Tyranids), Pthuxutl's disruptor cannon (a lance that may also
  shoot at attacking ordnance; unsupported; the Nekulli's whisperlance is now a lance), xenos refits (10pts or less per squadron),
  the torpedo variant for generic cutters.
- Tau (22-23): **done:** the Demiurg War Host list (`tau_demiurg_war_host`: no commander,
  War Host re-rolls 1 for 25 / 2 for 75 usable by any Demiurg vessel and never lost
  (`Ship.war_host_rerolls`, `TurnController._war_host_rerolls`), more Demiurg commerce
  vessels than other cruisers incl. reserves, one Stronghold per two cruisers, 0-12 cruisers,
  Kroot 0-3 one per 750 or portion, one escort squadron per three Demiurg capital ships,
  Warden / Orca / Dhow mixing, no Demiurg-Tau squadrons, Kor'or'vesh reserves only
  (`reserve_sections`), Rogue Trader detachment may join). The Demiurg ships are playable:
  absorber fields (never slowed; collect every blast marker touched while moving, those in
  contact first, before a movement-phase command check: `movement.collect_blast_markers`;
  immune to solar flares, radiation bursts, dust clouds), cutting beam (FP 1 + collected
  markers, max 8; two markers for 30cm range: `combat.cutting_beam_firepower`; unused
  markers lost at the start of the owner's next turn), the Bastion's modular bays (owner
  ruling: S2 bays or S4 torpedoes chosen at each launch; launching either uses both,
  `Ship.mark_launched`), Demiurg VP (higher value if the fleet is all Demiurg or the enemy
  has Ork vessels). Mercenaries are done (see Disengaging). Not yet: mine launchers, the Courier Transport
  (scenario only), the Tau list's "allies of convenience" effects (attack rating), undoing a
  Demiurg move doesn't put collected blast markers back.
- Chaos (25): **done:** Planet Killer counts as a battleship (Battleships section, 1000+);
  reserves among Incursion / Crusade / Renegades (`reserve_excludes`: no Planet Killer or
  space hulk); Renegades space hulk (0-1, unplayable); renegade cruisers -1 rolled Ld and
  renegade ships Chaos crew (`stat_changes` lists of `add_rules`); Marks of Chaos (Khorne
  doubles troops, Nurgle +1 hit, Slaanesh -1 Ld to enemies within 15cm in command checks and
  disengage tests, Tzeentch re-rolls a critical it suffers or inflicts: `combat._tzeentch_reroll`,
  `GameState.crit_reroll_hook`; dedicated battleships' free Marks and crews from notes);
  Chaos Space Marine crews (+35: Space Marine boarding / raids / teleports, Astartes Ld or +1 to
  a commander's fixed Ld) and Terminators (+25); per-list rules in
  `fleet_lists._chaos_option_errors` (Incursion marks need a leader; Crusade one of each;
  Renegades / gods leader or CSM, Renegades crews per full 750, Terminators on battleships
  and grand cruisers; gods only their own Mark; same-mark squadrons). Boarding (s.32): crew
  bonuses Chaos +1, Orks +1, largest only; Ork Warboss doubles troops; Kor'vattra halve,
  Nicassar halve when boarded. Not yet: Mark of Chaos Undivided (not offered: the fleet uses
  the marked ship's Ld once per game), Tzeentch on hit-and-run crit results, Slaanesh on
  navigation tests, daemonships, Stormbird gunships, Abaddon, god boons, mine launchers, CSM
  battle barge / strike cruiser (not in the catalog), Mechanicus attackers' boarding re-roll,
  Nicassar never initiating boarding.
- Core (26-31): **checked.** Special orders are already declared ship by ship just before
  each ship moves (player dialog and AI); squadron fire combines capital ships too
  (`plan_squadron_volley`); squadron-against-squadron target sets come from range, arc and
  aspect; the nova cannon centre hole gives D6 hits. Fixed: torpedoes pass through every
  friendly ship in contiguous base contact with the launcher or combining group when fired
  (`ordnance.combined_exempt`; before, only the launcher / group was exempt). Not built (optional
  play modes, s.11): "Modern Blast Markers" (intervening blasts, overlapping bases) and
  "Remastered Blast Markers" (whole-base contact, firing ship in contact shifts right,
  spill-over limit). Ask the owner whether he wants them as game-setup options.

## Known limitations of this session's work

- Several Ork Bosses: each gets `flagship` from its option, but the engine keeps one re-roll
  pool (the first flagship's). Boss titles on other ships aren't usable yet.
- Ork kustom upgrades, clans and Nobz; named commanders (Lord Admiral Rath, Abaddon,
  Kor'O'Mesme); Space Marine Captains on Dominion reserves; Rogue Trader Bond-Captains;
  Inquisition Inquisitors (non-Lord), Elite Captains / Daemonhunters, retinues, honour guards
  and Ordos are not in the fleet builder.
- The AI uses fleet re-rolls on Leadership tests only while it has 2+ left; it never takes
  secondary commanders' re-rolls into account beyond that (they are spent first automatically).

## Fighter / bomber split and combined squadron launches (latest)

- `waves.wave_split_value(fighters, bombers, turrets, shots, cap, armour, p_turret, f_save,
  b_save, cap_save)`: expected hits of one wave. Enemy CAP intercepts first
  (`waves.cap_survivors`, resilient saves per s.23); then turret shots (innate + massed,
  binomial, never stopped by resilient saves) remove squadrons from the front (fighters first);
  surviving fighters suppress one bomber each (3 attacks); other bombers roll D6 - innate turrets.
  `best_wave_split(slots, ...)` tries every split. Example, 6 bays vs Armour 5: turrets 1-2 ->
  all bombers; 3 -> 3/3; 4 -> 4/2; with 2 CAP fighters, one more fighter each time. Resilient
  4+ bombers vs 3 turrets / 2 CAP -> 0/6 (no escort needed); resilient 4+ fighters vs 4 turrets
  / 2 CAP -> 4/2 instead of 5/1; vs 2 turrets / 1 CAP -> 1/5 instead of 0/6.
- Launch dialog "Best split" (`OrdnancePanel._best_split_plan`): shown only when the bays offer a
  pure fighter and a pure bomber type (multi-role craft use the s.27 suppression choice instead)
  and 2+ bays. A "Plan vs" target list (nearest first) fills editable Bays / Turrets / Massed /
  CAP / Armour fields (owner request: enter expected reactive CAP, or hold bays back); "Reset"
  refills them; the note says "custom values" once edited. Resilient saves (own fighters /
  bombers from the craft profiles, enemy CAP from its markers, all editable) go through
  `waves.cap_survivors` (exact recursion over CAP interactions, s.23 rules incl. the used save
  and both-pass removal), then the turret roll. Wave size < bays: lone and CAP fighters are
  launched outside the wave in the same launch (`extra_vars`). The combined launch dialog has a compact version (target, wave
  size, CAP) and the AI launches the planner's mix (`AIPlayer._wave_split`). The engine now
  resolves CAP against incoming groups lead first before the turret roll
  (`waves.resolve_cap_vs_group`), matching the planner.
- Combine Ordnance Launch (s.15) groups only members of one squadron in contiguous base contact
  (`contiguous_contact_groups` per `squadron_id`), capital ships included; unsquadroned ships in
  contact no longer combine. GUI checks: `combine_capital_check.py`, `best_split_check.py`.

## Session log (latest session, newest last; history)

All work committed and pushed on `claude/battlefleet-gothic-simulator-3sUkl`; 1075 tests pass,
`flake8 --select=E9,F src/` clean, all GUI checks pass.

Latest items, newest last:
- Wave planner in the launch dialogs (resilient saves, partial launches with lone / CAP
  fighters, editable inputs; compact version in the combined launch dialog); the AI launches the
  planner's mix (`AIPlayer._wave_split`).
- Combined ordnance launches only within a squadron (capital ships too).
- The engine resolves CAP against incoming craft lead first before the turret roll, with s.23
  saves (`waves.resolve_cap_vs_group`; both-pass removal also in `resolve_fighter_intercept`).
- AI respects armament crits (`combat.weapon_disabled_by_crit`).
- Wings of Fury re-rolls by expected VP. Owner rulings: Engine Room kept, escorts re-roll results
  under 4, and armament crits are valued by what the weapons threaten at the target's NEXT
  shooting phase (reach = range + movement before it; in arc now or after one turn at 0.75),
  weighted by the chance damage control hasn't repaired them (`p_crit_unrepaired`).
- Resilient saves: owner confirmed the booklet (against any other ordnance, never turrets).
- Bombers vs assault boats by expected VP (multi-role attack mode, the human prompt's Auto
  (best), AI carrier launches). Fixed on the way: the raid value of a destroying hit on a 1-hit
  escort counted the ship twice.
- AI CAP vs strikes, first version (To do 1): per carrier, fighters to CAP / free only when
  a threat is worth more than the next strike squadron.
- AI shoots enemy hulks when the re-rolled catastrophic damage would blow up among enemies
  (`ai_hazards.hulk_shot_vp`, `AIPlayer._hulk_shot`); AI hits on hulks now reach
  `apply_damage` (they were dropped before).
- AI voluntary disengagement by expected VP (`ai_hazards.incoming_hits / disengage_gain`,
  `AIPlayer._consider_disengage`); tune on the owner's feedback (one-turn horizon, Poisson risk).
  Threat per weapon mount (`ai_hazards._mount_bears`, owner: good positioning lets a ship fire
  both broadsides at different targets; never both at one), and the enemy focuses fire
  (`enemy_fire_plan`, owner: optimal play concentrates fire rather than splitting it): each
  mount goes wholly to the target it adds most VP to, biggest mounts first, so fire piles onto
  a damaged ship until it is likely dead and then moves on. Reusable for brace / positioning.
- AI ordnance focus by expected VP (owner: focusing on easier targets is optimal): torpedoes,
  strike launches and craft in flight (`_best_torp_target`, `_strike_option`,
  `ai_hazards.plan_strike_targets`), from the enemy's actual state after shooting plus the
  phase's planned ordnance. Gunnery does this already (`shot_vp` with `_committed`). Owner
  asked "does the AI focus / position for it?": guns, ordnance and positioning now all do
  (positioning: next item).
- AI fleet focus positioning (first version): `ai_hazards.fleet_focus_targets` picks one
  enemy per turn by the VP the fleet's guns in reach would add (easier / damaged first); ships
  that can reach it plan their moves against it, keep 0.3 weight on their nearest enemy, and
  pay half the hits the enemy could focus on their end position
  (`ai_hazards.position_exposure_hits`).
- Bombers always attack the lowest Armour value (a rule, s.20; the owner asked for it everywhere). Checked everywhere; the AI's hazard
  maths for incoming bombers used the facing Armour and is fixed (`ai_hazards.marker_hits`).
- AI Shooting by Squadrons: `AIPlayer._squadron_volleys` combines each squadron's batteries
  into one volley (combat.plan_squadron_volley / resolve_squadron_volley) at the best
  expected-VP target that is every contributor's nearest valid target.
- Owner asked whether Tau-style forward arcs are accounted for: yes; (L/F), (R/F) mounts are
  two weapons with overlapping front arcs, and the AI planners treat them per mount (tests in
  `tests/test_ai_forward_arcs.py`).
- Owner: not all ships turn alike (Tau Protector 90 degrees, Hero 45). Every turn allowance in
  the AI (threat model `_mount_bears`, Wings of Fury `_weapon_can_bear`, move planning) reads
  the ship's own `turn_angle`; a test pins it.
- Hazard maths: seeking / guided / Tau torpedo turn cones (`ai_hazards._torpedo_heading`,
  `_in_turn_cone`; guided salvos now at the launcher's real Ld, see below).
- Hazards in the AI's targeting (owner check): battery values include column shifts
  (`expected_hits(..., gs)`), torpedo / strike targets weighted by
  `ai_hazards.ordnance_path_survival` (mirrors the engine's terrain rules). Owner answers on
  dust clouds built: a cloud in the line of fire shifts macrobatteries but doesn't stack with
  blast markers; attack craft in a cloud die on a 6.
- Owner: craft (and turning torpedoes, within their turns) can fly round obstacles:
  `ai_hazards.best_route` (detour waypoints), used by strike targeting and by AI craft movement
  (`ordnance.craft_target_point`, AI-owned craft only).
- AI: guided salvos use the launcher's Ld (`guided_turn_chance`); Burn Retros by expected VP
  (`_burn_retros_worth_it`); escorts screen the commander's ship for massed turrets (base
  contact, s.29) while ordnance threatens it (`_screen_bonus`).
- Owner: turning torpedoes aren't all Ld-based. Hazard maths per type (s.16, s.09): boarding
  torpedoes turn freely within 45; Tau missiles turn 45, reach 40cm, 5/6 strength; guided at the
  launcher's Ld; seeking at the nearest enemy; the rest straight. Torpedo bombers (s.21) still
  count as bombers until To do 3 builds their salvos; owner: a wave of 4 torpedo bombers
  becomes one combined strength-8 salvo (s.21: waves combine like a squadron in base contact).
- Owner: kills / cripples now count the damage they prevent (`ship_threat_vp`) and the chance a
  kill explodes among nearby ships (`death_explosion_vp`); movement avoids ships about to blow
  up and a dying ship hugs enemies (`explosion_position_vp`). Torpedo-bomber salvos last one
  phase (s.21); owner ruled on Tau Tiger Shark salvos (CLAUDE.md: S2 Tau missiles, 20-40cm,
  removed that phase, no strength-loss roll). Torpedo bomber options
  ("TB 20cm +N") are on 19 carriers: Navy 6, Mechanicus 3, Chaos 10, plus Tau Tiger Sharks
  (full list in CLAUDE.md To do 3; the owner corrected an earlier, incomplete list).
- AI CAP vs strikes fleet-wide (`AIPlayer._plan_fleet_defence`): threat slots go to the
  carrier whose strike loses least; carriers no longer each send a fighter at one salvo.
  Each carrier then takes the exact best number of defence slots (`_best_defence_count`:
  strike values are convex, so one-at-a-time comparisons misjudged them), and enemy carriers
  with loaded bombers / boats in reach of our ships create CAP-only slots
  (`_anticipated_strike_slots`, weight 0.5, judgement: owner feedback welcome).
  Fighters already on CAP now cover the launched threats closing on their ship first, and
  carriers keep their bays loaded while no enemy ship is within three moves of their fastest
  craft and no enemy ordnance is in play (Reload Ordnance needed after a launch, s.15).
  Torpedo launch lanes (`AIPlayer._torp_lane`): the AI aims down the heading worth most
  that still meets the target. Owner: friendly fire is negative VP, so each lane counts the
  ships the salvo hits on the way (s.15: it attacks friend or foe and carries on weakened):
  our ships cost their damage's VP; it holds fire when the result is a net loss.
- Owner: lead torpedo targets. `AIPlayer._torp_lead_plan` samples the target's next move
  (`ai_hazards.enemy_move_samples`: minimum move, turning distance, Burn Retros / AAF dodges)
  and scores each heading over the launch move, the enemy's movement (running into the
  parked salvo) and the enemy's ordnance phase; `DODGE_WEIGHT` 0.5 is judgement (owner
  feedback welcome). Owner: closing easiest, abeam hardest, receding between. Built with a
  second-turn horizon (`LATER_TURN_WEIGHT` 0.5) and a course prior (`MOVE_TURN_WEIGHTS`: 40%
  straight, 15% each turn); at 40cm: closing 0.64, receding 0.34, abeam 0.32. Torpedo path hazards now use the
  marker's width (`torpedo_path_survival`). Turning salvos steer ahead of their target.
  Owner: target size; contacts use each ship's base (large bases easier to hit; closing
  battleships, 15cm before turning, can't sidestep), in our aim and in `marker_hits`.
- Owner: turning salvos that roll against Armour (Tau missiles, Ld-guided, boarding) plan
  approaches for the weakest facing they can reach (`ai_hazards.approach_plan`: launch
  heading, then a 45-degree turn per move, four moves deep; facing from the contact point;
  phase weights, Ld odds, Tau strength loss), used at launch (`_approach_for_launch`),
  recorded on the salvo (`torp_target_id`) and followed in flight (`salvo_approach`,
  `ordnance_movement._ai_salvo_turn`, `_steer_guided_missile`). Under 25ms a plan.
- Owner: sooner beats later. `ai_hazards.phase_weight(k)` (0.85 per ordnance phase, x 0.5 from
  the next game turn: 1, 0.85, 0.36, 0.31) weights hits in `approach_plan` and the lead plan;
  `travel_discount` shares `PHASE_DISCOUNT`.
- Two-waypoint routes for craft and turning torpedoes (`best_route`: detours of detours).
- Loaded torpedoes count in the move score (`_arc_score`): the AI steers to end with the
  target in its launcher's arc and reach.
- Several focus targets (`ai_hazards.fleet_focus_assignment`): each ship's guns where they add
  most VP given the others' (no overkill; a covered kill frees ships for the next target).
- Holding bays within reach by option value (`AIPlayer._hold_bays`): hold when
  (1 - reload odds) x next turn's launch or CAP value > launching now.
- Expert AI search uses the normal AI's expected-VP terms (`lookahead_ai`: hit maths, focus
  without overkill, torpedoes, explosions, shields per turn, real table; leaf = banked VP +
  next turn's expected swing at LATER_TURN_WEIGHT). Expert spectator games run clean.
  The spectator GUI checks take a difficulty argument (`... gui_spectator_demo.py normal`).
- Owner: carrier doctrine. With more launch capacity, kill the enemy's carriers for air
  supremacy (their bays count in `ship_threat_vp` via `bay_threat_vp`: strikes + denial of
  ours); with less, protect our carriers (`_carrier_exposure`) and fly more CAP /
  interception (`_anticipated_weight` scales with the air balance).
- Owner: enemy carriers threaten our strikes (a smaller air wing playing defence can cut a
  wave of 8 to 2); strike targets outside their umbrella. `strike_timeline` now also counts
  enemy fighters already in flight (`airborne_intercept`), the planner mixes every
  interception case and chooses its split against them.
- Owner: co-ordinate bombers and missiles (turret split, s.28; not against Orks):
  `ai_hazards.turret_split_gain`, planned arrivals in `AIPlayer._ord_arrivals`, scored by both
  the strike planner and torpedo targeting.
- Owner fleet-strategy notes this stretch (all in CLAUDE.md To do 8, not hard rules: "it
  depends on the matchup"): crossing the T / both broadsides busy (gun-heavy Imperium, e.g.
  Lunars), kiting (Chaos, or any fleet that out-ranges and out-moves its enemy on average),
  Tau prow-on only when the enemy is about to be in range; firepower by range bracket, fleet
  vs fleet and ship vs ship (brackets 0-15 for Ork Heavy Gunz, unique to Orks; 15-30; 30-45;
  45-60 for Chaos 60cm guns; 60-150 for artillery such as the Nova Cannon, 30cm minimum; e.g.
  a Tau Merchant out-guns a Lunar at 30-45cm, not 0-30cm); a speed edge to get out of the
  enemy's main arcs (e.g. a Lunar's rear); a hit-point edge (Orks) to think about boarding and
  ramming (the AI plans neither yet); teleport attacks both ways (8 j). First step for all of
  them: exposure that respects our Armour facing (8 a).
- Owner checked my understanding of the turret split (s.28): it blocks only the shoot-down roll
  (one die per turret plus massed, each success removes a squadron or a torpedo); bombers'
  attacks are still cut by the ship's own turrets (s.20: "still applies even if the defending
  ship fired its turrets at torpedoes or mines"). So against a high-turret ship bombers gain
  little from the split; missiles gain most when the turrets go to the bombers.
- Owner ruling: keep the Remastered turret-suppression toggle and follow Remastered p.82
  exactly (each fighter in the wave +1 attack to the wave's total, capped at surviving bombers,
  needs one; shot-down fighters still count, CAP-intercepted ones don't; turrets take fighters
  first; no fixed 3 attacks, that's XR only). Built and tested against p.82's two worked
  examples; the planner and AI follow the mode (CLAUDE.md owner rulings).
- Toggle audit (owner: check the other toggles too): boarding and ramming are gated for
  players and resolved only when on; Fighting Sunward / Solar Flares / Radiation Bursts (s.40)
  aren't built, their toggles do nothing (settings now says "not built yet", To do 6); the
  Remastered turret-suppression toggle isn't a booklet rule (open question then; since
  answered: keep it and follow p.82, built, see above).
- Owner: the hit-and-run toggle covers every raid: off, assault boats, boarding torpedoes and
  teleport attacks are disabled for the players too (`ordnance.craft_type_allowed`,
  `launch_torpedoes`, `check_teleport_eligibility`; multi-role craft still fly as fighters /
  bombers). Tests that play raids use `tests/conftest.make_gs_raids`.
- Owner: a disabled optional rule (e.g. teleport attacks) is neither valued in the AI's moves
  nor attempted. Recorded in CLAUDE.md "AI: how it decides" with an audit: hit-and-run is
  respected; boarding / ramming / teleport aren't valued yet (new terms must check their
  flags); gap then: Remastered turret suppression wasn't followed by the planner (since fixed:
  `waves.wave_split_value` follows the mode).
- Fixed: the AI's teleport attacks went to the human's dialog in its own end phase; it now
  raids the eligible target worth most per raid (`tools/gui_checks/teleport_ai_check.py`;
  teleports are an optional rule, `GameState.rule_teleport`).
- Spectator checks: expert games get 180s (they took ~75s of the old 90s limit and one run
  under load went over).
- Owner request: a new To do item 7, scenarios and sub-plots in the engine and the AI (after
  items 1-6). Brief tidied: CLAUDE.md now has one "AI: how it decides" section and a To do of
  open items only (renumbered 1-7: tuning, strike planning at arrival, mines / torpedo
  bombers, commanders and options, unplayable units, smaller gaps, scenarios); this file keeps
  history and points to CLAUDE.md instead of copying it.
- Design notes from the owner discussion: "Bombers vs assault boats" and "Ordnance strike
  planning" below.
- Owner notes on special orders: orders come before the move, so Lock On is worth it when an
  enemy WILL or CAN be in arc after it; a failed command check ends the turn's orders (s.2), so
  orders must be prioritised. Recorded as To do 10.
- Owner: the expert AI (5 turns ahead) must know the turn limit and play riskier when behind
  near the end, safer when ahead (To do 2); the AI must play every scenario's own win
  conditions, Domination being only one example of many (To do 7).
- New `docs/AI_DESIGN.md`: the AI in plain language (values, weapons, movement, targets,
  fighters, candidates, look-ahead, weights, win conditions, difficulty levels, gaps), sent to
  the owner.
- Owner's AI design feedback (file reviewed against the booklet), recorded as To do 11 / 12 and
  in To do 1 / 10. Checked in code: gunnery values subtract shields; the per-hit value is 0.2 x
  points / starting hits (doc wording fixed); Ork turrets 5+ and fire at everything; mines home
  on the layer's enemies, 10cm (gap: the AI's mine hazard ignores turrets). Bombers-lowest-
  Armour attributed to s.20 (a rule). Brace rules recorded: a failed command check doesn't
  block Brace; a failed brace blocks that ship until the attacker has finished; decided per
  weapon, tried once per attacker per turn (owner: fail against a ship's batteries and you
  can't brace against its lances). Brace has a cost, to be priced (To do 11 c). Weight tuning
  (CMA-ES, last) and a learned evaluation (after 11) agreed.
- Fixed: the AI's fire asked the target to brace once per firing ship, so a player who
  declined against its batteries wasn't asked before its lances; it now asks before each
  weapon (`AIPlayer._offer_brace(ship, target, weapons)`, `tests/test_brace_timing.py`).
  1076 tests pass; brace, spectator (normal, Orks, Space Marines), siege, Ork fire, squadron
  fire and AI GUI checks pass.
- Fixed: the AI's mine hazard counted 8D6 flat; it now counts the turret roll that cuts a mine
  to 4D6 (`ai_hazards.mine_attack_dice`). The player's Fire dialog asked the target once for
  all weapons fired together; it now fires batteries, then lances, then the nova cannon, asks
  before each kind and applies each kind's hits before the next question (hits rolled before
  the brace get no save; hulks still take the volley at once). 1077 tests; brace, fire dialog,
  hulk fire, siege, combined fire, Heavy Gunz, Ork fire, gui and spectator checks pass.
- Built (To do 2): armament crits are valued over the target's later shooting phases too, up
  to `CRIT_HORIZON` 3 and the turn limit (two more end phases of repairs each, a turn's more
  movement in the reach, `phase_weight`); Wings of Fury decisions in the tests are unchanged, a
  weapon out of reach next phase is now worth a little (`tests/test_raid_reroll_value.py`).
- Built (To do 2): craft already in flight are re-targeted with the same interception cases as
  planned strikes (reactive CAP, other carriers' launches, fighters flying;
  `ai_hazards.interception_cases`), so a wave in flight avoids an enemy carrier's umbrella.
- Built (To do 2): fighter / bomber strikes may launch as two waves when enemy guns can shoot
  the waiting wave (`AIPlayer._two_wave_value`, `ai_hazards.split_wave_survival`): split vs a
  1-turret target under two gunships, one wave vs 4 turrets or with no guns. 1081 tests.
- Built (To do 2, owner's turn-limit risk preference): with a turn limit the expert AI's leaf
  is the chance of winning (`lookahead_ai.win_score`: margin vs the spread of the fighting to
  come over the turns left, plus a small VP tie-break); behind on the last turn a brawl beats
  staying out of range, ahead the reverse. Expert spectator game 71s. 1083 tests.
- Built (To do 2): the normal AI's risk preference for disengaging and re-rolls
  (`ai_hazards.game_risk`, `certainty_equivalent`; `ai_rerolls.should_reroll` drops its bars
  to the lowest on the final turn). 1086 tests.
- Built (To do 11 b, minimum): the expert AI's root moves pay the normal AI's path-hazard cost
  (`move_hazard_vp`), so it takes a move clear of an asteroid field it would otherwise clip.
  Expert spectator game 76s. 1087 tests.
- Built (To do 8 a): exposure respects our Armour facing (`ai_hazards.mount_hits`, used by
  `position_exposure_hits` and `enemy_fire_plan`); prow-on (6+) is half as exposed as side-on
  (5+) to an enemy broadside. 1088 tests.
- Built (To do 8 f, the table): firepower by range bracket, ship vs ship and fleet vs fleet
  (`ai_hazards.bracket_matchup`, `fleet_bracket_table`, `best_bracket`, `nova_expected_hits`,
  `past_shields`); the owner's Merchant / Lunar example comes out right. Movement doesn't use
  it yet (11 a, 8 c). 1093 tests.
- Built (To do 11 a, first slice): turn points, a 50% distance, and the guns-to-bear and
  range-band goals in `AIPlayer._move_candidates`; every candidate validated by the engine.
  1096 tests; normal, Ork, Space Marine and expert spectator games pass.
- Owner notes on alternate activation (optional ruleset, not the booklet): three selectable
  activation-order systems, System 3 (adjusted bag) the default; recorded as CLAUDE.md To do
  13, notes kept in `docs/AA_ACTIVATION_NOTES.md`. The edge-share check values reproduce from
  the notes' formula. The AA working notes and the draft PDF aren't in the repo (asked for).
- Owner notes on movement: target-directed candidate moves (goals per target and fleet-wide,
  a small fallback grid, the hybrid with a denser grid, hill-climbing, a source diagnostic)
  replace the 15-degree heading steps; recorded as To do 11 a.

Next (To do 2 done this session apart from scenario points, which wait on To do 7): the rest of 11 a (more goals, refinement,
the coordination pass; its prerequisites 8 a and 8 f are built), then items 3-7, 9, 10
and the rest of 11 (item 3 carries the full torpedo bomber rules incl. combined wave salvos, one-phase
salvos, the AI changes they need and the Tiger Shark ruling), then 12 (learned evaluation);
item 1 (weight tuning) last and on hold. Owner: "the order isn't hugely important"; follow
the dependencies (8 a Armour facing and 8 f range brackets before 11 a's target-directed
candidates), so item 8 is no longer an open question.

### Session after booklet zip 13 ("keep going until you finish all tasks")

All committed and pushed; CLAUDE.md holds the detail of each. In order:
- Zip 13 installed (Eldar, Necrons, Necron commanders, AA docs, the Remastered escort VP option).
- To do 2 finished but scenario points: priced Brace with the risk preference, strikes and the
  guns a disengaging ship gives up by certainty equivalent, the expert simulating its own
  ordnance in flight.
- To do 11 a: more goals (prow-on, rear arc, second target, escort support, Lock On next turn,
  boarding reach), hill-climbing, the denser grid, the support move order, the expert root
  using the candidates.
- To do 3 done: mine launcher swaps, mines laid by the AI, launcher crits; torpedo bombers and
  Tiger Sharks (purchases, salvos, limited fuel, player button, AI).
- To do 4 parts: Grand Master, Elite Daemonhunters / Captains, Bond-Captains, Mark of Chaos
  Undivided, Stormbirds.
- To do 6 done: Demiurg undo, forced fleeing enforced, s.40 (Sunward, flares, bursts).
- To do 9 / 11: Auto (best) on every prompt (Brace, order re-rolls, Vault), Nova Cannon,
  repairs and blast marker removal by value, batteries before lances, scale-free re-roll bars,
  Easy softmax moves, the plasma overload's ordnance value, the first-turn roll-off.
- To do 10: Lock On and All Ahead Full by value, check-order risk, re-rolls counting blocked
  orders, Burn Retros paying the lost teleport.
- To do 8: both broadsides busy, kiting, teleport offence / defence / brace, boarding and
  ramming.
- To do 13: the activation-order core (`src/activation.py`), check values reproduced.
Readings flagged for the owner: Necrons roll Default Ld (no Necron column in Appendix 4); light
cruisers aren't "cruisers" for the mine swap; the Bastion pays +5 a bay for its mine mode;
Stormbird bays halved each (rounding up); s.40 toggles stand for the battle being in range of
the effect and one flare / burst die each; the burst's re-roll limit applies to every re-roll.
GUI checks now answer Brace and order re-roll prompts by replacing `choice_dialog.yes_no`.
Later in the same session:
- To do 4: Ork kustom upgrades, the Nob, Big Mek repair die, Goffs / Evil Sunz; god-fleet
  boons (Veil of Lust, Siren's Summon, Miasma (gunnery and ordnance), Plague Arks); named commanders
  (Rath, Abaddon, Kor'O'Mesme).
- To do 5: Zzapp Gunz, Kustom Kannon, the Planet Killer's Armageddon Gun (Slamblasta, Hammer
  and Planet Killer now playable).
- Rules fix: only the defender adds turrets to troop rating (s.32); ten boarding tests that
  encoded the old behaviour were corrected.
- AI: lance values use each weapon's hit roll (`ai_hazards.lance_p`).
Known gaps flagged in CLAUDE.md beside each item: Armageddon reload malfunction (the command
check keeps only its total, so doubles can't be seen), More Dakka / Bad Moons / Deathskulls /
Blood Axes / Snakebites, Abaddon's "You Have Failed Me", Rath's random refits, Warp Beasts / Berzerker Tide /
Strands of Fortune, daemonships (the next big rules item: they touch every targeting and
ordnance path), the AA round wiring. In ordinary games the AI rarely gets the chance to board
or ram (no contact or dead-ahead target arose in the Ork spectator runs with both rules on);
the mechanics are unit-tested.
Tests at the end: 1172 pass; every GUI check passed in the last full run (the later
Armageddon / Kustom Kannon changes were checked with the checks they touch).
Then ("go" after the brief update), all pushed:
- Miasma of Pestilence's ordnance part (ordnance attacking it dies on a 6, any blast marker
  rules); the AI's ordnance values count it and the Modern / Remastered blast-contact roll
  (`ai_hazards.attack_survival`); `tools/gui_checks/miasma_check.py`.
- Siren's Summon against plain Leadership tests: voluntary disengage tests can't be taken
  (`blocked`; a squadron tests from a member outside 15cm), forced ones fail (asteroids, warp
  rifts, guided torpedo control, Heed the Machine Spirit); the AI's disengage value knows.
  Reading to confirm: an escort squadron's off-table / forced tests are `blocked` too.
- To do 10: Reload Ordnance by value (`_reload_value`) and Come to New Heading by value
  (`_ctnh_moves` two-leg moves, `_ctnh_gain`); only 10 e's small Brace items remain.
- To do 11 a: safety goals (hazard tangents), disengaging valued at the end position
  (`_disengage_spot`), one round of the coordination pass (`_coordination_plan`, `_ships_at`).
  The expert's root moves under Come to New Heading stay one-turn (not yet two).
Tests: 1183 pass; spectator games (normal, expert, Orks, Space Marines) pass.
Owner (latest): don't start learned evaluation (To do 12) or weight tuning (To do 1) until
told to; when started, the experimental ML-driven AI stays separate and never replaces the
current AI.
AA progress (after "go"): `src/aa_round.py` (settings, scheduler for all three systems),
`src/aa_turn.py` (`AATurn` round driver; GameState `turn_system` / `aa_settings` / `aa_state`)
and the AI's per-unit entry points (`aa_command_phase`, `aa_phase_start`, `aa_move_unit`,
`aa_shoot_unit`, `aa_pick_unit`, `aa_choose_first`) are built and tested (1195 pass). Still to
do: GamePanel wiring (an AA option in the settings / new-game dialog, a phase flow that walks
`AATurn`, human activations by clicking a ship of the side to act, AI activations, the
ordnance phases A / B calling the ordnance movement with `may_move_ordnance`, launches only in
`launch_allowed`, both end phases), Brace as a command-phase order (reactive prompts off in
AA), boarding / ramming locked on declaration and resolved in the end phase, passing for the
AI, System 1 forcing, then the experiments.
AA, later in the same run (all pushed, 1200 tests): GamePanel plays AA (`src/aa_panel.py`;
Advanced settings: turn system, order system, phase order, launch phase, System 1 forcing),
AI-vs-AI in all three systems (`tools/gui_checks/gui_spectator_aa.py <mode>`) and a human
against the AI (`tools/gui_checks/aa_human_check.py`); Brace as a command-phase order (no
reactive prompts in AA), boarding and rams lock both ships with rams resolved in the end
phase, AI passing in movement, System 1 forcing (humans; the AI doesn't force), a human
activation limited to one unit. First-form AI choices flagged for the owner: unit order on a
draw (shooting: best shot now; movement: least engaged first), the System 3 choice (take it in
shooting, give it away in movement), passing (movement only, while the enemy has units left),
command-phase Brace by `brace_value` on the round's incoming fire. AA AI uses the normal AI
even when the game is set to expert.
Experiments: the PDF's Appendix B fleets are Imperial (Armageddon Sector) against Eldar
(MMS Corsair), so they wait on To do 14 (Eldar); an Imperial-only escort-splitting run is
possible now but isn't the owner's matchup. Each AA spectator game takes ~75-80s through
the GUI, so a batch needs a headless runner or a long background run.
Eldar started: `src/eldar.py` (speeds by the sun, MMS two-move validation, order limits,
holofield shift / save, Fragile), tested, not wired in (CLAUDE.md To do 14 lists the next
steps and the readings to confirm: the 45-degree sun aspect, crippled -5cm on every speed).
Eldar then wired in and made playable (all pushed, 1212 tests): catalog, holofields, Eldar
batteries, pulsar / phantom lances, Fragile, turrets and stealthy ordnance, torpedo re-rolls,
the Eldar crit table, MMS movement in the engine and the AI, AAF 5D6, no Burn Retros, the
phenomena rules; AI-vs-AI Eldar vs Imperial plays in IGOUGO and AA
(`tools/gui_checks/gui_spectator_eldar.py`). Readings to confirm are in CLAUDE.md To do 14
(sun aspect, crippled speeds, pulsar chains per die, stealth floor 6+, no blast marker speed
loss for Eldar moves yet).
Next: Necrons (To do 14), the AA experiments (now possible with Eldar; Appendix B's lists
need Eldar fleet lists or hand-built fleets), 7 (scenarios), the rest of 4 / 5.
Eldar gaps still open (CLAUDE.md To do 14): fleet lists (Corsair, Craftworld), Kinship and
Heroes, Void Dragon, Ghostships, Dying Race, bombers' re-roll and fighters' save per wave,
holofields against non-lance direct attacks, Superstructure Damaged, a second prow crit, the
AI's lance values ignoring the holofield save, Come to New Heading's extra turn in the AI's
MMS moves, the move dialog's MMS help (the either/or ships are built since: weapon
choices as required options, Ghostship and Shadowhunter rules).
Necrons then built and made playable (all pushed, 1226 tests): `src/necrons.py`, the catalog
(reactive hulls, lightning arcs, particle whips, star pulse generators, portals), reactive
hull saves and braced / hulk Armour 4+, lightning arcs vs closing, particle whip bypass, the
Necron crit table, immunities and 4+ repairs, power conservation / alert levels / awakening /
double VP, Without a Trace, the inertialess drive, the star pulse generator (engine, AI, Fire
dialog), portals; `tools/gui_checks/gui_spectator_necron.py igougo|aa`. Gaps and readings in
CLAUDE.md To do 14 (alert per hit, inertialess turn every 20cm, star pulse hits stopped by
shields, Jackal's 6 hits as starting hits, portals under the teleport toggles).
Export gap to report: Eldar keel launch bays come out unparsed (see "Booklet export bug").
Notes for GUI checks: `gui_spectator_demo.py` / `_orks` / `_sm` need `normal` / `expert`;
`gui_spectator_aa.py <mode> [shoot_first|move_first]`; `gui_spectator_eldar.py igougo|aa`;
`aa_human_check.py` (stubs `choice_dialog.choose`); a GUI check that drives ordnance
contacts calls `panel.ordnance._resolve_ship_contacts` (OrdnancePanel holds the mixin). AA
reference: docs/AA_ORDER_SYSTEMS_NOTES.md (the source) and docs/AA_ACTIVATION_NOTES.md.

### Then: scenarios, first slice (To do 7)

`src/scenarios.py`: Confrontation and Domination (engine, deployment, board, game end, AI move
score, disengage stake); see CLAUDE.md To do 7 for the detail. Readings to confirm: hulks
don't hold Domination markers; in AA both players score at the end of each round; the
Domination diagrams (180 x 120cm) are kept edge-relative on other table sizes; the objective
point's VP weight is judgement. AI-vs-AI Domination games play to game over (layouts 1, 3,
5); scores stay low (4-4 over 14 player turns in one game), so the AI's objective play is a
first form. Next in To do 7: the other matched-play scenarios (Line Breaker, Ambush, Convoy,
Space Assault, Rescue, Warp Storm, Planet Strike) need support assets, convoys, transport
capacity and planets placed by the scenario; then the raids and battles, sub-plots, attack
ratings.

Second slice: Ambush, Rescue and Warp Storm (CLAUDE.md To do 7 has the detail;
`gui_spectator_scenario.py igougo|aa <scenario>` plays them). Readings to confirm: Ambush's
"no special orders / disengaging in the defender's first turn" also covers the attacker's
turn before it (Brace included); Rescue's flagship without a commander marked is the
defender's dearest capital ship, it can't take a Leadership-test disengage, and the
defender's short edge is the left one; Warp Storm's divisions may differ by one capital ship
and one escort squadron, a squadron returning from the warp tests once on its best Ld.

Third slice: immobile defences (orbital platforms, space station, orbital dock, dormant
Blackstone Fortress, Tau orbitals) with the Space Station Critical Hits table, then Line
Breaker and Space Assault (CLAUDE.md To do 7). Readings to confirm: defences can't disengage;
Orbit Lost does nothing without a planet; Line Breaker's defender edge is the bottom one and a
capital ship off it after every platform is gone wins at once. Watch: the normal AI still
disengages healthy ships readily in plain VP games (To do 1 territory, weights on hold).

Fourth slice: transport capacity and the matched-play Convoy (`convoy_matched`). Readings to
confirm: the capacity requirement counts the defender's points without its convoy ships;
convoy ships are scored one by one (squadron crippling doesn't apply to them); a convoy ship
destroyed in battle gives its cost only (the +50 is for leaving the board another way).

Fifth slice: Planet Strike, which completes the nine matched-play scenarios. Readings to
confirm: existing planets are removed; the attacker needs at least (not exactly) the
transport capacity; "stationary" means no distance moved (turning on the spot allowed). Two
general AI fixes came out of the scenario games: off-table end positions are priced as a sure
disengage and edge traps (every move next turn leaves the table) are penalised; before, AI
ships could drift off an edge. `gui_spectator_scenario.py <igougo|aa> <scenario>` plays any
of them (DUMP_LOG=<file> writes the game log). Next in To do 7: the raids and battles
(longer, with planets, low orbit, attack ratings), sub-plots, and the expert AI's leaf.

Then: scenario points in the AI's margin and the expert leaf (To do 2 done), attack ratings,
and sub-plots' first slice (`src/subplots.py`; CLAUDE.md To do 7 lists what is built and what
is flagged `unbuilt`). Readings to confirm: Surprise Attack's D3 turns are game turns; a
crippled ship counts its whole points for Extended Duty / No Quarter; a draw doesn't win the
main mission; Navigational Hazards are placed at random away from the deployment edges;
Eldar 3 / Necrons 4 / Rogue Traders alone 2 as attack ratings until their lists exist.

Then: Cruiser Clash and Chance Encounter (CLAUDE.md To do 7). Readings to confirm: player 1
rolls for the Cruiser Clash zones and deployment is sequential, not alternating; Chance
Encounter with neither side's condition met is a draw; its flagship faces straight down the
table. Watch: in plain games the AI still disengages readily (Cruiser Clash's damage points
don't charge it for leaving).

Then: The Raiders and Blockade Run. Readings to confirm: The Raiders' attacker deploys at
an edge instead of moving on from off the table (the engine has no off-table entry yet); its
D6 turns of reduced alert are game turns; Blockade Run's breakthrough bonus is per ship
(escorts one by one). Next raids: Convoy (the narrative one, p.94), Rearguard Attack, Navigate
the Storm, Destroy the Docks.

Then: reinforcements (reserve ships entering from a scenario edge) with The Bait and Rearguard
Attack on top. Readings to confirm: unarrived reinforcements score nothing; the pursued unit
and the reinforcements are picked automatically for now (dearest unit within 250pts; cheapest
units up to a quarter); the sunward edge is the left one; the AI brings reinforcements on at
once.

Then: Alien Intervention and Surprise Attack. Readings to confirm: the alien allies are the
defender's ships of a second faction and arrive from the top edge; the planet sizes / places;
Surprise Attack's full-alert units are the dearest; standby is "within 15cm of the planet's
edge, heading tangential within 10 degrees". Fixed: a zero-length LOS division by zero.

Then: Fleet Engagement. Readings to confirm: set-up A's defender zone is the 60cm centre box
only (the two 30cm boxes beside it are left empty); set-up B gives the chooser the bottom
zone; formation bonuses go to neither side on a tie; the AI picks its formation at random.

## Bombers vs assault boats (owner idea, done)

When a carrier can launch bombers and assault boats (or multi-role craft pick an attack mode),
the AI should choose by expected VP per squadron that reaches the target. Owner's example,
checked against s.20 / s.22 / s.31:

- Target: 4 turrets, Armour 6+ all round. Bomber: D6 - 4 attacks (s.20: innate turrets only,
  massed turrets don't reduce attacks) = 0 on 1-4, 1 on a 5, 2 on a 6, mean 0.5 attacks; each
  hits on a 6, so 0.5 x 1/6 = 0.083 hits per bomber (suppressed by a fighter: exactly 3 attacks,
  0.5 hits).
- Assault boat (s.22: one hit-and-run raid, no Armour roll): fails only on a 1 vs a capital
  ship; a 6 is Engine Room (+1 hit) on its own worth 1/6 = 0.167 hits, already twice the
  bomber, plus the 2-5 armament crits (worth what those weapons threaten,
  `hit_and_run.raid_result_value`) and Space Marine +1. So assault boats win against heavily
  armoured, high-turret targets.
- Against escorts it reverses: raids need 4+ for 1 damage (0.5 per boat), while a bomber vs
  1 turret / Armour 5+ makes D6 - 1 = 2.5 attacks x 1/3 = 0.83 hits.
- Both face the same turret roll and enemy CAP, and Brace repels raids / saves hits on 4+, so
  those don't change the choice. Implementation: bomber EV = E[max(0, D6 - t)] x P(hit) x
  value per hit; boat EV = mean over D6 of raid_result_value(roll + modifier, target); replace
  `ordnance.mr_attack_mode_ai` (raid at 3+ turrets, ignores Armour) and use it in the AI launch
  mix (`AIPlayer._launch_ship_ordnance` / `_wave_split`) and as the "Auto (best)" for the
  human multi-role prompt.

## Ordnance strike planning: design from the owner discussion (to do: CLAUDE.md To do 2)

Raised by the owner after the wave planner and the bombers-vs-assault-boats idea. Nothing
below is built yet except where it says so. The aim: one function, "expected VP of this
strike when it lands", used by the wave planner, the AI's launches, the bomber / assault boat
choice, multi-role attack modes, Wings of Fury re-rolls and the expert AI's leaf evaluation.

1. **Why expected VP (owner asked "does it help?").** It is one currency for unlike effects
   (bomber hits vs raid crits vs a silenced broadside), it knows what a target is worth and
   where its crippling / destruction thresholds are, and every AI decision already uses it.
   Weak points: crit effects (Bridge Smashed, Shields Collapse, silenced weapons) need
   judgement weights to turn into VP; it is risk-neutral (a sure 1 hit = a 50% chance of 2),
   so idea: a risk preference from the game state (behind on the last turn -> gamble; ahead ->
   play safe); and today it looks about one step ahead.

2. **Crits are worth what they do over the turns they last, not just now.** The owner's
   problem: at the start of a game every ship is out of range, so a "threatens nothing now"
   rule makes every armament crit worthless. Damage control (s.36, engine matches it: every
   ship, in every end phase of both players, `end_phase.resolve_damage_control`): one D6 per
   remaining hit, each 6 repairs one repairable crit, dice halved (round up) when touching a
   blast marker. An undamaged 8-hit cruiser repairs one crit with 1 - (5/6)^8 = 77% per end
   phase (52% touching a blast marker), so a repairable crit inflicted in your ordnance phase is
   still there for the target's next shooting phase only ~23-48% of the time. Unrepairable crits
   (Bridge Smashed, Shields Collapse, Hull Breach, Bulkhead Collapse) last all game; extra
   damage (Engine Room +1, D3, D6) counts in full anywhere. Value of a crit =
   sum over the target's future shooting phases (up to the scenario's turn limit) of
   P(still unrepaired then; several crits compete for the same 6s) x P(an allied ship in that
   weapon's arc AND range then) x VP that weapon would do. Early in a game repairable armament
   crits are then worth little, permanent ones and extra damage keep their value.

3. **Reach model** for "in arc and range then": distance minus both ships' movement before
   that shooting phase vs the weapon's range; broadside arcs count for less when the target
   would have to turn to bring them to bear.

4. **Travel time.** A crit lands when the wave arrives, not at launch. Attack craft move in
   both players' ordnance phases (up to 2 x speed per game turn) while the target moves:
   estimate the meeting point and the arrival phase, then evaluate the threat at the target's
   first shooting phase after arrival. Phase timing matters (turn order: movement, shooting,
   ordnance, end): a wave landing in your own ordnance phase faces one end phase of repairs
   before the target shoots again; one landing in the enemy's ordnance phase comes after the
   target has already fired that turn, so its repairable crits face more repairs before they
   matter. Holding a wave back or taking a longer route to strike in your own phase can pay.

5. **Losses on the way:** enemy fighters that can reach the wave first, blast markers on its
   path, CAP the target may launch before contact (the planner's editable CAP field covers it
   by hand today), the target turning away or disengaging. Against that, the option value of
   not launching yet and keeping the bays loaded (already in the CAP-vs-strikes plan).

6. **Enemy guns against the wave; splitting.** A wave is one marker for enemy shooting and is
   removed entirely by one hit (s.25); direct fire hits ordnance only on 6+, Ordnance column,
   range / blast shifts apply, no aspect (s.30); each weapon fires at one target; target
   priority counts only enemy ordnance when firing at ordnance. Splitting into groups means one
   6 removes one group, and guns spent on craft don't fire at ships. Costs: each group faces the
   target's turrets separately (s.25: lone squadrons / separate waves each face all turret dice),
   fighters only suppress bombers in their own wave, CAP meets each group lead first. Evaluate
   candidate groupings (one wave; two waves; a wave plus lone squadrons; each split by the
   planner): value = sum over groups of P(group survives the enemy shooting phases it is
   exposed to in flight) x planner value of that group, with survival ~ (5/6)^(dice the
   enemy would put on it), the enemy spending guns on ordnance only when that beats its best
   ship shot (the AI's own rule). Expected outcome: keep one big wave when it arrives before the
   enemy shoots again or flies outside its guns' arcs; split or re-time it when it must cross
   enemy guns in their shooting phase; escorts have little firepower, so it matters less
   against them. Splitting already exists in the engine (Attack Craft Orders; split groups
   never rejoin), so the AI must decide before committing.

7. **Bombers vs assault boats** (owner idea, maths checked): see the section above; it plugs into
   the same function (bomber EV vs mean raid value), now evaluated at arrival time.

8. **Expert AI long-range planning:** the search simulates a short horizon; its leaf
   evaluation should add these static terms (unrepaired-crit values over the remaining turns,
   ordnance in flight valued at arrival with survival, reach-based threat) so a move that pays
   off after the horizon is still seen.

10. **Done (this session): points 4-5 in part.** `ai_hazards.strike_timeline` gives the
   arrival phase, the landing turn (the raid's repair window), enemy guns on the way,
   reactive CAP and (owner: "reactive intercept should also be a strategy") reactive
   intercept by other enemy carriers' fighters; `_strike_option` and `plan_strike_targets` use it (CLAUDE.md To do 2 has the
   detail and what is left: crits beyond the next shooting phase, splitting, risk preference,
   the expert AI and craft in flight).

9. **Done (owner ruling: "the second idea is an extension of the first"):** Wings of Fury
   re-rolls value armament crits by the threat at the target's next shooting phase (reach =
   range + the movement before it; in arc now or after one turn at 0.75), times
   `hit_and_run.p_crit_unrepaired` (one or two end phases). Points 2-3 are thus built for raids;
   the rest (travel time, waves, splitting, expert leaf) is still to do.

## Remaining work (agreed order; CLAUDE.md "To do" has the detail)

1. On hold (owner): tuning the AI's judgement weights (listed in CLAUDE.md's AI section).
   Keep it in mind, but it is hard work, so leave it be until the owner asks. Owner (AI design
   feedback): do it last, after 11 and 12, with CMA-ES, paired common-random-number games, an
   opponent pool, judgement weights only (CLAUDE.md To do 1).
2. Strike planning at arrival time (design below, "Ordnance strike planning"); with it the
   owner's turn-limit risk preference: the expert AI (5 turns ahead) must know the turn
   limit and play riskier when behind near the end, safer when ahead (score by the chance of
   winning, not expected VP alone). Built: arrival
   phase and landing turn, enemy guns on the way, reactive CAP / intercept / fighters in
   flight, strikes outside the enemy's umbrella, co-ordinated bombers and missiles, wave
   splitting at launch, the expert's risk preference, risk-aware disengaging, re-rolls, brace
   and strikes, the expert valuing its own craft in flight, scenario points in the margin
   (Domination, Planet Strike). Done.
3. Mine launcher swaps; torpedo bombers (purchases, salvos, combined wave salvos, Tiger
   Sharks per the owner ruling) and the AI changes they need.
4. Named commanders, Mark of Chaos Undivided, daemonships, Stormbirds, god-fleet boons, Ork
   kustom upgrades / clans, other factions' secondary commanders, Inquisition Ordos.
5. Unplayable units (Zzapp Gunz, Kustom Kannon, special movement, fortress weapons...).
6. Smaller gaps: Fighting Sunward, Solar Flares and Radiation Bursts (s.40) aren't built
   (their toggles say "not built yet"), nor their +3 disengage Ld and commander re-roll limit;
   Demiurg undo doesn't return collected blast markers; forced-flee isn't enforced for humans.
7. New (owner request): scenarios and sub-plots, engine and AI: the booklet's scenarios
   (`bfgxr/rules/14_scenarios.md`) and sub-plots (p.80-82, plus Mechanicus, Inquisition and
   Rogue Trader faction sub-plots), then an AI that plays their objectives and win conditions,
   not just cruiser clash (owner: Domination's objective markers and 10-point race are just one
   example; there are many other scenarios, and the AI must handle each one's conditions).
   Built (`src/scenarios.py`, `src/subplots.py`, `src/escalating.py`): 25 scenarios (the nine
   matched-play ones, Cruiser Clash, Chance Encounter, The Bait, The Raiders, Blockade Run,
   Rearguard Attack, Alien Intervention, Surprise Attack, Fleet Engagement, Escalating
   Engagement, Navigate the Storm, `src/navigate_storm.py`, Destroy the Docks,
   `src/destroy_docks.py`, the narrative Convoy, `src/convoy_narrative.py`, Exterminatus! and Planetary Assault on the
   low orbit table, `src/low_orbit.py`, `src/planet_scenarios.py`); AI moves now take asteroid / warp
   rift tests (`terrain_effects.resolve_post_move_terrain`; they never did), attack ratings, reinforcements,
   immobile defences, transport capacity, sub-plots' first slice, and the AI terms for each.
   Left: the campaign set pieces, the rest of the sub-plots (CLAUDE.md To do 7 has the full list).
8. New (owner ideas, not hard rules: it depends on the matchup): matchup-aware manoeuvre.
   Crossing the T / both broadsides busy for gun-heavy Imperium fleets, kiting for Chaos (or
   any fleet that out-ranges and out-moves its enemy on average), Tau prow-on only when the
   enemy is about to be in range. Plan in CLAUDE.md To do 8: first make exposure respect our
   Armour facing, then a fleet-aware per-mount coverage score, a range / speed edge check
   with a kiting band, and prow-on emerging from the two. Owner added: firepower by range
   bracket fleet-wide and ship vs ship (a Tau Merchant out-guns a Lunar at 30-45cm, not at
   0-30cm), a speed edge to get out of the enemy's main arcs (e.g. a Lunar's rear), a hit-point
   edge (Orks) to think about boarding and ramming (the AI plans neither today), and carrier
   play as discussed (already built), and teleport attacks both ways (CLAUDE.md 8 j; done:
   the AI now decides its own teleports, it used to get the human's dialog). All in
   CLAUDE.md To do 8 f-j. Owner: the order isn't hugely important; 8 a and 8 f come before 11 a.
9. Smaller "Not yet" notes collected from CLAUDE.md's sections (Auto (best) prompts, bombers
   that re-roll attacks, fleet-list gaps, a Venerable Battle Barge, Rogue Trader / Ork torpedo
   options, end-of-move-only ordnance checks, a few AI cases): CLAUDE.md To do 9.
10. New (owner notes): AI special orders by expected VP. Orders come before the move, so Lock
   On is worth it when an enemy WILL or CAN be in arc (best straight move, re-rolled misses);
   a failed command check ends the turn's orders (s.2), so the AI must prioritise them (gain x
   pass chance, best first; skip a low-value order that risks the rest); every order valued
   the same way (Burn Retros vs a hazard, Lock On for hits, Come to New Heading, All Ahead
   Full, Reload Ordnance). Plan: CLAUDE.md To do 10. Brace rules recorded there (10 e): a
   failed command check doesn't block Brace; a failed brace blocks only that ship until the
   attacker has finished; brace is decided per weapon, once per attacker per turn (fail against a ship's batteries
   and you can't brace against its lances; the engine enforces it; the AI's fire now asks the
   target before each weapon). Brace has a cost, to be priced (To do 11 c).
11. New (owner's AI design feedback, CLAUDE.md To do 11): checks done (shields in gunnery
   values, the per-hit term, Ork turrets, mine movement; gap: mine hazard ignores turrets);
   movement candidates (turn points; owner's later notes: target-directed candidates, goals
   per target and fleet-wide, a small fallback grid, the hybrid with a denser grid, hill-climbing
   refinement, a source diagnostic; replaces 15-degree heading steps; coordination pass);
   hazards in the expert AI; Brace priced by its real costs; command check and disengage
   modifiers; plasma explosions destroying ordnance; teleports given up by orders; dust
   clouds; batteries before lances; damage control and blast-marker removal by expected VP;
   first-turn choice; scale-free re-roll bars; Eldar / Necrons; compute, don't script;
   softmax Easy.
13. New (owner draft): alternate activation as an optional ruleset, three selectable
   order systems (System 3 default), the AI choosing by expected VP, then the owner's
   experiments (CLAUDE.md To do 13; `docs/AA_ACTIVATION_NOTES.md`).
12. New (owner: do it, low priority, after 11): a learned evaluation for the expert search
   (features, self-play data, fit / play / refit; CLAUDE.md To do 12).

Watch the context window: read rules sections with targeted `sed -n` ranges, delegate long
transcriptions and verify a sample against the booklet yourself.


## Session after booklet zip 14 (update 60)

Installed zip 14: Dark Eldar and Tyranids listed but unsupported (`UNBUILT_FACTION_RULES`), the
Eldar Transport playable (capacity 1 from its special rule), rules files renumbered (code and
docs follow). Catalog diff: nothing else changed. The owner's sign-off answers
(`bfgxr/notes/OWNER_SIGNOFF_answers.md`) applied: Convoy markers activate along the actual
path (6), Navigate the Storm halves ordnance too (14) and rolls D3x5 by D3x10cm rifts (17),
attack ratings (44), light cruisers in a list's Cruisers category may take the mine swap,
and the Eldar hybrid mine swap (49), Siren's Summon forced tests fail (50), Eldar slowed by
blast markers (58), raids raise the Necron alert (59). Answer 9 (a second marker) and 13
(materialising until the end of the next movement phase) were already so.
Then low orbit and the two planet battles (CLAUDE.md To do 7 has the detail and the
readings). AI-vs-AI: Planetary Assault reaches 10 assault points with ships assaulting turn
after turn; the AI still lets the odd ship fall onto the planet (its climb check looks two
rounds ahead) and defenders sometimes run off the table edge. Exterminatus! games are long:
the planet is 150cm from the attacker's edge, so the Exterminator takes 6-8 game turns to
arrive and is often crippled on the way.
Then the faction sub-plots and two campaign set pieces, The Defence of Pelucidar and
Macharia's End (`src/campaign_scenarios.py`; CLAUDE.md To do 7 has the readings). AI-vs-AI:
Pelucidar's Ork waves grow each turn and swamp three cruisers; in Macharia's End the Planet
Killer closes on the planet and begins charging about turn 10 (game turn 5), so give the
spectator check a long turn limit. 
Then Craftworld Assault (`src/craftworld.py`, a Planetary Assault variant with the
fortresses, the Spear of Light, the forges and the Gates; readings in CLAUDE.md To do 7, and a
new owner question about the forges' netherfields). Then the three campaign variants (The
Gauntlet, Parol's Bait, Daemon Blockade): 31 booklet scenarios in all. Left of To do 7: the
Decoy sub-plot (needs the owner: hidden identity in hot-seat play) and the smaller gaps
listed there. Next by the CLAUDE.md order: Dark Eldar and Tyranids, the Necron / Eldar
gaps (To do 14), the rest of 13, 4, 5, 10 e and 11.
