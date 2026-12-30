# R168–R171 validation results

Implementation and local final qualification are complete; publication is recorded below. Follow the [ordered plan](viewer-r168-r171-plan.md) and [independent findings](viewer-r166-r167-review.md). The successful predecessor Actions run at 379554d does not qualify new changes.

## R168 — completed local step

Failed publication remains pending until success. Size deduplication now checks retained figure and pane dimensions as well as the last successful tuple; reentrant cached-target receipts queue repair even while publication is in progress. Actual-size snapshots and source-specific widget guards are preserved.

All 24 new Python regressions pass per stack; restoring only the three preceding size/publication handlers in an isolated process makes all 24 fail. The earlier 63-case R164/R166/R168 focus set also passes both stacks. Final native validation passes 28 cases per stack (16 new R168 histories, eight R166 histories and four size/close checks), with zero failures/errors/skips, closed/error-free frontends and clean acknowledged connections=0 backend shutdown. Both core kernels execute the cleared companion and inspect 16 fresh R168 packets.

An existing R166 current-stack Chromium 3D width witness initially sampled 621 before Plotly completed the requested 622 layout; later samples were 622. It now waits for the requested native layout before taking its baseline. This adds no gesture retry, forced state or timeout increase. The corrected complete 28-case run passes both stacks. Generated diagnostics remain ignored.



## R169 — completed local step

A live view now reuses its prepared native owner across layout calls, including reentry during registration. Terminal replacement waits until no setup/reconciliation/release call is in flight and every resource is released; failed cleanup remains reachable for explicit repair. Fresh terminal owners get a per-view generation namespace. Normal layout calls preserve pointer revision and avoid native on/off/disconnect churn. No global registry or third-party method patch is introduced.

The native provider fixture now stores additive callback lists like noUiSlider. Twenty-one new bridge cases cover all registration boundaries before/after effect with repeated layout reentry, gesture epoch continuity, failed old cleanup, terminal reentry and later recovery. Fifteen fail against the preceding script; all 67 bridge tests pass with R169. The full JavaScript suite passes 1,021 cases.

Both stacks pass 96 browser cases, including 24 new real-API reentry witnesses, 48 prior fault/retirement witnesses, repeated/rapid/angular/pointer camera releases, remount and close. All frontend receipts are closed/error-free and backend shutdown is clean and acknowledged. Each actual core kernel also executes the companion and validates 24 fresh R169 packets. The production scripts do not replace an active owner to solve a lifecycle problem; they retain one owner until terminal disposal is complete.



## R170 — completed local step

Queued animation frames now have prepared tickets distinct from explicit reconciliation. Manual reconciliation cancels its exact queued ticket; scheduled callbacks consume only their matching ticket. A dequeued old callback cannot clear a newer handle. Cancellation failures retain retry ownership, and close during handle acquisition retires immediately and cancels the returned late handle. Independent notification/frame owners survive.

Nine new scheduler cases pass; eight fail against the R169 script. All 76 bridge tests and the full 1,030-case JavaScript suite pass. Both stacks pass 40 browser cases (eight real-frame witnesses, 24 R169 reentry cases, remount and close). Real native observations now show one queued frame cancelled, zero pending/late owned work after close and one surviving independent caller frame. All receipts and acknowledged backend shutdowns are clean. The companion executes on both actual core kernels and inspects 32 fresh R169/R170 packets.



## R171 — completed local step

Observer reconciliation now separates attempted observations from confirmed roots. An uncertain observation remains retryable; removal retires known callbacks before observer effects, and scheduler, API and observer failures are reported together. Incomplete discovery preserves unvisited live bindings. Serial ownership prevents an older reentrant inventory from overwriting the latest one. Close during observation defers physical disconnection until the provider returns, retaining ownership throughout. No additional global registry or private framework override is introduced.

Fifteen new bridge cases cover before/after-effect observation and disconnection failures, combined independent failures, reentrant inventory changes, incomplete discovery, and close during observation. Twelve fail against R170; all 91 bridge tests and all 1,045 JavaScript tests pass with R171. The provider fixture now tracks physically observed roots per observer, rather than approximating disconnect with a counter alone.

Both stacks pass 24 focused browser cases using real MutationObserver and noUi APIs, across both engines and dimensions. Failed observations recover; removed callbacks become inactive independently of observer failures; independent caller subscriptions survive; repaired terminal disposal leaves zero observed roots. All frontend receipts are closed/error-free and backend shutdown is clean and acknowledged. Both actual core kernels execute the companion and validate 24 fresh R171 packets. These are controlled provider faults; they do not establish an upstream framework defect or a cross-language physical-disposal acknowledgement protocol.

Final combined qualification is complete as recorded below.

