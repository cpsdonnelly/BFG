# To do (open items)

Only what is still open. Each item's full text, with everything already built, is in
`docs/TODO_DONE.md` under the same number (owner: finished work moved out so it doesn't
take up space, kept to look up for revisions). Item numbers are IDs cited in code and docs.
When an item is finished, move its remaining lines to TODO_DONE.md. The lists below were
taken from each item's own "Not yet" / "Still to do" notes (item 7 rewritten by hand); a
note may have been built later in the same item, so check TODO_DONE.md before starting one.

Item numbers are IDs (code comments and docs cite them), not the order. Agreed order
(owner: the order otherwise isn't hugely important, follow the dependencies; the last two
are fixed by the owner):
1. To do 15: the rules bugs from the code review (each with a test). Done.
2. To do 16: performance fixes and a headless multiprocess game runner (done but the
   display-free runner and a repeatable expert, which wait for 18 and 17).
3. To do 17: recording and replay (seeded dice, structured events, full snapshots, viewer).
4. To do 18: code structure (rule dispatch, scenario registry, weapon-value helper, central
   AI weights, rules out of the UI), with To do 30 (exact hit distributions for the AI's
   threat and VP values) on its weapon-value helper: owner, keep 30 now (small, half done,
   improves every game the current AI plays, the golden set included). The `ai_player.py`
   split moves to the port (owner): the AI is rebuilt there.
