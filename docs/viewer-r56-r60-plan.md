# R56–R60 implementation and verification plan

Baseline: 30f091e. Address the independent review findings in the order below.
Each step has failing-before-fix regressions, an extended cleared verification
notebook, native Chromium/WebKit checks on both pinned dependency stacks, recorded
results, and an individual commit/push. Root pyproject.toml and ci constraints
remain the dependency source of truth. Preserve caller graph data, widget/model
identity, existing update ownership and supported public APIs.

| Order | Finding | Design and acceptance |
| --- | --- | --- |
| R56 | Shortest-path arithmetic overflow | Share finite nonnegative native cost normalization with diameter. Wrap the one Dijkstra search with on-demand normalization, not an eager graph copy/scan. Preserve callable None edge hiding, named unit defaults, parallel minima and reverse views. Reject named invalid/nonfinite costs and nonfinite/unrepresentable distances explicitly. Verify exact NumPy integer sums, floats, callable/named weights, directed/reverse/multigraph behavior, input immutability and a one-search budget. |
| R57 | False-green backend cleanup | Capture stable callback owners/resources without cleared script globals. Add a reusable test-server log check that fails on unexpected backend lifecycle errors after teardown, plus actual session-expiration assertions. Cover GUI, standalone renderer, runtime-palette and cleanup-victim ownership while preserving caller resources. Do not waive known errors or merely grep all framework warnings. |
| R58 | Label-derived validation | Replace title parsing with explicit LiteralInput validation metadata and live caller labels. Preserve user text containing invalid/wrong type, clear obsolete owned ARIA attributes when labels/status clear, and retain actual validation/error recovery. Cover nonliteral, literal, empty-title and rename cases. |
| R59 | Nested retirement leaks | Discover relevant layout objects parameters through one capability/type boundary rather than a Row/Column/Tabs whitelist. Track nested addition/removal/replacement, release only owned subscriptions and demonstrate weakref collection without unrelated edits/manual refresh. Cover FlexBox, GridBox and Accordion where supported on both stacks. |
| R60 | SAVED-state contrast | Give the owned saved-success state adequate normal-text contrast at initial state transition. Preserve primary styling and focus. Verify computed contrast for SAVE/RESTORE success, hover/focus and reset; retain the existing 4.5:1 threshold. |

Shortest paths will require finite nonnegative real named costs when examined;
missing named costs remain one. Named None is explicitly rejected, matching the
diameter policy; callable None continues to hide an edge. NumPy integers become
exact Python integers; NumPy floats must fit float64. Infinite accumulated
floating results raise ValueError. Unreachable graph regions are not pre-scanned.

Verification notebook: notebooks/viewer_r56_r60_remediation.ipynb. Generated
outputs, diagnostic scripts and logs stay ignored under build/. Execute the
notebook after every step on minimum/current, and drive affected controls in
both actual browser engines. R56 verification may observe the already documented
R57 fixture cleanup errors; record them until R57 fixes the harness and callbacks.
After R57, unexpected backend lifecycle failures are test failures.

Finish with complete Python/frontend/source checks and broad browser coverage
on both stacks. Keep actual hosted CI, 100 ms p95, spoken screen-reader,
Safari/macOS/deployed-platform and GPU-allocation release gates separate from
local correctness. Restore task-started compatibility containers to their initial
stopped state; leave the user course container/kernels untouched.

## Execution

### R56 — complete

The shared finite cost normalizer is applied on demand by one Dijkstra search.
No adjacency copy or unreachable-region scan is added. Exact NumPy integer
accumulation, callable hiding, defaults, parallel minima and reverse views are
preserved. Named invalid costs and unrepresentable distances reject explicitly;
caller attributes retain their original scalar objects. The source-search budget
regression still requires exactly one search and forbids target-by-target calls.

Fifty regressions were added; 49 failed before the fix. Each pinned stack passes
all 113 graph-property tests, two 2D/3D cases in Chromium and two in WebKit, and
execution of the cleared companion notebook. Host graph-property checks pass.
The already reviewed R57 test-app lifecycle errors remain at this step; these
browser passes are not claimed as clean session-teardown evidence. Raw results:
build/quality/r56-*.

### R57 — complete

Session callbacks capture their owners, dictionaries, registry and palette name;
no cleanup action depends on cleared script globals. The owned-server context
checks lifecycle failures and application startup failures after teardown, while
retaining unrelated deprecation/sizing warnings and preserving borrowed servers.
Nine initial regressions failed before the fix; all 18 harness tests now pass.

Each pinned stack passes eight selected Chromium cases and eight WebKit cases,
including true session expiration of GUI/standalone/child renderers, runtime
registry recovery, interrupted cleanup and the R56 route. Audits identify the
connected session rather than accepting an earlier HTTP-created session's report.
The dedicated server uses a 2-second unused-session lifetime to allow initial
document delivery; the test verifies the session is alive before disconnecting
and waits for that exact session's root/palette/caller-callback results. Backend
log guards remain enabled for all local browser workflows. Notebook execution
passes on both stacks. Raw evidence: build/quality/r57-*.

### R58 — complete

Accessibility now receives explicit LiteralInput validation metadata; no title
substring determines invalidity. The owned signal literal adapter delegates
parsing and conversion to Panel while preserving caller labels independently of
native decorations. An explicit state Param covers recovery without a label
change, including rename-while-invalid. The adapter uses the existing name/label
capability boundary and does not replace mounted widgets or parser behavior.

Input and spinner ARIA names/status are owned and restored on clearing,
retirement and disposal; subsequent caller edits survive. Six new Python
regressions failed before the fix. Four frontend regressions cover typed state,
blank/retired names, caller edits and original semantic restoration. All 64
shipped frontend tests pass. Each stack passes 63 focused Python cases, 12 cases
in each browser engine, and notebook execution. The initial cross-stack run
caught unchanged-title recovery; an explicit state event fixed it and the full
selection was rerun on both endpoints. Backend lifecycle guards pass throughout.
Raw results: build/quality/r58-*.

### R59 — complete

The subscription inventory discovers list-valued objects Params rather than
naming layout classes. FlexBox, GridBox and Accordion insertion, removal,
replacement and container retirement share the existing ownership path. Only
owned watchers are released; caller label callbacks survive retirement.

All 12 new regressions failed before the fix. Each stack passes 75 focused
Python cases, six cases in each browser engine, and notebook execution. Weakref
checks collect retired controls without another label edit or accessibility
refresh. Browser checks edit all three nested layouts in the existing bounded
Signal viewport, remove their fields, and check collection on the next request;
notebook checks flush ordinary comm transport before GC. The initial browser
fixture's extra unbounded tab/closed Accordion was corrected without changing
production layout policy or bypassing pointer/visibility assertions. Session
expiration and backend log guards remain clean. Raw evidence: build/quality/r59-*.

Pending: R60.
