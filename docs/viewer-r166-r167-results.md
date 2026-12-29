# R166–R167 validation results

Completed the [ordered plan](viewer-r166-r167-plan.md). The [preceding review](viewer-r164-r165-review.md) records the defects and the lower 4.6/5 assessment. R166 is commit **b94f1be**; R167 runtime/tests are **53d0a0f1a7b9bae455d8e5b3146599ac608c43a1**. Subsequent qualification edits are documentation only.

The subsequent [independent review](viewer-r166-r167-review.md) records R168–R171 and a revised rating. It also records the subsequently successful exact-head Actions run 52632079042 (all twelve jobs), with independent artifact audits. The assessment and pending-hosted statements below are implementation-time evidence, with their source and scope preserved.

## Behavior and regression sensitivity

**R166:** legitimate reentrant public size commands now queue through the GUI owner. Publication snapshots the committed figure layout, projects that size through existing source-specific widget guards and records the actual successfully published dimensions. Foreign observers remain active. Two distinct commands publish twice; a numeric/native echo of one target does not double-publish. Throwing-publication repair remains supported. Sixteen new Python cases cover Height/Width, 2D/3D, public pane observer reentry, property/release ordering and failed-publication repair. Before correction, the new regression reproduces GUI height 602 versus retained figure 601. The complete focused R164/R166 set passes 43 cases per stack; final strengthened R166 assertions pass 16 per stack.

**R167:** the native bridge records each provider/namespace before registration. Callbacks activate only after all three registrations complete. Retirement makes them inert before physical cleanup; acquisition in progress defers physical release until the provider returns, covering late effects from reentrant disposal. Independent cleanup stages are attempted even when another fails. Successful releases leave the inventory; failed releases remain retryable after provider repair. A pass attempts each binding once and blocks replacement while an older namespace release is unfinished. Single errors retain identity; multiple failures are reported together. Observer disconnect and pending frame cancellation are independently retryable.

Thirty-six new shipped-script tests cover all start/change/end acquisition boundaries before/after effect, reentrant disposal/removal/replacement, multiple providers, combined primary/rollback errors, release repair, replacement/removal, inactive acquisition callbacks, observer failure and frame cancellation. Against the preceding script, 34 of 46 bridge cases fail; the corrected script passes all 46. The full five-file JavaScript suite passes **1,000 tests**, zero failures/skips, on Node 25.2.1. Hosted CI separately exercises Node 22.

Native provider-failure checks execute the production script against actual noUiSlider APIs in isolated owned namespaces with controlled owner-view inventories for reentrant traversal. Actual GUI close/remount is verified separately. All registration boundaries and disposal failures are exercised before/after effect. After repair and explicit retry, or reentrant retirement before final disposal, real keyboard and pointer input invoke zero owned retired handlers; independent callers receive one keyboard event and two total change events after pointer input. Sequence remains zero for the retired isolated owner; the actual GUI continues to update. The final witness requires the exact injected exception, rejecting unrelated setup failures. Provider decorators are test fixtures, not production overrides.

## Completed local qualification

| Gate | Minimum | Current |
| --- | ---: | ---: |
| Full Python tests; zero failures/errors/skips | 2,749 | 2,749 |
| Executed notebooks, actual core interpreter | 67 | 67 |
| Metadata inventory including authoring template | 68 | 68 |
| R166 native initial / final assertions | 80 / 8 | 80 / 8 |
| R167 broad / final native interactions | 128 / 68 | 128 / 68 |
| Fresh R166 / R167 native packets inspected in companion | 8 / 48 | 8 / 48 |
| Source / isolated wheel, 2D/3D imports and cleanup | pass | pass |
| Matching committed source files in container | 146 | 146 |

Native runs cover Chromium/WebKit and 2D/3D. Broad R167 validation includes repeated size targets under both throttling policies, camera repeated/rapid/angular/keyboard/pointer releases, dynamic remount and close. An intermediate 32-case witness run also passes after strengthening exception identity. Final inspection added twelve sensitive cases for reentrant removal/replacement during registration and moved logical retirement before the acquisition/release busy guard; all twelve fail before that adjustment and pass afterward. The final 68-case native run requalifies the corrected script, exact fault witnesses, reentrant removal/replacement, R166, camera repeated releases, remount and close. Counts above are separate invocations with overlapping cases, not disjoint coverage totals. All retained receipts show closed/error-free frontends, with clean backend logs and acknowledged connections=0 shutdown. Final fresh native packets (8 R166 and 48 R167 per stack) also pass the companion notebook on both core kernels.

Full Python coverage is unchanged by the final JavaScript retirement-order adjustment: Python implementation/test sources are identical. The affected 43 R164/R166 Python cases, 258 repository checks, updated companion notebook, complete JavaScript suite, native interactions and package/import/asset checks were rerun afterward. Other notebook cell sources are unchanged; their retained executions remain applicable. The 67 executed notebooks match exact source cell contents, execute every nonempty code cell and contain no error outputs. Core kernels have no optional browser dependencies. Source and isolated-wheel smoke pass both dimensions with one GUI publication; all 35 Python/JS wheel assets and the 4,611-byte README equal source. Dependency snapshots equal the pins. Existing framework deprecation warnings remain visible; intentional NumPy shape/dtype mutation tests also warn on current. No skips mask failures. Raw reports, traces, wheels and executed notebooks remain ignored under build/; the committed companion notebook has cleared outputs.

Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0 / Bokeh 3.10.2 / NumPy 1.26.0 / NetworkX 3.2. Current: Python 3.15.3 / Panel 1.12.0 / Param 2.6.0 / Plotly 7.3.0 / Bokeh 3.10.2 / NumPy 2.5.5 / NetworkX 3.7. Dependency floors and public APIs are unchanged.

## Hosted status and limits

[Actions run 52589218496](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52589218496) remains completed success at **1ba3eeb670fc317613ad3feba18b34fbd8055e86**, all twelve jobs green; its artifacts were independently audited in the preceding review. It qualifies that predecessor. Publishing this batch starts a new exact-head run: new-source hosted results remain pending. The expanded inventory is 1,056 cases per endpoint/engine lane, 528 per shard, or 4,224 planned executions across four lanes; these are not claimed as completed local full-matrix coverage.

R166/R167 are application queue and ownership fixes, not established Panel, Plotly or HoloViews bugs. No retired raw-pane adapter/dispatcher is restored, no read-only frontend property is written, and no global throttling policy, camera target or timeout is changed. No forced click, input retry or Plotly-promise drain is introduced. Existing private view traversal/noUi and other compatibility boundaries remain explicit in the [retirement register](viewer-upstream-retirement.md); no upstream PR is submitted.

The fault witnesses prove the native journal's registration, retirement and explicit retry behavior against real APIs. They do not add a cross-language physical-disposal acknowledgement protocol: Python close alone does not establish that an asynchronous browser provider exception was acknowledged, or that repair can run after a browser process is gone. Normal public GUI close/remount and clean process shutdown are separately verified. No spontaneous native API defect or unbounded process leak is claimed. Native Windows/macOS UI, spoken screen-reader, physical GPU and deployed-platform qualification remain open; Linux software-rendered browser checks do not close those gates.

## Rating and next improvements

**4.7/5**, up from the independent review's 4.6, based on corrected state/ownership and sensitive both-stack qualification. Correctness 4.8, lifecycle/testing 4.8, maintainability 4.4, performance evidence 4.6 and compatibility 4.8 average to 4.7 after rounding. This is an engineering assessment, with exact-head hosted qualification pending.

To improve further, qualify supported public release/disposal APIs and retire private traversal/projection/lifecycle hooks; measure quiet/active observer work and representative end-to-end p95/retained memory against explicit budgets; complete native desktop, AT and GPU checks. Localize the older rare rapid-camera timeout through bounded evidence rather than enlarging targets/timeouts. Passing the covered rapid-release histories does not attribute or close that older gate. Repeating green tests alone cannot establish those remaining results.
