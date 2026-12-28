# R149–R151 verification results

Implements the [ordered plan](viewer-r149-r151-plan.md). The upstream candidates
and [retirement register](viewer-upstream-retirement.md) are saved for later;
no external issue/PR is submitted. Local validation is complete; full final-source hosted qualification is pending. Source-qualified
completed checks, local selections and pending hosted handoffs remain separate.


## R149 — atomic rename is publication commitment

Verified step commit: 85dbbdd.

The contract now states that precommit failures invalidate the old success, while
a successful atomic rename commits the completed native traversal. A later
provider error propagates without rolling back that committed ledger. No retry,
exception swallowing or broad file deletion is introduced. This is clarification
of existing correct commit behavior, not a claim of a newly reproduced OS fault.

The native regression adds an effect-then-raise history and checks the exact owned
temporary payload and file identity, unrelated evidence, cleanup and subsequent
healthy recovery. Both pinned stacks pass **76 cases each** across both native
engines/dimensions: 152 positive frontend records close without errors, and both
owned server logs are clean and acknowledge connections=0. All **96 completed
ledgers**, **64 outline fault/restoration packets** and **32 publication/freshness
histories** pass inspection. Existing precommit failure checks remain.

The new history characterizes existing behavior rather than pretending it failed
on the old implementation. Two isolated contradictory policies establish
sensitivity: rollback after the rename and swallowing the provider error. Both
policies fail all four after-effect histories per stack: **16 intended failures**,
zero errors/skips, with clean frontend/backend teardown in each isolated run.
No injected failure is counted as a passing viewer regression.

Both core-only reader/entrypoint selections pass 63 cases. The full companion passes twice per stack in actual guarded core kernels:
portable default and explicit inspection of 48 fresh native ledgers each, then
idempotent close. All four executions and both 64-source inventories pass. Generated proof stays ignored
under build/quality/r149-* and build/executed/r149-*.


## R150 — supported Panel owns nested trace extraction

Removed the local recursive trace-container helper and its wrapper assignment.
The local pane still deep-copies layout and retains NaN/dtype-aware source
equality. Behavior tests now require unchanged figure export, original numeric
buffer identity, safe nested marker/object-list extraction and independently
mutable snapshot layout, rather than an extra detached trace representation before
supported extraction runs. No new compatibility shim is introduced.

Focused extraction/equality tests pass fourteen cases on each stack. An initial
fixture assumed Plotly 7 exports would remain raw arrays after JSON conversion;
its wire encoding made that assertion inappropriate. The corrected test compares
unchanged canonical exports while directly asserting numeric buffer identity
before export. This was an oracle refinement, not a viewer failure hidden by a
skip. Destructive-extraction controls fail all three ownership cases per stack
(six intended failures total, zero errors/skips), protecting against an upstream
ownership regression after local-copy retirement.

All 934 shipped JavaScript tests pass on Node 25.2.1, with zero failures/skips.
Full dual-stack Python/native/notebook results and the matched preparation
measurement are recorded before this step is committed.


R150 verification also exposed a pre-existing public camera-Param projection gap.
Both original-copy and retired-copy paths let the old R20 scenario pass with a
2.2 radius after its setup commanded 4.0. A strict target probe and the stronger
visible/native seed check made the missing control projection explicit. Four new
unit regressions (three scalar fields and caller observer failure/recovery) fail
on the original GUI and pass after projecting through the existing owned-control
helper. No new framework hook is added. The native scenario keeps two rapid key
steps but now establishes visible/native 4.0 and requires 4.2 through style refresh.
All eight focused corrected native cases pass; full matrices are rerun because
this small GUI correction changes runtime projection behavior.

The first broad native attempt is retained: minimum 100 passes, current 99 passes
and one WebKit R20 timeout. Subsequent isolated original/retired probes and the
strict target/seed failures are diagnostic evidence, not substituted as broad
acceptance. Final rerun results supersede acceptance only after their full checks.

The preceding 7afa358 Actions run finished with both WebKit jobs cancelled for the
annotated maximum execution time of one hour. Chromium and core/JavaScript jobs
pass. R151 addresses that demonstrated capacity blocker with complete deterministic
shards; it does not raise timeouts or count partial WebKit artifacts as passing.


Final R150 acceptance: both full Python suites pass **2,599 cases per stack**,
with zero failures/errors/skips. Both complete corrected native matrices pass
**100 cases per stack**; all 200 frontend records close cleanly and both owned
server logs acknowledge connections=0 without errors. Their 96 completed focus
ledgers, 64 outline fault packets and 32 publication/freshness histories validate.
The broader matrix also edits actual styles/palettes/signals and verifies native
camera geometry after drag, explicit commands and subsequent redraw. Four full
companion executions pass in the actual core-only kernels (default and 48 fresh
native ledgers per stack), including idempotent close; both 64-source inventories
pass. The initial failed/timing-probe attempts remain distinct from final acceptance.

