# R45–R49 remediation plan

Work from review of 154002e. Implement in the order below; each step has its own
regressions, cleared verification notebook cells, both-stack execution and browser
checks, results entry, commit and push. Preserve public APIs and caller data.

| Order | Issue | Implementation and acceptance |
| --- | --- | --- |
| 1 — R45 | Interrupted disposal | Attempt all owned cleanup stages, release retained renderer/model/buffer references, and report original failures after cleanup. Preserve reentrant and repeated-close safety. Test external observers raising, multiple failures, mounted/unmounted viewers, surviving independent viewers and renderer/pane teardown. |
| 2 — R46 | Incorrect weighted diameter | Remove unweighted-periphery pruning; use exact weighted shortest-path eccentricities for each component. Test the K5 counterexample, disconnected components, nonstandard labels, and independent all-pairs oracles. Define weighted approximation behavior explicitly. |
| 3 — R47 | Stale server-driven tab semantics | Subscribe to tab model active changes with per-mount ownership and disposal. Test Python-driven active changes, ARIA selected state, roving Tab stops, subsequent keyboard navigation and disposal on both stacks. Avoid polling or global DOM hooks. |
| 4 — R48 | Other tabs overflow short viewers | Apply shared height/scroll containment to every tab, preserving control identities and existing widget owners. Check all six tabs at short and normal heights, height changes, keyboard reachability and following content in 2D/3D. |
| 5 — R49 | Stale provider registry | Separate live palette-name discovery from bounded immutable compilation; make registration, removal and replacement coherent without manual cache clearing. Preserve canonical lookup, reversal and bounded cache behavior; test registry mutations and existing viewers. |

## Verification policy

Use existing installed minimum/current containers. Run relevant Python and
JavaScript tests, execute the new notebook independently in each stack, and drive
real WebKit and Chromium browsers against each backend for affected histories.
Record exact commands/results and retain raw outputs only under ignored build/.
Run the complete Python suite and source notebook checks before completing the
queue; broaden checks when failures indicate an interaction. Do not equate local
results with hosted CI, spoken screen-reader output or viewer-specific VRAM proof.
Keep the existing latency and deployed-platform release gates visible.

## Execution results

### R45 — complete

Added a local cleanup-error collector to attempt independent owned cleanup stages
before reporting failures. GUI, renderer, pane and mount cleanup release retained
state even if application observers raise. Single failures preserve their original
exception; multiple failures remain visible in ExceptionGroup. No retry or silent
exception policy was introduced.

Verification on minimum/current: 54 focused lifecycle Python cases; two mounted
cleanup/surviving-viewer cases in each of Chromium and WebKit; the cleared
`viewer_r45_r49_remediation.ipynb` executes independently in both stacks. Windows
also passes all 54 lifecycle cases. The pre-fix review probe reproduced retained
renderer/figure state on both stacks; the new assertions check that exact history,
plus multiple failures and mounted/unmounted cases. Raw logs: build/quality/r45-*.

### R46 — complete

Weighted diameter now streams exact Dijkstra distance rows over all sources;
unweighted periphery is never used to prune weighted endpoints. Disconnected
results retain the maximum finite component convention, and directed inputs retain
the existing undirected interpretation. Missing weight attributes use NetworkX's
unit-cost default. Nonnegative costs are required by Dijkstra. Weighted
`approximate=True` now raises ValueError explicitly; it previously ignored weights.
The exact algorithm deliberately trades additional searches for correct answers.

Minimum/current each pass all 15 graph-property tests, two live helper checks in
each of Chromium/WebKit (2D/3D viewer contexts), and notebook execution. Three new
counterexample/approximation regressions failed before the implementation; seeded
zero-weight/disconnected all-pairs oracle comparisons also pass. Raw evidence:
build/quality/r46-*. No generated notebook outputs are committed.

### R47 — complete

The per-mount accessibility adapter now owns one active-property signal connection
per live tab model. Changes schedule the existing coalesced reconciliation; retired
models, reinstallation and disposal disconnect only owned listeners. No polling,
attribute-wide observer or second update state machine was added.

