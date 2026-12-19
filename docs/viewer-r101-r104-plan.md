# R101-R104 implementation plan

Baseline: 11be749. Address the [independent review](viewer-r97-r100-review.md)
in order. Each step gets failing shipped-source regressions, native browser
checks on both pinned endpoints, companion/lifecycle/signal notebook execution,
fresh package smoke, a documented result, and its own commit/push before the
next implementation. Keep generated evidence under ignored build/.

| Step | Implementation and acceptance |
| --- | --- |
| R101 | Track exact active native pending-array leases while delegating unchanged to Panel. Terminal intent or Bokeh abort cancels remaining entries, including a drain already awaiting a Plotly operation. Preserve native ordering, restyle batching, live results and exact rejection identity. No global Plotly interception or native queue fork. Cover ordered insertions, restyles/mixed batches, public close and native abort in 2D/3D. |
| R102 | Identify the exact owned viewport publication while suppressing self-echoes. Accept distinct synchronous observer intent in the same generation, preserving replacement semantics and later flag ownership. Cover changed/already-applied native ranges, nested observer intents, convergence and recovery. |
| R103 | Make camera setup transactional. Publish cleanup ownership before externally observable acquisition, track attempted stages before effects, defer cleanup requested during an unfinished installation until the acquisition unwinds, and roll back on failure. Preserve original and rollback errors; retain incomplete cleanup for retry. Cover before/after-effect registration and binding failures, rollback failure, cancellation, retry and post-close inertness. |
| R104 | Distinguish cleanup in progress from incomplete cleanup available for later retry. Reentrant calls join/defer to the outer attempt, while independent stages still run and errors remain observable. Cover each cleanup stage, before/after-effect errors, framework/native removal, later owners and recovery. |

Use notebooks/viewer_r101_r104_remediation.ipynb with explicit node order, seeded
or deterministic inputs, installed imports, cleared outputs and Python metadata.
Execute it plus viewer_step6_lifecycle and viewer_step3_signals on Python 3.12 /
Panel 1.11.0 / Param 2.1 / Plotly 5.24 / Bokeh 3.10.2 and Python 3.15 /
Panel 1.11.2 / Param 2.5 / Plotly 7.2 / Bokeh 3.10.2. Run focused Python checks,
shipped JS, Chromium/WebKit interactions and isolated source/wheel smoke at each
step. Finish with full Python suites, combined browser coverage, source notebook
checks, installed-source fingerprints and hosted CI recheck. Preserve unrelated
main-checkout edits and restore review-started compatibility containers.

The drain returns one cleanup continuation; returning the original promise after
attaching a handled-and-discarded rejection observer would hide ignored failures.
Other native guards retain exact original results.

Native pending-array cancellation is a private compatibility contract: Panel
synchronously detaches the array then consults its length between awaited
operations. Keep this assumption explicit and qualify both endpoints. Prefer an
upstream abort-aware contract when available. Camera acquisition and disposal
are separate phases; no new dependency floor is planned for viewer-owned bugs.
Do not weaken strict browser error recording, introduce production error filters,
forced clicks, gesture sleeps, dependency forks or global method patches.

Reassess the same seven equally weighted rating criteria after all four steps.
Hosted quota, deployed OS/AT/physical-GPU and full p95/retained-memory gates remain
separate from local passing checks. Test counts alone do not qualify those gates.

## Per-step results

Record red/green evidence, native behavior, limitations and commit before push.

### R101 - complete

One native-view abort listener and exact active pending-array leases cancel later
entries in an already-entered native drain. Panel still performs its own ordering
and restyle batching; no native loop was copied or global Plotly method changed.
Adapter retirement preserves native leases until real terminal intent or abort.
A drain returns one finally continuation so its exact error remains observable
when ignored. Other native guards preserve original results. An initial handled-
and-discarded cleanup observer was rejected before commit because it could hide
an ignored failure; explicit subprocess and native negative controls cover this.

Six new cancellation histories fail against the baseline; live/rejection controls
remain valid. All 209 shipped frontend tests pass. Both endpoints pass 93 browser
configuration and 210 focused Python checks, execute the three notebooks, and pass
fresh source/isolated-wheel smoke. Final Chromium/WebKit jobs pass 34 cases per
stack/engine, including 12 active relayout/restyle/mixed drains in 2D/3D, native
removal after adapter retirement, two ignored-failure/recovery controls, close,
camera/dimension and caller-ownership controls. All 53 notebook/template sources
validate. Evidence: build/quality/r101-*; executed copies: build/executed/r101/.
The final notebook/package/browser pass followed the rejection-observability
correction. Private native-array/abort assumptions remain explicit compatibility
debt; an already-issued Plotly operation may still finish.

