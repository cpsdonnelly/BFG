# Ruling confusions: where the records disagree, and what is still open

Written 2026-12-17 after the owner's answers of 3 Dec and Ciarán's rulings of 17 Dec arrived.
Purpose: one place that lists every confusion found so far about **rulings** (who decided what,
where it is written, and whether the engine follows it), so nobody repeats them. Nothing here is
a new ruling. Where something needs the owner, it says so.

Sources checked: docs/RULINGS.md, docs/OPEN_QUESTIONS.md, docs/UNCONFIRMED_READINGS.md,
docs/OWNER_SIGNOFF.md, bfgxr/notes/OWNER_SIGNOFF_answers.md, docs/BOOKLET_ISSUES.txt,
bfgxr/CHANGES.md, bfgxr/CLAUDE.md, CLAUDE.md, and the code where a note says what is built.

---

## 1. Seven numbering schemes, and the same labels mean different things

Several lists use the same labels for unrelated items. "C1" alone is ambiguous.

| Scheme | Where | Labels | Example |
|---|---|---|---|
| Open questions (block work) | docs/OPEN_QUESTIONS.md | Q1-Q13 | Q8 The Bait's pursued unit |
| Unconfirmed readings (built) | docs/UNCONFIRMED_READINGS.md | R1-R52 | R51 a patrol's facing |
| The 3 Dec review | the owner's "Answers to CC's open questions (3 Dec)" | A1-A4, B1-B15, C1-C49, D, E | C1 = a Rok's drift off the table |
| Booklet issues | docs/BOOKLET_ISSUES.txt | A1-A3, B1-B3, C1-C7 | C1 = the Mimic Engine's 30cm |
| Owner sign-off | docs/OWNER_SIGNOFF.md | 1-70 | 26 = Domination hulks |
| Booklet change log | bfgxr/CHANGES.md | update numbers (1-63) | update 58 = light cruisers count as cruisers |
| CLAUDE.md | CLAUDE.md "Open questions for the owner" | 1, 2 | 2 = the Webway Portal reserve's VP |

Collisions that have already caused (or nearly caused) mistakes:
- **C1**: in BOOKLET_ISSUES it is the Mimic Engine (RULINGS.md "Mimic Engine (C1, owner ruling
  2026-12-02)"); in the 3 Dec review it is a Rok's All Ahead Full drift.
- **C3 / C4 / C5 / C6**: in BOOKLET_ISSUES they are scenario fleet readings (defence points,
  "a scenario with a planet", Tau stations, the Planetary Assault transport); in the 3 Dec review
  C3-C6 are unrelated rules (a placement centred on a hulk, a stationary orbit round a hulk, Extra
  Turrets hitting on 4+, a shadowfield save per hit).
- **A2 / A3**: in BOOKLET_ISSUES they are booklet wording (gas clouds and ordnance, the Bridge
  Smashed cross-reference); in the 3 Dec review A2 is the Webway Portal reserve's VP and A3 the
  Ork Hulk's Ld 6.
- **B1 / B3**: in BOOKLET_ISSUES, rounding in two convoy scenarios and unparseable profiles; in the
  review, Blackstone Fortress readings.
- **Sign-off 26-43 vs review C26-C43**: unrelated (sign-off 26-43 are scenario readings; review C26 is
  Tesla Pylons).

Suggestion for the owner: prefix the scheme when citing ("review C1", "booklet-issues C1",
"sign-off 26"). The 17 Dec section of RULINGS.md uses the review's numbering throughout.

## 2. The 3 Dec record in RULINGS.md was wrong

docs/RULINGS.md "Owner review of the open questions (2026-12-03)" listed C1, C20, C24, C26, C41 and
C44-C47 as **"confirmed as built"**. The review itself marked them **Change**. Checked against the code
on 17 Dec:

| Item | Review verdict | What the code did on 17 Dec | Now |
|---|---|---|---|
| C1 (Rok drift) | Change, first half: drifting off the table disengages (s.37) | drift stopped at the table edge | built 17 Dec |
| C20 (Foresight) | Change (part): the ship stays braced; scope of the crit re-roll to the owner | already right | ruled 17 Dec, matches |
| C24 (Necron escorts) | Change, second half: escorts never conserve power | already right | no change |
| C26 (Tesla Pylons) | Change: the +50% rounds up | rounded down | built 17 Dec (see 3) |
| C41 (resilient squadrons) | Change, first half: a squadron that saves must stop; split, or the wave can't move | not built | **open**: docs/TODO.md 9 |
| C44 (Bakka light cruisers) | Change: they count as Mechanicus cruisers | already right | no change |
| C45 (Fleet Defence Turrets) | Change, both parts: crippled ships give nothing; measured stem to stem | crippled part right; measured base to base | built 17 Dec |
| C47 (Emergency Energy Reserves) | first part OK, second to the owner | floor only while crippled | ruled and built 17 Dec |

The 17 Dec section of RULINGS.md carries a correction. Lesson: record a review's verdicts item by
item, never as a range ("C41-C49").

## 3. A reviewer's "Change" is not an owner's ruling

The 3 Dec document has two kinds of answer:
- **verdicts** (OK / OK (judgement) / Change / Owner): a reviewer checking the readings against the
  booklet export and the sources;
- **"Ciarán's rulings (17 Dec)"**: decisions.

Some Change verdicts quote the rules directly. Others argue from convention. Both were built on 17 Dec,
but they are not equally firm:

| Item | Basis given | Firmness |
|---|---|---|
| C1 | quotes s.37 ("any vessel that moves off of the table edge ... counts as being disengaged") | firm |
| C45 stem to stem | quotes the core rule on measuring "ship-to-ship effects" from the stem | firm |
| C41 first half | quotes s.23 | firm (not built yet) |
| C26 rounds up | "the text gives no rounding ... XR rounds weapon values up elsewhere" | **an inference**: worth the owner confirming |
| C18, C21, C30, C32, C33, C35, C38 | quote the scenario or MMS text | firm (built 3 Dec) |

If the owner disagrees with an inference-based verdict, it is a small change to undo: C26's rounding
is one line in `necrons.tesla_plan`.

## 4. Two direct conflicts between an owner ruling and the booklet change log (resolved)

**Resolved 2026-12-17: the owner keeps the 2 Dec rulings for both** (docs/RULINGS.md). The engine
already followed them, so nothing changed in the code. What is left is booklet-side: the change log's
recommendations no longer match the rulings, so the booklet wording should follow the rulings
(docs/OPEN_QUESTIONS.md, "For the booklet").

Both are about scenario fleets. The engine follows the owner ruling of 2026-12-02. The booklet's
change log (bfgxr/CHANGES.md, "Still open (owner deciding)") later recommends otherwise.

**4a. Booklet-issues C3: when the extra D6x10 defence points are rolled.**
- Owner ruling (2026-12-02, docs/RULINGS.md and the BOOKLET_ISSUES header): rolled and bought **at
  deployment**. The engine does this (`src/defence_purchase.py`).
- Change log: "recommended reading is that the defender rolls the D6x10 **before choosing fleets**.
  Don't assume the maximum."
- The two differ in when the defender knows the roll. **Owner, 17 Dec: the 2 Dec ruling stands.**

**4b. Booklet-issues C4: "any scenario with a planet".**
- Owner ruling (2026-12-02): the scenarios that **always** place a planet. The engine does this
  (`src/scenario_fleets.py`).
- Change log: "the source says 'any scenario with a planet **present**'; the booklet will restore
  'present'". "Present" could include a planet that the random battlezone places.
- **Owner, 17 Dec: the 2 Dec ruling stands; "present" doesn't widen it.**

## 5. A conflict that is settled, but an old note still says otherwise

**Booklet-issues C5: which "orbital stations" Tau may not use.**
- docs/BOOKLET_ISSUES.txt still says: "[Reading: the Space Station and Orbital Dock are barred;
  platforms are allowed.]"
- bfgxr/CHANGES.md (later): Rulebook p.75's "Orbital Stations" heading covers all five, so "treat the
  platforms as barred to Tau".
- The engine bars all five (`src/scenario_fleets.py`, `TAU_BARRED`). Only the old note is stale.

