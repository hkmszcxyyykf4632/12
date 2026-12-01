# Baccarat cumulative statistics and reset — 2026-12-01

Scope: show cumulative settled stakes, returned principal/proceeds, net profit/loss and distinct simulated shoes; expandable per-shoe totals; a confirmed reset starts a new accounting period. The top heading is only “百家乐”, without the former subtitle.

## Accounting
- Current session overrides the same shoe's archived snapshot; run IDs prevent duplicate counting when switching runs.
- Counts settled replay, legacy and retrospective simulation wagers. Pending wagers add no money; skipped hands add no money.
- Compact summaries survive the full-record limit of 20 shoes and 20 previous runs. Existing retained records are backfilled. Records already deleted before this update cannot be reconstructed.
- Reset persists baseline offsets, retains original cards, cursor and wager records, and only counts subsequent settlements. Retrospective mode counts increases beyond the baseline stakes; deleting prior stakes does not create negative new-period turnover.
- Browser-local storage; no server/account sync is added. Corrupt or unavailable cumulative storage shows a visible error and blocks discarding the current shoe.

## Automated checks
30 baccarat tests passed (test-results.txt): game rules and fixed shoe, seven-shoe reconciliation, pending/skipped exclusion, duplicated archive/current snapshots, run restoration, >20-shoe/run retention, legacy/review migration, editable review totals, corruption/storage failures, other-tab display refresh, confirmed reset and subsequent settlements.

## Browser checks performed on an isolated local test origin
- Seven-shoe fixture: 14 settled wagers; stake 1,400.00; return 2,165.00; net +765.00; 7 shoes. Expanded table lists seven rows.
- Adding a pending 100.00 wager did not change the total. Settling the losing wager changed net to +665.00 and stake to 1,500.00; reload retained both values.
- Reset confirmation displayed in-page. After confirmation: zero shoes and all cumulative monetary values zero; next hand remained 4 and prior records remained visible.
- A 100.00 losing wager on hand 4 then produced stake 100.00, return 0.00, net -100.00, one shoe. Reload retained the new period and next hand 5.
- 390×844 viewport: no horizontal document overflow; title, total, loss color, reset prompt and controls visually inspected. Desktop layout also inspected. No JavaScript error logs observed.
- Temporary viewport override reset; local test tabs closed. Production player's simulation was not used for QA.

Deployment receipt will be recorded separately after publication. Publisher checks pinned GitHub file hashes, previous live hashes and site identity, backs up changed static files, and checks served HTTP hashes. No services or data synchronization settings are changed.