### Matched serialization-preparation measurement

The before class uses the exact pre-retirement wrapper/helper; the retired class
uses current code, with the same supported extraction. Both share the same fixed
1,000-node/2,000-edge graph (graph seed 19, layout seed 23), arrays and layout.
Ten warmups precede 101 alternating paired repetitions per dimension. Peak Python
traced allocation is the median of five separate samples; timing is measured
without tracing and without concurrent heavy local work. Wire payload equality,
original export and numeric buffer identity are checked. Raw scripts/source
snapshot/results remain under ignored build/quality/r150-serialization-*.

| Pinned stack / dimension | Before median, microseconds | Retired median, microseconds | Before / retired peak traced bytes |
| --- | ---: | ---: | ---: |
| Panel 1.11.0 / 2D | 376.124 | 226.124 | 89,448 / 53,744 |
| Panel 1.11.0 / 3D | 388.181 | 246.560 | 92,272 / 56,568 |
| Panel 1.11.2 / 2D | 401.873 | 202.521 | 87,568 / 51,864 |
| Panel 1.11.2 / 3D | 307.255 | 159.605 | 90,104 / 54,400 |

This scope is wrapper preparation plus nested array extraction: roughly 36–50%
less measured time and 35,704 fewer peak traced bytes in these samples. It excludes
Bokeh publication, transport and browser/GPU rendering, and is not a claim that
overall viewer update latency or retained browser memory improved by that amount.


## Follow-up hosted runs checked

[52193316000](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52193316000)
completed all seven jobs successfully for d2fa3ef. Its independently audited
artifacts contain 2,532 Python tests and 63 executed notebooks per stack, source
and isolated-wheel smoke, 34 matching runtime assets, 958 browser passes in each
of four lanes (3,832 total), clean closed frontend records, clean acknowledged
backend shutdown and 934 JavaScript passes.

[52198136803](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52198136803)
finished cancelled for 7afa358: both WebKit jobs exceeded the 60-minute job limit.
The job annotations explicitly report that limit; neither lane qualifies as a
completed browser run. Both compatibility jobs passed (2,593 Python tests and
63 executed notebooks each, audited package/asset evidence), both Chromium jobs
passed (964 cases each, no failures/errors/skips, 1,928 closed clean frontend
records, three clean acknowledged retained log files per lane), and JavaScript
passed 934. Earlier in-progress review text is historical, not its final status.

## R151 — refreshed current endpoint and bounded CI work

The new current endpoint is a clean root resolution in separate core/browser
venvs within the existing pinned Python 3.15.3 container. Core dependencies are
Panel 1.12.0, Param 2.6.0, Plotly 7.3.0, Bokeh 3.10.2, NumPy 2.5.5, SciPy 1.18.1
and NetworkX 3.7. Registry versions and the official image digest were checked.
The core freeze excludes optional browser tooling; the browser venv combines it
with the separate browser constraints. The minimum snapshot remains unchanged:
Python 3.12.16, Panel 1.11.0, Param 2.1.0, Plotly 5.24.0 and Bokeh 3.10.2.
All four final core/browser environments pass pip check.

### Compatibility correction discovered by qualification

Initial current qualification had 14 Python failures and the decorated-callback
notebook failed: Panel 1.12 removed the old wrapper factories and now owns
reference-counted notebook dispatchers per root. Restoring our legacy callback
snapshot after its cleanup resurrected released wrappers. Current cleanup now
delegates to that upstream ownership protocol; late callbacks enter the existing
root ledgers, and exact disconnect identifies only actual ledger objects. No
private upstream callback class or global monkey patch is imported. Panel 1.11
keeps the original snapshot/traceable-wrapper adapter in an isolated legacy class.
Protocol selection uses the new release hook, not a version comparison.

Existing decorator/order/disconnect/unhashable observer cases still enforce caller
identity. Retention and nested ownership checks now use real notebook mounts,
instead of removed private factories. Caller wrappers in the metadata-copy test
retain an explicit valid Bokeh callback signature: the upstream callable object
has a generic signature. Two new one/two-root late-registration regressions prove
exact disconnect, repeated cleanup, surviving caller execution and empty roots.
An intermediate development selector matched the older wrap hook too broadly;
minimum regression checks exposed this and it was corrected to the release
protocol. Failed development checks remain ignored evidence, not acceptance.

### CI capacity and regression protection

