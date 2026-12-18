# R50–R55 remediation plan

Baseline: 1277cfb. Implement the review findings in the order below. Each step
gets focused regressions that reproduce the prior behavior, cleared notebook
verification cells, Chromium/WebKit checks against both pinned stacks, results,
and its own commit and push. Preserve public APIs and caller data except for the
explicit rejection/consistency policies described here.

| Order | Issue | Implementation and acceptance |
| --- | --- | --- |
| R50 | Masked signal samples become data | Reject actual masked samples before array conversion/assignment. Define unmasked MaskedArray behavior. Preserve accepted values/figure on rejection and allow valid recovery; cover list/dict/vector ingress and both dimensions. |
| R51 | Stale accessible names | Own widget label-change subscriptions per mounted row; refresh semantic label IDs without recreating controls. Keep validation status separate from stable names; test rename, error/recovery, retirement and cleanup. |
| R52 | Density-dependent shortest paths | Use one exact single-source algorithm for each weighted/unweighted and forward/reverse case. Return reachable nodes only, consistently including the source. Test unrelated isolates, directed/reverse, mixed identities and independent distances. Record a matched algorithm-only comparison for the removed heuristic. |
| R53 | Invalid weighted diameter inputs | Validate finite nonnegative real edge costs before searching. Preserve absent-attribute unit costs; define bool/NumPy scalar support and reject unsupported values consistently, including isolates/self loops. Cover valid exact results and invalid-input rejection. |
| R54 | Header-to-panel Tab order | Normalize the owned tab header/content order through a localized compatibility boundary, preserving models/controls and native Tab behavior. Do not introduce positive tabindex ordering, a parallel focus engine or version-specific branches. Test forward/reverse order, arrows, dynamic composition, disposal and all controls on both stacks. |
| R55 | Case-sensitive reversal fallback | Recognize reversal suffix case-insensitively while retaining canonical provider lookup and explicit reverse toggling. Test named/provider/reversed variants, palette reuse and rendered recovery. |

## Verification

Use the installed root package and existing ci/constraints-minimum.txt and
ci/constraints-current.txt containers. Run relevant Python/JavaScript tests,
execute notebooks/viewer_r50_r55_remediation.ipynb independently after each step,
and drive actual Chromium and WebKit browsers against each backend. Keep raw logs,
benchmark samples and execution outputs ignored under build/. Commit notebooks
with cleared outputs and Python kernel metadata. Complete the Python/JS/source
checks and broad browser coverage before finishing the queue. Do not relax
assertions, use retries/skips, or call local checks hosted/deployed verification.
The 100 ms p95, spoken screen-reader, GPU allocation and hosted CI gates remain
separate. Return task-started containers to their initial stopped state.

## Execution

### R50 — complete

Masked entries are rejected before conversion and assignment for array/list/dict
signal inputs. Fully unmasked MaskedArray vectors are accepted and copied.
Ordinary numeric ndarray input adds only a type check, not a per-sample Python
loop. Invalid samples leave accepted signal values, normalization and figure
unchanged; valid recovery succeeds. Six new regressions failed before the fix.

Each pinned stack passes 62 focused signal tests, two 2D/3D cases in each of
Chromium and WebKit, and execution of the cleared remediation notebook. The live
browser checks rejection, retained state, recovery and responsive remaining
controls. Raw evidence: build/quality/r50-*.

### R51 — complete

Mounted rows own label and control-tree subscriptions. Renaming does not rebuild
widgets; added/retired controls update their own label registry and release only
owned subscriptions. LiteralInput validation suffixes remain status text rather
than becoming semantic names. Raw Bokeh sliders use their live frontend titles,
with owned model-title signals, avoiding stale Height/Width overrides and notebook
document-hold dependencies. Direct Bokeh notebook edits use pn.io.push_notebook.

The shared signal ledger now owns active/title subscriptions and cancels any
pending owned frame before immediate reconciliation. A new frame regression failed
before that adjustment. Four Python regressions fail against the preceding
accessibility implementation; 13 accessibility JavaScript tests pass. Each pinned
stack passes 54 focused Python cases, 16 selected cases in each browser (renaming,
validation, all tab inventories), and notebook execution. The final frame change
was additionally checked with renamed controls in both engines and the notebook
on each stack. Caller handlers survive cleanup, retired widgets release handles,
and no polling, delay-based assertion or global DOM listener was introduced.
Raw results: build/quality/r51-* (including the notebook failure that led to live
native titles rather than a cached backend override).

