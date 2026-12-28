# Independent per-field focus-outline review

Reviewed source: d2fa3ef6d7513d60a000b6a0542c82ef750747ac, including the
[plan](viewer-focus-outlines-plan.md), [implementation evidence](viewer-focus-outlines-results.md),
shared browser audit, all added regressions, companion cells, artifact consumers,
contributor entry points and hosted workflow. This report does not change runtime
or test behavior. Earlier implementation counts are source-qualified historical
evidence; fresh checks below are separate.

## Findings

No high- or medium-severity viewer/runtime regression was found. Three
non-blocking issues remain in evidence handling and documentation.

### R146 — invalidate a previous success ledger when repeating an audit (low)

Location: tests/browser/test_controls.py, `_audit_tab_accessibility`, the
deterministic `sha256(test_id)` filename and successful final `write_text`.
The audit does not clear a prior `focus-*.json` before beginning. A successful
invocation followed by a failing invocation of the same test identity leaves the
old successful report at the same path. This includes failures before axe or
before keyboard completion. The new assertion still fails correctly; JUnit does
not falsely pass. The risk is a standalone artifact consumer mistaking a previous
success for evidence about the failed rerun.

Fresh native reproduction runs the actual healthy audit, records its report
bytes/mtime, then repeats the same audit identity with an owned 1px first-field
fault. The second call raises the intended outline assertion, but the prior file
survives byte-for-byte with the same timestamp. All eight histories reproduce
this across 2D/3D, Chromium/WebKit and both dependency stacks. CSS is restored;
all eight frontend records and both owned server shutdowns are clean.

The implementation's external validation already checks report freshness and
archives native/legacy groups separately. Thus its published local acceptance is
not invalidated. Fresh hosted checkouts also do not inherit an older run's build
directory. However, the committed audit/notebook alone do not enforce freshness.

Improve by invalidating only the exact owned previous success artifact at audit
entry, or assigning a run-scoped output identity and requiring consumers to select
that invocation. Publish completion atomically if interrupted writes must be
supported. Add a healthy-then-failing same-identity regression, including failure
before traversal, and verify unrelated historical artifacts survive. Preserve
raw axe output and failure diagnostics.

### R147 — notebook ledger inspection does not enforce finite widths (low)

Location: notebooks/viewer_r141_r142_remediation.ipynb, cell
`focus-outline-native-ledgers`, its width threshold predicate.
The browser producer rejects non-finite widths with Number.isFinite and
math.isfinite. The notebook only applies `width >= minimum_width`, so positive
infinity passes. This weakens independent artifact inspection against incomplete
or edited evidence; it does not demonstrate a native browser accepting infinity.

Fresh probes execute the exact committed cell in both existing core-only Python
environments, modifying only its explicit input list in an execution copy. A
copied real native ledger with one width encoded as valid JSON number `1e309`
loads as positive infinity and passes. The unmodified real ledger also passes; independent 1px and none-style controls are rejected.
Deleting header_id/panel_id is also accepted: the cell currently inspects geometry
and coverage rather than establishing identity/provenance.

Require numeric finite widths in the inspection cell and test both healthy native
ledgers and invalid finite/non-finite boundaries. If presenting it as validation of
a completed ledger, also validate required identity fields and make the distinction
between internal consistency and independent provenance explicit. Do not infer
source/stack correctness merely from a filename or trust unverified metadata as
external evidence. Keep default execution artifact-independent and all committed
notebook outputs cleared. No new framework dependency is needed.

### R148 — status entry point overstates the latest hosted qualification (low)

Location: docs/viewer-status.md, the paragraph after its new per-field plan/results
links, which says the results include completed full hosted qualification and
delivery closeout. Those links now point to the per-field block, whose final-source
full hosted matrix is still pending at review time. The linked detailed results
correctly distinguish the green predecessor from the pending new source; the
summary inherited the earlier R145 completion wording.

State the exact source-qualified distinction at the shared entry point, or refer
to the linked run status without an unconditional completion claim. Do not mark the
new matrix complete until all seven jobs and their evidence are accepted. This
is a documentation consistency issue, not evidence that CI has failed.

## Comparison with the ordered plan

| Commitment | Review result |
| --- | --- |
| Real early-field missing/1px faults and accepted 2px boundary | Implemented in existing module; native press and axe are forwarded, injected-property evidence is retained, and CSS ownership is restored in finally |
| Every marked stop checked before accepting reachability | Implemented in the same deepest-active-element snapshot, with finite width, style and rendered predicates; no extra per-field driver round trip |
| Retain requested-tab identity, real axe, cycle/reachability and handle cleanup | Retained; exact native selection and reciprocal ARIA association precede the real audit; the first handle disposes in finally |
| Publish complete per-field observations | Successful traversal reports all marked indices and actual DOM IDs without input values; same-identity artifact lifecycle needs R146 |
| Portable cleared notebook with model/native distinction | Implemented; public model inventory does not masquerade as CSS evidence; optional ledger reader needs R147 |
| Both-stack, both-engine verification and legacy sensitivity | Extensive implementation evidence is source-qualified; fresh review cases and unchanged-source checks are recorded below |
| Commit, canonical push, GitHub parity and hosted handoff | Implemented for d2fa3ef; the new full run is pending, and R148 should clarify the summary |

