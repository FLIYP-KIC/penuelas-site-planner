# Sharing the Peñuelas site planner

## Two links

The private viewer is for people the owner approves by email. It contains the full planning model, the Money tab, lot economics, drawing sheets and source PDFs. Manage its viewer list in the private site's access settings. A forwarded URL still requires an approved sign-in. Keep the visitor list outside Git.

The public site is a separate build for anyone with its link. It shows the proposed parcel, the two phases, numbered lot outlines, concept houses and planned streets. Public visitors can explore the 3D view, switch to a north-up plan and inspect a lot. The layout comes from sheet 3 registered to the 2013 survey. It has not been field verified.

## Release plan

1. Build the private viewer with `python scripts/build.py`. Publish its output only to the email-restricted site.
2. Build the public viewer with `python scripts/build_public.py` in a separate directory. Use an explicit list of geometry fields and assets. The public package excludes workbooks, prices, profits, loans, financial source data, original drawings and PDFs. Hiding controls in the full viewer would still send the underlying records.
3. Run the public content checks, verify all 178 lot IDs and inspect both views at 1440, 1024, 768 and 375 px. Confirm the parcel, lot lookup and phase colours work before publication.
4. Publish the verified public package to its own site. Check public access there and verify the private site still uses its email list. Keep both published addresses stable when releasing updates. Use the normal feature-branch and PR workflow for changes.

The sites are hosted independently of the private GitHub repository and Anita's PC. In Sites, the owner can restrict the public site's audience again or remove a private viewer's access.
