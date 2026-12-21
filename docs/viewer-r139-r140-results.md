# R139–R140 verification and assessment

Implements the [ordered plan](viewer-r139-r140-plan.md) from independent review
`2d45022`. Production viewer code, dependency bounds and workflow gates remain
unchanged. GitLab is canonical; GitHub is its native push mirror.

## R139: full native camera stability

The original R136 witness now compares all three native vectors and projection
after an independent caller/server event. Three additional native witnesses
cover two nested receipts during payload, promise and scheduled inspection.
Newest eye/center/projection/revision overlap wins; the older disjoint center
field survives. Assertions verify normalized up-vector geometry and compare
full camera plus scene revision after the independent round trip. Absolute
coordinate tolerance is 1e-6, with no relative tolerance.

Seven assertion-sensitivity cases cover a healthy control and drift in eye,
two center coordinates, up, projection and revision. Substituting the original
partial eye.x predicate misses five drift cases while both controls pass; the
new assertion rejects all six drifts. This demonstrates the coverage defect,
not a new failure of the corrected production runtime. R139 adds a cleared
companion with multi-field kernel publication, live controls and 2D/3D cleanup.
Kernel publication and native-rendering evidence remain explicitly distinct.

Both pinned endpoints pass 109 configuration/course integration tests and all
63 notebook/template source checks. The companion, lifecycle and signal
notebooks execute on both endpoints. All 38 targeted native cases pass on each
engine/endpoint: 152 successful executions across Chromium/WebKit and both stacks.
Strict frontend/backend errors and acknowledged zero-connection shutdown remain
enforced. The shipped browser inventory is now 886 cases; the unchanged
JavaScript suites pass all 934 cases.

## R140: contributor status

After the verified R139 checkpoint `5748191`, README and AGENTS now share
[Current viewer status](viewer-status.md). Stable project rules, teaching
conventions and verification instructions remain in AGENTS; historical migration
notes and the old README review index are preserved in a clearly dated archive.
The status page points to one active plan/results pair, the latest independent
review and compatibility/release limitations. Exact counts and hosted conclusions
stay in source-qualified results rather than another mutable contributor summary.

Two parametrized navigation regressions fail on the old entrypoints and pass on
both corrected endpoints. They verify one shared status destination, live local
plan/results/review/compatibility/history links and paths inside the repository,
without pinning the test to another generation of review numbers or counts.
The companion adds current-status navigation and an exercise distinguishing
completed evidence from hardware/assistive-technology release gates.

Two additional shipped browser cases render the repository Markdown locally and
navigate README/AGENTS → status → each of the five evidence/history destinations,
then return. All eight executions pass across both engines/stacks. Request
interception keeps this check local, using the installed Markdown renderer and
the actual source links. Its scope is local rendered navigation; hosted Markdown
rendering and a deployed documentation site remain separate qualifications.

## Hosted follow-up

Exact runtime `7b6ec9269d0eef256b23e6906f3287516c5a4530` is checked by
[50846295254](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50846295254).
Both compatibility jobs pass, each with 2,520 Python tests, all notebook execution
and editable/isolated-wheel smoke. The JavaScript job passes all 934 cases.
All seven jobs have now completed successfully for that exact source. Each of
the four browser jobs passes all 883 cases (3,532 executions across two stacks
and two engines), retaining strict frontend/backend and acknowledged shutdown
gates. All four completed job conclusions and their 883-pass logs were checked
independently. These are correctness/compatibility runs, not representative
viewer-latency or retained-memory benchmarks.

The new branch preserved the original run throughout. R139 `5748191` was pushed
canonically and matched at the GitHub mirror, starting intermediate run
[50852839654](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50852839654).
Final R140 publication triggers its own matrix on this branch; the completed
predecessor is not an all-green hosted claim for the newly added test/notebook/
documentation inventory. Verify the final run's exact head SHA after the push.

## Final local acceptance

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both pinned Linux endpoints use Bokeh 3.10.2.

| Check | Result |
| --- | --- |
| Full Python | 2,529 passed per stack, including the seven snapshot-sensitivity and two entrypoint regressions |
| Shipped JavaScript | 934 passed |
| Notebook/template source inventory | All 63 checked per stack |
| Executed course/verification notebooks | All 62 per stack, including updated companion/lifecycle/signal |
| Final native camera/cleanup/representative controls | 46 per engine/stack, 184 successful executions |
| Rendered contributor navigation | Two per engine/stack, eight successful executions |
| Final native total | 192 successful executions; 888 cases in the complete shipped inventory |
| Fresh editable and isolated-wheel smoke | Both stacks pass imports, assets, 2D/3D models and cleanup |
| Source/wheel integrity | All 34 Python/JavaScript files match per stack |
| README metadata | Exact 4,611-byte UTF-8 source matches wheel description on both stacks |

