# Decision 0001 — preserve evidence before correcting boundaries

Status: adopted for the first upgrade PR, November 16, 2026.

The private repository now contains the recovered implementation and original project evidence. The portable source build must reproduce the reviewed Step 13 before visual changes are introduced.

Geometry correction requires an explicit source and validation. The first audit covers projected polygon area, validity, overlap and parcel containment. It records file hashes so every result can be traced to a specific source version. The 1 m² reporting threshold suppresses tiny numerical/sliver intersections; it is not a survey tolerance or legal allowance.

Do not scale individual lots merely to match plan areas or clip them into the parcel. Corrections need shared edges, frontage geometry, independent control points and a review of the relevant drawing. Printed table areas also require visual verification rather than blind reuse of extracted values.

Next work: inspect the repair queue against the original sheet, obtain engineer-issued CAD/control when available, propose candidate corrected boundaries separately, validate topology and dimensions, then reassess home placement and earthwork. The audit does not establish survey accuracy, house fit, utility capacity or current permit validity.
