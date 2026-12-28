# R149–R151 verification results

Implements the [ordered plan](viewer-r149-r151-plan.md). The upstream candidates
and [retirement register](viewer-upstream-retirement.md) are saved for later;
no external issue/PR is submitted. Validation is in progress. Source-qualified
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
