# R101-R104 remediation results

Baseline: 11be749. Follow the [ordered plan](viewer-r101-r104-plan.md) and
[independent findings](viewer-r97-r100-review.md). This is an implementation
self-assessment, not a new independent full-library review.

## Changes and boundaries

- R101 tracks exact native pending-array leases and cancels remaining entries on
  terminal intent or Bokeh abort. Panel retains its own queue ordering/restyle
  batching. A returned cleanup continuation preserves result/error semantics and
  ignored rejection observability; it intentionally changes drain-promise identity.
- R102 suppresses only the exact detached viewport publication echo. Distinct
  same-generation requests, including nested/in-place changes, converge. Strict
  browser checks also exposed the unguarded hidden prewarm producer; it now uses
  the existing owned pane and explicit close. Construction tests cover both main
  and auxiliary producers by exact identity.
- R103 publishes camera cleanup ownership before externally observable setup,
  records attempted acquisitions before provider effects, rolls back failed setup,
  and retains incomplete cleanup for retry. Retirement during acquisition is
  deferred until the provider returns; original and rollback failures remain
  observable together. Old callbacks are inert.
- R104 separates cleanup in progress from retryable incomplete cleanup. Reentrant
  requests defer to the outer attempt; independent stages finish, exact errors
  remain observable and later owners are preserved.

No dependency floor, global prototype, dependency source fork, production error
filter, forced click or gesture sleep was introduced. The public close API stays
idempotent. A currently issued Plotly operation may finish; cancellation prevents
later dispatch, not arbitrary GPU/provider cancellation. Genuine provider failure
still requires observable error handling and sometimes an explicit later retry.

The [private boundary inventory](viewer-panel-boundary.md) records the native-array
assumption: Panel detaches the array synchronously and reads its length between
awaited operations. This is version-qualified compatibility debt. Prefer an
upstream abort-aware drain and remove the leases after the same tests pass without
them. The hidden prewarm pane adds an owned wrapper/initializer rather than a
separate native patch; no new full latency or physical-GPU memory claim is made.
Camera installation/cleanup fixes are viewer-owned protocol corrections.

## Verification

Each step was committed and pushed before the next implementation:

| Step | Commit | Frontend tests | Browser cases per stack/engine |
| --- | --- | --- | --- |
| R101 | f3a7d35 | 209 pass | 34 pass |
| R102 | f316df1 | 217 pass | 39 pass |
| R103 | a62405d | 245 pass | 51 pass |
| R104 / combined | ca843ad | 267 pass | 89 pass |

Both final full Python suites pass **2,030 tests per stack**. Focused verification
passes 93 browser-configuration and 224 model/ownership checks per stack. The
final browser selection passes **89 cases in each Chromium/WebKit job on each
stack** (356 passes total; 341 other cases deselected per job). This is combined
affected-interaction coverage, not a full 430-case browser-suite run.

The selection covers active native drain cancellation and restyle batching,
ignored rejection/recovery, same-generation and replacement viewport intent,
prewarm teardown, transactional camera setup and rollback failure, reentrant
cleanup/retry, native parent failure reporting, dimension/camera controls, style
refresh, public close and surviving independent callers. Strict frontend error
recording remains active through context closure and backend shutdown. Expected
negative failures are asserted explicitly, not filtered in production.

All 53 notebook/template sources validate. The companion
notebooks/viewer_r101_r104_remediation.ipynb plus existing lifecycle and
signal/camera notebooks execute on both endpoints at each step, with cleared
source outputs and executed copies retained. Fresh editable/isolated-wheel
import, asset, 2D/3D, GUI and cleanup smoke checks pass. All 34 installed Python/JS
sources and all corresponding fresh wheel entries match the checkout. Native
Panel source fingerprints retain the array-detach/length contract used by R101.

| Endpoint | Python | Panel | Param | Plotly | Bokeh |
| --- | --- | --- | --- | --- | --- |
| Minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 | 3.10.2 |
| Current | 3.15.3 | 1.11.2 | 2.5.0 | 7.2.0 | 3.10.2 |

Existing deprecation/metadata warnings remain visible. No dependency floor or
compatibility skip changed. R102 validation caught an additional unguarded
producer and outdated fixture targeting; deterministic red cases, explicit pane
targeting and expanded auxiliary-producer coverage corrected them. Retained
failed/development attempts are separate from final passing acceptance records.

Raw red/green logs, baseline sources, per-step browser/backend records, executed
notebooks, package reports, native source and source/wheel fingerprints are
retained under ignored build/quality/r101-r104-evidence/ and build/quality/r10*-*.
Archives include historical frontend records; not every archival record is a
current passing acceptance result. Task-started compatibility containers are
stopped. Pre-existing course/build services and unrelated main-checkout changes
are preserved. Generated outputs are not committed.

Hosted pipeline for final source ca843ad:
[3222765434](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3222765434).
All seven jobs failed before starting with ci_quota_exceeded and started_at=null.
No billing, runner or gate changed. Hosted CI remains an external execution
blocker, not a green result. Deployed OS/browser, spoken assistive-technology,
physical-GPU lifecycle and full p95/retained-memory release gates remain open.

## Rating: 4.0/5

Engineering judgment using the same seven equally weighted criteria. Mean
27.9/7 = 3.99, rounded to **4.0/5**, up from the independent review's 3.8. This
credits corrected counterexamples and broader producer/phase coverage; it does
not clear external release gates or replace an independent follow-up review.

| Criterion | Stars / 5 | Assessment |
| --- | --- | --- |
| Correctness | 4.3 | Active native continuation and exact viewport convergence have direct regressions. |
| Ownership/recovery | 4.4 | Transactional acquisition, deferred retirement, cleanup reentrancy and later retry/owners are exercised. |
| Performance architecture | 4.0 | Native batching and bounded camera segments remain intact; full p95/heap qualification remains open. |
| Maintainability | 3.5 | Explicit phases and per-stage ownership help, but private array/scene/model hooks remain substantial. |
| Test effectiveness | 4.6 | Shipped-source red/green and real multi-stack faults/controls; selected browser coverage is not the full suite. |
| Dependency compatibility | 4.1 | Both pinned endpoints and isolated packaging checked; not every permitted dependency combination. |
| Release confidence | 3.0 | Hosted execution and deployed OS/AT/physical-GPU gates remain open. |

Further improvement requires model-based whole-lifetime sequences across native
work, acquisition, observers, dimensions, multiple faults, disposal and replacement;
verified upstream/public lifecycle and settled-camera contracts that shrink the
private boundary; and explicit capability failures when those contracts change.
A 4.5+ release assessment also needs green hosted jobs without weakened gates,
deployed OS/browser and spoken accessibility checks, physical-GPU lifecycle
qualification, and representative full input-to-paint p95/retained-memory results.
