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

## 2. Checking the existing sewer traces

Sheet 17 is PS101, Plano de Distribución Sanitaria, dated February 2014, with case numbers OGPe 2013-210390 and AAA-RS-13-57-0002. It has no text layer: every line and label is a vector shape.

- **Manholes** are filled rings about 9.1–9.4 pt across, each with a centre dot. There are **48 on the sheet**.
- **Thirteen smaller 7.4 pt rings** along PR-132 at the bottom of the sheet are a different symbol and are not counted.

Placed on the ground through the registration, **47 of the 48 manholes sit within 1.4 m of the existing sewer traces, with a median of 0.79 m.** The remaining one is at the PR-132 tie-in, 72 m away, where the traces stop short. The traces re-aligned in step 1 follow the drawn mains to about a metre. They do not carry the design data.

## 3. What sheet 17 prints

Each pipe run is labelled with its length and slope, for example `D=60.00` `S=.02558`. Each manhole is labelled with its number, top elevation and invert, for example `MH. NO. 6` `T=99.23` `I=97.23`. Flow arrows mark direction, and each lot has a house connection line from the main.

## Next

1. Read the mains, manholes and their labels from sheet 17, and check each run's printed length and slope against its measured length and the inverts at both ends.
2. Repeat for storm drainage (sheet 12), whose registration is as strong as the sewer sheet's.
3. Confirm the water sheet's fit across the whole sheet, then read the water mains, valves and hydrants (sheet 18).
4. Electrical routes, poles and transformers (sheets 26 and 27), and easements (sheet 30).
5. Show each network on the map as its own layer, marked as planned, with page references, and keep anything unread visible as unknown.