5. To do 25: fleet building completeness (every ship upgrade, fleet option and leader
   selectable; the owner's 1000pt fleets as validation test cases).
6. To do 24 and 31: the AI list builder (personalities, validation and repair; for players
   too), with the log of the places it decides at random. Built (engine and a command-line
   tool; the window button with To do 26).
7. To do 28 and 29: AI deployment (buff ships last, escort squadrons and formations, capital
   squadrons, squadron sizes from the fleet list) and commander placement.
8. To do 26 and 27: the demo reworked (the old demo fleets removed, random terrain Cruiser
   Clash, choose both fleets and the mode) and favourite fleets (save a fleet on quitting).
   Last of 5-8 (owner): the demo needs random fleets (24) and is the most window-dependent
   task. Before the port only minimal Tk versions (also of new dialogs); the full versions
   are built once, in the browser window (see "Window and port", owner).
9. To do 22: team play (several players a side; needs 18's game flow out of the Tk panels).
10. To do 19: Dark Eldar and Tyranids (also completes the last demo fleets).
11. To do 14: the Eldar and Necron gaps.
12. To do 4 and 5: daemonships, Ordos, Inquisitors, Veteran Bond-Captains; special movement
    (Space Hulk, Rok, Nicassar, Kroot), fortress weapons, Pthuxutl, Man O' War.
13. To do 13: a small comparison of the three ordering systems on the current engine
    (owner: now, small); the large experiment runs, the expert AI per unit and the rest after
    the port.
14. (Moved into the port, owner: To do 11, 10 e and 8, the rest of the rules-based AI:
    deeper expert hazards, more coordination rounds, two-turn expert root moves, Brace's
    remaining bits, 8 d / g; built on the rebuilt AI in the new language.)
15. To do 7 and 9: the small gaps; the Decoy sub-plot with per-player visibility in the
    engine (owner: the AI knows only what its player could see, never which ship is the
    decoy; the human-vs-human hidden mode waits for online play).
16. To do 21: the replay system as the comparison standard, completed before the port: every
    kind of event covered (the rules and factions added after step 3 included), a
    versioned, language-neutral record format, a Python replay verifier and a golden set of
    recorded games covering every faction and scenario. The port's first milestone is
    reading and replaying these records.
17. Third last, To do 20: port the engine to Rust in a new branch (the engine to parity
    with the golden games, the tests and booklet checks with it, then the AI rebuilt,
    including the deeper AI work from step 14 and the AI split; Python retired at parity).
18. Second last, To do 23: online play, peer-to-peer lockstep (owner: just before the
    ML-trained AI; needs 17's events and seed, 18's game flow, 22's seats, 21's exact
    determinism; each client runs the ported engine).
19. Last, To do 12 then 1: the ML-trained AI (learned evaluation, then weight tuning); on hold
    until the owner says to start; built on the faster engine, kept separate from the current
    AI, never replacing it.
(Steps 5-8 ordered by the owner; otherwise the order isn't hugely important, follow the
dependencies.)

Window and port (owner rulings):
- The long-term window is the browser (the Rust engine compiled to WebAssembly), since online
  play needs it. Tk stays as a development and test window only; before the port build only
  minimal Tk versions of the demo, favourites and new dialogs; full versions once, in the
  browser.
- Python is retired as the reference once the port replays every golden game identically;
  the tests and booklet checks are ported with the engine.
- Rust determinism is designed in, not assumed: a pure-Rust maths crate (libm) or fixed
  point for all game maths (std sin / cos use the platform library); no HashMap iteration
  order in game logic; no multithreaded game state; a seeded RNG that is part of the record.
Done: To do 2, 3, 6; most of 7.


1. On hold until the owner says to start (owner); when built, kept separate from the current
   AI, never replacing it: tuning the AI's judgement weights (listed in "AI: how it decides"). Keep
   it in mind, but it is hard work, so leave it be for now: don't retune them unless the
   owner asks. Example worth a look later: a lone healthy cruiser facing three full enemy
   cruisers disengages under the current model. Owner (AI design feedback): do it, but as
   the LOWEST priority, after To do 11 and 12. Method agreed: CMA-ES (not a genetic
   algorithm); tune the judgement weights only, never rule-derived values (25% / 100% / 10%
   VP, Tau 5/6, the 10.5cm explosion radius, +14cm All Ahead Full, 0.5 per lance), and first
   replace the 0.35-per-battery-point rule of thumb with the exact Gunnery table (done, To
   do 30); paired
   evaluation with common random numbers (same seeds and scenarios, sides swapped), VP margin
   as fitness; an opponent pool (earlier weight sets, the untuned AI, hand-made styles);
   normal AI only (the expert takes ~75s a game); the harness doubles as a rules test (an
   optimiser finds degenerate strategies in the rules as well as in the AI); redo after any
   structural change. If weights must differ by matchup, make them functions of measured features
   (launch-capacity ratio, mean speed difference, range-bracket advantage, hits per point),
   never per-faction weight sets.
2. Strike planning by expected VP when the strike lands. Not yet: splitting assault boats or
   a wave already in flight, more than two waves, the turret-split bonus for split waves.
   (Built so far: TODO_DONE.md 2.)

3. Mines and torpedo bombers. Not yet: the salvo aimed by the lead / approach planner, Chaos
   "not if Stormbird gunships taken" (Stormbirds, To do 4), the Explorer's Bor'kan price.
   (Built so far: TODO_DONE.md 3.)

4. Named commanders. not yet: Rath's random refits and bought re-rolls, his battleship
   placement and the 1500 / 1000pt minimums, Abaddon's "You Have Failed Me", O'Mesme's crew
   skills, the Dominus Astra / Se'arle O'Mesme ships), daemonships, god-fleet boons (built:
   `booklet_options.GOD_BOONS`, only in their god's fleet list, needing that Mark: Veil of
   Lust (gunnery at it shifts right), Siren's Summon (0-2: enemy ships within 15cm fail
   every command check, Brace included; no plain Leadership tests either: a voluntary
   disengage test can't be taken (`blocked`, a squadron tests from a member outside 15cm),
   forced tests fail (asteroid / warp rift navigation, guided torpedo control, Heed the
   Machine Spirit), the AI's disengage value knows it; `tests/test_sirens_summon_ld.py`;
   sign-off answer 50: a forced disengage test (an escort leaving the table, Leadership 1 or
   less, Demiurg mercenaries) within 15cm fails with its normal result, `forced=True`),
   Miasma of Pestilence (no left shift within 15cm; ordnance attacking it destroyed on a 6
   as through blast markers, `ordnance_movement._resolve_ship_contacts`; the AI counts it
   and the Modern / Remastered blast-contact roll via `ai_hazards.attack_survival` in
   `best_route` and the torpedo planners; `tools/gui_checks/miasma_check.py`), Plague Arks
   (0-3: a Fire critical on the other side of a boarding action); not yet: the Berzerker
   Tide, Warp Beasts, Strands of Fortune; also built: Mark of Chaos Undivided,
   `src/chaos_undivided.py`: on the Warmaster's / Lord's ship, 25pts; once per game before a
   command check the fleet takes its Ld until the end of that player's turn, Ld changes
   meanwhile kept; `GameState.undivided_hook`, a human is asked with "Auto (best)", the AI
   uses it when the test gains 0.25 pass chance or the fleet a point of Ld on average
   (judgement); not yet offered before plain Leadership tests; Stormbird gunships,
   `booklet_options.STORMBIRDS`: on a Chaos Space Marine vessel, no cost given, the bays
   carry only Stormbirds (multi-role, as Thunderhawks: 4+, 20cm) at half strength each,
   rounding up, and exclude torpedo bombers), Ork kustom upgrades / clans (built:
   `booklet_options.ORK_KUSTOMS` on a Boss's or Nob's ship, one each, Big Boss +1, Mega Boss
   +2 (`kustom_count_errors`): Extra Turrets +2 max 6, Extra Power Field +1 shield, Mad Meks
   repairs on 4+, Mega Armoured Boarding Parties (crew +2, raids +1, enemy raids -1), Grot
   Riggers +1 Ld on Reload, Soopa Tellyporta 30cm (capital ships), More Dakka offered but
   not modelled; the Ork Nob (20); a Big Mek's extra repair die; clans Goffs (ram tests
   pass, turrets in boarding actions they start) and Evil Sunz (+2D6cm AAF) at +50% of the
   Boss, on his own ship only; not yet: Bad Moons, Deathskulls, Blood Axes, Snakebites, More
   Dakka, the Big Mek's hit restore, Nobz per 500pts, clan authority over further ships),
   the rest of the secondary commanders (Veteran Bond-Captains, Inquisitors; built: Elite
   Daemonhunters, Elite Captains, Bond-Captains, the Grey Knights Grand Master, see "Engine
   notes"), Inquisition Ordos. not yet: the Berzerker Tide, Warp Beasts, Strands of Fortune;
   also built: Mark of Chaos Undivided, `src/chaos_undivided.py`: on the Warmaster's /
   Lord's ship, 25pts; once per game before a command check the fleet takes its Ld until the
   end of that player's turn, Ld changes meanwhile kept; `GameState.undivided_hook`, a human
   is asked with "Auto (best)", the AI uses it when the test gains 0.25 pass chance or the
   fleet a point of Ld on average (judgement); not yet offered before plain Leadership
   tests; Stormbird gunships, `booklet_options.STORMBIRDS`: on a Chaos Space Marine vessel,
   no cost given, the bays carry only Stormbirds (multi-role, as Thunderhawks: 4+, 20cm) at
   half strength each, rounding up, and exclude torpedo bombers), Ork kustom upgrades /
   clans (built: `booklet_options.ORK_KUSTOMS` on a Boss's or Nob's ship, one each, Big Boss
   +1, Mega Boss +2 (`kustom_count_errors`): Extra Turrets +2 max 6, Extra Power Field +1
   shield, Mad Meks repairs on 4+, Mega Armoured Boarding Parties (crew +2, raids +1, enemy
   raids -1), Grot Riggers +1 Ld on Reload, Soopa Tellyporta 30cm (capital ships), More
   Dakka offered but not modelled; the Ork Nob (20); a Big Mek's extra repair die; clans
   Goffs (ram tests pass, turrets in boarding actions they start) and Evil Sunz (+2D6cm AAF)
   at +50% of the Boss, on his own ship only; not yet: Bad Moons, Deathskulls, Blood Axes,
   Snakebites, More Dakka, the Big Mek's hit restore, Nobz per 500pts, clan authority over
   further ships), the rest of the secondary commanders (Veteran Bond-Captains, Inquisitors;
   built: Elite Daemonhunters, Elite Captains, Bond-Captains, the Grey Knights Grand Master,
   see "Engine notes"), Inquisition Ordos. not yet: Bad Moons, Deathskulls, Blood Axes,
   Snakebites, More Dakka, the Big Mek's hit restore, Nobz per 500pts, clan authority over
   further ships), the rest of the secondary commanders (Veteran Bond-Captains, Inquisitors;
   built: Elite Daemonhunters, Elite Captains, Bond-Captains, the Grey Knights Grand Master,
   see "Engine notes"), Inquisition Ordos. (Built so far: TODO_DONE.md 4.)

