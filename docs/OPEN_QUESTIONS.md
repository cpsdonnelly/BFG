# Open questions for the owner

The 2026-12-03 list was reviewed the same day; the verdicts are recorded in docs/RULINGS.md
("Owner review of the open questions"). The numbers below keep that list's numbering.
What is left is for Ciarán to decide: below, the questions that block work; the built
readings awaiting confirmation are in docs/UNCONFIRMED_READINGS.md.

## Still open (questions that block work)

Built readings waiting for confirmation are listed separately, numbered R1...:
`docs/UNCONFIRMED_READINGS.md`.

- **Q1 (A1). Value horizon by difficulty.** Every AI level values a hit over the turns left (at
  most 6) while the search depth is 0 / 0 / 2 / 3 / 5 / 10 turns. Shrink it at low levels?
  Claude's recommendation: keep it the same. (Ciarán: "circle back later".)
- **Q2. Ground facilities (blocks To do 5).** The Necron Pylon "follows all the rules for ground
  facilities found in the main rulebook" and the Tomb Complex "counts as a ground facility in
  all respects"; the support assets' Air Base, Defence Laser Silo and Missile Silo are ground
  facilities too. The booklet doesn't contain those rules (where they stand, low orbit table
  only or the main table, what they may target, how they are attacked and destroyed,
  deployment), so none of these units is playable. Can the rules be added to the booklet, or
  given here?
- **Q3. Malleus daemonhosts' cost.** "Any capital ship may embark daemonhosts (+D3 crew damage
  but -2 Ld)": the booklet gives no points cost. Not offered until one is given.
- **Q4. Star forts boarding ships.** Ramilies / Fortress-Monastery: "In its own end phase, the
  fort may instead board any enemy ship in base contact, choosing how many quadrants take part;
  quadrants not participating may still fire normally." What is the station's troop rating
  when it boards (the booklet gives one only for a space hulk boarding it: all four quadrants'
  hits plus the boarded quadrant's turrets): the taking-part quadrants' hits plus turrets? And
  what does "instead" replace: the taking-part quadrants' shooting that turn (they must not
  have fired), or something else? Not built until answered.
- **Q5. A Ramilies replacing a planet.** Its profile: "may replace a planet (30cm range)".
  Nothing else in the booklet: which scenarios, what "30cm range" means (its gravity well?),
  and how it counts as the planet. Not built until answered.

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
