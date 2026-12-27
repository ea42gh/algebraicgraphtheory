# R144 verification and assessment

Implements the [ordered plan](viewer-r144-plan.md) from
[review cb3d0b8](viewer-r143-review.md). Baseline: e96459c plus that local
review. The published camera witnesses already await Promise.all(work); this
change hardens their regression coverage. Runtime code, dependency bounds,
packaging, existing timeout budgets and CI workflows remain unchanged. The shared
test tab helper additionally waits for document and stylesheet readiness. GitLab is canonical and
GitHub is its native push mirror.

## Independent completion and mutation sensitivity

The existing R143 tests remain unchanged: they gate the real Plotly provider
before/after effect and publish later independent pointer work after native
results complete. Their aggregate receipt gate serves that specific boundary.
It is not used as the oracle for the new individual-receipt test.

The R144 harness returns earlier native receipts unchanged and wraps only the
outer call's returned receipt, sequence 2, which returns after nested submissions.
That one receipt waits on an explicitly released gate. The observer watches
original native results without releasing the gate or delaying other receipts.
The test verifies an earlier receipt has completed, exactly one distinct receipt
is held, the provider work is complete, and the gate remains unreleased. The
normal witness must not have captured its result at that point.

Twelve parameterized cases cover both helpers, all three inspection boundaries
and normal/wait-first-fault modes. The fault replaces only the candidate's owned
aggregate await with await work[0]. It must violate the same pending assertion;
the actual packet and native geometry are never rewritten to make it pass.
The gate is then released, full native state/caller stability is checked, and
the viewer closes. Finally restores only the exact submit-hook owner, releases
the gate, waits for controlled work and fails on unexpected error stacks.
No Plotly provider override or mutable-current-pointer drain is added by R144.

Review evidence showed that the wait-first mutation escaped all 48 original
R143 cases. The new positive cases reject it: an initial current Chromium run
has six intended assertion failures, zero errors/skips, and no teardown failure.
Final external mutation runs repeat that check for every engine/stack, with six
intended failures each. All 24 failures are exactly the premature-owned-receipt
assertion. The unmodified positive cases and explicit fault controls all pass.
The test is now sensitive to the identified gap instead of relying on source
inspection or an aggregate fixture gate supplied to every candidate input.

These are finite histories around the outer receipt, not a claim about every
possible completion order or provider implementation. No user-visible viewer
bug or new upstream Plotly/HoloViews defect is asserted.

## Notebook and dual-stack local acceptance

The existing cleared companion keeps its filename and Python kernel metadata,
now covering R141–R144. Its R143 coalesced/duplicate-receipt experiment remains.
The new R144 cell creates two distinct owned futures: the first completed and
the final one pending. First-only waiting returns while aggregate completion
stays pending; explicit final release completes the aggregate. Observing the
aggregate leaves the individual inputs' completion semantics unchanged.
There is no timing sleep, browser dependency or default-path download.
The notebook labels this as a Python model; native evidence comes from the real
browser witness/provider and caller checks, not headless notebook rendering.

| Endpoint | Python | Panel | Param | Plotly | Bokeh |
| --- | --- | --- | --- | --- | --- |
| minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 | 3.10.2 |
| current | 3.15.3 | 1.11.2 | 2.5.0 | 7.2.0 | 3.10.2 |

These are existing pinned Linux snapshots, not a claim about latest releases
or the entire allowed version range. Both actual core-only venvs exclude axe,
Playwright and pytest-playwright; browser tooling stays in separate interpreters.
All four pip checks pass. Explicit kernelspecs and execution-only venv/absence
guards qualify the actual notebook interpreters without changing source paths.

| Final local check | Result |
| --- | --- |
| Full clean-core Python, both directories | 2,532 passed per stack; zero errors/failures/skips |
| Shipped JavaScript, all five suites | 934 passed; zero failures/skips |
| Cleared notebook/template source inventory | All 64 checked per stack |
| Actual core-kernel notebook execution | Companion, lifecycle and signal books per stack; six executions |
| Related native camera/retirement/readiness/navigation selection | 125 per engine/stack; 500 passes, zero errors/failures/skips |
| New R144 cases within that matrix | Six normal and six deliberate-fault controls per engine/stack; 48 total |
| Retained R143 provider/later-pointer cases within that matrix | 12 per engine/stack; all 48 pass |
| Terminal reconnect histories | All 26 per engine/stack pass; 104 total |
| Delayed document/shadow stylesheet readiness | Two per engine/stack pass; eight total; one trusted native click each |
| Core readiness ordering | Page and nested Locator cases pass on both stacks without importing browser extras |
| External wait-first sensitivity runs | Six positive cases per engine/stack; all 24 correctly fail the pending-receipt assertion, with zero errors/skips |
| Strict frontend collection | All 524 matrix/sensitivity records closed without errors |
| Strict backend teardown | All eight matrix/sensitivity server logs pass and acknowledge connections=0 |
| Runtime source integrity | All 34 runtime files per stack match qualified canonical source e96459c |
| Final test/notebook source integrity | Both container copies match the working source byte for byte |
| Final contributor navigation after documentation updates | Two cases per engine/stack; eight further browser passes and eight closed/error-free frontend records; both core navigation cases pass per stack |

The quick current Chromium run and initial six-failure baseline are supplemental,
not added to those final counts. Expected mutation violations are sensitivity
evidence, not failures of the published helpers. The complete browser inventory
is now 926 cases; the full final-source hosted run is separate acceptance.