5. Unplayable units. not yet: the reload roll's double / double-6 malfunction (the command
   check keeps only the total) and exterminating planets): special movement (Nicassar
   Caravan, Kroot Warsphere, Space Hulk), fortress weapons (Ramilies, Fortress-Monastery),
   Pthuxutl disruptor cannon, Man O' War configuration. (Built so far: TODO_DONE.md 5.)

6. Smaller gaps, done. nothing listed open. (Built so far: TODO_DONE.md 6.)

7. Scenarios and sub-plots, engine and AI. All 31 booklet scenarios play (humans and AI,
   both turn systems). Open: the Decoy / Mimic Drive sub-plot (hidden identity) and the
   sub-plots' AI beyond kill bonuses (surveying features, the Treasure Haul's play); the
   Inquisition's Vendetta / Desperate Mission swap and one Secret Ploys per Ordo (Inquisitors
   not built); Kill the Admiral in the expert search's leaf and boarding crits reaching
   Bridge Smashed; racing Domination's 10 against the turn order; reinforcements entering
   along the long edges after turn 1 and choosing them / The Bait's pursued unit / Surprise
   Attack's full-alert units in the set-up dialogs; Alien Intervention's drifting hulk;
   alternating deployment (Cruiser Clash, Fleet Engagement); the scenarios' extra planetary
   defence points and forces limits in fleet building; Planet Strike's "extra assault
   points" ships; Orbit Lost; off-table entry (The Raiders / Rearguard / Surprise Attack);
   dialogs for players' set-up choices (Escalating divisions and markers, Navigate the
   Storm's rifts, Destroy the Docks' satellites and fields, the narrative Convoy's clusters
   and markers) and hiding contact markers from a human; barrage bombs' assault points, the
   biosphere choice, high orbit's free turns, the low orbit defences, the attacker placing
   patrols; the Planet Killer's forced disengage tests and Chaos ships keeping out of its
   shot; the Imperial AI leaving once 2000 VP ahead (Macharia); the AI docking damaged
   ships / aiming the Spear (Craftworld Assault); The Gauntlet's Running Battle; the AI
   weighing Parol's Bait's half value; Daemon Blockade's force limits and the AI's 10+D6cm
   mine hazard; the 13th Black Crusade variants. (Built so far: TODO_DONE.md 7.)
8. Matchup-aware manoeuvre. Not yet: the enemy's next move changing the facing it sees (8
   g), our own guns' values by the facing they hit (they use the target's lowest Armour). b.
   not yet: the table edge and turning to keep a broadside on a closing enemy. Not yet: Hull
   Krusha's automatic hit, aiming a turn earlier to set up a ram. Not yet: rams (s.12, on
   All Ahead Full: built above), combined boarding by several ships, Knights of Titan /
   Mechanicus re-rolls in the value. (Built so far: TODO_DONE.md 8.)

9. Smaller "Not yet" notes from the sections above, collected so none is lost. nothing
   listed open. (Built so far: TODO_DONE.md 9.)

10. AI special orders by expected VP. Not yet: e. Not yet: re-ordering the checks. a. (Built
   so far: TODO_DONE.md 10.)

11. AI design feedback. Not yet: goal f (teleport / boarding / ramming reach, with 8 h / 8
   j), pruning by cheap terms (not needed at ~40ms a ship). Still to do: hazards deeper in
   the search (the sim has no terrain or ordnance), chance points or sampled dice. c. not
   yet: trying against the attacker's weapon where the saving is worth most rather than the
   first one asked about (today greedy: each question counts the attacker's other weapons).
   Not yet: deployment by strategy. f. Not yet: softmax in Easy's targets / orders; Hard's
   coordination pass or tuned weights. (Built so far: TODO_DONE.md 11.)

12. Learned evaluation for the expert search (owner: the LAST task, with 1 after it, built on
   To do 20's faster engine; after To do 11 and its a-c). On hold until the owner says to start; when built, an experimental
   ML-driven AI kept separate from the current AI, never replacing it. Supervised fitting of position features to game outcomes.
   Features: material, threat both ways, relative geometry (no absolute coordinates),
   ordnance in flight, tempo, state, and terrain by what it does to ships (hazard cost of
   reachable moves, cloud / blast contact, distance to the nearest phenomenon and the table
   edge, cover share, gravity wells, ordnance paths crossing hazards). Owner: the evaluation
   must know about terrain: asteroid fields, gas / dust clouds, planets and gravity wells, warp
   rifts, minefields, drifting and burning hulks, blast markers, table edges and the sunward
   edge, active effects (solar flares, radiation bursts); threat features computed with line
   of sight, in-flight features with the path hazard model; terrain encoded by what it does to
   ships, never by where it lies, so one fit works on any layout. It replaces only the expert
   search's leaf; the normal AI keeps its heuristics. Each logged position is labelled with its
   game's final VP margin; fit by least squares or gradient descent; interactions allowed
   (e.g. 30-45cm firepower worth more against a slower enemy). Fleet size: sum / mean /
   max aggregation first, set-based networks optional later. Baseline to beat: VP margin +
   next turn's expected swing (today's leaf); alternative: rollouts to make labels, then fit
   the fast evaluation. Data: normal-AI self-play across factions, lists, scenarios and varied
   terrain (s.39 random generation), logged after each phase; a few thousand games give about
   100k positions; softmax randomness (11 i) for variety; log the tuning games (To do 1) if
   they run; varied terrain set-ups or it only knows the layouts it saw. Values learned from
   weak play are weak, so iterate fit / play with the improved search / refit. Start only
   after To do 11 a-c (rules fixes, candidates, expert hazards): games under wrong rules or a
   cramped move set teach wrong values.

13. Alternate activation. Not yet: a character's ship-only re-roll forcing only that ship;
   locked ships enforced for humans. Not yet: a human command phase that only offers orders
   (the order button is shown; the IGOUGO checks on orders still apply). Still to do: the
   experiments (they need the PDF's Appendix B fleets: Imperial Armageddon Sector against
   Eldar Corsair lists, so Eldar fleet lists or hand-built fleets, and a faster runner than
   the ~80s GUI game), the AI forcing activations, the expert AI per unit, a character's
   ship-only re-roll forcing only that ship, locked ships enforced for humans, a human
   command phase offering only orders.  (Built so far: TODO_DONE.md 13.)

14. Eldar and Necrons. Not yet: holofields against other direct non-gunnery attacks besides
   lances. Not yet: Eldar bombers re-rolling attack dice, fighters' 4+ save per wave and
   first interceptions, the AI's hazard / strike maths for stealthy ordnance. Not yet:
   Superstructure Damaged's 3+ roll on turning, a second prow crit destroying port /
   starboard weaponry. Gaps still open (listed above, plus): Eldar fleet lists (Corsair,
   Craftworld; they play with "No fleet list"), Kinship and Heroes, the Void Dragon,
   Ghostships, the optional Dying Race, the AI's lance values ignoring the holofield save,
   Come to New Heading's extra turn in the AI's MMS moves, the move dialog's MMS help. Not
   yet: splitting a lightning arc's firepower between arcs, the squadron-volley path. Not
   yet: port / starboard relays (target-dependent: weapons can't fire at targets in that
   arc), monument damaged blocking re-rolls and the nightmare field. Not yet: reinforcements
   arriving awake, conserving ships phasing out when hulked, the +1 per hostile Space Hulk /
   Planet Killer / Blackstone. Not yet: firing at their own hulks after a target priority
   check. Not yet: Bloodswarm Nanoscarabs (+1, Dynasty). Gaps still open: the nightmare
   field (no profile has one), lightning arcs splitting fire between arcs, port / starboard
   relay crits, monument damaged, firing on own hulks, reinforcements awake, phasing out
   when hulked as conserving, the ground defences / Deathseed / their craft, Dynasty
   upgrades, the Reaper / Shroud / Dirge special rules, the Harvest and Dynasty fleet lists,
   the AI's Necron play (it values guns as usual and never plans around power conservation
   or alert levels). (Built so far: TODO_DONE.md 14.)