### R102 - complete

A detached snapshot identifies only the exact owned publication echo. Distinct
same-generation observer requests, including nested/in-place updates, serialize
and converge without replacing the adapter. Eight new shipped-source histories
fail against R101; all 217 frontend cases now pass.

Strict native recording also exposed an unguarded GUI-owned producer: the hidden
prewarm pane was a plain Panel Plotly pane. Deterministic 2D/3D post-close tests
reproduced its native resize failure. It now uses the existing owned pane and an
explicit close, rather than a separate native patch or error filter. Construction
fixtures target the exact intended pane; 12 additional prewarm parent-publication
cases preserve earlier-phase ownership/error/cancellation coverage. Two new model
checks verify hidden renderer disposal. Initial fixture assumptions and runtime
failures remain in the logs; no skips were added.

Both full Python suites pass 2,030 tests, and final focused checks pass 93 browser
configuration / 224 model tests per stack. All three notebooks execute and fresh
source/isolated-wheel smoke passes. Final Chromium/WebKit jobs pass 39 cases per
stack/engine, including four new same-adapter observers and two prewarm terminal
checks. All 53 source notebooks/templates validate. Evidence: build/quality/
r102-{red*,mutation-red,prewarm*,full*,complete*} and build/executed/r102-complete/.
The main-pane callback/echo fix adds no native method override. Hidden prewarming
retains its behavior through the shared lifecycle component; its small added
wrapper/initializer cost is not a new full latency or GPU-memory qualification.

### R103 - complete

Camera setup publishes its disposer before acquiring observable resources. It
records each attempted acquisition before provider effects, defers retirement
requested inside an acquisition until that call unwinds, and rolls back failures.
Only acquired stages are released; incomplete rollback retains inert ownership
and blocks replacement. Exact original and rollback errors are preserved together.
No new native method override or dependency floor was added.

Twenty-six new shipped-source counterexamples fail against R102; two additional
setup controls remain valid. All 245 frontend tests pass. Both endpoints pass
93 configuration / 224 focused Python checks, execute companion/lifecycle/signal
notebooks, and pass fresh source/isolated-wheel smoke. Chromium and WebKit each
pass 51 cases per stack, including 16 before/after-effect registration failure or
installation-retirement histories and two aggregate rollback/retry histories in
2D/3D. Old callbacks remain inert, fresh camera capture/style edits work, hidden
prewarm cleanup and independent caller controls survive public close. All 53
source notebooks/templates validate. Evidence: build/quality/r103-* and
build/executed/r103/. Cleanup reentrancy after installation remains R104's next
step; deferred acquisition retirement does not pretend a still-running provider
has already returned or completed cleanup.

### R104 - complete

An explicit cleanup-attempt scope prevents recursive provider stages. Nested
requests defer to the outer attempt; a finally block releases the scope even
on error so later retry remains possible. Independent stages and exact error
reporting are unchanged. Identity-checked completed effects preserve replacement
owners, including a lifetime installed reentrantly during metadata release.

Twenty-one new bounded recursion counterexamples fail against R103; an additional
replacement-owner control remains valid. All 267 frontend tests pass. Both final
full Python suites pass 2,030 tests; focused verification passes 93 configuration
and 224 model checks per stack. All three notebooks execute, all 53 source
notebooks/templates validate, and fresh source/isolated-wheel smoke passes. Final
Chromium/WebKit jobs each pass 89 combined cases per stack (341 other browser cases
deselected), including eight new explicit/framework reentrant cleanup and retry
histories in 2D/3D, plus the earlier installation, native drain, viewport, prewarm,
cleanup failure and surviving-caller controls. Strict recording stays active
through context close and acknowledged backend shutdown.

All 34 installed Python/JS sources and fresh wheel entries match the checkout on
both endpoints, with pinned native array-contract fingerprints retained. Evidence:
build/quality/r104-*, r101-r104-{source-versions,wheel-fingerprints,panel-*}, and
build/executed/r104/. The [final results](viewer-r101-r104-results.md) record commits,
rating, hosted execution status and remaining release gates. No dependency floor
or additional native method override was added by this cleanup correction.
