# R93-R96 implementation and verification plan

Baseline: 1c2721f. Follow the [independent review](viewer-r89-r92-review.md).
Implement each step in order, retain failing regression evidence, verify affected
notebook/native interactions on both supported dependency stacks, then commit and
push each completed step. Preserve public APIs and caller ownership.

| Step | Design and acceptance |
| --- | --- |
| R93 | Cancel a retired generation before inspecting live render dependencies. Describe the per-installation promise ownership invariant; cover retirement before start, active work, repeated replacement, failure and following successful updates. Old/new continuations must settle and only live intent execute. |
| R94 | Separate safe reuse by the same primary parent from independent pending acquisition. Inspect actual Panel container protocols; use stable staged models and native retry where supported, define explicit recoverable rejection for ReactiveHTML reentry rather than patch caller classes. Cover direct Column/Row/Tabs/GridBox/GridSpec retries and FlexBox recovery for both viewer classes; qualify ordinary Accordion mounts separately, with construction-time mutation outside the contract. Test caller edits, failure/cancellation, leases, retries and cleanup. |
| R95 | Bound idempotent viewer camera snapshots while preserving generic relayout ordering. Coalesce only compatible unstarted camera intent within a native-render boundary; merge disjoint absolute camera fields safely. Test burst operation counts, generic barriers, render ordering, mixed axes, rejection and disposal; measure structural retention and matched browser burst timing. |
| R96 | Attempt every viewport restoration/deletion independently and native removal even when retirement fails. Preserve exact later owners, report every failure, permit retry of incomplete cleanup without clobbering successors. Test after-effect/before-effect faults, composed camera/viewport faults, native removal and later lifetimes. |

Use notebooks/viewer_r93_r96_remediation.ipynb with cleared outputs and installed
imports, plus existing lifecycle and signal/camera notebooks. Execute affected
cells on minimum Python 3.12 / Panel 1.11.0 / Param 2.1 / Plotly 5.24 and current
Python 3.15 / Panel 1.11.2 / Param 2.5 / Plotly 7.2. Run the shipped JavaScript
suites and focused Python tests, Chromium/WebKit controls with strict frontend /
backend guards and acknowledged server shutdown. Finish with full Python suites,
notebook source validation and package/import checks. Keep logs/executed copies
under ignored build/, restore task-started containers, and report external gates.

These are fixes to viewer-owned integration logic, not HoloViews fixes: the viewer
uses Panel/Param/Plotly directly. The private Panel viewport/camera boundary is
compatibility code for existing framework behavior; new promise cycles, queue
bounds and incomplete teardown are our defects. R94 includes a generic Panel
parent-publication limitation; retain an upstream-only reproducer and a removal
criterion rather than claiming a Plotly defect or adding global framework patches.
No upstream messages are authorized. Reassess the same seven equally weighted
rating criteria using observed behavior; hosted CI, deployed accessibility/GPU and
full latency qualification remain independent release gates.

## Results

Record changes, red/green evidence, notebook/browser results and limitations here
before each step commit. Do not count diagnostic reproductions as passing tests.

### R93 - complete

A retired callback now returns before reading the live native-promise pointer.
The dependency wait also stops at retirement. Promise identities still distinguish
native work from continuations within a live installation; replacement generations
never inspect successors on their way out. This is a viewer-owned cancellation fix.

The two queued replacement regressions hang/cancel on baseline. Corrected tests
cover three successive retirements, queued axis/camera work, active failure and
following successful intent. All 144 frontend tests pass. Both dependency stacks
pass 93 configuration and 175 focused model cases, execute companion/lifecycle/
signal-camera notebooks, and pass editable plus isolated-wheel package smoke.
Six Chromium and six WebKit checks per stack pass, including actual native-render
replacement, later axes edits, close and independent caller controls. All 51
notebook/template sources validate. Logs: build/quality/r93-*; executed copies:
container build/executed/r93/. No delays, skips or error filters were added.

### R94 capability decision

