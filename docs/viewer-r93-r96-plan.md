# R93-R96 implementation and verification plan

Baseline: 1c2721f. Follow the [independent review](viewer-r89-r92-review.md).
Implement each step in order, retain failing regression evidence, verify affected
notebook/native interactions on both supported dependency stacks, then commit and
push each completed step. Preserve public APIs and caller ownership.

| Step | Design and acceptance |
| --- | --- |
| R93 | Cancel a retired generation before inspecting live render dependencies. Describe the per-installation promise ownership invariant; cover retirement before start, active work, repeated replacement, failure and following successful updates. Old/new continuations must settle and only live intent execute. |
| R94 | Separate safe reuse by the same primary parent from independent pending acquisition. Inspect actual Panel container protocols; use stable staged models and native retry where supported, explicitly reconcile ReactiveHTML contents without global class patches. Cover both viewer classes in Column/Row/Tabs/FlexBox/GridBox/GridSpec/Accordion, caller edits, failure/cancellation, leases, retries and cleanup. |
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

Tabs/Accordion and ordinary list/grid containers use their native retry protocol.
ReactiveHTML/FlexBox has no equivalent retry handshake. Construction-time reentry
therefore has an explicit recoverable rejection contract; callers can publish the
complete child list before construction, append after construction, or retrigger
objects after the failed construction callback returns. Test that retry builds
both children, preserves caller controls, and drains failed acquisitions. Do not
claim transparent support for this special reentrant FlexBox history or add a
private override of caller containers to emulate missing upstream support.