Eleven JavaScript accessibility tests pass, including two new tests that failed
before the fix: server activation without DOM mutations and signal ownership on
retirement/reinstallation/disposal while preserving a caller listener. Both pinned
stacks pass 23 focused Python cases, four selected cases in each browser (2D/3D
server activation and keyboard histories), and notebook execution. The minimum
WebKit regression now observes Signal selected with the only zero Tab stop, then
Camera activation by ArrowRight, followed by Python activation back to General.
Raw results: build/quality/r47-*.

### R48 — complete

All six tabs now use bounded Column viewports with scroll enabled and shared
height updates. Existing Columns and widgets retain their identities; Dense's
Param owner is retained inside one viewport. Resize and settings load use the
same sizing helper. Standard CSS scroll-padding-block reserves focus space: the
new WebKit checks exposed a partially clipped Edges input without that padding.
The focused-control bounds assertion was retained and now passes.

Both stacks pass 83 focused Python cases and ten selected cases in each of
Chromium and WebKit. Six cases visit every tab in 2D/3D at heights 100, 180 and
500, check bounded panels and following content, focus lower inputs and resize
again. Four retained Signal cases check actual edits, keyboard traversal,
scrolling, identity and save/load. The notebook executes all checks in both stacks.
Three new viewport regressions failed under the old Signal-only policy. Raw logs:
build/quality/r48-*; the failed WebKit focus probe is retained alongside the fix.

### R49 — complete

Palette names are read from live provider registries. Compilation uses immutable
sampled RGBA bytes (Matplotlib/Colorcet) or frozen stop content (Plotly), not names
that can later refer to different colors. The single compilation LRU remains
bounded at 64 entries. No provider objects, graph data or callable closures are
retained in keys; numeric RGB list entries are copied into immutable colors.
Existing immutable palette objects remain valid after registry replacement.
Registry edits take effect on the next palette resolution; call the viewer's
update API to publish them.

Eight additional regressions cover late registration, replacement, removal,
reverse lookup, retained old palettes, mutable numeric color entries and an
existing renderer's recovery/atomic failed update. Seven original-history cases
failed before the fix. Both stacks pass all 72 color cases, two live registry
histories per browser (2D/3D), and execution of the complete remediation notebook.
The browser checks actual Plotly colorscales, raw marker values, stable trace UID,
3D camera preservation, removal rejection and fallback recovery.

Lookup microbenchmark (microseconds per warm call; median of five batches of
1,000; same pinned containers, no tracing/GC):

| Stack/provider | Before | Live-content keys |
| --- | ---: | ---: |
| Minimum Matplotlib | 0.59 | 81.34 |
| Current Matplotlib | 0.62 | 79.80 |
| Minimum Colorcet | 6.51 | 50.17 |
| Current Colorcet | 10.52 | 35.33 |
| Minimum Plotly | 2.68 | 266.14 |
| Current Plotly | 3.88 | 236.14 |

Every batch still has one compiled-table miss and 5,000 hits; live registry
sampling/discovery adds work while avoiding repeated CSS compilation. These are
lookup costs, not end-to-end viewer latency or an improvement claim. The largest
observed lookup is below 0.3 ms. No private provider registry hooks or global
registration monkey-patches were introduced to avoid that cost. Raw timings and
checks are retained under build/quality/r49-*; source notebook outputs are clear.

The lookup measurement can be reproduced in an installed stack with:

```python
from statistics import median
from timeit import repeat
from alg_graphs.color_scales import clear_palette_cache, get_palette
name = "matplotlib:viridis"  # repeat for the other two providers
clear_palette_cache()
get_palette(name)
print(median(repeat(lambda: get_palette(name), number=1000, repeat=5)) * 1000)
```

Final complete regression verification passes on both stacks; hosted CI and
deployed gates remain separate. The pushed R48 [pipeline 3215435440](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3215435440)
reports all seven required jobs failed before startup with ci_quota_exceeded.
No runner or billing configuration was changed.


### Final audit details