The final matrix retains frontend error collection, backend log checks and
acknowledged zero-connection shutdown. JUnit was independently inspected for
zero errors, failures and skips. Existing dependency deprecation warnings remain
visible. No original assertion, timeout, workflow gate or dependency bound is
weakened. Production code is unchanged from the reviewed runtime.

R139's earlier checkpoint separately passed 152 native executions, 109 selected
configuration/course tests and its three affected notebook executions per stack.
The final acceptance above is R140's qualification of the completed source; it
includes repeated controls. Generated evidence is ignored under
`build/quality/r139-r140-{current,minimum312}-evidence`, with JUnit, strict server
logs, versions, package smoke, wheel/source hashes and fresh distributions.
Raw logs, sensitivity diagnostics and executed notebooks remain under build.
The committed companion has cleared outputs and Python kernel metadata.

Reproduction in each pinned endpoint:

```text
python -m pytest tests alg_graphs/tests
node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/slider_commits.test.cjs alg_graphs/tests/viewport.test.cjs
python scripts/check_notebooks.py --execute
python -m pytest tests/browser --ui --browser chromium -k "r136_camera or r137_callback or r139_multifield or r132_public_close or owned_camera_burst or first_drag_survives or r140_documentation"
python -m pytest tests/browser --ui --browser webkit -k "r136_camera or r137_callback or r139_multifield or r132_public_close or owned_camera_burst or first_drag_survives or r140_documentation"
```

Build fresh distributions and use scripts/check_package.py with the endpoint's
ci/constraints file, following [compatibility](viewer-compatibility.md).

| Ordered checkpoint | Commit |
| --- | --- |
| R139, verified and canonically pushed with mirror parity | `5748191` |
| R140, all final checks above | Final checkpoint accompanying this report |

The final push is on `codex/viewer-r139-r140`; verify its exact head against the
[new branch's hosted matrix](https://github.com/ea42gh/algebraicgraphtheory/actions?query=branch%3Acodex%2Fviewer-r139-r140).
Its new hosted run is separate from the completed seven-job predecessor. No
claim of final-source hosted completion is made before that run finishes.

## Engineering assessment: 4.6/5

The same seven equally weighted criteria total **32.2 / 7 = 4.60**. The prior
independent assessment was 32.0 / 7 = 4.57, also rounded to 4.6/5. Coverage and
maintainability improve modestly; closing two non-blocking findings does not
justify an automatic jump to another rounded grade. This is an engineering
judgment, not certification or an unconditional release approval.

| Criterion | / 5 | Basis |
| --- | --- | --- |
| Correctness | 4.9 | Existing corrected runtime remains unchanged and passes full Python/notebook plus stronger native geometry checks. |
| Ownership/recovery | 4.9 | Callback/cancellation/retry and independent caller controls remain qualified on both stacks/engines. |
| Performance architecture | 4.0 | No new runtime overhead; representative latency/retained-heap and physical GPU budgets remain unqualified. |
| Maintainability | 4.3 | Shared contributor status and preserved dated history close the stale-handoff issue; private adapter complexity remains. |
| Test effectiveness | 4.9 | Full camera/revision stability witnesses and mutation sensitivity close R139; local rendered navigation verifies the shared status entrypoint. |
| Dependency compatibility | 4.7 | Both exact pinned stacks pass; the reviewed runtime also passes all seven hosted jobs. Wider combinations/platforms remain unqualified. |
| Release confidence | 4.5 | Final local acceptance is complete; the final-source hosted matrix and existing external release gates still need qualification. |

To improve beyond this rating, finish the new exact-source hosted matrix, qualify
representative matched 2D/3D p50/p95 and retained-memory budgets, and reduce private
integration through supported upstream hooks with clear removal criteria. Qualify
the advertised dependency combinations or narrow their support, then complete
native Windows/macOS keyboard/focus, spoken screen-reader and physical GPU
lifecycle checks. The author retains the license and release decisions. These
changes add no new private Panel override and establish no upstream Plotly or
HoloViews bug.