15. Rules bugs found by the code review. Left: `optional_rules.set_ship_source` binding the
   live state (harmless while the expert's sim doesn't use a GameState; revisit in To do
   18), Fleet Engagement's AI formation pick by `random` (an AI choice: seeded with the AI's
   choices in To do 17), the "0.35 per point" estimates (replaced by the Gunnery table, To
   do 30). (Built so far: TODO_DONE.md 15.)

16. Performance and a headless runner: done (TODO_DONE.md 16).

17. Recording and replay. Still to do: replaying games with human players (the recorded
   human decisions fed back in place of the dialogs: needs To do 18's game flow out of the
   Tk panels, so it waits for it), the viewer stepping through a game (snapshots + events +
   the text log), `map_maker`'s terrain randomness (part of the start state for now). (Built
   so far: TODO_DONE.md 17.)

18. Code structure. nothing listed open. (Built so far: TODO_DONE.md 18.)

19. Dark Eldar and Tyranids. (Built 2026-12-02: the AI's boarding value with the 2D6
   (highest) for Tyranids and the Infested Space Station (`ai_hazards.boarding_vp`);
   escort squadron sizes / Kraken / same weapon were already checked
   (`squadrons.squadron_errors`, `fleet_lists.escort_squadron_limits`), the lists' stale
   "not checked" note removed; ordnance swarms, `tyranids.SWARMS` /
   `swarm_entries` in the Hive and Gestating lists, at most 10% of the fleet's points,
   placed at deployment as markers at the front of the owner's zone (readings: 4cm apart,
   hull-borers facing the enemy zone, antibodies outside the launch limit, one squadron
   each, not in waves; owner: their cost to the opponent when removed, as mines bought as
   defences); Pheromone Rage, a
   fleet-unique +10pt option on a capital ship, attack rating 3, not in the Gestating list;
   the
   biomorph effects, `tyranids.psychic_scream_penalty` (in `subplots.leadership`, every
   Ld test), `extra_repair_dice`, `vanguard_link_shift` (in `get_column_shifts`),
   `tenacity_full` (in the order halving of batteries and lances);
   `tests/test_tyranid_biomorphs.py`; Massive Haemorrhage, the Catastrophic table, spore
   clouds as blast markers, Spore Fields and Orbital Defence Spores, see below.)
   Built 2026-12-02 (the last items): the AI's synapse control order by expected VP
   (`ai_player.synapse_control_gain`: a unit's free move over its instinct's forced move,
   via the move score; `tyranids.default_control_order`, also "Auto"); boarding after an
   instinctive "board" move was already declared (`tyranids.contact_attacks`, now tested);
   the Support Assets' unit limits on bought defences and in the scenario fleet check
   (`scenario_fleets.support_limit_errors`, Pelucidar's four minefields); the AI deploying
   out of reach of enemy mines already on the table (`ai_deployment._mine_risk`).
   Not built (a design choice, not a gap): valuing next turn's Instinctive Behaviour in
   this turn's move scores. (Built so far: TODO_DONE.md 19.)
   Built since (2026-12-01): Living Barrier (`tyranids.living_barrier`: a Tyranid capital
   ship behind the base of a ship with the rule within 15cm, on the line of fire, reading;
   target priority at -1 Ld via `command_check_ld(ld_mod=)`, in the Fire dialog and the AI;
   a test already taken that turn stands, reading); spore clouds as a blast marker for enemy
   ships in contact (`optional_rules.spore_cloud_contacts`, counted by
   `count_blast_markers_touching` and `in_blast_contact`, so shields, Ld, speed and
   shooting); phage mines (`fleet_loader._phage_launchers`: one mine launcher per gland set,
   sharing the glands' load in `Ship.mark_launched`; mines carry "phage"; each hull hit a
   Fire critical, Brace's 4+ saving a hit, reading) (`tests/test_tyranid_barrier.py`,
   `tests/test_phage_mines.py`). The AI values phage mines as fires (`ai_hazards.mine_value(phage=)`,
   the exact hit count's `fire_value`; enemy phage mines in the move hazard as
   hit-equivalents, `marker_hits`). Spore Fields and Orbital Defence Spores: built (below).
   Dark Eldar: the Mimic Engine's protection built (`dark_eldar.mimic_hidden`: until the
   end of the first game turn, more than 30cm from every enemy vessel, not revealed, not
   against Necron / Tyranid fleets, so neither the Fire dialog, the AI's targets nor its
   torpedo targets pick it; revealed for good by firing (`resolve_batteries / lances`),
   turrets (`ordnance.turret_dice`) or launching (`Ship.mark_launched`);
   `tests/test_mimic_engine.py`). Its free 15cm move after deployment (built, below); a human's
   torpedo launch aimed at a hidden ship (built 2026-12-02: `dark_eldar.mimic_launch_blocked`,
   checked in the launch dialog before any roll: barred when the straight path's first enemy
   contact is a hidden ship, reading; `tests/test_mimic_engine.py`). Superstructure Damaged's turn roll
   was already built (`dark_eldar.superstructure_strain`).
   Built 2026-12-02: the Mimic Engine's free 15cm move after deployment
   (`dark_eldar.run_free_moves`, `GameFlow._mimic_free_moves`: each ship, a squadron
   together (reading), picks stay or a turn of 0 / 45 / 90 each way and 5 / 10 / 15cm, no
   special orders; the AI by its move score, keeping a hidden ship more than 30cm from
   every enemy (judgement); a player through the recorded prompt; none against Necrons or
   Tyranids; `tests/test_mimic_engine.py`).
   Tormentor Spire, slice 1 built 2026-12-02 (playable: immobile high orbit defence,
   Ld 8, its torpedo launcher (plasma, leech, boarding) and 2-module Impaler bay all round,
   the Dread Archon may lead from it (reading: +2 on its 8), its own crit table
   (`tables.TORMENTOR_CRITICAL_HITS`: Solar Collector halves every weapon,
   `models.armament_halved`; Superstructure a D6 at the start of its turns, 1 = 1 damage;
   Polarization Field Offline drifts it 5cm towards the nearest phenomenon each of its
   turns, reading, `dark_eldar.tormentor_turn_start`), Night Shields (+10cm range for enemy
   shooting and teleports, `combat.shooting_distance`), Polarization Field (no solar flare
   effects, no blast marker / gas cloud damage; replaces Spectral Plating);
   `tests/test_tormentor.py`). Docking built 2026-12-02 (`dark_eldar.dock_step`: at the
   start of the owner's turn, readings, a Dark Eldar ship touching a friendly Tormentor may
   test Ld to dock, a docked one to undock; docked ships are held like standby ships, no
   moving, attacks or launches, `scenarios.on_standby`; docked all turn: +2D6 repairs and a
   free reload in its end phase; the station +2D6 in a turn no ship was docked with it;
   the AI by expected VP, `ai_dock_wanted`: the repairs' exact gain and the reload against
   the turn of attacks given up, and a move-score term towards the station when that is
   positive; a player through the recorded prompt, `GameFlow._dock_hook`). Webway Portal
   built 2026-12-02: the Raiders list's own ships as reserves at half cost, refits and
   options halved too (owner ruling: they change the ship's cost; an odd total rounds up,
   reading; `fleet_model.priced`, key `webway:`), one per three
   of the matching type taken from the list (s.4), counted against the list's limits, only
   with a Tormentor (`fleet_lists.fleet_list_errors`); loaded off the table
   (`webway_reserve`); from game turn 2, after the owner's movement, a D6, 5+: one unit
   arrives at the table edge nearest a Tormentor, its mimic engine gone
   (`dark_eldar.webway_arrivals`; the AI the dearest unit, reading; a player through the
   recorded prompt; none without a Tormentor on the table, reading); `tests/test_webway.py`.
   PINNED, needs the owner's confirmation: a Webway reserve's VP. As built (owner,
   2026-12-02: keep it for now) it scores the half cost paid, its "points value".
   Hidden Base built 2026-12-02 (`dark_eldar.hidden_base_errors`: a warning at the game's
   start when a Tormentor is on the table in the Flare Region, Mercurial Zone or Inner
   Biosphere; the battlezone is the random terrain's, `GameState.battlezone`, or the one a
   scenario fixes; unknown for demo / blank / edited terrain). The AI's estimates include the Night Shields everywhere a range to a
   target is taken (owner: a 30cm lance 25cm away is out of range): `get_column_shifts`,
   `lance_expected`, the range checks, `ai_hazards._mount_bears` / fleet hits / focus /
   matchups, the move score's arc score and the search's sim (`SimShip.night_shields`).
   Minefields built 2026-12-02 (owner rulings, docs/RULINGS.md "minefields";
   `src/minefields.py`, `tests/test_minefields.py`): Minefield, Spore Field (phage mines),
   Deathseed Minefield as an asteroid field tagged with its owner; detection in the owner's
   ordnance phase before ordnance moves (inside: a mine attack at once; within 30cm: a mine
   at the nearest edge point, moving that phase; the modifiers; no veil detection); D6
   blast markers cleared each end phase; placed at deployment (D3x5 by D3x5cm, an edge
   within 15cm of any phenomenon, gravity wells allowed (owner); a player through the recorded
   prompt from ranked spots, the AI between its objective and the enemy's zone); Orbital
   Mine, Orbital Defence Spores (phage), Deathseed Mine as mine markers in a planet's
   gravity well, between the objective and the enemy's zone as far as the well allows
   (owner), 5 VP each to the opponent when removed
   (`orbital_mine_vp`). The board labels minefields in their owner's colour.
   Still open in 19: the AI valuing an enemy minefield's mine risk in its moves (today it
   sees only the asteroid navigation test); the Support Assets' unit limits (0-2
   minefields) on bought defences. Built 2026-12-02: Orbital Defence Spores' Antibodies
   (+5pts, option "Antibodies": an antibody squadron marker, 15cm multi-role fighter /
   assault boat, Tyranid raid bonus, placed as an orbital mine, outside the launch limit
   and recalls (`no_launch_limit`), its 10pts scored when removed, reading). Found and
   fixed on the way: Surprise Attack's standby squadrons of more than 9 ships couldn't be
   placed (one ring at 40-degree steps; now free spots on rings within 15cm, the squadron
   kept together). Built 2026-12-02: the AI's death-blast value for Tyranid ships,
   exactly as resolved (`ai_hazards.blast_kinds`, `blast_hull_pmf`, `blast_vp`: the eruption
   a gunnery attack at the target's type, aspect and Armour past its shields, the detonation
   4+ / a 6 beyond 15cm ignoring shields, no ordnance swept), in kill values, hulk shots
   (the Tyranid re-roll table), positioning and the search's sim
   (`tests/test_tyranid_blast_ai.py`).
   Also built: the Tyranid Catastrophic Damage Table (`tables.TYRANID_CATASTROPHIC_DAMAGE`,
   `lookup_catastrophic(roll, ship)`: 2-7 drifting carcass and 8-9 death throes as drifting
   / burning hulks (they drift 4D6cm and leave blast markers as hulks do; death throes
   re-roll as a burning hulk, at the hulk's drift rather than the end of the movement
   phase, reading), 10-11 biological eruption and 12 bio-plasma detonation
   (`combat._tyranid_explosion`: half / all starting hits in blast markers, a pyro-acid
   gunnery attack at firepower = starting damage or a bio-plasma attack at Strength = half
   it past the shields, 4+ / a 6 beyond 15cm, at every target within 3D6cm; readings: the
   Gunnery table column from the target's type and aspect, no shifts; no ordnance removed)
   (`tests/test_tyranid_catastrophic.py`). Not yet: the AI's death-explosion value for
   Tyranids (it uses the standard table's odds). Massive Haemorrhage's spray built
   (`combat.haemorrhage_spray`: 2D6cm, a Strength 1 bio-plasma attack at every other ship,
   4+ past its shields, and every ordnance marker, removed on 4+, readings).
   Infested Space Station built 2026-12-02 (`booklet_ships`: immobile, Space Station crits,
   Ld 7 (orbital station; the Tyranid nominal Ld alike, reading), "Lance Battery" as lances,
   rule `genestealers`: troops doubled and 2D6 highest in boarding (`boarding._rolls_2d6`),
   +1 to its raids and -1 to enemy raids; no Tyranid rule, no options;
   `tests/test_infested_station.py`). Not in the fleet lists (owner: defence stations are
   left to scenarios, docs/RULINGS.md). Checked:
   Gothic v the Hive fleet plus the station (seed 2, 6 turns, every advanced rule), replay
   identical.
   Checked: a Gothic v Tyranid Hive game (seed 1, normal, every advanced rule) to the end
   in 167s (the Hive won 558-100), its replay identical.

20. Port the engine to Rust in a new branch (owner: third-last task, before online play; plan
   section 7; determinism and the window: "Window and port" under the agreed order). Python
   is the reference until the port replays every golden game identically, then retired (the
   tests and booklet checks ported too); the port must reproduce Python games exactly from the same seed and events (To do 21's records and
   golden games), which is what keeps the two from drifting; every booklet export and owner
   ruling lands in Python first. Order inside the port: the replay reader first, then the
   engine until every golden game replays identically, then the AI. Measure with the
   headless runner (To do 16) before and after.
21. Replay system as the comparison standard (owner: before the port, so both versions can be
   compared). Builds on To do 17's recorder, which comes early; this finishes it once the rules
   have settled:
   - an audit that every decision and roll the engine makes is recorded, including the
     rules and factions added since To do 17 (Dark Eldar, Tyranids, To do 4 / 5 units...);
   - a versioned, language-neutral record format (JSON with a written schema: start state,
     seed, rolls, events, snapshots), not tied to Python objects;
   - a Python replay verifier that re-runs a record and reports the first divergence (turn,
     phase, event, state difference);
   - a golden set of recorded games covering every faction, scenario, optional rule and
     both turn systems, regenerated and re-verified after each rules change;
   - a determinism test in the suite (record, replay, compare).
22. Team play (owner design): two teams, each team one side, so the engine stays two-sided
   (`player` 1 / 2 is the team) and the number of phases is unchanged. Players on a team are
   "like the same player but cut up": each ship belongs to one team member (a controller,
   human or AI), and all of a team's ships act in that team's phases together, whoever
   controls them. IGOUGO: the team's movement / shooting / ordnance / end phase as now, each
   member acting with their own ships, the phase ending when the team is done. Alternate
   activation's bags: unchanged, the dice just carry the controller's name (a drawn die of
   the team's lets the member it names activate one of their units; System 1's order and
   System 3's choice per team). Victory points, holding the field, scenario roles and turn
   order per team. Plan: a controller per ship (`Ship.controller`), team rosters on
   `GameState`, the UI's action filter by the seat at the screen, AI seats per controller,
   setup screens for teams. Owner rulings (no rules source, the owner's calls): each player
   has their own fleet list, commander and re-roll pool; points are split equally by default,
   adjustable at setup; fleets of different factions on one team follow their factions'
   normal allies rules; team-wide choices (System 3 first activation, end-phase blast marker
   removal, anything else the rules give "the player") are made by a nominated team leader,
   by default the player whose commander has the highest Ld.
   Slice 1 built (engine; `src/teams.py`, `tests/test_teams.py`): seats in
   `GameState.teams` ({"1": {"seats": [{id, name, ai, difficulty, fleet}], "leader"}}),
   `Ship.controller` (the seat; "" in an ordinary game); team fleets loaded per seat with ids
   unique across the team and squadron names prefixed by the seat (`fleet_to_ships(seat=,
   used=)`, `load_team_fleets`); each member's own commander and re-roll pool
   (`TurnController.get_flagship(player, ship)` -> `teams.flagship_for`, used by the
   re-roll pool, radiation and Signaling checks); no squadron across members
   (`squadrons.squadron_errors`); pre-game steps per member (`teams.seat_scope`: inside it
   `gs.player_ships` returns only that seat's ships: forming squadrons, placing the
   commander); the team leader (`teams.leader`: nominated, else the highest commander Ld);
   AI per seat (`teams.is_ai`, `GameContext.is_ai_controlled(player, ship)`, the starting
   Ld roll); equal points split (`points_split`); the headless runner plays teams
   (`--fleet1 a.json,b.json`). An all-AI team is played by one AIPlayer for the side.
   Checked: a 2 v 2 AI team game (Gothic + Bakka v Tau Merchant + Chaos, seed 1, normal,
   6 turns, every advanced rule) played to the end in 225s and its replay was identical.
   Slice 2 built (`tests/test_teams.py`): mixed teams in the game flow: in a team's
   phase the AI plays its members' ships (`teams.set_acting`: `gs.player_ships` of that
   side lists only the acting members' ships), then hands the phase to the human members
   (`GameFlow._is_ai_turn` / `_finish_ai_phase`), who act with their own ships and end it;
   the end phase is resolved once for all, each ship's decisions by its own member
   (`_end_choice`); every prompt about a ship goes to its member
   (`is_ai_controlled(ship.player, ship)`), team-wide ones (no ship) to the leader
   (`teams.is_ai`); the AI hooks (raids, Impalers, slaves, synapse, Mechanicus gifts) are
   team-aware. A team's AI members play at the first AI member's difficulty (per-member
   levels within one team: not yet).
   Slice 3 built: the set-up wizard's "Team Game..." (`src/team_setup_ui.py`, minimal
   Tk: 1-3 members a side, each a fleet, AI or human and a difficulty, the leader auto or
   chosen; `main` loads every member's fleet), deployment per member (each AI member
   forms its squadrons and places its commander on its own fleet; an all-AI team deploys
   itself, a team with a human member is placed by the humans), `tools/gui_checks/
   team_setup_check.py`. Not yet: the points split in the dialog (equal by default; the
   fleets' own totals are used), "Move commander" per member for humans.
   Slice 4 built: alternate activation for teams (`AAPanelMixin._aa_member`: every
   remaining die is a unit's, so a drawn team die names the member controlling a unit
   drawn at random from the team's remaining ones, seeded `game_random(gs, "aa_member")`;
   System 1's named unit names its own member; the AI plays an AI member's units, a human
   member acts only with their own, `_aa_unit_filter(member=)`; AI phase planning runs
   for any side with an AI member); Fleet Experience and Secret Intelligence's extra
   re-roll use each member's own commander (`subplots._flagship(gs, player, ship)`).
   Checked: an alternate activation team game (2 v 2, seed 1, normal, 4 rounds) played to
   the end in 207s and its replay was identical.
   Owner ruling, built: only the team leader's flagship is the admiral (Kill the Admiral,
   Chance Encounter, Rescue; `teams.is_admiral`).
   Team play is done but for these leftovers: the points split in the set-up dialog
   (equal by default; the fleets' own totals are used), "Move commander" per member for
   humans, per-member AI difficulty within one team, a team with a human member placing
   its AI members' ships itself (humans place them today).
   Old plan: (4) alternate
   activation's dice carrying the controller; then the other places that read "the
   flagship" of a side (Fleet Experience, Kill the Admiral, the AI's flagship exposure)
   per member where the rules mean each commander.

23. Online play (owner: another task, the second last, just before the ML-trained AI;
   worked on before, not finished). Today: `web/` +
   `src/web_*.py` run the whole game in one browser on Pyodide (Python compiled for the
   browser, in a Web Worker, Netlify for the COOP / COEP headers) with their own older
   copy of the game flow (`WebGameContext`, simplified rules); `network.py` is desktop LAN
   only (the full state over a raw TCP socket each phase end). Neither is online play.
   Owner decision: peer-to-peer lockstep. Each player's client runs the engine itself
   (after the port, To do 20, the compiled engine, e.g. Rust built for WebAssembly in the
   browser, or the desktop app), both start from the same start state and seed, and they
   exchange only decisions (To do 17's events: moves, orders, targets, launches, prompts'
   answers); each applies the other's decisions, so both games stay identical. Needs:
   exact determinism (every roll from the seeded dice, no unseeded `random`, no
   order-dependent iteration over sets / dicts, float results identical on both machines),
   a state hash exchanged each phase to catch a divergence at once (then resync from the
   other side's snapshot), hidden information kept fair (secret formations, Escalating /
   convoy contact markers, Treasure Haul: commit a hash first, reveal later), a small
   signalling / relay service only for finding the other player and NAT traversal (WebRTC
   data channels; a relay when a direct link fails), reconnect by replaying the record, and
   the AI run by the client of the player who owns it. Dice (owner): online games can turn
   typed dice off (a game setting, off by default online; both players must agree to allow
   them; typed rolls go to the other side as a decision, tagged "manual"). Digital dice, two
   settings: "shared seed" (both clients know the seed from the start: simple, but a modified
   client could read every future roll and a player choosing the seed could pick a good
   one; fine between friends) and "cheat-proof" (commit-reveal: each side commits a SHA-256 hash of a
   random secret of 128+ bits, then both reveal and the roll comes from the two together, so
   no one picks the dice; new randomness is revealed for each roll, after the decision it
   follows is locked in, never once per game or per phase, which would let a modified client
   read ahead; each side commits at the start to a hash chain of secrets and reveals the next
   link with each roll, one message each way; it guarantees fair, unpredictable dice
   only, not against outside help). Disconnects (owner): never an automatic loss. The game
   is its record (start state, seed / commitments, rolls, events) and both sides hold it, so
   a disconnect pauses the game and either player resumes it later (the two records and a
   state hash compared, the side behind catches up from the other's); a stalling player
   gains nothing, since its committed chain fixes the secret it must reveal on return; a
   forfeit only after a time limit both players agreed in setup (off by default). Play by
   mail (owner: must be possible): each player's turn is sent as a file / message carrying
   its decisions and the record. Dice by mail (owner): two options, shared seed (trust) and a small
   signing dice service both trust (as play-by-mail dice servers do; fair with neither
   player online, but a server); not the opponent's client answering online, which isn't
   play by mail. Default for play by mail: shared seed (owner). Not commit-reveal ahead of time:
   secrets handed over in advance let a player read its own turn's rolls. Owner decision: cheat-proof is the online default; shared seed is an
   option the players can choose instead. Team play (To do 22) adds one peer
   per seat. Retire `WebGameContext` and the LAN `network.py` rather than extend them.
24. AI list builder. Not yet: reserves and detachments, the builder in the window (a minimal
   Tk button, To do 26's demo), squadron formations and capital squadrons (To do 28),
   commander placement after the Ld roll (To do 29), upgrades bought by role rather than at
   random. (Built so far: TODO_DONE.md 24.)

25. Fleet building completeness: done (TODO_DONE.md 25).

26. Demo rework. Not yet: the full version in the browser window. (Built so far:
   TODO_DONE.md 26.)

27. Favourite fleets: done (TODO_DONE.md 27).

28. AI deployment. not yet: deployment by strategy, the alternating deployment orders, the
   players' formation setter. (Built so far: TODO_DONE.md 28.)

29. Commander placement. Not yet: secondary commanders (Strategic Commanders, Dracons,
   Veteran Captains...), the Rogue Trader detachment's man o' war (men o' war aren't built).
   (Built so far: TODO_DONE.md 29.)

30. Exact hit distributions for the AI's threat and VP values. not yet, the sim ships carry
   no special rules; a cached lookup, about 0.4 microseconds a weapon). Not yet: exact
   distributions in place of the Poisson counts (`poisson_at_least`; needs `damage_vp` to
   take a hit distribution rather than a mean, and the phase's committed fire kept as one
   per target), the wave / CAP / turret chain by DP. Not yet: Lock On's re-rolls and low
   orbit's 4+ to fire in the estimate; the shield bypass in our own target choice (`shot_vp`
   takes all hits through the shields). (Built so far: TODO_DONE.md 30.)

31. Log of random decisions: done (TODO_DONE.md 31).

32. Playability. Still to do: the other seven fleets (catalog gaps: Tau Protector's Emissary
   options, Ork kustom force field / zzapp gun swap / looted vessels, Necron Dynasty
   upgrades, Eldar commanders, Dark Eldar and Tyranids, To do 19 / 25); the AI doesn't
   deploy its own ships (the human places them or presses Auto-Place; To do 28); with "No
   fleet list" the Edit dialog still offers every list's options (s.4: no restrictions,
   kept).  (Built so far: TODO_DONE.md 32.)

33. Guessed values to compute. Not yet: the squadron brace's gain from the hits on the other
   members. - Boarding crits on the target's own table: `hit_and_run.boarding_crit_value`
   (as `boarding._boarding_crit_check` rolls it: an escort 1 damage, else a D6 at least 2 on
   the raid table after the cascade; a Haemonculi ship's crit a Fire; Pain Frenzy's re-roll
   of a weaker result), used for all four crits in `ai_hazards.boarding_vp`. (Built so far:
   TODO_DONE.md 33.)

34. Strategy candidates for every ship. Not yet: the easy AI (no search: it never tries
   them), squadrons planning one heading, strategies longer than 2 turns, the move score's
   firepower units in VP (its `max(1.0, value_per_hit)` floors), a strategy carried over
   between turns (each turn re-plans from scratch). (Built so far: TODO_DONE.md 34.)

35. Machine-independent AI thinking (owner, 2026-12-02): the AI must decide the same on any
   hardware or load, so games and replays match everywhere (and online play, To do 23,
   needs it). Today the search is cut by a deterministic node budget
   (`lookahead_ai.NODE_BUDGET_FOR`: sim turns a decision, i.e. a count of calculations, not
   time); a wall-clock time guard (`TIME_BUDGET_FOR`) remains as a last resort, raised on
   2026-12-02 to 30 / 30 / 60 / 150s after it caused a replay divergence on a slow machine
   (decisions took 2.0-2.2s against its old 2s; stats kept in
   `docs/measurements/search_stats_2026-12-02.txt`: depth, deepest line, lines, cuts,
   nodes, strategy and time per decision). Owner (2026-12-02): do (a), (b) and (c); not (d);
   keep a time limit, but only to detect a search that is stuck, never to change a
   decision. (a) Decisions never depend on the clock: the time limit only reports a stuck
   search (log / error), or is replaced by a second count-based cap. (b) Whether the node
   count is a fair measure of work at every difficulty (one node = one sim turn of both
   sides; positions with more ships cost more per node), or a finer count (move
   evaluations) is better. (c) Audit the AI and engine for any other time- or
   call-order-dependent choice (only save-file timestamps use the clock today).


36. Scenario fleets (owner, 2026-12-02): defence stations, minefields and transports are
   taken by scenario, not by fleet list (a list's own ones, e.g. the Rogue Trader convoy
   ships, stay list ships). (a) Every scenario checks the selected fleets are valid for it
   (points per side, the support units it allows or requires, its force rules). (b) Fleet
   builder: a toggle (off by default) showing minefields, defence stations and transports;
   a scenario chooser showing that scenario's rules and checking the fleet against them
   (e.g. Planet Strike: the defender's extra 20% on planetary defences; such a fleet is
   then invalid for Cruiser Clash); open a saved fleet, edit it, save it or save it as a new
   fleet. (c) Fleet selector: a toggle (on by default) hiding fleets with scenario units,
   and one showing only the fleets valid for the chosen scenario.
   Built 2026-12-02 (`src/scenario_fleets.py`, `tests/test_scenario_fleets.py`): scenario
   units by roster group (Support Assets; a faction's Defences / Planetary / Orbital
   Defences, the Haven Spire; transports), unless a fleet list of the faction offers the
   class (Rogue Trader convoy ships, hulks, hive ships stay list ships); `SCENARIO_UNITS`,
   what each scenario allows each side; `fleet_errors(data, mode, side, agreed)`: points
   (planetary defences from the scenario's extra points first), units allowed and counted,
   the list's rules for the rest, Cruiser Clash, `scenarios.force_errors`;
   `game_fleet_errors` at every booklet scenario's start (window and headless runner).
   Fleet builder: "Show scenario units", a scenario + side chooser with "Show its rules",
   the check for that scenario, Save (over its own file) and Save As New; loading a fleet
   keeps its Support Assets. Set-up: "Edit..." per fleet, "Show fleets with scenario units"
   (off) and "Only fleets valid for the chosen scenario" (each player's side).
   Owner rulings (2026-12-02, docs/RULINGS.md): (1) the D6x10 extra defence points are
   rolled and bought at deployment (`src/defence_purchase.py`), never in a fleet file;
   (2) "a scenario with a planet (present)": the scenarios that always place one;
   (3) Tau: all five orbital stations barred (Rulebook p.75); (4) Planetary Assault counts
   the attacker's own fleet (both sides share the limit).
   The AI's defence pick (owner, 2026-12-02: a strategic choice, not expected VP): random
   among the defences that keep the most points spendable (`defence_purchase.auto_pick`).
   Not yet: the selector's filters don't cover team games; the Support Assets' unit limits
   (0-2 minefields, 0-3 Blackstones...) aren't checked on bought defences.
