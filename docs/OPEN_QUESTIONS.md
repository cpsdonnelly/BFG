# Open questions for the owner (2026-12-03)

Everything Claude is waiting on: the open decisions first, then the readings Claude made
where the booklet is silent or ambiguous and that the owner hasn't confirmed yet. Each
reading is already built as described; a "no" means a change. Details and code pointers are
in docs/RULINGS.md (section named in brackets). Answer by number, e.g. "B3: no, the
template is placed once at the end of the line".

## A. Open decisions

1. **Value horizon by difficulty** (CLAUDE.md question 2). Every AI level values a hit over
   the turns left (at most 6), while the search depth is 0 / 0 / 2 / 3 / 5 / 10 turns.
   Should the horizon shrink at low levels? A shorter one weakens them (spreads fire, fewer
   braces, later disengaging). Claude's recommendation: keep it the same. You said "it
   depends, circle back later".
2. **Dark Eldar Webway Portal reserve's VP** (CLAUDE.md question 4, pinned). Bought at 50%
   with its options; it currently scores the half cost paid. Half or full cost?
3. **Ork Space Hulk's "Default Leadership 6"** (Space Hulks): read as a fixed Ld 6, never
   rolled (a Freebooter Kaptin still adds +1). Right, or is 6 only a default when no Ld is
   rolled?
4. **Mechanicus firing on their own hulks** (Necron readings / own hulks): the Sacred
   Technology rule is applied to every Mechanicus ship, including Mechanicus reserves in
   another faction's fleet (the paragraph's first sentence is about reserves). Right?

## B. Readings from the latest work (Nicassar, Activated Blackstone Fortress)

