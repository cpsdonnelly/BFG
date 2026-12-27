# Owner rulings and rule-area notes

Moved out of CLAUDE.md (owner: keep CLAUDE.md small, it is read every session). Read the section for the rules area you are changing.

### Owner rulings

- **Working method: report, don't ask for approval (owner, 2026-12-10).** Instead of asking
  for approval, do the work, then tell the owner what was done so they can review it. When
  something is unclear, say what is unclear, shelve it (docs/OPEN_QUESTIONS.md for a
  blocking question, docs/UNCONFIRMED_READINGS.md for a reading built meanwhile) and go back
  to it later; don't stop the task for it. Other bots work on the repository at the same
  time: follow the claim system (docs/CLAIMS.md: fetch every working branch, claim before
  starting, one active and up to three next, own branch, own lines in shared status files).
  The owner's explicit "merge" is the go-ahead to merge to `main` (2026-12-10: fast-forwarded).
- **Learned evaluation and weight tuning (To do 12 and 1), owner:** don't start either until
  the owner says so. When they start, the experimental ML-driven AI stays separate: it never
  replaces the current AI (its own AI class / difficulty option, the existing normal and
  expert AIs and their weights left as they are).
- **Necron Deadly Awakening is for capital ships only** (update 59): only capital ships conserve
  power, awaken and score double; escorts act normally at normal VP, but an unsaved hit or raid
  on any Necron vessel, escorts included, raises the alert level.
- **Light cruisers in "per N cruisers" limits** (update 58): a light cruiser counts as a cruiser
  when its fleet list places it in the Cruisers category (e.g. the Corsair Aurora / Solaris, the
  Dark Eldar Succubus); one in a separate light cruiser class / list doesn't.
- **Tyranid weapons** (update 58): massive claws and feeder tendrils use Strength, not FP; the
  Proteus hive ship is a Defence (it moves as a battleship).
- **Leadership is rolled at game start** (Appendix 4, faction column; escort squadrons roll once
  and share it). Booklet ships carry `leadership_table` and Ld 0 until then.
- **Upgrades:** the old hand-written upgrades were removed. Booklet refits, options and fleet
  commanders are prose in each ship's notes and get added one at a time.
- **Towed ships** (Warden, Orca, Dhow) have no warp engines and need gravitic hooks in the fleet.
  This matters only for fleet building; gravitic hooks have no effect in battle.
- **Ship names:** the game's "Hero Class Cruiser" is the booklet's Hero Starship, and the
  "Messenger" is the booklet's Messenger Starship, an escort (the game wrongly lists it as a
  light cruiser).
- **Any damage can cause a critical hit (owner):** every point of damage goes through
  `combat.apply_damage`, which rolls the critical check (a 6, or the weapon's own lower
  number; small escorts take +1 damage instead): gunnery, lances, torpedoes, bombers, mines,
  ramming, the nova cannon, explosions, the Impaler's bladed prow, and (fixed this session)
  asteroid impacts, gas / dust cloud damage, fire damage in the end phase and an Ork looted
  ship's own goal (they used to take hits off directly). The exceptions follow their own
  rules: boarding actions, hit-and-run raids (assault boats, boarding torpedoes, teleports),
  a crit's own extra damage, Tyranid feeder tendrils (no normal crits), and Extended Duty's
  damage before the game. The unused old `terrain_effects.TabletopEffects` (a solar flare that
  logged its crit without applying it) was removed; `celestial.py` is the live one.
- **Escorts never become hulks:** they are too small. An escort reduced to 0 by anything,
  boarding included, is replaced by a blast marker (s.34). The "drifting hulk" result for
  ships boarded to 0 (s.32) applies to capital ships.
- **Victory points never double-count:** an escort squadron is scored once, as one unit.
- **Boarding and catastrophic damage (s.32):** a ship reduced to 0 by boarding damage becomes
  a drifting hulk with no catastrophic roll, but its boarding crit is still rolled. If that crit
  deals extra damage (Engine Room, Hull Breach, Bulkhead Collapse), the ship rolls on the
  Catastrophic Damage table. A crit with no extra damage leaves it a hulk.
- **Blast markers and speed (s.11):** the 5cm reduction takes effect at the point the ship
  touches a blast marker. If that leaves it with no movement (0 or less), it stops where it
  first touches the marker; otherwise it may carry on with what remains. This applies to All
  Ahead Full too.
- **Order of speed modifiers:** crippled (-5cm) first, then Burn Retros (halve), then blast
  markers (-5cm). A speed-25 crippled ship on Burn Retros touching a blast marker:
  (25 - 5) / 2 - 5 = 5cm.
- **Escort squadron off the table (s.8):** when an escort in a squadron moves off the table,
  the rest of the squadron takes a disengage test right away, and again at the end of each of
  its later movement phases. One test for the whole squadron, using the Leadership modifiers of
  its best-placed member (highest resulting Ld). A failed test has the normal effect for that
  turn; otherwise the squadron acts normally.
- **Movement is never rounded:** halving a speed gives an exact half (25cm -> 12.5cm), both
  for Burn Retros and for the half-speed minimum. Show distances as exact values too.
- **Ordnance attacks the first valid target it contacts** (now s.15). Friendly ships are
  valid targets for standard torpedoes but not for boarding torpedoes (now in s.16's torpedo
  types).
- **Cruisers are cruisers:** grand cruisers, battlecruisers, heavy and light cruisers all move
  as cruisers (10cm before turning; battleships 15cm, escorts any point).

- **Hulks drift only in their owner's movement phase** (export 8: Appendix 5 now says "in
  each of their subsequent movement phases"). A burning hulk's re-roll happens then too
  (Appendix 5 still says "each movement phase" for that). `resolve_hulk_drift(gs, dice, player=...)`.
- **"+D6cm on All Ahead Full" sources stack.** The Grey Knights Battle Barge's Sigils of
  Quickening (`sigils_of_quickening`) already give +1D6; a campaign upgrade such as Improved
  Thrusters would add another (`aaf_bonus_dice`).

- **Damaging a hulk:** a hulk that takes at least one point of damage rolls on the
  Catastrophic Damage table again. Standard torpedoes attack hulks (boarding torps pass over).
- **Splitting Heavy Gunz** between a target within 15cm and one further away shares the worse
  (15cm+) firepower, like target aspects with squadrons: a worse value may be used against an
  easier target, never a better one against a harder target.
- **"5+ / 4+R" armour** (Tau Explorer) is 5+ everywhere except the rear quadrant, 4+.
  Three-value armour (Ork cruisers 6+/5+/4+) is front / abeam / rear (`Ship.armor_vs`).
- **Random Ork firepower/strength is rolled when used:** direct fire when the weapon fires,
  after the target is chosen and has had its chance to brace; ordnance at launch, after the
  salvo is aimed (owner: "aimed first and then rolled"; the launch dialogs check the heading,
  then roll; the AI aims with the average and rolls as it launches). Once on the table a
  salvo's rolled strength is known and used (`ai_hazards.marker_hits`).
  `combat.weapon_fire_pool` fixes a weapon's pool on its first shot of the turn.

- **Blast markers and a ship's own shooting (owner ruling; s.11, s.13):** blast markers come
  into effect immediately, so they can affect later shooting in the same turn (lances and nova
  cannon never). But every macrobattery a ship fires at one target totals its firepower into
  ONE Gunnery table roll (s.13): no firing some, seeing the result and adding the rest at the
  same target; the only way to hold batteries back is to fire them at another target, which
  normally needs a target priority test (so the AI should weigh passing one to send spare
  batteries elsewhere when the total would overkill). Earlier / later shots happen only when
  a ship splits its batteries between targets, or has different gunnery weapon types (a
  strike cruiser's macrobatteries and bombardment cannon). For the second, s.13's Mixing
  Different Gunnery Weapons lets the player fire them simultaneously (all to-hit rolls first,
  so none takes column shifts from the others' markers, but all are committed even if the
  first kills the target); otherwise they fire in sequence and earlier markers shift later
  ones: a choice in the Fire dialog, and the AI uses it when committing everything is worth
  it. Siege Cannons: macrobatteries and bombardment cannons in one lookup, the macrobatteries
  making the dice beyond the cannons' firepower (so shifts and table losses fall on them; with
  fewer dice than the cannons' firepower, the cannons make them all); macrobatteries alone take
  an extra right shift (built so). Batteries before lances because lance hits absorbed by
  shields also place markers, which would shift gunnery fired after; battery markers never
  affect lances. Squadrons: one combined volley is one simultaneous attack (no shifts between
  its shares); a later separate volley is affected. Markers in the way: the line of fire,
  including markers in contact with either ship's base; Modern / Remastered add base contact
  as s.11 says (built so). Built: `combat.gunnery_kind` (macrobatteries vs bombardment
  cannons, Kustom Kannon, Eldar / lightning-arc batteries), `combined_battery` (each weapon
  reduced by its own modifiers, as capital ships halve individually in a squadron, then
  totalled; reading) and `resolve_battery_group` (one roll at a ship or as a squadron attack);
  the AI plans all its batteries' targets first (`_pick_target`'s overkill check) and fires
  one attack per target and type (`AIPlayer._fire_battery_groups`), re-picking for a group
  whose target an earlier attack destroyed, each attack seeing the markers in play, or all of
  a target's types together when the first type alone isn't expected to destroy it
  (judgement); the Fire dialog fires the same groups (`_fire_battery_groups`; a group's hits
  are applied before the next rolls) and offers "Fire different gunnery weapons together"
  for a ship with two gunnery types (`tests/test_combined_batteries.py`,
  `tools/gui_checks/battery_combine_check.py`). Not yet: the AI weighing a target priority
  test to send spare batteries elsewhere beyond what `_pick_target` already does.
- **Tactical Reserves covers macrobatteries only, not lances** (battle barges lose 25% of
  macrobattery firepower on All Ahead Full or Burn Retros; lances still halve).
- **Defence turrets (s.28; owner ruling this session):** a ship's turrets defend against
  attack craft or against torpedoes and mines in one phase, not both, and vice versa
  (`ordnance.turrets_blocked`, `mark_turrets_used`, reset every phase in
  `TurnController.begin_phase`). The split blocks shoot-down rolls only: bombers' attacks are
  still reduced by turrets after they fired at torpedoes / mines. A ship touched by both kinds
  in one phase chooses (`ordnance.choose_turret_target`: AI by expected hits saved, a human via
  `GameState.turret_choice_hook`). Orks (`ork_turrets`) hit on 5+ and fire at everything
  (Xenos, Turret Defences). The kustom Extra Turrets is +2 Turrets (max 6) on ordinary ships
  (built); "hit on 4+" is the Ork Space Hulk's version (not playable yet).
- **Bombers always attack the lowest Armour value** (a rule, s.20; the owner asked for it to be
  applied everywhere), whatever side they come from:
  the engine (`ordnance.resolve_bomber_attack`), the wave planner / "Best split"
  (`waves.wave_plan_inputs`), bomber vs assault boat values (`waves.bomber_squadron_value`),
  multi-role suppression, AI strike targeting and the AI's hazard maths for incoming bombers
  (`ai_hazards.marker_hits`, fixed: it used the Armour facing the bombers). Torpedoes use the
  facing they hit.
- **Forward-firing arcs (Tau "(L/F), (R/F)", owner):** the booklet's paired mounts load as two
  weapons with arcs left+front and right+front, so every AI planner (move score `_arc_score`,
  firing `_valid_targets`, threat model `_mount_bears` / `enemy_fire_plan`, squadron volleys)
  lets both sides' guns fire at a target ahead, never both broadsides at one target abeam.
  The threat model also allows the enemy's next turn, using each ship's own turn angle (owner:
  not all ships are the same; the Tau Protector turns 90 degrees, the Hero 45)
  (`ai_hazards._mount_bears`, `hit_and_run._weapon_can_bear`; `tests/test_ai_forward_arcs.py`).
- **Hazards in the AI's target choices (owner check):** gun values include column shifts
  (blast markers / dust in the line of fire or in contact, range; lances and nova cannon
  unaffected, s.11); asteroid fields, planets, warp rifts and hulks block direct fire
  (`los.check_los`); ordnance values use path survival mirroring the engine
  (`ai_hazards.ordnance_path_survival`): torpedoes detonate on planets / asteroid fields / warp
  rifts, die on a 6 in dust clouds and blast markers (seeking 5+); attack craft die on a 6 in
  asteroid fields, dust clouds (owner ruling) and blast markers, to warp rifts outright, and
  ignore planets. Owner: attack craft, and less so torpedoes that can turn, may move round
  obstacles (`ai_hazards.best_route`, up to two waypoints; AI craft fly them, a human's go
  straight at the target given). See "AI: how it decides".
- **Fighta-Bommerz are Fighta-Bommerz:** multi-role fighter + bomber; D3+1 attacks that
  turrets never reduce below 1, and no turret suppression.
- **Bought torpedo types** (Imperial Navy, Chaos: "+5 per torpedo strength", **capital ships
  armed with torpedoes only**, export 13): one type per ship, carried in addition to its other torpedoes and chosen at each launch
  (`booklet_options.torpedo_type_options`, ship rule `torpedo_type:<key>`,
  `ordnance.torpedo_kind_options`): short burn, barrage bombs, guided. The Navy "+50 to roll
  once per game for Seeking/Melta/Vortex" works like Chaos Anointed Munitions: per ship, a D3
  at game start (`torpedo_roll:d3_anointed`, `ordnance.roll_torpedo_types`). Mechanicus
  "refitted torpedoes +Npts" and Ork "looted torps +20pts" roll a D6 per ship at game start
  (`torpedo_roll:d6_refitted`). Seeking, melta and vortex are one salvo **per ship** per game
  (`Ship.once_torps_used`). Barrage bombs' low-orbit and assault-point rules wait on low orbit.
  Chaos torpedo tubes always carry boarding torpedoes too (`booklet_ships.convert_row`).
- **The hit-and-run toggle covers every raid (owner):** with `GameState.rule_hit_and_run` off,
  assault boats, boarding torpedoes and teleport attacks are disabled for the players too.
  Assault boats (incl. Sharks) aren't offered in the launch dialogs and can't launch
  (`ordnance.craft_type_allowed`, checked by `launch_attack_craft` and the AI); multi-role
  craft (Thunderhawks, Gun-Cutters) still launch as fighters / bombers, only their raid mode is
  off. Boarding torpedoes aren't offered (`torpedo_kind_options`) and a boarding launch fires
  standard torpedoes (`launch_torpedoes`). Teleports need both `rule_teleport` and
  `rule_hit_and_run` (`check_teleport_eligibility`, `end_phase_panel`)
  (`tests/test_raids_toggle.py`; tests that play raids use `conftest.make_gs_raids`).
- **Optional-rule toggles audit (owner: a disabled rule is off for players and the AI):**
  boarding (`rule_boarding`): declaration (`movement_dialog._offer_boarding`) and resolution
  (`end_phase_panel._resolve_boarding_actions`) both check it; ramming (`rule_ramming`): only
  declared on All Ahead Full when on, and only a declared ram resolves (`movement_panel`);
  teleport and hit-and-run: above; Remastered blast markers / spill-over: settings mode, read
  by the engine. The AI boards and rams (To do 8 h) only with `rule_boarding` / `rule_ramming` on. Fighting Sunward, Solar
  Flares and Radiation Bursts (s.40) are built (`src/celestial.py`, To do 6).
- **Turret suppression, Remastered mode (owner ruling; Remastered p.82 is the source until the
  booklet adds a "Remastered differs" note to s.27):** the Advanced toggle
  (`rule_turret_suppression_remastered`, shared with the planner via
  `optional_rules.set_suppression_rules`) is kept and follows p.82 exactly: each fighter in a
  wave of bombers attacking a ship adds +1 attack to the wave's total attack run (not +1 to
  each bomber's roll), whether or not turrets shoot that fighter down; the bonus can't exceed
  the bombers surviving turret fire and needs at least one; fighters intercepted by defending
  fighters / CAP add nothing; turrets remove fighters before any other ordnance; bombers still
  roll D6 - turrets (minimum 0) with the bonus on top. No fixed-attack or re-roll bonus in this
  mode: "exactly 3 attacks (4 for bombers that re-roll)" is XR only (s.27, XR p.32) and stays
  the default. Code: `waves.ship_attack_plan(..., remastered)` (fighters first, "bonus" on one
  bomber), `ordnance.resolve_bomber_attack(bonus_attacks=)`, `waves.wave_split_value` (the
  wave planner and AI follow the mode). Tests: Remastered's two worked examples (Emperor wave
  vs a 3-turret Devastation, no CAP, turrets kill three fighters: 3 bombers + 5 fighters ->
  D6-3 each + 3; 4 + 4 -> D6-3 each + 4) in `tests/test_remastered_suppression.py` and
  `tools/gui_checks/remastered_suppression_check.py`.
