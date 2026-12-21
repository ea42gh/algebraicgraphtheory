# R136–R138 results

Scope and order: [plan](viewer-r136-r138-plan.md). Baseline runtime `3c711ca`;
[independent review](viewer-r132-r135-review.md) assessed it at 4.5/5.

## Hosted entry qualification

[Follow-up 50702878098](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50702878098)
completed successfully at exactly `3c711ca`: all seven required jobs passed.
Both dependency endpoints passed compatibility, all four browser jobs passed
851 cases each, and all 877 shipped JavaScript cases passed. This supersedes the
review checkpoint's five successes/two active jobs without rewriting that
historical observation. New remediation source requires its own hosted run.

## R136 — camera receipt order

Accepted commands receive local receipt order before payload/scheduler reads.
Pending scalar-camera fields retain the newest overlapping receipt and accept
older disjoint contributions. Metadata is bounded to the 11 supported camera/
revision fields per pending segment, cleared when work starts or is disposed.
Camera payload validation and enqueue use the same detached scalar snapshot.
Consecutive same-source token rejection, ordinary command/render/axis barriers, one pending
promise and rejection visibility remain intact. Arbitrary mutation of hidden
promise graphs is outside the finite supported inspection boundary.

The eight new expected-state JavaScript regressions produce two failures and six
controls on the baseline. All 885 shipped JavaScript cases pass after correction,
including existing burst/barrier/disposal tests. Both pinned stacks pass all 452
cleanup cases and 62 notebook/template source checks and execute the new companion,
lifecycle and signal notebooks. Eleven native camera cases per engine/endpoint
pass (44 executions), covering overlapping/disjoint reentry, bounded shared bursts
and first-drag/save/restore controls under unchanged strict error/shutdown gates.
The actual 3D camera is checked again after a caller/server round trip.

The companion's kernel publication experiment explicitly selects the owned
non-linked pane path. The initial draft used the default linked path, where
Panel owns publication and the owned initializer request is absent; its assertion
failed and was corrected before acceptance. This changes the experiment, not
production routing. Raw baseline/validation evidence stays ignored under
`build/quality/r136*` and `build/executed/r136-final`.


## R137 — one physical callback attempt per close pass

Nested public GUI/renderer/pane close and mount disposal join a short-lived
context-local pass. Only callback journals opt into its physical-attempt guard;
other journals keep their established per-journal semantics. Pending releases
return deferred completion through mount/pane/accessibility layers, preserving
root/callback handles and avoiding false acknowledgement. Scope references are
cleared on normal exit and cancellation; delayed inherited contexts start fresh.
This is a context-local operation record, not a persistent viewer/graph registry.

The baseline regression matrix produced eight before-effect failures and eight
after-effect controls. Twenty new Python checks cover four ownership modes,
ordinary/cancellation errors, independent callback failures, and scope reset in
inherited contexts. Both stacks pass all 472 cleanup tests and 62 source checks,
and execute companion/lifecycle/signal notebooks. Twenty-eight native cases per
engine/endpoint pass (112 executions), including the new attempt/error counts,
original callback ownership, reentrant parents and completed-child observers.
All strict error and acknowledged zero-connection gates remain intact. Repaired
public retry removes unfinished callbacks without repeating successful setters.

Evidence remains ignored under `build/quality/r137*` and `build/executed/r137`.
Public close still returns None and remains terminal; no dependency/workflow or
production global method override is introduced.


## R138 — camera receipts and physical-attempt conformance

An independent camera reference generates eight legal programs over an optional
prior segment, nested accepted scalar commands and ordinary generic barriers.
It compares accepted values and complete render traces, then checks stale input
and a later healthy command. Both overlapping/disjoint fields and payload,
promise and scheduled inspections are covered. Intermediate frames are asserted,
so a later healthy command cannot conceal an earlier ordering failure. Promise
counts remain bounded by coalescing segments rather than individual edits.

The existing physical-release reference now checks cumulative actual setter
attempts at every close boundary, and adds GUI-layout callback ownership without
multiplying unrelated hook/buffer cases. Four legal pre/post-repair close programs
separate callback presence, acknowledgement and attempts. The scope-reset and
independent-error tests remain separate checks. These are bounded conformance
programs, not exhaustive arbitrary-provider or device-allocation proofs.

Against pre-R136 JavaScript `3c711ca`, 49 new reference cases produce 12 failures
and 37 controls. Against the exact pre-R137 Python modules from `8d7f006`, the 64
callback histories produce 32 failures and 32 controls. The latter diagnostic
replaces only isolated-container runtime files for a subprocess and restores
all bytes in a finally block; restoration is verified before final validation.
All 49 JavaScript reference cases and all 64 callback histories pass on the
corrected code. Source tests add 16 GUI-layout histories and 16 additional native
camera cases; coverage includes payload inspection and no-prior-segment controls.

## Checkpoints and source scope