## 6. Stale or misleading notes found this month

- **CLAUDE.md "Open questions" 2, the Webway Portal reserve's VP**: answered 17 Dec (review A2: the half
  cost paid). Still listed as open in CLAUDE.md until this session's doc update.
- **UNCONFIRMED_READINGS R38** said a human attacker had "no dialog yet" for Planetary Assault patrols.
  Built 11 Dec (R50, R51). Updated 17 Dec.
- **"The hot-seat hidden mode waits for online play"** (docs/TODO.md 7, src/decoy.py): a label, not a
  recorded ruling. Nothing records why. A hot-seat pass-the-screen step would be possible. The
  Escalating divisions (built 11 Dec) are meant to be secret, but the hot-seat prompt shows them to
  whoever is at the keyboard. Needs the owner.
- **The Bait's pursued unit**: OWNER_SIGNOFF 40 records the automatic pick (the defender's dearest
  unit within 250pts); the 3 Dec review C37 says "a human should choose" it, but not **which** player.
  The booklet doesn't say either. Kept as Q8.

## 7. Where rulings are written (and why they drift)

The same ruling can appear in up to five places:

| File | What it holds | Who writes it |
|---|---|---|
| bfgxr/CLAUDE.md "Standing rulings" | Ciarán's rulings that override the booklet text | the booklet project |
| CLAUDE.md "Standing owner instructions" | a short form of the most-used rulings | this project |
| docs/RULINGS.md | every owner ruling and the notes per rules area | this project |
| docs/UNCONFIRMED_READINGS.md | readings built and in play, awaiting confirmation | this project |
| docs/OWNER_SIGNOFF.md (+ bfgxr/notes/OWNER_SIGNOFF_answers.md) | ~70 earlier readings with tick boxes, some answered | both |

Rules for keeping them in step (as the files already say, restated):
1. A confirmed or changed reading leaves UNCONFIRMED_READINGS for RULINGS.md (done 17 Dec for R1, R3,
   R4, R5, R7, R8, R10).
2. Record each verdict by item, with its basis (quote or inference).
3. When the booklet's change log answers something, check RULINGS.md for an earlier owner ruling on
   the same point (section 4 shows what happens otherwise).

## 8. Still with the owner (rulings, not booklet wording)

| Item | Question | Engine today |
|---|---|---|
| Q1 (review A1) | Should the AI's value horizon shrink with difficulty? | same at every level |
| C26 | Confirm the +50% rounds up (an inference, see 3) | rounds up |
| Hot-seat hidden information | Pass-the-screen step, or wait for online play? | not hidden |
| Q2-Q6 | Ground facilities, daemonhost cost, star forts boarding, Ramilies as a planet, secondary commanders at deployment | not built / as noted |
| Q7 | The Wolf-Pack Warrant on a pirate captain's non-Rogue-Trader ship | the build is invalid |
| Q8 | Who picks The Bait's pursued unit | the defender's dearest unit within 250pts |
| Q9-Q13 | The five Warp Rift shortlist scenarios (zine text, not the booklet) | not built |
| Sign-off 2, 10, 16, 54, 55, 63-66 | still with Ciarán (OWNER_SIGNOFF status) | as each item says |
| Sign-off 15, 26-43, 45-48, 51, 53, 67-70 | not yet checked on the booklet side | as each item says |
| R2, R6, R9, R11-R52 | built readings awaiting confirmation | as each says |

Booklet wording, not rulings (with Ciarán): booklet-issues A2 (ordnance in gas and dust clouds),
A3 (Bridge Smashed cross-reference), the Minefield entry's "(not in a planet's gravity well)", and
A1 (the three transports printed "Free").

## 9. Process notes from this month

- The S-WR1 claim commit (`f0327bf`) was pushed straight to `main` (2026-12-11), against CLAIMS rule 4.
  It is harmless. Whether to revert it is the owner's call.
- The 17 Dec rulings changed one golden game: `scenario_ambush` (the defender may now Brace in the
  attacker's first turn, a new recorded decision). It is being re-recorded with `tools/golden.py
  generate --only scenario_ambush`. The other 52 replay exactly.
