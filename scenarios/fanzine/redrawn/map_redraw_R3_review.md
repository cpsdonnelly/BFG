# Map redraw R3: Project Distant Darkness maps

Redraws are in `extracted/redrawn/R3/` (`dd-*.png`), with check sheets (source crop left, redraw right) in `extracted/redrawn/R3/compare/`. Source crops are in `extracted/distant_darkness/diagrams/`. Script: `tools/redraw/r3_a.py`. Every redraw was compared with its crop by eye. Table sizes are mostly not printed on the maps (the text gives them), so each table is drawn at the proportions of the printed picture. Green and cyan zones are drawn as plain outlines with the source's label text. The rest of R3 (Invasion, Warp Storm, Planet Killer, Tactica Voidis) follows in later batches and will be added to this file.

## Source silent or ambiguous

**O1. The printed pictures are not to the table's proportions.** What: the text gives 180cm x 120cm for Barrage, Crossfire, Into Darkness, Light and Darkness and Silent Strike, but the printed pictures measure about 1.52 (Barrage), 1.42 (Crossfire), 1.47 (Light and Darkness) and 2.5 (Silent Strike). Into Darkness is cut off at the bottom by the page layout, so its bottom edge is not shown (I drew none as a table edge). Why: a reader who measures the redraw will find the zones do not match the printed centimetres. Proposed: leave as printed; in the supplement the printed numbers govern. Decision:

**O2. Barrage: what "10 cm" measures.** What: a "10 cm" callout sits inside the Chaos Deployment Zone circle, to the right of its centre, with no line or arrow. I drew the label only, at the same place. Why: the source gives no line. Proposed: keep the label as printed and check the set-up text for the circle's size. Decision:

**O3. Crossfire: "30 cm" and "40 cm" on the Ork deployment zone.** What: the callouts sit to the left of and below the rectangle with no lines. I drew them in the same places. Why: which is width and which is depth is not shown (the text may say). Proposed: check against the Ork Forces and Battlezone text before use. Decision:

**O4. Crossfire: "10 cm" at the top of the Tau Entry Zone.** What: it sits above a full-height strip with no line. Why: it may be the strip's width. Proposed: as O3. Decision:

**O5. Hunter, Cadre and Hunter, Prey: unlabelled objects.** What: Hunter, Cadre shows a small moon-like object at the left edge, about 30% down, with no label. I did not draw it. Hunter, Prey draws its Tau Escape Zone as a green line along the top edge and the right edge ("20 cm" beside each). I drew the same L-shaped line. Why: the moon may be a planet or marker the text mentions; the Escape Zone is a line, not a filled area. Proposed: check the text for a planet or moon and add it if one is named. Decision:

**O6. Silent Strike: two "20 cm" callouts and the 80cm / 60cm lines.** What: both green strips carry "20 cm" at their foot, with no arrow. The patrol block's lines run to a common point at its right edge, not its centre. I drew both as printed. Why: the callouts may be the strips' width. Proposed: as O3. Decision:

**O7. Light and Darkness: Tau entry zone.** What: a cyan half-ellipse on the bottom edge, about 70 units wide, with a "90 cm" line along the bottom edge from the left corner ending near it. I drew a half-ellipse and the line. Why: the printed shape shows no size; the text says where the Tau enter. Proposed: check against the text. Decision:

**O8. Light and Darkness: the 60cm / 60cm lines meet at the Imperial block's right edge.** What: the horizontal line ends at an arrowhead on the block's right-hand edge region, and the vertical line comes down at the same point. I drew both lines ending at the same point, at the block's right-hand edge. Why: the printed lines meet near the block's centre-right. Proposed: leave as printed. Decision:

**O9. Another Day: the corsair entry zone.** What: the zone is only a leader line from the left edge midpoint to the label "Corsair Eldar entry zone". I drew the leader and the label. Why: no extent is shown. Proposed: leave as printed. Decision:

**O10. Stolen Goods: "Tau Orbital City" and Kor'Vre Sheva's entry point.** What: the map is labelled "Tau Orbital City"; the Rogue Traders sit 20cm above it, and the entry point is 20cm below it on the bottom edge. This is the "Kor Caste" naming issue in B4 of the owner review pack, only for the label text. I kept the printed words. Why: see B4. Proposed: see B4. Decision:

