# R111-R114 implementation plan

Baseline: f8471b7 (implementation 4ff5397). Address the
[R108-R110 review](viewer-r108-r110-review.md) in order. Each step gets failing
shipped-source regressions, notebook execution and actual Chromium/WebKit controls
on both pinned dependency stacks, source/wheel smoke, results, and a separate
commit/push before the next implementation. Preserve public Python APIs and pins.

| Step | Implementation and acceptance |
| --- | --- |
| R111 | Give native input an opaque view-owner token and retain the last accepted model snapshot. Terminal/abort cancellation retires only that owner's still-current unpublished input, retains the prior accepted model state and propagates restoration if a temporary projection displaced it. Non-owner removal, published input and newer requests remain intact. Test three roots, owner/non-owner and before/after publication, cancellation failure, projection reentry and surviving controls. |
| R112 | Record the accepted sequence at native render dispatch. Treat an older render's completion/size projections as projections even after newer native input is published and no owned job remains. Reconcile the accepted native/retained viewport behind the native promise without waiting on a continuation that depends on itself. Keep style/data changes, legitimate new layout input, errors, and cancelled-owned semantics. Test actual single-view Refresh, shared roots, policies, before/after effects, rejection and retirement. |
| R113 | Canonicalize axis range/autorange patch provenance for nested, flat and indexed forms. Read the effective ranges from Plotly; equivalent input must advance the same intent protocol. Size-only and non-range styling remain projections. Test overlap, throttles, render, replacement and recovery with actual Plotly. |
| R114 | Make Python subscription/dependency watcher release independent and retryable by exact handle. Attempt both ledgers despite failures; keep terminal GUI state and retry only unfinished release work on repeat close. Preserve caller handlers, original/aggregate errors, reentry and construction rollback. Test mounted/unmounted owners and before/after effects, and exercise cleanup with notebook and surviving browser controls. |

## Protocol

One shared model owns sequence, accepted viewport, publication state, origin,
last accepted model snapshot and an opaque native-owner token. Each native view
owns its timers, inputs, render records and axes contribution. No shared state
holds native-view or graph references. Owned requests have origin owned; observed
native input has origin native; owner cancellation restores origin retained.
Projections do not advance accepted intent. Native and retained snapshots may be
reconciled after stale effects; explicitly cancelled owned generations are not
revived. Retirement is logical before independent physical cleanup attempts.

The owner-cancellation policy retains the last accepted model state, rather than
publishing an aborted root's pending gesture. A published input or newer root's
input is never rolled back by an unrelated retirement. Render reconciliation
must preserve current trace styling and new data; it cannot discard valid renders.
Use deterministic transition tables plus native browser histories, not just
per-method or error-count assertions. Keep healthy resources bounded by live
views/axes and do not copy graph-sized buffers or palette data.

## Verification and rating

Use notebooks/viewer_r111_r114_remediation.ipynb (cleared outputs, stable IDs,
Python kernel, installed imports, deterministic positions and explicit node order),
plus the lifecycle and signal notebooks. Minimum: Python 3.12.16, Panel 1.11.0,
Param 2.1, Plotly 5.24, Bokeh 3.10.2. Current: Python 3.15.3, Panel 1.11.2,
Param 2.5, Plotly 7.2, Bokeh 3.10.2. Keep strict frontend/backend reporting,
zero-connection acknowledged shutdown, exact error identities and independent
caller controls. Scoped diagnostic faults are not ordinary failure-rate claims.

Finish with all JS and full Python suites, combined affected browser coverage,
notebook source checks, all installed/fresh-wheel source bytes, and hosted status.
Keep generated evidence ignored, restore task-started containers, and preserve
unrelated checkout edits. Reassess the same seven criteria from 3.9/5; correct
protocol histories can improve correctness/recovery, but private coupling and
hosted/platform/AT/GPU/p95-memory release gates remain separate.

## GitLab CI

The repository already lives at gitlab.com/ea42gh/algebraicgraphtheory and has
seven configured jobs. The reviewed pipeline failed before runner start with
ci_quota_exceeded. Moving it to GitLab is therefore not a solution. GitLab-hosted
instance runners require available namespace compute capacity; project/group
runners use your own infrastructure and are outside that instance-runner quota.
See [compute minutes](https://docs.gitlab.com/ci/pipelines/compute_minutes/) and
[quota scope](https://docs.gitlab.com/administration/cicd/compute_minutes/).
Check quota restoration/additional capacity or an eligible runner without
weakening test gates. This task does not change billing, runners or repository
location.

R111 complete and verified on both stacks; see the results record.

R112 complete after R111, with both-stack notebook/browser acceptance.

R113 complete after R112, with equivalent-input regressions and both-stack acceptance.

R114 validation also reproduced retained declared layout/reset callbacks reading
the released graph after a failed unwatch. Guard all four declared dependency
callbacks at terminal entry, extend before/after-effect tests to every group, and
include declared-dependency failure/trigger/retry in notebook and native browser
acceptance. Rerun the full Python suites and affected browser histories after this
final change; retain the preceding broader matrix separately.

R114 complete after R113, including terminal dependency guards, final full Python
reruns and final-source notebook/browser/package acceptance on both stacks.