### R52 — complete

Shortest-path queries now perform one BFS or Dijkstra search on the graph or its
reverse view. Every branch returns reachable nodes only, including the source;
unrelated isolates cannot change the dictionary contract. The dense heuristic
and isolated-node special case are removed. A seeded dense fixture and independent
Floyd–Warshall checks cover direction, reversal, zero costs and mixed node labels.
Four new cases failed before implementation; all 24 graph-property tests now pass.

Each stack also passes two 2D/3D helper cases in Chromium and WebKit and the
extended notebook. Matched algorithm-only timing against d068be1, using a complete
40-node/780-edge graph with adjacent-index costs 1 and all other costs 10,000:
minimum median 7.5012 -> 0.2468 ms; current 6.9583 -> 0.2025 ms. Eight alternating
before/after pairs follow an equal-result warmup. One search replaces 39 target
searches. These are isolated helper measurements, not end-to-end viewer results.
Raw samples, dependency metadata and logs: build/quality/r52-*.

Reproduce the timing by loading the pre-fix graphproperties.py from d068be1 in an
isolated process, constructing the deterministic graph above, checking both
functions return {node: node for node in range(40)}, and measuring eight interleaved
calls with time.perf_counter; report medians and retain all samples. The installed
root package supplies the after function; no sys.path changes or provider patches
are used.

### R53 — complete

Weighted diameter validates a transient O(V+E) normalized cost snapshot before
searching or returning for a trivial graph. Named costs must be finite nonnegative
real scalars. Missing attributes remain unit cost; bool/NumPy bool mean 0/1;
NumPy integers become exact Python integers, avoiding fixed-width overflow;
NumPy floating costs must fit float64. Other real exact values such as Fraction
remain exact. Named None values are rejected, while NetworkX callable None still
hides an edge. Floating distance overflow raises instead of returning infinity.
No caller edge attributes are rewritten; unweighted queries ignore cost attributes.

Each stack passes all 63 graph-property tests, two helper rejection/recovery cases
in each browser and notebook execution. Before the implementation, 29 selected
cost/overflow regressions failed. Valid parallel minima, missing defaults, hidden
callable edges, arbitrary-size integers and wider floating rejection are covered.
The browser checks that a rejected helper query leaves the plot usable and valid
recovery returns diameter 4. Raw logs: build/quality/r53-*.

### R54 — complete

The owned compatibility boundary moves an existing tab header before its panel
hosts only when native DOM order requires it. Current Panel's already ordered
hosts are untouched. No synthetic Tab handler, positive tabindex, version test,
cloned widget or replacement model is introduced. Retirement/disposal restores
only the exact owned arrangement, preserving later caller DOM edits. Four Node
regressions cover idempotence, already-correct ordering, retirement, restoration
and preservation of focus within the moved header. Moving a focused DOM subtree
can detach browser focus, so the boundary restores that same focused element
without scrolling; it never chooses a different control or intercepts Tab.
The preceding implementation fails the new minimum-stack header-entry regression.

The native browser test checks entry, reverse entry, bounded traversal with no
focus cycle, panel exit/re-entry, geometry and static/dynamic caller composition
across every tab in 2D and 3D. It includes actual native spinner button stops;
DOM locator order alone is not used to infer the final native focus stop. A
browser-provided scroll-viewport stop is allowed before the first field; it must
remain inside the selected panel and must not create a header cycle. The
notebook verifies tab selection and stable pane identities and provides the live
viewer for native keyboard inspection.

Each stack passes 62 focused Python cases, 26 selected Chromium cases, 26
selected WebKit cases and execution of the extended remediation notebook.
All 60 frontend tests and 41 cleared notebook/template source checks pass.
The broader first run exposed focus loss during current-stack arrow activation;
the owned focus-preservation regression failed before its correction, and the
complete selection was rerun on both stacks. Raw evidence: build/quality/r54-*.

### R55 — complete

Reversal fallback recognizes `_r` case-insensitively, matching provider/name
lookup. Canonical registry lookup still runs first and explicit reverse toggles
the resolved direction. Immutable content-based bounded caching is unchanged.
Twenty-one added cases cover named and provider variants, explicit reversal,
live registries without reversed entries, cache identity, raw values, layer UIDs
and cameras in 2D/3D. Seven failed against the preceding implementation.