Tabs and ordinary list/grid containers use their direct native retry protocol.
ReactiveHTML/FlexBox has no equivalent retry handshake. Construction-time reentry
therefore has an explicit recoverable rejection contract; callers can publish the
complete child list before construction, append after construction, or retrigger
objects after the failed construction callback returns. Tabs failure recovery
removes and readds the failed item so its caller-owned tab caches are released.
Accordion creates an intermediate Card and is not qualified for construction-time
parent mutation; assemble its contents before construction or edit afterwards.
Test that retry builds
both children, preserves caller controls, and drains failed acquisitions. Do not
claim transparent support for this special reentrant FlexBox history or add a
private override of caller containers to emulate missing upstream support.

R94 validation also reproduced a minimum Bokeh 3.10.0 GridBox parent_style error
with a GUI in GridSpec. Bokeh 3.10.2 already fixes the missing-child layout case
(PR 15536). Raise only that patch floor and minimum constraint, retain the failing
logs, and repeat both-stack verification rather than adding a grid-view override.

### R94 - complete within the documented container contract

Same-primary-parent reentry reuses only its staged public model and existing
lease. Independent pending parents still fail. Container snapshots include nested
property values. Direct native-retry parents retain current caller contents.
ReactiveHTML reentry poisons/rolls back its primary attempt even if a nested caller
catches the first error; an explicit later objects retry rebuilds both children.
No caller class, native-view method or global prototype was patched. Transparent
FlexBox reentry and Accordion/Card construction-time mutation are not claimed.

Thirty-four added model cases cover both viewer classes, five direct container
protocols, success/error/cancellation, FlexBox rejection including swallowed nested
errors, retry, caller subscriptions, leases and cleanup. Ten of those histories
fail on baseline; exploratory Accordion failures are retained and documented as
an unsupported construction-time history rather than hidden by skips. Final
both-stack checks pass 93 configuration / 209 focused model tests, companion,
lifecycle and signal/camera notebook execution, and fresh source/isolated-wheel
smoke. The expanded companion also executes real Tabs/FlexBox bootstrap/retry
histories. Each stack passes 23 Chromium and 23 WebKit checks with strict frontend
and backend guards, including ten new live container/caller cases. All 51 source
notebooks/templates validate; local compatibility-policy tests pass (7 cases).

The first browser fixture used an ARIA role on unmodified caller Tabs, which do
not expose that role; a native .bk-tab selector now performs the real click.
Minimum-stack GridSpec GUI teardown then consistently exposed Bokeh 3.10.0's
missing-child parent_style exception. Requiring the upstream 3.10.2 patch fixes it;
all other minimum direct versions are unchanged. Logs r94-red/local/recheck and
r94-final-current/minimum retain both failures and final passing evidence.
Existing deprecation warnings remain visible; no production/test error filter or
failure skip was added. Executed copies: container build/executed/r94-final/.

### R95 - complete

Only owned GUI camera snapshots opt in to coalescing. A fixed whitelist of finite
scalar camera/revision fields protects generic relayout semantics, even for an
invalid opt-in. Adjacent unstarted compatible intent merges into one result
promise/payload map, respecting native-render, viewport and generic-operation
boundaries. Linked FigureWidget delivery still delegates to Panel.

The two structural queue regressions and Python opt-in regression fail on the
pre-R95 implementation. All 154 frontend tests pass, covering fixed pending
identities, disjoint field merges, generic/nested/nonfinite payloads, native and
viewport barriers, active rejection/recovery, replacement and cancellation.
Both stacks pass 93 configuration / 210 focused model checks, execute companion,
lifecycle and signal/camera notebooks, and pass fresh source/isolated-wheel smoke.
Final companion cells execute the opt-in and generic contracts. Nine Chromium
and nine WebKit checks per stack pass, including a real held 3D render, ten actual
camera-widget updates, one final relayout, both shared scenes, slider state and
caller controls after close. All 51 notebook/template sources validate.

