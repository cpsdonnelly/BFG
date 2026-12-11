# Unconfirmed readings

Readings of the booklet that are **built and in play**, waiting for the owner's confirmation.
Each says what the text leaves open, what is built, and the alternative where there is one.
Answer by number (R1, R2 ...); a confirmed or changed reading moves to `docs/RULINGS.md`.
Questions that block work (nothing built until answered) are in `docs/OPEN_QUESTIONS.md`.
Earlier IDs (A2, B1 ...) are the 2026-12-03 review's numbering.

## Scenarios and deployment

- **R1 (A2). Webway Portal reserve's VP.** Built: the half cost paid. Reviewer recommends half
  (s.38 scores the points value, and the reserve was bought at 50%).
- **R2. Squadrons and per-ship picks** (deployment fix). Planetary Assault's alert units,
  Macharia's End's vanguard and Destroy the Docks' two forces are picked ship by ship before the
  AI forms capital squadrons. Built: a squadron counts as on alert / in the vanguard when any of
  its ships is, and goes with its first ship's force.
- **R34. Alien Intervention's neutral hulk.** Built: 15cm above the centre, heading for the
  right short edge, modelled by one of the defender's capital ships; the defender owns it, so it
  drifts in the defender's movement phase (the booklet gives the hulk no owner).
- **R3 (C29). Ambush.** Built: "no special orders / disengaging during the defender's first
  turn" also covers the attacker's turn before it (Brace included). The text says only "during
  the defender's first turn".
- **R36. Barrage bombs striking the planet** (s.16, Planetary Assault). Built: a salvo scores
  when it reaches the planet's marker on the table or the planet edge of the low orbit table;
  only the attacker's salvos score; Craftworld Assault's fortresses may negate the points as
  any others.
- **R37. Planet Strike's extra bombardment points.** Built: only Ork Snakebites (+1) qualify;
  a Kroot Warsphere's +3 is for landing, which isn't holding position over the planet.
- **R38. Planetary Assault patrols placed by the attacker** (XR p.105). Built: the D6 per patrol
  unit at set-up; the attacker's placement is the AI's (as close to the attacker's edge as a
  patrol may be, 30cm in, as Craftworld Assault), also when the attacker is a human (no dialog
  yet); facing as the defender's auto placement.
- **R39. Fleet Engagement's deployment roll** (p.108). Built: a tie is rolled again (as Cruiser
  Clash); the lowest places one ship or squadron first, then the players alternate.
