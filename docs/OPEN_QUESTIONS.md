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
- **Q6. Placing secondary commanders at deployment (To do 29).** s.5: commanders are assigned
  "during deployment" after the Ld roll, and secondary commanders "are treated exactly like
  regular fleet commanders". The fleet commander can already move to another capital ship then.
  For a secondary commander (Strategic Commander, Aspiring Champion, Magos Explorator,
  Bond-Captain), please confirm: (a) may he move at deployment too, or stays on the ship he was
  bought for? (b) If he moves: to any capital ship without a commander, or also onto an escort
  (and so its squadron)? (c) His +1 Ld (max 9) is added to the ship's or squadron's rolled Ld:
  on a move, the ship he leaves drops back to its roll and the ship he joins gets +1 (max 9),
  with a Renegade's -1 and a Freebooter Kaptin's +1 kept as they are?

- **Q7. The Wolf-Pack's Warrant of Trade on a pirate captain's ship (To do 24).** The booklet
  says the first Pirate Captain "requires a Warrant of Trade origin, treated as the pirates'
  origin story" (05_rogue-traders.md, Wolf-Pack). The Warrant is an option "on the fleet
  commander's ship" and the fleet's Fortune rating comes from it. In a Wolf-Pack the Pirate
  Captain can sit on a Space Marine Strike Cruiser entry, and the catalog offers the Warrant
  only to ships whose own faction is Rogue Traders, so no build (AI or human) can take it
  there: `rt_wolf_pack` at 1500pts, seed 2, stays invalid. Please confirm: (a) the Warrant may be
  bought on whatever ship carries the first Pirate Captain, whatever its faction? (b) If so, is
  it the same origin list, and is its Fortune rating the same? Until answered the builder
  leaves that case invalid rather than guess.

- **Q8. Who chooses The Bait's pursued unit (To do 7).** The booklet's Bait set-up says only
  that "the pursued vessel is placed in the centre of the table first, facing one of the short
  table edges", and that the pursuers are more than 60cm away. It doesn't say which player
  picks the pursued ship or squadron. The code keeps any pick already stored and otherwise uses
  the defender's dearest unit within 250pts (judgement). Please confirm: (a) the defender
  picks it? (b) the attacker picks it, or (c) the current automatic pick stays? Until answered
  there is no human choice for it.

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
