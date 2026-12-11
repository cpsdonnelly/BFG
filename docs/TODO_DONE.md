# To do: full history (archive)

Every To do item in full, built parts included (owner: finished work kept here for revisions). The open items alone are in docs/TODO.md. Item numbers are IDs cited in code and docs.

### To do (detail in docs/HANDOFF.md)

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
   Finished 2026-12-10: the window saves a game record at game over (`saves/records/<game>_<seed>.json`, `GameFlow._write_record`), so a game with human players replays from its recorded decisions (`tools/replay_verify.py`) and can be stepped through (`tools/replay_viewer.py`, a minimal Tk viewer); random maps draw from the game's recorded dice (`map_maker._uniform`). A window game's record replays exactly (checked under xvfb).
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
2. Strike planning by expected VP when the strike lands (owner discussion; design in
   docs/HANDOFF.md "Ordnance strike planning"): crit values over the turns they last (damage
   control s.36), threat at the target's next shooting phase, travel time and which player's
   ordnance phase the wave lands in, losses on the way (fighters, blast markers, reactive CAP,
   target leaving), enemy guns vs waves (one hit removes a whole wave on 6+, s.25 / s.30) and
   when to split a wave, a risk preference from the game state, the expert AI using the same
   terms. Owner: the expert AI thinks several turns ahead, so it must be aware of a turn limit: if it
   is behind and the game is near its end it should play riskier moves (and, by the same
   logic, play safe when ahead). Its search already stops simulating at the limit
   (`SimState.is_terminal`), but scores outcomes by expected VP only, which is risk-neutral.
   Plan: with a turn limit, score by the chance of winning instead: VP margin now plus the
   expected swing, against its spread over the turns left (e.g. a normal approximation from
   the shots' variance); behind with few turns left, high-variance moves (closing to brawl,
   all-in strikes, rams, risky disengage tests not taken) gain; ahead, low-variance ones. The
   normal AI's re-roll, brace, disengage and strike choices should use the same game-state
   preference; scenario points (e.g. Domination) count in the margin. One function feeds the planner, AI launches, bombers vs assault boats, multi-role
   attack modes and Wings of Fury. Built: crit-over-time value and the reach model for raids
   (`hit_and_run.armament_threat_value`), the time discount (`phase_weight`), and strikes
   valued when they land (`ai_hazards.strike_timeline`, used by `_strike_option` and
   `plan_strike_targets`: arrival phase from both players' ordnance moves and the target's
   predicted track, each option at its own wave's speed (the slowest craft); the raid's
   repair window from the landing turn (1 end phase in ours, 2 in the enemy's;
   `raid_result_value(..., end_phases)`); enemy guns in reach of the waiting wave in each
   enemy shooting phase before arrival (Ordnance column, one 6 removes the wave, out of arc at
   half, x `ENEMY_FIRE_AT_WAVE` 0.5, judgement); reactive CAP from a loaded target carrier
   when an enemy ordnance phase comes first, incl. the arrival one (the enemy moves its
   ordnance first, s.15), at `REACTIVE_CAP_WEIGHT` 0.5 (judgement); reactive intercept (owner:
   "reactive intercept should also be a strategy"): any other loaded enemy carrier whose
   fighters can reach the waiting wave in an enemy ordnance phase up to arrival
   (`reactive_intercept`), fed to the planner like CAP (each meets the wave's lead, s.19 /
   s.25) at the same weight; enemy fighters already flying free that can reach the waiting wave
   by an enemy ordnance phase (they move in every ordnance phase and need no launch,
   `airborne_intercept`, `AIRBORNE_INTERCEPT_WEIGHT` 0.75, judgement); the planner mixes every
   interception case and picks the fighter / bomber split against them;
   `tests/test_strike_timeline.py`). Owner: a fleet with less launch capacity can still neuter
   one with more (6 interceptors cut a wave of 8 to 2, turrets take more), so enemy carriers
   threaten our strikes and striking outside their umbrella is a strategy: a target within an
   enemy carrier's fighter reach is worth much less (23.6 VP vs 42.6 in the open in
   `tests/test_ai_air_doctrine.py`), so the strike goes to the open one. Our own side already
   intercepts reactively: free fighters go at enemy salvos / waves in flight
   (`_threat_slots`, 0.75), and holding bays counts next turn's defence (`_hold_bays`).
   Effects: faster assault boats now beat a slower fighter / bomber wave in the owner's
   4-turret 6+ example (they land a phase sooner, less time under the target's guns; at equal
   speed the bombers still edge it); an enemy carrier holding loaded fighters 35cm away makes
   our strike land after its guns and CAP, so CAP for our weak friend wins, while from within
   one bomber move the full wave wins. Crit values beyond the next shooting phase: built
   (see "Wings of Fury re-rolls"). Reactive CAP for craft already in flight: built (in-flight
   craft are re-targeted with the same interception cases, `ai_hazards.interception_cases`,
   shared by `_strike_option` and `plan_strike_targets`; `tests/test_ai_air_doctrine.py`).
   Splitting waves against enemy guns: built for fighter / bomber strikes at launch
   (`AIPlayer._two_wave_value`: one hit removes a whole wave, s.25, but each enemy weapon
   fires at one marker, so two waves share the shots out, `ai_hazards.split_wave_survival`
   on `strike_timeline`'s "shots"; each wave then faces the turrets and suppresses alone and
   gets half the interceptors; outcomes mixed over which waves get through; the launch forms
   the two waves, `_wave_groups`). Splits when the guns on the way matter more than the
   turrets: under two gunships vs a 1-turret target it splits, vs 4 turrets or with no guns
   it stays one wave (`tests/test_strike_timeline.py`). Not yet: splitting assault boats or a
   wave already in flight, more than two waves, the turret-split bonus for split waves.
   Risk preference, expert AI: built (`lookahead_ai.win_score`, used by `_evaluate` when the
   game has a turn limit): the leaf scores the chance of winning, Phi(margin / sigma), where
   the margin is today's (VP banked + next turn's swing at `LATER_TURN_WEIGHT`) and sigma^2 =
   turns left x mean ship value x both sides' expected VP a turn (a turn's swing is lumpy: a
   ship of value V dies or it doesn't, variance about V x its expected VP), floored at 2% of
   the points; plus `RISK_TIEBREAK` 0.1 x margin / points (judgement) so more VP still wins
   when the result is settled. Behind on the last turn a brawl beats staying out of range;
   ahead the reverse; without a turn limit the leaf is expected VP as before
   (`tests/test_lookahead_sim.py`). Normal AI, built: `ai_hazards.game_risk` (margin from
   `victory_points`, spread from `outcome_sigma`, shared with `win_score`) and
   `certainty_equivalent(gs, player, outcomes)` (a gamble's sure-VP equivalent: its average
   without a turn limit; with one, the VP change with the same chance of winning, so worth
   more than its average when behind, less when ahead). Used by disengaging (staying is a
   gamble on being crippled or destroyed, leaving a sure 10%: ahead it leaves more readily,
   behind less; a crippled ship concedes nothing extra by leaving, so it still leaves) and
   re-rolls (on the final game turn the bars drop to the lowest, 10 VP: left-over re-rolls are
   worth nothing after it) (`tests/test_ai_disengage.py`). Brace (`brace_value`, both choices
   by certainty equivalent), strikes (`_strike_option`'s `risk_value`: the strike gets past the
   guns on the way or not and meets each interception case; two-wave values and in-flight
   re-targeting still use the expected value) and the guns a disengaging ship gives up
   (`ai_rerolls.firepower_outcomes`: a kill / cripple / neither gamble; staying is it and the
   damage gamble together) use it too (`tests/test_ai_disengage.py`,
   `tests/test_strike_timeline.py`). The expert AI values its own ordnance in flight:
   `lookahead_ai.SimOrdnance` (the searching player's torpedoes, bombers and assault boats;
   fighters, mines, CAP and torpedo bombers left out), moved through both ordnance phases of
   each sim turn and resolved on contact as `marker_hits` counts it (`_resolve_ordnance`), and
   counted in the leaf's swing while still flying (`_ordnance_swing`), so the enemy's moves in
   the search dodge it; the enemy's ordnance stays a root-move cost (To do 11 b) to avoid
   counting it twice (`tests/test_lookahead_sim.py`). Scenario points in the margin: built
   (Domination and Planet Strike, see To do 7). To do 2 is done.
3. Mines and torpedo bombers (built this session; s.17, s.21, owner rulings).
   Mines: the swap "up to two cruisers [or battlecruisers / heavy cruisers] may replace all
   of their launch bays with mine launchers, +5 per bay" (`booklet_options.mine_launcher_options`,
   `MINE_SWAP_GROUPS` by each list's wording: Navy Cruisers / Battlecruisers, Mechanicus,
   Space Marine and Inquisition Cruisers, Chaos Cruisers / Heavy Cruisers, Tau any cruiser
   but light cruisers; one launcher per bay in the bay's location; `fleet_max:2`); the
   Bastion gains mines as a third mode of its modular bays (strength 2, +10, `mark_launched`
   unloads all three modes); `ordnance.lay_mines` (one per launcher, halved crippled /
   braced) for the launch dialog and the AI; a crit to the launchers' location deals D3 extra
   damage (`combat.mine_launcher_crit`, raids too). The AI lays its mines when an enemy is
   within 60cm (three turns at 20cm). Readings to confirm: light cruisers aren't
   "cruisers" here; the Bastion pays +5 a bay for the third mode; Rogue Trader men o' war
   (not built) aren't offered. Torpedo bombers: "Attack craft: TB 20cm +Npts" adds the
   `torpedo_bomber` craft to the bays, Tau "Tiger Shark drone carriers +Npts" swaps the
   Mantas for `tiger_shark` (`booklet_options.torpedo_bomber_options`, `swap_craft`); they
   never attack ships (`attacks_ships` False), are intercepted like bombers, and from the
   ordnance phase after their launch turn a wave (or lone squadron) is replaced by one salvo
   of 2 a squadron facing any direction (`ordnance.torpedo_bomber_groups`,
   `fire_torpedo_bombers`; Tiger Sharks a Tau missile salvo, 20-40cm), removed at the end of
   that ordnance phase (`remove_spent_salvos`, `TurnController.end_phase`). Players: "Fire
   Torpedo Bombers" in the ordnance phase (target per wave or hold, "Auto (best)",
   `tools/gui_checks/torpedo_bomber_check.py`). AI: strike option "torpedo bombers"
   (`_strike_option`: survivors of the interceptors fire 2 each, turrets 4+ each on the
   facing), fires at the start of its ordnance phase at the ship in salvo reach worth most
   (`ai_hazards.torpedo_bomber_target`); the hazard model counts a salvo of 2 a squadron on
   the lowest Armour within craft move + salvo move (`marker_hits`). Firing in the enemy's
   ordnance phase: built (see "Owner ruling: torpedo bomber salvos placed on a ship"). Not
   yet: the salvo aimed by the lead / approach planner, Chaos "not if Stormbird gunships taken"
   (Stormbirds, To do 4), the Explorer's Bor'kan price.
4. Named commanders (built, `booklet_options.NAMED_COMMANDERS`: Lord Admiral Rath, Bakka
   list only, Ld 10, 150, two free re-rolls, +1 defending in boarding; Warmaster Abaddon, 13th
   Black Crusade only, Ld 10, 195, one re-roll a turn never saved (reset in
   `TurnController.begin_phase`), free CSM crew and Terminators, troop rating doubled;
   Kor'O'Mesme, Tau, Ld 9, 110, two free re-rolls; not yet: Rath's random refits and bought
   re-rolls, his battleship placement and the 1500 / 1000pt minimums, Abaddon's "You Have
   Failed Me", O'Mesme's crew skills, the Dominus Astra / Se'arle O'Mesme ships), daemonships, god-fleet boons
   (built: `booklet_options.GOD_BOONS`, only in their god's fleet list, needing that Mark:
   Veil of Lust (gunnery at it shifts right), Siren's Summon (0-2: enemy ships within 15cm
   fail every command check, Brace included; no plain Leadership tests either: a voluntary
   disengage test can't be taken (`blocked`, a squadron tests from a member outside 15cm),
   forced tests fail (asteroid / warp rift navigation, guided torpedo control, Heed the Machine
   Spirit), the AI's disengage value knows it; `tests/test_sirens_summon_ld.py`; sign-off
   answer 50: a forced disengage test (an escort leaving the table, Leadership 1 or less,
   Demiurg mercenaries) within 15cm fails with its normal result, `forced=True`), Miasma of
   Pestilence (no left shift within 15cm; ordnance attacking it destroyed on a 6 as
   through blast markers, `ordnance_movement._resolve_ship_contacts`; the AI counts it and the
   Modern / Remastered blast-contact roll via `ai_hazards.attack_survival` in `best_route` and
   the torpedo planners; `tools/gui_checks/miasma_check.py`), Plague Arks (0-3: a
   Fire critical on the other side of a boarding action); not yet: the Berzerker Tide, Warp
   Beasts, Strands of Fortune; also built: Mark of Chaos Undivided, `src/chaos_undivided.py`: on the Warmaster's / Lord's
   ship, 25pts; once per game before a command check the fleet takes its Ld until the end of
   that player's turn, Ld changes meanwhile kept; `GameState.undivided_hook`, a human is asked
   with "Auto (best)", the AI uses it when the test gains 0.25 pass chance or the fleet a point
   of Ld on average (judgement); not yet offered before plain Leadership tests; Stormbird
   gunships, `booklet_options.STORMBIRDS`: on a Chaos Space Marine vessel, no cost given, the
   bays carry only Stormbirds (multi-role, as Thunderhawks: 4+, 20cm) at half strength each,
   rounding up, and exclude torpedo bombers), Ork kustom upgrades / clans (built:
   `booklet_options.ORK_KUSTOMS` on a Boss's or Nob's ship, one each, Big Boss +1, Mega Boss +2
   (`kustom_count_errors`): Extra Turrets +2 max 6, Extra Power Field +1 shield, Mad Meks
   repairs on 4+, Mega Armoured Boarding Parties (crew +2, raids +1, enemy raids -1), Grot
   Riggers +1 Ld on Reload, Soopa Tellyporta 30cm (capital ships), More Dakka offered but not
   modelled; the Ork Nob (20); a Big Mek's extra repair die; clans Goffs (ram tests pass,
   turrets in boarding actions they start) and Evil Sunz (+2D6cm AAF) at +50% of the Boss,
   on his own ship only; not yet: Bad Moons, Deathskulls, Blood Axes, Snakebites, More Dakka,
   the Big Mek's hit restore, Nobz per 500pts, clan authority over further ships), the rest of
   the secondary commanders (Veteran Bond-Captains, Inquisitors; built: Elite Daemonhunters, Elite Captains, Bond-Captains, the
   Grey Knights Grand Master, see "Engine notes"), Inquisition Ordos.
5. Unplayable units (Zzapp Gunz built: lances hitting on 5+, `hits_on`, their random
   firepower rolled on D6s so a rolled 1 puts a blast marker at the stern once a turn,
   `combat._zzapp_firepower`; the AI values lances by `ai_hazards.lance_p`; the Slamblasta is
   playable now; Kustom Kannon built too: the Hammer Battlekroozer's prow weapon is an FP6
   killkannon (4+ to hit and crit) or a D6+2 salvo sharing one load, so firing either needs
   Reload Ordnance, `kustom_kannon`, `combat.spend_kustom_kannon`; the Hammer is playable;
   the Planet Killer's Armageddon Gun built: `combat.resolve_armageddon_gun`, the template
   swept 90cm straight from the stem, D6 hits under the hole, 1 under the template, shields
   apply, ordnance removed, stopped by planets / asteroid fields with D6 blast markers, not
   while crippled / AAF / Burn Retros / braced, Reload Ordnance recharges it
   (`armageddon_spent`); Fire dialog and AI (`_armageddon_value`);
   `tools/gui_checks/armageddon_check.py`; not yet: the reload roll's double / double-6
   malfunction (the command check keeps only the total) and exterminating planets): special movement (Nicassar Caravan, Kroot
   Warsphere, Space Hulk), fortress weapons (Ramilies, Fortress-Monastery), Pthuxutl
   disruptor cannon, Man O' War configuration.
   Ork Roks and Kroot Warspheres playable (2026-12-03): `src/roks.py` (docs/RULINGS.md, "Ork
   Roks and Kroot Warspheres"); `tests/test_roks.py`. The Warsphere's scalable hits and extras as options
   (`booklet_options.warsphere_options`).
   Space Hulks (Chaos, Ork) playable, core rules (`src/space_hulks.py`, docs/RULINGS.md,
   "Space Hulks"; `tests/test_space_hulks.py`). Then the Chaos Hulk's fleet rules, commanders on both,
   the Ork Hulk's commander and kustom changes, and the Big Mek's hit restore for every ship.
   A hulk's warp rift catches ships at once (`space_hulks._rift_catches`). High orbit's free
   turns for every ship (`movement.free_orbit_turn`; `tests/test_high_orbit_turns.py`). A space
   hulk's own gravity well and stationary orbits round it (docs/RULINGS.md).
   Nicassar Caravan and Rig playable, Natural Spacefarers (2026-12-03): docs/RULINGS.md,
   "Nicassar Caravan, Rig, Natural Spacefarers"; `tests/test_nicassar.py`.
   Activated Blackstone Fortress playable (2026-12-03): movement, no orders, automatic Ld
   tests, no crew, warp cannons (docs/RULINGS.md; `tests/test_nicassar.py`). Its Super
   Mega-Death Shot (2026-12-03): charge, swept template, centre hole, escorts and ordnance
   destroyed, disruption; human prompts with "Auto", the AI by expected VP, the template a
   move hazard; drawn on the board (`src/blackstone.py`, `tests/test_blackstone_shot.py`).
   The Planet Killer's recharge malfunction (2026-12-03): a Reload Ordnance check while the
   Armageddon Gun is spent rolls its two dice; a double 6 breaks the gun and causes a
   critical hit, any other double makes its next shot the last (`combat.armageddon_reload_dice`;
   the AI prices the risk, `AIPlayer._armageddon_reload_risk`; `tests/test_armageddon_gun.py`).
   The Fra'al Battlecruiser and the Pthuxutl war cruiser (2026-12-03): battleship turning,
   no Come to New Heading, a forced disengage test each turn once crippled at +1 Ld, the Ether
   Cannon's shield overload; the disruptor cannon's shot at ordnance attacking its ship
   (docs/RULINGS.md; `tests/test_rogue_trader_xenos.py`).
   The Stryxis Caravan Vessel (2026-12-03): the Rok rules (`roks.ROK_UNITS`), Ghost-Light
   weapons that never cause critical hits (`ghost_light`).
   The Fire Ship (2026-12-03): detonation after any stage of its move (prompt with "Auto",
   the AI by expected VP and a move term towards its best detonation), a 6 when destroyed by
   damage, -1 Ld on All Ahead Full (`src/fire_ships.py`, `tests/test_fire_ships.py`).
   Terminus Est (2026-12-03): its 420pts, Ponderous, Miasma of Pestilence, the Hives of
   Nurgle's blast markers along its path (`src/hives.py`, `tests/test_terminus_est.py`).
   The Rogue Trader Man O' War (2026-12-03): the whole configuration as ship options (chassis,
   defences, dorsal, prow, port / starboard sets with their limits, like weapons combined),
   in the Expedition and Wolf-Pack lists by chassis (`src/man_o_war.py`,
   `fleet_lists.section_of`; `tests/test_man_o_war.py`, the booklet's Examples 1 and 2).
   The Ramilies Star Fort and the Fortress-Monastery (2026-12-03): four quadrant ships and a
   basilica, facing, blast markers, the quadrant crit table, the station catastrophe,
   rotation, massed turrets, boarding and teleports, fleet-list sections; s.36's defence
   blast marker roll (`src/star_forts.py`, `tests/test_star_forts.py`).
6. Smaller gaps, done: s.40 (`src/celestial.py`): Fighting Sunward doubles the range column
   shifts of gunnery fired at a target in the sunward abeam arc (compass parallel to the
   sunward edge; `optional_rules.set_sunward`, read by `combat.get_column_shifts`, so the AI
   counts it); Solar Flares (a 6 on any die at the start of a turn, once per game: a blast
   marker on every ship's sunward side, an unshielded ship takes one hit, crit on 4+, each
   ordnance marker removed on 4+); Radiation Bursts (5+ on any die, one a turn: every ship -D6
   Ld for the turn, given back in the end phase; fleet commanders' re-rolls only for their own
   ship or squadron, `TurnController._radiation_blocks`); the +3 disengage Ld anywhere during a
   burst or the flare's turn. Demiurg vessels are immune. Readings to confirm: a toggle on
   means the battle is where the effect applies; the phenomena table isn't rolled, so
   `GameState.solar_flare_dice` / `radiation_burst_dice` (1 each) stand for the flares and
   bursts it would generate; the re-roll limit is applied to every re-roll during a burst, not
   only command checks; the AI doesn't plan around flares / bursts yet (the sunward shift it
   does count). Also done: undoing a Demiurg move returns the
   blast markers it collected (`TurnController.undo_ship_movement`); a human's ship that
   failed a forced disengage test must move its full speed and end within 2cm of the best
   simple move towards the nearest edge (`disengage.flee_move_errors`, checked by the move
   dialogs and drag moves; disengaging stays its own button).