Each stack passes all 93 palette tests, two rendered cases in each browser and
execution of the complete remediation notebook. The rendered check also edits
node size after the uppercase reversed palette is published. Host palette checks
also pass. Raw evidence: build/quality/r55-*.

All R50–R55 implementation and verification steps are complete. The final R55 commit includes the consolidated audit and the initial-action contrast correction discovered during that audit.


## Consolidated audit

Both endpoints pass the complete 1,645-case Python suite (minimum 256.31 s,
current 154.59 s), all 41 notebook/template source checks, and pip check.
All 60 shipped frontend tests pass. The queue and audit add 82 Python cases, 14 native
browser cases and six frontend cases. Existing dependency deprecation warnings
remain visible. Timings here describe correctness runs, not viewer latency.

The complete sequence of 40 notebooks executes successfully on both stacks,
with the template also passing source validation. Both complete WebKit jobs pass all 187 cases (minimum 828.57 s; current
760.65 s). Both complete Chromium jobs also pass all 187 cases. Focused notebook
and both-browser verification for every individual step has already passed on
both pinned endpoints. Source notebooks remain cleared; generated execution copies
and raw evidence remain ignored under build/.


Hosted CI remains blocked independently of local correctness. The R54 pipeline
[3215782936](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3215782936)
reports ci_quota_exceeded for all seven jobs, with no started_at value. No runner,
billing, skip or required-gate configuration was changed. Raw API metadata is
retained in build/quality/r54-hosted-pipeline.json. Recheck the final pushed SHA
before relying on hosted results.

The 100 ms browser p95 goal, spoken screen-reader testing, viewer-specific GPU
allocation release, and actual Safari/macOS/deployed-platform certification remain
open gates. WPE WebKit correctness does not establish those platform outcomes.
These are existing limitations, not inferred local test passes.


Reproduce the consolidated audit from the installed repository root on each
pinned endpoint (use the corresponding ci/constraints-*.txt during installation):

```text
python -m pytest tests alg_graphs/tests -q
node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/slider_commits.test.cjs
python scripts/check_notebooks.py
python scripts/check_notebooks.py --execute
python -m pip check
python -m pytest tests/browser --ui --browser webkit -v
python -m pytest tests/browser --ui --browser chromium -v
```

The native ordering regression includes both static and dynamically embedded
viewers; it checks every tab, not just whole-page reachability. Focused remediation
browser cases use the existing server fixture with remediation=r50/r51/r52/r53/r55
and dimension=2/3. These test-only query modes do not add production controls.


The first complete current WebKit job exposed an initial-render contrast gap:
186 passed and one primary-button check measured native blue at 3.63:1. The
observer-installed contrast override could arrive after a new tab's Button.
The existing primary colors now ship in the initial models of the three owned
primary Buttons through Panel stylesheets; the deferred duplicate is removed.
Three initial-model regressions fail before the correction. The 4.5:1 browser
threshold is unchanged; no sleep, contrast polling, skip or assertion relaxation
was added. This audit follow-up is rechecked on both stacks before completion.


Superseded Chromium runs were stopped after the contrast source correction;
both complete engines were then restarted against the final source on both
stacks. The initial failure and interrupted runs remain in the raw evidence,
separate from the final-browsers logs. Primary colors now have one owner on the
three Buttons; focus-ring styling remains in the per-view accessibility service.

Implementation history: R50 d57422c, R51 d068be1, R52 2a13bd3, R53 a2de3ef,
R54 291a6ca. R55 and the consolidated audit accompany this report in the final
implementation commit.


## Final result

| Check | Minimum | Current |
| --- | --- | --- |
| Complete Python suite | 1,645 passed | 1,645 passed |
| Complete WebKit job | 187 passed | 187 passed |
| Complete Chromium job | 187 passed | 187 passed |
| Executed notebooks | 40 passed | 40 passed |
| Notebook/template source checks | 41 passed | 41 passed |
| pip check | Passed | Passed |

All 60 shipped frontend tests pass on the host. Both final complete browser jobs run after the initial-action stylesheet correction. No failing controls are skipped or assertions weakened. Source notebooks remain cleared. Task-started compatibility containers have been returned to their initial stopped state; the course container and its kernels were left running.

Final correctness-run durations: minimum WebKit 828.57 s and Chromium 706.02 s; current WebKit 760.65 s and Chromium 651.86 s. These are suite durations, not viewer update latency measurements. Raw final evidence is retained under build/quality/r50-r55-final-*, with the complete Python/notebook follow-up under r50-r55-contrast-*.
