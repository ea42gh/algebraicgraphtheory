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
DOM locator order alone is not used to infer the final native focus stop. The
notebook verifies tab selection and stable pane identities and provides the live
viewer for native keyboard inspection.

Each stack passes 62 focused Python cases, 26 selected Chromium cases, 26
selected WebKit cases and execution of the extended remediation notebook.
All 60 frontend tests and 41 cleared notebook/template source checks pass.
The broader first run exposed focus loss during current-stack arrow activation;
the owned focus-preservation regression failed before its correction, and the
complete selection was rerun on both stacks. Raw evidence: build/quality/r54-*.

Pending: R55.
