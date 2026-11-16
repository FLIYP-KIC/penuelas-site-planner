# Development roadmap

Updated November 16, 2026. The project is a private 3D planning and evidence viewer for the 178 proposed homes at Sagrado Corazón II, not a replacement for the engineer's construction drawings.

## First upgrade PR: reproducible build and geometry review

- Recover editable source and separate embedded assets from the large standalone HTML.
- Reproduce the reviewed Step 13 exactly before changing its presentation.
- Add automatic build, script, triangulation, source-consistency and geometry checks.
- Export the 43-lot review queue as CSV and the full lot set as GeoJSON.
- Preserve the existing plans, permits, workbooks and historical builds in the private repository.

## Next: resolve lot placement and shared boundaries

1. Verify printed lot numbers, areas and dimensions on the original lotification sheet, starting with lots 187, 33, 67, 68 and 47. Also investigate overlap clusters 27–34 and 64–85.
2. Establish independently sourced registration controls. Existing traced lot centers cannot independently validate the same lot positions. Engineer-issued CAD or surveyed control coordinates would support stronger alignment; until then, label proposed traces as candidates.
3. Store candidate corrected polygons separately with source page, revision, control points and residuals. Do not scale lots solely to match area or clip them into the parcel.
4. Review shared edges, frontage and road space as a connected block. Validate areas, overlap, containment, dimensions and lot count before promoting changes.
5. Reposition homes and recalculate related earthwork only after corrected lot geometry is accepted.

Acceptance: every changed polygon has provenance, topology checks and a visual source comparison. Any remaining location uncertainty is visible to the user.

## Then: infrastructure and readability

- Refine the existing street and sanitary sewer traces against the corrected registration, keeping centerlines separate from measured pavement or right-of-way widths.
- Add storm drainage, water and electrical features only where the supplied drawings support them. Capture sizes, structures and elevations with page references when legible; leave unknowns explicit.
- Add task-oriented views for site overview, lot review, infrastructure and approvals. Show dense labels at closer zoom or on selection, with a stable legend and an uncluttered default view.
- Provide a direct link from a selected feature to its source sheet and detail. Reconcile any legacy summary/PDF export with the current evidence and accuracy labels.

Acceptance: layers can be reviewed independently; each added feature has an identifiable source, and approximate routes are visibly differentiated from verified geometry.

## Permit readiness and development economics

- Retain the historical permit register. Record issue dates, the document's stated validity, phase applicability, outstanding conditions and the source page separately from any later verification.
- Resolve Phase 2 PUI/CFSE/payment/tree-inventory evidence gaps, and reconcile the approved Kahlua concrete/block design with the proposed TIPS system using additional project evidence. Do not infer approval from an earlier letter.
- Reconcile the financial model with the workbooks on a monthly cash-flow basis, including financing peaks and timing. Preserve the approved Phase 1 $250,000 sale assumption and clearly label alternatives.

Acceptance: permit status changes are backed by dated evidence; model differences are explained rather than hidden in a single headline total.