## Source art replaced

**O11. Planets and the crescent moon.** What: planets are drawn as plain circles without labels (Barrage, Crossfire, Into Darkness). The small crescent at Kor'vre Nua'ta in Into Darkness is omitted. Why: the pictures are art, and the text names the objects. Proposed: keep. Decision:

## Closing list: changes made without needing a decision

- Source nebula pictures, blue interface frame and cyan label colour removed; labels kept verbatim.
- Green zones drawn as white rectangles with black outlines.
- Dimension lines drawn as plain lines, as the source prints them; arrowheads kept only where the source has them (Another Day).
- Label text adjusted in position only, to avoid overlapping lines.

# R3b: Invasion, Planet Killer, Warp Storm and Tactica Voidis maps

Redraws are in `extracted/redrawn/R3/`: `pk-space-hulk-convoy`, `tv-bbgm-defensive-ring`, `tv-bbgm-retrieval`, `tv-pirate-hulks-revised`, `tv-points-of-interest`, `tv-star-fort-assault-deployment-a`, `-b` and `ws-torpedo-run`. Script `tools/redraw/r3_b.py`. Source crops are in `extracted/invasion_storm_tv/diagrams/`. Every redraw was compared with its crop by eye.

**P1. Not redrawn: the Tactica Voidis maps for scenarios the booklet already has.** What: ten crops belong to catalogue entries marked `in_booklet: variant` (Blockade Run, Chance Encounter, Convoy, Escalating Engagement, Exterminatus, Fleet Engagement, Planetary Assault A and B, Raiders, The Bait). I did not redraw them, because the booklet already has its own diagrams for the parent scenarios. Why: whether the Tactica Voidis versions deploy differently from the booklet's is a question for the scenario text, not the picture. Proposed: redraw only any variant you choose to include. Decision:

**P2. Not redrawn: `inv-chart`.** What: a chart picture (360 x 250), not a deployment map. Why: it belongs with the Invasion campaign text. Proposed: leave out unless the Invasion chart is chosen. Decision:

**P3. Not redrawn yet: Callavell (`ws-callavell`).** What: a large complex map (900 x 640). Why: it needs a longer separate pass. Proposed: do it next if Callavell is chosen. Decision:

**P4. Star Fort Assault: the fort.** What: the source draws the star fort as an ornate picture. I drew a plain diamond with a small circle at the same place. Why: the artwork cannot be copied and its size is not given. Proposed: keep, or replace with a labelled box. Decision:

**P5. Star Fort Assault: where the 60cm arrow ends.** What: both maps show a 60cm arrow along the edge of deployment zone 1 (A) or the zones' edge (B). I drew each across the full width of the zone. Why: the printed arrow spans the zone in the crop, and the text may name a different distance. Proposed: as printed. Decision:

**P6. Points of Interest: the dotted lines and 20cm arrows.** What: two dotted lines run from the upper and lower middle nodes to the far-right node, where two 20cm arrows meet. I drew dashed lines and the same arrows. Why: whether the dotted line is a distance, a line of sight or a path is not stated in the crop. Proposed: check the scenario text. Decision:

**P7. Defensive Ring: node numbering.** What: six nodes numbered 1 to 6 around a hexagon with a centre node and 60cm spokes and edges. I drew the same shapes with the same numbers. Why: none; listed so you know the central node is unnumbered in the source. Proposed: as printed. Decision:

**P8. Space Hulk Convoy: the Imperial zones overlap the enemy zones.** What: the two Imperial zones (1-3 and 4-6) are drawn taller than the 30cm middle band, so they overlap the enemy zones by a small amount at top and bottom. I drew them the same way. Why: the overlap may be a drawing slip. Proposed: as printed; check the text for which zone wins. Decision:

**P9. Torpedo Run: the lone ship arrows.** What: two arrows labelled "Lone ship must exit here" (left) and "Lone ship starts here" (right). Why: this is the same map as E8 in the owner review pack. Proposed: as printed. Decision:
