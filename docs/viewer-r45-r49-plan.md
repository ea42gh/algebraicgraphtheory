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

Pending: R49.