- **Dark Eldar ordnance (owner):** every Dark Eldar torpedo and attack craft but mines has
  flickerfields (fighters, bombers, torpedo bombers, assault boats, Impalers: enemy turrets
  +2 to hit, max 6+); Raptors and Impalers are resilient 4+; plasma torpedoes are standard
  torpedoes that must re-roll misses (Voidraven salvos too; not leech or boarding
  torpedoes); Impalers are a special type of assault boat, so they follow the assault boat
  rules (off with the hit-and-run toggle, like every raid) and leave at the start of their
  owner's turn (both turn systems). The AI counts all of it (`ai_hazards.torpedo_p_hit`,
  `craft_turret_p`, `_turret_kills(ship, marker)`, `waves.impaler_value`, the Impaler fuel
  deadline in `_strike_option` / `plan_strike_targets`).
- **Attack craft orders (s.18):** each squadron keeps a target (`craft_target_id`: enemy ship,
  enemy ordnance, or a friendly ship to escort) and flies straight at it up to its speed every
  time ordnance moves; without one it carries straight on. Players set targets with "Attack
  Craft Orders"; the AI re-targets its craft each ordnance phase.

- **AI difficulty (owner):** very easy and easy look 0 turns ahead (no search), normal 1
  (now 2-3 along one line: every root line is judged over the longest selected strategy, To
  do 34), hard 3, expert 5, master 10 or to the end of the game, whichever is shorter. Easy plays for
  the most expected VP like normal (every value and planner), adds every strategy's first move
  to the greedy candidates (To do 34), and only without the lookahead;
  very easy makes the simplifications (the closest valid target, owner, Lock On whenever an enemy is in
  arc now, moves scored on guns and hazards only and picked by softmax, simple ordnance, no
  squadron volleys / hulk or ordnance shots / disengaging / boarding / ramming / teleports;
  re-rolls and Brace by expected VP as the others): every `difficulty == "very_easy"` in
  `ai_player.py` (it was "easy" before the split). Game times: very easy ~8s, easy ~80s
  (the planning is most of normal's cost). Built:
  `lookahead_ai.DEPTH_FOR`, all four through `LookaheadAI` (minimax over the deterministic
  sim for movement, one level a full turn of both sides' moves and fire; the rest of their
  play is the normal AI's), `_depth_now` (capped by the turns left), run off the Tk thread
  (`GameFlow`). Each level keeps the best few lines (`BEAM_FOR`: normal 4; hard 4, 3; expert
  4, 3, 2; master 4, 3, 2, 1 then one line on to the tenth turn; judgement), cut by a
  deterministic work budget (`WORK_BUDGET_FOR`: normal 54000, hard 66000, expert 132000,
  master 336000). Work counts scored candidate ship moves and ships advanced in simulated
  turns, so positions with more ships consume more of the budget. No wall-clock cutoff
  changes a decision; elapsed time is optional diagnostics only. `BFG_SEARCH_STATS=1`
  prints each decision's depth, lines, cuts, work units and elapsed time.
  Games: normal ~136s since the planner (~70s before it, ~25s before it searched), hard
  ~60-90s before the planner, master several minutes; seeded games repeat exactly.
  Search depth is not the value horizon (owner question, explained): the depth counts turns
  of moves played out in the sim; the value of a hull hit (`ai_hazards.hits_vp`) is a
  formula, the same at every level, that assumes the enemy keeps firing to the turn limit or
  `FUTURE_TURNS` 6 (next turn from the fire that can reach the ship, later turns a share of
  the enemy fleet's guns; no ship moved). It feeds the one-off decisions (targets, Brace,
  re-rolls, ordnance, orders) and, through `value_per_hit`, the move score that ranks the
  search's root moves; the sim's own leaf doesn't use it (VP banked + one more turn's
  swing). Whether that span should shrink with the difficulty: Open questions 2.
  Alternate activation uses the normal AI without the search for all of them (no
  per-unit search yet).

### Player choice prompts: "Auto (best)"

Owner request: the player's choice prompts have an "Auto" button that picks what the AI's
expected-value logic would (owner: on screen it is only ever labelled "Auto", never "best",
so players don't read it as the AI telling them how to play; "Auto split" in the launch
dialog, "(Auto: <aspect>)" in Combine Squadron Fire) (`src/choice_dialog.choose`; closing the window takes it
too): Leadership-test re-rolls and guided torpedo re-rolls (`ai_rerolls.should_reroll`),
Wings of Fury raid re-rolls (`hit_and_run.best_raid_reroll`, below), Mark of Tzeentch re-rolls (9+ own / 5-
enemy), the turret split (`ordnance.choose_turret_target`) and multi-role turret suppression
(`waves.best_mr_suppress`), multi-role attack mode (`waves.best_attack_mode`). GUI checks that answer these prompts must stub `choose`.
The Combine Squadron Fire aspect choice defaults to "Best for expected hits" (shown beside
it). The Brace prompt has it too (`choice_dialog.yes_no` with `ai_should_brace`; GUI checks
that answer Brace replace `choice_dialog.yes_no`), and so do the special-order re-roll prompts
(`special_orders_ui`, `should_reroll`) and the Vault of Technology chooser (the AI's Advanced
Shields).

Wings of Fury re-rolls (owner guidance): re-roll when a fresh D6 is worth more on average than
the result in hand (`raid_result_value`, in expected VP, using the crit after the cascade,
`raid_crit_preview`). Engine Room is +1 hit; an armament crit is worth the expected hits its
weapons would score on the raiding player's ships (`armament_threat_value`). Owner ruling
(extends the earlier "in arc and range now"): what the weapons threaten at the target's NEXT
shooting phase, weighted by the chance damage control hasn't repaired the crit by then
(`p_crit_unrepaired`: D6 per remaining hit, 6s repair, halved touching a blast marker; one end
phase when the raid lands in the raider's turn, two when in the target's own turn). An allied
ship counts if it is within range + the movement before that phase (the target's move, plus
ours in the two-end-phase case) and in the weapon's arc now (full) or after one turn of the
target's turn angle (0.75) (`_weapon_can_bear`). A disable that threatens no allied ship then is
worth nothing and is re-rolled; long-ranged, heavy weapons count most; a location already
knocked out counts nothing. Beyond the next phase (To do 2, done): the crit also counts at the
target's later shooting phases, up to `CRIT_HORIZON` 3 (judgement) and the turn limit, each
with two more end phases of repairs, a game turn's more movement in the reach (both ships) and
the `phase_weight` discount (1, 0.36, 0.26), so a weapon out of reach next phase is worth a
little rather than nothing (`hit_and_run._crit_shooting_phases`). Escorts: 1
damage on 4+, so Space Marines (+1) re-roll a 1 or 2. Armament crits now also silence the
AI's weapons (`combat.weapon_disabled_by_crit`, shared with the fire dialogs; it used to be
UI-only, so the AI kept firing knocked-out weapons).

- **Parking in an asteroid field in high orbit (owner check):** high orbit (s.41, "ships do
  not need to move") is built as no minimum move in a planet's gravity well
  (`optional_rules.high_orbit_planet`, `movement.get_effective_speed`; the end of the movement
  phase no longer demands a move from a ship with none; the table's terrain registered by
  `TurnController` through `set_phenomena_source`); not yet its free turns towards the planet.
  Asteroid fields (s.39): the navigation test is taken by a ship whose move passes through or
  touches a field anywhere along its path (`movement._asteroid_fields_on_path`), never by one
  that doesn't move; ordnance meets terrain anywhere along its move
  (`check_ordnance_vs_phenomena(start=)`: bombers launched from inside a field roll the 6);
  ships both inside one field may fire at each other within 10cm, half firepower
  (`combat._in_field_together`), no close range shift, never when crippled or braced
  (`los.check_los_ships`); every other line through a field is blocked. So a carrier can park
  inside a field in a gravity well, untouchable by direct fire from outside, launching bombers
  that each roll a 6 to leave; the AI doesn't seek this out (`tests/test_asteroid_high_orbit.py`).
  Launching inside a field (owner confirmed): a torpedo salvo placed in contact with a field
  detonates at launch (`ordnance.launch_in_asteroids`, from every launch path in `actions`);
  attack craft test as they move out on their first move, like blast markers: a wave rolls
  once for the whole wave (its lead; the wave goes with it), a lone squadron for itself (s.25,
  s.39). Tau missiles' per-point strength roll is their own rule, not this.

### Brace for Impact (s.7)

Declared before any combat rolls for an attack (to hit, scatter, turrets, weapon strength,
crits), after checks that decide whether the attack happens (target priority).
`CombatPanel._brace_before_attack` asks the target's player (the AI decides for its own ships
with `ai_should_brace`) before the Fire dialog, the squadron dialogs, AI fire (`AIPlayer.brace_fn`)
and torpedo / mine / bomber-wave attacks roll anything. A squadron tests once and braces
together. Hit-and-run raids keep s.31's order (brace after turret fire). Nova cannon: the
targeted ship is asked before the scatter roll. Engine-side attacks call
`combat.offer_brace`, which uses `GameState.brace_hook` (set by GamePanel, main thread only):
ramming (both ships, after the Leadership test), exploding ships (each ship in the blast,
after the radius roll) and asteroid fields (after a failed navigation test).

### Faction rules in the catalog

`booklet_ships.faction_special_rules` turns ships.json `faction_rules` into engine special rules:
Space Marines and Grey Knights get `space_marine_crew` (boarding +2, raids +1, enemy raids -1)
and `teleport_assault`; Grey Knights also `knights_of_titan` (re-roll a lost boarding action)
and roll Ld on the Astartes table; Rapid Strike Vessels ("no Space Marine rules apply") roll on
Default. Orks get `ere_we_go` (auto-pass All Ahead Full, +3D6cm). Built-in "+D6cm on All Ahead
Full" is `improved_thrusters`; Venerable Battle Barges are `venerable` (VP 50% / 125%).

### Ship options and fleet commanders

`src/booklet_options.py` holds booklet options as fleet-builder upgrades (effects: stat deltas,
set fields, weapon swaps, re-rolls; restrictions: one per group, requires, fleet-unique, Strike
Cruiser Variant limit). Space Marines so far: Secondary Shield, the three Strike Cruiser
Variants (Tactical Flexibility -10pts unless the fleet takes a Chapter tactic), Master of the
Fleet (Ld 10, 0-3 re-rolls, Terminator honour guard, one Chapter tactic +15pts). Honour guards
double teleport range; Veteran 2D6 keep best, Terminator 3D6 keep best two (two raids).

Other factions' fleet commanders (`booklet_options.COMMANDERS`, `fleet_commander_options`,
on capital ships): Navy Vice / Fleet / Solar Admiral (Ld 8/9/10, 50/75/100, 1 free re-roll,
+1/2/3 for 25/50/75), Chaos Lord / Warmaster (Ld 8/9, 50/75, 1 free, +25/50), Archmagos
Explorator (Ld 9, 50, no free re-roll, +25/50), Tau Kor'el / Kor'O (Ld 8/9, 50/70, 1 free,
+25/50), Rogue Trader Lord Captain / Venerable Lord Captain / Pirate Captain. Owner rulings:
the Archmagos and Tau re-roll costs (25 / 50, Imperium p.17, Xenos p.99); Ork Bosses
(Warboss 40, Big Mek 40, Freebooter Kaptin 30) have no Ld of their own (the ship's rolled
Ld; a Kaptin adds +1, `ld_bonus:1` in `fleet_loader.roll_starting_leadership`) and get
re-rolls only from a title (Big Boss 1 +20, Mega Boss 2 +40). Each list's `commander`
(`fleet_lists._attach_commanders`): required for more than 750 pts (see below),
Explorator 1000+, Green Tide one Boss at 500+ and at most one per 500pts, a Rogue Trader
detachment always; a Tau Custodian needs a Kor'O. Secondary commanders: see "Not yet
matching the booklet" (commander re-rolls). Kustom upgrades, two clans and the named
commanders are built (To do 4). Not yet: several Ork Bosses' re-rolls (the engine keeps one
re-roll pool, on the flagship). Export 31 settled it: a commander is required
for a fleet of **more than 750 points** (core s.5; `required_at` 751), except where a list says
otherwise (Banisher "at least 750", Explorator "1000+", Green Tide "500+"). Owner ruling,
booklet updates 33-34: commander re-rolls (fleet and secondary) are lost on Bridge Smashed
**or** when the commander's ship is destroyed (`TurnController`), and the opponent then
scores the commander's cost, which is part of that ship's points value (options add to
`points_value`, which `victory_points` scores).