Activated Blackstone Fortress and its Super Mega-Death Shot ("Activated Blackstone
Fortress"):

1. **Direction chosen when the charge begins**, so the template lies on the table for the
   two charging turns (needed for "escorts touching the template are destroyed" and for
   capital ships to disrupt it).
2. **The template is swept along the whole 90cm line** ("Trace a straight 90cm line ... with
   the nova cannon template"): every ship whose stem is within the template's radius of the
   line takes 8 lance shots; within the centre hole's radius of the line, destroyed outright.
   (Alternative: the template placed once, at the end of the line.)
3. **Disruption's "each Fortress takes D6 hits"** is hits, so its 6 shields absorb them first
   (usually little or no damage). (Alternative: D6 damage straight to the hull.)
4. **Timing**: begun at the start of its own turn, counting that turn; charges that turn and
   the next; fires at the start of the third turn's shooting phase and fires nothing else that
   turn.
5. **Brace**: warp cannon hits and the shot's 8 lance shots can be saved by a Brace already
   on (Brace is an order, not a "special defence"; only the disruption hits say
   "unbraceable"). The fortress itself can never Brace (no special orders).
6. **Escorts and ordnance during the charge** are checked when the charge starts, after every
   ship's move and at the start of every phase, not along an ordnance marker's path as it
   moves (torpedoes crossing the line between checks survive).
7. **Who may disrupt**: any capital ship (either side) that ends a move touching the
   template, by its controller's choice. Defences and the fortress itself can't.
8. **Crippled mid-charge**: "if not crippled" is checked only when the charge begins; a
   fortress crippled while charging still fires.
9. **Movement**: "up to 10cm in any direction" is a free turn of any angle before it moves,
   then straight. Blast markers and crippling slow it like any ship (the rule doesn't exempt
   it); Engine Room Damaged doesn't stop it choosing a direction (choosing it isn't a turn).
10. **"Automatically passes any other Leadership test"** covers target priority, asteroid
    navigation and disengaging.
11. Not built: several fortresses combining the shot, its Exterminatus use.

Nicassar ("Nicassar Caravan, Rig, Natural Spacefarers"):

12. Caravan: choosing its direction isn't a turn, so Lock On doesn't stop it.
13. Caravan in a planet's gravity well (high or low orbit) may stay put, as a Rok (0-10cm).
14. Caravan may move off the table and disengage like any ship.
15. Rig: a stationary defence with the normal defence damage rules (4 hits: the critical
    table and Catastrophic Damage at 0, not Distributed Systems); its gravitic hooks matter
    only in fleet building.

## C. Earlier readings not yet confirmed

Roks, Warspheres, Space Hulks:

1. A Rok's / Warsphere's All Ahead Full drift stops at the table edge; the four blast
   markers it breaks into sit on its base edge, one each diagonal.
2. The Chaos Hulk's "FP12 per face" batteries are its four listed mounts, each at full value.
3. A hulk's plasma drive asteroid field and warp drive rift are centred where it was, the
   rift lying along its heading.
4. Ships in a stationary orbit round a space hulk turn with it when it turns.
5. The Ork Hulk's Extra Turrets kustom makes its turrets hit on 4+ instead of the usual +2
   turrets (the effect replaced, not added).

Dark Eldar and Tyranids:

6. A shadowfield save per nova cannon hit (not one per shot).
7. The Armageddon Gun's hits are saved like nova cannon hits; the Necron star pulse
   generator stays unsaved (an area effect).
8. A saved ram misses (neither ship takes damage); a saved boarding action isn't fought and
   nothing is grappled; a grapple carried over from an earlier turn gets no new save.
9. Swarm placement: 4cm apart at the front of the deployment zone.
10. Polarization Field Offline (Tormentor crit) makes it drift every turn.
11. Tormentor docking tests at the start of the turn.
12. An Archon on the Tormentor gives +2 on its Ld 8.
13. Odd Webway Portal half-costs round up.

Eldar:

14. The sun aspect: within 45 degrees of straight towards the sunward edge is "into the
    sun", within 45 of the opposite "away", else abeam; exactly 45 counts as abeam.
15. Crippled Eldar lose 5cm on every one of their three speeds.
16. Pulsar lances: each die that hits gives up to two follow-up attacks, at most three hits
    a die.
17. Stealthy ordnance: the to-hit floor is 6+.
18. Blast markers don't yet slow Eldar MMS moves (a gap as much as a reading).
19. Ghostships failing an order: a failed Brace counts; a failure re-rolled into a pass
    doesn't; one failed in the enemy's turn holds it in its own next turn; in alternate
    activation, the next round; a squadron's failure holds every Ghostship in it.
20. Seer Council Foresight: the critical re-roll is for that one attack only; a ship barred
    from special orders can't use it; Fragile's 5+ counts as scoring a critical. The AI
    keeps no reserve for a bigger later attack (judgement).
21. Dying Race: "the nearest celestial phenomena or table edge (player's choice)" is played
    as the nearest table edge; a squadron's order isn't checked for a disabled member.
22. Eldar and Dark Eldar fighters: two markers that both pass their saves still remove each
    other (s.23); the save doesn't work against turrets.

Necrons:

23. A capital ship still conserving power that rolls a hulk result is removed and scores as
    destroyed (no hulk to capture).
24. Reinforcements "after the first turn" means after the first game turn (both players'
    first turns; AA the first round); escorts never awaken.
25. Lightning arcs: "in any proportions" includes all of it at one arc's closest target; a
    lightning arc fires whole in a squadron volley; a Tesla Pylons arc never joins one.
26. Tesla Pylons: printed firepower +50% rounding down, split equally between its arcs
    rounding down; an arc with no target loses its share.
27. A failed target priority test against one's own Necron hulk sends the shot to the
    closest enemy.

Scenarios (from the scenario build-out; docs/HANDOFF.md):

28. Domination: hulks don't hold markers; in AA both players score at the end of each round;
    the diagrams stay edge-relative on other table sizes.
29. Ambush: "no special orders / disengaging in the defender's first turn" also covers the
    attacker's turn before it (Brace included).
30. Rescue: a flagship without a marked commander is the defender's dearest capital ship; it
    can't take a Leadership-test disengage; the defender's short edge is the left one.
31. Defences can't disengage; Orbit Lost does nothing without a planet.
32. Line Breaker: the defender's edge is the bottom one; a capital ship off it after every
    platform is gone wins at once.
33. Surprise Attack: its D3 turns are game turns; full-alert units are the dearest; standby
    is within 15cm of the planet's edge, heading tangential within 10 degrees.
34. A crippled ship counts its whole points for Extended Duty / No Quarter; a draw doesn't
    win the main mission; Navigational Hazards are placed at random away from the deployment
    edges.
35. Cruiser Clash: player 1 rolls for the zones; deployment is sequential, not alternating.
    Chance Encounter with neither side's condition met is a draw; its flagship faces
    straight down the table.
36. The Raiders: the attacker deploys at an edge (no off-table entry yet); its D6 turns of
    reduced alert are game turns. Blockade Run's breakthrough bonus is per ship.
37. Unarrived reinforcements score nothing; The Bait's pursued unit and the reinforcements
    are picked automatically (dearest unit within 250pts; cheapest up to a quarter); the
    sunward edge is the left one.
38. Alien Intervention: the alien allies are the defender's ships of a second faction and
    arrive from the top edge.
39. Fleet Engagement: set-up A's defender zone is the 60cm centre box only; set-up B gives
    the chooser the bottom zone; formation bonuses go to neither side on a tie.
40. An escort squadron's off-table / forced disengage tests are blocked by Siren's Summon
    too.

Older rules readings (docs/HANDOFF.md, "Readings to confirm"):

41. Resilient squadrons don't stop or split off a wave; CAP fighters intercept a wave's
    squadrons in order after its turret roll.
42. Melta / vortex torpedo launcher location taken from the torpedo weapon's arc.
43. Sensors and Comms Uplink "+1 Ld at all times (max 10)" apply after the starting roll and
    after a commander's own Ld, and stack with a secondary commander's +1.
44. Bakka "Mechanicus cruisers" for battlecruiser places are the four Mechanicus cruisers,
    not the light cruisers.
45. Fleet Defence Turrets: a crippled ship still gives its +1, hulks don't; distance is base
    edge to base edge.
46. Master of the Fleet with only plain Battle Barges: any battle barge counts as the
    Chapter flagship.
47. Emergency Energy Reserves: the 25% loss rounds down; "Speed cannot drop below 15cm"
    applies while crippled and after a Thrusters crit.
48. Troop rating: doubling / halving applies to hits remaining, turrets added after;
    halving rounds up.
49. Navy refits with no "one of" wording may all be taken together; the grand cruisers'
    "may buy one of" is one only.

## D. For the booklet (Ciarán), pending wording

1. Gas / dust clouds and ordnance (update 55's ruling isn't in the booklet text yet).
2. Bridge Smashed: Appendix 5 doesn't cross-reference the commander re-roll rule.

## E. Known issue, not yet looked into

- A seeded Planetary Assault (seed 3, owner_orks_980 attacking) deploys a Basha Lite Kroozer
  0.5cm from an Onslaught (pre-existing).
