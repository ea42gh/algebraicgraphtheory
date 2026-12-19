# R108-R110 implementation plan

Baseline: 38b86f3. Address [the independent review](viewer-r105-r107-review.md)
in order. Each step gets failing shipped-source regressions, native Chromium/
WebKit checks on both pinned dependency stacks, companion/lifecycle/signal notebook
execution, source/isolated-wheel smoke, documented results and its own commit/push
before the next implementation. Preserve public APIs and dependency bounds.

| Step | Implementation and acceptance |
| --- | --- |
| R108 | Assign a monotonic intent sequence when native input is observed or a distinct owned request is accepted. Delayed publications and owned jobs may commit only their current intent. Exact echoes do not create new intent. Retain newer native observations during owned work and reconcile through the serialized adapter if older work can change the display. Cover both orders, throttle, observer redirection, shared roots, replacement and recovery. |
| R109 | Give active publisher configuration a prepare/commit/retire transition inside the persistent native lifetime. Keep the last usable publisher until replacement commits. Roll back attempted before/after-effect setter changes, preserve setup plus rollback failures and later owners, and retain an explicit retry handle for incomplete configuration. Cover pending timers, policy/render entry points, cancellation and recovery. Do not unwind the native guard layer for a recoverable publisher configuration failure. |
| R110 | Attempt timer, active-lease and queued-array cancellation independently. Make logical cancellation immediate, preserve every error and the exact pending timer handle for retry, and keep released callbacks inert. Cover terminal intent/native abort/parent removal, 2D/3D relayout/restyle/mixed drains, current queues, multiple faults and retry. |

Intent sequencing and the pending-axis count are shared by all views of the same
model and survive adapter replacement. Each native view releases its pending-count
contribution on terminal intent/abort; late completions do not decrement it twice. Publisher configuration is
a replaceable child resource of that native lifetime. Keep resource storage bounded;
no graph-sized snapshots or color-map/numeric-buffer pipeline changes are needed.

Use notebooks/viewer_r108_r110_remediation.ipynb with deterministic positions,
explicit node order, installed imports, cleared outputs and Python kernel metadata.
Run on Python 3.12.16 / Panel 1.11.0 / Param 2.1 / Plotly 5.24 and Python 3.15.3 /
Panel 1.11.2 / Param 2.5 / Plotly 7.2, both with Bokeh 3.10.2. Keep strict frontend
and backend error recording, and use controlled native completions/timers rather
than gesture sleeps or forced clicks. Fault-injection cases preserve exact error
identity; they are not claims about ordinary native API failure rates.

Finish with all shipped JS tests, full Python suites, combined affected browser
coverage, notebook-source validation, installed/source/wheel fingerprints and hosted
CI recheck. Keep generated evidence ignored and restore the two task-started
compatibility containers. Preserve unrelated main-checkout edits and existing
course/build services. No global dependency patches, error filters or upstream
messages are authorized or needed.

Reassess the same seven equally weighted criteria from the 3.9/5 independent review.
Correctness/recovery can improve after these histories pass; private coupling,
hosted quota, deployed OS/spoken AT/physical GPU and full p95/heap gates remain
separate release limits. Passing counts alone do not raise the rating.


R109 will use a replaceable publisher child journal inside the native controller.
Prepare the candidate before effects, commit only its exact binding, then retire
the previous scope. Failed preparation preserves the old active publisher; failed
rollback retains a retryable inactive child. Post-commit retirement errors do not
roll back the new usable publisher. Carry any still-current pending native input
across policy/render reconfiguration. Timer leases retain exact handles and become
logically inert before physical cancellation, with identity checks protecting a
newer timer. Healthy configuration storage remains bounded. Input subscriptions
and native guards keep their separate native lifetime.

R108 completed and verified on both stacks; see the results record.

R109 completed after R108, with both-stack notebook/browser acceptance recorded.


Final R110 acceptance also includes the newly established R108 shared-root
unpublished-input projection history. Preserve that input during other-root
render/resize even with no owned axes pending; keep the superseded acceptance
logs separate from the corrected r110-accepted records.

R110 completed after R109, including the final-audit R108 extension. Both-stack notebook/browser acceptance and the criteria-based 4.1/5 assessment are recorded in the results.