| Step | Commit | Scope |
| --- | --- | --- |
| R136 | `8d7f006` | Camera field receipt ordering and native regressions |
| R137 | `d3be63d` | Shared physical callback attempts, deferred ownership and scope-reset regressions |
| R138 | Final checkpoint accompanying this report | Independent receipt/attempt histories and final qualification |

Checkpoints are committed and canonically pushed in order on
`codex/viewer-r136-r138`, with GitHub mirror parity checked. The prior review
commit is retained in history. Shipped code keeps its public APIs and dependency
floor; no workflow gates, timeout budgets or original assertions are weakened.


## Final local acceptance

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both local Linux endpoints use Bokeh 3.10.2. Pins, bounds, workflows and strict
frontend/backend/acknowledged zero-connection shutdown gates are unchanged.

| Check | Result |
| --- | --- |
| Full Python suites | 2,520 passed per endpoint, including all 488 cleanup cases |
| Shipped JavaScript, Node 25.2.1 | 934 passed |
| Notebook/template source checks | 62 per endpoint |
| Executed notebooks | All 61 per endpoint, including companion/lifecycle/signal |
| Final native matrix | 43 passed per engine/endpoint; 172 executions |
| Fresh editable and isolated-wheel smoke | Both endpoints pass imports, assets, 2D/3D models and cleanup |
| Source/wheel integrity | All 34 Python/JavaScript files match per endpoint; README metadata also matches |

The ordered checkpoints total 328 successful native executions, including
repeated controls: 44 for R136, 112 for R137 and 172 for final R138 acceptance.
The complete shipped browser inventory is 883 cases. Its new hosted full matrix
is separate from these targeted local checks. Baseline desired-state failures
remain failures in the evidence; no xfail/skip or relaxed predicate conceals them.
The companion source is cleared, uses installed imports and portable paths,
and contains separate publication, physical-attempt, reference-history and live
control cells. Generated logs, JUnit, packages, hashes and executed copies remain
ignored under build/quality and build/executed. Unrelated checkout work is intact.

Reproduction in each pinned endpoint:

```text
python -m pytest tests alg_graphs/tests
node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/slider_commits.test.cjs alg_graphs/tests/viewport.test.cjs
python scripts/check_notebooks.py --execute
python -m pytest tests/browser --ui --browser chromium -k "r136_camera or r137_callback or r132_public_close or owned_camera_burst or first_drag_survives"
python -m pytest tests/browser --ui --browser webkit -k "r136_camera or r137_callback or r132_public_close or owned_camera_burst or first_drag_survives"
```

Build fresh distributions and run scripts/check_package.py with the endpoint's
ci/constraints file, as documented in [compatibility](viewer-compatibility.md).

## Engineering assessment: 4.6/5

The same seven equally weighted criteria total **32.0 / 7 = 4.57**, rounded to
**4.6/5**, up from the independent 4.5 baseline. This is an engineering judgment,
not certification or an all-green hosted claim for the new source.

| Criterion | Stars / 5 | Basis and remaining limit |
| --- | --- | --- |
| Correctness | 4.9 | Newest overlapping camera fields survive inspection, disjoint fields and ordinary barriers remain correct |
| Ownership/recovery | 4.9 | One physical callback attempt/error per enclosing pass, deferred ownership, independent failures and repaired retry |
| Performance architecture | 4.0 | Bounded 11-key metadata and segment promises; representative p95/heap/GPU budgets still unqualified |
| Maintainability | 4.2 | Shared explicit pass protocol and limited receipt metadata; private Panel integration remains complex |
| Test effectiveness | 4.8 | Independent frame/attempt references, baseline failures, dual-stack native controls and full notebook/package checks; finite bounds remain |
| Dependency compatibility | 4.7 | Both pinned endpoints qualified locally; prior source passed all hosted jobs; broader combinations/platforms unqualified |
| Release confidence | 4.5 | Complete prior-source hosted qualification plus new-source local acceptance; new hosted matrix and external release gates outstanding |

To improve further, qualify this exact source in all hosted jobs, reduce private
integration through supported upstream hooks when available, and qualify the
advertised dependency combinations or narrow support. Establish matched,
representative 2D/3D p95 latency and retained-heap release thresholds, then finish
native Windows/macOS focus, spoken screen-reader and physical GPU checks. The
license remains the author's decision. No new representative performance or
hardware/assistive-technology qualification is claimed here.

These changes repair local queue, ownership and conformance contracts. They add
no global production method override and establish no upstream Plotly/HoloViews
bug. The transient context-local pass is cleared after use; it is not a persistent
graph/viewer registry. Private Panel adapters remain compatibility debt.

## Hosted handoff

R136 and R137 were canonically pushed and verified at matching GitHub mirror
objects. R138 and this completed report form the final checkpoint. The final
push triggers the unchanged seven-job Actions matrix on codex/viewer-r136-r138.
Check its exact head revision and all seven conclusions. The completed baseline
run and superseded intermediate runs do not qualify the final source.
