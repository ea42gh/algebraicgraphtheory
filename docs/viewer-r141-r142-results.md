# R141–R142 verification and assessment

Implements the [ordered plan](viewer-r141-r142-plan.md) from independent review
`10c2f55`, which assessed `fb577f7` at 4.4/5. Production viewer code, dependency
bounds and CI gates remain unchanged. GitLab is canonical; GitHub is its native
push mirror. Core and browser qualification use separate environments.

## Completed follow-up

[50857235804](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50857235804)
finished for exact source `fb577f748eb9d298aa709a167956e424381f3d1a`.
JavaScript passes all 934 cases, and each of four browser jobs passes all 888
cases. Both compatibility jobs fail the same seven R139 imports, with 2,522
other tests passing per endpoint. Their later notebook/package phases did not
run. This is the default core/UI dependency regression addressed by R141.

## R141: shared assertion ownership

The comparator is now a shared pytest fixture in tests/conftest.py. Core and UI
tests receive it directly; core tests no longer execute the entire UI module
through runpy. Its only dependency is pytest. Component/projection/revision
assertions retain their absolute 1e-6 tolerance and now label the mismatched
component for field-loss diagnostics.

A subprocess regression disables plugin autoload, blocks browser-only package
imports, and runs all seven existing sensitivity cases. It fails on the old
whole-module access and passes with the shared fixture. This protects a local
environment with browser extras from silently masking another dependency leak.
The actual full core suites run separately in clean `.[dev,notebooks]` venvs,
with axe, Playwright and pytest-playwright explicitly verified absent.

The new cleared companion records its actual interpreter and optional-package
availability, verifies installed core publication and idempotent 2D/3D cleanup,
and distinguishes kernel checks from native rendering. Qualification registers
an explicit kernelspec for each core interpreter and inserts an execution-only
guard verifying its venv and absent browser packages before each affected book.
The committed source remains portable with Python kernel metadata.

Both clean core environments pass all 2,530 Python tests and pip check, with
all three optional browser packages absent and installed versions retained.
All 64 notebook/template sources validate. The companion, lifecycle and signal
notebooks execute with each environment's actual core kernel: six executions.
Separate browser-equipped environments pass 37 affected cases per engine/stack,
148 native executions across Chromium/WebKit and both stacks. The 934 shipped
JavaScript cases also pass. No failure/skip, dependency widening or gate
relaxation is used to obtain these results. The core-only venvs created for the
preceding reproduction remain isolated; no browser extra is installed in them.

## R142: observable terminal fields

R141 was committed/pushed as `5f5637e`, with matching GitHub mirror object.
R142 strengthens the three existing native histories with terminal orthographic
projection, fixed eye (11,2,3), center (.5,.4,1.3) and requested up (0,1,1).
The reference projects up onto the plane perpendicular to eye-minus-center and
normalizes it using independent scalar arithmetic. All native coordinates,
projection and revision must match before the independent caller round trip;
the full snapshot must remain stable afterward. Earlier partial-position,
unit-length, orthogonality and positive-up-z assertions remain.

Six bounded native regressions intentionally drop projection or up fields after
queue merging across the three inspection boundaries. The intended field must
fail the shared comparator; every unaffected field and the subsequent snapshot
are checked separately. The actual snapshot is never patched into a healthy
result. The test-page provider is restored by exact ownership in a finally
block before independent caller/cleanup work; frontend/backend gates remain.

A fresh R141-source baseline reconfirms six escaped field losses and three
healthy controls in Chromium, consistent with the preceding dual-stack/engine
review's 24 escaped losses. The strengthened current-stack Chromium witness
passes all nine healthy/loss-detection cases. Final dual-stack qualification
below confirms every injected loss is detected. The companion adds a NumPy derivation and numerical checks,
including proof that the chosen up orientation differs from its default.

## Hosted R141 follow-up and resumed validation

R141 run [50872807234](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50872807234)
qualifies exact source `5f5637e7b18a7fd60d7cb82bc4b657fa70570d0d`.
Both core compatibility jobs, JavaScript and three full browser jobs succeed.
This independently confirms the corrected default core dependency boundary.
Minimum WebKit reports one failure / 887 passes: R137's negative readiness
assertion accepted an empty transitional HTML result, followed by JSON parsing
of the empty string. It is a test publication race, not an observed cleanup
failure. R142's validation follow-up waits for the complete callback packet;
all physical-attempt/error/foreign-owner/cleanup predicates remain unchanged.
The same publisher is used by R132 callback and R134 provider witnesses, so
they use the shared complete-packet reader as well. Six native regressions cover
both case types through ready → empty → packet, empty → packet and an already
complete packet, without extending existing timeout budgets.

An automatic approval-review quota interruption paused R142 qualification before
the next command executed. On resumption the original compatibility containers
had been removed. Replacement task containers use the same digest-pinned Python
images and constraint snapshots; clean core-only and browser-equipped environments
are rebuilt separately. Earlier R141 evidence and the R142 focused/baseline logs
remain retained. Final acceptance below concerns the rebuilt environments.

## Final local acceptance

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both rebuilt Linux endpoints use Bokeh 3.10.2. Core environments contain only
the default core/dev/notebook dependencies; automation stays in separate base
environments. Recorded package inventories and absence checks make that split
explicit. Pip check succeeds for all four environments.

