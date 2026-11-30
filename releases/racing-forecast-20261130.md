# Racing forecast repair — 2026-11-30

## Verified incident
The public API was queried on 2026-11-30 around 00:36 UTC. All 11 Sha Tin races on 2026-11-29 had post-race reports but no saved pre-race report. The latest racing recommendation group was 2026-11-25. The worker was alive; its racing forecast job had 294 historical failures and 963 runs, while its most recent batch had zero eligible cards. This empty result did not prove previous meetings were covered.

The pre-race generate path still called text_ai.request_json / DeepSeek, although post-race reviews already used the local model. A regression with the provider disabled failed at that exact call before the fix, then passed after routing pre-race generation to the local engine. The precise historical provider or source error on November 29 remains unverified because the production console session expired; do not claim an observed credit or API-key failure.

## Resulting behavior
- Pre-race generation uses local-racing-1; no external AI key, quota or administrator interaction is required by the worker.
- The deterministic rule orders valid historical placings and same-course/surface/distance results, reduces small-sample influence, excludes withdrawals, duplicate/conflicting records and same-day/future results, and selects at most three active runners. The rule score is explicitly not a win probability or a validated trained model. Workout/pace observations remain available separately and are not assigned invented predictive weights.
- A full local batch may attempt up to 12 races. Valid-history coverage must be at least half the active field, rounded up, and support three candidates where the field has at least three runners. Profiles alone are insufficient.
- Existing predictions remain immutable. The off-time and pause checks still run before publication. Ended races with no forecast remain missing and are not inserted into accuracy or simulated-betting records.
- racing/forecast-status.json covers the most recent 14 days and future cached cards, including issued time, the prior-day 18:00 Hong Kong checkpoint, failure reasons and meeting totals. An empty new batch cannot erase the previous day's missing forecasts. Public failures use safe bounded local messages, not provider responses.
- Racing hub/day pages expose published, blocked and missed counts; individual race pages display the specific retained reason. The existing daily 18:00 app automation now checks per-race coverage rather than relying on general service health.

## Verification
- Original red regression: Automatic racing forecast still calls external AI (generate -> model_report -> request_json), 1 failed / 34 deselected.
- Complete Python suite: 514 passed, 13 subtests passed in 32.07s.
- Complete browser-module suite: 209 passed, 0 failed.
- Real sync_racing.py forecasts CLI, in a copied isolated application with both external AI keys empty: 1 valid future race published; 1 insufficient-history future race refused with an explicit reason and nonzero batch exit; 1 past race remained missed. Repeating the job kept the first report unchanged and retried only the blocked race.
- Real FastAPI endpoint on localhost returned HTTP 200, model local-racing-1, saved pick, issuedAt and published status.
- Real browser inspection confirmed hub counts, a missed-meeting notice, the blocked race's precise 0/4-history reason, and the successful race's three-runner shortlist and saved timestamp. These were explicitly labelled synthetic QA cards, never uploaded to production.
- git diff --check passed. Source/test changes only; six pre-existing untracked media files were not modified or staged.

## Publication
The guarded publisher and checksum manifest accompany this change. They only replace eight named application files, require the previous file checksums, back up source and the racing/recommendation databases, and roll source back if import or HTTP checks fail. The publisher refreshes coverage only; it never generates retrospective predictions. Run a read-only preflight against the actual investment server before applying. No culture-site files, DNS, credentials, saved predictions or financial records are in this release.

At preparation time the Tencent Cloud console was at its sign-in page. Local verification and GitHub publication must not be described as a completed production deployment until the console is authenticated and the live checks pass.

## Live follow-up — November 30, 18:29 Hong Kong time

A fresh read-only check of all 20 public race-analysis endpoints for the previous week confirmed that November 25 Happy Valley had 7 saved pre-race reports out of 9 races (races 1 and 2 missing), and November 29 Sha Tin had 0 out of 11. All 20 endpoint requests succeeded; these counts are not inferred from an unavailable page. The machine-readable record is `racing-forecast-20261130-followup.json`.

The public coverage endpoint still returned HTTP 404. The repair commit `ce737d002490da1cee2b1c767eec44e91a151320` was confirmed at the remote repository, but no production deployment receipt exists for it. Publication remains pending completion of the previously requested Tencent Cloud sign-in handoff. This follow-up neither creates historical forecasts nor changes their original timestamps or accuracy statistics. The exact production error that prevented each missed race remains to be checked in server logs after access resumes.

## Release preflight correction — November 30, 23:43 Hong Kong time

The authenticated server check confirmed both system services remained enabled and running since November 28, independently of the browser login. The first publication attempt stopped before any application changes because its bootstrap checksum had been taken from a Windows CRLF worktree rather than the pinned Git blob. The release manifest had the same normalization problem in seven existing files. Its new file sizes and hashes now come directly from the pinned Git content; all eight files were checked, and the Python files compiled. Previous-version checks remain unchanged and accept the verified live CRLF files through their LF-normalized hashes. Future bootstrap downloads must use Git-blob hashes as well. No prediction or user record was changed by the rejected attempt.
