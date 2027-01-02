# Repository consolidation

Audit date: 2026-12-16. Scope: all 15 repositories returned by the authenticated account inventory.

## Proposed structure

- `josie`: primary portable runtime, with reviewed unique source from `jst`.
- `JOSIE-CORE`: coordination and core development; review `JOSIE_CORE`, `Monolith-Core`, and `Josie-Singularity` as candidates for consolidation into separate modules or historical archives.
- `jose` and `GeminiProChat`: separate applications until build requirements and licenses are reconciled.
- `browserbase-plugin`, `pixel9proxl-kernel-docs`, and `no-cost-ai`: documentation candidates for a shared documentation area, subject to license and history review.
- `Android`, `Harden-Windows-Security`, and `EeveeSpotifyReincarnated`: retain separately while reviewing provenance, upstream relationships and unique work. Do not automatically import or execute third-party code.

## Verified evidence

- `jst` has 195 distinct default-branch file blobs; 182 also occur in `josie` (93.3%). Fourteen paths contain the 13 unmatched distinct blobs. This is not proof of identical history or equivalent functionality.
- `Josie-Singularity` has 5,013 tracked files, including 5,001 log files. Separate generated logs from source after reviewing retention and privacy requirements. Do not copy logs blindly.
- `Monolith-Core` and `browserbase-plugin` each have a tracked README; neither is empty.
- `JOSIE_CORE` has five tracked files and two branches; preserve both histories before retirement.
- `-` has no Git references, issues or releases in the checks performed. An explicit delete attempt returned HTTP 403; the repository still exists unless independently verified otherwise.

## Retirement gates

1. Inventory all refs, unique source, licenses, issues, releases, configuration and dependent links.
2. Preserve necessary history and metadata in an access-controlled backup. Never copy credentials, personal records, or unreviewed generated logs into public repositories.
3. Review source changes in a dedicated branch. Do not execute untrusted scripts as part of migration.
4. Verify destination builds and relevant tests, document changed paths and check dependent references.
5. Archive redundant repositories where authorized before permanent deletion. Delete only after preservation and validation gates are met.

The existing integration PR coordinates repositories without merging histories. This document is a proposal, not evidence of completed migration or deletion. Repository content write access is verified; administrative API operations may require separate authorization.