Both pipelines now partition each endpoint/engine into two deterministic balanced
shards. Eight browser jobs plus two compatibility jobs, JavaScript and a coverage
job make twelve. The GitHub browser budget stays 60 minutes. Every browser command
retains its complete inventory and all frontend/backend failure/cleanup checks;
there are no retries, compatibility skips, relaxed assertions or timeout increases.
The coverage job merges eight metadata-only artifacts using a commit-pinned
read-only download action. It rejects missing/extra receipts, wrong source/lane,
failed/incomplete invocations, skipped/duplicate/missing calls, inconsistent
inventories and an incomplete or overlapping union. Collection starts by
invalidating earlier completion; collection-only can never claim execution.

The 36 new shard regression cases include 14 deliberately malformed coverage
histories. Endpoint and CI-structure cases failed against the old snapshot and
unsharded pipeline, then pass the implementation. GitLab CI lint is valid without
warnings; actionlint passes. Full collection on both engines/stacks contains
966 cases per lane, partitioned into 483 + 483 with a complete disjoint union.
Real reduced two-case native selections were run through both shards in all four
lanes: eight successful invocations, clean closed frontend records and clean
acknowledged shutdowns. Their merged receipts pass the actual coverage CLI. This
is mechanism integration for two cases per lane, not 966-case runtime coverage.

### Final local acceptance

Local execution uses Linux aarch64 containers and headless Chromium/WebKit/WPE;
it does not substitute for the pending hosted Ubuntu matrix or physical hardware.
All 63 notebook source hashes match canonical LF source on both stacks. Runtime,
test, constraint and workflow files are frozen in a recorded source manifest.
Generated evidence stays under ignored build/quality/r151-* and
build/executed/r151-*. No generated notebook output is committed.

Both synchronized final suites pass **2,639 tests per stack**, with zero
failures/errors/skips. Both affected native selections pass **100 cases per
stack** across Chromium/WebKit and 2D/3D: 200 frontend records close without
errors, both owned servers acknowledge connections=0 with clean logs, 96 focus
ledgers, 64 outline fault/restoration packets and 32 publication/freshness
histories validate. Each stack executes all 63 notebooks plus the full companion
with 48 actual native ledgers: **64 full executions per stack**. Core-only kernel
identity and absence of optional browser tooling are asserted. Both 64-source
notebook inventories pass. Documentation checks add three Python and four native
navigation cases per stack, all passing with clean closed frontend records.

Fresh source/sdist/wheel builds and isolated installed-wheel smoke pass on both
endpoints; core versions agree between editable and wheel environments. Every
one of the 34 runtime files and the 4,611-byte README matches the distributions.
All 934 shipped JavaScript tests pass, zero failures/skips. No failed attempt is
included in those positive counts.

The ordered commits are handed off on codex/viewer-r149-r151 through canonical
GitLab and its native GitHub mirror. Inspect the new
[branch Actions run](https://github.com/ea42gh/algebraicgraphtheory/actions?query=branch%3Acodex%2Fviewer-r149-r151)
for the exact pushed head. The twelve-job final-source matrix is **pending**;
local affected selections and predecessor runs do not establish its completion. One minimum full-suite attempt had two contributor-link failures
because its referenced results document was copied after those tests had run;
the actual source links and subsequent Python/native navigation checks pass.
The final full suites are rerun with all final files present. Earlier failure
logs remain separate; no failed invocation is described as green.

### Remaining limits and rating

One initial current-stack native run had 99 passes and a 2D-to-3D WebKit rapid
camera-step timeout at the unchanged 4.2 target. A diagnostic isolated run passed
both dimensions; the earlier timeout is retained. The callback correction is
independent and does not establish a cause or fix for that timing failure. No
retry, delay, enlarged timeout or weakened target was added to the test. Treat
its root cause as an open reliability investigation even if later runs pass.

The scoped R150 preparation measurements support retiring the redundant copy;
they do not establish end-to-end rendering or retained GPU-memory budgets. Other
private adapters still need their documented upstream/public-API and behavior
parity gates. Full final-source hosted shards remain a distinct release gate.
Native Windows/macOS focus, spoken screen readers and physical GPU lifecycle
qualification remain open; the author retains license/release decisions.

The reassessed rating is **4.6/5**, conditional on the verified Linux endpoints,
not blanket version/platform certification. Runtime 4.8, ownership/recovery 4.9,
performance 4.0, maintainability 4.3, tests 4.8, compatibility 4.8 and release
confidence 4.5 sum to **32.1 / 7 = 4.59**. Retirement reduces redundant work and
fresh qualification catches a real upstream boundary change, but the observed
unexplained timeout and pending full hosted qualification prevent an increased
rating. To improve: diagnose that camera history with command/commit receipts,
audit the complete new hosted matrix, retire remaining private hooks through the
saved public-API/upstream paths, and establish representative latency/memory and
native OS/AT/GPU evidence. Saved PR possibilities remain deferred.