Imperial Navy profile refits (`booklet_options.navy_refit_options`, matched on each note's
text): weapon swaps (`remove_weapons` + `add_weapon`), range / firepower changes
(`modify_weapons`, matched by name and range: Mercury and Tyrant have two weapons of one
name), extra craft types (`add_craft`, assault boats +5), Targeting Matrix, Extra Turrets,
the grand cruisers' "one of" group, the Cobra's improved sensor array (Enemy Contacts +2).
Torpedo types bought for a refit's torpedoes need that refit; a refit that removes the
torpedoes excludes them (`excludes_group:`). Built in from notes: Mercury `catastrophic_3d6`,
Sensors `ld_always:1` (+1 Ld after the roll or a commander's Ld, max 10; Comms Uplink too).
Battlefleet Bakka: starred classes +1 Turret when taken from that list (`stat_changes`,
`fleet_lists.list_stat_changes`, applied at fleet save), Veteran Captains (+1 Ld max 10, 30,
0-3, re-roll +15) replace Strategic Commanders and Fleet Defence Turrets (+5) are offered
only there (`list_options`, `list_excludes`), Mechanicus cruisers in the battlecruiser places.
Armageddon Sector: Master of the Fleet may be its commander (`extra_commanders`); its Space
Marine ships are allies of convenience (no Chapter tactics, `no_tactical_flexibility`).
Space Marine lists (update 18): Master of the Fleet on any SM capital ship, on a battle barge if
the fleet has one (the Ultima / Venerable Battle Barge if present); veteran honour guard +10;
Dominion Space Marine Captains (Navy reserves, Astartes Ld table); specialist torpedoes;
Chapter tactics only in SM fleets; Dominion reserve rules and nova cannon limits
(`nova_per_points`) in `fleet_list_errors`.
Mechanicus Gifts (`booklet_options.MECHANICUS_GIFTS`, one per capital ship): crippled
values go through `Ship.crippled_value` (Emergency Energy Reserves), Advanced Shields'
capacitors in `combat.apply_damage` (`rolled_to_hit=False` for explosions), Vault of
Technology rolled at game start (`mechanicus.roll_vault_of_technology`, main.py).
Option effects are applied by `ship_catalog.apply_upgrade_effect`.
Demiurg (Xenos p.91-94, p.101): War Host list `tau_demiurg_war_host` (no commander; War Host
re-rolls on `Ship.war_host_rerolls`, any Demiurg vessel, never lost); absorber fields
(`movement.collect_blast_markers`, `blast_markers_to_slow`), cutting beam
(`combat.cutting_beam_firepower`, `chapter_tactics.weapon_range`), phenomena immunity
(`terrain_effects`), Demiurg VP (`victory_points`). Owner ruling: the Bastion's modular bays
are S2 launch bays or S4 torpedoes, chosen at each launch (`Ship.mark_launched` unloads both).
Chaos (update 25): Marks (`mark:<god>` rules; Khorne troops, Nurgle +1 hit, Slaanesh
`movement.slaanesh_penalty`, Tzeentch `combat._tzeentch_reroll` with `GameState.crit_reroll_hook`),
Chaos Space Marine crews / Terminators, per-list limits in `fleet_lists._chaos_option_errors`
(each list's `chaos_options`). Boarding crew bonuses: largest only (`boarding._CREW_DAMAGE_BONUSES`).

Chapter tactics (`src/chapter_tactics.py`): chosen on the Master of the Fleet as
`chapter_tactic:<key>`; `apply_fleet_tactics` (game start, in main.py) copies it to the
player's Space Marine ships. Checked against the booklet text (s.03): Wings of Fury "may
re-roll" raids, so the owner chooses per raid (`GameState.raid_reroll_hook`, asked by GamePanel;
the AI and "Auto (best)" use `hit_and_run.best_raid_reroll`, see above); Tactical Reserves' 25% reduction rounds the result up,
like "half firepower (rounding up)", macrobatteries only; Pack Hunter needs a combined boarding
action (two or more of one squadron) against a larger ship; Lightning Thrusters vanguards
"either fire macrobatteries at full effectiveness or turn up to 45°". Its fleet-list part (up to 4
vanguards count against the strike cruiser maximum) is in `fleet_lists` (the vanguards'
`lightning_thrusters` section key). The other six also match s.03 (Dark Age, Siege Cannons, Shadow
Engines, Promethean Unguents, Heed the Machine Spirit, Tactical Flexibility), except:
Promethean Unguents barrage bombs hit on 4+, place a blast marker per hit (no damage) and
halve turrets for the next ordnance attack that turn (`Ship.turrets_halved_turn`,
`ordnance.ordnance_turrets`); Shadow Engines' "no effect against Tyranids or Necrons" has no
faction to apply to; Heed the Machine Spirit is always taken when a save fails (no prompt).

### Optional blast marker rules (s.11)

Advanced settings "Blast marker rules" (`GameState.blast_marker_rules`: standard / modern /
remastered). The engine reads the mode from `src/optional_rules.py` (`set_blast_rules`, set by
TurnController and the settings dialog): gunnery shifts in `combat.get_column_shifts`
(`blast_gunnery_shift`), ordnance vs ships in contact in `ordnance_movement._resolve_ship_contacts`.
Overlapping bases count for every effect (`geometry.count_blast_markers_touching`); the
Remastered spill-over limit is a separate checkbox (`rule_remastered_spillover`).

### Shooting by Squadrons (s.8)

`combat.plan_squadron_volley` / `resolve_squadron_volley`, used by the "Combine Squadron
Fire" dialog: firing ships are grouped by aspect fired at, range column shift, the target
ships they can hit and the Armour each needs; each group makes its own gunnery lookup
(escorts total then halve), and dice are combined into one attack per target set and
Armour values. Against one ship all hits are applied together; against a squadron each
group of firers seeing a different mix of aspects chooses the aspect (dialog comboboxes,
default "Best for expected hits": `combat.best_aspect_choice` / `volley_expected_hits`,
the aspect per group of firers giving the volley the most expected hits; the AI's volleys use
it too), each attack resolves separately with hits nearest first.
Owner ruling: blast markers placed by one group don't make the target harder to hit for
the others (every group's column shifts come from the markers before the volley), but
shields knocked down by one group stay down for the rest.

### Waves of attack craft (s.25)

`src/waves.py`: a wave is the markers sharing `wave_id`, ordered by `wave_order` (fighters,
then multi-role fighters, then the rest), formation "close"/"loose", stacked on the lead.
Launch dialogs (single ship and combined squadron) have "Launch as one wave" (on by default;
never for CAP); the AI launches each ship's craft as a close wave. A wave moves as one marker
at its slowest speed with one blast / terrain roll (`ordnance_movement`), interacts with
ordnance lead-first in repeated passes (`ordnance._interaction_pass`, `waves.is_lead`), is
removed whole by one hit from shooting (`waves.whole_wave_ids`), and against a ship it must
attack takes one turret roll (kills from the front), then attacks; surviving fighters in
the wave suppress one bomber each (exactly 3 attacks; Fighta-Bommerz never suppress), and the
whole wave is removed afterwards (`waves.ship_attack_plan`). Lone squadrons are their own
group: each faces turrets separately, and a fighter that isn't in the wave no longer
suppresses. Attack Craft Orders give a wave one target and can split squadrons off (alone
or as a new wave in the same formation; they never rejoin). The board labels waves "xN C/L".
Multi-role fighter-bombers (s.27) may suppress turrets instead of attacking, chosen before
the turrets fire (`waves.apply_mr_suppress`: suppressors to the front, at least one squadron
attacks; AI `waves.best_mr_suppress` by expected hits, a human via
`GameState.mr_suppress_hook`; Fighta-Bommerz never). Fleets without multi-role craft get a "Best split"
button in the single-ship launch dialog (`waves.best_wave_split`: fighters vs bombers for one
wave from the wave size, the chosen enemy ship's turrets incl. massed, its enemy CAP
fighters, Armour and resilient saves; `OrdnancePanel._best_split_plan`). Its inputs (target, bays, turrets,
massed, CAP, Armour) are filled from the chosen target, nearest first, and can be edited, e.g.
for CAP the enemy is expected to launch before the wave arrives; "Reset" refills them.
Resilient saves (s.23) for own fighters, bombers and enemy CAP (`waves.cap_survivors`: CAP
intercepts first, a passed save keeps the squadron in play as the lead with its save used;
turrets ignore saves). The wave size may be less than the bays: "+ lone fighters" launch
outside the wave (e.g. to intercept torpedoes), "+ CAP fighters" go on CAP for the Protect
ship, all in the same launch. Combining ordnance launches (s.15):
only members of one squadron (escorts or capital ships) in contiguous base contact. Not yet: bombers that re-roll attacks
(+1 when suppressed) don't exist yet; resilient
squadrons don't stop or split (interactions happen after movement, so it rarely matters).
CAP vs incoming craft (s.26, `waves.resolve_cap_vs_group`, `OrdnancePanel._cap_vs_group`): on
contact, before Brace and the turret roll, each of the ship's CAP squadrons intercepts the
group's current lead (fighters lead), any enemy craft group including fighters alone; s.23
saves (once per phase; a squadron that saved stays lead / keeps intercepting without a save;
both passing removes both, also in `ordnance.resolve_fighter_intercept`).

### Fleet lists (s.4)

`src/fleet_lists.py` (Navy, Mechanicus, Space Marines, Inquisition) and
`src/fleet_list_data_other.py` (Chaos, Orks, Tau, Rogue Traders) transcribe each faction's
Fleet Composition: sections with their ships at the list's costs (Bakka's premium), section
maxima, "one per N cruisers" ratios, "one per N pts", 0-1 uniques, minimum fleet sizes,
reserves (one per 3 of each type; Bakka 4; Dominion's own ratios), detachments (`kind:
"detachment"`, `joins`), options only some lists allow (`list_options`: Inferno torpedoes in
the Inquisitorial Fleet Detachment) and Lightning Thrusters' vanguards. `fleet_list_errors` is
called by the fleet builder's validation. The fleet builder picks a list per fleet (the
faction's first by default; "No fleet list" plays without restrictions, s.4), shows the
catalog by section, then the chosen detachment's ships and the reserve lists' ships, and saves
`fleet_list`, `detachments` and each ship's `fleet_list`. Older fleet files load with no list.
Rules a list can't check yet are in its `unenforced` text. Not yet: more than one detachment, "can't take more
copies as reserves than its own list could field", reserve-only refit rules. Support assets
have no list (they're scenario units).
Owner rulings (fleet lists, export 15):
- Points-based limits use what the fleet is worth (its actual total), not the game's points
  limit: "for every full 750" rounds down, "(or portion thereof)" rounds up (`or_part`).
- Chaos ratios count only what each list names: battleships and grand cruisers one per three
  cruisers and/or heavy cruisers, heavy cruisers one per two cruisers; light cruisers (0-6)
  don't count. Imperial Renegades are Chaos ships in all respects: a renegade cruiser counts
  as a cruiser for the ratios (renegade light cruisers don't); they aren't reserves; "six
  escorts and/or one cruiser" per full 750pts allows both.
- A Rogue Trader Fleet Detachment joins any fleet but Necrons / Tyranids, Orks included (not a
  reserve). The Crusade (Inquisitorial detachment only) and Banisher lists still refuse it.
  An Expedition's supporting fleet is one faction, never Orks, Dark Eldar, Necrons or
  Tyranids; any Space Marine list may be it, and then no Demiurg, Kroot or other xenos ships.
- Nicassar: every Rig needs four Dhows bought with it; towed escorts need gravitic hooks of
  their type (`towed_errors`, every fleet; capacities from the profiles as `hooks:<type>:<n>`).
- Space Marine battle barges (both lists): one per 1000pts or portion thereof; (0-1) Chapter
  Flagship (a Venerable Battle Barge, the Ultima or a Space Marine Battle Barge) needs a
  1000+pt fleet; (0-2) Command Ships (Space Marine Battle Barges). Venerable strike cruisers:
  with 1000+pts, one per three standard strike cruisers (variants count), at most two.
- Venerable Strike Cruisers (Imperium p.137): `booklet_ships.venerable_strike_cruiser_rows`
  makes "Venerable Strike Cruiser (<class>)" from every non-unique Navy / Chaos grand cruiser,
  battlecruiser and heavy cruiser (17): +25pts, Space Marine rules only, VP 50% / 125%,
  Thunderhawks only with each hangar's bay strength halved (rounding up), boarding
  torpedoes free; nova cannon ships get the Strike Cruiser Prow built in for 10pts less.
  Options (`venerable_strike_cruiser_options`): Strike Cruiser Prow (free with 6+ prow,
  else +25; removes Ablative Prow Armour, "lost if prow torpedoes taken"), short burn +5 or
  barrage bombs +10 instead of boarding torpedoes. The base profile's own special rules
  apply (Ablative Prow Armour, `ablative_prow_armor`, now set from notes for all six booklet
  ships that have it); its refits don't. Owner ruling: each hangar is halved separately
  (port S3 + stbd S3 -> 2 + 2). Designing a Venerable Battle Barge (guidelines agreed with the opponent) isn't built.
- Demiurg commerce vessels: fixed Ld (Stronghold 10, Bastion and Citadel 9), -1 per point of
  damage to a minimum of 5; Bridge Smashed deals one extra damage instead of -3 Ld
  (`combat.demiurg_leadership`).

### Engine notes and gaps (export 7 audit)

- Torpedoes attack ships touched anywhere along their move (`geometry.torpedo_first_contact`,
  facing taken from the contact point); attack craft flying straight without a target and
  torpedo-vs-torpedo collisions are still checked at the end of the move only.
- Commander re-rolls (s.5) are offered for command checks (special orders), disengage tests,
  guided torpedoes and, via `GameState.ld_reroll_hook` / `movement.fleet_reroll_offered`
  (GamePanel asks; the AI spends by importance in expected VP, `ai_rerolls.should_reroll`,
  see docs/HANDOFF.md "AI design"), Brace for Impact, target priority,
  asteroid (non-escorts; escorts have their own re-roll) and warp rift navigation.
  Secondary commanders (`booklet_options.SECONDARY`): Navy Strategic Commander (+1 Ld max 9,
  30pts, 0-3, re-roll +15), Chaos Aspiring Champion (+1 Ld max 9, 30, re-roll +15), Mechanicus
  Magos Explorator (Ld 8, 25, 0-3). They share the commander option group (one commander of
  any kind per ship); `ld_bonus:1:9` is added after the starting Ld roll; their re-roll is
  `Ship.own_rerolls`, usable only for that ship or its squadron and spent before the fleet
  commander's (`TurnController.get_fleet_rerolls / use_fleet_reroll(player, ship)`). Also built (To do 4):
  Inquisition Elite Daemonhunters (Banisher Fleet, Grey Knights Brother-Captain or Ordo Malleus
  Inquisitor, Ld 9, 30, one free own re-roll, 0-3 together: `fleet_max_group:`) and Elite
  Captains (Inquisitorial Fleet Detachment, +1 Ld max 9, 30, 0-3, re-roll +15), Rogue Trader
  Bond-Captains (Fleet Detachment, +1 Ld max 8, 10, 0-3, re-roll +15; Fortune not modelled),
  the Grey Knights Grand Master (Banisher fleet commander, Ld 10, 75, one free re-roll, +1 / +2
  for 25 / 50; a Grey Knights battle barge needs him, more than three Grey Knights strike
  cruisers need him or a Brother-Captain). Grey Knights ships now get the Inquisition options.
  Not yet: Elite Daemonhunters on escort squadrons, Ork Nobz (they grant kustom upgrades),
  Veteran Bond-Captains (need men o' war), the Fleet Detachment's 1-3 Inquisitors, the Grand
  Master's Paladins, per-Boss re-roll pools for several Ork Bosses.
- Disengaging (s.37): escort squadrons test together; Forced Disengagement (Ld 1 or less) and
  Demiurg Mercenaries test at the end of movement (`disengage.forced_disengage_tests`); a ship
  that fails gets `Ship.must_flee` (AI `_plan_flee`; voluntary AI disengaging: see "AI: how it
  decides"), but only while it is still forced (2026-12-09, `disengage.refresh_must_flee`):
  "any ship or squadron that ... is reduced to Leadership 1 or less must attempt to disengage or
  move off of the closest table edge", so once a radiation burst ends and its Leadership is
  back, it fights on (Demiurg mercenaries, the Dying Race, a crippled Fra'al and an escort
  squadron that lost a ship off the table stay forced). The +3 applies anywhere during a radiation burst or the turn of a solar flare.

### Torpedo types (s.16): owner rulings

- Guided: turn up to 45° only if the launching ship passes its Leadership test (a fleet
  commander re-roll may be used: `guided_control(reroll_fn=...)`); a launcher no longer in
  play can't guide, so the salvo doesn't turn. After a failed test the enemy player chooses
  which ship tries to take control (`choose_enemy_fn`; the AI uses its best Ld); in control,
  it turns the salvo at the owner's ships.
- Unused melta / vortex torpedoes that explode on a launcher crit are not used up; once the
  salvo is fired the ship is no longer vulnerable. Launcher location = the torpedo weapon's
  arc (front = prow, L/F/R = dorsal).
- Melta Fire crits hit escorts too, and they may put the fire out in damage control like
  other ships; a drifting hulk hit by melta becomes a burning hulk.
- Inquisition (owner rulings): Inferno Torpedoes +20pts on any Inquisition vessel with
  torpedoes (melta usable any number of times; a launcher crit gives D6 Fires); vortex
  torpedoes +50pts only on an Ordo Malleus Inquisitor Lord's ship armed with torpedoes.
  `booklet_options.inquisition_options` also has the Inquisitorial Cruiser's free refits
  (Bombardment Cannon, Torpedo Salvo) and the Inquisitor Lord (Banisher list: Ld 10, 75pts,
  one free re-roll, +1 / +2 re-rolls for 25 / 50pts). The booklet now has two Inquisition
  lists (Ordo Malleus Banisher Fleet, Inquisitorial Fleet Detachment) whose options differ
  (Inferno needs an Ordo Hereticus Inquisitor, so not in the Banisher list); the fleet
  lists enforce that (`list_options`). Grand Master, Elite Daemonhunters / Captains built (To
  do 4). Not yet: Ordos (a ship may not mix Ordo upgrades), the detachment's Inquisitors,
  retinues, honour guards, Blessing of Chaos.
- Not yet: Rogue Trader refitted
  torpedoes (no Rogue Trader ship in the roster has torpedoes), Deathskulls' half-cost looted
  torps, the Ork zzapp gunz swaps. The Ork torpedo launcha swaps (Terror Ship, Kill Kroozer
  incl. its 2D6+2 variant, Basha) are options (`booklet_options.ork_launcha_options`); looted
  torps need one of them (`requires_any:`).

### Booklet update 62: the commander's death on alien tables (implemented, tested)

Result 9 on the Dark Eldar (Commanders Slain), Eldar (Infinity Circuit Smashed), Necron
(Monument Damaged) and Tyranid (Synapse Link Severed) tables counts as Bridge Smashed (s.5;
Necron Command Core Damaged, 10, doesn't): `models.COMMAND_CRITS` / `commander_dead`; the
crit marks the ship `commander_slain` (`combat.apply_crit_effects`), kept after a repair (the
Necron and Tyranid results are repairable, the loss isn't). The commander's re-rolls on that
ship are lost (`TurnController._commander_rerolls`, `use_fleet_reroll`, `_own_reroll_holder`:
fleet, secondary and Tyranid Hive Mind re-rolls), the opponent scores the commander's VPs
(`victory_points.commander_points`: the options in the commander groups or giving re-rolls;
the ship then scores on the rest of its points, a destroyed ship already counts them all), and
Kill the Admiral ends (`scenarios.ADMIRAL_KILLING_CRITS` is the same set, so the AI's
`bridge_smashed_chance` counts result 9 on every table). Bridge Smashed now scores the
commander's points too (it only lost the re-rolls before). Eldar use XR's critical hits table
(`tables.ELDAR_CRITICAL_HITS`, update 62): 2 infinity circuit -1 Ld given back on repair, 4 a
second prow hit also disables port / starboard weapons (`weapon_disabled_by_crit`), 7
superstructure +1 and a D6 per turn, 1-2 one damage (`dark_eldar.superstructure_strain`; the
engine has no solar jibes), 9 Infinity Circuit Smashed +1, -3 Ld, unrepairable, 10 Field
Generators Destroyed: no holofields nor shields (`Ship.effective_shields`)
(`tests/test_commander_crits.py`). Booklet installed: zip 15 (CHANGES.md update 62; the
catalog is unchanged by it, diffed).

### Owner rulings: answers to the open questions (implemented, tested)

All implemented: Fleet Defence Turrets (a crippled ship gives no +1, `ordnance.get_massed_turret_bonus`);
Bakka (Mechanicus Endeavour / Endurance / Defiant added to its Battlecruisers section); Emergency
Energy Reserves, troop rating, Sensors / Comms Uplink and Navy refits already matched (tests
added); Master of the Fleet (new free option "Chapter Flagship (0-1)" on the Space Marine Battle
Barge, `booklet_options.is_chapter_flagship`, used by `fleet_lists._sm_barge_errors` and the
placement check); overlapping bases for every blast marker effect
(`geometry.count_blast_markers_touching` + `optional_rules.overlap_ships`, the turn controller
registers the ships); Remastered spill-over limit as its own Advanced checkbox
(`GameState.rule_remastered_spillover`, `combat._place_shield_impacts`: one round of a ship's
shooting in a phase touches at most the target and one other ship; markers overlap each other
rather than touch a third ship).

- **Necron Obelisk (update 55):** it has no Ld of its own. The ship it is assigned to rolls Ld
  as normal (Appendix 4 has no Necron column, so the Default one: "factions not listed use
  Default"), and as a Monument it still gets one free re-roll and may buy more (Necron fleet
  list, Xenos p.50). Built in the fleet builder: `booklet_options.NECRON_COMMANDERS` (Obelisk,
  Monolith Ld 9, Sepulchre Ld 10, Overlord Ld 9, Nemesor Ld 10; one free re-roll, +1 for 25, +2
  for 75); the Obelisk keeps the ship's `leadership_table`, so `roll_starting_leadership` rolls
  it (`tests/test_necron_eldar_catalog.py`). To do 13 uses this for AA initiative. Not yet: the
  Harvest / Dynasty fleet lists (which commanders each allows), Monument damaged crits.
- **Fleet Defence Turrets:** the gift reduces the ship's own Turrets by 2 and gives +1
  MASSED turret to all allied ships within 15cm, including itself (massed limit +3). It does
  not raise innate turrets. Crippling halves only the innate value (rounding up); the massed
  +1 is added after. Massed turrets never count towards troop rating. A crippled ship cannot
  contribute massed turrets, so a crippled Fleet Defence Turrets ship gives no +1 (including
  to itself).
- **Bakka:** any Mechanicus cruiser in the Mechanicus list's Cruisers section may take
  battlecruiser places, including the Endeavour, Endurance and Defiant light cruisers.
- **Emergency Energy Reserves:** round the LOSS down (25% of 2 = 0.5, so 2 stays 2; 4
  becomes 3; FP6 becomes 5). The 15cm speed floor still applies after Thrusters Damaged.
- **Troop rating:** apply doubling / halving to remaining hits first, then the defender adds
  turrets ("after any other modifiers"), not including massed turrets.
- **Master of the Fleet:** a standard Battle Barge is the Chapter flagship only if bought in
  the 0-1 Chapter Flagship slot (fleet must be 1000+ pts). If all battle barges are Command
  Ships, there is no flagship and the Master of the Fleet goes on any battle barge.
- **Sensors / Comms Uplink:** yes, +1 on top of the commander's Ld, max 10.
- **Navy refits:** yes, Mercury, Tyrant, Mars and Overlord refits may all be combined.
- **Optional blast markers:** overlapping bases covers every blast marker effect (shields,
  speed, Ld, shooting, ordnance). Build Remastered's spill-over limit as a separate
  Remastered option, not the XR default.

- **Troop rating: only the defender adds turrets** (s.32, "with the defending vessel adding
  its turrets"; fixed this session: attackers used to add theirs too). Goffs add theirs in
  boarding actions they start (`boarding.troop_rating(..., defending=)`).
- **Troop rating, crippled defender (implemented):** it adds its CURRENT turrets, halved
  rounding up when crippled (s.33; the drawn-combat rule says "remaining turrets"). Order:
  remaining hits, any doubling / halving, then current innate turrets (crippled-halved, after
  Fleet Defence Turrets' -2, never massed) (`boarding.troop_rating`, `Ship.effective_turrets`).

### Owner rulings: Impaler slave-taking (implemented, tested)

- **The Impaler's D6 comes first:** a 1 fails to connect and nothing happens, slave-taking
  included; on a 2+, a roll at or above the target's Armour does the bladed prow's 1 damage, and
  then slave-taking (D6 x 5 VP) may replace the raids / critical hit (`dark_eldar.resolve_impaler`
  -> `impaler_slaves` after the roll; the AI weighs the slaves against the better of the raids
  and the crit, and its strike value counts slaves as a third option, `waves.impaler_value`).
- **Each hit-and-run attack may be swapped for +5 VP,** an Impaler's two raids included (as
  built: `resolve_raids` -> `take_slaves`).

### Owner ruling: raid modifiers cancel (implemented, tested)

Every raid modifier is added together (`hit_and_run._raid_roll_modifier`): an attacker's
bonus and the target's penalty cancel, so Space Marines raiding Chaos Space Marines roll a
plain D6 (D6 + 1 - 1), as does a Dark Eldar raid (+1 Pain Frenzy) on a Space Marine ship.
A -1 to enemy raids applies only where a unit's rule prints it (Space Marines and those using
their rules, Mega Armoured Boarding Parties, Incubi, Tyranids, Mucous Membrane); a +1 rule
(Pain Frenzy, Aspect Warriors) never also gives a -1.

### Owner ruling: torpedo bomber salvos placed on a ship (s.21; implemented, tested)

A salvo placed overlapping a ship's base is in contact and attacks it at once (s.15 "comes
into contact ... it will immediately attack it"; s.17 "contacts a ship's base (friend or
foe)", its example a marker overlapping a base): a normal torpedo attack at placement, the
target's turrets first, then the attack, then the salvo carries on its move at its reduced
strength; it can't attack that ship again that turn (s.17's once per full turn). It also
attacks a friendly ship it is placed on (the fire-through-allies exception is for ships
firing torpedoes). No launch-turn arc for placed salvos (the bombers left on an earlier
turn and the facing is the player's choice): `ordnance.torpedo_in_launch_arc` passes every
`limited_fuel` salvo. AI: its waves fly at their target ship's centre (`craft_target_id`),
so they park on it and contact is certain next ordnance phase; `ai_hazards.
torpedo_bomber_target` values each salvo along its heading (`_bomber_salvo_value`: the
ships it is placed on first, friends against us, then the lane, nearest first, carrying on
with the misses) and `torpedo_bomber_heading` points a parked salvo's carry-on where it does
most (another enemy, never a friend; 24 headings); the human dialog's "Auto" and heading
use the same. Defence: the hazard model counts a wave within its move + the salvo move of
the end position (a parked wave included), and fighters, CAP and gunfire at ordnance value
it through `marker_hits` (`tests/test_torpedo_bombers.py`). In flight
(`ordnance.assign_ai_craft_targets` -> `ai_hazards.torpedo_bomber_flight_target`, the whole
wave together): the AI's torpedo bombers keep the strike planner's target while it is in
play; when it is destroyed, hulked or gone they fly at the enemy ship their salvo is worth
most against, x `phase_weight` of the phases before it is in salvo reach (they used to be
sent at the nearest enemy every phase, overriding the strike target). Not counted there:
interceptors and guns on the way (judgement). Firing: the AI fires a wave at the start of
every ordnance phase it can (s.21: any ordnance phase after the launch turn), the enemy's
too (`OrdnanceMovementMixin._ai_off_turn_ordnance`, IGOUGO; alternate activation already
runs both players' AI ordnance phases), when the salvo is worth anything; its own phase
fires before its missiles move (`run_ordnance_phase`), so a Tiger Shark salvo makes its
20-40cm Tau missile move that phase (it used to be left to the 20cm minimum).
Reach: standard torpedo bomber salvos 30cm (torpedo speed), Tiger Sharks 40cm.
Tau missiles (Tau Missiles: "20-40cm each ordnance phase") now move in both players'
ordnance phases, as other ordnance does: the AI's by plan in either phase, a human's from
"Move Tau Missiles" in either (unmoved ones still auto-move 20cm at resolution); before,
they stood still in the opponent's phase. The AI's moves take the approach planner's first
move length (`approach_plan` returns "length"), no longer always the full 40cm.
Turning salvos in flight (Tau missiles, Ld-guided, boarding torpedoes; owner: they don't
manoeuvre like craft) keep their planned target while the planner can still reach it,
else re-target to the enemy worth most through `approach_plan` itself, i.e. with only the
45-degree turns, move lengths and Ld odds they really have (`ai_hazards.salvo_approach`,
recorded as `torp_target_id`); a torpedo bomber salvo plans one move only (`max_moves=1`,
it is removed at the end of the phase).

Round 2, team play (To do 22), steps 5-8, the window, the port language and the Decoy
are answered (see below, the agreed order, "Window and port", To do 22).

### Owner rulings: answers to the open questions, round 2 (implemented, tested)

- **Halving (standing ruling, s.13 / s.8):** capital ships halve each weapon separately
  (rounding up), then total: two FP3 on Burn Retros make 2 + 2 = 4. Escort squadrons are the
  exception: total first, then halve (s.8, Shooting by Squadrons; `plan_squadron_volley`),
  and an escort's own combined batteries likewise (`combat.combined_battery`).
- **Low orbit placement:** Remastered p.116's "touching the edge furthest from the planet".
  The owning player chooses the facing (`GameFlow._low_orbit_facing_hook`, prompt with
  "Auto"; `low_orbit.FACINGS`, `enter(gs, ship, heading)`); the AI and "Auto" face along the
  planet edge on its heading's side (`low_orbit.default_facing`); position along the edge by
  its side of the planet, as built.
- **Craftworld forges (XR Xenos p.32, for the craftworld's forges only; the booklet's MMS
  Haven Spire keeps neither field):** a docked ship (`craftworld.forge_fields`) has the
  Netherfield, "All gunnery weapons suffer an additional right column-shift against" it
  (`combat.get_column_shifts`, so the AI's values see it), and the Polarization Field, it
  "never risks suffering a hit for being in contact with blast markers and ignores all
  effects of solar flares" (`movement._blast_marker_damage`, `celestial._solar_flare`).
- **Sign-off 2:** closed. **10:** as built: Navigate the Storm ends only when no transport
  capacity remains or a fleet is gone (the "both or neither" draw needs both checked at the
  end). **16:** in alternate activation, materialising ships come into play at the start of
  the round's movement phase and return to normal at its end, after both sides' movement
  activations, base contact as in IGOUGO (`navigate_storm.aa_movement_start / _end`, from
  `AATurn._begin_phase` / `advance`). **54:** the Remastered escort VP option's "total
  points value" is the full original squadron (as built). **55:** the 45-degree sun split is
  fine. **63-66:** the AA AI choices are fine as built.

Answered before: the AA notes and draft PDF are now in `docs/` (To do 13); where AA sits
in the order follows the dependencies (its experiments come after 11 a-c). Answered: where To do 8 goes. Owner: "the order isn't hugely important". So follow
the dependencies: build 8 a (Armour facing) and 8 f (range brackets) before 11 a
(target-directed candidates) and 11 h, and the rest of 8 with or after them; otherwise the
listed order is a guide, not a rule (1, weight tuning, stays last and on hold).

Owner ruling (Tiger Sharks, Tau; for To do 3): Tiger Sharks follow the torpedo bomber rules in
full, except that the salvo they produce is a Tau missile salvo (Xenos, Tiger Shark entry:
"follow the rules for torpedo bombers, except that they produce missile salvos ... rather than
normal torpedoes"). So:
- at the start of any ordnance phase after the turn they are launched, a Tiger Shark squadron
  may be replaced by a strength-2 missile salvo placed facing any direction; a wave may combine
  its salvos as normal torpedo bombers do (XR Rulebook p.31);
- the salvo uses a torpedo marker and moves 20-40cm that phase (player's choice), per the Tau
  Missiles rule; the missile rule's single 45-degree turn is redundant, since the salvo is
  already placed facing any direction;
- the salvo is removed at the end of the ordnance phase in which it is fired (torpedo bomber
  limited fuel, p.31);
- the Tau missile strength-loss roll (1D6 per point, each 1 loses 1) never applies: it only
  affects salvos launched on a previous turn, and a Tiger Shark salvo never survives to a later
  phase;
- Tiger Sharks have a 4+ resilient save and speed 20cm, and are bombers when interacting with
  other ordnance.

Owner rulings (dust clouds, answers to the last questions; implemented, tested):
- A gas / dust cloud in the line of fire shifts macrobatteries one column right even if
  neither ship touches it, but it doesn't stack with blast markers: blast markers and dust in
  the way give one right shift between them (`los.check_los` "column_shifts" is 0 or 1;
  `combat.get_column_shifts`; also shooting at ordnance). Lances and nova cannon unaffected.
- Attack craft in a gas / dust cloud are destroyed on a 6, like torpedoes
  (`ordnance.check_ordnance_vs_phenomena`; the AI's `ordnance_path_survival` / `best_route`
  count it).

Owner ruling (resilient saves, s.23): the booklet's wording stands. A resilient squadron saves
against any other ordnance it intercepts or is intercepted by (fighters, bombers, torpedoes,
mines), as `ordnance.py` already does; never against turrets, blast markers, shooting or after
attacking a ship.


### Owner ruling: the admiral in team games (implemented, tested)

With several commanders on a team (team play, To do 22), only the team leader's flagship is
"the flagship" / admiral for Kill the Admiral, Chance Encounter and Rescue: losing another
member's admiral doesn't end Kill the Admiral, and a team without a leader's flagship
designates one from the leader's own ships (`teams.is_admiral`, `scenario.check_scenario_end`,
`scenarios.admiral_bonus_vp / chance_flagship / rescue_flagship / designate_flagships`,
`tests/test_teams.py`). Team-wide choices go to the leader too (owner, To do 22).


### Owner rulings: defence stations and scenario points limits (2026-12-02)

- **Defence stations are left to scenarios.** No faction includes defence stations in its
  fleet lists, so the Tyranid lists don't offer the Infested Space Station either (it is
  playable, `tests/test_infested_station.py`; a scenario that gives planetary defences
  supplies it).
- **Scenarios with different points limits per side** (owner: e.g. Navigate the Storm, the
  attacker 750 and the defender 1000; the Defence of Pelucidar, the defender 1500 while the
  Ork attacker's forces are generated during the game, not at deployment). Built
  (`src/scenario_forces.py`): each booklet scenario's limits from its Forces paragraph, from
  the agreed points limit (the set-up's "Points limit"; `GameState.points_limit`); the
  set-up shows them; a fleet over its side's limit is warned of at the game's start; a fleet
  choice may be "Random" (the AI list builder at the side's limit) or "No fleet" (only a
  side whose forces arrive during the game). Pelucidar's Ork arrivals (D6 + turn each Ork
  turn) were already built (`campaign_scenarios.pelucidar_arrivals`). The headless runner
  plays booklet scenarios too (`--scenario`, `--points`, `--attacker`, a fleet `random` or
  `none`).

- **Scenario units are taken by scenario, not by fleet list** (owner, To do 36, correcting
  the earlier note): minefields, defence stations and transports are added for a scenario;
  a fleet list's own transports (the Rogue Trader convoy ships) are list ships. Fleets can
  be built for a scenario (e.g. Planet Strike's defender spending the extra 20% on
  defences) and are then invalid for others (Cruiser Clash). See docs/TODO.md 36.


### Booklet update 63 (export 19, 2026-12-02): answers to docs/BOOKLET_ISSUES.txt

- Mines ignore shields, all mines (standing ruling, `bfgxr/CLAUDE.md`); the engine already
  did (`ordnance.resolve_mine_contact`, `tests/test_ordnance_mines.py`); minefield attacks
  on detected ships follow when minefields are built.
- Deathseed Minefield 40pts (from ships.json; nothing hard-coded).
- The four "Free" transports (Conventional Transport, Dark Eldar, Eldar and Tau Courier
  Transports) are free in the sources: 0pts, confirmed.
- Pelucidar's four minefields override the 0-2 limit (as built).
- Mimic Engine (C1, owner ruling 2026-12-02): the 30cm is the hidden rule's own ("more
  than 30cm from every enemy vessel"). Owner's example: a Dark Eldar ship 50cm from a Lunar
  can't be torpedoed by it; but with another Dark Eldar ship 5cm from the Lunar on the same
  line, both may be targeted. So a launch whose path reaches a hidden ship is allowed when
  the first enemy ship on the path may be targeted (a revealed ship counts too, reading);
  `dark_eldar.mimic_launch_blocked`, the launch window and the AI.
- Infested Space Station: Ld 7, never rolled, never synapse (as built).
- Commander's VPs scored once (A3): a ship whose commander was killed scores its commander's
  cost and then the rest of its points (crippled 25% of the rest); destroyed, the whole ship
  once (as built; `tests/test_commander_vp_once.py`).
- Scenario fleets (C3-C6): docs/TODO.md 36.

### Owner rulings: scenario fleet readings (2026-12-02, C3, C4, C6)

- **C3, the D6 x 10 extra defence points** (Surprise Attack, Planetary Assault,
  Exterminatus): rolled at deployment and bought then, never part of a fleet file
  (`src/defence_purchase.py`: rolled at the scenario's start, one D6 per 500pts or part of
  the defender's fleet; the defender picks planetary defences one at a time through the
  recorded prompt; placed evenly round the planet in its gravity well, judgement). The AI's
  pick (and "Auto"), owner: which defences to buy is a strategic choice beyond tactical
  expected VP, so pick at random any valid defence within the points, using up as much of
  them as possible (`defence_purchase.auto_pick`: random among the picks that keep the
  largest reachable total, the game's seeded generator). Reconfirmed by the owner
  2026-12-17 over the booklet change log's later recommendation (roll before choosing
  fleets): this ruling stands.
- **C4, "a scenario with a planet (present)"** means the scenarios that always place a
  planet: Macharia's End is the only one of them that lists no defences of its own, so the
  rule is what lets its defender take them (owner's reasoning). Random battlezone planets
  don't count. Reconfirmed by the owner 2026-12-17: it stands even with the booklet
  restoring "present" (bfgxr/CHANGES.md); a planet the random battlezone places doesn't
  open planetary defences.
- **C6, Planetary Assault's transports:** both players have the same points limit in this
  scenario, so "the players' fleets" is counted per fleet: the attacker needs 2 transport
  capacity per 500pts (or part) of its own fleet (`planet_scenarios.force_errors`).

### Owner ruling: Webway Portal reserves (2026-12-02)

The Tormentor's Webway Portal reserves cost 50% including their refits and upgrades
("refits and upgrades change the cost of the ship, so they should be discounted too";
`fleet_model.priced`, an odd total rounding up, reading). Their VP: the
normal, full value; the discount is for list building only (owner, 23 Dec, see A2 below).

### Owner rulings: minefields (2026-12-02)

Minefield (06_support-assets.md, Rulebook p.67): it counts as an asteroid field; a ship
moving through it only takes the asteroid navigation test; it releases mines only in its
owner's ordnance phase (detection 5+ for each enemy ship within 30cm of an edge, a mine
placed touching its edge per detected ship; an enemy ship inside hit by a mine on 5+;
+1 vs All Ahead Full, -1 vs escorts / Burn Retros, -1 while a blast marker touches it).
Owner answers:
1. Mines placed in an ordnance phase move in that same phase.
2. The hit on a ship inside the field is a normal mine attack, turrets included (8D6, 4D6
   if a turret scores 4+).
3. A "tabletop feature" for placement is any celestial phenomenon, planets included.
   Owner correction: "at least one edge within 15cm of any tabletop feature (rather than
   in the gravity well of a planet)" contrasts minefields with orbital mines, so a
   minefield may be placed inside a gravity well (not on the planet itself).
4. The AI places each mine at the edge point nearest the detected ship.
5. Players place their minefields at deployment (candidate spots, minimal window). The AI
   takes a minefield only when there is an objective, and places it between the objective
   and the enemy's deployment zone; with no objective it takes none (they are defensive).
6. A minefield scores no VP (it can't be destroyed).
7. The -1 applies while any blast marker touches the field.
8. Orbital mines (and Orbital Defence Spores, Deathseed Mines) are also placed between an
   objective and the enemy deployment zone if possible: inside a planet's gravity well,
   at the points nearest that line (`minefields.orbital_mine_spots`; 4cm apart, reading).
9. High orbit defences (stations, platforms, fortresses, the Tormentor, the Infested Space
   Station) too: in a planet's gravity well (the Support Assets' default; Planet Strike
   says so too), between the objective and the enemy's zone (`defence_placements`, bases
   not overlapping). Destroy the Docks, Line Breaker and Space Assault keep their own
   placement rules; with no planet on the table they deploy normally. Owner: the rules as
   written usually force this anyway, as the planet tends to be the objective.
10. Orbital Defence Spores as Antibodies (Xenos p.117, +5pts): an antibody squadron
   (15cm multi-role fighter / assault boat) placed like an orbital mine; readings: it
   doesn't count against the hive fleet's launch limit (as the lists' ordnance swarms)
   and scores its cost (10pts) when removed, as bought orbital mines score theirs.

- Tyranid ordnance swarms (owner, 2026-12-02): the rules' silence on their VP is an
  omission; they score like mines bought as defences, their cost (hull-borer salvo 15,
  antibody squadron 10) to the opponent when the marker is removed, whether it struck,
  detonated or was destroyed (`tyranids.deploy_swarms`, `minefields.orbital_mine_vp`).

### Owner rulings: Dark Eldar shadowfields (2026-12-03; implemented, tested)

Booklet (XR, Xenos p.5): tracking marks raise the 2+ save; shadowfields give no protection
against boarding, teleport attacks or any attack type not listed. The owner prefers
Remastered on these points; each is a switch (set-up "Optional Rules" and the in-game
Advanced settings), so XR can be played as written.

1. **Tracking marks are off by default** (`GameState.rule_tracking_marks = False`): too much
   to track and an unneeded nerf. Off: gunnery hits place no marks, so the save is always
   2+. On: the XR rule as before (`dark_eldar.add_tracking_mark`).
2. **Shadowfields save against teleport attacks** (Remastered; `rule_shadowfield_teleport`,
   on by default; off: XR, no save). A save per teleport raid, like ordnance raids (honour
   guards' kept results lose the saved raids); all saved: nothing happens
   (`hit_and_run.resolve_teleport_attack`). Necron portal raids are saved too, under item 6's
   switch (Remastered: "any kind of hit and run attacks").
3. **Ramming and boarding: one save against the attempt** (Remastered: "they save once
   against the ramming or boarding attempt, NOT against any damage suffered if this save
   fails. They do NOT protect against hits caused by celestial phenomena nor any area effects
   such as Warp Drive implosions, Necron Nightmare Fields, Chaos Marks of Slaanesh, etc.";
   `rule_shadowfield_ram_board`, on by default; off: XR, no save). One roll at the shadowfield's
   save (`dark_eldar.shadowfield_attempt_saved`), only for the Dark Eldar ship being rammed or
   boarded. Readings: a saved ram misses and neither ship takes damage (`combat.resolve_ram`);
   a saved boarding action is not fought and nothing is grappled; a grapple carried on from an
   earlier turn gets no new save (`boarding.resolve_boarding`). **The save replaces XR's +2D6
   on the ram Leadership test** (owner: "the simple D6 save ... to replace the more
   complicated rule ... not meant to be a buff with multiple extra protections"; with the
   switch off, XR's +2D6 and no save; `combat.ram_ld_dice(..., gs)`). Celestial phenomena and
   area effects were already unprotected (XR agrees).
4. **Nova cannon: the shadowfield save replaces XR's +1D6cm scatter** (owner, same reason;
   `rule_shadowfield_nova`, on by default; off: XR's extra scatter even on a 'Hit'). A save
   against each nova cannon hit on a shadowfielded ship (Remastered: roll to hit as normal,
   then a saving roll), rolled before the hits are applied (`combat.resolve_nova_cannon`);
   the AI's estimate follows the switch (`ai_hazards.nova_expected_hits(dist, target, gs)`:
   x the chance the save fails, or XR's scatter: 1D6 on a 'Hit', one more die otherwise).
5. **Dark Eldar bombers re-roll their number of attacks** like Eldar ones (Remastered;
   XR's booklet says they follow the normal rules): `waves.bombers_reroll` (the launcher's
   `dark_eldar` rule), the same engine, prompt and AI values as the Eldar's (4 attacks when
   a fighter suppresses, XR mode).
6. **The rest of Remastered's shadowfield text** (owner supplied it, 2026-12-03): "Against
   attacks that use the Gunnery table, the shadowfields cause one column shift to the right
   ... Against any other form of attack (ALL strength-based weapons, Nova Cannon shots, any
   ordnance attacks and any kind of hit and run attacks, ramming and boarding), roll to hit
   ... as normal, but the Dark Eldar player may then make a saving roll for his shadowfields:
   [1] Hit! ... [2-6] Missed! Place a Blast marker in contact with the ship." Built under
   one switch (`rule_shadowfield_remastered`, on by default; off: XR): **each successful
   save places a blast marker in contact with the ship** (`dark_eldar.shadowfield_blasts`,
   the shield impact placement: touching the base, nearest the attack's origin; every save:
   lances, ordnance, raids, teleports, nova cannon, ram, boarding); **saves against every
   strength-based weapon** (Tyranid massive claws and feeder tendril hits, per hit,
   `tyranids.contact_attacks`) **and every hit-and-run attack** (Necron portal raids,
   feeder tendril raids; XR and the earlier reading left portals out). Readings: the
   Armageddon Gun's hits are saved like nova cannon shots (the nova switch); the Necron star
   pulse generator stays unsaved (Remastered p.64 treats it as an area effect, and the
   owner's quote excludes area effects). The gunnery shift already matched.

The AI counts all of them (a disabled rule is never valued): `ai_hazards.ram_vp` and
`boarding_vp` x the chance the attempt isn't saved; `waves.raid_squadron_value(teleport=True)`
for teleport raids. Also fixed on the way: the AI's assault-boat raid values now count the
shadowfield save the engine already rolled (Xenos p.5). Tests:
`tests/test_shadowfield_remastered.py`, `tests/test_dark_eldar_rules.py`.


### Owner rulings: Eldar and Dark Eldar fighters (2026-12-03; implemented, tested)

MMS v2.0 (p.4), confirmed by the owner: "Eldar fighters have a 4+ save against each wave they
encounter (as opposed to against each marker, representing them being outnumbered). Note:
Each Eldar fighter gets to intercept once before any extra interceptions take place by
surviving fighters." The rule is unique to them (XR's Xenos p.17 plain 4+ resilient save is
not used). **Owner ruling 4: Dark Eldar fighters (Raptors) follow the same rules** (XR: a plain
4+ resilient save).

Built (`ordnance.mms_fighter`, `resilient_save_roll`, `rotate_saved_fighter`): such a fighter
rolls a 4+ save the first time it meets each enemy wave, a lone marker (a CAP squadron, a
torpedo salvo) counting as a wave of one; the waves it has saved against are kept on the
marker (`OrdnanceMarker.saved_vs`, reset each turn with the other resilient saves). A fighter
leading a wave that survives by its save moves behind the wave's other fighters (still ahead
of its other craft, s.25), so each fighter intercepts once before a survivor intercepts again;
the same in CAP interceptions (`waves.resolve_cap_vs_group`). Each fighter's one save covers
the whole enemy wave, not each marker in it (owner confirmed): saved or failed, it has no
further save against that wave's other markers. The turn-taking reading is confirmed by the
owner ("I think so"). Readings: s.23 still applies (two markers that both pass
meet again and, with no save left against each other, both go); saves still don't work
against turrets. The AI's estimates count these fighters as 4+ resilient (once a phase), an
approximation. Tests: `tests/test_eldar_ordnance.py`.

### Eldar holofields checked against the MMS text (2026-12-03)

The owner supplied MMS v2.0's holofield text ("not to be confused with shadowfields"): one
extra right shift against gunnery, none under 15cm; against attacks that don't use the
gunnery table and target the ship directly ("like Lances but not Nova Cannons or Armageddon
Guns") a D6 per hit against the holofield save; a save thwarts the hit and no blast marker is
placed, a failed one places the blast marker as normal (a shield overloads); it keeps working
with every shield overloaded. The engine already matches (`combat._holofield`,
`eldar.holofield_saves`: every lance kind, Dark Eldar phantom lances and bio-plasma included;
not nova cannons, Armageddon guns or the star pulse; independent of shields). The only other
direct non-gunnery attacks, Tyranid claws and feeder tendrils, strike from base contact, under
15cm, where holofields don't work, so To do 14's "holofields against other direct attacks" has
nothing left to build. Shadowfields are a separate rule (Dark Eldar, the section above).

### Ghostships failing a special order (MMS p.20; readings, 2026-12-03)

"A Ghostship which fails a special order may only move in the following turn." Built
(`eldar.ghost_failed_order` / `ghost_move_only`, `scenarios.cannot_attack`): in its
following turn it may move but not shoot (any weapon), launch ordnance or take special
orders (Brace included); boarding and teleports it can never start anyway. Readings: Brace
for Impact is a special order, so a failed Brace counts; a failure re-rolled into a pass
doesn't; one failed in its own turn holds it in its next turn, one failed in the enemy's turn
(a Brace) in its own turn that follows; in alternate activation, the next round. A squadron's
failed order holds every Ghostship in it. The AI prices the risk (`ai_player.ghost_fail_cost`:
the turn's fire and launches, `ship_threat_vp`, and its next order) when choosing an order
or a Brace.

### Owner ruling: the Seer Council's Foresight (2026-12-03; implemented, tested)

MMS p.15: "Foresight Power allows the fleet commander's ship to go onto Brace for Impact
(automatically) after the dice have been rolled to hit, gaining a 4+ retroactive save against
each hit scored (re-roll criticals) ... once per battle." **Owner: "(re-roll criticals)" means
a critical check die that scores a critical is re-rolled** (the second result stands). Built
(`eldar.use_foresight`, called from `combat._apply_damage`): when the ship, not braced, is about
to take hull hits from an attack rolled to hit, its owner may use it (a human through
`GameState.foresight_hook` with "Auto"); the ship goes onto Brace for Impact with no command
check (its usual effects from then on: half firepower to the end of its next turn), the 4+
save applies to that attack's hull hits, and that attack's critical dice that score are
re-rolled. Readings: the critical re-roll is for that attack only (later hits that turn get
the Brace save as normal); a ship barred from special orders (e.g. a nightmare field) can't
use it; Fragile's 5+ counts as scoring. The AI and "Auto" use it when the Brace is worth it,
passing for certain (`ai_player.brace_value(p_pass=1.0)`; judgement: no reserve value kept
for a later, bigger attack).

### Necron readings: phasing out, reinforcements, own hulks (2026-12-03; implemented, tested)

Xenos p.39 as written, with these readings: a capital ship still conserving power that rolls
a drifting or burning hulk is removed and scores as destroyed (no hulk, so nothing to
capture; `combat.resolve_catastrophic` returns "phased_out"). "Reinforcements ... after the
first turn of the game" means after the first game turn (both players' first turns in
IGOUGO, the first round in AA; `necrons.arrive_awake` in `scenarios.place_arrival_at` and
Escalating Engagement's placement); escorts never awaken. Friendly Necron hulks are
offered as targets in the Fire dialog and need a passed target priority test (one per ship
per turn, as usual; `necrons.own_hulks_for`, `FireVolley._check_target_priority`); hits
from one's own side never raise the alert level (only "an enemy ship or ordnance marker"
does; `combat._friendly_attack`).

Lightning arcs splitting fire (Xenos p.40; reading, 2026-12-03): a lightning arc with more
than one firing arc may shoot the closest valid target (active, in range and line of sight)
in any of its arcs with no target priority test, all its firepower or a part (splitting a
weapon's firepower between targets is already allowed by the engine); any other target needs
the test as usual (`necrons.lightning_arc_free`, in the Fire dialog and the AI's target
priority). Reading: "in any proportions" includes all of it at one arc's closest target.

Reciprocating Tesla Pylons and the AI's lightning arc split (Xenos p.40 / p.43; readings,
2026-12-03): with Tesla Pylons the lightning arc's printed firepower is raised by half,
rounding down, and divided equally between its firing arcs, rounding down (FP20 L/F/R: 30, 10
an arc); each share fires at the closest valid target in its arc, one attack each (arcs whose
closest target is the same ship fire at it together), and an arc with no target loses its
share; the weapon is then spent. It is resolved automatically in the Fire dialog and by the
AI (`necrons.tesla_plan`, `FireVolley._fire_tesla`, `actions.fire_split`). Without Tesla
Pylons the AI splits a multi-arc lightning arc between the closest targets of its arcs when
the best whole-number split is worth more expected VP than its best single-target shot
(`AIPlayer._lightning_plan`); players split it by firing part of its firepower at each target.

Squadron volleys and own hulks (readings, 2026-12-03): a lightning arc fires whole in a
squadron volley (s.8 pools firepower at one target; its own split is made outside volleys);
a Tesla Pylons lightning arc never joins a volley (its forced split). A failed target
priority test against one's own Necron hulk sends the shot to the closest enemy, as any
failed test does. The AI shoots its own hulk on the same comparison as an enemy hulk (its
re-rolled Catastrophic Damage exploding among enemies, `ai_hazards.hulk_shot_vp`; Holding the
Field isn't modelled by the AI for any hulk), taking the test first.

Firing on one's own hulks (owner, 2026-12-03: "Not all factions are allowed to fire on their
own hulks"; every faction may fire on enemy hulks, s.34, unchanged): only Necrons (Without a Trace, Xenos p.39) and Mechanicus (Sacred Technology,
`02_adeptus-mechanicus.md`: "A destroyed Mechanicus vessel left as a hulk may be fired on by
friendly Mechanicus ships via a target priority leadership test (not by non-Mechanicus
ships)"); among their own side's hulks, each only at its own kind's (a Mechanicus ship not at
a friendly Navy hulk), after a passed target priority test
(`necrons.own_hulks_for`). Reading: the Mechanicus rule applies whether the ships are a
Mechanicus fleet or reserves in another (it sits under Sacred Technology, whose first
sentence is about reserves).

### Eldar Dying Race (MMS p.5, optional; built 2026-12-03, readings)

An optional rule "with your opponent's agreement": set-up switch `rule_dying_race`, off by
default. Built (`eldar.dying_race_*`): every Eldar capital ship +2 hits at the start of the
game (MMS: Ghostships too; XR's note that they don't is not used); at 2 hits or fewer a ship
is disabled: it may not fire or launch (`scenarios.cannot_attack`), takes no special order but
Brace for Impact, heads for the nearest table edge (`must_flee`) and takes a disengage test at
the end of every movement phase (`disengage.forced_disengage_tests`); it is ignored when
finding the closest target for target priority (the Fire dialog, the AI, lightning arcs), and
its launch bays leave the fleet's attack craft limit. VP: a disabled ship gives its full value,
whether it is still on the table or has disengaged; a destroyed one (hulks too) 150%. The AI
values the hits that disable it as the ship's value and its guns, and the kill as half its
value more (`ai_hazards._dying_race_hits_vp`). "The nearest celestial phenomena or table edge
(player's choice)" (owner review C21, built): its player chooses once, as it is disabled
(`gs.flee_target_hook`, "Auto" and the AI: the nearest table edge, judgement), and its moves
must head for the edge or that phenomenon (`disengage.flee_move_errors`). Readings: "must try
to avoid danger" is left to the flee move; a squadron's order isn't checked for a disabled
member.

### Ork Roks and Kroot Warspheres (Xenos p.72 / p.98; built 2026-12-03, readings)

Built as the booklet gives them (`src/roks.py`, rule `rok_movement`): exactly 10cm straight a
turn (none in high or low orbit), no turns, no Burn Retros or Come to New Heading; All Ahead
Full passes automatically and rolls 2D6cm (`aaf_2d6`), moved as a drift in any direction
after the 10cm (`roks.drift`, recorded; a human picks the direction with the AI's choice as
"Auto", the AI by its move score over 16 directions); a drift of 10cm or more turns it to
face that way; crippling, blast markers and their -5cm never slow it; each critical hit is
+1 damage; at 0 hits it breaks up, four blast markers on its base edge, no Catastrophic
Damage. The Warsphere's troop rating doubles to at most 20. Readings: a drift stops at the
table edge (it doesn't leave the table); the four markers' places. Not built: high orbit's
free 45-degree turns (no ship has them yet) and the Warsphere's landing (a Planetary
Assault low-orbit rule). The Warsphere's scalable profile is an option group
(`booklet_options.warsphere_options`: 6-16 hits at 10pts a hit, battery FP with them; +1
Shield / +1 Turret / 45cm battery only at 10+ hits).

### Nicassar Caravan, Rig, Natural Spacefarers (Xenos p.95; built 2026-12-03, readings)

Caravan (`src/roks.py`, rule `caravan_movement`): "moves exactly 10cm in any direction ...
never needs to turn" is built as one turn of any angle before it moves (its direction; no
minimum distance), then exactly 10cm straight; no turn after it has moved. Never slowed
(blast markers, celestial phenomena, crippling); no All Ahead Full, Burn Retros or Come to
New Heading (the AI never picks them, for Roks and hulks too). Distributed Systems as a Rok:
each critical hit +1 damage, four blast markers at 0, no Catastrophic Damage. Readings: Lock
On doesn't stop it choosing its direction (choosing it is not a turn); in a gravity well
(high or low orbit) it may stay put, as a Rok (0-10cm); it may move off the table and
disengage like any ship. The AI tries every 15 degrees.
Rig: an immobile defence (the rulebook's stationary defences), deployed like the fleet's
other units in its zone; its normal defence damage (crit table, Catastrophic Damage at 0, it
has 4 hits); its gravitic hooks count only in fleet building (the four Dhows a Rig needs).
Natural Spacefarers: every Nicassar unit +1 starting Ld, at most 10 (`ld_bonus:1:10`).

### Activated Blackstone Fortress (Rulebook p.69; built 2026-12-03 except its shot, readings)

Built (rules `free_direction`, `no_special_orders`, `auto_ld_tests`, `no_crew`,
`warp_cannons`): up to 10cm in any direction (a turn of any angle before it moves, as the
Caravan; blast markers and crippling slow it as any ship, the rule doesn't exempt it); no
special orders, Brace included (`scenarios.orders_forbidden`); every other Leadership test
passes automatically (target priority, asteroid navigation, every non-order check through
`command_check_ld`); its boarding result is 0 plus bonuses (no die). Warp cannons: lances
whose hits all bypass shields, holofields, shadowfields, reactive hulls and bonded
exo-plating; Brace still saves (reading: Brace is an order, not a special defence; the
shot's "unbraceable" wording elsewhere implies hits are normally braceable). Ld 7 fixed as a
support asset. Disengaging passes automatically too; a critical (Engine Room Damaged) doesn't
stop it choosing its direction (choosing it isn't a turn, as Lock On).

Super Mega-Death Shot (`src/blackstone.py`, built 2026-12-03; reworked after the owner
review the same day, below): begun at the start of its turn (not crippled, not stunned); it
charges in that turn and the next (no move, no fire) and fires at the start of the third
turn's shooting phase (no other fire that turn), **in a direction chosen when it fires**
(Rulebook: "Trace a straight line 90cm from the stem ... in any direction desired"). The nova
template is swept along the 90cm line from its stem: every other ship whose stem touches it
takes 8 lance shots (4+) past shields and every defence (a Brace already on saves); a stem
under the centre hole is destroyed outright; friend or foe. **While charging, the template
sits on the fortress** (the combined shot's template overlaps the fortresses' bases clear of
their stems; for one fortress, by analogy, centred on its base edge straight ahead, reading
pending the owner, docs/OPEN_QUESTIONS.md): ordnance touching it anywhere along its move, and
escorts touching it (after every move and at the start of every phase), are destroyed. A
capital ship of either side ending a move touching it may disrupt (its controller's choice): 8
unbraceable lance shots past shields per fortress touched; each fortress takes D6 hits
(shields first: "hits", confirmed literal), can't move or shoot in its next turn, and its
charge is lost. A fortress crippled mid-charge still fires (literal reading; owner to decide).
Not built: fortresses combining the shot, its Exterminatus use.

### Space Hulks, Chaos and Ork (Imperium p.44-45, Xenos p.69-70; core built 2026-12-03)

Built (`src/space_hulks.py`, rule `space_hulk`): exactly 10cm straight a turn, never slowed;
one turn of up to 45 degrees only at the end of the move and only every second movement phase
(`hulk_turn_blocked` set at the start of its movement phase; IGOUGO: not in its next own
phase after a turn; AA: not in the next round), each turn needing a D6 above its thruster
assembly crits (failed: it keeps its heading); no Burn Retros or Come to New Heading; Ork All
Ahead Full +2D6cm, Chaos All Ahead Full no extra speed; never crippled; the Chaos Hulk -1 Ld
after everything (`ld_always:-1`) and its launch bays count double for the fleet's attack
craft limit; the Ork Hulk Ld 6 ("Default Leadership 6", read as fixed, not rolled); the Space
Hulk Critical Hits Table (D6; a result that can't apply is rolled again; random values carry
the penalty into their roll; lances are reduced only by high-energy systems (1-2, with
shields and turrets), never by weapons clusters (3-4: batteries, torpedoes, launch bays;
owner 2026-12-03); the weapons-clusters pick is the attacker's: a human is asked,
"Auto" / the AI take the option that takes the most expected VP off the hulk's threat to the
attacker's fleet next turn, guns, bays and torpedoes, owner: no guessed weights); Catastrophic Damage: drifting / blazing unchanged, a
plasma drive overload leaves a D3x5 by D3x5cm asteroid field and a warp drive implosion a
warp rift (sized as the core rules' rifts, D3x5cm by D3x10cm). Readings: the Chaos Hulk's
"FP12 per face" batteries are its four listed mounts, each at full value; the field and the
rift are centred where the hulk was, the rift along its heading. Not built yet: the hulk's
own 5cm gravity well and orbits, the free turn in a planet's gravity well. The rift's
immediate effect is built: each ship it touches takes the warp rift test at once, a hulk it
touches disappears (`space_hulks._rift_catches`). Also built (2026-12-03): the Chaos Hulk's fleet rules
(`fleet_lists._chaos_hulk_errors`: the fleet commander aboard it, not with the Planet Killer,
an Activated Blackstone Fortress or the must-be-flagship battle barges (Scion of Prospero,
Terminus Est, Slaverer; the Wage of Sin needn't be the flagship), no Mark of Chaos, at most
two more battleships); commanders offered on both hulks; the Ork Hulk's commanders: a Warboss
+10 troop rating instead of doubling, a Freebooter Kaptin +1 on its fixed Ld 6, a Big Mek
restoring one hit a turn even while it has critical damage; its kustoms: More Dakka and
Extra Power Field cost double, Mad Meks ignore a critical hit on a 6, Extra Turrets (+10pts)
make its turrets hit on 4+ instead of +2 turrets (reading: the effect replaced); clan
upgrades free with no bonus. The Big Mek's hit restore is now built for every ship ("If a
vessel led by a big mek has no critical damage, it may instead roll to restore one lost hit
point ... no more than one hit point per turn": `end_phase.big_mek_restore`, the damage
control roll, one success a hit).

### High orbit free turns (core s.41; built 2026-12-03)

A ship that begins and/or ends its move in a planet's gravity well may make a free turn
towards the planet's centre, up to 45 degrees or until it faces the centre, whichever is less;
no minimum distance, even on All Ahead Full or Lock On, combinable with Come to New Heading
(`movement.free_orbit_turn`, in `validate_movement`): a turn made before any movement (where
the ship starts) or after all of it (where it ends) that fits is free and uses none of the
ship's turns; Roks, Warspheres and space hulks get them too (a hulk's "one 45 degree turn
toward that body, even if it already turned this phase"). Eldar MMS moves turn freely anyway.
The AI uses them (`AIPlayer._with_orbit_turns`: starting in a well it also plans from the
free-turned heading, ending in one it adds the free end turn, each kept when it scores more,
only legal moves). A space hulk's own well counts too (below).

Space hulk gravity well and orbits (built 2026-12-03, readings): a hulk's own gravity well
reaches 5cm from its base and works for other ships as a planet's does (`optional_rules.
hulk_well` inside `high_orbit_planet`: no need to move, the free turn towards it). A ship
that ends its movement phase without moving inside a hulk's well takes a stationary orbit
round it (`space_hulks.set_orbits`); when the hulk moves, its orbiting ships move with it,
keeping their place relative to it and turning with it (`_carry_orbiters`; reading: their
headings turn too); a ship that moves on its own breaks orbit. The AI (built 2026-12-09,
`AIPlayer._orbit_candidates` / `_orbit_gain`): in a friendly hulk's well it may stay put to
orbit, scored as where it stands plus, discounted to next turn, what the hulk's next move
(taken as straight ahead at its speed: judgement, To do 33) carrying it would add. Not built:
hulks of other ships drifting into a space
hulk's base being removed (core rules s.34).

### Owner review of the open questions (2026-12-03; docs/OPEN_QUESTIONS.md numbering)

Confirmed as built: A3 (Ork Hulk fixed Ld 6), A4 (the Mechanicus own-hulk rule is a separate
Imperium paragraph and applies to every Mechanicus ship), B2-B5, B7, B9, B10, B12, B15, C1-C17,
C19, C20, C22-C25, C27, C28, C31, C33, C40, C41-C49; C21's squadron part, C30's and C32's
other parts, C35's zone roll and Chance Encounter, C36's D6 game turns.
Changes (to build, or built): B1 direction chosen when it fires and the charging template on
the fortress (built); B6 ordnance checked along its whole move (built); C18 Eldar MMS moves lose
5cm in contact with blast markers like anyone (sign-off 58; blast markers aren't celestial
phenomena); C21 the Dying Race's flight: the player chooses the nearest celestial phenomenon or
table edge (MMS p.4, "player discretion"; the AI's nearest edge is judgement); C30 Rescue: the
defender chooses the short edge (AI: the left); C32 Line Breaker: the defender chooses the long
edge; C35 Cruiser Clash deploys alternately ("the players alternate deploying ships"); C38 Alien
Intervention: the controlling player chooses the long edge the allies enter from (AI: the top);
C36's off-table entry stays a known gap; E: deployment must keep bases apart.
Still open (owner): A1, A2 (recommend half: s.38 scores the points value, and the reserve was
bought at 50%), B1's single-fortress template placement, B8, B13 (the reviewer leans to the
Caravan always moving), B14, C26 (rounding of the +50%), C29.
Booklet: the Minefield entry's "(not in a planet's gravity well)" should go back to the source
("rather than in the gravity well of a planet"); Ciarán has ruled a minefield may be placed in
a gravity well.

### Owner rulings (2026-12-17) on the 2026-12-03 review

Copied to main on 26 December as text only. "Built" below means built in simulator code that was never merged
(branch `claude/battlefleet-gothic-simulator-3sUkl`, deprecated); the rulings themselves stand for the Spawn game.

Ciarán's rulings on the items the 3 Dec review left to the owner, and the review's Change
verdicts checked against the code on 2026-12-17. Readings R1, R3, R4, R5, R7, R8 and R10 left
docs/UNCONFIRMED_READINGS.md for here.

Rulings (17 Dec):
- **A2 (was R1).** A Webway Portal reserve's discount counts for list building only. When damaged or destroyed
  the ship is worth its normal, full VP (owner, 23 Dec; restated 26 Dec). This replaces the 17 Dec ruling of
  half VP, which the simulator still plays. Built in the Spawn game (`9168f920`).
- **B1 (was R4).** A single Blackstone Fortress's charging template is placed where its player
  chooses: on its base edge, at a bearing a human picks when the charge begins
  (`blackstone.choose_template`, `GameFlow._mds_template_hook`, eight bearings); Auto and the AI keep
  straight ahead. The choice ends with the charge.
- **B8 (was R5).** A Fortress crippled while charging does not fire: the charge is lost, checked at
  the start of its turn and again before it fires (`blackstone.lose_charge_if_crippled`).
- **B13 (was R7).** The Nicassar Caravan may stay put in a planet's gravity well. Already built.
- **B14 (was R8).** The Caravan may disengage. Already built.
- **C20.** Foresight's critical re-roll covers only the hits of the attack that triggered it (XR:
  crits from "these hits"); the ship then stays on Brace for Impact as normal, until the end of its
  next turn. Already built (`combat._resolve_damage_saves` passes Foresight to that attack's damage
  only; `eldar.use_foresight` sets an ordinary Brace).
- **C28.** Domination on another table size: the players choose how the objective positions are
  placed. Built: asked only off the 180 x 120cm table (`scenarios.domination_placement`,
  `GameFlow._domination_placement_hook`): keep the diagrams' distances from the edges (Auto, and what
  the zones always do) or scale the positions with the table. Not asked when both players are AI.
- **C29 (was R3).** Ambush: the defender may not go on any special orders during its first turn except
  Brace for Impact; bracing is allowed, the attacker's first turn included. Built:
  `scenarios.orders_forbidden(gs, ship, order)` lets Brace through in Ambush; the Brace paths (the
  command check, the reactive Brace, the AI's Brace value, Foresight) pass the order.
- **C41.** CAP fighters intercept before the turret roll. Already built (`waves.cap_survivors`).
- **C47.** Emergency Energy Reserves: "the ship's Speed cannot be reduced below 15cm" applies to
  every reduction of its Speed value, crippling and Thrusters Damaged included, not to the distance
  lost moving through blast markers (which doesn't change the Speed value). Built
  (`Ship.effective_speed`; never above the ship's own Speed). Ciarán notes the sentence may not be in
  the official Mechanicus rules, but it stands as XR prints it.

Also confirmed 17 Dec (booklet-issues numbering, docs/RULING_CONFUSIONS.md section 4): the 2 Dec
rulings on C3 (the extra defence points rolled at deployment) and C4 (only scenarios that always
place a planet) stand over the booklet change log's recommendations. No code change: the engine
already follows them.

Correction to the 2026-12-03 record above: it listed C1, C20, C24, C26, C41 and C44-C47 as
"confirmed as built", but the review marked these as Change verdicts. Checked against the code
on 2026-12-17:
- **C1, first half (built 2026-12-17).** A Rok's All Ahead Full drift doesn't stop at the table edge
  (s.37: "any vessel that moves off of the table edge during play for any reason counts as being
  disengaged"): drifting off disengages it, or destroys it where the scenario says so
  (`roks.drift`). The AI's drift choice prices an off-table end as disengaging
  (`AIPlayer.rok_drift_choice` uses `_off_table_score`). Second half (four blast markers, one on
  each diagonal): OK as built.
- **C20.** Built (above).
- **C24, second half.** Power Conservation applies only to Necron capital ships: escorts never
  conserve power. Already built (`necrons.conserving_power`).
- **C26 (was R10; built 2026-12-17).** Reciprocating Tesla Pylons: the +50% rounds up (XR rounds
  weapon values up elsewhere); the split between arcs rounds down as printed; an arc with no target
  still loses its share (`necrons.tesla_plan`).
- **C41, first half (not built: docs/TODO.md 9).** s.23: a resilient squadron that passes its save
  "must immediately stop where the interaction took place"; it "may be split from the wave", and "if
  they are not split off, the wave cannot move". The engine rolls the save but doesn't stop the
  squadron there or hold the wave.
- **C44.** Light cruisers in a fleet list's Cruisers category count as cruisers (update 58): the
  Endeavour, Endurance and Defiant count as Mechanicus cruisers for Bakka. Already built.
- **C45 (built 2026-12-17).** Fleet Defence Turrets: crippled ships give no bonus (already built), and
  the 15cm is measured stem to stem ("distances for firing weapons (and other ship-to-ship effects) are
  measured from the stem of the ship's base to the stem of each target model"), in the engine
  (`ordnance.get_massed_turret_bonus`) and the AI's buff reach (`buffs.in_reach`). It was base to base.
- **C47.** Ruled (above).

### Deployment: bases apart (owner review E, built 2026-12-03)

Bases may touch (base contact) but never overlap, at deployment for every ship and between a
squadron's own ships (`deployment.validate_placement`, `validate_squadron_placement`). The
AI's placement and Auto-Place try their planned spots, then the compact block (also turned 90
degrees for narrow zones), then `deployment.search_valid_positions`: spots across every
rectangle of the zone that pass every check, the scenario's own rules included, trying one
heading for the whole group, each ship's own, the headings of its side's ships already placed
and the four table edges. Squadrons in scenario auto-placements that alternated slots across
the centre (Planetary Assault and Destroy the Docks attackers) use the formation-aware
placement. Readings: a capital squadron formed after Planetary Assault's alert units,
Macharia's End's vanguard or Destroy the Docks' forces were picked ship by ship is on alert /
in the vanguard when any of its ships is, and deploys with its first ship's force.

### The Planet Killer's recharge (Imperium p.24, 07_chaos.md; built 2026-12-03, readings)

"On a double 6 it malfunctions (a critical hit on the Planet Killer, and the gun is useless for
the rest of the battle); on any other double it may fire only once more." Built: a Reload
Ordnance check while the gun is spent and working rolls its two dice
(`movement.do_command_check`, `combat.armageddon_reload_dice`); reloading only torpedoes is
the usual 2D6 with no risk. Readings: every roll made for the check counts, a re-rolled one
too, passed or failed (a double 6 always fails anyway); "once more" marks the gun
`armageddon_last` and it shuts down (`armageddon_broken`) after that shot. The AI subtracts
the risk from the reload's value (`AIPlayer._armageddon_reload_risk`: 1/36 of the next shot
and a critical hit, 6/36 of the later shots, valued as the next one every two of its turns
to the turn limit; judgement on the later shots).

### Fra'al Battlecruiser and Pthuxutl disruptor cannon (05_rogue-traders.md; built 2026-12-03, readings)

Fra'al Battlecruiser: "Moves and turns as a battleship" is the battleship's 15cm before a turn
(`moves_as_battleship`); no Come to New Heading (`ponderous`); "Must attempt to disengage
each turn once crippled (+1Ld while doing so)": the forced disengage test at the end of its
movement phase, as Demiurg mercenaries take it, with +1 Ld (`disengage.flees_crippled`); a
failed test sends it to the nearest edge as any forced test. Ether Cannon: a lance; once per
turn, after at least one hit (after holofield / shadowfield saves) and before damage, a D6
above the target's starting shields places a blast marker per shield still up (shield
impacts, nearest the firer), so its hits and any later ones meet no shields
(`combat.ether_overload`); the AI counts the chance in the cannon's own hits.
Pthuxutl disruptor cannon: a lance; against "any ordnance marker or wave that attacks the
ship", a single D6 just before the turrets fire (after CAP fighters), wherever the attack is
resolved (a wave or craft at the ship, a torpedo salvo contacting it). Readings: it needs a 6,
as any shot at ordnance (s.30); a hit removes the marker or its whole wave; once per attack,
whether or not it fired in the shooting phase, unless a critical has silenced it; it always
fires (it costs nothing). The AI's ordnance estimates don't count it yet.
Stryxis Caravan Vessel (built 2026-12-03): the Rok / Warsphere rules as its profile says
(`roks.ROK_UNITS`: exactly 10cm, All Ahead Full passed automatically with a 2D6cm drift,
never slowed, free orbit turns, crits +1 damage, four blast markers at 0). Ghost-Light
weapons are batteries and lances whose hits roll no critical checks (`ghost_light`: hits
from the Stryxis that meet shields as normal, so not its rams).

### Fire Ships (support assets; built 2026-12-03, readings)

Built (`src/fire_ships.py`, rule `fire_ship`): a fire ship may detonate after any stage of its
move unless braced (a human is asked, "Auto" the AI's choice); 3D6cm, D3 Fire criticals on
every ship in range, friend or foe, ordnance in range removed, then it is destroyed (a blast
marker); destroyed by damage, a D6 of 6 detonates it instead (`combat.resolve_catastrophic`);
-1 Ld on All Ahead Full. Readings: "during its move" is after any stage (a move can stop at any
point first); one 3D6 and one D3 for the whole detonation; range base edge to base edge
(ordnance: within the range of its base); escorts burn as any ship. AI: detonates when the
expected VP (exact 3D6 range, each ship's D3 fires by `fire_value`, friends against, less the
fire ship's own value) is positive (judgement: a later, better detonation isn't weighed);
its moves count the detonation where they end and the way to its best detonation (at the
enemy ship where one is worth most, in proportion to the distance closed).

### Terminus Est (Imperium p.51; built 2026-12-03, readings)

Its cost is the booklet's 420 (footnoted "420*"). Ponderous; Miasma of Pestilence (the
Plague Fleet boon's engine rule, `miasma`); the free Mark of Nurgle and the Death Guard crew
were already read from its notes. Hives of Nurgle (`src/hives.py`): macrobatteries; after any
stage of its move, at most one blast marker per hive not silenced by a critical, over its
whole move that turn, anywhere along that stage's path (a human picks from the path's start /
end; "Auto" and the AI where a marker is worth most: enemy shields knocked down against our
fire next turn, our own against theirs). Readings: "after the ship moves" includes each
stage of a staged move; "functioning" means not disabled by a critical hit.

### The Rogue Trader Man O' War (05_rogue-traders.md; built 2026-12-03)

Built as the booklet's configuration (`src/man_o_war.py`): a Brig hull plus options, each with
its points; chassis (Galleon, Grand Galleon, Ship of the Line: a battleship, Ponderous),
defences, a dorsal weapon (Galleon or Ship of the Line), one prow weapon (Prow Lances brig
only; Prow Macrobatteries not a brig, not with 6+ prow armour), port / starboard sets (one, a
second on a Grand Galleon or Ship of the Line, one more with 8+ hits; galleon-or-larger sets
and each set's own limit); weapons of the same range, type and arc combine into one. The
booklet's Examples 1 and 2 come out exactly. In the Expedition and Wolf-Pack lists it counts
in the section its chassis names (`fleet_lists.section_of`). Not built: Fortune (no Rogue
Trader Fortune is tracked), the Special Refits (Appendix 2's Imperial and Xenos Refits
tables; their effects aren't built yet), its place in a Fleet Detachment.

### Ramilies Star Fort and Fortress-Monastery (Imperium p.87 / p.145-147; core built 2026-12-03, readings)

Model (`src/star_forts.py`): the station deploys as one immobile record; at the start of the
game it becomes four quadrant ships on its base (front, left, rear, right, each facing its own
side, each with the profile's 12 hits, 4 shields, 4 turrets, 6+ armour and the quadrant
weapons) and the basilica (the original record: the basilica weapons, not targetable,
destroyed with the last quadrant). So each quadrant's damage, crippling at 6 damage points,
criticals, damage control, special orders (the split orders) and raids are its own. Its Ld is
rolled once (Ramilies) and shared; the Fortress-Monastery has a fixed Ld 10 and its First
Company's Terminator honour guard on every quadrant. Rotation is a free option (clockwise /
anticlockwise), 45 degrees at the start of each of its movement phases.
Built: the Star Fort / Fortress-Monastery Critical Hits table per quadrant (11 and 12 put the
same extra damage on every other quadrant, 11 loses the basilica's weapons, 12 rolls again);
a quadrant at 0 hits is out of play; the last one rolls the station's Catastrophic Damage table
(wrecked: an asteroid field over its base; collapse: a 15cm field; meltdown: 8 lance shots on
every ship within 4D6cm, ordnance there removed, a solar flare from it on everything else,
2D6 blast markers; implosion: 4 lance shots on every ship and ordnance marker within 4D6cm, a
warp rift, everything else pulled 15cm towards it); massed turrets with the two neighbouring
quadrants only; only a space hulk may board it; each quadrant's teleports; a 0-1 section in
each Imperial Navy / Space Marine list (2000+pt fleets); every stationary defence now clears
D6 blast markers from its base in its player's end phase (s.36; a station once, by its
basilica).
Readings: a quadrant's weapons fire into its own quarter (the front arc of its side); an
attack, raid or teleport hits the quadrant whose quarter holds the attacker's stem (a bearing
of exactly 45 degrees goes anticlockwise), ordnance the one whose quarter holds the marker
when it touches, and an area effect (nova cannon, explosion, fire ship) the quadrant facing
its source; a blast marker on the base counts against the quadrant on its side and its two
neighbours, never the opposite one; damage meant for the basilica goes round the remaining
quadrants one hit at a time, front first; a quadrant is worth a quarter of the station's
cost for victory points; s.36's defence roll is the active player's for its own defences.
The basilica acts under every quadrant's orders at once (built 2026-12-09,
`star_forts.under_order`: Locked On, Braced (its firepower and strength halved) and reloaded
with any quadrant; it takes no orders of its own). Docked ships already mass turrets with every
quadrant (in base contact; +3 at most). Not built:
the destroyed quadrant as an asteroid field, the station boarding ships in base contact,
replacing a planet, the campaign rules, docked ships in the massed turrets. Docking (built
2026-12-09, `star_forts.dock_station` / `at_pier` / `pier_reloads`): a friendly ship in base
contact with a station that doesn't rotate may halt (no minimum move) and passes Burn Retros
with no check; at a pier (its base across a boundary between two quadrants: reading) it rolls
+4 damage-control dice, and every second end phase of its player docked there, not braced, it
reloads its ordnance with no check. Re-rolls (built 2026-12-09): the Ramilies'
free one and up to three bought (+25 each, "Station: N re-rolls"; the Fortress-Monastery bought
only) are held by the basilica for every part of the station; with the fleet commander aboard
they join his for the whole fleet (and the station has his Ld).

### Chaos daemonships (07_chaos.md, Imperium pp.21-22; built 2026-12-04, readings)

Built (`src/daemonships.py`): the upgrade (+50 battleship, +30 grand cruiser, +25 heavy
cruiser or cruiser; not light cruisers nor ships that always have a Chaos Space Marine crew)
in the Black Crusade and god-fleet lists, one per full 1000pts, never with a Chaos Space
Marine crew or a Chaos Lord / Warmaster aboard, never squadroned. It starts in the Warp (off
the table). At the end of its player's movement phase: in the Warp, it may translate (a D6, 2+
arrives spectral within 20cm of a capital ship, facing any way; back from haunting it may
regain hits: D6 +1 battleship +1 per full turn haunting, 4-5 one hit, 6+ two); spectral, it
may materialise unless in base contact with an enemy (a Leadership test, failed: half
armament to the end of the turn; no special orders until the end of its next turn); on the
table, it may return to the Warp (haunting: removed as disengaged, repairing on 4+, its fires
still burning). Spectral: never a target or harmed, fires and launches nothing, takes no
orders, not slowed by blast markers, ignores celestial phenomena, its Mark doesn't affect
enemies; enemy vessels within 15cm take -1 Ld on command checks and disengage tests. Once
crippled it stays crippled for victory points.
Readings: it materialises only in its own movement phases, never the phase it arrived; its
player picks the arrival spot (a human picks the capital ship, the spot is 12cm from it away
from its fleet; the AI the enemy capital ship worth most); "a full turn haunting" counts its
own player's turns. AI (judgement, To do 33): always translates, materialises when an enemy
is in range of its guns, haunts when solid and crippled. Not built: the assault points /
Exterminatus exclusions (no daemonship is offered those anyway), the campaign rules,
Brace for Impact while haunting (nothing it could save off the table). Reload Ordnance while
haunting (built 2026-12-08, `daemonships.warp_reload`): tested at the end of its movement phase,
unless a command check has failed that turn or it may not take orders; the AI always tries.
Checked 2026-12-08: the 20cm reach and the 15cm aura are measured base edge to base edge;
the ship it arrives by must be an active capital ship on the table (not itself); a spectral
daemonship rolls no damage control and takes no fire damage (`end_phase_skipped`), a haunting
one does both.

### Inquisitors, the Ordos and their upgrades (04_inquisition-grey-knights.md; built 2026-12-04, readings)

Built (`src/inquisition.py`): Inquisitors (Ld 9, 50pts) and the Inquisitor Lord (Ld 10, 75pts,
0-1), each of one Ordo, on any Imperial Navy, Adeptus Mechanicus, Space Marine or Inquisition
capital ship, with up to two re-rolls (25 / 50); the Inquisitorial Fleet Detachment needs 1-3
of them; Elite Captains (and their re-roll) offered on the joined fleet's ships too;
Inquisitorial retinues (+15; attackers re-roll a boarding action that would win and a raid
that would work against the ship; cancelled by an attacker who may re-roll); the Ordo
upgrades: Battle Sister detachment (crew +1, +2 with Celestians), Celestian bodyguards
(teleport results re-rolled; 2D6 pick one with Battle Sisters), hellfire sentry guns (+2D3
troops defending), Deathwatch kill-team / Grey Knight Purifiers (teleport 2D6 pick one, +2
instead of other bonuses), Deathwatch Terminators / Grey Knight Paladins on the Lord's ship
(3D6 pick two, +2 each), Grey Knight Interceptors (Banisher battle barges / strike cruisers:
teleport results re-rolled), the Banisher's Purifiers on a Brother-Captain's or the Inquisitor
Lord's ship; one honour guard a ship (they double teleport range and bring Teleport Assault);
an Ordo upgrade needs an Inquisitor of that Ordo in the fleet; a ship never mixes Ordos.
Readings: "may force an attacker to re-roll" is used whenever it would help the defender; the
teleport re-roll is taken on a raid that would have no effect (as Wings of Fury's default).
Not built: radical Inquisitors (Purgator, xenos reserves and refits, Malleus Marks and
daemonhosts), the Secret Ploys per Ordo, the gun-cutter swap on Navy / Mechanicus ships with an
Inquisitor. The AI's teleport values don't count honour guard dice yet (any honour guard).

Built 2026-12-08: the Secret Ploys, a random one for each Ordo whose Inquisitor (or Inquisitor
Lord) the fleet includes, and one for a Banisher fleet led by its Inquisitor Lord, each in a
slot of its own (`subplots.faction_subplots`); the gun-cutter swap ("Inquisitor: gun-cutters",
free, a Navy or Mechanicus carrier with an Inquisitor aboard): every bay carries only
gun-cutters at half strength, each bay halved rounding up (reading, as the standing ruling on
halving a capital ship's weapons: S3 + S3 make 2 + 2).

Radical Inquisitors (built 2026-12-08, `inquisition.radical_options`; not in a Banisher fleet):
Ordo Hereticus, a Purgator vessel (one battleship or Inquisitorial Cruiser, free): an
Exterminator in the Exterminatus scenario besides the nominations; each Fire critical it or
its ordnance rolls on an enemy brings a second Fire (`purgator_fires`); every other capital
ship of the fleet -2 Ld from the start unless it carries an Inquisitor, Elite Captain or battle
sisters (`purgator_leadership`, in the pre-battle rolls). Ordo Malleus: a Mark of Chaos (not
Undivided) +15 on the ship with the Malleus Inquisitor, with the Chaos Marks' rules; then no
Grey Knights ship or honour guard in the fleet. Readings: the Purgator's free cost (the text
gives none); Fires from melta torpedoes aren't doubled (only rolled criticals). Not built: the
Malleus daemonhosts (no cost in the booklet: docs/OPEN_QUESTIONS.md), the Xenos radical's
reserves and Xenos refits.

### Mark of Chaos Undivided (07_chaos.md; built earlier, plain Leadership tests 2026-12-08, readings)

Built (`src/chaos_undivided.py`): on the Warmaster's or Lord's ship; once per game, before a
Leadership test or command check, the whole fleet uses the marked ship's Leadership (never
lowering a ship's own) until the end of that player's turn; changes meanwhile (Bridge
Smashed) are kept when it ends. Offered before command checks (orders, Brace, target
priority) and, since 2026-12-08, before plain Leadership tests: disengaging (a squadron once,
for its best ship), asteroid and warp rift navigation, guided torpedoes, ramming, a
daemonship materialising, Navigate the Storm's recovery, Surprise Attack's alert and the
Warp Storm's return. Readings: it is offered only when it would raise the testing ship's Ld;
not for tests at a fixed Ld (Heed the Machine Spirit, the Nightmare field) or ones its rules
make automatic or forbid (Siren's Summon). AI (judgement, To do 33): used when it adds at
least 0.25 to this test's pass chance, or any gain while the fleet averages a full point.

### Lord Admiral Rath and the Imperial Ship / Weapon Refits (01_imperial-navy.md, Appendix 2; built 2026-12-08, readings)

Rath (Bakka list): Ld 10, 150, two free re-rolls and more bought at the Navy's costs
("Lord Admiral Rath: N extra re-rolls", 25 / 50 / 75), +1 defending against boarding, only
in a fleet of 1500+pts (Abaddon: 1000+), on a battleship if the fleet has one
(`fleet_lists.named_commander_errors`; the fleet's size read as its points limit). The Pride
of Bakka: before the game his ship rolls a D6 on the Ship Refits and a D6 on the Weapon Refits,
re-rolling what it can't take (`refits.pride_of_bakka`, in the pre-battle rolls with the
torpedo types and the Vault of Technology, `fleet_loader.pre_battle_rolls`; the headless
runner now makes these rolls too). Refit effects (`src/refits.py`): Improved Logic Engines
(no blast-marker -1 on command checks), Improved Sensor Array, Superior Damage Control (+1
repair die), Reinforced Hull (+25% hits rounding up, -5cm; not escorts), Additional Shield
Generator (+1), Overloaded Shield Capacitors, Extra Turrets (+1; re-rolled at 6+),
Auto-loaders (+1 Ld reloading; re-rolled without ordnance), Superior Fire Control (+1 Ld Lock
On), Turbo Weapons (no right shift beyond 30cm), Targeting Matrix, Motion-Tracking Targeters
(on All Ahead Full, Burn Retros or Come to New Heading its macrobatteries and lances lose 25%
rounding up, read as Tactical Reserves: ceil(0.75 x FP)). Not built: the Engine Refits,
Rath's campaign rule.
The named flagships (built 2026-12-08, `booklet_options.named_flagship_options`): the Dominus
Astra, an Emperor option at no extra cost (365) in the Bakka list, and the Se'arle O'Mesme, a
Custodian option +70 (400) whose bays carry Tiger Sharks as well as Mantas; each 0-1, only in
its commander's fleet, who must ride it (`fleet_lists.named_commander_errors`).
The Engine Refits and the Xenos Refits (built 2026-12-08, `src/refits.py`): Arrester Engines
(+1 Ld on All Ahead Full / Burn Retros), Navigational Shields (never slowed by blast markers
or clouds), Auxiliary Power Relays (+5cm), Secondary Reactors, Manoeuvring Thrusters (-5cm
before turning), Silent Running (+2 Ld disengaging; failed, 10cm straight ahead, always taken:
judgement), Signal Jamming Array (it and its squadron never count as Enemy Contacts), the
Magneto-Gravitic Deflector Field (no blast-marker damage, asteroid tests passed), Refraction
Shield (+10cm range for enemy direct fire, as Night Shields; not teleports), Extraordinary
Repair Systems (with no critical damage, a damage-control roll restores a hit on a 6, as a Big
Mek), Rail-Accelerated Torpedoes (+10cm the turn launched; re-rolled without torpedoes),
Piercing Ammunition (no shift for blast markers in the line of fire; dust clouds still shift),
the Xenos Weapon Emplacement (a 60cm FP1 L/F/R dorsal lance, or +1 to a standard lance with that
range and arcs), Jink Engines (`refits.jink_start` / `jink_saves`: a Leadership test at the
start of each shooting phase the enemy fires in, always taken; passed, a 6+ save before
shields against each hit from enemy direct fire to the end of the turn, never while braced).
Evasive Jets (`refits.evasive_start`: at the start of the enemy's shooting phase a Leadership
test, then a 45° pivot where it stands; no special orders to the end of the next game turn)
and Gravity Anchor (`refits.anchor_end`: at the end of its movement phase, outside gravity
wells, an extra 45° pivot). AI (judgement, To do 33): Evasive Jets turn when the enemy's
expected VP on the ship as both stand drops by more than the order it would give up next turn
(`ai_player.next_order`); Gravity Anchor turns when our guns' expected VP in the coming
shooting phase less the enemy's on us rises. A Xenos Cutter squadron
carries one refit for all its ships (`fleet_lists.cutter_refit_errors`). Bought (`booklet_options.refit_purchases`, at the tables' points; a shared name is one
refit): a Man O' War up to two, a Carrack one, a Xenos Cutter one Xenos refit of 10pts or less,
a radical Ordo Xenos Inquisitor's ship one Xenos refit (none with Space Marines or the
Deathwatch in the fleet). Fortune isn't tracked.
Kor'O'Mesme (Tau): his ship has Improved Logic Engines and the Superior Pilots crew skill (its
fighters, bombers and multi-role craft acting as either get a 4+ save, or improve theirs by 1
to 2+ at best; set when launched, `ordnance.pilots_save`; a combined squadron launch only when
every contributor has it).

### Abaddon's "You Have Failed Me for the Last Time..." (07_chaos.md; built 2026-12-08, readings)

Built (`src/abaddon.py`): when Abaddon's re-roll is spent on a command check or Leadership
test and the re-roll fails too (after Strands of Fortune), aboard his own ship it takes 1
damage (past shields like an automatic hit; a Brace saves; criticals as usual); otherwise his
ship marks the offender, and at the start of his next shooting phase each of his gunnery and
lance weapons that can bear on it (in arc and range of any of its ships) fires half its
firepower, rounded up, at it (as if it were enemy; the rest stays for the phase). Its
survivors get +1 Ld for the rest of the game (once a ship). If none of his weapons can bear
then, it is left to its fate: no bonus and no more of his re-rolls. Readings pending the
owner (docs/OPEN_QUESTIONS.md): "at least half its firepower" as half of each weapon that
bears, rounded up, chosen automatically (no prompt); "not in range or fire arc" judged in
that shooting phase; the damage to his own ship rolls criticals; the bonus is per ship.
AI: its re-roll choices weigh the expected cost of his wrath (docs/AI_DECIDES.md 16).

### God-fleet boons: Warp Beasts, Strands of Fortune, the Berzerker Tide (07_chaos.md; built 2026-12-04, readings)

Built (`src/chaos_boons.py`): Warp Beasts (+25, up to two Mark-of-Tzeentch ships): once per game
at the start of its shooting phase, D6 automatic damage on one enemy within 15cm past shields
and every defence (a Brace already on saves); the AI and "Auto" pick the enemy where it is
worth most expected VP, at the first chance (judgement, To do 33). Strands of Fortune (+25,
on a commander's ship): the first failed re-roll for its own ship or squadron (special
orders, Brace, target priority) becomes a pass. The Berzerker Tide: every Mark-of-Khorne ship
of a Berzerker Fleet (the fleet file's list), after winning a boarding action, may inflict D3
extra critical hits on the ship boarded (then no special orders until the end of its next
turn; the AI always takes them, judgement). Readings: Warp Beasts don't stop its guns;
Strands are spent automatically on the first failed re-roll they can save; the Tide's
criticals follow a won action. The Tide's extra attack craft (built 2026-12-08): right after
the phase's launches a Mark-of-Khorne ship of the fleet that launched attack craft in it,
with an enemy ship or enemy ordnance within 20cm, may add D3 markers of its first marker's
type, placed on it, outside the fleet's launch limit; its bays then can't reload in its next
turn (`chaos_boons.tide_launch`, `reload_blocked`). Readings pending the owner
(docs/OPEN_QUESTIONS.md). AI (judgement, To do 33): always.

### Ork clans and More Dakka (11_orks.md; built 2026-12-08, readings)

Built (`src/ork_clans.py`): Bad Moons, Deathskulls and Blood Axes as clan options for a Boss
(+50% of his cost, on his own ship, as Goffs and Evil Sunz); Snakebites free on any ship
without a clan. More Dakka! (once a turn, a random firepower / strength re-rolled, the second
result standing); Bad Moons (once a turn, one re-rolled, the higher kept; never the same
weapon twice); Deathskulls (+1 / -1 on each critical hit and raid result they suffer);
Blood Axes (+2 Ld when re-rolling a command check); Snakebites (+1 assault point when they
score); up to two Nobz per 500pts or portion thereof. Readings: the choices are automatic,
by expected value: Bad Moons re-roll a roll below the dice's average, More Dakka one below
average once Bad Moons is spent or absent; Deathskulls take whichever of -1 / 0 / +1 the
enemy values least (a tie goes lower). Not built: a Boss's authority over further ships
(the bonus is on his own ship).
Mob Rule (built 2026-12-08): an Ork escort squadron of two or more ships tests on its number
of members (max Ld 8; Blood Axes +2), modifiers applied after, even when another unit has
failed a check that turn; a squadron that failed a check this turn can't try again either
way. Reading: used automatically when its Ld beats the leader's or another unit has already
failed (`ork_clans.mob_ld`, in `TurnController.issue_squadron_order`). The AI's pass chances use it
too (`AIPlayer._pass_chance`).
Clan authority (built 2026-12-08): a ship given "Clan: X (under a Boss's authority)" (free)
carries clan X's bonus; the fleet builder allows such ships or escort squadrons (a squadron
counts once) up to its X Bosses' further slots (Big Boss 1, Mega Boss 2; the Boss's own escort
squadron is free), no squadron mixing two clans, and a commander's re-rolls never go to a ship
of another clan (ships without a clan exempt; `ork_clans.authority_errors`,
`reroll_clan_blocked`). Readings: an unclanned ship in a clan squadron isn't flagged; Snakebites
count as a clan for the re-roll restriction.

### Rogue Trader Fortune (05_rogue-traders.md; built 2026-12-08, readings)

Built (`src/fortune.py`, checked in the fleet builder): the Warrant of Trade origin, an option
on the fleet commander's ship (required), sets the base rating; +1 for each point of the Rogue
Trader convoy ships' transport capacity (halves rounded down on the total; Cargo Modules
count), +50% (down) by Imperial Trade Mandate, halved (up) by Ministorum Bequest; Exiled from
Power +1 a non-Rogue-Trader capital ship. Spent: options' Fortune (Man O' War chassis,
shields, prow lances, an extra port / starboard set 2; Bond-Captains 1), the hired classes
(Escort Carrier / Convoy Monitor 2, recommissioned and pirate cruisers 1, the pirate strike
cruiser 2, Demiurg / Kroot mercenaries 1-2), refits (a Man O' War's first in a category 1, the
second 2...; a Carrack's 1), Xenos Cutter squadrons in a Detachment (1 for 1-3, 2 for 4-6), a
Wolf-Pack's xenos escort squadrons (1 each); Self-Promotion 1 a non-Rogue-Trader capital ship.
Recognition of Service / Cloak and Dagger: a Man O' War's third refit of one table, none of the
other. Readings: only the Rogue Trader lists' own ships count (not a Detachment's host fleet);
"non-Rogue-Trader" means allies of convenience, not the classes that "count as Rogue Trader
vessels"; every Rogue Trader convoy ship's transport counts (Escort Carriers and Convoy
Monitors too). The Wolf-Pack's pirate strike cruiser buys up to one Imperial and one Xenos refit
("Pirate Imperial / Xenos refit: ...", list-gated; no Fortune cost given, so none charged). The
Wolf-Pack's pirate escorts (Escort Carrier, Convoy Monitor, Infidel, Havoc, Iconoclast, Sloop,
Caravel) follow the convoy-ship rules (built 2026-12-09, at fleet load: Ld 7 for every check
and test, +3D6cm on All Ahead Full) unless their squadron takes "Pirate escort: acts as a
normal escort" (1 Fortune a squadron). Readings: deployment as other escorts (the convoy rules
defer to each scenario's transport rules); the Wolf-Pack's xenos escort squadrons are the xenos
factions' and Xenos Cutters, not the Chaos pirate classes.
Rogue Trader Fleet Detachment men o' war (built 2026-12-09, `fleet_lists.mow_proxies`,
`mow_count_errors`): each counts against the joined fleet's limits in the host section naming
its chassis' subtype (brig a light cruiser, galleon a cruiser, grand galleon a grand cruiser or
battlecruiser, ship of the line a battleship; in a Space Marine fleet strike cruisers, or battle
barges for the two largest); up to one per Rogue Trader and Bond-Captain. Reading: a host list
with no section for the subtype doesn't count it.

### The Planet Killer in Exterminatus (07_chaos.md; built 2026-12-09)

The Planet Killer counts as the attacker's one Exterminator (no refits, its weapons kept; the
nomination had looked for "Planet Killer" and missed "The Planet Killer", now fixed, as was
Abaddon's "must ride the Planet Killer" check). It rolls no 4+: in low orbit its Armageddon Gun
(60cm there) destroys the planet when the template reaches the planet edge
(`planet_scenarios.armageddon_exterminates`). Crippled, destroyed or with the gun out of the
battle, Chaos loses at once (`planet_killer_out`). AI: such a shot is worth the planet (half the
points on the table, as the Exterminators' kill bonus; judgement).

### The Super Mega-Death Shot combined and in Exterminatus (06_support-assets.md; built 2026-12-09, readings)

Combined (`blackstone.combine_groups` / `fire_combined`): two or three Activated Blackstones
charged and firing in the same shooting phase may fire one shot when a single template overlaps
all their bases without covering any of their stems: from that template's centre (the point
nearest their middle, a 0.5cm search), 90cm and 8 lance shots per fortress; the centre hole
still destroys outright. Readings: combining is decided when they fire (all charged that
phase), not when they begin charging; each keeps its own charging template meanwhile. AI /
"Auto" (`ai_combine`): combine when the best combined shot's expected VP (`shot_vp`, exact over
the lance dice) beats their best single shots together. Exterminatus: a fortress on the low
orbit table whose shot's template touches the planet edge destroys the planet on a 2+
(`exterminates_reach`); the AI values that as the planet (half the points on the table x 5/6).

### The Kroot Warsphere's landing (12_tau-allies.md; built 2026-12-09, readings)

A Warsphere in low orbit whose base touches the planet edge has landed (disengaged, not
destroyed), after its move or when it falls there (`low_orbit.land`); in Planetary Assault an
attacking one scores +3 assault points on landing and never by any other means (not by
declaring an assault nor by holding the field). Reading: touching counts, as "contacts" (other
ships must cross the edge to land).

### Owner ruling: Alien Intervention's drifting hulk (2026-12-09; implemented, tested)

"If a neutral hulk has no point value then the question is answered." The scenario's drifting
hulk (s.34, "any capital ship to represent the hulk") is set up 15cm above the table centre,
opposite the planet, and scores nothing for either side (left out of victory points and hulk
capture). Reading R34: the defender owns it, so it drifts 4D6cm in the defender's movement
phase; it blocks fire and may be shot like any hulk (`scenarios._add_neutral_hulk`).

### The window: panels and pop-ups out of the way (owner, 2026-12-10)

"Make sure there is an option to minimize it ... a pop up menu that you can hide and unhide.
The same thinking goes for other menus." Built (minimal Tk): the board's side panel (ship
info, the game's controls and log) hides and shows from the status bar or F9
(`BoardView.toggle_side_panel`); every pop-up window has a small "Hide" button that tucks it
into an always-on-top "Show: <title>" tab and brings it back with its modal grab
(`src/tk_peek.py`, installed at start-up); the replay viewer's controls are one slim bar with a
Details toggle (D) and Left / Right to step. Carry the same rule into the browser window.

### Planetary defences in ordinary games (owner, 2026-12-17; supersedes C4's random-planet part)

XR p.62-63 allows defences in any game for variety but warns against "every time you stick a planet on the
tabletop". The owner judged C4 too strict but does not want the AI to have defence stations by default:
scenario-driven defences (the scenario gives the defender defences and prints the extra points) are always
on; all other scenarios have none unless the players tick an opt-in battlezone "mix-up", which lets a
rolled planet open the planet-present defences. Very low priority; not built (docs/TODO.md).

### Draws (owner, 27 December 2026; the web game, not the simulator)

XR gives the win to whoever scores more, even by one point. These are the owner's own rules on top of it:

- **Victory points.** A result is a draw when the lower score plus 10% of the higher, rounded up, reaches the higher
  (so 0 to 1 is a draw), or when the lead is at most 1% of the larger fleet's points limit (15 points in a raid of 750
  against 1,500). The 1% part is skipped where a mission scores hits.
- **When that applies.** When a stalled battle between two AIs is called, and when a game reaches a turn limit that is ours
  and not printed in the scenario. Limits printed by XR or a magazine stay as written.
- **Objectives.** A lead of up to 10% of all the objectives, rounded down, is a draw. With five objectives, 3 to 2 wins.
- **Domination.** 9 to 8 is a draw, and so is 10 to 9. On a strict reading of XR the side that reaches 10
  wins; the owner prefers the draw because it is more interesting.
- **Exterminatus has no draw.** If nobody holds the field and the planet still stands, the defender wins, whatever the
  victory points say.

### Printed game lengths (owner, 27 December 2026; the web game, not the simulator)

A mission with a printed length plays that many turns unless the players choose another limit. Ten turns is only for
missions where XR prints no length.