The complete minimum WebKit queue exposed a test-fixture coupling in the existing
2D Camera keyboard inventory. The button was reachable after 38 native Tab
presses, but the old loop allowed 34; new application verification buttons had
increased the surrounding document's focus stops. A trace records the entire
native sequence. Focusing the tab header did not fix that assumption, and that
provisional change was removed. The inventory now walks a native focus cycle,
bounded by the document's candidate count and stopped on the first repeated focus
identity. Every previously required control must still be reached and retain its
focus outline. No control is programmatically focused by this inventory, no
unreachable element is excluded, and no retry/skip replaces the assertions.
Minimum Panel renders content before the tab header in its native traversal;
this audit guarantees reachability, not uniform header/content DOM ordering across
Panel versions. Normalizing that upstream order is a separate possible follow-up.
Three 2D color-entry histories had the same assumption in a fixed 40-Tab loop.
Their bound now includes the surrounding document's focus candidates; they still
require native keyboard focus, a visible focus outline, rendered edits and error
recovery. The first minimum WebKit run had 169 passes and these four fixture-bound
failures. All 18 tab inventories/color histories now pass in WebKit on each stack;
the complete minimum WebKit rerun passes all 173 cases. Original failure/diagnostic
logs remain available rather than being replaced by the passing results. The first
minimum Chromium run similarly had 170 passes and three color-loop failures; all
six corrected Chromium color histories pass. The complete minimum Chromium rerun
also passes all 173 cases, so the final result does not rely only on selected reruns.

The final test review also replaces the seeded weighted-diameter oracle with
Floyd–Warshall finite distances, independent of the implementation's Dijkstra
searches. The fixed K5 expected diameter remains explicitly 20.


Final notebook review keeps the palette display alive until its separate cleanup
cell and inspects existing tab models rather than attempting an extra document
mount. The final cleared source executes on both stacks; generated outputs remain
under build/executed/r45-r49-final in each endpoint.

## Reproduction

Use the installed root project and the pinned minimum/current environments from
[the compatibility guide](viewer-compatibility.md). In each selected stack:

```text
python -m pytest tests alg_graphs/tests -q
python -m pytest tests/browser --ui --browser webkit -q
python -m pytest tests/browser --ui --browser chromium -q
python scripts/check_notebooks.py
python -m jupyter nbconvert --to notebook --execute notebooks/viewer_r45_r49_remediation.ipynb --ExecutePreprocessor.kernel_name=python3 --output-dir build/executed/r45-r49-final
```

Run all four `alg_graphs/tests/*.test.cjs` files with `node --test` for the frontend
unit suite. Full browser runs include all control inventories, settings,
keyboard/focus, camera, composed views, signals, benchmark-driver and cleanup
histories; their durations are correctness-run times rather than latency claims.


## Final verification summary

| Check | Minimum | Current |
| --- | --- | --- |
| Complete Python suite | 1,563 passed | 1,563 passed |
| Complete WebKit browser job | 173 passed after audit correction | 173 passed |
| Complete Chromium browser job | 173 passed after audit correction | 173 passed |
| Corrected WebKit keyboard/color histories | 18 passed | 18 passed |
| Independent weighted-property oracle checks | 15 passed | 15 passed |
| Final remediation notebook execution | Passed | Passed |

All 54 shipped JavaScript tests pass on the host. All 40 notebook/template source
checks pass; the committed notebook has Python kernel metadata and cleared outputs.
Existing dependency deprecation warnings remain visible. No failing controls are
skipped and no required CI gate is removed. Raw failed and passing logs remain
ignored under build/quality; execution copies remain under build/executed.

Hosted CI quota, spoken screen-reader validation, viewer-specific GPU allocation
release and the 100 ms browser p95 goal remain independent open gates. Local WPE
WebKit does not certify Safari/macOS. Minimum Panel's native header/content Tab
ordering differs from current Panel; these tests establish native reachability,
editing, focus visibility and ARIA state without claiming uniform DOM ordering.


Final complete browser correctness-run durations: minimum WebKit 678.59 s,
minimum Chromium 633.57 s, current WebKit 652.09 s, current Chromium 659.96 s.
Final Python runs: minimum 263.03 s and current 165.89 s. These are suite durations,
not viewer performance measurements. Each final browser job passes all 173 cases;
all 1,563 Python cases pass on both endpoints. No implementation gate remains
pending in R45–R49. Task-owned browser/Panel/kernel processes completed; both
compatibility containers were returned to their initial stopped state. The user
course container and its kernels were left running.

Implementation history: R45 e6dec31, R46 0aec642, R47 7c1d922, R48 57f693a;
R49 and the consolidated final audit accompany this report in its implementation commit.
