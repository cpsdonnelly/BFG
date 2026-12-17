# Map redraw, batch R1 (2026-12-11): shortlisted scenarios

Batch R1 redraws the maps of the shortlisted scenarios from Copilot's S-DG crops (`extracted/<bundle>/diagrams/`). Each redraw is `extracted/redrawn/R1/<id>.png`, 2240 x 1580 in the booklet's black-and-white style (`reference/booklet_rules/media/scenarios_*.png`). A source-against-redraw sheet for each is in `extracted/redrawn/R1/compare/<id>.png`: look at those to check orientation and numbers. The drawing code is `tools/redraw/` (`draw.py` is the helper; `r1_a.py` and `r1_b.py` hold the drawings).

Nothing here goes into a supplement until you approve it. A redraw is my own work, so each item says what I drew that the source does not print.

Style choices that apply to every redraw: red and grey strips become solid black and open white; the source's cm callouts are drawn as dashed double arrows with the number cut into the line, as the booklet does; "CM" becomes "cm"; all source orientations are kept (checked on the sheets); source art, nebula backgrounds and colours are dropped.

## Where I read a size or position from the picture, not from the text

**M1. The Trap (Warp Rift 42, PDF p.38): table size.** What: the picture is a line through the Station with "90cm" each side and no table edges. I drew a 180 x 120 table (the text's "6x4 feet / 180x120cm") with the line along the length through the centre. Why: the source picture prints no table and does not say where the Station sits across the width. Proposed: keep. Decision:

**M2. Commerce Raiders (Warp Rift 38, PDF p.31): proportions and the 15cm.** What: the table is drawn at the picture's proportions (about 1.8 to 1); the picture prints no table size. The "15 cm" is printed beside the Convoy Leaders box with no arrow; I drew it as the box's height, because the two "30 cm" labels above the boxes already give their length. The Escape Corridor's length is not printed; I kept the picture's proportion. Its two "30 cm" gaps are drawn as arrows from the strips to the corridor. The red and grey strips are black and white. Why: the source does not say which dimension the 15cm measures. Proposed: keep the box-height reading. Decision:

**M3. Cadian Line (BFG Magazine 5, PDF p.17): proportions and text direction.** What: the table is drawn at the picture's proportions (about 2 to 1), with the Patrol Route lines where the picture puts them (about 29%, 47% and 65% across). The two "30cm" arrows and the Fortress Zone arrow are as printed; the Fortress Zone has no number in the source. The rotated labels read bottom to top, as the booklet's do; the source's read top to bottom. Why: no table size or Route 1 width is printed. Proposed: keep. Decision:

**M4. Kill the Hive (Warp Rift 41, PDF p.17): zone lines.** What: the source prints "30cm" and "15cm" at the top of the left and right edges and draws no depth line. I drew a dashed line at 30cm from the left edge (Tyranid entry) and 15cm from the right edge (Solblade edge), with arrows, from the text ("set up 30cm onto the table ... 15cm onto the table from the opposite table edge"). The table is drawn 180 x 107 at the picture's proportions; no size is printed. Why: I added the lines and arrows. Proposed: keep. Decision:

**M5. Tearing the Flanks (Book of Nemesis, PDF p.55): sector widths.** What: the picture is 3:2 and its 30 + 60 + 30 cm callouts add to 120, so I drew 180 x 120. The A, B, C dividers are where the picture puts them (about 30% and 68% across), which are not thirds. The strips' inner edges are drawn as solid lines across the table; in the source they are a change of shade. The caption is printed "parrallel" and is corrected to "parallel". Why: no sector widths are printed, and "roughly thirds" is not what is drawn. Proposed: keep as drawn and ask the owner for the intended sector widths when the scenario is picked. Decision:

**M6. The Shattered Gate (Warp Rift 47, PDF p.28): the 5cm gate.** What: the picture is 3:2 and the two dashed lines fall at 30cm and 90cm, so I drew 180 x 120. The dashed circle is 15cm in radius ("15cm Zone"). The hatched Webway Gate disc is not dimensioned; I drew it 5cm in radius, as the picture shows (about a third of the dashed circle's radius). The "Webway Gate" label is moved below the circle; the source prints it over the disc. Why: the gate's size is my measurement. Proposed: keep. Decision:

**M7. The Eisner Incident (Warp Rift 43, PDF p.57): not to scale.** What: the picture has the two "deployment" arrows in the top corners, a planet with two thin rings near the bottom centre and the Event Horizon dot between the planet and the inner ring. I kept all of that at the picture's proportions. The rings are thin circles, not the 5cm and 7cm bands the text gives, and the planet and rings are unlabelled, as in the source. The text puts the Event Horizon "in the centre of the table", but the picture puts it by the planet near the bottom edge (already listed as unclear). Why: the picture is not to scale and no table size is printed. Proposed: keep; settle the Event Horizon position when the scenario is picked. Decision:

**M8. Treasure Fleet (BFG Magazine 4, PDF p.9): "+5" and the planet label.** What: the top edge label is printed "+5". I drew "4-5", which is review item E2 in `review/owner_review_pack_2026-12-11.md`, and the other labels (6 left, 1 right, 2-3 bottom) as printed. The circle is "Gravity Well 20cm" with no arrow, so I drew no arrow (the source does not say whether 20cm is the radius or the diameter). I labelled the planet "Planet"; the source shows a picture. The table is drawn at the picture's proportions; no size is printed. Why: "4-5" waits on E2 and the planet label is my own. Proposed: keep both after E2. Decision:

**M9. Patrol War, deployment picture (Tactica Voidis PDF p.92, scenario 55).** What: the source picture is 2:1, but its "90CM" arrow (centre to the left point) and "60CM" arrow (centre to the top point), with the diamond's points on the table edges, give a 180 x 120 table. I drew the diamond to scale on that table. Corner labels A and B (top), C and D (bottom) are as printed. Why: the picture itself is not to scale and prints no table size. Proposed: keep. Decision:

**M10. Patrol War, random-edge picture (same page).** What: edge labels 1 (left), 2-3 (top), 4-5 (bottom), 6 (right) and "D6 ROLL" in the centre, as printed. The table is drawn 180 x 120 to match M9. Why: no table size is printed. Proposed: keep. Decision:

**M11. The Siege (BFG Magazine 9, PDF p.25): detail only.** What: the source shows the table centre only: a cross, a 20cm circle and a 60cm circle, with arrows to each. I drew no table edges and no table size. The "Primary Defence" label is inside the small circle left of the cross, because the source puts it on the circle's line and the 60cm arrow crosses it. The arrows' angles are not meaningful. Why: layout only. Proposed: keep. Decision:

## Catalogue slip found while drawing

**M12. They Come Only to Murder (BFG Magazine 13, PDF p.21) has no diagram.** What: its extracted file says "No deployment diagram", but the catalogue marks it `diagram: simple`. Why: the catalogue field is wrong, so no redraw was made. Proposed: correct the catalogue to `none`. Decision:

## Closing list (no decision needed)

- Rotated labels read bottom to top, the booklet's direction.
- "CM" printed in capitals on the Patrol War picture is written "cm".
- "parrallel" in the Tearing the Flanks caption is written "parallel".
