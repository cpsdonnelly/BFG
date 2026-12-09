# Open questions for the owner

The 2026-12-03 list was reviewed the same day; the verdicts are recorded in docs/RULINGS.md
("Owner review of the open questions"). The numbers below keep that list's numbering.
What is left is for Ciarán to decide; each item is built as described until then.

## Still open

- **A1. Value horizon by difficulty.** Every AI level values a hit over the turns left (at
  most 6) while the search depth is 0 / 0 / 2 / 3 / 5 / 10 turns. Shrink it at low levels?
  Claude's recommendation: keep it the same. (Ciarán: "circle back later".)
- **A2. Webway Portal reserve's VP.** Built: the half cost paid. Reviewer recommends half
  (s.38 scores the points value, and the reserve was bought at 50%).
- **B1 (placement). The charging template for a single Blackstone.** The rulebook places a
  combined shot's template over the fortresses' bases, clear of their stems; for one fortress
  it doesn't say. Built: centred on its base edge straight ahead (it overlaps the base and is
  clear of the stem). Escorts and ordnance touching it are destroyed; capital ships touching it
  may disrupt.
- **B8. A Blackstone crippled while charging.** Built (literal): "if not crippled" is checked
  only when the charge begins, so it still fires. Alternative: crippling stops the charge.
- **B13. A Nicassar Caravan in a gravity well.** Built: it may stay put (high orbit's general
  "ships do not need to move"). The Caravan's own rule says it "must move exactly 10cm ...
  during each of their movement phases"; the reviewer leans to it always moving.
- **B14. Can a Nicassar Caravan disengage?** Built: yes, like any ship. It is "classed as
  defences for the purposes of shooting, ramming, etc.", and defences can't disengage
  (reading C31, confirmed); open whether "etc." covers disengaging.
- **C26. Tesla Pylons rounding.** Built: the lightning arc's firepower +50% rounding down,
  then split equally between its arcs rounding down. The text gives the rounding only for
  the split; how should the +50% round (down, up, or not at all before the split)?
- **New reading (deployment fix): squadrons and per-ship picks.** Planetary Assault's alert
  units, Macharia's End's vanguard and Destroy the Docks' two forces are picked ship by ship
  before the AI forms its capital squadrons, which could put a squadron in two places at once.
  Built: a squadron counts as on alert / in the vanguard when any of its ships is, and goes
  with its first ship's force.
- **C29. Ambush.** Built: "no special orders / disengaging during the defender's first turn"
  also covers the attacker's turn before it (Brace included). The text says only "during the
  defender's first turn".

- **Ground facilities (new, blocks To do 5).** The Necron Pylon "follows all the rules for
  ground facilities found in the main rulebook" and the Tomb Complex "counts as a ground
  facility in all respects"; the support assets' Air Base, Defence Laser Silo and Missile Silo
  are ground facilities too. The booklet doesn't contain those rules (where they stand, low
  orbit table only or the main table, what they may target, how they are attacked and
  destroyed, deployment), so none of these units is playable. Can the rules be added to the
  booklet, or given here?
- **The Berzerker Tide's extra attack craft (new reading, 2026-12-08).** "May launch up to
  D3 extra attack-craft markers (then cannot launch next turn)". Built: right after the
  phase's launches, by a Mark-of-Khorne ship that launched attack craft in it, with an enemy
  ship or enemy ordnance within 20cm (base edges); D3 markers of the type it launched first;
  they don't count against the fleet's launch limit (otherwise a carrier that just launched
  every bay could rarely use it); its bays then can't reload in its next turn. Confirm: the
  launch limit, the craft type, and "cannot launch next turn" as a blocked reload.
- **Abaddon's "You Have Failed Me" (new reading, 2026-12-08).** Built: his wrath at the start
  of his next shooting phase, each gunnery and lance weapon that can bear on the offender
  firing half its firepower (rounded up) at it, chosen automatically, the rest free for the
  phase. Confirm: "at least half its gunnery and lance firepower" as half of what can bear
  (not half the ship's total, which a single broadside may not reach); the reach judged in that
  phase; the 1 damage to his own ship rolling criticals like a hit; +1 Ld per surviving ship.
- **Radical Inquisitors (new, 2026-12-08).** The booklet gives no points cost for the Ordo
  Malleus daemonhosts ("any capital ship may embark daemonhosts (+D3 crew damage but -2 Ld)")
  nor for designating a Hereticus Purgator vessel. Built: the Purgator free; daemonhosts not
  offered until a cost is given. Also confirm: the Purgator counts as an Exterminator on top
  of the scenario's nominations, and the -2 Ld applies from the start of the battle.
- **Star forts boarding ships (new, 2026-12-09).** Ramilies / Fortress-Monastery: "In its own
  end phase, the fort may instead board any enemy ship in base contact, choosing how many
  quadrants take part; quadrants not participating may still fire normally." What is the
  station's troop rating when it boards (the booklet gives one only for a space hulk boarding
  it: all four quadrants' hits plus the boarded quadrant's turrets): the taking-part quadrants'
  hits plus turrets? And what does "instead" replace: the taking-part quadrants' shooting that
  turn (they must not have fired), or something else? Not built until answered.
- **A Ramilies replacing a planet (new, 2026-12-09).** Its profile: "may replace a planet (30cm
  range)". There is nothing else on it in the booklet: which scenarios, what "30cm range" means
  (its gravity well?), and how it counts as the planet. Not built until answered.
- **Planet Killer recharge (new reading).** Every roll made for the Reload Ordnance check
  counts for the double / double-6 malfunction, a re-rolled check too, passed or failed.

## Changes from the review (status)

| Item | Change | Status |
|---|---|---|
| B1 | Blackstone: direction chosen when it fires; the charging template on the fortress | built 2026-12-03 |
| B6 | Ordnance meets the charging template anywhere along its move | built 2026-12-03 |
| C18 | Eldar MMS moves lose 5cm in contact with blast markers | already built (sign-off 58; `test_eldar_slowed_by_blast_markers`); the list repeated an old note |
| C21 | Dying Race: the player chooses the nearest celestial phenomenon or table edge | built 2026-12-03 (chosen once, when the ship is disabled) |
| C30 | Rescue: the defender chooses the short edge (AI: left) | built 2026-12-03 (`scenarios.choose_edge`, `defender_edge`) |
| C32 | Line Breaker: the defender chooses the long edge | built 2026-12-03 (`scenarios.choose_edge`, `defender_edge`) |
| C35 | Cruiser Clash: alternating deployment | built 2026-12-03 (`scenarios.deployment_order`; a tied roll is rolled again) |
| C36 | The Raiders: off-table entry | known gap (To do 7) |
| C38 | Alien Intervention: the controlling player chooses the allies' long edge (AI: top) | built 2026-12-03 (`scenarios.choose_edge`, `defender_edge`) |
| E | Deployment keeps bases apart (a Basha placed 0.5cm from an Onslaught) | built 2026-12-03: bases may touch, never overlap; the AI's and Auto-Place's fallbacks search for a legal spot; every booklet scenario deploys cleanly (3 seeds, both sides) |

## For the booklet (Ciarán)

- A2 / A3 in booklet_issues_review.md: gas clouds and ordnance; the Bridge Smashed
  cross-reference.
- The Minefield entry's "(not in a planet's gravity well)" should go back to the source
  wording ("rather than in the gravity well of a planet"); minefields may be placed in a
  gravity well (Ciarán's ruling; the engine already allows it).
