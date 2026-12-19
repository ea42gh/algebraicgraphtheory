# R89-R92 implementation plan

Baseline: dc91f00. Follow the [R86-R88 review](viewer-r86-r88-review.md).
Implement and push each step in order, retaining failing regressions, both-stack
notebook/native evidence and independent error reporting. Keep Python >=3.12 /
Panel >=1.11, installed imports, caller ownership and the retired legacy queue.

| Step | Design and acceptance |
| --- | --- |
| R89 | Publish the stable pane wrapper at the superclass model-link boundary, before observable linking/bootstrap. Detect parent child-list publication during a new acquisition and use Panel's native RerenderError handshake after successful commitment to reconcile fresh parent contents. No caller-container/global prototype interception. Cover standalone/GUI, prior roots, linking/bootstrap, success/error/cancellation, live caller controls, retry and final cleanup. |
| R90 | Define a per-view latest-viewport contract across relayout/render overlap. First assess Panel's native update path; retain at most the latest pending viewport if an adapter is necessary. Serialize operations, reconcile after render/relayout completion, retain observable failures, and cancel owned work on disposal. Test overlapping requests, rejection/recovery, render overlap and disposal. |
| R91 | Make dimensional behavior depend on the current layout rather than the first render. Keep scene handling simple, retain native view identities, and cover repeated 3D/2D cycles, two shared parents, axes updates, camera controls and cleanup. |
| R92 | Restore camera methods only while still owned; test camera and viewport lifetimes together, later caller replacements/delegates, repeated retirement, independent cleanup failures and listener/frame removal. |

For each step add a cleared section to notebooks/viewer_r89_r92_remediation.ipynb
and execute it on minimum Python 3.12.16 / Panel 1.11.0 / Param 2.1 / Plotly 5.24
and current Python 3.15.3 / Panel 1.11.2 / Param 2.5 / Plotly 7.2 containers.
Repeat lifecycle and signal/camera notebooks, relevant Python/shipped-JavaScript
regressions, Chromium/WebKit affected controls, and fresh package smoke after
library changes. Use strict owned frontend/backend guards and acknowledged
shutdown. Preserve raw/executed artifacts under ignored build/; commit sources
with cleared outputs. Finish with complete Python/frontend suites, notebook
source checks, combined native coverage, hosted CI recheck and restoration of
review-started containers. No forced clicks, gesture sleeps, skips or error filters.

An upstream reproducer for the generic parent-reentrancy behavior will be retained
locally; opening an upstream issue is outside the authorized messaging scope.
Keep private framework access localized and describe a future upstream/removal
strategy. Reassess the seven equally weighted review criteria after validation;
release gains require hosted/deployed, spoken-AT, physical-GPU and measured latency
evidence beyond these fixes. Do not promise a rating solely from test counts.

## Results

Results and limitations will be recorded per step before its commit/push.