7. Scenarios and sub-plots, engine and AI (owner request: the AI must play scenario and sub-plot
   games, not just cruiser clash; after items 1-6). The engine has only the old generic modes
   (`scenario.check_scenario_end`: kill the admiral, destroy / protect a ship, capture an
   artefact); none of the booklet's scenarios (`bfgxr/rules/14_scenarios.md`: Cruiser Clash, The
   Bait, Chance Encounter, The Raiders, Blockade Run, Convoy, Rearguard Attack, Navigate the
   Storm, Destroy the Docks, Exterminatus!, Alien Intervention, Surprise Attack, Planetary
   Assault, Escalating Engagement, Fleet Engagement, the campaign set pieces and the newer
   short set: Confrontation, Line Breaker, Ambush, Convoy, Space Assault, Rescue, Warp Storm,
   Planet Strike, Domination) or sub-plots (p.80-82: Legacies of War, Chance Circumstances,
   Secret Ploys; Heroic / Victory / Heroic Defeat / Miserable Defeat results; renown in
   campaigns; plus faction sub-plots: Mechanicus Quest for Knowledge, Inquisition Secret Ploys,
   Rogue Trader Business as Usual). Build: (a) the scenarios' set-up, special rules, game length
   and victory conditions (attack ratings, attacker / defender, low orbit, planets, convoys,
   transport capacity, assault points, High-Risk Convoys); (b) sub-plot generation, their
   effects and objectives, and the battle result; (c) the AI: value each scenario's and
   sub-plot's objectives in expected VP alongside ship VP (e.g. escaping or stopping convoys and
   blockade runners, objective ships, planets and assault points, the Vendetta target, keeping
   the flagship above 75% for Fleet Experience, reinforcements surviving, boarding for battle
   plans, Holding the Field, the turn limit). Ask the owner where the booklet is unclear.
   Owner: the AI must know every scenario's own win conditions, not only VP. Domination is just
   one example (owner); there are many other scenarios, each with its own objectives, game
   length and end triggers, and the AI must handle all of them. E.g. Domination
   (p.125-126): objective markers that can't be moved or attacked; a player controls one with
   at least one ship within 15cm of it (marker centre to the ship's stem) and no enemy ship;
   at the end of each player's own turn they score 1 point per marker controlled; the game ends
   when a fleet is destroyed or disengages or a player reaches 10 points, and the most points
   wins. So the AI values control in its move score (holding, contesting, denying markers),
   races the points against the turn order, and weighs that against ship VP. Likewise each
   scenario's conditions and end triggers (convoys or blockade runners exiting, planets and
   assault points, Exterminatus, rescue / escape objectives) and sub-plot objectives feed the
   same values, normal and expert AI alike (the expert search's leaf score included).
   First slice built (`src/scenarios.py`, pure logic; the old generic modes stay in
   `scenario.py`, both chosen by `GameState.scenario_mode`): the registry (`SCENARIOS`: first
   turn, game end, victory), Confrontation (attacker / defender zones 30cm from the long
   edges, attacker first, VP) and Domination (the six D6 deployment diagrams transcribed edge-
   relative, `_domination_layout`, incl. Domination 3's L-shaped zones (`DeploymentZone.extra`);
   `setup_scenario` rolls the D6 before deployment (`GamePanel._start_game`) into
   `GameState.scenario_state`; `controller` (a ship's stem within 15cm, no enemy; reading:
   hulks, destroyed and disengaged ships hold nothing); `score_end_of_turn` from
   `TurnController.end_phase` (AA scores both players in the round's end phase, reading);
   `check_end` at 10 points; a fleet gone or the turn limit decided by points
   (`winner_at_end`, `scenario.check_game_over`). Deployment zones and the attacker's first
   turn are used by the game (`deployment_panel`, `_begin_turn1`); the board draws the markers,
   their 15cm ring in the controller's colour and the score; setup and in-game settings offer
   both (`tests/test_scenarios_booklet.py`). AI (first form, judgement): `_objective_term` in
   the move score (markers this ship's end position wins us at the end of our turn, plus
   `OBJECTIVE_DENIAL` 0.5 for contesting an enemy-held one, a small pull towards markers within
   two moves; ships still to move at their planned ends), "objective" point goals for the
   three nearest markers, and `_objective_stake` against voluntary disengaging (its share of
   the markers for the turns left); a point = `OBJECTIVE_POINT_WEIGHT` 0.5 x the points on the
   table / 20 VP. `tools/gui_checks/gui_spectator_domination.py igougo|aa [layout]` plays an
   AI-vs-AI Domination game to game over. Second slice built: Ambush (XR p.119: defender
   more than 30cm from every edge, every defending ship / squadron facing one way and 20cm
   from the others, `placement_errors` via `DeploymentState(extra_check=)`; attacker within
   30cm of any edge; the defender starts unloaded (`setup_scenario`); no special orders, Brace
   or disengaging for the defender until the end of its first turn, `orders_forbidden` /
   `disengage_forbidden` in `TurnController.issue_special_order` / `can_issue_special_order`,
   `movement.attempt_brace`, `combat.offer_brace`, `CombatPanel._brace_before_attack`,
   `ai_should_brace` and `disengage._ftl_blocked`; reading: the attacker's first turn counts
   too, the defender is caught unawares), Rescue (p.122: defender's short edge = the left one;
   the flagship, or the dearest capital ship when none is marked (reading), placed by the
   scenario at the centre facing that edge, `fixed_placements`; no orders in the defender's
   first turn; it may only disengage off that edge (reading: no Leadership-test disengage),
   off any other edge it is destroyed, `off_table_destroyed` in `movement.execute_movement`;
   the attacker +100% of its cost if destroyed, `vp_bonus` in `calculate_victory_points`),
   Warp Storm (p.123: 30cm corner squares, attacker bottom-left / top-right; `division_errors`
   warns at the end of deployment when the divisions differ by more than one capital ship or
   escort squadron (reading); at game end each disengaged ship or squadron tests Ld once, a
   failure is destroyed, `end_of_game` from `GamePanel._declare_game_over`). AI: the Rescue
   flagship's kill bonus in `damage_vp` and `disengage_gain` (`kill_bonus_vp`), the flagship
   heading for its edge when leaving is worth it (`_rescue_escape`), Warp Storm's warp loss in
   `disengage_gain` (`warp_loss_chance`). `tools/gui_checks/gui_spectator_scenario.py
   igougo|aa ambush|rescue|warp_storm|confrontation|line_breaker|space_assault`. Third
   slice built: immobile defences (Support Assets p.61-62: the five "Immobile" high orbit
   defences, the dormant Blackstone Fortress and the Tau Security Orbital / Orbital City are
   playable, `immobile` rule from `booklet_ships.convert_row`, speed 0; they never move
   (`TurnController.get_unmoved_ships`, the AI marks them moved), take no All Ahead Full / Burn
   Retros / Come to New Heading, never disengage (reading), all-round torpedo launchers aim
   any way (`ordnance.launch_torpedoes`); Ld 7 as fleet support; the Space Station Critical
   Hits table for high orbit defences with 3+ starting hits, `tables.SPACE_STATION_CRITICAL_HITS`
   with `space_station_crits`: lances / main armament / ordnance bays out
   (`weapon_disabled_by_crit`, cascading when there is nothing to hit), reactors halving
   shields and turrets (`Ship.effective_shields / effective_turrets`), fire, shields collapse,
   hull breach, bulkhead collapse; Orbit Lost has no effect yet, no planet to fall to).
   Line Breaker (p.118: defender's long edge the bottom one, its fleet within 60cm, its
   platforms more than 30cm from every edge, 15cm apart and outside phenomena; attacker within
   15cm of the top; `force_errors` warns unless the defender has one platform per 200pts or
   portion; ends when every platform is destroyed and an attacking capital ship has moved off
   the bottom edge (`record_exit` / `line_breaker_won`), otherwise the defender wins) and Space
   Assault (p.121: the station placed 30cm from the defender's edge, centred; +250 VP to the
   attacker if destroyed, else to the defender). AI: platforms' kill bonus (the defender's
   points / platforms, judgement) and the station's 500 (the 250 swing both ways);
   `_breakthrough` pulls attacking capital ships to the bottom edge once the platforms are
   gone (`BREAKTHROUGH_WEIGHT` 0.5, judgement) and `_objective_stake` keeps them from
   disengaging. Fourth slice built: convoy ships' transport capacity (`booklet_ships.
   transport_capacity` from the notes of convoy ships only: `transport:<n>`, and
   `transport_build_only` for escort carriers / Q-ships; the Fast Clipper (unarmed) and the
   free Conventional Transport are playable; `scenarios.transport` halves it for crippled
   ships larger than escorts) and the matched-play Convoy (`convoy_matched`, p.120: defender
   and convoy within 30cm of the bottom edge, attacker 15-45cm from the top, defender first;
   `force_errors` wants exactly one capacity per 100pts or portion of the defender's other
   ships (reading: convoy ships' own points excluded) and one ship whose capacity counts in
   play; the game ends when no capacity is left on the table; convoy ships are scored by
   `vp_bonus`, not the normal VP (`scores_normally`): off the top edge +100 to the defender,
   leaving any other way their cost + 50 to the attacker, destroyed their cost, crippled 25%
   (reading: one by one, not as squadrons)). AI: `_convoy_run` (convoy ships head for the top
   edge, 100 + `CONVOY_RUN_WEIGHT` 0.5 x their points, judgement), they never take disengage
   tests (`_objective_stake`), and the attacker's kill bonus of 100 a convoy ship. Fifth
   slice built: Planet Strike (p.124: `setup_scenario` places a large planet (radius 8)
   centred between the long edges with its far side 45cm from the defender's short edge (the
   right one) and removes other planets (reading); attacker within 30cm of the left edge,
   defender within 45cm of the right one, its defences in the gravity well; `force_errors`
   wants the attacker to carry at least one transport capacity per 100pts or portion of its
   warships (reading: "at least"); at the end of the attacker's turn each attacking ship that
   moved no distance (reading: turning on the spot allowed) and touches the planet scores its
   remaining hits + transport capacity (`score_end_of_turn`, `in_planet_contact`); at game
   end the attacker holding the field wins, else the D6 table (`strike_need`, rolled in
   `end_of_game`, `winner_at_end`)). AI: Burn Retros to hold over the planet when the
   bombardment (`_bombard_hold_value`, a point = `BOMBARD_WEIGHT` 0.5 x the points on the
   table / 25, judgement) beats half its guns, then no move; `_bombard_approach` closes on the
   planet; the defender's ships count keeping the field in `_objective_stake`. General AI fixes
   found by these games: a move ending off the table is now priced as the sure disengage it is
   (`_off_table_score`: `disengage_gain` at a certain pass less the scenario stake, or the
   scenario's own exit value; Rescue's flagship off the wrong edge is destroyed), and an end
   position from which every minimum move next turn leaves the table pays that at
   `PHASE_DISCOUNT` (`_edge_trap_penalty`); before, ships could wander off the edge.
   `TurnController._clear_previous_orders` now resets the per-turn movement tracking
   (alternate activation had nothing resetting it). Scenario points in the margin (To do 2's
   last item): `scenarios.scenario_margin_vp` (Domination points and Planet Strike
   bombardment as VP: `domination_point_vp`, `bombard_point_vp`, the weights now shared in
   `scenarios`) is added to `ai_hazards.game_risk`'s margin (so the certainty equivalents,
   re-roll bars and disengaging play for the scenario's win), and the expert search's leaf
   (`lookahead_ai._scenario_margin`, `SimState.scenario` from `scenarios.sim_scenario`): points
   banked plus, at `LATER_TURN_WEIGHT`, the markers each side holds where its ships stand / the
   attacker's hits touching the planet. Attack ratings (p.78): `scenarios.attack_rating`
   (the main faction's by points; Grey Knights banisher 3, 2 when more than half isn't Grey
   Knights; Rogue Trader / Inquisition detachments change nothing; sign-off answer 44: Rogue
   Traders alone 3, Dark Eldar 4, Tyranids 2 (3 with Pheromone Rage, not built), Corsair /
   Craftworld Eldar 4 / 3 and Necron Harvest / Dynasty 4 / 3 by `LIST_ATTACK_RATINGS`
   (ships don't carry their list yet, so Eldar 3 and Necrons 4)) and `roll_attack_ratings`
   (best die, then the next; out of dice loses; full tie re-rolled), chosen in setup as
   "Attack ratings (roll)" (`GameState.attacker_by_rating`, rolled in
   `GamePanel._start_game`). Sub-plots, first slice (7 b, `src/subplots.py`): with the
   setup option "Sub-plots" (`GameState.rule_subplots`) each player, the attacker first,
   rolls one before deployment (`GamePanel._roll_subplots`; D6 table, D6 entry; nominations
   asked of a human with "Auto (best)", the AI nominates the dearest ship), kept in
   `GameState.subplots`. Effects built: Gunnery Practice / Extended Duty command check
   modifiers (`command_check_modifier` in `movement.do_command_check`), Extended Duty's D3
   damage, Meteor Storm's crits, Fresh Captain's -1 Ld, Surprise Attack (the enemy's
   `orders_forbidden` for D3 game turns, reading: both players' turns), Secret Intelligence's
   extra re-roll, Experimental Ship's improvement / side effect (contradictions re-rolled),
   Navigational Hazards' clouds / asteroid field (reading: placed at random away from the long
   edges), Hit and Run's 2D6 turns, Enemy Plans' search roll on boarding a capital ship
   (`record_boarding` in `boarding.resolve_boarding`) and Secret Intelligence's raid
   (`record_raid` in `hit_and_run.resolve_raids`). Objectives judged at the end
   (`objective_met`; readings: Extended Duty / No Quarter count a crippled ship's whole
   points, a draw isn't a won main mission) and the battle result with renown in the game-over
   dialog (`battle_result`: Heroic Victory / Victory / Heroic Defeat / Miserable Defeat). Built
   later: Blood Bond (+1 Ld, max 10, for the player's next turn after one of its capital
   ships is crippled or destroyed, reading: checked at the start of its turn,
   `subplots.turn_start`), Fleet Experience (within 30cm of the commander's ship a ship may
   use the commander's Ld, the better of the two, reading) through `subplots.leadership` in
   command checks, disengage tests and asteroid / warp rift tests; Signaling Problems
   (`reroll_blocked` in `TurnController.get_fleet_rerolls` / `use_fleet_reroll`: commander
   re-rolls only for a ship whose squadron has a ship within 30cm of the commander's ship,
   reading: single ships likewise); Unexpected Help (`_unexpected_help`: D3 x 50pts, judgement
   pick also for a human: the dearest capital ship of the fleet's main faction within it,
   else the escorts worth most; its Ld rolled on its table; the objective judged, the AI
   protects them). Fresh Captain's objective is judged too: `combat.apply_damage` now
   credits the attacking ship (or the ship that launched the ordnance) with each enemy ship it
   newly cripples or destroys (`GameState.kill_credit`), and the chosen ship must reach its own
   points (reading: each ship once, at its full points). Faction sub-plots built
   (`subplots.faction_subplot`, rolled after the main one in `GamePanel._roll_subplots` and
   kept in its own slot, `gs.subplots["<p>:faction"]`; `all_for` / `has` read every sub-plot
   of a player; the battle result needs every one met, reading, and sums the renown): an
   Adeptus Mechanicus fleet (reading: main faction, ships don't carry their list) the Quest
   for Knowledge (Extended Duty counting ships, Xenos Logic Engine as Meteor Storm, Sacred
   Vessel as Desperate Mission, The Prize as Vendetta, all on Mechanicus ships; its own
   Experimental Ship tables, `_mech_experiment`: +15cm range, +1 shield, turret re-rolls
   (`ordnance.turret_dice`), 90-degree turns, an Ld aura vs enemies on orders
   (`mech_ld_aura` in `do_command_check`), dorsal / prow lances bypassing shields on a 6;
   firepower halved, -2 hits, -2 turrets, +5cm turning distance, -5cm speed, those lances
   hitting only on a 6; lance results re-rolled without such lances; Mimic Drive is the
   unbuilt Decoy); a fleet with Rogue Trader convoy ships the Business as Usual table, unless
   the scenario scores its convoy ships (`rt_convoy`: sloops, caravels, carracks): Trooping
   the Colour (their VP doubled, `vp_bonus`; the objective), Punitive Strike (enemy direct
   fire must target the nearest of them unless it passes target priority,
   `punitive_target` in the AI's `_enforce_target_priority` and the Fire dialog), Colony
   Settlement (scored only by `vp_bonus`: boarded or raided to death the enemy gets their
   cost, otherwise whoever destroyed it loses it, from the kill credit), Reclamation Crusade
   (their guns to 30cm; kills from the kill credit), Expeditionary Group (`record_survey`
   from `movement.execute_movement`: features touched along the move, +50 VP each), Treasure
   Haul (a hidden holder; a boarding or raid on it passes the treasure to the attacker's
   nearest ship, with launch bays if any, reading; 1000 VP to whoever controls it, a hulk's
   to the player holding the field); an Ordo Malleus fleet with an Inquisitor Lord a Secret
   Ploys sub-plot. AI: kill bonuses (Trooping +points, Colony -2 x points, a revealed
   treasure, Unexpected Help); not yet: moving to survey features, the treasure's play. Not
   built (flagged `unbuilt` when rolled): the Decoy / Mimic Drive (hidden identity), the
   Inquisition's swap of a sub-plot for Vendetta / Desperate Mission against Chaos, one
   Secret Ploys per Ordo with Inquisitors (the Inquisitors aren't built). AI, first form: `subplots.kill_bonus_vp` (a
   Vendetta target, our Desperate Mission / Experimental Ship, a Fleet Experience flagship:
   `SUBPLOT_WEIGHT` 0.1 x the points on the table, judgement) through
   `scenarios.kill_bonus_vp` into `damage_vp` and `disengage_gain`
   (`tests/test_subplots.py`; `gui_spectator_scenario.py igougo confrontation subplots`).
   Introductory scenarios built: Cruiser Clash (p.84: Fleet A / B zones 90cm wide centred on
   the long edges, a D6 for which (reading: player 1 rolls), every ship facing the opposite
   edge (`placement_errors`), first turn by the usual roll-off, eight turns each
   (`game_turn_limit` sets `GameState.turn_limit` for any scenario with `game_turns`: player
   turns in IGOUGO, rounds in AA), won on damage points (`damage_points`: a point per damage,
   +1 crippled or +3 destroyed), not VP) and Chance Encounter (p.88: the attacker's flagship
   placed 10cm in from the centre of its long edge facing the defender (`chance_flagship`,
   reading: its dearest ship without a commander marked), the attacker's zone 60cm wide, six
   turns, the defender chooses to go first or second (`first_turn_chooser`, AI by
   `ai_moves_first`); the defender wins when the flagship is crippled (destroyed: heroic, shown
   in the game-over dialog), the attacker when the uncrippled flagship and another capital ship
   left off the defender's edge (`chance_result`; reading: otherwise a draw); AI:
   `cripple_bonus_vp` (half the points on the table, judgement) in `damage_vp` and
   `_breakthrough` for the attacker's capital ships). Raids built: The Raiders (p.91:
   defender more than 30cm from every edge, every ship facing the same table edge and 20cm
   from the other ships / squadrons; the attacker "moves on from any edge" (reading: it
   deploys within 3cm of any edge, facing onto the table); attacker first; the defender at -1
   Ld for the first D6 game turns, given back by `scenarios.turn_start` from
   `TurnController.begin_phase` / `AATurn._start_round`; eight turns; VP) and Blockade Run
   (p.92: a D6 per blockading ship or squadron for its third of the table, more than 60cm from
   the attacker's edge; attacker within 15cm of the bottom edge; roll-off for the first turn;
   six turns; the attacker's ships off the blockader's (top) edge score their points, a
   quarter if crippled, on top of the normal VP; AI `_exit_value` / `_convoy_run` pull its
   ships to that edge and `_objective_stake` keeps them from disengaging by a test). The AI's
   off-table moves now count a scenario exit only off that scenario's own edge.
   Reinforcements built (`scenarios`: reserve ships have status `reserve` and
   `is_disengaged`, so everything ignores them until they arrive; `ships_alive` counts them,
   VP never scores them (reading: reinforcements that never arrive score nothing), deployment
   skips them; `turn_start` offers each reserve unit at the start of its player's turn (both
   players each AA round) through `GameState.reserve_hook` (GamePanel: the AI brings them on
   at once, judgement; a human gets "Enter now / Wait"); `place_arrival` puts them at the
   scenario's `entry_edge`, facing in, and they move normally that turn). Built on it: The
   Bait (p.86: the pursued ship or squadron, reading: the defender's dearest unit within 250pts
   unless chosen, at the centre facing the right short edge; the rest of the defender's fleet
   in reserve entering from that edge; pursuers more than 60cm behind it; defender first; VP)
   and Rearguard Attack (p.97: reading: the defender's cheapest units until 25% of its points
   are reinforcements, entering from the sunward edge, the left one as drawn; the defender
   more than 30cm from the long edges and 60cm from the sunward edge, facing it, 10cm apart;
   the attacker on from any edge as The Raiders; -1 Ld for D6 turns; eight turns; VP). Not
   yet: entering along the long edges after turn 1 (up to 30cm a turn), choosing the
   reinforcements / the pursued unit in the set-up dialogs, Navigate the Storm (ships lost in
   rifts), the narrative Convoy (contact markers, deadfall torpedoes), Destroy the Docks
   (orbital mines, random arrival rolls). Battles built: Alien Intervention (p.103: the
   defender's ships of a faction other than its main one are the alien allies, in reserve,
   arriving as one fleet from a long edge (reading: the top) on a D6 from the defender's 2nd
   game turn, 4+ / 3+ / 2+ / 2+ / automatic on turns 2-6; a planet near the centre (reading:
   medium); defender within 30cm of the centre line, facing one way and 10cm apart; attacker
   within 20cm of either short edge; first turn by the attacker's 2D6 against the defender's
   D6, `roll_for_choice`; eight turns; VP; not yet: the drifting hulk near the centre) and
   Surprise Attack (p.104: a planet at the centre sized by the defender's points; D3 units on
   full alert (reading: its dearest unless chosen) more than 30cm from the edges, the rest on
   standby within 15cm of the planet and abeam of it; standby ships don't move, shoot, launch
   or teleport (`on_standby`: `TurnController.get_unmoved_ships / get_unfired_ships`, the AI's
   movement / shooting / ordnance loops, `launch_attack_craft`, the human launch dialogs,
   `check_teleport_eligibility`) but may brace; at the start of each defender turn each
   standby unit tests Ld (a squadron once on its best Ld, reading) to go on full alert, then
   no special orders that turn; the attacker comes on from one edge; VP). Scenario rolls for
   an AI player at turn start are automatic (`_dice_for`; in "mixed" dice mode the human was
   asked to roll for the AI). Fixed on the way: a zero-length line of sight against a planet
   divided by zero (`los._line_intersects_circle`), which crashed an AI ordnance phase. Not
   yet: Exterminatus! and Planetary Assault (the low orbit table), Escalating Engagement
   (contact markers), the defenders' extra planetary defence points. Fleet Engagement built
   (p.108-109: each player's secret formation (a human from a dialog, the AI at random,
   judgement: they beat each other in a circle) through the table to a set-up and roles
   (`resolve_formations`; two results: a D6 + `formation_bonus` (fastest ship, best commander,
   most escorts, +1 each; reading: ties give no bonus, tied rolls are re-rolled), the winner
   choosing from its own formation's results; set-up B has no attacker: the chooser's fleet
   deploys below, reading); set-ups A-D transcribed edge-relative (`_fe_rects`, divisions with
   their approach arrows); every ship faces its division's arrow (`placement_errors`,
   `fe_division_at`, `auto_heading` also used by the deployment panel's auto-place) and every
   division needs a unit (`fe_division_errors`, warned at the end of deployment); roll-off for
   the first turn; VP; not yet: the alternating deployment by a roll).
   Escalating Engagement built (p.107, `src/escalating.py`): up to five divisions per player
   (`auto_divisions`, judgement: dearest units first, each to the division with fewest
   points; `scenario_state["divisions"]` keeps a chosen split), a random starting division
   each (D6, re-rolled above the count), a roll-off for who places its starting marker first
   (the winner second, judgement), markers 30cm from the edges and 60cm apart (placed
   automatically on the player's half, a D6 along it, reading), the starting division within
   10cm of its marker (`placement_errors`, zone = the rect round it); the rest in reserve. In
   each player's end phase (`end_of_turn`, from `TurnController.end_phase`) a random waiting
   division's marker goes on a D6 edge (1 left, 2-3 top, 4-5 bottom, 6 right): not within
   60cm of enemy ships, within 30cm of our ships near that edge, nearest our ships
   (judgement); none legal: it waits (reading). At the start of the player's turn
   (`turn_start`) each edge marker rolls 5+ / 4+ / 3+ by the slowest speed, +2 with friends
   within 30cm (always tried, judgement): arrived divisions are placed touching the edge within
   10cm of the marker, facing in, and move normally; otherwise the marker slides along the
   edge up to the slowest speed towards our ships (judgement). The board draws the markers.
   Not yet: a human choosing the divisions, the markers' positions and slides (dialogs); the
   AI valuing where its markers go.
   Navigate the Storm built (p.98, `src/navigate_storm.py`): no other phenomena, 8 warp rifts
   each placed alternately from the attacker (D3x5cm wide by D3x10cm long, s.39, sign-off
   answer 17, long side along the table, 10cm apart edge to edge; placed
   automatically, judgement: the attacker on the convoy's way from the defender's zone to the
   exit point, the defender away from it, never in a zone or the exit point); zones from the
   diagram (defender the bottom-left quarter 20cm in from the left edge, attacker the
   top-right quarter 10cm down and short of the exit point, the exit point the right edge's
   20cm strip beside it, `zones`); the attacker chooses who goes first (`first_turn
   "attacker_choice"`); `force_errors` wants 10 transport capacity. A failed rift test
   (`terrain_effects.resolve_warp_rift_navigation` -> `lose_ship`): a defending ship counts
   as destroyed (reading: its capacity and VP to the attacker); an attacking ship is
   `lost_in_warp` and in the attacker's end phase (`end_phase`) picks a capital ship on the
   table (judgement, also for a human: the one nearest the convoy) and on a 2+ is placed 15cm
   from it towards the convoy (reading: within 20cm), `materialising` and out of play until
   the attacker's next movement phase (`turn_start`), where it moves ignoring terrain and
   blast markers; at the end of that phase (`end_of_movement`, from `TurnController.end_phase`)
   it returns to normal unless in base contact with an enemy (then out of play again,
   the end of the next one) and tests Ld: a failure halves its armament (`half_armament`:
   batteries, lances and ordnance, sign-off answer 14) until the end phase. AA (owner, sign-off 16): materialising ships come into play at
   the start of the round's movement phase and return at its end. Exit point: off the right edge with the centre between its ends
   (`via_exit_point`, recorded by `record_exit`); evacuated ships score nothing for the
   attacker (`scores_normally`). Game end: no transport capacity in play (reading for "until
   victory conditions are met") or a fleet gone. Victory (`winner`): attacker 8 capacity
   destroyed and 50% of the defender's points in VP; defender 5 capacity and 25% of its
   points (uncrippled) via the exit point; one met wins, else the most capacity destroyed /
   evacuated, the attacker on a tie. AI: convoy ships (capacity x `CAPACITY_WEIGHT` 0.05 x the
   points on the table + their points) and uncrippled warships while the 25% is short
   (`WARSHIP_EXIT_WEIGHT` 0.25 x points) run for the exit point (`_exit_value`, `_convoy_run`,
   exit-point move goals); the attacker's kill bonus is the capacity value; a warp rift's loss
   costs a ship's value plus its kill bonus (`ai_hazards.lost_ship_vp`; an attacking ship
   0.1 x its value, it comes back). Not yet: players placing the rifts and choosing the
   return anchor / spot in dialogs, secret deployment, the 13th Black Crusade daemonship
   variant.
   Fixed on the way (general): AI moves never took asteroid field / warp rift navigation
   tests or dust cloud contact (the flags were set and left);
   `terrain_effects.resolve_post_move_terrain` now resolves them for the AI and the human
   move dialogs alike.
   Destroy the Docks built (p.99, `src/destroy_docks.py`): no other phenomena, a large planet
   at the centre, one asteroid field each outside the 30cm gravity well (judgement: the
   attacker's across the reinforcement approach above the planet, the defender's between the
   left force and the planet); the defender's free assets added at set-up (2 Space Stations,
   an Orbital Dock, a Defence Monitor, 2 System Escorts, 4 inner and 4 outer satellites,
   judgement mix: 2 weapons platforms, a laser, a torpedo launcher each; reading: they score
   their normal VP) and its fleet held in reserve; the free fleet commander re-roll on its
   flagship (reading); the attacker split into two forces as equal as possible (dearest first
   to the smaller), each within 10cm of its short edge; dock / stations / inner platforms /
   escorts / monitor in the gravity well, outer platforms anywhere (`placement_errors`,
   `auto_positions` on rings round the planet); 8 orbital mines laid as mine markers on a
   20cm ring at the start of turn 1 (`lay_orbital_mines`, active at once), 5 VP to the
   attacker each when removed (`mines_removed`, Support Assets); first turn by 2D6 v D6; the
   reinforcements roll a D6 each at the start of the defender's turn (5+ / 4+ / 3+ by the
   slowest speed, +1 per two failed turns, `arrivals`), entering from the top edge; 8 turns;
   the attacker wins by destroying both stations, the dock, every inner platform and 25% of
   the reinforcements' points (`attacker_won`; reading: destroyed ships only), else the
   defender; `force_errors` warns about defending battleships. AI: those targets carry a kill
   bonus (`target_bonus_vp`, `TARGET_WEIGHT` 0.5 x the points on the table shared out,
   judgement). Not yet: players choosing the satellites and the inner / outer split and
   placing the asteroid fields, the alternating set-up order, orbital mines as a general
   support asset (only this scenario lays them), the 13th Black Crusade framing.
   The narrative Convoy built (p.94-95, `src/convoy_narrative.py`, mode `convoy_narrative`):
   the attacker's built fleet is replaced by the random force (reading; its main faction kept):
   2 + one per 2 transport capacity D6s, 1-3 that many clusters (judgement: alternately
   deadfall torpedoes and attack craft), 4 / 5 an escort squadron up to 100 / 150pts, 6 a
   capital ship up to 200pts (judgement picks: the escort class giving the most points within
   the limit, the dearest capital ship; unique, immobile and convoy ships excluded), held off
   the table; one contact marker each, 30cm apart and from every edge (judgement: a 30cm grid
   from the centre out, doubled up when full); the defender's entry edge by a D6 (reading:
   1-3 left, 4-6 right), the entry point midway between the long edges; the defender goes
   first and moves on from it (all its ships wait off the table and arrive at the start of
   its turn; up to half its ships by count may wait for its second turn, `wants_arrival`;
   the AI never holds back). A marker activates when a defending ship comes within 30cm
   (sign-off answer 6: along its actual path, turns included, `record_path` from
   `movement.execute_movement`, `check_activation`), deployed after the defender's movement phase (`end_of_defender_
   movement`): deadfall torpedoes a strength D6+2 speed-30 salvo, attack craft D3+1
   squadrons (judgement: half fighters, the rest bombers, one close wave at the nearest
   defender), ships on the marker facing the nearest defender. The attacker activates one
   marker at the start of its turn, two if a defending ship is on special orders
   (`attacker_turn_start`, judgement: always, nearest the convoy). Game end: no convoy ships
   left (on the table or to come), or the attacker spent (no ships, markers or ordnance): the
   defender wins if any capacity escaped or is left. Result by capacity off the far short
   edge (rounded down): 0 attackers win, 1 attackers marginal, 2 convoy marginal, 3+ convoy
   win (`result_text`). AI: convoy ships run for the far edge (capacity x `CAPACITY_WEIGHT`
   0.1 x the points on the table, at least 300, judgement), the attacker's kill bonus is the
   same. Not yet: players choosing the clusters' mix, marker spots and deployments
   (dialogs), the escort squadron's formation choice, hiding markers' contents from a human
   defender (they're drawn as "?" but the log names them), the Gauntlet variant.
   Low orbit built (s.39, `src/low_orbit.py`; sign-off answer 1): the low orbit table is a
   separate area of the engine's coordinates (x 0-120, y 10000-10060, judgement: 120 x 60cm;
   far from the main table so nothing reaches across), its top edge the planet edge; the
   board draws it as a strip above the main table (`BoardView.cm_to_screen` maps it, clicks
   map back). A ship in the planet's gravity well at the start of its turn may enter
   (`can_enter` / `enter`: a human is asked, `GameState.low_orbit_hook`; the AI by
   `planet_scenarios.wants_low_orbit`), placed touching the edge furthest from the planet
   (Remastered p.116, owner ruling) facing as its player chooses, the AI along the planet edge
   (left or right by its heading; facing the planet a 45-degree ship couldn't climb away
   before falling), at an x for its
   side of the planet (judgement). In low orbit (`in_low_orbit` rule): no minimum move, no
   turning distance (`movement.get_effective_speed` / `validate_movement`), gunnery one
   column right (`combat.get_column_shifts`), lances and nova cannon fire only on a 4+
   (`resolve_lances`, `resolve_nova_cannon`), no torpedoes or mines (barrage bombs allowed;
   `ordnance.launch_torpedoes` / `lay_mines`, the launch dialogs); ordnance can't leave
   (`marker_off_bounds`). At the start of each player's turn ships within 45cm of the
   planet edge fall 5 / 8 / 10cm by planet size (`falling`), off it destroyed; off the planet
   edge voluntarily escorts and transports land (disengaging), capital ships stop at the
   edge (reading); off any other edge a ship returns to high orbit touching the planet
   template (on the side its x stands for, facing out, reading), never in the turn it
   entered (it stops at the edge, reading) (`handle_move_end` from
   `movement.execute_movement`; off-table checks by `bounds_for` / `off_bounds`).
   Exterminatus! and Planetary Assault built (p.101-102, p.105-106,
   `src/planet_scenarios.py`): the planet by D6 (1 small, 2-5 medium, 6 large; radii 3 / 5 / 8
   as elsewhere) with its near edge 150cm from the attacker's (right) short edge, centred
   (reading of the drawing); other planets removed; attacker within 15cm of the right edge;
   roll-off for the first turn. Exterminatus!: one Exterminator per 1000pts or portion
   (judgement: the ships with most hits; the Planet Killer or an Activated Blackstone counts
   alone), prow weapons removed (`_is_prow`) except Space Marine battle barges (virus bombs)
   and Inquisitorial Cruisers with torpedoes, which need 3+; one patrol per 500pts or portion
   (judgement: the cheapest units) in reserve, arriving on 5+ / 4+ / 3+ by speed from a D6
   edge (1 left, 2-3 top, 4-5 bottom, 6 right, `patrol_arrivals`); the defender more than
   30cm from the edges; each Exterminator in low orbit within 45cm of the planet edge rolls
   at the start of each attacker's turn (reading: "each turn" as the attacker's) to destroy
   the planet (`exterminatus_rolls`); defenders may treat Exterminators as the closest enemy
   (`priority_free`, AI and Fire dialog); ends on the planet destroyed (attacker wins), every
   Exterminator destroyed (defender wins) or a fleet gone (holding the field). Planetary
   Assault: the defender's dearest half on alert in the gravity well, the rest on patrol 30cm
   from the edges (judgement; the attacker placing patrols on 1-3 isn't built); 2 transport
   capacity per 500pts or portion (`force_errors`); at the start of the attacker's shooting
   phase each capital ship / convoy ship within 30cm of the planet edge may assault
   (`shooting_start`, a human via `GameState.assault_hook`, the AI always): 2 x its capacity
   (capital ships at least 1/2) in assault points, no shooting / launching / teleporting that
   turn (`has_fired`); escort convoy ships landing score that turn (`record_landing`); ends at
   10 points or a fleet gone; result: points + 1 per full 500 VP of the attacker - 1 per 500
   (or portion) of the defender, + a final score for each uncrippled attacking capital /
   convoy ship on the table when it holds the field (reading: wherever it is), 0-1 / 2-5 /
   6-9 / 10+ (`assault_total`, `assault_result`). AI: `_planet_term` (high orbit: close on the
   gravity well with a planet objective; low orbit: end within 45 / 30cm of the planet edge,
   never where the two falls before its next move, or the round after even climbing its best,
   take it off the edge), `_low_orbit_exit_score`, Exterminators' and assault ships' kill
   bonuses (`planet_scenarios.kill_bonus_vp`), defenders' stake against disengaging. Not yet:
   barrage bombs' assault points, the defenders' extra planetary defence points, the
   biosphere choice, high orbit's free turns towards the planet, the low orbit defences,
   the attacker placing patrols.
   Campaign set pieces built (`src/campaign_scenarios.py`, modes `pelucidar` / `macharia`):
   The Defence of Pelucidar (p.111: the Orks are the attacker (the player whose main faction
   is Orks, else the chosen attacker) and their built fleet is removed (reading); Pelucidar a
   medium planet at the table centre (judgement); the Imperial fleet more than 30cm from the
   edges, 20cm apart, all facing one edge (The Raiders' check); the Orks go first; at the
   start of each Ork turn D6 + the game turn on the table (`pelucidar_arrivals`): a wave of 4
   Fighta-Bommerz squadrons, 1-3 squadrons of D6 Ravagers, 1-2 Kill Kroozers or a Hammer
   (judgement picks for "any combination"; the Rok and Space Hulk aren't playable, so 15+
   falls to 13-14 as the rule says for missing models), Ld rolled on the Orks table, from a
   D6 edge (reading: 1 left, 2-3 top, 4-5 bottom, 6 right); the game ends only when the
   Imperial fleet is gone (no Ork fleet-gone check, `scenario.check_game_over`); nobody holds
   the field (`victory_points`); the Imperials win with 2000+ VP more (`pelucidar_winner`);
   `force_errors` warns about escorts, light and grand cruisers). Macharia's End (p.112:
   Chaos the attacker; Macharia a medium planet touching the centre of the Imperial (left)
   short edge; the Planet Killer added at no cost if missing (Ld rolled), held off the table
   and moving on from the right edge at the start of the first Chaos turn; the Imperial
   vanguard (judgement: its cheapest units up to 500pts) within 5cm of the centreline, the
   rest within 20cm of the left edge, Chaos within 10cm of the right; Imperial first. No
   Retreat: off the table it is destroyed, no disengage test (reading). Overcharge
   (`macharia_turn_start`: a human via `GameState.overcharge_hook`, the AI by
   `wants_overcharge`, judgement: Macharia's centre within the hole's reach of its line
   ahead and three minimum moves leaving it within 60cm): a counter each Chaos turn; while
   charging +2 shields, no turns (`get_max_turns`), no special orders (`order_forbidden`), no
   lances (`weapon_blocked` via `combat.weapon_disabled_by_crit`; reading: nor the gun fired
   normally); at 3 it fires at the start of the Chaos shooting phase (`shooting_start`,
   reading of "must fire during the Shooting Phase"): the template from the stem 60cm ahead,
   every ship under it destroyed, the hole touching Macharia wins for Chaos
   (`fire_overcharged`). A miss: `pk_recharging` (no firing or launching, only Reload
   Ordnance) until two Reload Ordnance pass on consecutive Chaos turns (`record_reload` from
   `TurnController.apply_passed_order`). The Imperials win by crippling or destroying it
   (`macharia_check_end`); neither by the end (only with a turn limit set): a draw (reading).
   AI: the Planet Killer's crippling is worth half the points on the table
   (`cripple_bonus_vp`); `_macharia_approach` (`MACHARIA_WEIGHT` 0.5 x the points on the
   table, judgement) takes it towards a spot 30cm off Macharia aimed at it, never past it;
   Imperial ships' stake against disengaging; Reload Ordnance valued while recharging).
   A human is asked with "Auto (best)" (`GamePanel._overcharge_hook`). Not yet: the Planet
   Killer's forced disengage tests, Chaos ships
   screening it or keeping out of the shot's path (AI-vs-AI the shot killed a Slaughter on
   its way; the rule destroys any ship under it), the Imperial AI ending the game by disengaging once 2000 VP ahead.
   Craftworld Assault built (p.113-115, `src/craftworld.py`, mode `craftworld_assault`): it
   plays as Planetary Assault (`planet_scenarios.mode` treats it so: assault points, low
   orbit, the game end and the result) with the craftworld as the planet: Iyanden by default
   (25cm across, gravity well 20cm, `Phenomenon` rule `well:20`; `scenario_state["roll_size"]`
   rolls the D6 size table, judgement: the middle of each diameter range), placed as
   Planetary Assault's planet; the Eldar defend (the player whose main faction is Eldar). Set-
   up: on alert (judgement: the dearest units until half the points) in the gravity well
   (reading: not yet on the low orbit table), the rest on patrol, a D6 each, 1-3 placed by the
   attacker (judgement: 30cm from its edge), Shadowhunter squadrons always on patrol placed
   by the defender; special reserves (`gate_reserve` rule or `scenario_state["gate_reserves"]`;
   not yet bought at 50% in the fleet builder) wait for the Gates. First turn: D6 + attack
   rating each, the higher chooses (`roll_for_choice` "rating_choice", reading: ties re-
   rolled). The Fortresses: each assault point that would be scored is negated on a 4+ (5+
   at 2-3 damage, 6+ at 4-5, none at 6; reading: a part point rolls as one;
   `filter_assault_points` in `declare_assault`), and in the Eldar shooting phase each of
   them (one at 5 damage, none at 6) makes an FP1 pulsar lance attack (4+, a hit gives a
   follow-up, at most three) at every enemy capital ship and escort squadron (reading: its
   member nearest the planet edge) in low orbit within 45cm of the planet edge (Brace
   offered). The Spear of Light: a nova cannon fired automatically at the start of the
   Eldar shooting phase (judgement, also for a human, first form: the enemy off the low orbit
   table at 30-150cm from the craftworld's edge worth most, none with an Eldar ship within
   12cm); damaged once it needs Reload Ordnance at Ld 8 after each shot (reading: tried at
   the start of each Eldar turn, outside the fleet's command checks), twice destroyed. Each
   player's end phase rolls a D6 per assault point for each, any 6 one damage
   (`craftworld.end_phase`). The Forges: an Eldar capital ship (MMS) in low orbit moving off
   the planet edge docks (`low_orbit.handle_move_end` -> `dock`): it stays touching the edge,
   reloads, can't move / shoot / launch / board / teleport (`scenarios.on_standby` ->
   `held_back`), doesn't fall, and its damage control gets +4D6 ignoring blast markers, or
   with nothing repairable a hit back per 6 (`end_phase._forge`, `forge_hit_recovery`); it
   undocks at the end of the next Eldar turn and doesn't fall before its next move (reading:
   otherwise docking would always end in a crash). The Gates: from the second Eldar turn a D6,
   on 5+ D3 reserve units (judgement: dearest first) arrive touching the craftworld on its far
   side from the attacker, facing the nearest short edge, unable to move or shoot that turn
   (`gate_arrivals`). The forges' netherfield and polarisation field (owner ruling, XR Xenos
   p.32): `craftworld.forge_fields`, see "answers, round 2". Not yet: the alert units on the low orbit table, the AI
   docking damaged ships or choosing the Spear's moment, a human aiming the Spear.
   The Gauntlet built (p.96, mode `gauntlet`, in `convoy_narrative`: the narrative Convoy's
   exit, escape count and game end): the Orks (the chosen attacker) don't deploy, every unit
   moves on in their first turn (they go first) from a long edge (`gauntlet_arrivals`,
   judgement also for a human: alternately top and bottom, centred); the convoy and escorts
   within 45cm of the left short edge facing the right one (reading: the left; `auto_heading`,
   `placement_errors`); `gauntlet_force_errors`: 3+ capacity, escorts, light cruisers and one
   standard cruiser; Ork escorts only, up to half the capacity rounded up x 100 pts; the
   convoy needs 3 capacity out to win (`needed`; reading: the result table shifts by one,
   so 3 is a Convoy Marginal Win, 4+ a Convoy Win). Not yet: the optional Running Battle
   (the table shifting 20cm each Imperial turn, ten turns), choosing entry points.
   Parol's Bait built (p.87, mode `parols_bait`, The Bait's rules via `entry_edge`,
   `fixed_placements` and zones): the pursued forces are light cruisers and escort squadrons,
   several may start fleeing (reading: every light cruiser and escort unit of the defender
   flees, placed side by side at the centre facing the right edge; with none, The Bait's
   pick); the rest are reinforcements from the right edge; up to six orbital mines (the
   defender's "Orbital Mine" support assets, 5pts each, or `scenario_state["orbital_mines"]`)
   laid as mine markers 20-35cm ahead of them (judgement), their points to the attacker
   automatically; the attacker also gains half the value of every reinforcement brought on
   (`vp_bonus`; reading: whatever arrives, at its full points). Not yet: the AI weighing that
   half value before bringing reinforcements on (it brings them at once), the mines
   counting against the 500 reinforcement points in the fleet builder.
   Daemon Blockade built (p.93, mode `daemon_blockade`, Blockade Run's thirds, zones, exits
   and VP): the Chaos blockader's ten free daemon mines, each placed after a D6 for its third
   (`_daemon_mines`, judgement: staggered rows high in the third), mine markers with the
   `daemon_mine` rule: they move 10+D6cm (`ordnance.move_ordnance`, the D6 rolled
   automatically), save on 4+ against fighters (`resilient_save` 4) and destroy any enemy
   ordnance but fighters they meet without being removed (`_interaction_pass`); +10 VP to
   the attacker for each one destroyed before it reached one of its ships (reading: every
   daemon mine gone that didn't detonate against a ship, `daemon_detonated` counted in
   `resolve_mine_contact`). Not yet: the forces' limits (Chaos -100pts, the attacker half;
   warnings), the AI's mine hazard at 10+D6cm (it counts 10cm).
   Status: 31 booklet scenarios play end to end for humans and the AI, in IGOUGO and AA: the
   nine matched-play ones, Cruiser Clash, Chance Encounter, The Bait, The Raiders, Blockade
   Run, Rearguard Attack, Alien Intervention, Surprise Attack, Fleet Engagement, Escalating
   Engagement, Navigate the Storm, Destroy the Docks, the narrative Convoy, Exterminatus!,
   Planetary Assault, The Defence of Pelucidar, Macharia's End, Craftworld Assault, The Gauntlet, Parol's Bait, Daemon Blockade
   (`tools/gui_checks/gui_spectator_scenario.py igougo|aa <scenario> [subplots]`; Domination
   also `gui_spectator_domination.py`). Still to build (largest first): the rest of
   the sub-plots (the Decoy / Mimic Drive) and their AI beyond kill
   bonuses.
   Kill the Admiral, AI (owner): the generic mode's flagship carries a scenario kill bonus
   of its whole fleet's points (`scenarios.admiral_bonus_vp`, through `kill_bonus_vp`), so
   losing it costs more than the entire fleet and sinking the enemy's scores more than its
   whole fleet, in every AI value that reads the bonus (`damage_vp`, disengaging, lost ships);
   a Bridge Smashed (or result 9 on the Dark Eldar, Eldar, Necron and Tyranid tables,
   update 62) kills the admiral and ends the game, and so does the flagship disengaging (owner
   ruling; by a test or off the table; `disengage_gain` concedes the admiral bonus, so the
   AI never takes its flagship away). A fleet with no flagship must designate one for the
   scenario (owner; no commander or re-rolls): after deployment, before the first turn
   (`scenarios.designate_flagships` from `GameFlow._begin_turn1_steps`; a human picks with
   `ctx.prompt.pick_ship`, the AI and the default take a capital ship before an escort, then
   the hardest to kill, `flagship_durability`, judgement: hits + 2 x shields, x the weakest
   Armour / 5, x 1.5 with a 4+ / reactive / shadowfield save)
   (`scenario.check_scenario_end`), so `damage_vp` adds the chance the hull hits short of a
   kill crit the bridge (crits on 6, `bridge_smashed_chance` from the ship's own table:
   4/36 on the standard and alien tables), bombardment cannons' extra crits
   (`shot_vp`) and raid results (`raid_result_value`) count it, and our flagship's exposure
   in the move score carries its share of the bonus per hit (`_exposure_penalty`).
   `tools/headless_runner.py --scenario kill_admiral` plays it (`tests/test_kill_admiral_ai.py`).
   Not yet: the expert search's leaf (its sim has no scenario end for it), boarding crits
   (their D6 never reaches Bridge Smashed).
   Smaller gaps: racing Domination's 10 against the turn order; reinforcements entering along
   the long edges after turn 1 and choosing them / The Bait's pursued unit / Surprise Attack's
   full-alert units in the set-up dialogs; Alien Intervention's drifting hulk; alternating
   deployment (Cruiser Clash, Fleet Engagement); the scenarios' extra planetary defence
   points and forces limits (fleet building: the Ambush / raid attackers' half points, Line
   Breaker's "platforms can't squadron", Cruiser Clash's 185pt cruisers); Planet Strike's
   "extra assault points" ships; Orbit Lost; off-table entry (The Raiders / Rearguard /
   Surprise Attack attackers deploy touching the edge instead).
   2026-12-09: the Banisher fleet's exchange of a sub-plot for Vendetta or Desperate Mission
   against Chaos (`subplots.banisher_swap_allowed`, `ai_swap`; game_flow prompt; R33).
   2026-12-09: Alien Intervention's drifting hulk, neutral and worth no VP (owner; R34).

8. Matchup-aware manoeuvre (owner ideas; "do not take these as hard rules, it depends on the
   matchup": each should come out of the expected-VP move score, not a fixed doctrine).
   Ship facts checked in the catalog: Lunar speed 20, 6+ prow / 5+ sides, port and starboard
   30cm batteries and lances that don't overlap; Chaos Murder / Carnage speed 25 with 45-60cm
   batteries and 60cm prow guns (the Slaughter is fast but 30cm: a brawler, not a kiter); Tau
   Protector speed 20, 6+ prow, railguns / ion cannons all bearing forward (L/F, R/F, F).
   Plan:
   a. First, a shared prerequisite: exposure should respect our Armour facing. Built:
      `ai_hazards.mount_hits(e, w, t)` (batteries on the Gunnery table since To do 30, on the Armour
      facing the enemy would hit, `Ship.armor_vs` from its position at our end heading; lances
      0.5 whatever the Armour), used by `position_exposure_hits` and `enemy_fire_plan` (so
      `incoming_hits`, disengaging and the move score's exposure). Prow-on to an enemy
      broadside (6+) is half as exposed as side-on (5+) (`tests/test_ai_focus.py`). Not yet:
      the enemy's next move changing the facing it sees (8 g), our own guns' values by the
      facing they hit (they use the target's lowest Armour).
   b. Built, first form: `_mount_coverage` adds `COVERAGE_WEIGHT` 0.5 (judgement) x the
      battery / lance strength at the end position that can't bear on the target but can on
      another enemy in arc and range (now, not yet their predicted positions); squadrons
      don't plan one heading together yet.
      Both broadsides busy (gun-heavy Imperium, e.g. Lunars; "crossing the T"): replace the
      move score's single-target arc score with a fleet-aware mount coverage score at the end
      position: each battery / lance mount scores the best expected VP it could add next
      shooting phase among enemies in its arc and range (the enemy's predicted positions,
      `_predicted_positions`), so a position with a target off each beam scores both
      broadsides, one with everything off one side scores one. Crossing the T then comes out
      of (a) + (b): across the enemy's line of advance our broadsides bear while only its prow
      guns bear back on us. Cost: per candidate move x mounts x enemies (cheap). Squadrons
      should plan together (one heading for the squadron, s.8).
   c. Built, first form: `range_speed_edge` (longer gun reach and at least the enemy's
      speed) and `_kite_bonus` (`KITE_WEIGHT` 0.5 x the guns that bear, judgement, at end
      positions in (its range + its speed, our range]); not yet: the table edge and turning
      to keep a broadside on a closing enemy. Kiting (Chaos and other long-range / fast
      fleets): a matchup check, `range_speed_edge`:
      our guns' firepower-weighted range and speed vs the enemy's (on average, per owner). With
      an edge, the move score prefers end positions where we can fire next shooting phase but
      the enemy, after its own move, mostly can't (distance in (enemy range + enemy move, our
      range]); this is (a)'s exposure at full weight instead of half, plus a band bonus. No
      edge (or a brawler like the Slaughter): close as now. Watch: the table edge (kiting
      backwards runs out of table; disengaging off it concedes VP), and turning to keep a
      broadside on a closing enemy.
   d. Tau prow-on (forward-firing ships with the best Armour in front, e.g. the Protector):
      falls out of (a) + the move score: when the enemy will be in range after its move, ending
      prow-on keeps the 6+ front facing it and every gun bearing; while it is out of reach any
      heading is fine (no exposure), so the ship can manoeuvre freely and turn in only as it
      closes. Turn angle matters (Protector 90, Hero 45: owner).
   e. Tests: a Lunar pair placed so one position has targets off both beams scores higher
      than one with both off one side; a Murder squadron facing Lunars holds the 30-45cm band;
      a Slaughter facing Lunars closes; a Protector ends prow-on when the enemy will reach it
      and is free otherwise. Then AI-vs-AI games for each faction pair.
   More owner notes (fleet strategy; same caveat: matchup-dependent, not hard rules):
   f. Firepower by range bracket, on average (fleet vs fleet) and ship vs ship: e.g. a Tau
      Merchant Starship (6 battery points of railguns, all 45cm and bearing forward; speed 15,
      6 hits, 5+) out-guns a Lunar (all 30cm: 6 battery points + 2 lances a side, 6 torpedoes
      forward) at 30-45cm but not at 0-30cm. Plan: a matchup table per pair of ships, the
      expected VP each does to the other per shooting phase in brackets 0-15 / 15-30 / 30-45 /
      45-60 / 60-150 (in-arc mounts, the Gunnery table's range shifts, armour, shields), summed
      for the fleets. Owner: 0-15 is its own bracket mostly because of Ork Heavy Gunz (unique to
      Orks: batteries with a bigger `strength_close` value within 15cm, e.g. Kroolboy, Savage
      Gunship, Gorbag's Revenge; the Gunnery table also shifts every battery one column left
      within 15cm); 45-60 is its own bracket (Chaos 60cm batteries and lances); 60-150 is for
      artillery such as the Nova Cannon (150cm, 30cm minimum: it can't fire at ships closer
      than that). The move score then prefers the bracket where our guns beat theirs, for each
      ship against what it faces. Kiting (c) is the case where we also out-move them; the
      Merchant is slower than a Lunar (15 vs 20), so it can't hold the bracket against a
      Lunar that wants to close: it takes the bracket when it can and positions to delay.
      Built (the table; its use in movement waits for 11 a's range-band goal and 8 c, per
      "compute, don't script"): `ai_hazards.RANGE_BRACKETS`, `bracket_matchup(a, b)` (ship vs
      ship) and `fleet_bracket_table(gs, player)` (fleet vs fleet, each side's fire spread
      evenly, each target's shields taken once), `best_bracket`. Per bracket at its middle
      distance: batteries on the real Gunnery table with the range shifts and Heavy Gunz'
      close value (`combat.expected_hits` on an empty table), lances 0.5, the Nova Cannon by
      its own rules (`nova_expected_hits`: 1/3 direct hit for D6, else 1-3D6cm scatter, D6
      on the centre hole or 1 on the template, 30-150cm), averaged over the target's facing
      with the shooter turned to bear its best guns; shields by `past_shields` (E[max(0, H -
      shields)], H Poisson: a ship averaging below the target's shields still gets some
      through). Ordnance isn't counted. Checks: the Merchant beats a Lunar only at 30-45cm,
      a Murder at 30-60cm, a Dominator's Nova Cannon alone reaches 60-150cm
      (`tests/test_ai_range_brackets.py`).
   g. Speed (and turn angle) edge, on average and ship vs ship: out-moving an enemy, get out
      of its main fire arcs, e.g. into a Lunar's rear arc where neither broadside nor prow
      bears. Plan: per enemy, the arcs its mounts can bring to bear after its next move and
      turn (`_mount_bears` with its own speed and turn angle); with a speed edge, end positions
      outside all of them score the exposure saved; this is (a)'s exposure looked one enemy move
      ahead. Without the edge it is mostly unreachable, so the term does nothing.
   h. Ramming built too: `ai_hazards.ram_vp` (resolve_ram's dice both ways: the rammer's
      starting hits vs the struck facing, the target's back, half unless head-on, vs our prow;
      shields stop neither), `_ram_candidate` (an enemy dead ahead on the All Ahead Full line,
      reachable with the lowest bonus roll, at the ram Leadership test's 1D6 / 2D6 / 3D6 odds,
      Goffs auto-pass), counted in `_aaf_gain`; `_declare_ram` after the AAF check and before
      the speed roll, `_resolve_ram` after the move (only with `rule_ramming` on). Not yet:
      Hull Krusha's automatic hit, aiming a turn earlier to set up a ram.
      Boarding built: `ai_hazards.boarding_vp` (both D6s enumerated with
      resolve_boarding's modifiers: troop ratings, crew bonuses, crippled / orders / blast
      markers; the loser's damage by `hull_hits_vp`, crits by the s.32 table at a hit's value,
      judgement; grapples count nothing), `_boarding_gain` (that less the guns' value given
      up), a "board" move goal (base contact on our side of the target), `_boarding_reach` in
      the move score, `_consider_boarding` declaring after the move, and boarded ships
      neither fire nor launch (s.32); all only with `rule_boarding` on. Not yet: rams (s.12,
      on All Ahead Full: built above), combined boarding by several ships, Knights of Titan / Mechanicus
      re-rolls in the value.
      Hit-point edge (e.g. Ork cruisers: 10 hits vs a Lunar's 8): think about boarding (s.32)
      and ramming (s.12). Today the AI never plans either: boarding only happens when ships
      end in base contact by chance, and no AI move aims for contact. Plan: expected VP of a
      boarding action (`boarding.troop_rating` both ways, crew bonuses, the s.32 result table)
      and of a ram (s.12 hits both ways, the Leadership test) as move candidates ending in base
      contact / ramming the target, compared with the gun value of the alternatives; Orks also
      get the boarding bonus and Ere We Go speed. Same caveat: it depends on the enemy's hits,
      turrets, crew and whether contact is reachable. Only when `rule_boarding` /
      `rule_ramming` are on (owner: a disabled rule is neither valued nor attempted).
   j. Teleport attacks (owner: be aware of them, both ways). Rules (s.31, `hit_and_run`): in
      its own end phase a ship may teleport-raid one enemy within 10cm (20 with a Space Marine
      honour guard, which also rolls 2D6 / 3D6 keep best), if not crippled, on no special order
      but Lock On / Reload Ordnance, the target's shields down, and the target no more
      remaining hits than it; escorts / defences under 3 hits can't; Tau and Nicassar never.
      Faction rules: Space Marine Teleport Assault, Ordo honour guards, Chaos Champions /
      Terminators, Ork Soopa Tellyporta. An optional rule (`GameState.rule_teleport`, off by
      default). Done: the AI decides its own teleports (it used to get the human's dialog in
      its end phase): it raids the eligible target worth most per raid
      (`waves.raid_squadron_value`; `end_phase_panel._resolve_teleport_attacks`;
      `tools/gui_checks/teleport_ai_check.py`). Also done: (2) defence, `_teleport_exposure`
      (a move ending within an enemy teleporter's range + its move, when we have no more
      hits left than it, pays the raid's expected VP x the chance our shields are down:
      certain with blast markers at the end point covering them, else
      `TELEPORT_SHIELDS_DOWN` 0.3, judgement); (3) the brace against a teleport,
      `ai_should_brace_vs_raid` (half the raid's value saved vs half the ship's fire); (1)
      offence, first part, `_teleport_reach` (a teleporter's move gains the best raid within
      its teleport range of the end point, on targets with no more hits left than it, x the
      chance their shields are down: 1 if down, 0.6 if our fleet's guns this turn should put
      at least that many hits on it, else 0.1, judgement; only off orders other than Lock On
      / Reload). Still to do in (1): choosing gunfire targets to open shields for a teleport.
      Original plan: (1) offence: move teleporters to end
      within range of a target whose shields our guns will knock down this turn (the shooting
      planner's shield hits / blast markers), with remaining hits at or below ours, staying
      uncrippled and off orders other than Lock On / Reload Ordnance; value it at the raid's
      expected VP in the move score, and choose targets for gunfire that open shields for a
      teleport; (2) defence: our ships' moves pay the expected raid VP of ending within an
      enemy teleporter's range after its move when our shields may be down by its end phase
      (blast markers touching us, the enemy's guns) and we have no more hits than it; keep
      shields up (stay off blast markers), keep distance, or out-hit it; (3) the AI's brace
      against a teleport uses the raid's value, not "fewer than 6 hits"; (4) Ork Soopa
      Tellyporta and Chaos Terminators' own rules when those options are built. All of it
      only when `rule_teleport` is on, for us and for the enemy (owner: a disabled rule is
      neither valued nor attempted).
   i. Carriers: the carrier doctrine already built (see "AI: how it decides": air supremacy,
      protecting carriers when out-carriered, strikes outside the enemy's umbrella, reactive
      intercept, co-ordinating bombers with missiles) is part of the same matchup picture.

9. Smaller "Not yet" notes from the sections above, collected so none is lost (details in each
   section): Auto (best) prompts are all done; bombers that re-roll their attacks (+1 when suppressed)
   and resilient squadrons stopping / splitting (Waves); fleet lists: more than one
   detachment, "no more reserve copies than its own list could field", reserve-only refit rules
   (Fleet lists); designing a Venerable Battle Barge (Fleet lists); Rogue Trader refitted
   torpedoes, Deathskulls' half-cost looted torps, Ork zzapp gunz swaps (Torpedo types); attack
   craft flying straight without a target and torpedo-vs-torpedo collisions checked only at the
   end of the move (Engine notes); AI: Ork random-firepower batteries in squadron volleys and a
   volley needing a target priority test, hulks that aren't the closest target and Holding the
   Field hulk points, the target turning to show its strongest facing to a turning salvo,
   assault boats and mines in co-ordinated strikes and re-timing a launch to arrive together
   ("AI: how it decides"); AI special orders: see To do 10; deployment by strategy (ships are
   only grouped for set-up). Built: which blast markers the player whose turn it is removes
   (`end_phase.remove_blast_markers`: those nearest its own ships' next moves and furthest
   from the enemy's, within a ship's speed + 10cm, judgement);
   damage-control repairs by expected VP when no choice is given (`ai_hazards.repair_value`
   in `end_phase.resolve_damage_control`: a fire 1.5 hits, armament the threat of its weapons
   as if repaired (`armament_threat_value`), collapsed shields the enemy's expected hits they
   would stop, engines / thrusters / bridge judgement shares; the fixed order breaks ties;
   `tests/test_repair_value.py`).
   Items already in 2-8 aren't repeated here (Ork Extra Turrets, Ork
   Bosses' re-roll pools, secondary commanders and Ordos are in 4; the radiation / flare
   disengage bonus is in 6; the teleport AI's positioning is in 8 j).
   Remastered escort squadron VP: built as an Advanced checkbox
   (`GameState.rule_remastered_escort_vp`, `victory_points._score_squadron(..., remastered)`;
   Remastered PDF p.121): only a squadron destroyed entirely scores; nothing for a crippled
   squadron left on the table; disengaged, 25% of the whole squadron's value if crippled (half
   its ships lost, rounding up) before leaving, else 10% ("total points value" read as the
   full original squadron: unconfirmed). AI (`ai_hazards._remastered_escort_terms` in
   `disengage_gain`): staying risks the squadron's value only if every survivor dies, leaving
   concedes 25% / 10%, so a crippled squadron stays unless it is likely to be wiped out. XR,
   the default, is unchanged (`tests/test_remastered_escort_vp.py`).

10. AI special orders by expected VP (owner notes). Rules: orders are declared in the movement
   phase before each ship or squadron moves, one at a time (declare, command check, move;
   s.7), and the first failed command check ends all further checks that turn (s.2; movement-phase
   orders only, it never blocks a later Brace, see e); Lock On
   re-rolls missed battery / lance dice but the ship may not turn; Burn Retros: no minimum
   move, turn at once, at most half speed, half firepower; Come to New Heading: an extra
   turn, half firepower (not Ponderous ships); All Ahead Full: +4D6cm, must move it all, no
   turn, half firepower (ramming, s.12); Reload Ordnance: reloads all ordnance. Today: Burn
   Retros when the hazard saved beats half the firepower value; otherwise Lock On whenever an
   enemy is in a battery / lance arc and range NOW (wrong moment: the move comes after the
   order); otherwise Reload Ordnance when spent; never All Ahead Full or Come to New Heading;
   ships take their checks in fleet order (that was the state before this item; see "Built so far"
   for what each order does now). Owner notes and plan:
   Built so far: a (`_lock_on_gain`), c (`_plan_orders`, the skip rule; not yet re-ordering
   the checks, which would break the support move order), d (a failed check's re-roll counts
   the later orders it unblocks, `importance(..., {"blocked_orders_vp"})`), f's modifiers in
   the pass chance, g (Burn Retros pays half the best teleport raid in reach,
   `_teleport_given_up`), b's All Ahead Full (`_aaf_gain`). Not yet: e. Built: Come to New
   Heading (`_ctnh_moves`: a first leg of the turning distance and a turn of half or all the
   turn angle either way, then a normal one-turn candidate from there; `_ctnh_gain` as AAF's,
   in-range guns halved, at the pass chance; e.g. a Tau Protector with an enemy close behind
   turns twice; the expert's root moves stay one-turn under it, not yet two). Built: Reload Ordnance by value (`_reload_value`: next turn's strike or CAP
   for spent bays, the salvo's expected hits on the nearest enemy in reach for torpedoes at
   `phase_weight(2)`, mines half a hit a launcher, the Armageddon Gun; weighed against Lock On /
   All Ahead Full in VP; with nothing better a spent ship still reloads, it costs no firepower).
   Audit (owner, built): one pass chance (`movement.command_check_ld`, `_pass_chance`), AAF /
   CtNH halving guns only, Lock On's exact re-roll gain, every order compared by
   pass-weighted expected VP (`_pick_special_order`), Reload's salvo hits exact (see "AI: how
   it decides", Special orders). Done since (To do 33): the commander re-roll's lift to
   the pass chance, Brace's lost orders next turn (e). Not yet: re-ordering the checks.
   a. Lock On is worth it when an enemy WILL or CAN be in arc after the move: value = the
      best straight move under Lock On (no turn), its guns' expected hits at the next
      shooting phase against the enemy's predicted positions with missed dice re-rolled,
      minus the best move without the order (which may turn to bring more guns to bear).
   b. Every order the same way: its expected-VP gain over the best no-order move, using the
      moves the order allows: Burn Retros (hazard avoided, holding position or a tight turn),
      Come to New Heading (two turns: e.g. into a rear arc, 8 g), All Ahead Full (closing for
      a ram or torpedo reach, escaping, disengaging; 8 h), Reload Ordnance (next turn's
      launch, as `_hold_bays` values it), each with its firepower cost.
   c. Prioritise: a failure ends the turn's orders, so the order of the checks matters. Each
      candidate has a gain g and a pass chance p (Ld, crew modifiers, blast markers / Bridge
      Smashed, a commander re-roll); take them in the order that maximises the expected total
      (best first by g x p / (1 - p)), and skip a low-value order whose failure would cost
      more of the later ones than it gains. Squadrons test once for all their ships.
   d. Commander re-rolls on a failed check are worth the order plus the later orders the
      failure would block (`ai_rerolls.should_reroll` should count them).
   e. Brace for Impact stays a reaction during the enemy's attacks (any time before damage is
      rolled), with its own value; note that bracing ends Lock On's re-rolls and halves fire.
      Rules (s.7, XR p.21; feedback 1a-b): a failed movement-phase command check does NOT
      block Brace, so (c) must not treat it as blocking braces. A failed brace blocks only
      that ship, and only until the attacker (ship, squadron or ordnance marker) has finished
      all its attacks; other ships may still brace. A ship decides separately against each of
      an attacker's weapons (it may brace against the lances after not bracing against the
      gunnery) but attempts only once per attacker per turn: once per hazard, so a ship that
      fails to brace against a ship's macrobatteries can't brace when that ship then fires its
      lances (owner). Engine (checked): `CombatPanel._brace_before_attack` records a failure in
      `Ship.brace_failed_vs` by attacker key (the attacking ship's id; "asteroid_field", the
      rammer, the exploding ship for `combat.offer_brace`), cleared in the end phase, and asks
      again after a decline; a passed brace lasts to the end of the ship's next turn. AI fire
      asks before each weapon (`AIPlayer._offer_brace(ship, target, weapons)`; a squadron
      volley once with its expected hits), so a player who declines against the batteries is
      asked again before the lances (`tests/test_brace_timing.py`). The human Fire dialog fires
      batteries, then lances, then the nova cannon (`combat_dialog._FIRE_ORDER`) and asks the
      targets before each kind; each kind's hits are applied before the next question, so hits
      rolled before the target braced get no save (a hulk still takes the whole volley at once;
      `_apply_volley_damage`, `tools/gui_checks/brace_check.py` case 3).
   f. Command check modifiers (s.6) in every order's pass chance: Enemy Contacts +1 Ld if any
      enemy ship is on special orders, Under Fire -1 with blast markers in contact, Ld 0-10;
      command checks only, not Leadership tests. Both directions matter (our orders make the
      enemy's checks easier).
   g. Teleport-capable ships: an order other than Lock On / Reload Ordnance gives up the
      end-phase raid (s.31), so its value counts against that order.

11. AI design feedback (owner, on docs/AI_DESIGN.md; items tagged Rules / Owner / Suggestion
   in its priority order; Suggestions are the intended direction, raise them with the owner
   if they conflict with something already decided; the owner's later notes on
   target-directed movement candidates replace its 15-degree heading steps, see a). Checks done this session: gunnery values
   subtract shields (`ai_player` `added_vp` / `ai_should_brace` use `current_shields`);
   `damage_vp`'s per-hit term is 0.2 x points / starting hits (`value_per_hit`); Ork turrets
   hit on 5+ (`ai_hazards`, `waves`) and fire at everything (`turret_split_gain` gives no
   split gain); mines in the hazard model move 10cm toward the nearest enemy vessel of the
   layer in each ordnance phase (`marker_hits`), and the engine's mines home on the layer's
   enemies only (`ordnance.move_ordnance`). Gap found and fixed: the mine hazard counted 8D6 flat,
   ignoring the turret roll that cuts it to 4D6 (now `ai_hazards.mine_attack_dice`).
   To build:
   a. Movement candidates (owner). Rules for every candidate: capital ships turn right after
      the turning distance (battleships 15cm, cruisers 10cm; s.10, before modifiers), just
      after the minimum move (half speed) or at the end of the move (separate rules: a 20cm
      cruiser 10 / 10cm, a 25cm cruiser 10 / 12.5cm); escorts anywhere, including at the very
      start; Burn Retros needs no movement before turning; only forward movement this phase
      counts toward the turning distance; any angle up to the maximum is legal. Distances from
      the minimum move (50%, kept: ending as short as legally possible often keeps a ship out
      of enemy range) to full speed; a ship moving under 5cm counts as Defences on the Gunnery
      table (s.10), which matters for Burn Retros.
      Target-directed candidates (owner; supersede the earlier "every 15 degrees, ~150
      candidates" plan, which stays only as the fallback grid). Candidates propose, values
      decide (owner caveat: not hard rules, it depends on the matchup). Why: scoring is the
      expensive part, and 1-3 targets x a handful of goals is about 20 candidates against ~150
      evenly sampled for a 90-degree ship; useful end positions are often narrow (a 10cm range
      band, a rear-arc slice, the one heading with two enemies in one broadside), which goals
      hit by construction; cost scales with targets and goals, not with the turn angle.
      1. Building one: pick a goal, then solve for the turn point, angle and distance that end
         closest to it (geometry where possible, e.g. head for a point and clamp the angle to
         the ship's limit; else a short 1-D search over turn point and distance). Out of reach
         this turn: the closest move, kept as a "progress towards" candidate.
      2. Goals per target (1-3 targets: the focus target plus the next one or two by expected
         VP; only goals relevant to the ship's weapons and situation):
         a. bring the best weapons to bear: target in the arc and range of the weapons worth
            most expected VP (broadside ships the broadside, Tau and prow-heavy ships the prow);
         b. range band: we move and shoot, then the enemy moves (up to its speed) and shoots,
            so the safe band is our range >= d > their range + their speed (Chaos 60cm guns vs
            Imperial 30cm on 20cm ships: 50-60cm; 45cm guns on 20cm ships have none against
            60cm, 45 + 20 = 65); with no safe band, the distance where our damage now minus
            theirs next turn (the exposure term) is best;
         c. Armour facing: closing without firing, end prow-on where the prow has the best
            Armour; firing this turn, turn to unmask at the end of the move (8 a values the
            trade-off, e.g. 5+ side vs 6+ prow);
         d. out of the target's arcs: its rear or a blind arc (a Lunar's rear, 8 g), from its
            predicted position after its next move (the course prior);
         e. torpedo and ordnance lines: target in the launcher's arc on a clear lane (the
            torpedo planner's lead and hazard logic);
         f. teleport, boarding and ramming reach, only where those rules are on and valued
            (8 h, 8 j);
         g. Lock On next turn: Lock On forbids turning, so a ship likely to want it next turn
            ends pointed so a straight move keeps the target in arc.
      3. Goals not tied to one target: two enemies in one broadside or one in each; fleet
         support (base contact with the commander's ship or a carrier for massed turrets, the
         screening rule; squadron coherency); safety (the tangent past a hazard: asteroid
         field, cloud, blast markers, mines, incoming salvos; out of the most dangerous
         enemies' arcs); disengaging for crippled ships (toward a celestial phenomenon within
         15cm, +3 Ld s.37, or the nearest table edge); scenario objectives (To do 7) once
         built.
      4. Fallback grid: a small even set (straight plus a few headings at the turn limit, at
         the 3 turn points, minimum and full distance) for moves no goal predicted; ships with
         90-degree turns or special turning rules get more fallback headings and more
         variations round each goal (owner: more thinking time beyond the 45-degree baseline).
      5. Efficiency: score goal candidates first, prune with the cheap terms (guns that bear,
         hazards), full exposure only on the best ~20; deduplicate candidates ending within a
         small distance and angle of each other; in the expert search try goal candidates
         first (alpha-beta prunes far more when the best move comes first).
      6. When even sampling wins: crowded fights (targets x goals larger than a coarse grid,
         and capping at 1-3 targets may miss the one that matters); dense hazards or incoming
         ordnance near the ship (the best move is a gap no goal predicts); a small reachable
         area (slow or crippled ships, Burn Retros); caching (grid end positions depend only
         on speed, turn angle and turn rule, so they can be precomputed per class and
         batch-scored; goal candidates are built fresh); goals incomplete or wrong. Target-
         directed wins with few relevant targets, a large reachable area (fast ships,
         90-degree turns, escorts) and narrow useful positions: most of a typical game.
         Hybrid, per ship per turn: (a) always goal candidates for the top 1-3 targets plus the
         small fallback grid; (b) a denser even grid (goals still in) when goal candidates
         would outnumber it, when hazards or incoming ordnance are dense in the reachable area,
         or when the area is small, chosen by estimated candidate count against coverage
         needed; (c) coarse-to-fine: hill-climb the best few from either source with small
         changes to turn point, angle and distance until scores stop improving; (d) anytime
         order: goals, then the grid, then refinement, stopping at the per-ship time budget
         (the expert's alpha-beta move ordering too); (e) diagnostic: log which source (goal
         type, grid, refinement) produced each chosen move; if the grid often wins, a goal is
         missing or wrong, so fix the goal rather than add samples. The crossover points in (b)
         aren't known: measure them in the engine (candidates scored and time per ship against
         move quality), don't guess.
      Dependencies: build 8 a (Armour facing) and 8 f (range brackets) first; goals b and c come
      from them (both built).
      First slice built (`AIPlayer._move_candidates`, scored by `_move_score`, commands by
      `_move_cmds`; the simulators take a turn point, `_simulate_final_pos(..., turn_at)`):
      the even grid (straight, half and full turn each way, at 50 / 60 / 80 / 100% of speed)
      as the fallback; turn points after the turning distance, after the minimum move and at
      the end, and at the very start for escorts and Burn Retros; goal a (guns to bear: the
      end heading searched every 5 degrees up to the turn angle, by the arc score) and goal b
      (range band: the distance along those headings ending nearest the middle of the bracket
      where the ship beats the target most, `_range_band` from `bracket_matchup`, none when it
      wins nowhere). Every candidate passes `movement.validate_movement` and the simulator
      ends where the engine does (`tests/test_ai_move_candidates.py`); `_last_move_source`
      records which source won (diagnostic e). Second slice built: point goals
      (`_head_for`: per turn point, turn towards a point clamped to the turn angle, on for the
      distance left, "progress towards" when out of reach): c prow-on to the target's
      predicted position, d into its rear arc (behind its predicted end, the range band
      clamped to 10-30cm), a second target (guns to bear on the next nearest enemy), 3 fleet
      support (an escort to the commander's ship); hill-climbing refinement of the best three
      (`_refine_move`: +-5 / 2 degrees, +-2 / 1cm, turn point +-2cm, legal by
      `_candidate_validator`, at most 12 steps; it stops right at a hazard's modelled edge);
      a coordination order (`_coordinated_order`: the commander's ship, carriers, other
      capital ships, escorts last, squadrons together, so supporters plan against where the
      supported end); the expert search's root uses the candidates, best first by the move
      score, at most `ROOT_MOVES` 12 (judgement). About 32-37 candidates, ~40ms a ship with
      refinement. Also built: goal g ("lock on next": the end heading that keeps guns on the
      target's position after two of its moves from a straight move at speed) and the denser
      grid (hybrid b: a quarter of the turn angle steps at three distances and every turn
      point when two or more enemy markers / phenomena are within the move + 30cm or blast
      markers within the move). Goal e (torpedo lanes) is covered for prow launchers by
      prow-on (the torpedo planner picks the lane at launch). Also built: goal 3's safety
      (`_safety_goals`: for the three nearest hazards ahead in reach, a point either side
      clear by the base and 3cm, flown by `_head_for`) and disengaging (`_disengage_spot`, a
      move-score term, see 11 c). Not yet: goal f (teleport /
      boarding / ramming reach, with 8 h / 8 j), pruning by cheap terms (not needed at ~40ms a ship). Coordination pass built
      (one round): `_coordination_plan` plans every ship greedily in move order (no orders,
      the normal planner), then each real move is planned with the ships still to move standing
      at those planned ends (`_ships_at`, restored after); more rounds not yet.
      Then a coordination pass over the fleet (suggestion): moves are greedy in fleet order, so
      each ship ignores ships still to move; re-optimise each against everyone's planned end
      positions (coordinate descent, one or two passes), which catches screening and mutual
      support.
   b. Expert AI hazards (suggestion, high): it plans movement without hazards, so it can fly
      into an asteroid field (Ld test or D6 damage, s.39) or through blast markers. Minimum: the
      path-hazard cost at the root and in its evaluation; better: expected values at chance
      points, or sampled dice. Root part built: each root move pays `move_hazard_vp` along its
      path (mines, torpedoes, attack craft in flight, asteroid fields, warp rifts, clouds, blast
      markers) in the search's units (per point on the table; with a turn limit the slope of
      the chance of winning at the current margin, `lookahead_ai._vp_scale_for`); a test
      shows the expert taking a move clear of an asteroid field it would otherwise clip
      (`tests/test_lookahead_sim.py`). Still to do: hazards deeper in the search (the sim has
      no terrain or ordnance), chance points or sampled dice.
   c. Rule effects missing from valuations:
      - Price Brace instead of the 1/4-of-hits rule (owner: the feedback is right that Brace
        has a cost). Built (`ai_player.brace_value`, see "Shooting"); not yet: trying
        against the attacker's weapon where the saving is worth most rather than the first
        one asked about (today greedy: each question counts the attacker's other weapons).
        The special orders a braced ship can't take are counted (To do 33). Gain: 4+ saves on hull hits from this attack and every later attack until
        the end of the ship's next turn. Because a ship tries only once per attacker, trying
        now also spends the chance against that attacker's later weapons: a failed test leaves
        its lances unbraceable too, while declining now keeps that option, so try against the
        weapon (or the point in the attack) where the expected saving is worth most. Costs
        until the end of the ship's next turn (gunnery, lances and ordnance halved, halved again if crippled; no special
        orders; no firing at all inside an asteroid field, s.39); saves only for hits past
        shields; drop the fixed commander bias (the commander's ship should still brace
        earlier because its loss is worth more, but that comes out of the values).
      - Command check modifiers (To do 10 f).
      - Disengage test (s.37, XR p.38), end of the movement phase: +1 Ld per blast marker
        within 5cm, +3 once for a celestial phenomenon within 15cm (anywhere during a
        radiation burst or solar flare), -1 per enemy within 15cm, enemy ordnance markers
        included; Ld max 10. A failed test: no firing, launching or orders but Brace for the
        rest of that turn. Built: a ship that could gain by trying from somewhere values each
        end position by max(0, `disengage_gain`) there, with the Ld modifiers and incoming fire at
        that position (`_disengage_spot` in the move score; the test is taken at the end of the
        move, s.37), so a crippled ship weighs moving next to a phenomenon against its guns. VP for a non-crippled disengaged ship: 10%
        ("Enemies Scattered", s.38). Check `disengage_gain` uses every modifier.
      - Disengage modifiers (checked): blast markers +1, phenomena / bursts / flares +3, -1
        per enemy ship and enemy ordnance marker within 15cm, Slaanesh -1, max 10.
      - Plasma drive overload: built, `ai_hazards.plasma_ordnance_vp` in
        `death_explosion_vp` (enemy markers removed count for us, ours against us, each at
        P(3D6 reaches it)).
        Plasma drive overload (Appendix 5, 9-11): lance shots at half starting hits at every
        ship within 3D6cm AND all ordnance within the radius destroyed, so an explosion
        protects its neighbours from incoming waves and salvos; `explosion_vp` counts the
        ship damage only.
      - Teleports (s.31): not crippled, Lock On / Reload only, target shields down, within
        10cm, no more remaining hits; no escorts or defences under 3 hits; order valuation
        counts the raid given up (To do 10 g).
      - Mines (done): the hazard model now counts the turret roll that cuts a mine to 4D6
        (`ai_hazards.mine_attack_dice`, innate turrets; massed turrets and the s.28 split
        aren't predicted).
      - Human Fire dialog (done): asks before each kind of weapon (batteries, lances, nova
        cannon), see To do 10 e.
      - Dust clouds (s.39, XR pp.52-54): ships in contact count as having a blast marker in
        all respects; ordnance moving through tests as for blast markers (owner ruling: XR's
        omission is an oversight, Remastered states it; the AI already matches).
   d. Built for each ship's own weapons (`run_shooting_phase` fires batteries, then other
      weapons, then lances); not yet across the fleet's ships or for teleports (8 j).
      Shooting order (suggestion): against shielded targets fire batteries before lances
      (shield-hit blast markers shift later batteries; lances aren't affected); knocking
      shields down also opens teleports (To do 8 j).
   e. End phase and pre-game: damage control by expected VP (s.36, XR p.35: a D6 per remaining
      hit, each 6 repairs one system, dice halved in contact with blast markers; a fire costs
      1 hit per end phase; a weapon is worth its next turn of fire if it will bear; an engine crit what is lost by not
      turning; escorts don't repair; the fixed order stays as the fallback); blast marker
      removal as s.36 states it; first-turn policy (s.2: the roll-off winner chooses to move
      first or second) alongside deployment. Built: damage control and blast marker removal
      by value (see To do 9), the first-turn roll-off (`src/first_turn.py`,
      `GamePanel._first_turn_roll_off` after deployment, `GameState.first_player`; ties
      re-rolled, AI players roll automatically; the AI moves first when its gun reach + speed
      covers the gap between the fleets, judgement; a human winner gets "Auto (best)").
      Not yet: deployment by strategy.
   f. Built: scale-free re-roll bars (`ai_rerolls._bar(left, gs)`: the 45 / 25 / 15 / 10 VP
      bars set for a 1500pt game, `BAR_REFERENCE_POINTS`, scaled by one fleet's worth of the
      points on the table, at least a quarter).
   g. Faction behaviour (suggestion): Eldar (MMS v2.0: two moves, holofields, Fragile, turning,
      own ordnance) and Necrons aren't modelled; the generic AI would misplay them.
   h. Compute, don't script (suggestion): build To do 8 a and 8 f first and see what emerges
      before adding doctrine code (kiting should come out when our best bracket is beyond the
      enemy's reach, prow-on when the prow is the best-armoured facing); matchup weights only
      as functions of measured features (To do 1), so one tuning run covers lists it never
      saw.
   i. Built for movement: Easy picks its move by softmax on the move score
      (`EASY_TEMPERATURE` 2.0, judgement). Not yet: softmax in Easy's targets / orders; Hard's
      coordination pass or tuned weights. Difficulty (suggestion): Easy chooses by softmax on
      expected value with a temperature (human-like mistakes); Hard gets the coordination pass
      or tuned weights.
   Claude's view (not an owner ruling): expected value of the work is rules completeness >
   candidate generation > search with dice > learned evaluation > weight tuning (fairly
   confident of the order, not of the size of each gain); tuning only improves the AI within
   its structure and must be redone after every structural change.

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

13. Alternate activation (AA), an optional ruleset outside the booklet (owner draft; the
   order-systems notes are `docs/AA_ORDER_SYSTEMS_NOTES.md`, keep them as the source; the AA
   working notes are `docs/AA_ACTIVATION_NOTES.md`, whose "Idea A" is superseded by the three
   systems; the draft is `docs/BFGXR_Alternate_Activation_Draft.pdf`, 91 matchups in Appendix
   B incl. escort builds, results in section 4 and Appendix C). The booklet stays IGOUGO: never
   put AA into the booklet export or `bfgxr/rules/*.md`. Build three activation-order systems
   as selectable options, all fully playable by humans and the AI, none hard-coded:
   `order_mode` = `fixed_initiative` (System 1, ABFG v0.3: shooting in initiative order highest
   first, movement inverse; ties by Ld, admiral's Ld, fleet strategy rating, a dice-off;
   optional forcing an activation with a re-roll), `bag` (System 2: one die per unit per
   phase, drawn at random, the drawn side picks which unit) and `bag_adjusted` (System 3, the
   DEFAULT selection: owner slightly favours it but hasn't committed; Systems 1 and 2 are not
   stubs, he wants to play and compare all three). Shared definitions: a unit is a capital
   ship or an escort squadron (capital squadrons as one unit configurable; ABFG uses the
   highest Ld and highest hits); unit initiative = Ld - starting hits + 10 (escort squadrons:
   their one Ld and the sum of starting hits; fixed-Ld ships their fixed Ld; a Necron Obelisk
   ship its rolled Ld); fleet mean to one decimal; the gap and the edge holder; recompute
   trigger configurable (`start_only`, `on_unit_destroyed`, `abfg_turn_start` with Ld changes
   and -1 per crippled ship), never from current hits. System 3 band table (thresholds and
   rates configurable): gap < 0.5 plain bag; 0.5 to < 1.5 the edge holder chooses which side
   takes each phase's first activation; 1.5 to < 3 choice + ceil(units / 3) extra dice; >= 3
   choice + ceil(units / 2); "units" is the edge holder's own count. The chosen side activates
   without a draw and removes one of its own dice (every activation spends a die); extra dice
   give no extra activations; passing (`allow_pass`, default on) while a side has more dice
   than units left. The common AA framework (from the AA working notes, `docs/AA_ACTIVATION_NOTES.md`):
   per-phase bags; the
   round Command, Ordnance A, Shooting, Movement, Ordnance B, End; Brace as a command-phase
   order; ordnance 1 move on its first turn, then 2; Eldar use MMS; boarding and ramming lock
   on declaration and resolve in the end phase. Items the notes leave open stay open and
   configurable (shooting-before-movement order, end-phase cadence, "turn = round"). The AI
   values its new choices by expected VP (who goes first each phase, passing, which unit to
   activate on a draw; acting early usually pays in shooting, late in movement: value both,
   don't hard-code). Unit tests: the edge-share formula (pairs(e, k, i)) and its check values
   (5 v 6: k=0 0.00, k=1 0.14, k=2 0.25, k=3 0.33, choice 0.20 / 0.33 / 0.50 for k=0/1/3;
   10 v 12 k=5 0.31; 15 v 18 k=8 0.33; all reproduced from the formula), and a Monte Carlo of
   the engine's bag (AI never passing in shooting) matching them. Experiments after AA works
   and after the play-quality AI tasks (rules fixes, movement candidates, To do 11 a-c): escort
   splitting (pairs vs 3-4s vs 6s under System 3; are pairs dominant?), edge size (System 2 vs
   3 vs 3 one band higher), the value of going second in movement, System 1 vs 3 on the
   owner's matchups (PDF Appendix B, now 91 incl. escort builds); report win rate and VP margin; never settle a system,
   band table or open item for the owner. Not part of System 1 here unless asked: ABFG's
   end-phase damage, 1-2-2-1 ordnance, Carry On / Disengage orders, orders tested on
   activation.
   First slice built (`src/activation.py`, no game-flow wiring yet): `AAConfig` (order mode,
   System 3 default; capital squadrons as one unit or not; recompute trigger; `allow_pass`;
   the band table), `units` / `initiative` / `fleet_mean` / `edge` / `band`, the edge-share
   formula (`pairs`, `edge_share`), `Bag` (draws, the System 3 choice spending a die, extra
   dice, passing) and System 1's `fixed_order` with its tie-breaks. Tests reproduce all nine
   check values, a Monte Carlo of `Bag` matches them within 0.02, and initiative / bands /
   fixed order are checked (`tests/test_activation.py`). Second slice built (`src/aa_round.py`,
   pure logic): `AARoundConfig` (the open items as settings: `phase_order` shoot_first /
   move_first, `launch_phase`, ordnance `first_turn_moves` 1 / `later_moves` 2,
   `brace_in_command_phase`), `ordnance_moves`, `EdgeTracker` (the recompute triggers),
   `phase_units` (shooting dice only for units with guns) and `PhaseScheduler` (one shooting /
   movement phase in any of the three systems: `next()` gives (player, unit) in System 1 or
   (player, None) in the bags, `activated`, `can_decline` / `decline` for passing, the System 3
   choice asked of the edge holder each phase via `choose_first`); a Monte Carlo of the
   scheduler matches `edge_share` (`tests/test_aa_round.py`). Third slice built
   (`src/aa_turn.py`, pure logic): `AATurn` drives a round on top of the TurnController
   (`GameState.turn_system` "igougo" / "aa", `aa_settings` flat AARoundConfig + AAConfig fields
   via `config_from`, `aa_state` round / phase): both fleets' orders cleared at the round start
   (Brace too when it is a command-phase order), turrets reset each phase, a PhaseScheduler per
   shooting / movement phase setting `gs.active_player` to the side activating, `advance` to
   the next phase and round, ordnance cadence (`may_move_ordnance` / `record_ordnance_move`,
   markers carry `aa_round_placed` / `aa_moves`) and `launch_allowed` (`tests/test_aa_turn.py`).
   AI side built (`ai_player`): `aa_command_phase` (every ship's order declared and tested
   before anything moves; `_issue_order` split out of `_move_ship`, `_movement_setup` out of
   `run_movement_phase`), `aa_phase_start`, `aa_move_unit` / `aa_shoot_unit` (one unit, a
   squadron's volley first: `_squadron_volleys(only=)`), `aa_pick_unit` by `aa_unit_value`
   (shooting: the best shot in reach now first; movement: the unit with least in reach first,
   so engaged ships move after seeing the enemy) and `aa_choose_first` (shooting: take it when
   our best shot beats the enemy's; movement: give it away); first forms, judgement, to
   confirm with the owner (`tests/test_aa_ai.py`). Passing built: `aa_decline` (movement:
   decline while the enemy has units left to move; shooting never; judgement, to confirm).
   Boarding locks built: `aa_turn.lock_boarding` (on declaration, AA only) marks the target
   `Ship.aa_locked`; `is_locked` stops the AI moving, firing or launching a boarder / boarded
   ship that round (cleared each round); resolution stays in the end phase. System 1 forcing built
   (`AAConfig.allow_forcing`, off by default, Advanced settings checkbox): `AATurn.force_first`
   (each forcing player spends a re-roll; both: 2D6 + the fleet's best Ld, ties re-rolled),
   `PhaseScheduler.force`; humans are asked at the start of each shooting / movement phase
   (`AAPanelMixin._aa_offer_forcing`); the AI never forces yet. Not yet: a character's
   ship-only re-roll forcing only that ship; locked ships enforced for humans. Rams built:
   in AA a ram that connects is deferred (`aa_turn.defer_ram`: both ships locked, kept in
   `gs.aa_state["pending_rams"]`) and resolved at the start of the end phase
   (`resolve_pending_rams`), for the AI and humans alike; IGOUGO resolves at once (s.12).
   Game window built (`src/aa_panel.py`, `AAPanelMixin` on GamePanel): Advanced settings pick
   the turn system (IGOUGO / AA, before the game starts) and the order system, phase order and
   launch phase; after deployment `_aa_begin` runs `AATurn` (`_aa_step`): command orders, the
   ordnance phases (each side's AI `run_ordnance_phase` with `aa_no_launch` outside the launch
   phase, then `_resolve_ordnance_movement` with the cadence hook `OrdnancePanel.aa_turn`),
   activations one unit at a time (AI by `aa_pick_unit`; a human acts with the usual buttons
   and presses End Phase, the unit being the ship / squadron that moved or fired), the end
   phase for both players. AI activations use the normal AI even at expert (no per-unit
   search yet). `tools/gui_checks/gui_spectator_aa.py <mode> [shoot_first|move_first]` plays
   an AI-vs-AI AA game to game over (all three systems pass, ~75-80s). Brace in AA built: with
   `brace_in_command_phase` (default) there are no reactive Brace prompts
   (`aa_turn.brace_is_reactive`, checked by `CombatPanel._brace_before_attack` and
   `combat.offer_brace`); humans get "Brace for Impact" in the command phase's order dialog and
   the AI declares it there when `brace_value` against the round's `incoming_hits` is positive
   (`_aa_brace_worth_it`). A human activation is limited to one
   unit (`TurnController.aa_allowed`, read by `get_unmoved_ships` / `get_unfired_ships` and
   the Fire dialog; `AAPanelMixin._aa_unit_filter`: any unit not yet activated until one of its
   ships moves or fires, then only that unit); `tools/gui_checks/aa_human_check.py` plays a
   human against the AI through command, launch and activation steps. Not yet: a human
   command phase that only offers orders (the order button is shown; the IGOUGO checks on
   orders still apply).
   Impalers (owner): out of fuel at the start of their owner's turn, so two ordnance moves
   in IGOUGO; in AA they used to get one (launched in the second ordnance phase, removed at
   the next round's start); now two, removed at the start of the first round after their
   second move, never a third (`AATurn.impaler_moves`, `may_move_ordnance`,
   `remove_spent_impalers(keep=)`). Owner (latest, changes the working round): the
   default phase order is now the IGOUGO one with both ordnance phases together, Command,
   Movement, Shooting, Ordnance A, Ordnance B, End (`phase_order` "ordnance_last",
   `aa_round.ROUND_ORDNANCE_LAST`; simpler for players and no penalty on ordnance-heavy
   fleets such as the Dark Eldar); "shoot_first" / "move_first" (the old working round,
   Ordnance A first) stay selectable; launches stay in Ordnance B by default. Owner idea, open (an AA design choice, not built):
   ordnance launched before its parent ship moves (shoot first, or the launch phase before
   movement) lags behind the IGOUGO launch point, so it could get a first-move boost from
   the parent's movement (e.g. the distance the ship moves that round, or its speed).
   Still to do: the experiments (they need the PDF's Appendix B fleets: Imperial Armageddon
   Sector against Eldar Corsair lists, so Eldar fleet lists or hand-built fleets, and a faster
   runner than the ~80s GUI game), the AI forcing activations, the expert AI per unit, a
   character's ship-only re-roll forcing only that ship, locked ships enforced for humans, a
   human command phase offering only orders.

14. Eldar and Necrons (export 13, CHANGES updates 48-49, 51-52): Eldar are built and playable
   (below); Necrons are built and playable too (below, after the Eldar).
   Eldar use the fan MMS v2.0 rules (`bfgxr/rules/09_eldar.md`, replacing XR's Eldar): three
   speeds by the sun (sun / away / abeam) and two moves, holofields ("2+H" shields), Fragile
   (crits on 5+), Natural Spacefarers (+1 Ld, the Eldar column), turrets +1 to hit, their own
   special orders, ordnance and critical hits table (Appendix 3), Kinship and Heroes, the
   Corsair and Craftworld fleet lists. The speeds need a sun direction (Fighting Sunward, To do 6, also has one). Necrons
   (`bfgxr/rules/10_necrons.md`): reactive hulls ("RH 4+"), Deadly Awakening, Without a Trace
   (auto-disengage, firing on own hulks, hulks 4+ Armour), Necron weapons (nightmare field,
   star pulse generator, particle whip, lightning arc, portals), Dynasty upgrades, the Necron
   critical hits table, Monuments and Necron Lords (the commanders are built, see the Obelisk
   ruling), the Harvest and Dynasty fleet lists (attack ratings 4 / 3), planetary defences
   (Tomb Complex, Pylon, Deathseed mines). The AI then needs each faction's play (To do 11 g).
   First Eldar slice built (`src/eldar.py`, pure logic, not wired in yet): `parse_speeds`
   ("10/15/20" = into the sun / away / abeam, the rules' order), `parse_holofield` ("2+H"),
   `sun_aspect` / `speed_for` (reading to confirm: within 45 degrees of straight towards the
   sunward edge is into the sun, within 45 of the opposite away, else abeam, exactly 45
   abeam), `validate_mms_move` (two legs, each a turn on the spot up to the turn angle then a
   move up to that heading's speed, no minimum; Lock On / AAF no turns, AAF +5D6 to one move,
   Come to New Heading one extra turn after the second move, no Burn Retros; reading:
   crippled -5cm on every speed), `mms_end`, holofields (`holofield_gunnery_shift`: one right
   shift, none under 15cm; `holofield_save`: 5+ beyond 30cm, 6+ at 15-30cm, none under 15cm,
   stops the blast marker) and Fragile (`crit_threshold` 5, Ghostships 6)
   (`tests/test_eldar_rules.py`). Catalog slice built (`booklet_ships`): Eldar speed = the
   highest of the three, `eldar_speeds:<sun>/<away>/<abeam>` and `eldar_mms` / `fragile` /
   `holofield` special rules, shields from "N+H", weapons batteries / pulsar / phantom lances /
   torpedoes typed with flags (`eldar_battery`, `pulsar`, `phantom`, `eldar_torpedo`), keel
   launch bays read from the export's unparsed text (`_eldar_bays`; an export gap to report:
   the parser doesn't know the Keel location), Eldar craft types `eldar_fighter` /
   `eldar_bomber` / `vampire_assault_boat` (plain fighter / bomber / assault boat stats so far);
   the non-Eldar catalog is unchanged (diffed). Still unsupported: the five Craftworld ships
   with either/or armament, one with no points cost, and all of them until the rules are wired.
   Combat built (`combat`): holofields' right shift (`get_column_shifts`, not under 15cm) and
   save against lances (`_holofield`, in `resolve_lances`: a saved hit is thwarted), Eldar
   weapons batteries' left shift, pulsars (`_eldar_lance_hits`; reading to confirm: each
   die that hits gives up to two follow-up attacks, at most three hits a die; Lock On re-rolls
   only the first miss), phantom lances (1 hit on 4-5, 2 on 6), Fragile crits on 5+ in
   `apply_damage` (a weapon's own lower crit roll still wins). Not yet: holofields against
   other direct non-gunnery attacks besides lances. Turrets / ordnance built (`ordnance`):
   `turret_hit_on(ship, marker)` gives Eldar turrets +1 to hit and Eldar ordnance (markers
   carry the launcher's rules, `is_eldar_ordnance`) stealth -2 (reading: never worse than
   6+), used against torpedoes, mines and attack craft; Eldar torpedoes re-roll misses. Not yet:
   Eldar bombers re-rolling attack dice, fighters' 4+ save per wave and first interceptions,
   the AI's hazard / strike maths for stealthy ordnance. Movement built: `movement.validate_movement`
   sends Eldar ships to `_validate_eldar` (MMS legs from the commands, `eldar.commands_to_legs`;
   an IGOUGO "move, turn, move" is two legs; speeds by `eldar.sunward_edge()`, registered from
   `GameState.sunward_edge` by the TurnController; no staged moves; blast markers slow them like
   any ship, sign-off answer 58: -5cm from the first touch on that move and the later one,
   `eldar.validate_mms_move(slowed_at=)`). Critical hits built: `tables.ELDAR_CRITICAL_HITS` /
   `crit_table_for` in the crit cascade (keel armament as a weapon slot, infinity circuit -1 Ld,
   holofield destroyed, mast lines no turns, mainsail scarred -5cm each speed per hit, mainsail
   shredded one move). Not yet: Superstructure Damaged's 3+ roll on turning, a second prow crit
   destroying port / starboard weaponry.
   Also built: Eldar AAF +5D6 (`aaf_bonus_dice`), Burn Retros refused
   (`TurnController.issue_special_order`; the AI never values it), clouds don't slow them,
   escorts pass asteroid tests and capital ships re-roll failures, warp rifts at -2 Ld with the
   3+ way home; the AI's MMS moves (`AIPlayer._eldar_moves`: a grid of first turn / length and
   second turn / length, legal by `validate_movement`, scored from the first leg's end; ~135
   moves, ~30ms a ship). Eldar are PLAYABLE now (removed from `UNBUILT_FACTION_RULES`; all 24
   ships now, the either/or ones by required weapon options); AI-vs-AI Eldar against Imperial
   Navy plays to game over in IGOUGO and AA (`tools/gui_checks/gui_spectator_eldar.py
   igougo|aa`). Gaps still open (listed above, plus): Eldar fleet lists (Corsair, Craftworld;
   they play with "No fleet list"), Kinship and Heroes, the Void Dragon, Ghostships, the
   optional Dying Race, the AI's lance values ignoring the holofield save, Come to New Heading's
   extra turn in the AI's MMS moves, the move dialog's MMS help.
   Also still open from the slices above: Eldar bombers re-rolling attack dice, fighters' 4+
   save per wave, holofields against non-lance direct attacks, Superstructure Damaged, a
   second prow crit (the five either/or ships are built, see the session status; a Ghostship
   failing an order isn't limited to moving yet).
   Necrons, first slice built (`src/necrons.py`, pure logic, not wired in yet): reactive
   hulls (`parse_reactive_hull` "RH 4+", `hull_save` 2+ when braced, `armour_when_braced` 4+,
   hulks 4+), no Reload Ordnance but the tomb complex, Deadly Awakening (`starting_alert`:
   1, +2 when the enemy has more points on the table, +1 per hostile special (reading: each,
   max 5); `AlertTracker` +1 per unsaved hit or raid; `AWAKEN_LD` 10 / 9 / 8 / 7 / none;
   `conserving_power` capital ships act crippled but for scoring; awakened ships double VP),
   the inertialess drive (AAF + D6x10cm, a turn per full 20cm, reading), the weapons' core
   (fields only uncrippled and off orders but Lock On, ordnance within 20cm destroyed on 4+
   each, the nightmare field's Ld test, one star pulse roll per ship within 20cm, particle
   whip 6s bypass shields, lightning arcs always "closing", portals halved rounding down and
   free of the hits limit) (`tests/test_necron_rules.py`). Catalog slice built
   (`booklet_ships`): `necron` and `reactive_hull:<n>` rules (no shields), lightning arcs as
   batteries and particle whips as lances with flags (`lightning_arc`, `particle_whip`), star
   pulse generators (`star_pulse`) and portals (`portal`, range and strength) as their own
   weapon types; other factions unchanged (diffed); every Necron ship still unsupported.
   Reactive hulls built: `combat.apply_damage` rolls the save on every hull hit (2+ braced,
   replacing Brace's 4+), and `Ship.armor_for_arc` gives a braced or hulked Necron ship 4+
   Armour. Lightning arcs built: `combat._battery_orientation` (every non-defence target
   closing, in `resolve_batteries` and `expected_hits`), no holofield right shift. Not yet:
   splitting a lightning arc's firepower between arcs, the squadron-volley path. Particle
   whips built: `resolve_lances` records `ShotResult.bypass_hits` (6s, re-rolls included; no
   holofield save on them) and `apply_damage(bypass_hits=)` keeps them off the shields; the AI
   (`_apply_hits_to`), the Fire dialog (a 6th element in its damage entries) and
   `CombatPanel._apply_hits_to_target` pass them on. Critical hits built:
   `tables.NECRON_CRITICAL_HITS` (with `ld_loss`, applied each time and never removed, in
   `roll_critical_hit`'s effects), main capacitors / power flow silencing lightning arcs /
   whips (`weapon_disabled_by_crit`), main drive no turns (`get_max_turns`; Eldar Mast Lines
   now there too), impulse power -5cm (`Ship.effective_speed`), inertialess drive refusing All
   Ahead Full and Necrons refusing Reload Ordnance (`TurnController.issue_special_order`,
   the tomb complex excepted). Not yet: port / starboard relays (target-dependent: weapons
   can't fire at targets in that arc), monument damaged blocking re-rolls and the nightmare
   field. Immunities built: no blast marker slowing (`blast_markers_to_slow`), damage
   (`_blast_marker_damage`) or Under Fire penalty (`do_command_check`), no gas cloud effects,
   solar flare / radiation immunity (`celestial._immune`), repairs on 4+ (`end_phase`).
   Deadly Awakening built: `Ship.is_crippled` includes a Necron capital ship conserving power
   (escorts never; `Ship.damage_crippled` is the damage-only check, which `victory_points`
   now uses, so scoring ignores power conservation); `GameState.necron_alert` {player: level}
   starts at `necrons.starting_alert` (points on the table) and rises in `apply_damage` by each
   unsaved hit from a roll (reading: per hit, max 5); `TurnController._necron_awakening` at
   the start of each Necron movement phase awakens ships meeting the threshold (Ld, +1 for
   Enemy Contacts), marking `necron_awake`; awakened ships and their hulks score double
   (`victory_points`). Not yet: reinforcements arriving awake, conserving ships phasing out
   when hulked, the +1 per hostile Space Hulk / Planet Killer / Blackstone. Without a Trace
   built: `disengage.attempt_disengage` / `squadron_disengage_test` let Necron ships vanish
   with no test; the AI's `disengage_gain` uses a pass chance of 1. Not yet: firing at their
   own hulks after a target priority check. Inertialess drive built: `resolve_aaf_speed` /
   `squadron_aaf_bonuses` roll D6 x 10cm for Necrons, `get_max_turns` allows turns on AAF and
   `validate_movement` needs 20cm before each (reading); the AI expects +35cm. Star pulse
   generator built: `combat.resolve_star_pulse` (one roll per non-Necron ship within 20cm vs
   its nearest Armour, a normal hit each (reading: shields apply), enemy ordnance within 20cm
   destroyed on 4+ each; not crippled / conserving or on orders but Lock On); fired by the AI
   whenever a target is in reach and from the Fire dialog ("any target"). Portals built:
   `hit_and_run.portal_weapon` / `portal_raid_count` (the profile's strength halved for
   crippling incl. power conservation and for AAF / Burn Retros / Come to New Heading / Brace,
   rounding down) and `check_teleport_eligibility` (portal range, shields down, no hits limit,
   crippled / orders allowed; escorts (the Jackal) only against ships of 6 starting hits or
   less, reading); `resolve_teleport_attack` makes that many raids; same toggles as
   teleports (reading: Remastered says portals aren't teleports in the normal manner). Not
   yet: Bloodswarm Nanoscarabs (+1, Dynasty). Necrons are PLAYABLE now (off
   `UNBUILT_FACTION_RULES`; the six mobile ships; ground defences and Deathseed mines stay
   unsupported for their own reasons); AI-vs-AI Necrons against Imperial Navy plays to game
   over in IGOUGO and AA (`tools/gui_checks/gui_spectator_necron.py igougo|aa`). Gaps still
   open: the nightmare field (no profile has one), lightning arcs splitting fire between
   arcs, port / starboard relay crits, monument damaged, firing on own hulks, reinforcements
   awake, phasing out when hulked as conserving, the ground defences / Deathseed / their
   craft, Dynasty upgrades, the Reaper / Shroud / Dirge special rules, the Harvest and Dynasty
   fleet lists, the AI's Necron play (it values guns as usual and never plans around power
   conservation or alert levels). Next (old list, now partly done): the rest of
   the combat / movement / end-phase wiring (the nightmare field (no profile carries one; a
   Dynasty / Monument item), star pulse generator and portals as actions, power conservation and awakening in the turn, the inertialess AAF), the tomb
   complex / pylon / Deathseed rules and their craft, the Necron crit table, Without a
   Trace (auto-disengage, firing at own hulks), the AI, then the Eldar gaps above.
   Eldar bombers (2026-12-03): "may re-roll the attack run dice" (MMS p.4) read as their
   number of attacks, as s.27 calls bombers "able to re-roll their number of attacks"
   (4 attacks instead of 3 when a fighter suppresses, XR mode; Remastered mode: the re-roll
   only). Engine: `ordnance._bomber_attack_reroll` (bombers with the launcher's `eldar_mms`
   rule; the second roll stands; a human owner is asked through `GameState.bomber_reroll_hook`
   with "Auto"); the AI and "Auto" re-roll when a fresh D6 is worth more expected VP
   (`waves.best_bomber_reroll`: `bomber_attacks_vp` over the attack counts, a VP tie broken
   by attacks). The AI's values count it (`waves.bombers_reroll`: `wave_split_value(b_reroll=)`,
   `best_wave_split` / `plan_wave_against`, `bomber_squadron_value(reroll=)`, strikes, carrier
   threat, anticipated CAP, the formation value) (`tests/test_eldar_ordnance.py`). Dropped
   from the open list: Superstructure Damaged's 3+ turning roll and the second prow crit were
   the old MMS table, replaced by XR's (update 62, built); stealth in the AI's hazard / strike
   maths was already built (`_turret_kills`, `craft_turret_p`).
   Eldar fighters (2026-12-03, owner confirmed the MMS text; Dark Eldar Raptors too, owner
   ruling): a 4+ save against each enemy wave met (`ordnance.resilient_save_roll`,
   `OrdnanceMarker.saved_vs`), a fighter that survives by its save going behind its wave's
   other fighters (`rotate_saved_fighter`, also in CAP interceptions); docs/RULINGS.md.
   Holofields checked against the MMS text (2026-12-03): already matching; the only other
   direct non-gunnery attacks (Tyranid contact weapons) are under 15cm, so nothing to build.
   Also 2026-12-03: Necron Power Relays Damaged (results 2 / 3): lightning arcs and particle
   whips can't fire at targets in that arc (`combat.relays_block` inside
   `check_weapon_in_arc`, so the Fire dialog, the AI and its estimates all follow; the dialogs'
   own arc checks now use it); Monument Damaged needed nothing more (update 62: it counts as
   the commander's death, so its re-rolls are lost; the nightmare field was already blocked).
   Escalating Threat: the starting alert counts hostile Space Hulks, Proteus Hive Ships, the
   Planet Killer and Activated Blackstone Fortresses (`necrons.hostile_specials`), and is set
   by one helper (`necrons.raise_alert`) wherever it is first needed (fix: a hit before the
   Necrons' first movement phase started the count at 1, losing the +2 / specials). Eldar
   Kinship: reserves 2:1 with a Hero in the fleet (`reserve_ratio_with`, both Eldar lists).
   To do 14's open list rewritten from an audit of the code.
   Ghostships failing a special order may only move in the following turn (docs/RULINGS.md,
   "Ghostships failing a special order"): `eldar.ghost_*`, `scenarios.cannot_attack` gating
   the Fire dialog, launches, the AI's fire and launches and `get_unfired_ships`; the AI's
   `ghost_fail_cost` in its order and Brace choices. Also: alternate activation now counts
   down nightmare-struck (and held) ships at each round's end (it had no countdown).
   The AI's MMS moves use Come to New Heading's extra turn after the second move
   (`AIPlayer._eldar_moves`, legal by `validate_movement`).
   The Seer Council's Foresight (owner ruling on "re-roll criticals"; docs/RULINGS.md):
   `eldar.use_foresight` from `combat._apply_damage`, `GameState.foresight_hook`, the AI by
   `brace_value(p_pass=1.0)`.
   Necrons (2026-12-03): conserving ships phase out instead of becoming hulks; reinforcements
   after the first game turn arrive awake; players may fire on their own Necron hulks after a
   target priority test; friendly hits don't raise the alert (docs/RULINGS.md, "Necron
   readings").
   Lightning arcs: the closest valid target in each of a multi-arc lightning arc's arcs needs
   no target priority test (`necrons.lightning_arc_free`, Fire dialog and AI).
   A weapon's firepower split between targets for the AI and forced splits: `fire_weapons(
   pools=)` (recorded, replayed) and `actions.fire_split`; Reciprocating Tesla Pylons
   (`necrons.tesla_plan`, the Fire dialog's `_fire_tesla`, `tools/gui_checks/
   tesla_fire_check.py`); the AI's lightning arc split by expected VP (`_lightning_plan`).
   Tesla Pylons in the AI's estimates (`necrons.tesla_share_weapon` in `mount_hits` /
   `weapon_hit_pmf`); never pooled in squadron volleys (AI and both squadron dialogs); the AI
   shooting its own Necron hulks (`_hulk_shot`, the test in `_enforce_target_priority`).
   Mechanicus ships may also fire on friendly Mechanicus hulks (Sacred Technology); no other
   faction may fire on its own hulks (`necrons.own_hulks_for`).
   The AI's disengage value (every faction): leaving counts the extra damage the rest of
   the fleet takes when the enemy's guns switch to it (`ai_hazards.shifted_fire_loss`);
   seeded Necron game 242-8 -> 445-38 VP, the default game's result unchanged.
   An escort's move off the table edge is valued as its whole squadron leaving (the rest
   must try to disengage, s.37), not that escort alone (`_off_table_score`).
   The optional Eldar Dying Race (docs/RULINGS.md, "Eldar Dying Race"; `tests/
   test_dying_race.py`). The Tomb Complex's craft and the Pylon moved to To do 5, the Harvest
   Monument's placement to To do 29.
   The move dialog's MMS help (`eldar.mms_help`: the two moves, the ship's three speeds and
   its current one by the sun, the order's limits), checked in the real dialog under xvfb.
   The AI values an awakened Necron capital ship at its double VP (`ai_hazards.ship_value`,
   the expert search's `SimShip.points_value`), as a target and as its own.

15. Rules bugs found by the code review (`docs/CODE_REVIEW_PLAN.md` section 3). Done
   (`tests/test_review_fixes.py`):
   - raid and boarding crits share `combat.apply_crit_effects` with `roll_critical_hit`
     (Bridge Smashed -3 Ld / Demiurg, Necron `ld_loss`, Infinity Circuit, Holofield; raids
     on Necrons and Eldar hit those results);
   - `raid_crit_preview` / `describe_raid_result` use the engine's cascade on the target's
     own table; the cascade's log no longer raises on a gap in a sparse table;
   - `optional_rules.set_sunward` passes the edge to `eldar` (in-game changes left Eldar
     speeds stale);
   - the daemon mine D6 goes through `DiceRoller` (`move_ordnance(..., dice)`); marker ids
     come from `GameState.next_serial` (random 0-9999 could collide);
   - `Ship.has_armament_slot` uses `weapon_in_crit_slot`, so a crit that would disable
     nothing cascades (a dorsal L/F/R weapon counted as a prow slot);
   - Meteor Storm reducing a ship to 0 (owner ruling): it is deployed as usual and rolls on
     the Catastrophic Damage table where it stands once deployment is finished, before the
     first turn, so a blast can reach every ship (`subplots.deployed_wrecks`, the
     `catastrophic_on_deploy` rule, from `GamePanel._begin_turn1`); `add_fire_crits` appends
     to the stored list;
   - `GameState.save` writes every field; `clear_transient` drops underscore scratch on
     restore, snapshot load and phase undo;
   - AI values: `combat.expected_hits` averages over a random value's outcomes
     (`dice_distribution`, `dice_value_mean`); `_brace_hull_hits` uses it; `shot_vp` credits
     crits on 4+ (`CRIT_VP_PER_HIT` 1.0, judgement);
   - docstrings: zzapp gunz, `weapon_fire_pool`, optional_rules' spill-over, scenario modes,
     the repair priority list.
   Not changed, on purpose (owner, confirmed): a random direct-fire weapon's firepower is
   rolled after the target is chosen and after it may brace, so the AI doesn't re-pick after
   the roll; every firing path checked (Fire dialog, combined squadron fire, AI). Random
   ordnance strength is known once the salvo is on the table: the AI values ordnance in
   flight at the marker's rolled strength (`marker_hits`); the Kustom Kannon "stale copy" in AI shooting was never written
   back (kept in step anyway). Left: `optional_rules.set_ship_source` binding the live
   state (harmless while the expert's sim doesn't use a GameState; revisit in To do 18),
   Fleet Engagement's AI formation pick by `random` (an AI choice: seeded with the AI's
   choices in To do 17), the "0.35 per point" estimates (replaced by the Gunnery table, To do 30).
16. Performance and a headless runner (plan section 2). Done so far:
   - `ai_hazards.ship_bracket_hits` cached by both ships' state;
   - shallow `dataclasses.replace` copies for the AI's trial positions and
     `ship_bracket_raw`;
   - `Ship.to_dict` copies plain data without `asdict`'s checks, and `Ship.from_dict` fills
     a complete dict directly (it shares lists exactly as `cls(**d)` did);
   - `models.ship_copy` replaces `dataclasses.replace` for the AI's trial positions (a
     shallow copy of the fields, no `__init__`; the same result);
   - `GameState.ships_snapshot()`: a read-only scope (each ship's move planning and the
     order values that score moves, `ai_player._scored_on_snapshot`) inside which
     `get_ships()` reuses one set of copies; `update_ship` / `add_ship` / replacing
     `ships` drop it; it belongs to the thread that opened it (the expert search runs on
     a worker); `BFG_SNAPSHOT_CHECK=1` checks on exit that no copy was changed (the suite
     and 8 games pass with it on; `tests/test_perf_snapshot.py`);
   - result: an AI movement phase (4 v 4) 0.85s -> 0.28s cold, the test suite 8.3s -> ~5.5s.
   Headless runner built: `tools/headless_runner.py` (under `xvfb-run`). It plays many
   AI-vs-AI games in parallel processes, the real GamePanel in fast mode (`BFG_FAST`,
   `GamePanel._pace`: no pacing pauses; the board isn't drawn), and reports each game
   (winner, VP, turns, seconds, a hash of the final state; `BFG_DUMP_STATE=<prefix>` writes
   the state), win rates, the mean VP margin and games per hour.
   - Measured: ~655 games an hour on 4 cores (the old demo fleets, 12 player turns, ~20s a
     game; ~400 before the snapshot).
   - Repeatable: with `PYTHONHASHSEED=0` and the normal AI, a seed gives the same game down
     to the final state hash (wave and torpedo ids now come from `GameState.next_serial`,
     not `uuid`); the expert's time budget still varies its search. The speed-ups were
     checked this way: 8 seeded games gave the same winners, VP and turns before and after.
   - The demo Navy fleet beat the demo Tau fleet in 7 of 8 games in IGOUGO: a matchup worth
     a look in To do 13's experiments.
   Profile now flat (no function above ~7% of a movement phase; the rest is the bracket
   cache's cold first phase, arcs, crit checks and local imports): further gains need To
   do 18's structure. Dropped: one hits matrix for the focus loops (they run twice a phase).
   Done since: the runner without a display (`--no-display`, To do 18's GameFlow) and a
   repeatable expert (the search is cut by a node budget, `NODE_BUDGET_FOR`, To do 34).
17. Recording and replay (plan section 6): a game seed and every roll saved in order;
   structured events for every decision (move commands, orders, weapon / target, launches,
   craft orders, brace, re-rolls, prompts) recorded at the engine API for humans and the AI
   alike; complete snapshots (from `fields()`); replay = start state + seed + events, checked
   against the snapshots (a determinism test); a viewer stepping through a game. The records
   are also To do 12's training data and To do 20's cross-check.
   First slice built (seeded, recorded dice): `dice.DiceSource`, one seeded generator behind
   every `DiceRoller` (`current_source` / `set_source` / `start_game_dice`, started from
   `GameState.game_seed` in `main.py` and the headless runner), recording every roll in order
   (kind, count, values, description, "auto" or "manual" for dice a player typed); replay
   (`DiceSource(replay=record)`) feeds the record back whatever the roller's mode, never asks,
   and raises `ReplayDivergence` at the first roll of another kind or count. A player's own
   real-life dice are therefore replayed exactly: the record, not the seed, is the game. Random
   directions are dice rolls (`roll_direction`: scatter, warp rift reposition). Non-dice
   randomness (the AI's random choices, cosmetic blast marker headings) uses
   `rng.game_random(gs)`: a fresh generator from the seed, a stream name and
   `GameState.rng_counter`, so it repeats and survives save / load / undo. Saves write
   `dice.json` (seed, generator state, record); loading carries the dice on. Checks:
   `tests/test_recording.py` (one seed one game; the record replays it under another seed;
   divergence; manual rolls), `tools/headless_runner.py --replay-check` (each game replayed
   from its record through the real game window gives the same final state: 4 of 4 IGOUGO,
   2 of 2 alternate activation, whose bag and dice-off now draw from the recorded dice,
   `dice.RecordedRandom`).
   Second slice built: decision events (`src/recorder.py`): every decision is recorded where
   the engine acts on it, humans and the AI alike (`recorder.logged` wrappers bound to each
   function's signature, plus explicit calls): move (path and end position, so a drag-move
   and the AI's commands record the same way), order (one ship or a squadron, passed),
   fire (batteries, lances, nova cannon, squadron volleys: weapon, target, hits), launch
   (torpedoes, attack craft, mines, torpedo bombers), brace, reroll, board, teleport, ram,
   disengage, and every "Auto (best)" prompt's answer (`choice_dialog.choose`). Each carries
   the turn, phase, active player and the dice position (`roll`: rolls recorded so far).
   Started with the dice (`main.py`, the runner); saved as `events.json`, carried on by a
   load; a broken extractor fails the tests (`BFG_RECORD_STRICT`, set in conftest), never a
   game. Complete snapshots: `GameState.to_snapshot` / `restore_snapshot` (every field), and
   the turn-start snapshots keep them with the dice and event positions, so a replay can
   start at any turn; older snapshot files load as before. Checks (`tests/test_recording.py`):
   the same events from one seed and from the replayed record; a snapshot brings back
   scenario, sub-plot and counter state; seeded games unchanged by recording (same hashes).
   Still to do: the viewer stepping through a game (snapshots + events + the text log),
   `map_maker`'s terrain randomness (part of the start state for now). Human-seat replay was
   added to the golden set under To do 21 (2026-12-11).
18. Code structure (plan section 4; pure refactors, no behaviour change, tests unchanged;
   checked by `tools/refactor_check.sh`: 16 seeded AI-vs-AI games, Navy v Tau in both turn
   systems and Space Marines v Orks, whose final-state hashes a refactor must not change).
   First slice built, the game flow's questions out of Tk: `src/prompts.py`; every question
   asked of a player during play goes through `ctx.prompt` (`choose`, `yes_no`, `number`,
   `pick_many`, `notify`): `Prompter` answers with the best choice and needs no window
   (headless, AI seats, tests; the default on `GameContext`), `TkPrompter` shows the dialogs
   (GamePanel; it calls `choice_dialog.choose` / `yes_no` and Tk's boxes at call time, so the
   GUI checks' patches still apply), `ReplayPrompter` answers from the recorded events (To
   do 17; `ReplayDivergence` at a mismatch). Converted: GamePanel's hooks (first turn,
   Tzeentch, Undivided, re-rolls, Fleet Engagement, reserves, low orbit, overcharge,
   assault, sub-plots, the disengage re-roll), Brace (combat panel), order re-rolls,
   alternate activation's initiative / forcing, teleports and their brace, the torpedo
   bomber target, ram and boarding declarations, raid brace, guided / boarding torpedo
   turns and control, multi-role attack mode, the repair chooser (now with "Auto (best)",
   the AI's repair pick), the artefact notice. Every answer is recorded once, as a "prompt"
   event (`recorder`). Left as plain dialogs: window conveniences (deployment auto-place,
   the movement / shooting phase reminders, settings, saves). The 16 games unchanged.
   Second slice built, the turn flow out of the window: `src/game_flow.py`, `GameFlow` (the
   decision hooks, the first turn, `_end_phase`, the AI's phases, the end phase, game over /
   scenario ends, the network sync, plus alternate activation's `AAPanelMixin`), moved
   unchanged from GamePanel; it knows the screen only through `_update_phase_display`,
   `_show_game_over_dialog`, `_show_victory_points` and `_disengage_dialog`, asks through
   `ctx.prompt` and schedules with `self.root.after`. `GamePanel(GameFlow)` adds the widgets
   (and keeps `_start_game`, which opens deployment). `src/headless_game.py`: `HeadlessGame`
   runs the same flow with no window (`HeadlessContext`: the log as a list, a board that
   ignores drawing; `QueueRoot`: `after` as a queue in virtual time), and `src/tk_compat.py`
   lets the flow and panels import on a Python without tkinter. `tools/headless_runner.py
   --no-display` plays that way (no xvfb, no Tk): all 16 refactor-check games give the same
   final states as the window, and `tests/test_headless_game.py` plays one to game over and
   replays it from its record. Third slice, the action layer (item 7, and To do 17's human
   replay): a human action goes through window code that calls several engine functions in
   turn, so it is replayed by making each kind of action one engine function used by the
   window, the AI and a replay (`src/actions.py`), recording one "act" event with its exact
   inputs. Built: moves, `actions.apply_move` (the move, the ordnance it touched, the
   terrain tests, the staged-move count; it records the exact `MovementResult`, floats
   unrounded, `result_from` rebuilds it), used by the AI and all six human move paths (the
   move dialog, its squadron move, drag, M quick move, spacebar min-move all). Fixed on the
   way: the M quick move and spacebar min-move skipped the asteroid / warp rift / cloud tests
   (`tests/test_actions.py`). Found, not yet changed (it changes AI play): the AI's ships
   meet the ordnance they moved into only after the whole AI movement phase, a human's
   after each move (s.15: each ship's move is resolved as it is made), so two AI ships
   moving through one salvo both face it whole. Movement phase replay built: the recorder
   notes each event's call depth (a replay repeats depth 0 only; calls inside a recorded
   call happen again by themselves) and whether a player made it or the game flow did
   (`recorder.flow()` around GameFlow's own steps: the first turn, `_end_phase`, resolving
   the ordnance ships moved into, the AI's end phase; events inside are `seat: False`).
   New actions shared by the AI and the window: `declare_ram`, `resolve_declared_ram` (and
   `resolve_kill`, the one catastrophic-roll check), `declare_boarding`; recorded engine
   calls replayed as they are: special orders and their re-rolls (`order`, `order_reroll`),
   All Ahead Full speed rolls (`aaf`), `mark_moved`, disengage tests. Decisions inside an
   action ask `ctx.prompt.pick_ship` (the ram, boarding and teleport targets, the AA forcing
   pick; recorded and replayed); picking the ship to act with stays window navigation
   (`ctx.pick_ship`). `src/replay.py`: `ReplaySeat` plays a phase from the player's
   recorded depth-0 seat events (`actions.replay_event`, `ReplayDivergence` on a kind it
   can't replay or a result that differs); `HeadlessGame(replay_events=, replay_phases=)`.
   Checked: games with every movement phase replayed from the record and the rest played by
   the AI end in exactly the same state (`tests/test_headless_game.py`; Navy v Tau and Orks v
   Space Marines with ramming and boarding on); ram / boarding declarations replay
   (`tests/test_actions.py`); the 16 games unchanged. Shooting built: each AI attack is one
   action that fixes the firepower, rolls and applies the hits (`actions.fire_weapons`:
   batteries of one gunnery type as one roll, a lance, at a ship or its squadron;
   `fire_siege_cannons`, `fire_squadron_volley`, `fire_nova_cannon`, `fire_area_weapon` (star
   pulse, Armageddon Gun), `fire_at_marker`; `apply_hits` for every application, the AI's
   `_apply_hits_to` delegating), Brace before an attack (`declare_brace`, used by
   `CombatPanel._brace_before_attack`) and a ship done firing (`mark_fired`); the 16 games
   unchanged. The Fire dialog's volley moved out of the window into `src/fire_volley.py`
   (`FireVolley`, the same code: target priority, Brace per kind, s.13 groups, lances, nova
   cannon, hits per kind, weapons used) and runs as one recorded action, `actions.fire_volley`
   (orders [weapon, target, firepower], the s.13 "together" choice and what the dialog was
   opened with). Shooting phases replay (`tests/test_headless_game.py`), and a Fire dialog
   volley replays (`tests/test_actions.py`). Fixed on the way: the AI's Nova Cannon misses
   placed no blast marker (s.14; the dialog did), now `fire_nova_cannon` places it. Found,
   not changed: the AI's squadron volleys after the first use the markers from when the
   phase's volleys were planned, not those the earlier volley placed (s.11 says at once; kept
   for the pure refactor). The other shooting dialogs are actions too, their rules out of
   the window: Combine Squadron Fire (`actions.fire_combined`, the aspect choices recorded),
   Fire at Squadron (`fire_at_squadron_ships`) and Fire at Ordnance (`shoot_ordnance`, the
   ordnance-only target priority test inside); every human shooting path is now one recorded
   action (`tests/test_actions.py`). The AI's ordnance phase built the same way: steering a
   turning salvo (`actions.steer_salvo`), torpedo bombers' salvos (`fire_bomber_salvo`),
   torpedo launches with their planned target (`launch_salvo`), mines (`lay_ship_mines`),
   recalls (`recall`), the bays' launch roll (`roll_bays`), craft launches incl. CAP
   (`launch_craft`), waves (`form_craft_wave`) and craft targets (`set_craft_target`); and
   the AI's target priority test is an action too (`target_priority_test`, the re-roll
   choice recorded); ordnance phases replay (`tests/test_headless_game.py`, carriers and
   torpedo ships). The human ordnance dialogs too, their rules out of the window: torpedo
   launches with splits (`launch_torpedo_volley`), bay launches incl. CAP, lone fighters and
   waves (`launch_bays`), combined squadron launches (`combined_torpedo_launch`,
   `combined_craft_launch`), mines, recalls, torpedo bombers, craft orders and wave splits
   (`set_craft_target`, `split_craft`), Tau missile moves (`move_tau_missile`); every
   ordnance GUI check passes and a human launch replays (`tests/test_actions.py`). Owner:
   every ordnance type of every faction must work: `tests/test_ordnance_coverage.py` sweeps
   every playable ship with torpedoes, bays or mine launchers, and every option that changes
   them (27), through every load (9 torpedo kinds incl. boarding / guided / inferno and
   every bought / rolled type), every craft type (17, CAP for fighters), mines and torpedo
   bombers' / Tiger Sharks' salvos the turn after, plus the AI's own ordnance phase for each
   ship and option: launched, moved and resolved against an enemy ship, recorded and
   replayed to the same state, and each faction's ordnance engaging the enemy (~4,600 cases
   with BFG_SWEEP=1, a sample per faction / kind / load by default). Fixed on the way: the
   AI's threat cache (`ai_hazards.ship_threat_vp`) was keyed on `id(gs)`, so a new game
   could read an old one's values (Python reuses ids) and enemy moves never refreshed it;
   now kept on the game (`gs._threat_cache`) and keyed by the ship's state and guns and
   every enemy's position and state; the bracket cache's key now includes the weapons and
   order, not just their count (both change AI play slightly: the 16-game baseline was
   regenerated). End phase built: its players' decisions are each one recorded choice,
   made through one path for the AI, a human and a replay (`GameFlow._end_choice`, an
   `end_choice` event {what, ship, by, target, answer}, seat True inside the flow via
   `recorder.seat()`; a replay hands them back in order, `replay.EndChoices`,
   `ReplayDivergence` on a mismatch): "teleport" (the attacker's player: a target or none),
   "raid_brace" (the target's player, after the turrets fire, s.31) and "repair" (the ship's
   player: the crits to repair). Boarding resolution, fires and blast marker removal have no
   player decision and stay the flow's. The human and AI end phases are now one
   (`_resolve_end_phase`); fixed on the way: in a human's end phase the AI's ships' repair
   choices went to the human's dialog, and damage control now rolls for the active player's
   ships first (s.36). Checked: Space Marines v Orks with boarding, teleports, raids and
   rams, every phase replayed from the record, the same game (`tests/test_headless_game.py`,
   repairs, a teleport and its brace among the decisions); a recorded repair choice the AI
   wouldn't make replays (`tests/test_end_phase_replay.py`). Next: alternate activation's
   per-unit phases; a human-vs-AI game now replays in full with each seat's recorded AI /
   human configuration (To do 21, 2026-12-11).
   Plan items:
   special-rule tag constants and a test that every tag checked is produced (reverse
   catalog-to-engine references are now covered by `tests/test_special_rule_tags.py`; ten
   unreferenced option tags remain listed there pending clarification; tag constants remain);
   crit entries carrying their effects (table-driven Leadership losses, lost-rule
   removal, commander slaying and Bridge Smashed's conditional Demiurg effect, 2026-12-11);
   `crit_table_for` now uses an ordered
   tag-to-table dispatch and retains its prior tag precedence (2026-12-11); one `order_allowed`
   (Eldar MMS and Necron restrictions
   now share `src/order_rules.py`; controller errors retain their prior text, 2026-12-11);
   one effective launch strength /
   fire pool (ordnance launch previews now use the engine's launch helpers; asteroid-field
   fire now reaches the engine unhalved to avoid applying that modifier twice); a `ScenarioDef`
   registry replacing the scenario-mode
   ladders; `ai_player.py` split (movement, scenario terms, orders, shooting, ordnance, AA)
   with `_move_score` recording ordered score terms and move-score conversions moved to
   `ai_move_score.py` (2026-12-11); one `mount_expected_hits` helper replacing the
   0.35 copies (done as `ai_hazards.battery_hits` / `_gun_hits`, To do 30); `ai/weights.py` for every judgement weight; rules out
   of the UI (squadron limits already live in `squadrons.py`; campaign hull repair is now shared
   with `campaign.py`, 2026-12-11); the long functions
   (`_resolve_ship_contacts` now delegates optional blast-marker / Miasma losses to
   `_remove_blast_contact_ordnance`, turret defence choices to `_choose_turret_defence`,
   attack-craft waves to `_resolve_attack_craft_waves`, and torpedo contacts to
   `_resolve_torpedo_contact`, bomber attacks to `_resolve_bomber_contact`, and minefield
   contacts to `_resolve_mine_field_contact` and assault boats to
   `_resolve_assault_boat_contact`, 2026-12-11; `_apply_damage`
   delegates shield / bypass
   resolution to `_resolve_shield_hits`, defensive saves to `_resolve_damage_saves`, hulk
   handling to `_apply_hulk_damage`, and ship hull hits / criticals / crippling to
   `_apply_ship_hull_damage`;
   `validate_movement` delegates its early special-move sequence checks to
   `_special_move_sequence_error` and final distance constraints to
   `_validate_movement_distance`, turn finalization to `_finalize_turn`, and turn-start checks
   to `_turn_start_error`, 2026-12-11; `setup_scenario`).
19. Dark Eldar and Tyranids (export 14, listed but unsupported, `UNBUILT_FACTION_RULES`).
   Dark Eldar (`bfgxr/rules/08_dark-eldar.md`): +1 Ld (the Eldar column), no minimum speed or
   turning distance, auto-pass Come to New Heading, shadowfields (a right shift, tracking
   marks, a 2+ save vs lances and ordnance getting worse per mark, ram +2D6, nova +1D6
   scatter), weapons batteries' left shift, phantom lances (exists), flickerfields (turrets
   +2 to hit), Raptors 4+ resilient, plasma torpedoes re-rolling misses, leech torpedoes,
   Impalers, the Mimic Engine, Slave-Taking, Insatiable Greed, Pain Frenzy, Spectral Plating,
   Incubi / Wych Cults / Haemonculi, the Dark Eldar crit table (Appendix 3), Kabal Variants
   (one required per ship), the Raiders fleet list (Dread Archon, Dracons), the Tormentor
   Spire. Catalog today: speeds / armour / batteries parse; the Spire's torpedoes and Impaler
   bay don't. Tyranids (`13_tyranids.md`): Instinctive Behaviour, synapse, spore clouds,
   weapon configurations; no Ld roll.
   Owner (latest): "try to get the other factions playable": Dark Eldar first, then
   Tyranids, then the gaps blocking the owner's other fleets (`docs/OWNER_FLEETS.md`:
   Tau Protector, Orks, Necrons, Eldar). Playable today: Dark Eldar 0 / 7, Tyranids 0 / 9
   (both greyed out by `booklet_ships.UNBUILT_FACTION_RULES`); the rest mostly playable.
   Dark Eldar plan (read `bfgxr/rules/08_dark-eldar.md` and Appendix 3's Dark Eldar table;
   slice 1 built, `tests/test_dark_eldar_catalog.py`: the Raiders list is
   `dark_eldar_raiders` with `escorts_per_capital`; the Kabal Variant check is the
   `required_group:` restriction; leech crits via `combat.add_thrusters_crits`; slice 2
   built too, `src/dark_eldar.py`, `tests/test_dark_eldar_rules.py`: shadowfields with
   `Ship.tracking_marks` placed by `apply_damage(gunnery=True)`, saves vs lances /
   ordnance / ordnance raids, ram +2D6, nova +1D6, de_battery / de_phantom, flickerfields,
   movement, Spectral Plating, `tables.DARK_ELDAR_CRITICAL_HITS`; not yet Superstructure
   Damaged's turn roll; slice 3 built, `tests/test_dark_eldar_special.py`: Impalers,
   Pain Frenzy, Incubi / Wych Cult, slave-taking (`GameState.slave_vp`), Insatiable Greed;
   Dark Eldar are PLAYABLE (not the Tormentor Spire; no Mimic Engine yet); details in
   docs/HANDOFF.md item 00), in slices, each with tests, following how the Eldar were wired:
   1. Catalog and fleet building: `booklet_ships.convert_row` gives Dark Eldar ships
      `dark_eldar` and `shadowfield` rules (shields 0; Ld already on the Eldar column, the
      +1), weapon flags like `_ELDAR_WEAPON_FLAGS` (`de_battery`: left shift; `de_phantom`:
      1 hit on a 4, 2 on 5+, NOT the Eldar 4-5 / 6); Kabal Variants as options, exactly one
      per Mortalis / Torture / Succubus / Corsair / Subjugation (a "required group" check in
      `booklet_options.ship_option_errors`); craft in `ordnance.CRAFT_STATS`: Raptor (fighter
      30cm, 4+ resilient), Razorwing (bomber 20cm), Slavebringer (assault boat 30cm),
      Voidraven (torpedo bomber 20cm, plasma salvo); torpedoes: plasma = standard that
      re-roll misses (extend the Eldar re-roll in `resolve_torpedo_attack`), leech (a new
      `EXTRA_TORPEDO_TYPES` kind: each hit a Thrusters Damaged crit, no damage), boarding;
      the Impaler bay as its own weapon type; Raiders fleet list in
      `fleet_list_data_other` (Dread Archon +2 Ld 50, re-rolls 25 / 50 / 100; up to three
      Dracons +1 Ld 25; Mortalis one per three cruisers; at least three escorts per capital
      ship, squadrons 2-6; one of Wych Cult 15 / Incubi 20 / Haemonculi 25 per capital ship).
   2. Combat / movement: shadowfields (one right shift vs gunnery; a tracking mark per
      attacking ship or squadron that hits, to the end of the turn; a 2+ save vs lance and
      ordnance hits and raids, +1 per mark, max 6+: best in `_apply_damage`, which already
      handles Brace / Necron saves, given the attack kind; ram tests +2D6; nova +1D6
      scatter), flickerfields (`ordnance.turret_hit_on` +2 vs Dark Eldar ordnance but
      mines, max 6+; markers carry the launcher's rules), movement (no minimum move, no
      turning distance, Come to New Heading passes automatically; `movement.
      validate_movement`, `get_effective_speed`, `do_command_check`), Spectral Plating (no
      blast marker / gas cloud damage), the crit table (`tables.crit_table_for`; Appendix 3:
      control circuit, keel / prow armament, graviton harness, bladevanes, superstructure,
      thrusters, commanders slain, shadowfield generators, hull breach, bulkhead).
   3. Special rules: Impalers (capacity limited like bays, removed at the start of the
      owner's turn, 4+ resilient; on contact a D6: 1 nothing, else two raids or one crit,
      +1 damage if the D6 >= the target's Armour), Pain Frenzy (+1 boarding crew, +1 raids,
      re-roll raids / boarding crits vs crippled ships), slave-taking (forgo a raid for +5
      VP, an Impaler D6x5; boarding +5 VP a hit, +100 for Bridge Smashed), Insatiable Greed
      (an uncrippled ship disengaging counts destroyed unless the fleet has 25% of its value
      in VP), the Mimic Engine (a 15cm move after deployment; untargetable beyond 30cm in the
      first game turn until it attacks; none against Necrons / Tyranids), Wych / Incubi /
      Haemonculi effects, the Tormentor Spire (own crit table, night shields, docking,
      webway reserves). Then the AI (shadowfield saves in its hit values) and the owner's
      Dark Eldar fleet as a file (Succubus Burning Scale + Voidravens 170, 6 Corsairs with
      Impalers, 4 Subjugations with torpedoes, 5 with batteries, Archon + 2 re-rolls: 990).
   Tyranid plan (read `bfgxr/rules/13_tyranids.md`, 317 lines, and Appendix 3's
   Tyranid table), slices like the Dark Eldar's, each with tests. Slice 1 BUILT
   (`src/tyranids.py`, `tests/test_tyranid_catalog.py`): Tyranid rules / fixed Ld
   (synapse creatures their own, others the nominal 7, no table), shields = spore cysts
   (`spore_cloud`), the Proteus's raw armament, weapons (`pyro_acid` batteries,
   `bio_plasma` lances, `feeder_tendrils` / `massive_claws` contact weapons with Strength,
   excretion ducts as `hull_borer` boarding torpedoes 20cm, launch glands with `antibody`
   craft: gun-cutter type, 15cm, no save); the bio-cruiser's gene templates are catalog
   classes "Tyranid Bio-Cruiser (Guardian / Scylla / Prowler / Carnivore)" (70 / 85 / 90 /
   95, template changes built in) plus the Gestating list's "Scylla Strain Bio-Cruiser w/
   Synapse Node" (100, Ld8 30cm); weapon configurations as options with
   `tyranid_slot:<loc>[:n]` restrictions checked by `tyranids.config_errors` (required
   counts per location and template; port / starboard sets give both sides; copies of one
   weapon in one location combined, `merge_weapons` effect); biomorphs (limits 3 / 2 / 1;
   Solar Vanes, Reinforced Carapace, Extra Spore Cysts as stats; Adrenaline Sacs +2D6 and
   the Proteus's +2D6 AAF and Extra Discharge Vents' -5cm turning distance in movement; the
   rest as rules for later slices; reading: an escort's 10% cost is 10% of its own cost, not
   rounded to 5); phage mines priced by gland strength (variants checked against the
   glands); Minor Synapse Node, Alpha Synapse Node, Hive Mind re-rolls (reading: one per
   primary hive ship, fleet-unique while the engine keeps one pool; Scylla own re-rolls);
   the Hive, Vanguard and Gestating lists (`TYR_LISTS`, per-hive-ship limits in
   `tyranids.fleet_errors`). Not yet: ordnance swarms, escort squadrons' same weapon and
   sizes, Pheromone Rage, the Infested Space Station (Lance Battery, orbital station), Spore
   Field and Orbital Defence Spores. Slice 2a BUILT (`tests/test_tyranid_rules.py`):
   spore cloud shields = current spore cysts (`Ship.effective_shields`; crippled halves them
   unless Spore Overdrive), spore cysts fire at every ordnance type (`turrets_blocked`) and
   one turret die per touching blast marker needs a 6 (`ordnance.turret_dice(game_state)`),
   bio-plasma ignores shields (all hits `bypass_hits`) and hits beyond 15cm only on a 6,
   bonded exo-plating 4+ save (Brace ignored), a pyro-acid (Tyranid gunnery) crit adds a
   Fire, `tables.TYRANID_CRITICAL_HITS` (Deep Wound as a Fire, discharge vents no turns,
   spore cysts injured / ruptured, the Proteus's thorax crit on keel 1-3 / dorsal 4-6 and
   -1 spore cyst a hit, thorax weapons as a crit slot), boarding (troop rating doubled, 2D6
   keep the highest, never touching blast markers for the enemy's +1), raids +1 / enemy
   raids -1, navigation at Ld 10. Not yet: Massive Haemorrhage's 2D6cm spray, the Tyranid
   Catastrophic Damage table, enemy ships in contact treating a spore cloud base as a blast
   marker, Mucous Membrane / Vanguard Link / Tenacity / Psychic Scream / Accelerated
   Healing effects, the AI's boarding value with 2D6. Every Tyranid ship stays unsupported
   until slice 3's contact weapons. Slice 2b BUILT (`tests/test_tyranid_synapse.py`):
   `tyranids.start_turn` before the Tyranid player moves (IGOUGO `begin_phase("movement")`,
   AA round start): each synapse creature (Ld / range from `synapse:<ld>:<range>`, none with
   Synapse Link Severed) tries command checks on units in range, itself included, until one
   fails (`GameState.synapse_hook`: a human picks with "Auto" = dearest unit first; AI the
   same); a Vanguard fleet (no synapse creatures, reading: ships don't carry their list)
   tests each unit's own Ld (`unit_ld`: escorts = squadron size 6-10, Prowlers 7 +1 per other
   Prowler). Then every uncontrolled non-synapse unit gets its Instinctive Behaviour action
   (`instinct`: hazard ahead Burn Retros, nearest enemy in front under 15cm board (not with
   bio-plasma), over 60cm AAF, escorts with it in the rear CtNH, a front target for
   bio-weapons Lock On, Reload, else close on a planet / synapse creature or half speed
   straight); its order is set with no check (`GameState.tyranid_state`). Orders
   (`order_rule` in `TurnController.issue_special_order` / `issue_squadron_order`):
   controlled units take any order automatically, others only their instinct order, synapse
   creatures need control; Brace on the nearest synapse creature's Ld in range else 7
   (`brace_ld` in `do_command_check`). Moves: the AI flies the prescribed move
   (`instinct_commands`); a human's move dialogs check it (`instinct_move_errors`, through
   `disengage.flee_move_errors`). Shooting: the closest enemy ship in range and arc or a
   target within 15cm of a Pheromone Sprayer, no target priority test (AI
   `_enforce_target_priority`, `FireVolley._check_target_priority`); ordnance only when
   highlighted (`may_fire_at_ordnance`). Not yet: the AI valuing which units to control
   (dearest first) and planning with instinct in its move values, boarding declared after
   a "board" move (contact weapons, slice 3), Living Barrier, Psychic Scream. Slice 3
   (first part) BUILT: contact weapons (`tyranids.contact_attacks`, after every move in
   `actions.apply_move`: the nearest enemy in base contact at the end of the move, reading;
   tendrils a roll a point against its lowest Armour, 1 damage + D3 raids a hit, shields
   ignored, no normal crits (`apply_damage(no_crits=)`); claws 4+, misses re-rolled when
   ramming, two hits record a grapple; once a turn, not crippled; Brace saves; an instinct
   "board" then declares boarding when the rule is on). Tyranids are PLAYABLE (off
   `UNBUILT_FACTION_RULES`; the Infested Space Station, Spore Field and Orbital Defence
   Spores stay unsupported for their own reasons); the owner's three fleets are files
   (`data/fleets/owner_tyranid_gestating_990.json`, `_vanguard_1000`, `_hive_980`, through
   `tools/build_owner_fleets.py`, all valid at his totals) and each played an AI-vs-AI game
   to game over against the Gothic fleet (Hive won 515-100, Gestating lost 80-207, Vanguard
   lost 113-225); the Hive game replays from its record to the same state, and the
   Gestating fleet played an alternate activation game against the Chaos fleet to game
   over (lost by 79). Still open (slice 3 / 4): grappling's movement and squadron rules,
   phage mines (each hull hit a Fire), the launch-gland double attack craft limit, Living
   Barrier, Slow Gestation, the Proteus's ponderous rules (no CtNH, done via `ponderous`;
   Charybdis CtNH with both biomorphs), Massive Haemorrhage's spray, the Tyranid
   Catastrophic Damage table, scenario rules (Cruiser Clash, Convoy attacker, Planetary
   Assault capacity, Escalating +1, Exterminatus defender), the biomorph effects left as
   rules, ordnance swarms, and the AI's Tyranid play (control choices by value, instinct in
   its move values, contact weapons in the move score):
   1. Catalog and fleet building: `booklet_ships.convert_row` gives Tyranid ships `tyranid`,
      no Ld roll (synapse creatures' fixed Ld: Proteus 10 / 60cm, Charybdis 8 / 45cm, a Scylla
      minor synapse node +5pts Ld 7 / 30cm; others none), spore cysts as turrets, no shields;
      weapon configurations as required option groups (the Charybdis: one prow, one thorax, up
      to three port / starboard choices, copies combined; bio-cruiser gene templates Scylla /
      Guardian / Carnivore / Prowler, each with its own weapon choices; Kraken / Vanguard /
      Escort Drone one weapon each, the same across a squadron); weapons: pyro-acid batteries,
      bio-plasma, feeder tendrils and massive claws (Strength, owner ruling: contact weapons),
      excretion ducts (hull-borer torpedoes), launch glands (antibodies: multi-role fighter /
      assault boat, 15cm), phage mines (+points, launch glands count as mine launchers);
      biomorphs as options; the Proteus a Defence moving as a battleship (owner ruling);
      the Gestating, Vanguard and Hive fleet lists (attack rating 2, 3 with Pheromone Rage);
      `UNBUILT_FACTION_RULES` lifted once slice 2 plays.
   2. Instinctive Behaviour and synapse: each turn units outside synapse control act on
      instinct (the rule's table); a synapse creature takes command checks to control ships
      or squadrons in range (each success: no Instinctive Behaviour, any special order with no
      second check; a failure ends its chain); Brace on the nearest synapse creature's Ld, else
      7; Ld 10 for navigation; shooting only at the closest enemy in range and arc or a
      highlighted target (Pheromone Sprayers 15cm), no ordnance unless highlighted; spore cysts
      as turrets with their own exceptions (rule text "Spores"); boarding: troop rating
      doubled, 2D6 keep the best, never counting blast-marker contact for enemy bonuses.
   3. Contact weapons (feeder tendrils: lowest Armour, 1 damage + D3 raids a hit, no crits;
      massive claws: 4+, re-roll misses when ramming; both on moving into base contact), phage
      mines (each hull hit a Fire crit), the Tyranid crit table, Living Barrier (-1 Ld target
      priority behind an escort drone within 15cm), Slow Gestation, the Proteus's ponderous /
      thorax / spore-cyst crit rules, scenario rules (Cruiser Clash, Convoy attacker,
      Planetary Assault capacity = spore cysts, Escalating +1, Exterminatus defender).
   4. AI: instinct-aware orders and synapse chains, closest-target shooting, contact weapons
      in the move score (base contact for tendrils / claws), the owner's three Tyranid fleets
      as files (docs/OWNER_FLEETS.md), and next-turn Instinctive Behaviour valuation at
      each candidate end (`_tyranid_instinct_next_turn`, 2026-12-11).
   Moved from TODO.md on 2026-12-03 when the item was finished:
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
   Not built: valuing next turn's Instinctive Behaviour in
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
   Owner rulings, shadowfields (2026-12-03, docs/RULINGS.md): tracking marks off by default
   (`rule_tracking_marks`); Remastered's save per teleport raid (`rule_shadowfield_teleport`)
   and one save against a ram / boarding attempt (`rule_shadowfield_ram_board`), both on by
   default with set-up and Advanced switches; the AI's ram / boarding / teleport values count
   them, and assault-boat raid values now count the save the engine already rolled
   (`tests/test_shadowfield_remastered.py`). Then (owner): the save replaces XR's +2D6 ram
   dice and the nova cannon's extra scatter (`rule_shadowfield_nova`: a save per nova hit),
   and Dark Eldar bombers re-roll their number of attacks (`waves.bombers_reroll`).
   Remastered's full shadowfield text (`rule_shadowfield_remastered`): a blast marker in
   contact per save (`dark_eldar.shadowfield_blasts`), saves against Tyranid claws / tendrils
   and every raid (portals, tendril raids); Armageddon Gun hits under the nova switch.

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
   Built 2026-12-10 (docs/RECORD_FORMAT.md): the record format v1 (`src/game_record.py`,
   `headless_runner --record`), phase check points, the verifier (`src/replay_verify.py`,
   `tools/replay_verify.py`: no AI consulted, the first divergence with the ships and parts
   that differ), AA replays (`replay.AAReplaySeat`), the game flow's decisions and every hook
   recorded (`recorder.decide`, `recorded_hook`), the determinism test
   (`tests/test_game_record.py`) and the golden games (`tools/golden.py`, `golden/`: every
   owner fleet in both turn systems, every booklet scenario, no advanced rules, team play in
   both turn systems). To do 21's human-seat replay follow-up completed 2026-12-11:
   one human-vs-AI IGOUGO golden records a human move and movement-phase prompt; the replay
   preserves the original seat configuration while executing both seats from recorded events.
   The audit is by the golden games, so a rule they don't reach may still hold an unrecorded
   decision.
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
24. AI list builder (owner design; for the AI and for players: build as / against a random
   fleet, or watch two random fleets). Steps: set the points limit; choose a fleet list;
   choose a personality (carrier heavy, cruiser heavy, light cruiser heavy, escort heavy,
   battlecruiser / heavy cruiser heavy, grand cruiser heavy, battleship heavy, random...);
   a personality the list can't do (e.g. carriers in Bakka) is detected and another chosen.
   Carrier heavy: first the biggest carrier the list allows, then its requirements (e.g. an
   Emperor needs 3 cruisers: at least one a carrier cruiser such as a Dictator, then randomly
   0, 1 or 2 more carrier cruisers); then a second personality roll for the rest, weighted so
   a second carrier personality is likelier than chance (e.g. 40%); a second battleship
   carrier if points and the list allow, else the next carrier class down (battlecruiser
   size), else ships with no requirements (cruisers, light cruisers, escorts). Escorts:
   2D3 or the most the points allow, whichever is smaller, at most two escort classes each
   time (so squadrons form of one class), within the list's escort rules and squadron sizes.
   Any personality with a standout ship works the same way (battleship heavy: a battleship,
   then gun cruisers for its requirements). "<class> heavy": as many of that class as
   possible. Then validate every fleet-list requirement (`fleet_list_errors`); on an error
   the builder repairs it (over points: drop or downgrade ships...) or starts again.
   Ships are categorised by armament for the builder (30cm macrobatteries, 45cm lances,
   torpedoes, carrier, nova cannon...). Upgrades and leaders are bought too (see To do 25,
   29). Every random choice is logged (To do 31).
   Built (`src/list_builder.py`, `tools/random_fleet.py --list <key> --points N
   [--personality P] [--seed S]`, `tests/test_list_builder.py`): `ListBuilder` on the
   window-free fleet model (`src/fleet_model.py`: rows, totals, `validate_fleet`,
   `fleet_data`, `list_catalog`, used by the fleet builder window too). Steps: the
   personality (one of the seven, or random; one the list can't do is logged as
   unavailable and another drawn; the booklet's Bakka list does have carriers: the
   Dominion and the Mechanicus cruisers in its battlecruiser places); standouts (carrier,
   battleship, grand cruiser heavy) take the biggest such ship first; its requirements
   next (`_satisfy`: capital ships added one, two or three at a time while they leave
   fewer fleet-list problems, matching the personality first, so an Emperor gets its
   three cruisers); a second personality roll (`SECOND_SAME` 0.4); escorts 2D3 of one or
   two classes (escort heavy: as many as fit), squadroned by class 2-6 a squadron; the rest
   of the points on capital ships weighted to the personality (`PERSONALITY_WEIGHT` 4,
   `HEAVY_WEIGHT` 8 for "<class> heavy", judgement), escorts only in escort heavy fleets;
   required options drawn as each ship is added (Kabal Variants, Eldar weapon choices,
   Tyranid weapons per location, redrawn until the ship's own checks pass); the list's
   fleet commander on the dearest capital ship (points reserved for it); spare points on
   random options kept only if the fleet stays valid. Then `validate_fleet`, and a repair
   search when a rule is broken (drop a ship, add one / two / three of a class, add 2-6
   escorts, trade a capital ship for escorts, drop and refill; best by problems, then their
   shortfall read from the text, `_shortfall`, then unused points), up to six fresh
   attempts. 168 random fleets (every fleet list, 1000 and 1500pts, three seeds) all keep
   their list's rules; random fleets load, play to game over and replay. The fleet file
   carries `personality`, `problems` and `random_choices` (To do 31: every draw with what
   it was drawn from). Found on the way: the Wolf-Pack list required a commander it
   couldn't buy; the Pirate Captain (Ld 8, 50, one free re-roll, +1 / +2 for 25 / 50) is
   now an option on its non-xenos capital ships, only in that list
   (`booklet_options.pirate_captain_options`; not yet 0-3 captains, the most expensive
   ship placement, A Problem with Authority). Not yet: reserves and detachments, the
   builder in the window (a minimal Tk button, To do 26's demo), squadron formations and
   capital squadrons (To do 28), commander placement after the Ld roll (To do 29),
   upgrades bought by role rather than at random.
25. Fleet building completeness (owner: make sure ships can be upgraded; ship-specific and
   fleet-wide upgrades and leaders selectable). The owner's 1000pt fleets are the test
   cases (`tests/` and the new demo fleets, To do 26), each built and validated exactly:
   Chaos (Warmaster + 1 re-roll on the Styx, which the Warmaster MUST lead as the dearest
   capital ship; Devastation, Inferno, Murder, 4 Iconoclasts); Imperial Gothic (Vice
   Admiral + 1 re-roll; Mars, Lunar, Tyrant with upgraded range, Dauntless with torpedoes,
   2 Firestorms, 4 Cobras); Bakka (Fleet Admiral + 1; Victory, Tyrant with nova cannon and
   range, 2 Dauntless, 3 Swords); Tau Merchant (Kor'O + 1; Explorer, 3 Orcas, 3 Heroes, a
   Messenger); Tau Protector (Kor'O + 2, required by the Custodian; Custodian, 2 Emissaries
   with ion cannons instead of gravitic hooks, mine launchers +10 and a deflector +10, 3
   Wardens, a Protector); Orks (Big Mek, Big Boss, Extra Power Field; Dethdeala with kustom
   force field, 3 Bashas with kustom force field, an Onslaught with the zzapp gun option, a
   looted Imperial Dominator with a killkannon for its nova cannon); Space Marines (Master
   of the Fleet, Wings of Fury, 2 re-rolls; 3 Strike Cruisers, 2 with extra launch bays, a
   Nova); Necrons (Ld 10 Lord; 2 Shrouds with Cartouche and Khopesh, a coin for both taking
   the War upgrade; Cairn with nightmare field and Bloodswarm Nanoscarabs; 2 Dirges); Eldar
   (Ld 9; Eclipse, 4 Hemlocks, 5 Nightshades, 4 Aconites); Dark Eldar (+2 Ld, 2 re-rolls;
   Succubus with launch bays and torpedo bombers, 6 Corsairs with Impaler bays, 4 Raiders
   with torpedoes, 5 with macrobatteries); Mechanicus (Ld 9 + 1; Dictator, 2 Tyrants with
   nova cannon and range, 4 Novas; gifts rolled on the table and kept when good and
   affordable, never Fleet Defence Turrets); Tyranid Gestating, Vanguard and Hive fleets
   (bio-cruiser / drone configurations with their bought weapons, synapse escorts required).
   Built as files (`tools/build_owner_fleets.py`, `data/fleets/owner_*.json`; since: the
   owner's second Mechanicus list, four Lunars with nova cannons and an Archmagos, 990,
   `owner_mechanicus_novas_990.json`; the Explorator list puts no limit on nova cannons): ALL the
   owner's fleets (Chaos, Gothic, Bakka, Tau Merchant, Tau Protector, Space Marines,
   Mechanicus, Orks, Necrons both ways round the War coin, Eldar (Corsair), Dark Eldar, the
   three Tyranid fleets).
   Earlier notes: checked against the catalog (Claude): buildable now: Chaos, Gothic, Bakka, Tau Merchant,
   Space Marines, Mechanicus (to check the Mechanicus Tyrant's nova / range refits). Gaps:
   Emissary options (ion cannons for hooks, mine launchers, deflector); Ork kustom force
   field, the Onslaught's zzapp gun swap, looted vessels; Necron Dynasty refits / upgrades
   (Cartouche, Khopesh, War, nightmare field, Bloodswarm); Eldar commanders and fleet lists;
   Dark Eldar and Tyranids (To do 19; the Tyranid configurations Scylla / Guardian /
   Carnivore / Prowler are built from the Bio-Cruiser and Vanguard Drone profiles).
   Points totals to verify against the booklet when each is built.
26. Demo rework (owner): remove the current demo fleets (done: the 800pt
   `imperial_navy_demo` / `tau_kororvesh_demo` files are gone; the setup wizard's default is
   the 1000pt Gothic Sector fleet against the Tau Merchant fleet, `main._default`, and the
   headless runner and spectator GUI checks use them too, deployed by `auto_place`; README
   updated); the demo start generates random
   terrain for a Cruiser Clash, lets the player pick a fleet to play as and one to play
   against (the To do 25 fleets, or random ones from To do 24), and the mode: Player vs AI
   (default), Player vs Player, AI vs AI. GUI checks and the headless runner move to the new
   fleets. Built (minimal Tk, owner): the wizard's "Quick Demo..." button (`main.
   start_quick_demo`, `src/demo.py`: `demo_setup` makes the set-up, Cruiser Clash, random
   terrain in a random battlezone (D6), the board / dice / advanced rules from the wizard;
   each side's fleet a saved one or "Random fleet" (`random_fleet_file`: the list builder
   on a random fleet list at 1000pts, retried on another list if it breaks its rules,
   saved in `data/fleets/random/`, git-ignored); the mode Player vs AI / Player vs Player /
   AI vs AI and the AI difficulty) (`tests/test_demo.py`,
   `tools/gui_checks/quick_demo_check.py`; a Cruiser Clash game, Gothic against a random
   Space Marine fleet, played to game over and replayed). Not yet: the full version in the
   browser window.
27. Favourite fleets (owner): on quitting, mid-game or at the end, offer to save each fleet
   to a favourites section of the fleet lists. Built (minimal Tk): `src/favourites.py`
   (`save_favourite` copies the fleet file as chosen, not the battle damage, into
   `data/fleets/favourites/` named after the fleet; the same fleet again is reused, another
   with that name numbered; `to_offer` skips fleets already favourites), listed first in the
   wizard with a star; `favourites_ui.offer_favourites` asks with a tick per player on
   closing the game window (`main._on_close`) and from "Save fleets to favourites..." on the
   game-over dialog (`tests/test_favourites.py`, `tools/gui_checks/favourites_check.py`).
28. AI deployment (owner): ships with buffs to friends in range (Tyranid synapse 30-60cm,
   Tau tracking systems 10cm, the Custodian's 20cm...) are placed last, where as many
   friends as possible (at least one) are in range. Squadron sizes always from the fleet
   list (most 2-6; Tyranid Hive / Gestating 1-12; Vanguard 6-12; Kraken count as two
   escorts, at most 4 Kraken a squadron); the AI's defaults only within them: escort
   squadrons of 2D3 or the escorts left, whichever is smaller; fill a squadron with one
   class, start a new squadron when the class changes; a lone escort joins a squadron of
   its class, splitting it in half if that breaks the list's maximum; a squadron of 1 only
   when the list has a single escort-sized ship or its rules say (the Tau Messenger).
   Owner: escorts armed with the same ordnance are squadroned together (torpedo escorts
   with torpedo escorts, Impaler escorts with Impaler escorts), since only the same ordnance
   combines (s.15); the AI's move score already rewards a chain of base contact with
   same-ordnance mates (`_coherency_term`, `ordnance_kinds`: CONTACT_WEIGHT per mate in the
   chain) and only merges the same ordnance into a wave (`_combine_squadron_waves`), but it
   doesn't form squadrons yet (they come from the fleet file).
   Squadrons placed at random in the zone, line or box formation and in base contact or
   not, chosen at random, always coherent. Capital ships squadroned only with similar roles
   (carriers, torpedo armament, direct fire in the same range bracket), at most 3 (Tyranids
   and Orks 5); ships whose rules forbid squadrons never (Tyranid primary hive ships, Scylla
   with synapse nodes). Squadrons formable in list building and in deployment, with an auto
   tight / dispersed line / box formation setter for players.
   First slice built (`src/ai_deployment.py`, `tests/test_ai_deployment.py`,
   `tools/gui_checks/ai_deploy_check.py`): the AI places its own ships when its turn to
   deploy comes (`DeploymentPanel._ai_deploys` / `_ai_deploy_turn`: the AI's side against a
   human, both sides in spectator mode; the human's Auto-Place now places only the human's
   ships against the AI; the headless runner deploys with it, `ai_deploy_all`). Buff ships
   last (`buff_range`: synapse range, tracking systems, Fleet Defence Turrets' 15cm), at the
   spot in the zone with the most placed friends in reach; squadrons in a line across the
   facing or a box of two rows, in base contact or loose (5cm), drawn at random from the
   game's generator (`rng.game_random(gs, "deploy")`, so games replay) and logged to the
   on-screen log (To do 31), squeezed to keep every pair within 15cm; the rest nearest the
   zone's centre clear of placed ships, facing the enemy or as the scenario requires
   (scenario positions first, `scenarios.auto_positions`). Second slice built (owner):
   buff ships (`src/buffs.py`: kinds synapse / tracking / fdt, reach, `BUFF_SHARE` 0.05 /
   0.02 / 0.02 of a covered friend's points a turn, judgement; a friend counts once, not if
   another helper of that kind already covers it or it has that help itself) are placed where
   their help is worth most; with two or more the fleet deploys in small groups, one round
   each (`ai_deployment.plan_clusters`: cluster points along the zone, the other units
   dearest first to the lightest cluster whose helper they can use, logged); in play they
   move to cover friends (`AIPlayer._buff_term` in the move score, VP against every other
   term, so an asteroid field or exposure that costs more isn't taken) and move after the
   friends they help (`_coordinated_order`). Squadrons (`src/squadrons.py`, core s.8 and
   XR p.58): one rules check for the fleet builder, the list builder and every organiser
   (`squadron_errors` / `fleet_squadron_errors`, now in `fleet_model.validate_fleet`: cruisers
   of any kind 2-4, battleships 2-3, grand cruisers 2-3 (reading: not with other cruisers),
   escorts by the list's sizes, no lone escort when the fleet has two or more unless allowed
   alone (transports, support assets, Messengers, the Sword of Eldanesh), never defences /
   Tyranid synapse capital ships / daemonships / support assets over 10 hits, no factions
   mixed, xenos cutters only together, Dhows never with Tau escorts, Tyranid Kraken / Vanguard
   / escort drones one weapon a squadron, support assets six 1-hit or four, own category).
   `organize_escorts` (fleet building, escorts are chosen with the fleet: one class and set-up
   a squadron, 2D3 a squadron, a lone escort joining a squadron of the same ordnance, which
   splits in half if too big, else pairing; Tyranid lists split evenly), used by the list
   builder (one seed a build, logged) and the fleet builder's "Auto escort squadrons";
   players also get "Squadron selected" / "Leave squadron" (multi-select). Capital squadrons
   are formed at the start of the game, before deployment (s.8): the AI's by
   `ai_form_squadrons` (from `DeploymentPanel` and the headless runner: escort squadrons
   re-formed only if they break the rules, legal capital squadrons kept, the rest by
   `form_capital_squadrons`: one size class, faction, speed and role (carrier / torpedoes /
   guns by range bracket), at most `CAPITAL_SQUADRON_MAX` 3, each group taken with
   `CAPITAL_SQUADRON_CHANCE` 0.5, judgement, a logged draw from `game_random(gs,
   "squadrons")`; never the flagship or a buff ship); players by "Capital squadrons..." in
   the deployment panel (select and Squadron / Break up, rules checked, "Auto" = the AI's
   way), only before any ship is placed (`DeploymentState.can_regroup` / `regroup`). Any
   order (owner): any group from the list (`select_group` now moves it up, the list keeps its
   order) and any ship of the squadron being placed next ("Next ship in squadron",
   `select_member`) (`tests/test_squadrons.py`, `tests/test_ai_buff_moves.py`,
   `tools/gui_checks/deploy_squadrons_check.py`). Formation by armament (owner: Impaler
   escorts need tight groups to beat turrets, Firestorms and Swords don't): `src/formations.py`
   prices base contact. Combined ordnance (s.15) meets the target's turrets once:
   `combine_gain` / `marginal_gain` = (E[max(0, n - K)] together - the sum apart, K ~
   Binomial(turret dice incl. massed, the kill chance with flickerfields / Eldar stealth /
   tracking re-rolls)) x what one squadron or torpedo that gets through is worth
   (`waves.impaler_value`, `bomber_squadron_value`, a torpedo's hit on the lowest Armour),
   exact, not sampled; gun-only ships gain nothing. It replaces the flat `CONTACT_WEIGHT` 0.5
   in `AIPlayer._coherency_term` (against the move's target, half while unloaded,
   judgement); `_massed_turret_term` prices massed turrets (s.29, +1 a non-crippled friend in
   contact, max 3) for any armament while enemy torpedoes / mines / bombers / assault boats
   can reach (`turret_value`, the commander's screen's valuation). Group size: escorts whose
   ordnance combines get the fewest legal squadrons (`squadrons._sizes(combines=)`: together
   never gets fewer through than apart, so larger is never worse; gun escorts keep 2D3).
   Deployment: a squadron that gains by combining (`needs_contact`, against the enemy's
   dearest ship) starts in base contact, line abreast (a combined wave is measured from the
   member furthest from the target); gun squadrons draw at random. The AI now combines
   torpedo salvos too: salvos of one type at one planned target from squadron members in
   contact become one (`actions.combine_salvos`, recorded and replayed; kept on the member
   furthest from the target) (`tests/test_formations.py`). Not counted: a bigger squadron's
   costs (one command check, harder coherency, escort VP by squadron), shape beyond line /
   box. Owner ruling (answered): the Dark Eldar list's "squadrons of two to six, in any mix"
   only restates the core rule, so core p.58's four 2-hit escorts a squadron still applies (the owner's six Corsairs, 2 hits each, are
   one squadron; the check flagged it. Owner since: that fleet now has 4 Corsairs and 7
   torpedo Raiders). Still to do (owner: noted):
   (1) the AI's choice to squadron capital ships is a coin-flip-style draw
   (`CAPITAL_SQUADRON_CHANCE`), not an expected-VP judgement of combined fire and one
   command check against losing flexibility; (2) if a fleet file's escort squadrons break
   the rules, the AI re-forms them at game start (`ai_form_squadrons`), and in the window
   that can be after their Leadership was rolled, so a re-formed squadron's ships keep
   different Ld values instead of one shared roll (s.8); valid squadrons are never touched.
   Also not yet:
   deployment by strategy, the alternating deployment orders, the players' formation setter.
   Squadron sizes (core s.4: escort squadrons are chosen with the fleet list, before the Ld
   roll, so forming them is fleet building's job): `fleet_lists.escort_squadron_limits` /
   `escort_squadron_errors` (2-6 and at most four 2-hit escorts; Tyranid Hive / Gestating
   1-12, Vanguard 6-12, any mix, Kraken count two and at most 4 a squadron) replace the fleet
   check's hard-coded 2-6 (`fleet_model.validate_fleet`; Tyranid squadrons of 7-12 used to be
   refused) and size the list builder's squadrons (`ListBuilder._squadrons`: one class to a
   squadron, owner's preference; mixed where the list allows or a list limit needs it, a
   repair move, as the core rules allow mixing).
29. Commander placement (owner): Leadership is rolled before the game and commanders are
   assigned during deployment, so the AI sees the rolled values when it chooses. Owner
   (latest): a commander may move to another ship after the Ld roll (a weak-Ld ship replaced
   by a good one) where the fleet list allows it, so the placement must be checked against
   each list. Booklet (checked): the core rules make it general, pre-battle step 6 rolls Ld
   and step 7 deploys, "All commanders must be assigned to an appropriate ship during
   deployment" (s.5, 14_scenarios step 7); the lists' restrictions: Chaos the most expensive
   capital ship (Abaddon the Planet Killer if present; the Slaverer and a battle barge "need
   not be the flagship unless the most expensive"); Rogue Traders the most expensive man o'
   war (points + Fortune), Pirate Captains the most expensive non-xenos capital ships; Necron
   Harvest the Monument automatically on the largest capital ship (Sepulchre a tombship,
   Monolith a tombship or harvest ship), Dynasty Lord any capital ship; Eldar never a
   Ghostship (Saim-Hann the most expensive ship); Mechanicus the Ark Mechanicus if present,
   else any capital ship; Space Marines a battle barge (the Chapter flagship) if any, else any
   capital ship (Dominion: a Space Marine one); Inquisition / Grey Knights a battleship or
   battle barge if present, Inquisitors any capital ship; Navy any ship (Armageddon: an
   Admiral not on a Space Marine vessel, a Master of the Fleet on a battle barge); Tau
   O'Mesme on the Se'arle O'Mesme if taken (a Custodian needs a Kor'O); Orks any ship;
   Dark Eldar's Dread Archon no restriction printed, Dracons any ship or squadron; Tyranids
   the hive ship that bought the Hive Mind re-rolls; Battlefleet Cadia's Veteran Captains
   explicitly after the Ld roll. Build: the commander bought for the fleet, not a ship
   (its options that belong to the commander travel with it: re-rolls, Chapter tactic, honour
   guards, Mark of Chaos Undivided, an Ork Boss's kustoms and clan); a per-list placement
   check (`fleet_lists`: allowed ships, forced ones); placement in deployment after the Ld
   roll (a human dialog with "Auto", the AI by expected VP: the lowest-Ld rule below in
   ordinary games, the hardest-to-kill ship in Kill the Admiral, owner); the commander's
   fixed Ld replacing the ship's rolled one (kept for the ship if he moves), and his points
   in that ship's VP value. Secondary commanders (Strategic Commanders, Dracons, Veteran
   Captains, Farseers, Elite Captains...) the same where their lists allow. Where the
   rules don't fix the ship (the Chaos Warmaster must lead the Styx in the test fleet; a
   Custodian needs a Kor'O), the commander goes on the capital ship with the lowest Ld,
   unless the dearest capital ship costs far more than the next (Cairn 500 vs Shroud 155:
   the Lord on the Cairn, whose guaranteed high Ld helps it awaken). Today the commander is
   an option bought on one ship in the fleet builder: this needs the purchase kept with
   the fleet and the ship chosen at deployment (owner to confirm the wording).
   Built, the placement check (`fleet_lists.commander_placement_errors`, in
   `fleet_list_errors`, so the fleet builder's live check and the list builder see it):
   Chaos lists on the most expensive capital ship (Abaddon the Planet Killer if present),
   Mechanicus the Ark Mechanicus if present, the Banisher's Master Daemonhunter a battleship
   or battle barge if present, the Necron Harvest Monument the largest capital ship (reading:
   most starting hits), the Wolf-Pack's Pirate Captain the most expensive non-xenos capital
   ship; "most expensive" reads the ship's own list cost without its options (reading); the
   Space Marine battle barge rule was already checked (`_sm_barge_errors`). The list builder
   puts its commander on the dearest capital ship the rule allows. Moving the commander at
   deployment built (owner: where the fleet list doesn't force his ship, e.g. Chaos lists put
   him on the most expensive capital ship; Tyranid hive ships work differently, so Tyranids
   never move one): `src/commanders.py`. `commander_options` (the commander, his re-rolls /
   upgrades as `victory_points.commander_points` counts them, and options requiring one of
   those: Chapter tactic, honour guards, Undivided, kustoms); `allowed_ships` (capital ships
   offering all of them, no option restriction broken, `fleet_lists.
   commander_placement_errors` kept; the fleet's list is on each ship as a `fleet_list:<key>`
   tag, `fleet_loader.fleet_to_ships`); `move_commander` (the difference his options make to
   each catalog profile moves across: Ld, re-rolls, flagship, points, rules; the ship he
   leaves rolls its own Ld then (recorded dice), the ship he joins keeps its rolled Ld as
   `own_ld:<n>` for a later move; "+1 Ld at all times" refits re-added); the AI and "Auto"
   (`best_ship`, judgement): Kill the Admiral the hardest ship to kill, else the dearest
   allowed ship when it costs at least `DEAREST_RATIO` 2 x the next (the Cairn), else the
   lowest Ld (the commander's own ship counted at its table's average, it never rolled).
   When: after the Ld roll, before any ship is placed (`DeploymentPanel`: the AI's own
   fleets, and a "Move commander..." button for players; the headless runner now rolls Ld
   before deploying) (`tests/test_commander_move.py`, `tools/gui_checks/
   deploy_squadrons_check.py`). Not yet: secondary commanders (Strategic Commanders,
   Dracons, Veteran Captains...), the Rogue Trader detachment's man o' war (men o' war aren't
   built).
30. Exact hit distributions for the AI's threat and VP values (owner question: lookup tables
   or random sampling?). Answer (Claude): neither as such; exact distributions, computed once
   per parameter set and cached (memoised), which is a lookup table built on demand. Gunnery:
   the table gives n dice, each hitting with p (Armour, hits_on 4+), so hits are binomial
   (n, p); shields take the first hits, so P(hull hits = k) is exact, and the real risk
   (hits exceeding shields, which an average hides) comes out of it; a second hostile ship's
   volley is a convolution; lances binomial; bombardment cannons / killkannons binomial at
   p = 1/2 with crits at 1/2 a hull hit; random firepower a mixture over its outcomes; mixed
   armaments (Lunar batteries + lances, Strike Cruiser batteries + bombardment cannon)
   convolve. VP loss = sum over k of P(k) x the value of k hull hits (the crippled / destroyed
   thresholds, near-threshold ships; escort squadrons by nearest-first allocation, each
   escort its own hits). Faction rules are parameters, not new tables: holofield saves and
   pulsars (Eldar), shadowfields' saves and tracking marks (Dark Eldar), reactive hulls
   (Necrons), Tyranid rules; ordnance vs turrets (0-6, needs 4+ / Ork 5+ / worse against
   Eldar and Dark Eldar ordnance; Tau missiles turning) likewise. Raids and boarding are
   already exact (the D6s enumerated). Sizes are tiny (n <= ~20 dice), so tables cost nothing.
   Owner ruling: exact solutions wherever one exists; never random sampling when an exact
   answer costs the same or similar (no accuracy given up for no speed gained). Long chains
   are exact too, by dynamic programming over the chain's states: a wave through CAP and
   then turrets is a distribution over (squadrons left in front of each kind, saves used)
   after each CAP interception (resilient saves are fixed chances), then the turret dice
   remove squadrons from the front (binomial), then each surviving bomber's D6 - turrets
   attacks plus suppression bonuses, then hits on the Armour (binomial), all convolved; the
   states are few, so it is exact and cheap. Sampling only where the state space genuinely
   explodes, and then say so in the code. Replaces the AI's Poisson
   approximations (`poisson_at_least`) and the 0.35 rule of thumb (To do 18's
   `mount_expected_hits`).
   Built, first slice (the 0.35 rule of thumb replaced): `ai_hazards.battery_hits(e, w, t)`
   (the real Gunnery table from where both ships stand: target type and aspect, the
   range-free shifts such as holofields / shadowfields / Eldar batteries / targeting matrix
   read at a 20cm stand-in, the Armour facing the firer, a random firepower over its
   outcomes, crippled halving; the range estimated (owner): the firer closes as far as its
   move allows, since closer is never worse on the table (the reach `_mount_bears` gives
   it), and the range shifts are read there; cached table lookups, `table_battery_hits`), used by `mount_hits` (exposure,
   the enemy fire plan, disengaging; the old `HOLOFIELD_SHIFT` 0.7 is gone, the table does
   it), `ship_threat_vp` (each target it bears on at its own hits), `fleet_hits_on`,
   `fleet_focus_targets`, `_ship_hits_on` (`_gun_hits`). Where the target isn't known:
   `BATTERY_HITS_PER_FP` 0.176, the table's own average for a point against 5+ (FP 2-12, a
   capital ship closing / moving away / abeam, no shifts; 0.35 was about twice that): the
   enemy fire plan's mount order, the flagship exposure, Wings of Fury's armament values
   (`hit_and_run._THREAT_PER_DIE`), the re-roll threat check. The expert's sim now reads the table too
   (`lookahead_ai._expected_weapon_hits`: target type, aspect, the range at the shot,
   Armour facing, crippled; faction shifts such as holofields not yet, the sim ships carry no
   special rules; a cached lookup, about 0.4 microseconds a weapon). The move
   score keeps firepower points as its unit, now at `FP_HITS` (= 0.176) a point
   (`ai_player`), with lances at lance_p / FP_HITS points and torpedoes at
   `TORPEDO_FP_EQUIV` (0.35 / FP_HITS: the 0.35 hits a torpedo the move score always gave
   it, judgement). Shields: the exposure, the enemy fire plan, the flagship exposure and the
   expert's sim now take `past_shields` (E[max(0, H - shields)], H Poisson) rather than
   max(0, hits - shields), so a volley averaging below the shields still counts. Effects:
   guns are worth about half what the AI thought, so VP terms (hazards, objectives,
   disengaging) weigh twice as much against them, a lance twice as much against a battery
   point, a 6+ prow facing a closing enemy no safer than a 5+ side abeam (the closing
   column gives twice the dice), and the AI braces a hit earlier (4 hits at 2 shields
   rather than 5); 16 AI-vs-AI games (Gothic v Chaos, Tau Merchant v Orks) played normally,
   results much as before (each 2-6 both before and after), with lower VP totals. Not yet:
   exact distributions in place of the Poisson counts (`poisson_at_least`; needs
   `damage_vp` to take a hit distribution rather than a mean, and the phase's committed
   fire kept as one per target), the wave / CAP / turret chain by DP.
   Audit of shortcuts (owner question, pinned; fix in this order):
   - FIXED: averages pushed through a cut-off. The gunnery target choice (`shot_vp`),
     `added_vp` and the brace's hull hits (`ai_player._brace_hull_hits`) take shields off
     as E[max(0, H - S)] (`past_shields`, H Poisson; exact binomials of the table's dice
     wait for the exact-counts item), not max(0, mean - S); asteroid fields
     `d6_past_shields`; explosions (`explosion_vp`, `explosion_position_vp`) the exact
     binomial of their lance shots (`binomial_pmf`), with the chance of finishing a ship;
     the expert's sim blows ships up at P(3D6 >= d) of reaching them with
     `binomial_past_shields`, not a fixed 10.5cm.
   - FIXED: enemy dodges (`enemy_move_samples`) take All Ahead Full in five bands of
     4D6 (`AAF_BANDS`, `aaf_p`), combined into one expected outcome in the torpedo lead
     plan (the roll comes after the order), not at +14cm.
   - FIXED: the incoming-ordnance hazard prices an assault boat / Impaler that gets
     through at its exact raid value (`_raid_hits`: `waves.raid_squadron_value` over the
     ship's value a hit), not a flat 0.5 hit.
   - FIXED: the flagship exposure counts the enemy mounts that can bear after a turn
     (`_mount_bears`) at their table hits (`mount_hits`), not every gun in range at the
     average (the ship's present heading: the end heading isn't passed there).
   - Rules timing found during To do 18 and left for the pure refactor: AI ships meet
     the ordnance they moved into only after the whole AI movement phase (s.15: as each
     ship moves; FIXED: `AIPlayer.contacts_fn`, the window's resolver passed to
     `actions.apply_move` after each move, handed to the main thread for the hard /
     expert search's worker, `GameFlow`); the AI's later squadron volleys use the blast markers from when the
     phase's volleys were planned (s.11: at once; FIXED: each squadron's volley re-reads the
     markers and its ships, `AIPlayer._squadron_volleys`).
   - Known modelling limits (choices, not oversights): one-turn horizons (disengaging, the
     escort finishing chance), the expert's sim without terrain, faction rules or enemy
     ordnance, the move score's torpedo at 0.35 hits and flat 0.5 contact bonus a mate
     (judgement), Poisson counts (above).
   Built (owner): faction lances' own expected hits. `combat.lance_expected(attacker,
   weapon, target, now)` mirrors `resolve_lances` (its strength halving, shared as
   `lance_strength`; the per-die value `lance_die_hits`: 4+ / zzapp gunz 5+, Eldar phantom
   lances 1 on 4-5 and 2 on 6, Dark Eldar phantom lances 1 on 4 and 2 on 5+, pulsars
   p + p^2 + p^3; zzapp gunz' random firepower over its outcomes; Tyranid bio-plasma a 6
   beyond 15cm and all past shields; Necron particle whips' 6s past shields; holofield and
   shadowfield saves) and returns (hits, the part past shields); `now=False` for next
   turn's shots (crippling only). Used by `combat.expected_hits` (our own fire),
   `mount_hits` / `mount_bypass` (exposure and the enemy fire plan: bypass hits added
   after the shields), `_gun_hits` (threat, focus, Wings of Fury's armament values, which
   now use each weapon's hits on the friend it would fire at); `lance_p` is
   `lance_die_hits` where the target isn't known (move score, expert sim). A test checks
   it against thousands of real `resolve_lances` rolls (`tests/test_lance_expected.py`).
   Not yet: Lock On's re-rolls and low orbit's 4+ to fire in the estimate; the shield
   bypass in our own target choice (`shot_vp` takes all hits through the shields).
31. Log of random decisions (owner): keep track of every place the AI decides at random in
   fleet building (personality rolls, carrier counts, escort counts, Mechanicus gift rolls,
   the Necron War upgrade coin, formations, squadron placement...), so the ML-driven AI (To
   do 12, kept separate) can learn better choices there.

32. Playability: the owner's first attempt to play (owner report, not yet fixed). Running
   `run.py` opens the setup wizard; from there the owner couldn't start a game or build the
   fleet he wanted. Checked under xvfb, all software problems, not user error:
   - Setup wizard (`main._show_setup_dialog`): fixed at 540x680 but its contents need
     ~1820px, with no scrollbar, so the Start Game / Map Editor / Start Blank buttons are off
     the bottom of the window. The start button is also labelled "Start Game (Demo Fleets)"
     although it uses the fleets chosen in the wizard.
   - Fleet builder window (`fleet_builder.FleetBuilderWindow`): fixed at 1000x680 but its top
     bar needs ~1320px wide, so Load Fleet, Save Fleet and Validate are never drawn (Tk drops
     them, packed last). The fleet-list restrictions are only checked by Validate / Save, so
     they look as if they don't work; a fleet can't be saved either.
   - Ship options, refits and commanders (Lunar / Tyrant nova cannon refit, the Tyrant's 45cm
     macrobatteries, Vice / Fleet / Solar Admiral, extra re-rolls) are built but live only in
     the ship's Edit dialog (double-click a ship in the fleet list, or Edit), which nothing on
     screen points to; that dialog (`_ShipEditDialog`) is fixed at 500x680 and needs
     ~1080px, so the lower options and its Save button are cut off. With "No fleet list" it
     offers every list's options at once (a Lunar shows the Space Marine Captain, Bakka's
     Veteran Captain and Lord Admiral Rath).
   - The owner's 1000pt fleets (To do 25) aren't built yet: `data/fleets/` holds only the
     two demo fleets.
   Fixed (minimal Tk, owner: the full window is built once, in the browser):
   `src/tk_scroll.py` (`scroll_body`: a scrolling area with the dialog's buttons packed
   outside it; `fit_height`: no taller than the screen); the setup wizard scrolls with Start
   Game / Map Editor / Start Game, No Terrain / Cancel always below it (the start button now
   just "Start Game"); the builder opens 1100 wide (fitted to the screen's height) with Load /
   Save / Validate packed first on the top row; the Edit dialog scrolls with the total and
   Save / Cancel pinned, its options under headings (Refits and weapon options, Torpedo types,
   Fleet commander and re-rolls, Other options; `fleet_builder._option_group`, display only);
   "Add with options..." in the catalog adds a ship and opens its options, the fleet list's
   button reads "Options / Edit..." with a hint line saying where refits, commanders and
   re-rolls are; the fleet list's rules are checked live as the fleet changes
   (`FleetBuilderWindow._live_check`, the Validate check shown under the fleet).
   `tools/gui_checks/layout_check.py` (run with `xvfb-run -a -s "-screen 0 1366x768x24"`)
   checks every one of those buttons is drawn inside its window; the old layout fails it.
   Also found and fixed: fleets saved by the fleet builder carry no ship ids, so the game's
   loader crashed on them at Start Game (`fleet_loader.fleet_to_ships` now gives stable ids,
   `p<player>_s<n>`); Auto-Place spread a 4-escort squadron 18cm apart, past the 15cm
   coherency, and stopped (now `deployment.grid_positions`: a compact block, two rows 6cm
   apart, at the clear spot nearest the zone's centre); deployment set-up and Auto-Place
   moved out of the window into `deployment.deployment_state` / `auto_place` (the headless
   runner deploys builder-saved fleets with it); the Mechanicus profiles' "Mechanicus
   Refits" weren't offered at all (`booklet_options.mechanicus_refit_options`: the prow
   nova cannon swap, the light cruisers' dorsal lance swap, both "or refitted torpedoes
   instead", and plasma-boosted gunnery 30cm -> 45cm, on all eight Mechanicus ships that
   print them). The owner's fleets: six of thirteen built as files
   (`data/fleets/owner_*.json`, by `tools/build_owner_fleets.py` through the real fleet
   builder; his lists verbatim in `docs/OWNER_FLEETS.md`): 13th Black Crusade (the Inferno
   is only in that list) 1000, Gothic 1000, Bakka 1000, Tau Merchant 990, Space Marines
   1000 (five strike cruisers with Secondary Shields, two with the launch-bay variant),
   Mechanicus 990 (gifts rolled per game by the owner, so none saved), each matching his
   totals (owner: every strike cruiser takes the Secondary Shield, which has no limit; fixed
   on the way: with a Chapter tactic the variants' lost Tactical Flexibility was added to
   the fleet total only, not to the ship's own value, so VP scored a 180pt ship as 170;
   `FleetBuilderWindow._save_fleet` now adds it per ship, and every owner fleet's ship
   values add up to its total, `tests/test_owner_fleets.py`), each matching his
   totals and valid; they load, deploy and play to game over AI-vs-AI and replay
   (`tests/test_owner_fleets.py`, `tools/gui_checks/deploy_owner_fleets_check.py`). Still
   to do: the other seven fleets (catalog gaps: Tau Protector's Emissary options, Ork kustom
   force field / zzapp gun swap / looted vessels, Necron Dynasty upgrades, Eldar commanders,
   Dark Eldar and Tyranids, To do 19 / 25); the AI doesn't deploy its own ships (the human
   places them or presses Auto-Place; To do 28); with "No fleet list" the Edit dialog
   still offers every list's options (s.4: no restrictions, kept).

33. Guessed values to compute (owner: judgement calls where the rules give an answer are
   "bad and lazy"; audit of the AI's values; computed so far: crit effects, re-roll values,
   mines, Burn Retros' cost, see the session status). The owner's four must-fixes (named
   by the owner) were built, reverted (slow games, a replay divergence) and re-added one
   at a time (all four back in; (d) in a cheaper form, see the session status):
   - A commander re-roll in an order's pass chance: `ai_rerolls.with_reroll` (p x g +
     (1 - p) x (p x (g + the later orders a failure blocks) - the re-roll's worth), taken
     only when the AI would spend one, `should_reroll`; the re-roll's worth is its bar,
     `spend_bar`; `rerolls_left` reads the turn controller's own rule from the game
     state), through `AIPlayer._pass_chance(ship, order, gain_vp)` for every order
     (`_weighted_gain` for Lock On / All Ahead Full / Come to New Heading, Burn Retros and
     Reload in `_pick_special_order`, the skip rule's p in `_order_value`); Brace too
     (`brace_value`: 1 - (1 - p)^2 less the re-roll's worth when the AI would spend one,
     only where the game offers Brace re-rolls, `ld_reroll_hook`).
   - Brace's cost of the orders it forbids (s.7): `brace_value` adds next turn's order at
     its pass chance (`ai_player.next_order_vp` / `next_order`: the order the ship's own
     AI last planned, `GameState.planned_orders`, carried over between plans; see the
     session status, (d)).
     A squadron's brace costs its one order and every member's halved fire
     (`squadron_order_vp`); the master AI plans afresh (replay checked). Not yet: the
     squadron brace's gain from the hits on the other members.
   - Boarding crits on the target's own table: `hit_and_run.boarding_crit_value` (as
     `boarding._boarding_crit_check` rolls it: an escort 1 damage, else a D6 at least 2
     on the raid table after the cascade; a Haemonculi ship's crit a Fire; Pain Frenzy's
     re-roll of a weaker result), used for all four crits in `ai_hazards.boarding_vp`.
     Not counted: the crit's extra damage on top of the boarding damage (valued on the
     ship as it stands).
   - Raids on Dark Eldar ships: keel armament (a Torture's launch bays) now counts the
     bays it silences (`armament_threat_value`: a share of `bay_threat_vp`; torpedoes there
     by their exact salvo hits, `torpedo_salvo_hits`, no longer 0.3 a torpedo), the
     Superstructure Damaged strain is valued (`superstructure_value`: the cheaper of
     turning with a 1 in 3 chance of a hit and holding straight as with no turns), and a
     Leadership loss (control circuit, Bridge Smashed, commanders slain, Necron losses) now
     also costs its next order's pass chance (`_order_loss`). Graviton harness, bladevanes
     and prow armament were already valued (by the measured exchange); the control
     circuit's -1 Ld is worth little where the ship has no order worth taking.
   Rule to keep (owner): leech torpedoes do no damage, "do not apply any extra damage from
   this result"; each hit is an automatic Thrusters Damaged even on tables without one
   (engine: `combat.add_thrusters_crits`; AI: the effect only, `crit_effect_value` over
   `torpedo_salvo_pmf`; tests `test_dark_eldar_catalog.py`,
   `test_ai_de_movement_torps.py`).
   Done since: the hull-hit scale (see the session status), the move score's exact
   `FP_HITS * value_per_hit` conversion (To do 34), Brace's loss terms on it,
   `CRIT_VP_PER_HIT` gone. Still guessed, to replace:
   - `formations.turret_value`'s "half a chance a threat"; the fire guard's fallback
     (half a hit, inside a nested fire value);
     the escort finishing chance still one turn (`finish_chance`), capital ships now the
     rest of the game.
   - Poisson counts in `damage_vp` (exact counts are To do 30);
     `marker_hits`' boarding torpedoes at half a hit a hit (`raid_squadron_value` exists) and
     torpedo bomber salvos' shared turret kills; the move score's `TORPEDO_FP_EQUIV` (`torpedo_salvo_pmf` exists); `lost_ship_vp`'s 0.1 for an
     attacker's ship lost in the warp; `TELEPORT_SHIELDS_DOWN` 0.3 / 0.6 / 0.1 (the fleet's
     fire past the shields can give the chance).
   - Behaviour priors, harder to compute (the enemy's choice): `MOVE_TURN_WEIGHTS`,
     `DODGE_WEIGHT`, the re-roll bars (the option value of keeping a re-roll).
   - Genuine weights (preferences and horizons, for To do 1's tuning, not this item):
     `PHASE_DISCOUNT`, `LATER_TURN_WEIGHT`, `CRIT_HORIZON`, `FIRE_HORIZON`, `MINE_PHASES`,
     the scenario objective weights (what winning a scenario is worth in VP),
     `EASY_TEMPERATURE`.
34. Strategy candidates for every ship (owner: "a list of strategies all ships try out and
   then evaluate", not Dark Eldar flanking alone). Before the first slice each ship's move came from
   one-turn goals (guns to bear, range band, prow-on, rear arc, second target, support,
   Lock On next, boarding, safety, objectives), scored one turn ahead; hard / expert /
   master searched deeper but only over those one-turn candidates, so a plan whose first move
   looked poor (swing wide now to be behind the enemy next turn) was never tried. Plan: a
   strategy is a 2-3 turn plan with a destination relative to an enemy (or a friend /
   objective): flank left / right into its rear arc (Come to New Heading's two legs, Dark
   Eldar with no turning distance), hold the best range band (8 f), kite (8 c), cross the T
   (8 b), prow-on approach (8 d), close to board / ram (8 h), teleport reach (8 j), screen a
   carrier / the flagship, strike runs and disengaging. Every ship (and squadron, with one
   heading) generates the strategies its weapons and speed allow, turns each into this
   turn's first move towards its waypoint, and the strategies are evaluated over their
   turns in the sim (the expert's `lookahead_ai` machinery, for normal too at a small
   width), the enemy replying; the best strategy's first move is played, re-planned each
   turn. Owner's strategy notes and their status: see "AI: how it decides", Fleet strategy.
   First slice built (`src/strategies.py`, `tests/test_strategies.py`): `strategies_for`
   gives every ship flank left / right (the target's rear arc, 180 +- 45 degrees from its
   heading, at the range band or 10-30cm), hold the band (`_range_band`), kite (with
   `range_speed_edge`: between its reach and ours), close (boarding / ramming on, or our
   best bracket under 15cm), screen (escorts: 8cm off the flagship / a carrier towards the
   enemy) and the nearest edge (crippled); waypoints relative to the target
   (`plan_waypoint`: re-read each turn from where it stands). `AIPlayer._strategy_moves`
   makes each one's first move (`_head_for`, legal by `_candidate_validator`; not for
   Eldar MMS or a ship that can't turn). `LookaheadAI._plan_move_toward` searches them
   besides its `ROOT_MOVES` one-turn candidates (always, whatever their one-turn score),
   the sim ship following its plan for `PLAN_TURNS` 2 (`SimState.plans`,
   `_generate_best_moves`; the search's perturbations leave it alone), every root line
   judged over the same horizon (depth at least `PLAN_TURNS`, the extra turns one line,
   `beam`), so normal now looks 2 turns along one line. Deterministic cut:
   `NODE_BUDGET_FOR` sim turns a decision (normal 450, hard 550, expert 1100, master
   2800; about 330 a second, so each falls inside its time budget, which stays as a guard
   only), so seeded games replay; expert used to be cut by time. `BFG_SEARCH_STATS=1`
   shows the strategy chosen. Built 2026-12-10: the easy AI now adds every strategy's
   first move to its greedy candidate set and scores it normally; very easy remains
   deliberately simpler. Built 2026-12-10: strategy plans are carried at a ship/squadron
   key across their remaining turns, and simulated squadron mates share the same plan.
   Built 2026-12-10: flank and kite strategies use a three-turn horizon; closer,
   screen and hold-band plans remain at two turns. The search depth covers the longest
   selected plan. Built 2026-12-10: VP-valued movement terms now convert using
   `FP_HITS * value_per_hit` without a one-VP-per-hit floor; if the expected VP of a hit
   is zero, the term contributes zero because no firepower-unit conversion is defined.

4 (2026-12-04). Chaos daemonships: the upgrade and its limits, starting in the Warp, warp
   translation, spectral (untouchable, -1 Ld aura), materialising, haunting (repairs on 4+,
   regaining hits), crippled for VP once crippled; prompts with "Auto", the AI's choices
   (`src/daemonships.py`, `tests/test_daemonships.py`).
4 (2026-12-04). Inquisitors (Ld 9 / Lord Ld 10, one Ordo each, re-rolls), 1-3 in the
   Detachment, retinues, the Ordo upgrades (Battle Sisters, Celestians, hellfire sentry guns,
   Deathwatch kill-teams / Terminators, Grey Knight Purifiers / Paladins / Interceptors) and
   the Ordo checks (`src/inquisition.py`, `tests/test_inquisition.py`).
4 (2026-12-04). Veteran Bond-Captains (Rogue Trader Expedition: Ld 8, 50pts, one free re-roll
   for its own ship or squadron, one per two Men O' War; `booklet_options.
   veteran_bond_captain_options`).
4 (2026-12-04). God-fleet boons: Warp Beasts, Strands of Fortune, the Berzerker Tide's
   boarding criticals (`src/chaos_boons.py`, `tests/test_chaos_boons.py`).
4 (2026-12-08). Ork clans Bad Moons, Deathskulls, Blood Axes, Snakebites; More Dakka!; Nobz
   per 500pts (`src/ork_clans.py`, `tests/test_ork_clans.py`).
4 (2026-12-08). Ork Mob Rule (escort squadrons' command checks on their size, after
   another unit's failure too; `ork_clans.mob_ld`).
4 (2026-12-08). The Berzerker Tide's extra attack craft (`chaos_boons.tide_launch`).
4 (2026-12-08). Mark of Chaos Undivided before plain Leadership tests (disengaging,
   navigation, guided torpedoes, ramming, materialising and the scenarios' tests;
   `chaos_undivided.before_test`).
4 (2026-12-08). Abaddon's "You Have Failed Me for the Last Time..." (`src/abaddon.py`); Strands
   of Fortune now also after re-rolled navigation and guided-torpedo tests.
4 (2026-12-08). Lord Admiral Rath: the Pride of Bakka's random refits (the Imperial Ship and
   Weapon Refit effects, `src/refits.py`), bought re-rolls, his battleship, the 1500pt (and
   Abaddon's 1000pt) minimum; the pre-battle rolls shared by the window and the headless runner.
4 (2026-12-08). Kor'O'Mesme's Superior Pilots and Improved Logic Engines.
4 (2026-12-08). The Dominus Astra and the Se'arle O'Mesme (named flagships as options on the
   Emperor and the Custodian, with their commanders' fleet checks).
4 (2026-12-08). Ork clan authority over further ships (Big / Mega Boss slots), no mixed-clan
   squadrons, re-rolls only within a clan.
4 (2026-12-08). Inquisition: a Secret Ploys sub-plot per Ordo; the gun-cutter swap with an
   Inquisitor aboard.
4 (2026-12-08). Radical Inquisitors: the Hereticus Purgator vessel, the Malleus Marks of Chaos.
4 (2026-12-08). The AI's pass chances with Mob Rule; its re-roll choices weigh Abaddon's wrath.
5 / 4 (2026-12-08). Appendix 2's Engine and Xenos refits (all but Evasive Jets, Gravity Anchor,
   Jink Engines) and buying refits: Man O' War, Carrack, Xenos Cutters, the radical Ordo Xenos.
5 (2026-12-08). Jink Engines; Reload Ordnance while haunting (daemonships); a Xenos Cutter
   squadron's one refit.
5 (2026-12-08). Evasive Jets and Gravity Anchor: every Appendix 2 refit is built.
5 (2026-12-08). Rogue Trader Fortune: the Warrant of Trade, the rating and every cost
   (src/fortune.py), checked in the fleet builder.
5 (2026-12-09). A Fleet Detachment's men o' war count in the joined fleet by chassis subtype;
   one per Rogue Trader and Bond-Captain.
5 (2026-12-09). The Wolf-Pack's pirate strike cruiser refits.
5 (2026-12-09). The Planet Killer exterminating planets (low orbit, 60cm, the planet edge; Chaos
   loses when it is crippled or its gun is out); its Exterminator nomination fixed.
5 (2026-12-09). The Activated Blackstones combining their Super Mega-Death Shot, and the shot in
   Exterminatus.
5 (2026-12-09). The Kroot Warsphere's landing (+3 assault points).
5 (2026-12-09). The Wolf-Pack's pirate escorts under the convoy-ship rules, and the exemption.
5 (2026-12-09). The AI choosing to orbit a friendly space hulk.
5 (2026-12-09). Star forts' re-rolls and a commander aboard.
5 (2026-12-09). Docking at a star fort (halt, Burn Retros, the piers' repair dice and reloads).
5 (2026-12-09). The star fort's basilica under every quadrant's orders.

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

37. Cowardly AI (owner, 2026-12-09): Eldar and other fragile fleets no longer leave the
   table simply because staying is valued at the current position. Staying uses the
   enemy fire after the ship's best withdrawing move (`retreat_incoming_hits`), the
   Eldar moves score their true ends, and exposure is capped at the ship's value.
   Disengagement also values the guns shifted onto the rest of the fleet
   (`shifted_fire_loss`) and uses certainty equivalents with the current game margin
   when a turn limit applies. Forced disengage fleeing lasts only while its cause lasts,
   squadron mates account for coherency and rest-of-squadron disengage tests, and
   off-table values include escort-squadron mates. Cached off-table squadron values are
   now keyed by the full game-state stamp, so mate damage cannot leave stale AI value.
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
   Finished 2026-12-10: the team set-up dialog offers each side the fleets the selector's filters allow
   (`team_setup_ui.ask_teams(choices=)`, each member's fleet checked as the side's whole fleet);
   the Support Assets' unit limits were already checked on bought defences (`defence_purchase.choices`).

35. Machine-independent AI thinking (owner, 2026-12-02): the AI must decide the same on any
   hardware or load, so games and replays match everywhere (and online play, To do 23,
   needs it). Owner-approved parts a-c, built 2026-12-10:
   (a) minimax decisions no longer depend on `time.monotonic`; the wall-clock cutoff was
   removed. A deterministic work budget caps search instead, with elapsed time available
   only in optional `BFG_SEARCH_STATS` diagnostics.
   (b) Replaced whole-turn node counting with work units for candidate ship-move evaluations
   and ships advanced in simulated turns (`lookahead_ai.WORK_BUDGET_FOR`), so positions with
   more ships consume more of the budget. The budgets (normal 54,000; hard 66,000; expert
   132,000; master 336,000) retain approximately the prior scale on typical fleets.
   (c) Audited clock and call-order sources. AI craft-type maps now preserve catalog order,
   and squadron wave target ties choose the first target in launch order, not hash-set order.
   Added tests for wall-clock independence, fleet-scaled work accounting and deterministic
   target ties. Full suite: 2243 passed; a seeded game and replay check matched (310 rolls).
   Not changed by owner choice: `rng.game_random` shares a counter across AI decisions and
   cosmetic values; replay skips recorded AI draws, which can shift later cosmetic values.
   This compatibility issue is documented in `docs/INDEPENDENT_CODE_AUDIT_2026-12-10.md`
   and deferred.