- **R40. The Gauntlet's Running Battle** (p.96, optional; mode `gauntlet_running`). Built: the
  convoy faces the right short edge; ordnance and blast markers move back with the ships and
  phenomena, and leave play when they drop off the end; a hulk dropping off leaves play; a
  phenomenon wholly off the end is removed; the new item (a 6) is rolled on the game's
  battlezone table (s.39), planets and effects place nothing, nothing at all when the battlezone
  isn't known; it is placed centred on the convoy's line (the AI's choice, also for a human).
- **R42. Moving onto the table** (The Raiders, Rearguard, Surprise Attack: "moves their fleet
  onto the table"). Built: the attacker deploys within 3cm of its chosen edge, bases wholly on
  the table, and moves normally in its first turn; its first move is then measured from about
  a base's radius inside the edge, giving it about 2-3cm more than measuring the move from the
  edge itself. Alternative: start off the table and measure the first move from the edge.

## Activated Blackstone Fortress

- **R4 (B1). The charging template for a single fortress.** The text places a combined shot's
  template over the fortresses' bases, clear of their stems; for one it doesn't say. Built:
  centred on its base edge straight ahead (it overlaps the base, clear of the stem).
- **R5 (B8). Crippled while charging.** Built (literal): "if not crippled" is checked only when
  the charge begins, so it still fires. Alternative: crippling stops the charge.
- **R6. Combining the shot** (built 2026-12-09). Built: decided when they fire (all charged in
  that shooting phase), not when they begin charging; each keeps its own charging template
  meanwhile; the shared template's centre is the point nearest their middle that overlaps
  every base and no stem.

## Special movement units

- **R7 (B13). A Nicassar Caravan in a gravity well.** Built: it may stay put (high orbit's "ships
  do not need to move"). Its own rule: "must move exactly 10cm ... during each of their movement
  phases"; the reviewer leans to it always moving.
- **R8 (B14). Can a Nicassar Caravan disengage?** Built: yes. It is "classed as defences for
  the purposes of shooting, ramming, etc.", and defences can't disengage; open whether "etc."
  covers disengaging.
- **R9. The Kroot Warsphere's landing.** Built: touching the planet edge counts ("contacts the
  planetary edge"); other ships must cross it to land.

## Necrons

- **R10 (C26). Tesla Pylons rounding.** Built: the lightning arc's firepower +50% rounding down,
  then split equally between its arcs rounding down. The text gives the rounding only for the
  split: should the +50% round down, up, or not at all before the split?

## Chaos

- **R11. Planet Killer recharge.** Every roll made for the Reload Ordnance check counts for the
  double / double-6 malfunction, a re-rolled check too, passed or failed.
- **R12. The Berzerker Tide's extra attack craft.** "May launch up to D3 extra attack-craft
  markers (then cannot launch next turn)". Built: right after the phase's launches, by a
  Mark-of-Khorne ship that launched attack craft in it, with an enemy ship or ordnance within
  20cm. Confirm: (a) they don't count against the fleet's launch limit; (b) they are the type of
  its first marker; (c) "cannot launch next turn" as its bays not reloading next turn.
- **R13. Abaddon's "You Have Failed Me".** Built: in his next shooting phase each gunnery and
  lance weapon that can bear on the offender fires half its firepower (rounded up) at it, chosen
  automatically, the rest free. Confirm: (a) "at least half its gunnery and lance firepower" as
  half of what can bear, not of the ship's total; (b) the reach judged in that phase; (c) the 1
  damage to his own ship rolls criticals like a hit; (d) +1 Ld per surviving ship.
- **R14. Mark of Chaos Undivided.** Built: offered only when it would raise the testing ship's
  Ld; not for tests at a fixed Ld (Heed the Machine Spirit, the Nightmare field).
- **R15. Daemonships reloading while haunting.** Built: the check at the end of its movement
  phase (its only step off the table), unless a check has failed that turn.

## Orks

- **R16. Mob Rule.** Built: used automatically when the squadron's size beats the leader's Ld
  or another unit has already failed a check this turn.
- **R17. Clan authority.** Built: an unclanned ship in a clan squadron isn't flagged; Snakebites
  count as a clan for the re-roll restriction.

## Inquisition

- **R18. The Purgator vessel.** Built: free (the text gives no cost); an Exterminator on top of
  the scenario's nominations; the -2 Ld from the start of the battle; melta torpedoes' Fires not
  doubled (only rolled criticals).
- **R19. The gun-cutter swap.** Built: each bay halved, rounding up (as the standing ruling on
  halving a capital ship's weapons: S3 + S3 make 2 + 2, not 3).
- **R20. Secret Ploys.** Built: one per Ordo among the Inquisitors and Inquisitor Lords; a
  Banisher fleet's only when led by its Inquisitor Lord (not an Elite Daemonhunter).
- **R33. The Banisher's sub-plot exchange.** Built: allowed when the fleet's list is the Banisher
  Fleet and the enemy's main faction is Chaos; once, before the sub-plots are set up; a human
  picks in a prompt, the AI swaps a sub-plot whose effects aren't built for Vendetta and
  otherwise keeps what it rolled (judgement).

## Named commanders

- **R21. Rath and Abaddon's fleet sizes.** Built: "a fleet of 1500+pts" read as the points
  limit, not the fleet's spent total.

## Refits (Appendix 2)

- **R22. Motion-Tracking Targeters.** Built: "reduced by only 25% (rounding up)" as
  ceil(0.75 x FP), the engine's reading of the Tactical Reserves wording.
- **R23. Jink Engines.** Built: the test at the start of each shooting phase the enemy fires in,
  always taken; the 6+ save before shields.
- **R24. Evasive Jets and Gravity Anchor.** Built: both a pivot where the ship stands; Evasive
  Jets' "next turn" lasts to the end of the next game turn; Gravity Anchor's turn at the end of
  its movement phase.
- **R25. Silent Running.** Built: the 10cm move after a failed disengage test always taken (no
  prompt).
- **R26. Refraction Shield.** Built: +10cm to enemy direct-fire range, not teleports.
- **R27. Rail-Accelerated Torpedoes / Piercing Ammunition.** Built: Rail re-rolled for a ship
  with no torpedoes; Piercing Ammunition lifts only the blast markers' shift (a dust cloud in
  the line of fire still shifts).

## Rogue Traders

- **R28. Fortune.** Built: (a) only the Rogue Trader lists' own ships count, not a Detachment's
  host fleet; (b) "non-Rogue-Trader" means allies of convenience, not the classes that "count
  as Rogue Trader vessels"; (c) Escort Carriers' and Convoy Monitors' transport capacity adds
  Fortune; (d) the pirate strike cruiser's refits cost no Fortune (none is given).
- **R29. A Detachment's men o' war in the host's limits.** Built: counted in the host section
  naming the chassis' subtype; a host list with no such section doesn't count it.
- **R30. Wolf-Pack pirate escorts.** Built: deployment as other escorts (the convoy rules defer
  to each scenario's transport rules).

## Star forts

- **R31. Piers.** Built: a pier is where a boundary between two quadrants meets the base (a ship
  whose base that line crosses); "two complete turns" counted at its player's end phases.
- **R32. Station re-rolls.** Built: the Ramilies' free one plus up to three bought; the
  Fortress-Monastery's bought only; with the fleet commander aboard they join his.

## Space stations

- **R35. Orbit Lost** (Space Station Critical Hits 8-9, Rulebook p.62). Built: at the start of
  the station's movement phase it falls D6cm straight towards the nearest planet's centre,
  facing unchanged; "hits the marker" means its base touches the planet, and it is destroyed
  (no catastrophic damage roll); with no planet on the table it doesn't fall.

## Sub-plots

- **R41. The Decoy / Mimic Drive.** Built: the disguise is the faction's cheapest cruiser (else
  its cheapest capital ship), chosen automatically, also for a human; the decoy has a
  conventional transport's profile but not its transport capacity, and is never put in an
  escort squadron; it is revealed when it fires, is fired upon, or is attacked by ordnance;
  only shooting by an enemy capital ship (not escorts, defences or ordnance) meets the
  objective; while hidden, the enemy sees the disguise's full profile less any damage it took.

## Orks

- **R43. The Kill Kroozer's side zzapp gunz** ("replace both side heavy gunz with zzapp gunz
  (30cm D3+1, L/R) +20pts", only with the torpedo launcha). Built: the two side mounts stay
  separate, a port and a starboard zzapp gun, each FP D3+1; the option costs the launcha's
  +10pts plus +20pts. Alternative: one zzapp mount firing left or right.
- **R44. Soopa boostas fitted as standard** (Dethdeala, Kroolboy, Savage Gunship: "Free soopa
  boostas"). Built: their +5cm is the profile's speed ("Ships always equipped with them have
  this extra speed in their profile"); they also get the extra +1D6cm on All Ahead Full.
- **R45. Grabbin' klaws' lock.** Built: the lock is a drawn combat, resolved again at the
  attacker's next end phase like any grapple; after that boarding the klaws roll again or the
  ships let go ("until the end of the next turn"). A true draw still grapples for good.
- **R46. The Rogue Trader's man o' war** ("assigned to the most expensive man o' war present
  (by points and Fortune cost combined)"; also in a Fleet Detachment). Built: points plus
  Fortune summed, without the commanders' own options (the Rogue Trader's and Bond-Captains',
  their re-rolls, the Warrant); a tie lets him take either; checked in the fleet builder and
  when he moves at deployment.
- **R47. Destroy the Docks' asteroid fields** ("place an asteroid field anywhere outside the
  planet's gravity well (30cm from the marker's edge)", the attacker first). Built: a legal spot is
  outside the well measured to the field's centre less its 7.5cm radius, on the table, and at least
  20cm from the other field (judgement: the "30cm from the marker's edge" read as the well's edge,
  and the fields kept apart). A human picks one of six spread-out spots; Auto keeps the old
  automatic positions.
- **R48. The Convoy's entry point along the defender's edge.** Built: a human picks one of six
  heights evenly spaced from 45cm along the table to 45cm short of its other end (the booklet's "at least 45cm
  from either long edge"); Auto is the table's middle, as before. The six heights are judgement.
- **R49. Surprise Attack's full-alert units, after a human's pick.** Built: the defender picks each of
  its D3 units in turn (the first pick from the whole fleet); Auto from any point takes the dearest
  remaining units (as the Auto split always did, ties in fleet order).
- **R50. Planetary Assault and Craftworld patrols placed by the attacker: the spot.** Built: the
  attacker chooses one spot per patrol group (its middle); the group's members keep the automatic
  column's 12cm spacing around it. A legal spot keeps every member at least 30cm from each table
  edge (booklet) and out of every phenomenon's area (a round phenomenon's radius, a rectangle's
  footprint: judgement, the booklet says "not within an area of celestial phenomena"); spots are 20cm
  apart (judgement). Six spread-out spots are offered; Auto keeps the automatic column.
- **R51. A patrol's facing (Planetary Assault and Craftworld Assault).** The booklet: a patrol faces "a
  direction of the defender's choice (regardless of who placed them)". Built: the defender picks one of
  eight facings (0, 45 ... 315 degrees, 0 = +x) for each patrol group at set-up; Auto keeps the usual
  facing (towards the enemy). The facing is applied when the group is placed, so the window's rotation
  control has no effect on a patrol (a limitation of the minimal window).
- **R52. The Bait's reinforcements after turn 1.** The booklet: "they may be deployed up to 30cm along
  one of the long table edges for each turn after the first (as measured from their short table edge)".
  Built: from the second game turn, a player may bring a reinforcing group on at a long edge, 0, half or
  the full reach from the short edge (reach = 30cm for each turn after the first, the table's length at
  most); the short edge stays the usual entry. Turn 1 is unchanged. Reading: "as measured from their short
  table edge" is the distance along the long edge from that short edge. Parol's Bait's text only copies
  The Bait's set-up, so it keeps the short edge (not changed here).