| Final check | Result |
| --- | --- |
| Full clean-core Python | 2,530 passed per stack, with no browser packages installed |
| Shipped JavaScript | 934 passed; runtime JavaScript bytes unchanged |
| Notebook/template source validation | All 64 sources checked per stack |
| Affected notebook execution | Companion, lifecycle and signal books pass per stack; six actual core-kernel executions |
| Native camera/cleanup/navigation/publication matrix | 73 per engine/stack, 292 successful executions |
| Non-default camera controls within that matrix | Three per engine/stack; 12 successful native geometry histories |
| Field-loss sensitivity within that matrix | Six per engine/stack; all 24 injected projection/up losses detected |
| Publication readiness within that matrix | Six per engine/stack; 24 ready/empty/complete controls pass |
| Complete shipped browser inventory | 900 cases; final-source full hosted matrix is separate |
| Fresh editable/isolated-wheel smoke | Both stacks pass imports, assets, 2D/3D models and cleanup |
| Source/wheel integrity | All 34 Python/JavaScript files match per stack; manifests match across stacks |
| README metadata | Exact 4,611-byte UTF-8 source matches both wheel descriptions |

JUnit was independently inspected: zero errors, failures or skips in final core
and targeted native runs. Strict frontend/backend error collection and the
acknowledged zero-connection server shutdown remain enforced; the retained
server logs include the final shutdown acknowledgement. Existing deprecation
warnings remain visible. Production code, dependency bounds, original physical
cleanup assertions and CI workflow gates have no diff.

R141 independently passed full clean core, 148 native executions and six actual
core-kernel notebook executions before its canonical push. R142's final counts
above include repeated controls and the newly related publication paths. The
focused pre-pause nine-case run and escaped-loss baseline are supplemental
exploratory evidence, not added to the final matrix counts.

Generated evidence stays ignored under build/quality/r141-*-evidence and
build/quality/r142-*-evidence: JUnit, core dependency inventories, versions,
package smoke, distributions, exact source/wheel/README hashes and strict server
logs. Executed notebook copies stay under build/executed. The committed companion
has cleared outputs, stable cell IDs and portable Python kernel metadata.

Reproduction uses two separate environments per endpoint. In a core-only venv:

```text
python -m pip install --no-build-isolation -c ci/constraints-current.txt -e ".[dev,notebooks]"
python -m pip check
python -m pytest tests alg_graphs/tests
python scripts/check_notebooks.py
```

Use the minimum constraints for the other endpoint. Execute the companion,
lifecycle and signal notebooks with that environment's explicit Python kernel;
verify its interpreter and absent optional browser packages. In the separate
browser environment install the browser extra with ci/constraints-browser.txt:

```text
python -m pytest tests/browser --ui --browser chromium -k "r136_camera or r137_callback or r139_multifield or r142_native or r140_documentation or r132_public_close or r134_gui_close or r142_review_packet"
python -m pytest tests/browser --ui --browser webkit -k "r136_camera or r137_callback or r139_multifield or r142_native or r140_documentation or r132_public_close or r134_gui_close or r142_review_packet"
```

Run the five JavaScript suites listed in CONTRIBUTING.md, build fresh
distributions and run scripts/check_package.py with the matching endpoint
constraints. All 63 notebook executions also passed in each hosted R141
compatibility job; the final local execution above is explicitly the affected
three books per endpoint, including the strengthened new mathematical cells.

## Ordered delivery and hosted handoff

| Checkpoint | Commit |
| --- | --- |
| R141, verified and canonically pushed with mirror parity | `5f5637e` |
| R142, final qualification and this report | Final checkpoint accompanying this report |

The final push uses codex/viewer-r141-r142. Its
[new hosted matrix](https://github.com/ea42gh/algebraicgraphtheory/actions?query=branch%3Acodex%2Fviewer-r141-r142)
qualifies the final exact head independently. R141's successful core jobs and
its minimum-WebKit publication-race failure are preserved as predecessor
evidence. They are not an all-green claim for R142's full hosted source.

## Engineering assessment: 4.6/5

The same seven equally weighted criteria total **32.2 / 7 = 4.60**, recovering
from the independent **4.4/5** assessment. Core test ownership is corrected and
verified in the declared default environments, non-default field application
is observable, and the related JSON publication race is covered. This is an
engineering assessment, not certification or unconditional release approval.

| Criterion | / 5 | Basis and limit |
| --- | --- | --- |
| Runtime correctness | 4.9 | Production bytes remain unchanged; stronger real native geometry and kernel checks pass. |
| Ownership/recovery | 4.9 | Independent caller, callback/provider cancellation, foreign ownership and physical cleanup predicates remain healthy. |
| Performance architecture | 4.0 | No runtime overhead added; representative p95/heap/GPU budgets remain unqualified. |
| Maintainability | 4.3 | One pure shared comparator replaces whole-UI-module loading; shared packet readiness has one clear owner. Private framework adapters remain debt. |
| Test effectiveness | 4.9 | Core import guard, independent non-default geometry, detected field losses and transient publication controls are source-qualified. Finite histories remain. |
| Dependency compatibility | 4.7 | Both clean pinned stacks pass; R141's two hosted core jobs independently confirm the fixed declared dependency split. Broader combinations remain unqualified. |
| Release confidence | 4.5 | Final local acceptance passes; the new full hosted matrix and external release gates still need completion. |

To improve further, finish the exact final-source hosted matrix, establish
matched representative 2D/3D p50/p95 and retained-memory/GPU budgets, and reduce
private integration through supported upstream hooks with removal criteria.
Qualify intended dependency combinations or narrow support, then complete native
Windows/macOS focus, spoken screen-reader and physical GPU lifecycle checks.
The author retains license/release decisions. These changes add no private
Panel override and establish no upstream Plotly/HoloViews bug.