The initial burst fixture used half-step programmatic values; the native slider
rounded its displayed value while the backend retained that value. The corrected
workload respects the native 0.1 step; no production rounding change or wait was
introduced. Original failure logs remain. Matched five-pair timing runs on both
stacks/engines show ten-to-one camera work and lower median drain time in all
four jobs; see [methodology and results](viewer-performance.md#r95-bounded-camera-snapshots-2026-12-19).
This does not establish total heap bytes or the full viewer p95 target. Logs:
r95-red/python-red/all-js/current/minimum/final-* and r95-burst-* under build/quality/;
executed copies in container build/executed/r95/ and r95-final/.


### R96 validation-driven compatibility correction

The first direct-remove fault probe left the removed view registered with its
native parent. The revised probe lets native parent publication own removal and
registry deletion, handles only exact injected Error instances, verifies their
aggregate, retries incomplete viewport stages, and explicitly finishes a deliberately
failed native purge. All unrelated exceptions remain fatal through context closure.

That valid parent history still exposed queued Panel style/resize callbacks calling
Plotly after purge: native remove leaves _rendered true, while resize_layout uses
it as the live-render guard. Owned terminal removal now clears that native flag
in a separate independently attempted stage before the saved native delegate.
Live adapter retirement/replacement does not change it. No resize wrapper, delay,
prototype patch or production error filter is added. Remove this compatibility
assignment only after upstream native removal passes the same browser histories.
The isolated eight-case fault matrix passes in WebKit on both stacks with this
correction; final combined native coverage is recorded below after completion.

Fresh Panel-only reproduction on both supported endpoints still reports two
Python children / one native child for generic reentrant Markdown construction.
Source and output are retained as build/quality/r94-panel-only-reproducer.py in the
containers and r94-panel-only-{current,minimum}.log locally. It imports no
alg_graphs, Plotly or HoloViews code. No upstream issue/message was sent.


### R96 - complete

Viewport retirement distinguishes stopped work from completed cleanup. It clears
all queued payloads, releases an active viewport-setting flag, attempts every
independent restoration/message stage, preserves exact later owners, and retains
the exact disposer when another stage needs retry. Native removal and terminal
render-state invalidation are independent attempts; all failures remain visible.
Live replacement keeps the native rendered state, and cannot be clobbered by a
retired disposer. No native resize method or caller prototype is wrapped.

Fourteen desired-behavior regressions fail against the pre-R96 shipped asset;
one additional ownership control already passes and protects the new retry path.
All 169 shipped frontend tests pass with zero skips. Full Python suites pass
2,016 cases per dependency stack during R96 validation. After the final JS-only
terminal-state refinement, both stacks reexecute companion/lifecycle/signal-camera
notebooks, fresh editable/isolated-wheel smoke and the complete 35-case selected
Chromium/WebKit jobs. All four final native jobs pass, with strict frontend and
backend guards through context closure and acknowledged server shutdown. These
are selected affected cases, not all 366 browser cases. All 51 notebook/template
sources validate. Existing deprecation warnings remain visible.

The native fault tests use real parent-driven removal, both dimensions, camera /
viewport / native-removal error combinations, exact injected Error identities,
verified error aggregation, retry and independent caller edits after final close.
A deliberately failed native purge needs an explicit caller recovery attempt;
the adapter promises an attempt and observable failure, not fabricated native
success. Before/after-effect setter/deletion failures and later lifetimes also
run against the shipped JavaScript. The additional active-axis retirement case
closes the stale setting-flag gap during replacement.

Raw evidence: r96-red-final.log (92 cases, 14 expected failures against the prior
asset), r96-all-js.log, r96-{current,minimum}.log (full Python and initial probes),
r96-native-parent-*, r96-render-state-* and r96-final-{current,minimum}.log. Initial
WebKit failures remain recorded. Final executed notebooks are under container
build/executed/r96-final/. Full Python was not repeated after the JS-only resize
invalidation; final shipped-JS, notebook, package and native checks cover that
refinement directly. Nothing was skipped or weakened to obtain the final pass.
