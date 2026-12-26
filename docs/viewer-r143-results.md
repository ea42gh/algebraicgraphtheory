# R143 verification and assessment

Implements the [ordered plan](viewer-r143-plan.md) from
[review d9fe58e](viewer-r141-r142-followup-review.md#re-review-at-86668f6).
The baseline is 86668f6 plus that local documentation review. Production viewer
code, dependency bounds, packaging and CI workflows remain unchanged. GitLab is
canonical and GitHub is its native push mirror.

## Completion contract and regression sensitivity

Both native camera witnesses now await only Promise.all(work), where work holds
their submitted results. For these initialized, valid live camera requests,
the operation awaits the actual Plotly provider before returning; coalesced
requests may share a result. A later current _plot_promise can represent another
caller's work. The two unexplained eight-iteration drains are removed, with
comments identifying that ownership boundary. Existing geometry, field-loss,
caller/server and cleanup assertions remain intact.

Twelve parameterized regressions cover two helpers, three inspection boundaries
and a provider gate before/after effect. They first hold the real provider and
prove the witness has not captured a result. Once all original native results
settle, wrapped receipts publish a separately held promise as the current view
pointer before returning. The witness must finish while that independent work
remains held. Full native state, an independent caller round trip and close
remain checked. Temporary provider/submit/pointer instrumentation restores only
its exact owners in finally, and controlled gates are released on failure.
Unexpected errors retain their stack and fail the test; no error is filtered.

Before removing the drains, one case per helper fails on current Chromium at
the intended captured-result wait, after the owned-completion predicate passes.
The two expected baseline failures have no JUnit errors or skips; cleanup still
finishes. After the change all 12 new cases pass per engine/stack. This proves
the old synchronization unnecessarily waits for independent work, rather than
using only a source-text assertion or increasing a timeout.

## Notebook and dual-stack local acceptance

The existing cleared companion now covers R141–R143, preserving its filename,
stable cells and Python kernel metadata. New cells model completion with events,
duplicate/coalesced receipts and an independent future, with no timing sleep.
Both before-effect and after-effect models execute in each actual core-only
kernel. The notebook explicitly separates this model and Python publication
checks from native browser rendering; the real provider gates are browser tests.

| Endpoint | Python | Panel | Param | Plotly | Bokeh |
| --- | --- | --- | --- | --- | --- |
| minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 | 3.10.2 |
| current | 3.15.3 | 1.11.2 | 2.5.0 | 7.2.0 | 3.10.2 |

These are the existing pinned Linux endpoints, not a claim about latest releases
or every combination admitted by the dependency ranges. Core venvs remain
separate from browser-equipped interpreters, with axe, Playwright and
pytest-playwright explicitly verified absent from core. All four pip checks pass.

| Final local check | Result |
| --- | --- |
| Full clean-core Python, both directories | 2,530 passed per stack; zero errors/failures/skips |
| Shipped JavaScript, all five suites | 934 passed; zero failures/skips |
| Cleared notebook/template source inventory | All 64 checked per stack |
| Actual core-kernel notebook execution | Companion, lifecycle and signal books pass per stack; six executions |
| Native camera/retirement/readiness/navigation selection | 85 passed per engine/stack; 340 executions, zero errors/failures/skips |
| New owned-provider/independent-pointer cases within that matrix | 12 per engine/stack; all 48 pass |
| Strict frontend collection | All 340 final native records closed with no errors |
| Strict backend teardown | All four native server logs pass and acknowledge connections=0 |
| Runtime source integrity | All 34 runtime files per stack match qualified canonical source 86668f6 |
| Final test/notebook source integrity | Both container copies match the working source byte for byte |
| Final contributor navigation after documentation updates | Two cases per engine/stack; eight further browser passes and eight closed/clean frontend records; both core navigation cases pass per stack |

The focused 12-case current Chromium run is supplemental and is not added to
the final matrix counts. The complete browser inventory is now 912 cases; the
full final-source hosted run is separate acceptance. No fresh distributions are
built for this test-only change. The preceding run's editable/isolated-wheel
smoke and exact asset/README audits qualify the unchanged runtime/dependencies.

Generated logs, JUnit, installed inventories, source hashes and independent
acceptance summaries remain ignored under build/quality/r143-*; executed books
remain under build/executed/r143-*. The committed notebook has cleared outputs.
Existing kernel and upstream pytest deprecation warnings remain visible.
No runtime polling, replacement drain count, sleep-based readiness, skip,
error-log filter or timeout increase was introduced.

## Preceding hosted run

Run [52009231537](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52009231537)
qualifies exact `86668f6467b39f145957aa2cab4d2e68d1095f43` before R143.
All seven jobs pass; the run completed on 2026-12-26 at 22:07 UTC. No existing
failure required a code fix. The branch was held unchanged until every job
finished, preserving its exact-source qualification before the R143 push.

| Predecessor hosted job | Final result |
| --- | --- |
| camera-javascript | 934 passed |
| compatibility (minimum) | 2,530 tests; 63 notebooks; editable/isolated-wheel smoke passed |
| compatibility (current) | 2,530 tests; 63 notebooks; editable/isolated-wheel smoke passed |
| browser-interactions (minimum, chromium) | 900 passed |
| browser-interactions (minimum, webkit) | 900 passed |
| browser-interactions (current, chromium) | 900 passed |
| browser-interactions (current, webkit) | 900 passed |

Both downloaded core artifacts independently pass 2,530 tests without errors,
failures or skips, 63 executed notebooks without error outputs, source/wheel
smoke, absent automation extras and exact 34-file runtime/4,611-byte README
integrity. All four browser JUnit reports contain 900 tests with zero
errors/failures/skips. All 3,600 frontend records report closed without errors;
all 12 server logs pass strict validation and acknowledge connections=0.
These full-source results remain separate from R143's local 85-case matrices.
Generated predecessor evidence stays ignored
under build/quality/r143-predecessor/.

## Reproduction and delivery

Use the separate pinned environments and root install commands from
[compatibility](viewer-compatibility.md). In each clean core environment run
python -m pip check, python -m pytest tests alg_graphs/tests and
python scripts/check_notebooks.py. Register its explicit kernelspec and execute
the companion/lifecycle/signal books, verifying the actual venv and absent
optional automation packages. In each browser-equipped environment:

```text
python -m pytest tests/browser --ui --browser chromium -k "r136_camera or r137_callback or r139_multifield or r142_native or r142_review_packet or r143_camera or r140_documentation or r132_public_close or r134_gui_close"
python -m pytest tests/browser --ui --browser webkit -k "r136_camera or r137_callback or r139_multifield or r142_native or r142_review_packet or r143_camera or r140_documentation or r132_public_close or r134_gui_close"
```

Run all five JavaScript suites listed in CONTRIBUTING.md. Preserve strict
frontend/backend checks and inspect JUnit/acknowledged shutdown records.
Canonical delivery includes local review d9fe58e and this verified R143 block;
mirror parity and the new final-source hosted handoff are checked after push.

## Reassessment: 4.6/5

The same seven equally weighted criteria remain **32.5 / 7 = 4.64**, or
**4.6/5 rounded**: runtime 4.9, ownership/recovery 4.9, performance 4.0,
maintainability 4.3, tests 4.9, compatibility 4.8 and release confidence 4.7.
R143 resolves a small test-maintenance issue and adds meaningful completion
sensitivity. It does not materially change the larger constraints behind those
one-decimal criterion scores, so an automatic rounded increase is not warranted.

The next substantive gains require representative 2D/3D latency, retained-memory
and physical GPU budgets; supported replacements for private integration;
qualification of intended additional version/platform combinations or narrower
support claims; and native focus/spoken screen-reader/GPU lifecycle acceptance.
The author retains release/license decisions. R143 adds no private Panel
override and establishes no upstream Plotly/HoloViews defect.
