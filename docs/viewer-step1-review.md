# Viewer rewrite: milestone 1 review

Reviewed and implemented on 2026-12-15. Scope is the input and topology-rendering
baseline in [the rewrite plan](viewer-rewrite-plan.md), with explicit rebuilds.
Automatic reactive invalidation, efficient marker/color-axis rendering, complete
signal lifecycles, and camera persistence remain later milestones.

## Publication context

This review describes the local checkout based on `cfa8b30`. During publication,
fetching GitLab revealed that remote `current` had advanced by 24 commits to
`47a006f`, including a separate GUI and refactored state machine. The local work
is therefore published as a snapshot on `codex/viewer-baseline-review`, without
merging into or replacing remote `current`. Reconcile the snapshot's fixes and
regressions with that newer implementation before proposing a merge. The feature
inventory in this review is not an assessment of those newer remote commits.

## Changes and reasoning

- Positions are validated as finite real, uniformly 2D or 3D vectors before state
  changes. Tuple/list/NumPy positions follow the same path. Invalid constructors
  and position updates raise `ValueError`; invalid updates preserve the figure.
  Accepted positions are copied. Empty graphs have finite zero bounds.
- Default spring layouts retain the existing 3D default and now use a reproducible
  `layout_seed=42`. Changing positions updates an existing pane without resolving
  style callables again. External NetworkX topology mutation still requires a new
  viewer; no automatic graph refresh is claimed.
- An explicit channel-to-entity-domain table determines array ordering. Tuple
  node labels cannot be mistaken for edges, signal stems are node-indexed, and
  reverse edge-key fallback applies only to undirected graphs. Geometry uses an
  integer endpoint array to gather node coordinates.
- Color, size and width caches are aligned arrays. Input channels are resolved
  once per rebuild; numeric colors are mapped once for the complete channel.
  General callables and mapping objects are accepted. Style vectors have validated
  lengths/shapes; sizes and widths must be finite and nonnegative.
- The existing dictionary color helper remains a compatibility boundary. Its
  None-filtering bug, NumPy numeric-scalar classification, eager Matplotlib
  fallback, uppercase palette lookup and constant-field midpoint conversion were
  corrected. Colorcet-only palettes now resolve without evaluating a failing
  Matplotlib fallback. This is a correctness repair, not the palette-cache and
  native numeric marker pipeline planned for milestone 2.
- Edge/node trace builders do not modify the figure. Figure assembly owns arrows
  once, including edge/arrow visibility and zero-length handling. First `view()`
  now creates the figure through the public creation path, and repeated views
  reuse one Panel pane. `create_figure()` refreshes styles and replaces that pane's
  figure explicitly. Figure identity/camera preservation is not guaranteed yet.
- Loops and multigraphs fail explicitly until their geometry is implemented.
- Importing the package no longer configures application logging, clears
  handlers, or opens/truncates `state_machine.log`. The `ParamStateMachine`
  export remains available.

## Unit-test review

[test_rendering_baseline.py](../alg_graphs/tests/test_rendering_baseline.py)
adds 61 cases. The initial 50 cases produced **49 failures and 1 pass** before
the fixes, confirming that they expose the baseline defects. Coverage includes:

- Visible node-to-position/style correspondence for string, nonconsecutive integer
  and tuple labels; isolate retention; both dimensions and all position formats.
- Copied inputs, deterministic layouts, dimension changes in an already-open pane,
  rejection of mixed dimensions/nonfinite/complex positions, and failure atomicity.
- Empty/edgeless graphs, clear unsupported-geometry errors, style shapes and
  finite/nonnegative sizes/widths, and general callable/mapping inputs.
- A graph where `("a", "b")` is simultaneously a node label and an edge identity;
  directed orientation and undirected reversed-key fallback.
- Palette mapping for numeric dictionaries, arrays and callables; known Viridis
  RGB values; constant-field midpoint values; Colorcet resolution; uniform invalid
  palette behavior. A counting test proves entity lookups do not remap a channel.
- Pure trace builders before/after figure creation, repeated rebuilds without
  duplicated arrows, direction checks, coincident endpoints and hidden edges.
- First display, stable pane identity, styles applied to replacement figures,
  geometry updates that do not reevaluate style callables, and a fresh-interpreter
  import test to catch logging side effects hidden by pytest's imports.

Three corrections to legacy tests preserve their behavioral intent:

