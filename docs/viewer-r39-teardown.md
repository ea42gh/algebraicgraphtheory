# R39: parent-owned slider teardown

The minimum supported browser stack failed the repeated close/memory benchmark
with Bokeh unknown-reference errors. A WebSocket trace identifies the reference
as the hidden slider service wrapper, not the Plotly trace or a signal array.
The parent row's child-removal patch arrives before a redundant wrapper.children
patch emitted by the service cleanup. Bokeh 3.5 cannot resolve that detached
wrapper. The original two-dimension repeated-close driver reproduces the failure;
a timing-only run without its memory/close observations did not establish safety.

The parent now owns removal of the service wrapper. Cleanup stops the initializer,
unsubscribes owned callbacks and drops per-root caches, without issuing a second
child-removal patch. The existing frontend remove/dispose hooks remain intact.
No timer, retry, skip, session lifetime or error assertion changed. No document,
caller-owned parent, sibling viewer or application subscription is cleared.

Two new 2D/3D regressions observe the wrapper directly: close twice, require no
child mutation, and verify disposed initialization and empty subscription/model/
root ledgers. Both fail on the baseline. Existing independent-mount tests check
that releasing one root preserves the surviving root. The cumulative quality
notebook includes the same ownership check, with cleared source outputs.

## Verification

Final endpoint, notebook, browser and package results are recorded below.


Windows Python 3.14 and both pinned dependency endpoints pass all 1,507 Python
tests; all 50 shipped JavaScript tests pass. Both endpoints pass fresh source/wheel
builds and isolated editable/wheel imports, shipped assets, 2D/3D models/settings
and cleanup smoke. The running course project kernel executes the updated quality
notebook successfully without restarting existing kernels. The original failing
minimum-stack memory/close browser regression now passes unchanged.


Both stacks pass all 35 notebook/template checks and all 136 Chromium browser
cases, including the unchanged repeated close/memory driver, dynamic remount,
independent parent/sibling and camera histories. Minimum: 136 passed in 465.75 s;
current: 136 passed in 408.40 s. No browser case was skipped or relaxed. Raw
reports and the failing baseline/patch trace remain ignored under build/quality
and the endpoint containers' /work/build directories. Hosted CI quota is a
separate existing release gate; this fix does not change it.
