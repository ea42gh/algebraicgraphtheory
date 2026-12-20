# GitHub Actions verification and fixture corrections

Baseline: 103fe29, the GitLab-canonical mirror/Actions setup. Initial hosted run:
[50574879495](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50574879495).
Both dependency stacks use the pinned images and constraints documented in
[compatibility coverage](viewer-compatibility.md). GitLab pushes propagate through
the native SSH push mirror; GitHub is the downstream execution host.

## Minimum notebook failure and correction

The initial minimum compatibility job passed its Python suites and source checks,
then failed on Matplotlib figure creation in notebook execution with ImportError
for IPython.core.pylabtools.backend2gui. IPython 9.16 removed the alias that
Matplotlib 3.8.0 imports. The minimum snapshot had pinned IPython 9.19.1, while
the current snapshot pairs it with Matplotlib 3.11.2 and passes this integration.

Pin minimum IPython to 9.15.0. Preserve Python 3.12, Panel 1.11.0, Param 2.1.0,
Plotly 5.24.0, Matplotlib 3.8.0, all existing source tests and complete notebook
execution. The current stack keeps its existing versions. Add a real-kernel
Matplotlib render/PNG/interpreter regression so ordinary Python tests cannot mask
this optional notebook integration again. No dependency-source patch, private
backend override, notebook skip or error suppression is added.

The regression is red on the original minimum environment and green after the
pin correction; pip check passes. Local verification is recorded below; hosted runs retain source-specific results
and downloadable artifacts. Raw logs and artifacts stay ignored under build/quality
and build/executed; committed notebooks keep cleared outputs.


## Local correction verification

| Check | Current stack | Minimum stack |
| --- | --- | --- |
| Python / Matplotlib / IPython | 3.15.3 / 3.11.2 / 9.19.1 | 3.12.16 / 3.8.0 / 9.15.0 |
| Full Python suites including real-kernel plotting regression | 2,057 passed | 2,057 passed |
| Source notebook/template checks | 56 passed | 56 passed |
| Complete notebook execution | 55 passed | 55 passed |
| Fresh editable / isolated-wheel smoke | Passed | Passed |

The dedicated minimum regression fails with the original IPython 9.19.1 pin and
passes with 9.15.0. Both environments retain exact installed-version snapshots.
The notebooks' existing transport/dependency warnings remain visible. No generated
notebook outputs or raw verification reports are committed.

## Browser fixture failures and corrections

The initial current compatibility job passed all 2,056 Python tests and all 55
notebook executions; the Node 22 camera job passed all 466 JavaScript tests.
Each of the four browser jobs reported 537 passed, four failed and one session
teardown error. The teardown error aggregated earlier server exceptions; its
attribution to the final cleanup test did not identify their originating actions.

Three fixture defects caused these browser failures:

- The R86 indirect GUI rollback assertion omitted the legitimate prewarm-pane
  session callback. Enumerate the three owned components explicitly and assert
  exact prewarm root ownership, retaining exact callback equality.
- The diagnostic observer passed NumPy edge-width arrays directly to json.dumps.
  Use the existing finite settings conversion and assert that vector diagnostics
  remain current after loading settings and editing node size. Diagnostic waits
  compare JSON values structurally, including arrays.
- The invalid-font test button let its intentional validation exception escape
  into Bokeh's server log. Catch only the expected validation type and field at
  that button boundary, report its provenance and assert it alongside the existing
  inline error, focus, rollback and recovery checks. Unexpected exceptions still
  propagate; a missing expected exception also fails.

The strict backend-error guard, production viewer implementation, full browser
suite, accessibility audits and dependency floors are unchanged. These are test
fixture corrections, not private Panel/Plotly overrides or suppressed server errors.

Focused browser verification covers all 20 affected cases per engine and stack:
2D/3D mixed settings diagnostics, all font validation/recovery fields, and every
indirect-parent rollback/cancellation/close variant. Chromium and WebKit
pass all 20 on both stacks (80 executions), with the strict server-error guard
passing. The complete hosted rerun is recorded below after completion.

## Corrected hosted verification

Correction commit: 864983f172112c7a6ff03edfd0fd376acdc16667.
[Hosted rerun 50578604164](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50578604164)
uses the unchanged seven-job workflow. The GitLab native mirror finished without
errors and both remotes advertise that exact revision. Node 22 passes all 466
JavaScript tests. Both hosted compatibility jobs pass all 2,057 Python tests,
56 source checks, 55 notebook executions and editable/isolated-wheel smoke checks.

| Hosted job | Result |
| --- | --- |
| Compatibility, minimum | Passed |
| Compatibility, current | Passed |
| Camera JavaScript, Node 22 | 466 passed |
| Browser, current Chromium | 541 passed |
| Browser, current WebKit | 541 passed |
| Browser, minimum WebKit | 541 passed |
| Browser, minimum Chromium | 541 passed |

All seven hosted jobs completed successfully. All four browser jobs include the unchanged strict frontend and backend error
guards through session shutdown. Existing dependency/deprecation warnings remain
visible. These Linux hosted checks do not establish physical-GPU disposal, spoken
screen-reader behavior or Windows/macOS deployment performance. Previously tracked
R115-R119 findings remain separate from these CI corrections.

A subsequent documentation-only commit records these source-qualified results.
It does not change executable code, constraints, tests, notebooks or CI commands;
its automatically triggered workflow is a separate run, not the evidence cited
above.


## Documentation follow-up and R115–R119 acceptance

The documentation-only 52b7b51 follow-up
[50582006364](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50582006364)
passed six jobs but exposed two minimum-stack WebKit camera-retirement test races
(539 passed, two failed). A one-shot injected detach fault allowed legitimate
asynchronous cleanup retries to complete before the pending-ownership assertion.
R115 keeps that exact scoped fault active until explicit repair and checks every
expected negative error; production camera behavior and strict guards are preserved.

The ordered R115–R119 corrections and cross-phase follow-through at 22f0ef0 pass
all seven jobs in [50631538336](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50631538336):
2,088 Python tests, 57 source checks, 56 notebook executions and fresh package
smoke on each stack; 597 cases on each of four engine/stack browser jobs; all
495 shipped JavaScript tests on Node 22. See [the full results and assessment](viewer-r115-r119-results.md).
These counts replace the earlier baseline for current acceptance; the earlier
source-specific failures and green run remain part of the verification history.