No distributions are rebuilt for this test-only change. The preceding run's
source/isolated-wheel checks and exact runtime/README integrity audit qualify
the unchanged runtime and dependencies. Raw logs, JUnit, installed inventories,
source hashes, per-run frontend/server records and acceptance summaries remain
ignored under build/quality/r144-*. Executed books stay under
build/executed/r144-*; committed notebook outputs/counts remain cleared.
Existing kernel and upstream pytest deprecation warnings remain visible.
No existing timeout increase, skip, log filter, production polling or replacement drain
count is introduced.

## Preceding hosted run

[52015971860](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52015971860)
qualifies exact `e96459c22fa693db961b46334896346ca4c8d15f` before R144.
All seven jobs have concluded. JavaScript and both compatibility jobs pass;
minimum and current Chromium each pass all 912 cases. Current WebKit completes
with 911 passes and one failure, zero errors/skips. Minimum WebKit is canceled
at the existing 60-minute job limit: its retained 907 closed, error-free frontend
records are partial evidence, not a passing JUnit or acknowledged server shutdown.
The five missing records are the final R143 cases. This job's hosted completion
remains unqualified; no timeout increase or claim of success replaces it.

The current WebKit failure is the initial Nodes click in
`test_terminal_reconnect_stops_and_preserves_native_caller[webkit-release-gui-False-3]`,
before recovery is exercised. Its trace shows Plotly visible while Panel's imported
CSS is pending; the tab moves during the physical gesture. The test helper now
requires Bokeh documents idle and all active stylesheet links loaded, including
open shadow roots, before its single ordinary click. The native selection
assertion remains. It supports both Page and nested Locator callers. There is
no forced click, click retry, selected-state write, sleep or production override.
Two clean-core ordering regressions fail before the helper fix. Native synthetic
regressions hold document/shadow CSS independently from document idle, then load
CSS that moves the tab by 60 pixels, and require exactly one trusted click after
both readiness conditions. All terminal reconnect and stylesheet cases pass in
the final dual-engine/dual-stack local matrix. This corrects the observed input
readiness failure; it does not prove a full hosted WebKit job now finishes.

All 912 frontend records from each completed browser job are closed/error-free,
including the failed current WebKit job. The minimum timeout has no final JUnit
or normal owned-server log; no teardown conclusion is inferred from cancellation.

The exact-source core artifacts were independently re-audited: 2,530 tests with
zero errors/failures/skips and 63 executed notebooks per stack; source/wheel
smoke; absent automation extras; exact 34-file runtime and 4,611-byte README
integrity. Predecessor browser conclusions remain separate from R144's local
125-case matrices. Raw predecessor evidence stays ignored under
build/quality/r144-predecessor/.

## Reproduction and delivery

Use the separate pinned environments and root installation commands in
[compatibility](viewer-compatibility.md). In each core-only environment run
python -m pip check, python -m pytest tests alg_graphs/tests and
python scripts/check_notebooks.py. Execute the companion, lifecycle and signal
notebooks with that environment's actual guarded kernel. In browser environments:

```text
python -m pytest tests/browser --ui --browser chromium -k "r136_camera or r137_callback or r139_multifield or r142_native or r142_review_packet or r143_camera or r144_camera or r140_documentation or r132_public_close or r134_gui_close or terminal_reconnect or tab_input_waits_for_document_and_imported_styles"
python -m pytest tests/browser --ui --browser webkit -k "r136_camera or r137_callback or r139_multifield or r142_native or r142_review_packet or r143_camera or r144_camera or r140_documentation or r132_public_close or r134_gui_close or terminal_reconnect or tab_input_waits_for_document_and_imported_styles"
```

Run all five JavaScript suites listed in CONTRIBUTING.md. For mutation sensitivity,
use isolated test-process copies of both probe constants, replacing only the
aggregate wait with await work[0], and select R144 all-receipts cases. Require
six exact pending-assertion failures per engine, zero errors/skips, and clean
frontend/acknowledged backend teardown. Do not edit the installed implementation
or relax the tests to obtain the negative control.

Canonical delivery includes local review cb3d0b8 and this verified R144 block.
Mirror parity and the new final-source hosted handoff are checked after push.

## Reassessment: 4.6/5

The identified coverage gap is addressed. Test effectiveness returns from the
review's 4.8 to **4.9**. The seven equally weighted criteria total
**32.5 / 7 = 4.64**, still **4.6/5 rounded**: runtime 4.9, ownership/recovery 4.9,
performance 4.0, maintainability 4.3, tests 4.9, compatibility 4.8 and release
confidence 4.7, bounded by the unresolved full hosted WebKit completion. This is
a real coverage improvement within the same rounded
rating, not a reason to award a larger increase for repeated pass counts.

Higher ratings require representative 2D/3D latency/retained-memory and physical
GPU budgets, supported replacements for private integration, intended additional
version/platform qualification or narrower support, and native focus/spoken
screen-reader/GPU lifecycle acceptance. The author retains release/license
choices. R144 adds no private Panel override or production workaround.


## Independent follow-up review

The dated [R144 review](viewer-r144-review.md) confirms the receipt implementation
and records R145, an existing accessibility audit that can inspect the wrong
panel. It owns the subsequent hosted observation and review reassessment;
these implementation counts remain the original source-qualified acceptance.
