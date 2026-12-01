# Utility layers

Started November 19, 2026 for step 3 of the [roadmap](roadmap.md) (issue #7). The goal is to put the sewer, storm drainage, water, electrical and easement networks on the map from the engineer's sheets, with sizes, slopes and inverts where the sheets print them.

## 1. Registering the utility sheets

Each utility plan repeats the lotification sheet's base plan. `scripts/register_utility_sheets.py` matches each sheet's line ends to sheet 3:

1. It finds the single shift most line ends agree on, the method step 2 used for the grading sheet.
2. It refines that fit with scale and rotation.

Sheet 3 is already tied to the survey (see the [registration review](sheet3-registration-review.md)), so any point on these sheets reaches the ground through it. One page point is 0.353 m on the ground. Results are in `scripts/data/utility-sheet-registration.json`, and `tests/test_register_utility_sheets.py` pins them.

| Sheet | Title | Scale against sheet 3 | Line ends matched | Fit | Matches cover |
|---|---|---:|---:|---:|---|
| 5 | Streets | 1.000000 | 1,578 | 0.04 pt, 1 cm | 75% × 88% of the sheet |
| 12 | Stormwater | 1.000000 | 1,479 | 0.09 pt, 3 cm | 75% × 88% |
| 17 | Sanitary sewer | 1.000008 | 1,040 | 0.15 pt, 5 cm | 75% × 88% |
| 18 | Potable water | 0.999349 | 100 | 0.16 pt, 6 cm | **34% × 54%** |
| 26 | Primary electrical | 0.999372 | 398 | 0.15 pt, 5 cm | 75% × 86% |
| 27 | Secondary electrical | 0.999370 | 619 | 0.15 pt, 5 cm | 75% × 86% |
| 30 | Electrical easements | 0.999370 | 616 | 0.15 pt, 5 cm | 75% × 86% |

- **The electrical and easement sheets are drawn 0.063% smaller than sheet 3**, about 0.6 pt (22 cm) across a sheet. A shift alone matched less than half as many points on them.
- **The water sheet's scale agrees with the electrical sheets', but its matches cover only part of the sheet**, because its base plan is sparser. Check its fit across the sheet before reading the water lines.
- The profile and detail sheets (13, 14 and 19) are not plan views and are not registered here.

These figures measure how well the drawings agree with each other. They are not field accuracy. The sheet 3 survey registration carries its own 4.6 cm document agreement, and no field check is available.

### Potable water fit and quantities (sheet 18)

Sheet 18 is PS102, *Plano de Distribución de Agua Potable*, dated February 2014. The 100 line ends used by the fit lie at x = 690.48–1541.04 pt and y = 483.84–1366.32 pt on the upright sheet. They cover part of the west section, with none in the east section across Avenida Valdivieso. A visual comparison with the March 2014 lotification sheet (3) also shows differences along the outside of the west section, including the north edge around lot 75. The 0.158 pt RMS measures agreement at the matched points. The fit supports a partial comparison with sheet 3, and the takeoff below uses sheet 18's own plan and scale.

`scripts/read_water_sheet.py` follows the 4-inch SDR-14 main along the streets serving lots 1–151, using the vector strokes in PS102 at its printed 1:1000 scale. Where a valve or tee interrupts a stroke, the trace connects the adjacent main ends. The local sheet coordinates and source stroke numbers are saved in `scripts/data/water-network.json`. The drawing shows:

| Scope | 4-inch main | Hydrants |
|---|---:|---:|
| Phase 2 west section | 1,781.9 m | 11 |
| Shared approach from the west/east tee to the PR-132 connection | 112.7 m | — |
| East section | Serves Phase 1 and the east lots outside the deal | 4 |
| Printed materials table for the whole sheet | 2,661.0 m | 13 |

The hydrant count uses the larger crossed-ring symbol in the legend. Fifteen such symbols are drawn across the two sections, two more than the printed total. The west takeoff uses the 11 identifiable west-side assemblies. The shared approach has its own quantity because both sections use it. Main lengths cover the street main centerline. Individual 1/2-inch copper service lines and the short hydrant stems are separate drawing features. These are quantities read from the February 2014 design.

## 2. Checking the existing sewer traces

Sheet 17 is PS101, Plano de Distribución Sanitaria, dated February 2014, with case numbers OGPe 2013-210390 and AAA-RS-13-57-0002. It has no text layer: every line and label is a vector shape.

- **Manholes** are filled rings about 9.1–9.4 pt across, each with a centre dot. There are **48 on the sheet**.
- **Thirteen smaller 7.4 pt rings** along PR-132 at the bottom of the sheet are a different symbol and are not counted.

Placed on the ground through the registration, **47 of the 48 manholes sit within 1.4 m of the existing sewer traces, with a median of 0.79 m.** The remaining one is at the PR-132 tie-in, 72 m away, where the traces stop short. The traces re-aligned in step 1 follow the drawn mains to about a metre. They do not carry the design data.

## 3. The sewer network from sheet 17

`scripts/read_sewer_sheet.py` reads the sheet into `scripts/data/sewer-network.json`, and `tests/test_read_sewer_sheet.py` pins the results. The reading code it shares with the storm sheet is in `scripts/utility_sheet_reader.py`.

**Labels.** The labels are drawn as pen strokes. Each character is stood upright and matched against templates averaged from this sheet (`scripts/data/sheet17-character-templates.json`). The characters were clustered by shape and each cluster was named by eye, as for sheets 3 and 4. Where labels overlap other linework on the drawing, they are left unread rather than guessed.

**Network.** A run is a straight line between two manholes that the heavy main linework covers for at least 85% of its length, with no other manhole on it. Sewer pipes run straight between manholes, so this finds the mains without tracing them.

**Pairing.** A printed length or slope belongs to a run only when that run is clearly the nearest one parallel to it. Each manhole's label block (number, top T and invert I) is paired with a manhole by distance and by how closely T matches the grading sheet's elevations nearby. All 31 paired blocks with grades nearby agree within 0.4 m.

| Result | Count |
|---|---:|
| Manholes | 48 |
| Runs (drawn main) | 48 (2,527 m) |
| Runs with a printed length | 47 |
| … within 0.5 m of the measured length | **45** |
| Runs with a printed slope | 44 |
| Manholes with T and I read | 26 |
| Manholes with their number read | 14 |

The **length check** confirms both the sheet alignment and the reading: the median difference between printed and measured length is 0.00 m. Three runs stand out:

- A printed 60.00 m against 60.98 m measured.
- A printed 57.00 m against 59.01 m measured. This number was printed without its "D=", so it may belong to something else.
- A 12.7 m link with no label. It closes a loop in the network and may be a drawing feature rather than a pipe.

The **slope check** compares each run's slope × length with the fall between the inverts at its two ends. It is possible for 15 runs:

| Result | Runs | Reading |
|---|---:|---|
| Consistent within 5 cm | 5 | The labels, pairing and inverts agree |
| Inverts fall 0.5–1.3 m more than the slope | 6 | Typical of a drop manhole, where the incoming pipe enters above the outlet. The engineer should confirm |
| Inverts fall less than the slope | 2 | Short by 5 cm and 21 cm |
| Printed slope implausible | 2 | Both print `S=.1924`, 19%, which would be a 13.9 m fall over 72.5 m. For one, the inverts give 0.0193, which suggests a missing zero (`.01924`). For the other they give 0.0291 |

## 4. The sewer layer on the map

In the survey-aligned view, **Sanitary sewer** (called Sanitary routes until November 19, 2026) now draws the network read from sheet 17 in place of the earlier traces. The original layout keeps the inherited traces for comparison.

- **Runs** are 1.2 m ribbons between their manholes. They are **pink**, or **amber** when a run needs review: no length label, a printed length that differs from the drawn run, or a slope check that is not consistent. 13 runs are amber.
- **Manholes** are discs: **white** where the number or invert was read, **grey** where it was not (17).
- **The Data tab** has a **Sanitary sewer · sheet 17** section. It gives the summary and one row per run: the manholes at each end (by number, or by invert where the number is unread), printed and drawn length, slope and the review code, with flagged runs first.

The layer is the planned network as drawn, at the ground surface, not at pipe depth. `src/sewer.js` turns `scripts/data/sewer-network.json` into map features and table rows, and `tests/sewer.test.cjs` covers it.

## 5. The storm drainage network from sheet 12

Added November 19, 2026. Sheet 12 is SI402, Plano de Facilidades Pluviales, dated February 2014, with one revision dated 20/02/16 for "Fase I". Like sheet 17, it has no text layer. `scripts/read_storm_sheet.py` reads it into `scripts/data/storm-network.json`, and `tests/test_read_storm_sheet.py` pins the results.

**Lettering.** Sheet 12 uses two kinds of lettering.

- **Run labels** (lengths such as `D=59.00` and pipe sizes such as `18"ø`) are pen lettering in the same font as sheet 17. The sheet 17 templates read them. Only the diameter sign `ø` is new, sampled from this sheet. The inch marks have a small filled head that the pen-lettering reader leaves out, so `18"ø` reads as `18ø`.
- **Structure labels** (`POCETO NO. 6`, `T=89.25`, `I=88.45`) are bold lettering drawn as filled outlines, which pen-stroke templates cannot read. They have their own templates, clustered and named by eye as for sheet 17: 56 clusters from 223 samples. Bold lines are separated by the gaps between the characters' full outlines rather than their centres, and each line's angle is settled on its sharpest outline profile, because many labels are drawn at a slight tilt.

Both sets are in `scripts/data/sheet12-character-templates.json`.

**Structures.** The 21 inlets (pocetos 1 to 20 and 7A) are square outlines. The junction box (Registro "A") is a filled disc. The three outfalls are headwall symbols at the end of a pipe. A run is a straight line between two of them that the heavy pipe linework covers, as for the sewer.

**Pairing.** Each label block (name, top T and invert I) is tied to its structure by the leader line drawn between them. A block is kept only when its leader reaches exactly one structure. All 22 do, and every top agrees with the grading sheet's elevations nearby. Run labels are paired as on sheet 17, but only with a run they sit alongside.

| Result | Count |
|---|---:|
| Inlets / junction box / outfalls | 21 / 1 / 3 |
| Runs (drawn pipe) | 22 (694 m) |
| Structures with name, T and I read | 22 of 22 |
| Runs with a printed length read | 18 |
| … within 0.5 m of the measured length | **14** |
| Runs with a pipe size read | 20 |

Drawn pipe by size: 154 m of 18-inch, 125 m of 24-inch, 127 m of 30-inch and 276 m of 36-inch. Two short links (12 m) have no size read.

**Checks.**

- **Flow** is traced from each outfall back up the network. Every run drains to one of the three outfalls.
- **Slopes.** On 18 of the 19 runs between two read inverts, the inverts fall toward the outfall. The slopes worked out from them match those printed on the storm profile sheet (13): 0.424% on the east line from Poceto 2 to 5, 2.667% from Poceto 7 to 8, and 0.508% from Poceto 8 to 12.
- **Sizes.** No pipe is smaller than one flowing into it.

**For the engineer:**

- **Poceto 12 to Registro "A".** The inverts rise 0.90 m toward the outfall (93.10 to 94.00). Sheet 13 disagrees with sheet 12 here (read by eye):

  | | Sheet 12 (plan) | Sheet 13 (profile) |
  |---|---|---|
  | Structure 26.50 m past Poceto 12 | Registro "A", T=94.90, I=94.00 | "Poceto No. 2", T=94.90, I=92.97 |
  | The next structure | Poceto 13, 5.92 m on, T=95.00, I=93.00 | Registro "A", 9.50 m on, T=95.00, I=92.80 |

  The tops agree. On the profile the inverts keep falling. Sheet 13's revision is dated 2 March 2016, "cambios niveles Fase I" (Phase I level changes).
- **Printed lengths that differ from the drawing.** Poceto 18 to 19 prints 31.58 m but is drawn 27.45 m. Poceto 15 to 16 prints 67.10 m against 68.17 m. The pipe from Poceto 5 into the basin prints 21.50 m (sheet 13 agrees) against 23.03 m. The inlet connections print 6.37 m against 5.81 to 5.96 m drawn centre to centre, so only the 5.81 m one is outside 0.5 m.
- **No profile for the centre line.** Sheet 13 has profiles for the east line and for the west line from Poceto 7 to Registro "A", but none for the centre line (pocetos 14 to 20).
- **Phase I levels.** Sheet 11 prints pocetos 1 to 6 exactly 0.24 m higher than sheet 12 (for example Poceto 5, T=89.49 and I=86.71 against 89.25 and 86.47). Pocetos 7 to 20 agree. Sheet 11 has no revision, so the 2016 Fase I revision appears to have lowered them. The record follows sheet 12.

## 6. Where the storm water goes

| Outfall | Receives | Structures draining to it | Drawn pipe | Catchment (sheet 11, by eye) |
|---|---|---|---:|---:|
| Below Poceto 5 | **The retention basin.** The headwall lies inside its outline | Pocetos 1 to 6 | 212 m | 9.40 acres |
| Below Poceto 13 | A headwall at PR-132, south-west of block A, 572 m from the basin | Pocetos 7 to 13, 7A and Registro "A" | 290 m | 10.15 acres |
| Below Poceto 19 | A headwall east of the entrance road, 336 m from the basin | Pocetos 14 to 20 | 192 m | 11.26 acres |

The catchment areas are read by eye from sheet 11 (SI401, Plano de Areas de Captación), where catchment C.B. n drains to poceto n. The script does not read that sheet.

**Phase 2 does not drain to the retention basin.** Only the outfall below Poceto 5 reaches it. That line drains the 64-lot east section (lots 152 to 215), which includes Phase 1's 27 lots. Measured from the reading:

- All 27 Phase 1 lots are nearest to inlets that drain to the basin.
- Of Phase 2's 151 lots, 113 are nearest to inlets on the west line and 38 to inlets on the centre line.
- The nearest Phase 2 lot is 188 m from the basin. The closest inlet that drains to the basin is 109 m from the nearest Phase 2 lot centre.

The nearest inlet is a screening measure, not a catchment boundary. The sheet 11 catchments agree with it: C.B. 1 to 6 lie in the east section, and C.B. 7 to 20 in Phase 2's area.

**No second pond is drawn.** The catchments draining to Phase 2's two outfalls total 21.4 acres on sheet 11, more than twice the basin's 9.40 acres, and the water leaves through those outfalls directly. Whether those outfalls need detention is a permitting question the drawings do not answer, so it is one for the engineer. Beside the west outfall, sheet 12 also shows a 48-inch headwall (I.E. 89.90) with a pipe running south across PR-132 to an inlet (T.E.=90.22). These are drawn lighter, like existing features, and the script does not read them. Sheet 12 does not show where the centre outfall's water goes.

## 7. The storm layer on the map

In the survey-aligned view, the new **Storm drainage** layer draws the network read from sheet 12. The original layout has no storm layer, so the checkbox is greyed out there.

The **Map layers** panel groups the layers under Lots, Streets & utilities, and Buildings & context. Each layer's legend appears under it only while the layer is on, so the panel stays short until a layer is in use. The survey-aligned view's status note is under **About this view**. When the sewer or storm run table is wider than the Data panel, a hint appears above it. The table can scroll sideways with a trackpad, touch, or the arrow keys when focused.

- **Runs** are blue ribbons from 1.2 m wide for 18-inch pipe to 1.8 m for 36-inch. A run is **amber** when it needs review: inverts that rise toward the outfall, a printed length that differs from the drawn run by more than 0.5 m, or no length or size read. 9 runs are amber.
- **Inlets and the junction box** are discs: white where the label was read (all 22), grey where it was not.
- **Outfalls** are larger discs: teal for the one into the retention basin, blue for the other two.
- **The Data tab** has a **Storm drainage · sheet 12** section. It gives the summary, where each phase drains, and one row per run: upstream and downstream structure, printed and drawn length, size, slope from the inverts and the review code, with flagged runs first.

The layer is the planned network as drawn, at the ground surface, not at pipe depth. `src/storm.js` turns `scripts/data/storm-network.json` into map features and table rows, and `tests/storm.test.cjs` covers it.

## Electrical distribution on sheets 26 and 27

The September 2013 electrical design separates the overhead distribution on ES101 (sheet 26) from the underground distribution on ES102 (sheet 27). ES103 (sheet 28) defines the symbols. ES104 (sheet 29) gives the one-line diagram for checking pole labels. In the main viewer, open **Map layers → Streets & utilities** and turn on either electrical layer. Select **Electrical details** below the enabled layers to open their Data tables and all four source sheets. A viewer link ending in `#electrical` opens the north-up plan with both electrical layers on.

| Map feature | Drawing evidence | Coverage |
|---|---|---|
| Orange overhead primary | 38 selected line traces between labelled project poles P3–P43 on ES101 | 1,538.4 m of visible linework in plan. The sum excludes breaks at symbols and measures horizontal routes. |
| Purple underground lot service | Solid ES102 arrow and shaft, matched by the arrow tip inside a registered lot | 178 project lots, with 27 in Phase 1 and 151 in Phase 2. For 171 lots a continuous trace reaches a pedestal symbol. |
| Pale dashed secondary feeder | 39 stretches of identifiable ES102 feeder dashes | 282 printed dashes stay separate. These stretches cover part of the feeder network. |

For lots **27, 86, 87, 188, 189, 192 and 193**, the map shows the service arrow and confirmed approach. The supply endpoint still needs drawing review. Each lot card opens sheet 27 and says how far its service was traced. The viewer draws both systems at the terrain surface. Heights, burial depths, installed conditions and conductor quantities require other evidence.

`scripts/read_electrical_sheets.py` checks the source PDF fingerprint and uses each sheet's own fit to sheet 3. It retains the original PDF path indices and WGS84 display coordinates in `scripts/data/electrical-network.json`. The feeder selection excludes conductor markings for street lighting, spare conduits and ambiguous overlaps. Existing roadside linework and the separate transmission corridor are outside the project layer.

## Limits

- Elevations, slopes and sizes are as printed: the sewer on the February 2014 sheet, the storm drainage on the sheet revised in February 2016. None is field verified.
- **Sewer labels left unread:** 22 manholes have no T or I read, and 34 have no number. Their labels overlap other linework.
- **Sewer pipe diameter is not printed per run.** It belongs in the sheet's general notes or the profile sheets (19 onward), which are not read yet.
- Which invert a manhole's `I` refers to (inlet or outlet) is not stated on the plan. The drop manhole reading assumes it is the outlet.
- **Storm labels:** three short inlet connections print no length (7A to 7, 9 to 8 and 11 to 10). The label between Registro "A" and Poceto 13 is crowded by its leader and left unread. Each storm structure prints one invert, which the checks use at the end of every pipe that meets it.
- The storm reader does not read the existing PR-132 structures drawn lighter on sheet 12, sheet 11's catchments or sheet 13's profiles. The figures quoted from them above were read by eye.

## Next

1. Ask the engineer about Registro "A", the 31.58 m run from Poceto 18 to 19, and whether Phase 2's two outfalls need detention.
2. Read the sewer profile sheets for diameters and to confirm the drop manholes and the `.1924` labels.
3. Confirm the shared water feed allocation. The private viewer maps sheet 18 within its supported western area and lists the shared approach separately. [Lot utility evidence](lot-utility-evidence.md)
4. Resolve the seven partial service endpoints and ambiguous feeder stretches on sheet 27 when additional circuit evidence is available. Sheet 30's easements and the P6 entrance hatch are in the private review. [Drawing decisions](lot-utility-evidence.md#decisions-for-private-review)