## Final qualification scope

Runtime/test/course source is frozen at **56b866e**. All 147 selected runtime, test, notebook, packaging and CI files match that exact Git commit and both containers after normalized text comparison. R168 is b16de99, R169 is 727ae89, R170 is 6b9a603 and R171 is 56b866e; the later qualification commit changes documentation only. The companion notebook is output-cleared in Git; executed copies, logs, receipts, JUnit, wheel artifacts and sensitivity probes remain ignored under build/quality.

| Qualification | Minimum | Current |
| --- | --- | --- |
| Python / Panel / Param / Plotly | 3.12.16 / 1.11.0 / 2.1.0 / 5.24.0 | 3.15.3 / 1.12.0 / 2.6.0 / 7.3.0 |
| Full Python tests | 2,773 passed | 2,773 passed |
| Executed course/viewer notebooks | 68 passed | 68 passed |
| Source and isolated-wheel smoke | passed | passed |
| Exact wheel runtime assets / README | 35 / 4,611 bytes | 35 / 4,611 bytes |

Python JUnit has zero failures/errors/skips on both stacks. Notebook metadata/template checks cover 69 files; all 68 course/viewer notebooks execute with their exact source cells, every nonempty code cell executed and no error outputs. Kernel launch proof identifies the actual pinned core interpreter with no browser extras. All source/isolated-wheel imports and 2D/3D smoke checks pass, with one GUI publication per dimension and matching pinned versions. All 1,045 JavaScript cases pass locally on Node 25.2.1; the new hosted Node 22 run is a separate pending gate.

Both stacks pass the final **152-case affected browser run** across Chromium/WebKit and 2D/3D: eight R166, 48 R167, 16 R168, 24 R169, eight R170, 24 R171, 16 camera and eight remount/size/close cases. There are zero failures/errors/skips; 2,032 unrelated cases were deselected, not skipped. Each run has 152 fresh closed/error-free frontend receipts and one clean backend log with acknowledged connections=0 shutdown. Each actual core kernel then executes the companion and checks the 72 fresh R168–R171 packets against their matching final-run frontend identities. These are final-source acceptance runs, separate from the per-step runs above.

The local qualification platform is Linux aarch64 software rendering. No native desktop, spoken assistive-technology or physical GPU qualification is inferred. Existing dependency deprecation warnings remain visible (including Panel button_type and a pytest fixture deprecation); Python and browser runs have no failures. Kernel launch warnings are retained in logs.

Predecessor [Actions 52632079042](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52632079042) is confirmed successful in all twelve jobs at 379554d and was independently artifact-audited. It does not qualify 56b866e. The batch is pushed to canonical GitLab and synchronized through its native GitHub mirror after this documentation commit. The resulting exact-head hosted run must pass independently; consult GitHub Actions for its current status.

## Assessment and remaining limits

**4.7/5**, up from the independent predecessor review's 4.6. This is an implementation assessment, not a new independent review or release certification.

| Criterion | Rating / 5 | Evidence and remaining limit |
| --- | ---: | --- |
| Correctness and interaction completeness | 4.8 | Sensitive failed-publication and native recovery histories pass; the older rare rapid-camera timeout remains unlocalized |
| Lifecycle and failure testing | 4.8 | Exact callback, frame and observer ownership survives reentry and controlled independent provider faults; Python disposal is not native physical acknowledgement |
| Maintainability | 4.5 | One live installation avoids replacement complexity; the view-tree/noUi and other private boundaries remain |
| Performance evidence | 4.6 | Stable ownership avoids registration/disconnection churn structurally; no new measured latency or memory claim |
| Compatibility qualification | 4.8 | Both pinned local stacks pass; new hosted and deployed-platform qualification remain distinct |

The mean is 4.7. Higher confidence requires a supported public native release/disposal/readiness path and actual retirement of the remaining private boundaries; representative end-to-end p95, quiet/active observer cost and retained-memory budgets; and native Windows/macOS, spoken screen-reader and physical GPU lifecycle evidence. The covered rapid-camera histories pass, but do not attribute or close the older intermittent timeout. Native failure tests explicitly repair retained owners; they do not prove an application-level cross-language physical-disposal acknowledgement protocol.

These changes fix application ownership and recovery defects. They do not establish Panel, Plotly or HoloViews bugs, and do not add a HoloViews rendering path. Existing compatibility code for view/child/shadow/noUi integration, watcher/model cleanup, nullable inputs, camera/viewport, Plotly preparation/equality/hooks, tabs/CSP and ARIA/CSS remains subject to the [retirement register](viewer-upstream-retirement.md). Deferred Panel PR candidates stay recorded for later consideration; no upstream issue or PR is submitted.
