# R97-R100 remediation results

Baseline: 5b6f09e. Follow the [ordered plan](viewer-r97-r100-plan.md) and
[independent findings](viewer-r93-r96-review.md). This is an implementation
self-assessment of the four findings, not another independent full-library review.

## Changes

- R97 separates terminal native-view lifetime from replaceable adapters. One
  persistent guard layer uses Bokeh abort/destroyed state plus explicit terminal
  removal intent, covering dispatch and already-running completion paths.
- R98 collects nested native removal errors once and reports them after the
  synchronous parent stage returns. Real parent removals/builds continue; errors
  remain visible. Explicit disposer calls still throw and retry synchronously.
- R99 retires camera callbacks immediately and records cleanup completion per
  stage. Failed detach/cancellation/restoration can retry; old callbacks remain
  inert, incomplete cleanup blocks replacement, and later owners are preserved.
- R100 separates viewport flag ownership from suppression of self-observation.
  Reentrant replacement during final publication accepts successor intent, and
  the old completion cannot clear a later owner's flag.

The original counterexamples are retained as regressions. No global prototypes,
caller-container patches, dependency source forks, gesture sleeps, forced clicks
or production error filters were added. Expected negative browser errors are
recorded through context closure and asserted, not suppressed. Native-provider
failure remains observable and can require explicit caller retry; reporting does
not fabricate successful provider cleanup.

## Verification

Each implementation step was committed and pushed before proceeding:

| Step | Commit | Frontend suite | Browser cases per stack/engine |
| --- | --- | --- | --- |
| R97 | 7528c76 | 176 pass | 22 pass |
| R98 | c9664e1 | 180 pass | 21 pass |
| R99 | a9cc98f | 195 pass | 28 pass |
| R100 / combined | 89dd9b1 | 198 pass | 43 pass |

The final full Python suites pass **2,016 tests per stack**. Final browser selection
passes **43 cases in each Chromium/WebKit job on each stack** (172 passes total;
341 other browser cases deselected per job). It includes native parent failures,
initial/refreshed render completion after close, camera retry and replacement,
viewport rejection/recovery, overlapping requests, dimension cycles, bounded
camera bursts, commit-phase replacement and surviving independent callers.
This is affected-interaction coverage, not a full 384-case browser-suite run.

All 52 notebook/template sources validate. The companion
notebooks/viewer_r97_r100_remediation.ipynb and existing lifecycle and
signal/camera notebooks execute on each stack, with cleared source outputs and
executed copies retained. Fresh editable/isolated-wheel import, asset, 2D/3D,
GUI and cleanup smoke checks pass. All 34 installed Python/JS asset hashes match
the checkout on both endpoints; fresh wheel camera/viewport assets also match.

| Stack | Python | Panel | Param | Plotly | Bokeh |
| --- | --- | --- | --- | --- | --- |
| Minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 | 3.10.2 |
| Current | 3.15.3 | 1.11.2 | 2.5.0 | 7.2.0 | 3.10.2 |

No dependency floor changed in these four steps. Existing deprecation/metadata
warnings remain visible. The final notebook fixture initially cleared a global
Panel registry; own-root cleanup corrected it. An overlapping minimum-stack
verification invocation was stopped and final browser acceptance rerun alone in
a distinct directory. Initial/interrupted logs are retained, not counted as
passing acceptance evidence.

Raw logs, red/green sources, source/version fingerprints, executed notebooks,
package reports, frontend records and backend shutdown logs are retained under
ignored build/quality/r97-r100-evidence/ and build/quality/r9*-*. The archives also
retain historical browser records; not every historical/probe file is a passing
acceptance result. Task-started compatibility containers are stopped; pre-existing
course/build services and unrelated main-checkout edits are preserved. Generated
outputs are not committed.

Hosted pipeline for source commit 89dd9b1:
[3222654956](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3222654956).
All seven jobs failed before starting with ci_quota_exceeded and started_at=null.
No billing, runners or gates were changed. This remains an external execution
blocker, not green CI. Deployed OS/browser, spoken assistive-technology,
physical-GPU lifecycle and full p95/retained-memory qualification remain open.

## Why private Panel overrides remain

They are needed by the current integration strategy, not by graph visualization
in general. Panel's public pane API provides figure/interaction values but not
all native render queue, completion, scene-camera and parent removal boundaries.
Reusing that pane preserves transport, notebook/server integration and model
sharing. The [boundary inventory](viewer-panel-boundary.md) distinguishes subclass
hooks from more fragile per-view method adapters and gives removal criteria.

R97 addresses actual Panel terminal-work behavior. R98-R100 also correct our own
reporting, retry and ownership logic; they are not Plotly or HoloViews algorithm
bug fixes. HoloViews is not in this viewer path. Private hooks remain maintenance
debt, even when narrowly scoped and tested. Prefer upstream public lifecycle and
ordering contracts and remove each hook once its tests pass without it. A fully
owned frontend is an alternative, requiring its own transport, packaging,
notebook, model-sharing, accessibility and lifecycle contract. No upstream issue
or message was sent as part of this task.

## Rating: 4.0/5

Engineering judgment using the same seven equally weighted criteria. The mean is
27.9/7 = 3.99, rounded to **4.0/5**, up from the independent review's 3.7.
The increase reflects the corrected four counterexamples, not a new performance
claim or clearance of external release gates.

| Criterion | Stars / 5 | Assessment |
| --- | --- | --- |
| Correctness | 4.2 | Terminal dispatch/completion and final viewport convergence now have direct regressions. |
| Ownership/recovery | 4.3 | Parent progress, observable errors, stage retries and replacement lifetimes are exercised together. |
| Performance architecture | 4.0 | Camera coalescing remains bounded and terminal work is blocked; no new full p95/heap qualification. |
| Maintainability | 3.6 | Explicit native/adapter lifetimes and boundary inventory help, but private hooks and composed cleanup remain complex. |
| Test effectiveness | 4.6 | Shipped-source red/green, real native faults, both endpoint browsers and notebooks; selected UI coverage is not the full suite. |
| Dependency compatibility | 4.2 | Both pinned endpoints and isolated packaging checked; not every supported version combination. |
| Release confidence | 3.0 | Hosted execution and deployed OS/AT/physical-GPU gates remain open. |

To improve further:

1. Obtain green hosted execution without skipping or weakening jobs.
2. Reduce private integration through verified upstream contracts and tests run
   with each corresponding local hook removed.
3. Add model-based whole-lifetime sequences across dimensions, parent types,
   queued operations, multiple faults and replacement; preserve strict negatives.
4. Measure full input-to-paint p95 and retained CPU/browser memory on representative
   graph workloads and matched hardware, rather than extrapolating burst tests.
5. Complete deployed browser/OS, spoken screen-reader and physical-GPU lifecycle
   qualification before claiming a 4.5+ release-ready result.