The single-control 2D Camera refinement is correct: there is no distinct early
and final field in that case. It remains in the normal suite; excluding only that
case from the external thirteen-case legacy sensitivity experiment is justified.
None-style retaining a 3px computed width is also handled correctly by independent
style and width checks. The external legacy failures are deliberate negative
controls, not passing regressions hidden by skips.

## Hack and regression assessment

No new private Panel override, dependency constraint, production CSS patch,
backend tab-state write, forced native gesture, fake axe response, sleep/retry,
blanket exception suppression or test skip was added. The existing private pane
and viewport integrations are byte-identical across all 34 canonical runtime
assets and remain version-sensitive maintenance debt.

The Keyboard.press patch is test-only, scoped by owning Page and Tab input,
forwards the real provider, and is restored by pytest. The inline style fault is
limited to one property and restores only while its installed value/priority is
still owned. It preserves preexisting priority and style-attribute absence. The
new observation captures style and width together for the same deepest focused
node, avoiding cross-field style reads. Terminal-only checking is removed only
after each marked stop is checked.

This is an audit of visible enabled critical controls in a fresh single-viewer
page, not an inventory of every arbitrary interactive element in an embedding
application. getClientRects plus computed width/style cannot certify contrast,
clipping by ancestors, opacity, physical OS focus, spoken AT or GPU lifecycle.
Those limits are disclosed, not silently counted as coverage. Late/restore-conflict
fault histories would further strengthen the suite, but no current late-field
bypass or restoration bug was found.

## Fresh verification and hosted status

| Fresh review check | Result |
| --- | --- |
| Affected committed native tests | 60 per stack, 120 total; zero failures/errors/skips across Chromium/WebKit and 2D/3D |
| Actual axe and reciprocal-panel packets | All 120 pairs valid; raw axe results unchanged |
| Completed focus ledgers | All 64 cover every marked field with rendered finite outlines at least 2px |
| Actual owned CSS fault/restoration packets | All 64 valid, including the accepted 2px boundary |
| Same-identity healthy-then-failing reproduction | All eight histories confirm R146 with correct outline rejection and stale prior bytes/mtime |
| Strict frontend collection | All 128 records closed without errors |
| Strict backend teardown | All four corresponding server logs clean and acknowledge connections=0 |
| Exact notebook inspection cell in both core environments | Real ledgers accepted; 1px and none-style rejected; overflow width and missing identity accepted as described in R147 |
| Frozen implementation source | Both test/notebook hashes match recorded acceptance; 34 canonical runtime blobs unchanged |
| Delivery parity | GitLab and GitHub branch refs both match d2fa3ef |

Raw fresh evidence remains ignored under build/quality/focus-outlines-review-current/
and build/quality/focus-outlines-review-minimum312/, plus the review scripts and
hosted-status/JavaScript logs alongside them. The notebook probes execute its
actual inspection cell, not a full new notebook rerun. The emitted pytest warning
about the installed plugin's class-scoped base_url fixture is retained; no skips
or warning filters were added.

The full implementation core suites, eight actual notebook executions and
416 native/related browser passes remain prior implementation evidence, not fresh
full reruns in this review. Their exact test/notebook source hashes match this
checkout. All 34 canonical Git runtime blobs match the qualified manifest; Windows
working files use CRLF, so canonical blob hashing is distinguished from raw local
working-file hashing. No runtime source was edited for the probes.

The follow-up [Actions run 52193316000](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52193316000)
is for exact source d2fa3ef. At the 2026-12-28T00:24:44+00:00 status check, the JavaScript job
passes with all 934 tests, zero failures/skips; both compatibility and four browser
jobs remain in progress with no reported failure. Completed JavaScript job logs
were retrieved directly through the job-logs API; aggregate run-log retrieval is
not available while the run is active. No final compatibility/browser acceptance
or artifact audit is inferred from this pending run. The green predecessor
52141233978 qualifies its own 3cdb765 source only.

## Rating and practical improvements

Overall rating remains **4.7/5**, an engineering assessment rather than an external
certification. Equally weighted scores remain runtime correctness 4.9,
ownership/recovery 4.9, performance 4.0, maintainability 4.3, tests 4.9,
compatibility 4.8 and release confidence 4.8: **32.6 / 7 = 4.66**, rounded.
The per-field audit is materially better than the old terminal-only audit. The
minor artifact/reader issues and still-pending full qualification do not justify
another increase; no new runtime defect justifies a broad downgrade.

First close R146–R148 with focused regressions and accurate source-qualified
status. Next finish the current full hosted evidence audit. Reduce CI capacity
risk through deterministic balanced sharding while retaining all coverage and
strict cleanup gates; previous browser lanes have approached the 60-minute job
budget. The larger score gains require representative 2D/3D latency and retained-
memory budgets, supported replacements for private integration, and native target
Windows/macOS keyboard/focus, spoken screen-reader and physical GPU qualification.
Qualify additional advertised version combinations or narrow support claims.
The author retains license and release decisions. None of these findings calls
for a new Plotly, Panel or HoloViews workaround.
