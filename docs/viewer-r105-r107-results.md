# R105–R107 results

Baseline: 2384bac. See [the ordered plan](viewer-r105-r107-plan.md) and [the companion notebook](../notebooks/viewer_r105_r107_remediation.ipynb). Raw execution logs, browser lifecycle records, built packages and executed notebooks remain under ignored build/quality and build/executed.

## R105: native viewport publication

Native publication now owns a detached echo snapshot and restores its setting flag in a finally scope. Native and adapter writers share identity-based flag leases: a finishing older writer cannot clear a later owner. Distinct synchronous observer intent enters the existing serialized update queue. The native policy factory owns a cancellable leading/latest-trailing throttle; reconfiguration, abort and terminal removal invalidate callbacks as well as cancelling pending timers. Adapter replacement does not retire the native view publisher.

This is a local replacement of Panel's private viewport publisher factory. It addresses its missing exception-safe restoration and cancellation, while the exact-echo/intent protocol belongs to this viewer. It does not patch Plotly or HoloViews. No dependency floor, batching or public API changed. The private contract is documented in [the boundary inventory](viewer-panel-boundary.md).

Eight new shipped-source cases cover all three policies, exact observer error/accepted-intent recovery, timer cancellation, latest trailing delivery, factory reconfiguration and native abort. The initial four cases fail on the previous implementation. Thirteen native browser cases use actual Plotly relayout, Model observers and public close; timer instrumentation records physical cancellation and checks a released callback without sleeping.


R105 verification: 275 shipped frontend tests pass. Each stack passes 93 browser
configuration and 224 focused ownership/model checks, executes companion/lifecycle/
signal notebooks, and passes fresh source/isolated-wheel smoke. Initial browser
runs pass 54 cases per engine/stack; after writer leases and expanded native
histories, final-source runs pass 22 affected cases per engine/stack (88 passes).
All 54 source notebooks/templates validate and all 34 installed source/asset hashes
match on both endpoints. Strict browser recorders report no unexpected errors and
owned servers complete shutdown. Existing warnings remain visible. Evidence:
build/quality/r105-*. Interim assessment: about 4.0/5, with R106/R107 still open.


## R106: viewport cleanup attempt ownership

Viewport cleanup now owns an in-progress try/finally scope. A synchronous nested
request joins the outer attempt instead of recursively restoring the same binding.
Failure releases that scope for later retry; independent stages and identity
checks still preserve errors and later owners. This aligns the viewport disposal
phase with the camera protocol; R107 will share acquisition/release machinery for
the viewport and native installers, whose lifetimes remain distinct.

All eighteen new shipped-source cases fail on d10bdff and pass with the correction.
They cover both dimensions, update/remove restoration, submit/helper deletion, before/after-effect failures,
retry and saved retired handles preserving successors. Six native browser cases
use uncapped synchronous setter interposition in 2D/3D, then refresh and public
close with a surviving independent caller.


R106 verification: all 293 frontend tests pass. Both stacks execute all three
notebooks and pass fresh source/isolated-wheel smoke. All 34 installed hashes and
wheel/source bytes match (the wheel was rebuilt after a formatting-only edit).
Chromium and WebKit each pass 37 affected cases per stack (148 passes), with strict
error and server-shutdown checks intact. Evidence: build/quality/r106-*. Interim
assessment remains about 4.0/5; transactional installation is the remaining finding.