1. The 2D/3D fixtures now supply actual 2D/3D positions rather than toggling a
   private dimension flag after generating 3D geometry.
2. The annotation helper reads Plotly annotation objects. Its previous dictionary
   check returned an empty list even when arrows existed.
3. The signal dictionary/array equivalence test compares aligned cache arrays;
   requiring dictionary `.values()` would unnecessarily fix internal storage.

No tests were skipped or removed. Existing first-trace and positive-signal tests
remain incomplete specifications: green legacy results do not prove signed
signal handling, hidden-signal behavior, automatic reactivity, or view persistence.
The focused regressions supplement those tests; later milestones need tests for
the remaining behavior, especially bounded trace counts and invalidation work.

## Verification results

The combined command is:

```text
python -m pytest alg_graphs/tests tests -q --tb=no -o log_cli=false --junitxml=build/viewer-step1-tests.xml
```

After the final changes, both the Windows project environment and the running
Linux course container report **286 passed, 15 failed, 1 error, 0 skipped**.
All 61 new baseline cases, all 164 legacy viewer cases, all color/helper/property
cases, and the course integration case pass. Remaining failures are confined to
`test_state_transitions.py` and were present before the renderer changes:

| Count | Cases | Finding |
| ---: | --- | --- |
| 3 failures | `test_validate_parameter_valid` (2), `test_validate_parameter_auto_registered` | String versus dictionary state representation disagreement |
| 5 failures | `test_validate_transition_valid` (2), `test_validate_transition_missing`, `test_validate_transition_invalid_start_state`, `test_validate_transition_no_transitions_defined` | Validator signature/caller mismatch |
| 5 failures | `test_validate_execution_chain_valid` (2), `test_validate_execution_chain_invalid_function_list`, `test_validate_execution_chain_empty_function_list`, `test_validate_execution_chain_missing_next_state` | Execution-chain validator signature/caller mismatch |
| 2 failures | `test_transition_defined`, `test_no_duplicate_enqueue` | Tests call an asynchronous method without awaiting it; queue/state behavior needs an independent contract review |
| 1 setup error | `test_correct_execution_sequence` | Missing `mocker` fixture; pytest-mock is not declared/installed |

There are also unawaited-coroutine warnings, including a passing
`test_transition_undefined` that does not establish asynchronous execution.
Do not install an undeclared plugin just to conceal this test-design issue or
treat these results as a fully passing library suite. The standalone state-machine
track remains open.

The working-tree results above include pre-existing local changes to
`test_state_transitions.py`; that independent test rewrite is excluded from the
snapshot commit. A separate run of the state-machine tests tracked at `cfa8b30`
against the snapshot code produced **13 passed, 47 failed**. Running those same
tests against the untouched committed state machine produced **12 passed,
48 failed**. The snapshot introduced no new failures in this comparison;
`test_param_changed_with_undefined_transition` now passes. These are legacy
state-machine failures, not a fully passing committed library baseline. Comparison
scripts and XML reports remain under ignored `build/commit-validation/`.

`python scripts/check_notebooks.py --execute` passed for all three course
notebooks and the template, both locally and inside the running container.
Sources in the host checkout have cleared outputs; executed copies are under
ignored `build/executed/`. Container schema/execution checks were run before live
browser execution saved interactive outputs in its notebook copy.

## Notebook and live browser verification

[viewer_step1_verification.ipynb](../notebooks/viewer_step1_verification.ipynb)
contains 15 cells, including objectives, conventions, numerical assertions,
visible checks, explicit rebuild controls, exercises and references. It imports
the installed package, uses fixed/seeded geometry and performs no downloads or
path injection. It is also available in the running course container at
`/home/jovyan/GSP_course/notebooks/viewer_step1_verification.ipynb`.

The course container has no mounted checkout. Before copying changed files, its
existing renderer/helper/state-machine/viewer-test files were preserved under
`/home/jovyan/GSP_course/build/step1-before/`. Copied files were made writable by
the Jupyter user; host changes do not otherwise propagate automatically there.

Live Jupyter execution confirmed the assertion messages and rendered 2D/3D
outputs. The preview successfully switched to Plasma with labels hidden, then to
Colorcet Fire with labels restored. Its callback asserts stable pane identity;
browser output showed the expected status messages and labels disappearing and
returning. The 3D output visibly renders directed cones. This establishes first
display and explicit rebuild interaction, not browser performance benchmarks or
completion of the later reactive GUI milestone.
