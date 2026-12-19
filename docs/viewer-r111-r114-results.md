# R111-R114 results

Baseline f8471b7. Follow the [ordered plan](viewer-r111-r114-plan.md).
Raw evidence stays under ignored build/quality and build/executed.


## R111: owner-aware native intent retirement

Shared intent now has explicit owned/native/retained origins, an opaque owner token
and the last accepted model snapshot. Only a retiring root's current unpublished
native input is cancelled; it restores the retained model snapshot if an interim
projection displaced it. Published input and newer/non-owner input remain intact.
Logical retirement runs independently before timer/input/queue release. Shared
state retains no native view reference and stores only axis-sized snapshots.

Eleven new source cases give three failures and eight passing controls against
f8471b7, then pass with the fix. All 413 JS tests pass, including owner/non-owner,
before/after publication, abort/terminate, projection reentry and timer-failure
recovery. Four actual three-root browser cases cover cancellation and survivor
convergence. The forced-GC test now passes its script on stdin: the larger asset
exposed Windows command-line length limits in the old eval-based harness.


R111 acceptance: both stacks pass all three notebooks, editable/isolated-wheel
smoke, and 40 Chromium plus 40 WebKit cases per stack (160 browser checks).
All 34 installed/wheel source/assets match byte for byte; 56 notebook/template
sources validate. Strict errors and acknowledged server shutdown remain enabled.
At R111 acceptance, R112-R114 remained pending and no completed-queue rating was claimed.


## R112: native render dispatch epochs

The existing plot guard records the accepted sequence at dispatch. Older render
completion and size snapshots remain observable projections after later input is
published, even with no owned axes pending. Successful settlement reconciles
current native/retained input through the existing serial barrier; it never awaits
that dependent repair from inside the native promise. Render values and exact
rejections are preserved. Rejected renders release their record and remain failed;
a later valid render/input provides recovery. No new native method is overridden.

Sixteen new JS histories give seven failures and nine controls against R111; all
429 frontend tests pass with the correction. Cases cover policies, before/after
effects, replacement, rejection, terminal intent, valid fresh layout axes and a
retained snapshot after the publishing peer aborts. Seven new real-browser cases
exercise single-view Refresh, no owned pending barrier, retained node size 29,
all policies, both effect phases, exact rejection and subsequent recovery.


R112 acceptance: both stacks pass the three executed notebooks, fresh package
smoke and 33 cases per browser engine (132 browser checks). All 34 installed and
wheel source/assets match the final source. No browser error filter or dependency
change was introduced; existing deprecations remain visible.


## R113: equivalent axis input payloads

Viewport provenance recognizes flat, indexed and nested range/autorange keys.
It still reads effective ranges from Plotly and retains only axis-sized state;
size and unrelated axis style changes remain projections. Reversed ranges,
replacement and overlapping native renders are covered. The 37 added JS cases
give 14 failures and 23 controls against R112; all 466 frontend tests pass.
Twenty real-browser cases cover both input policies and owned/native overlap.


R113 acceptance: both stacks execute all three notebooks and pass fresh package
smoke plus 46 Chromium and 46 WebKit cases each (184 browser checks). All 34
installed/wheel source/assets match byte for byte; 56 notebook/template sources
validate. The first minimum-stack packaging attempt used an incorrect constraint
file argument; the corrected complete run is the acceptance record. No dependency
pin or test expectation was changed.


## R114: independent Python release and terminal retry

Subscription clear and dependency unwatch independently attempt each exact handle.
Successful actions are removed; failed actions remain retryable. Registration is
checked by identity on retry, including providers that remove then raise. Both GUI
ledgers are attempted and original errors are preserved. A small per-owner retry
journal retains unfinished releases after component references are detached;
recursive close joins the active attempt and later close retries releases only.
Watcher installation joins pending rollback before allowing fresh subscriptions.

Mounted slider services apply the same independent-stage journal to per-root
subscription release, initializer disposal and model cleanup. Parent retirement
can revisit a root in the same GUI close, so terminal failures retry only through
explicit close. The journal retains no completed actions. Control binding detach
also attempts its independent reference-release work after unwatch failure.

Twenty-five new Python cases cover mounted/unmounted owners, GUI/pane ledgers,
before/after effects, multiple errors, recursive cleanup, dependencies, Param
bindings, two-root slider services and failed installation/retry. The pre-R114
source fails the initial 19-case suite. An expanded eight-case dependency matrix
then exposes two retained layout/reset-layout failures and six controls before
terminal guards are added to all four declared dependency callbacks. Final-source
checks cover behavior and retry bookkeeping. Twelve actual browser histories
cover 2D/3D, GUI/slider/dependency releases and both failure phases; independent caller control callbacks survive close/retry.
The companion notebook executes independent ledger failure/report/repair/retry checks
and mounted public GUI/declared-dependency close failures, post-close triggers,
repair and caller-callback recovery.
The final expanded companion is executed again on both stacks in final acceptance.

This fixes viewer-owned cleanup. It adds no private Panel override, global
production patch, broad error filter, dependency floor change or graph-buffer copy.
Existing private integration remains a maintenance cost. These findings are not
established Plotly or HoloViews bugs. See the lifecycle document for retry scope
and the retained-reference limitation while a provider remains broken.


## Rating and remaining qualification

Implementation self-assessment after the ordered fixes: **4.2/5** (29.2/7,
rounded; previously 3.9). This is not a substitute for independent review or a
release approval. Use the same seven equally weighted criteria:

| Criterion | Stars / 5 | Assessment |
| --- | --- | --- |
| Correctness | 4.6 | Source-failing intent histories now converge across owner removal, published input, native renders and equivalent axis payloads. |
| Ownership/recovery | 4.7 | Independent native/Python cleanup, terminal retry and caller preservation are covered; broken providers can retain unfinished handles until repair. |
| Performance architecture | 4.0 | Axis-sized snapshots and bounded healthy resources remain; no new representative p95/CPU/GPU memory qualification. |
| Maintainability | 3.8 | Explicit intent origins and a small shared Python retry journal clarify ownership; private native coupling and separate camera/viewport protocols remain substantial. |
| Test effectiveness | 4.8 | Baseline counterexamples, strict real-browser histories, dual stacks, notebooks, package/source checks and full suites cover the fixes; event-space coverage remains finite. |
| Dependency compatibility | 4.3 | Both pinned native contracts and wheels are exercised without changing the floor; all allowed versions/platforms are not qualified. |
| Release confidence | 3.0 | Hosted quota and deployed-platform, spoken AT, physical-GPU and representative performance gates remain open. |

To improve further, first restore hosted execution with available compute capacity
or an eligible project/group runner while retaining all seven jobs and strict
error checks. Then qualify target Windows/macOS browsers, spoken assistive
technology, physical-GPU disposal and matched representative p95/retained-memory
budgets, including shared roots and prewarm. Extend a small independent protocol
model with deterministic generated event histories across producer, publication,
effect and retirement phases; retain the native counterexamples as acceptance.

For 4.5+, qualify public/upstream publication, settled-camera and cancellation
contracts and prove private adapters removable with regressions. Compare an owned
frontend prototype against existing binary transport, notebook, shared-root,
accessibility and performance requirements before choosing another rewrite.
Passing more tests alone does not remove private dependency risk or open release
gates. No deployment, upstream message, billing or runner changes were made.


## Completed verification

R111-R114 are implemented in order, with a separate commit/push after each step's
acceptance. Minimum is Python 3.12.16 / Panel 1.11.0 / Param 2.1 / Plotly 5.24;
current is Python 3.15.3 / Panel 1.11.2 / Param 2.5 / Plotly 7.2; both use Bokeh
3.10.2 and Playwright 1.66. No dependency floor changed.

| Check | Current | Minimum |
| --- | --- | --- |
| Final full Python suites | 2,055 passed | 2,055 passed |
| Broad R114 matrix before the final terminal guards | 196 Chromium + 196 WebKit | 196 Chromium + 196 WebKit |
| Final source after terminal guards: affected cleanup and intent histories | 43 Chromium + 43 WebKit | 43 Chromium + 43 WebKit |
| Final companion, lifecycle and signal notebooks | Three executed | Three executed |
| Fresh editable / isolated-wheel smoke | Passed | Passed |
| Final installed and fresh-wheel Python/JS source/assets | All 34 match byte for byte | All 34 match byte for byte |

All 466 JavaScript tests pass on Node 25.2.1; the final Python-only guards leave
those tested JS bytes unchanged. All 56 notebook/template sources validate and
committed notebook outputs are clear. Ordinary regression contexts close without
frontend errors; narrowly expected negative cancellation contexts retain exactly
their expected reports. Both engines' test servers acknowledge zero-connection
shutdown. Existing dependency, transport and pytest-playwright warnings remain
visible. The broader matrix and final qualification are separate source records.

Raw logs, executed notebooks, source/wheel fingerprints, source-qualified browser
proof and manifests/archives remain ignored under build/quality and build/executed.
Superseded probes and script-argument failures are retained separately. No generated
outputs, runner/billing settings or unrelated checkout edits are committed.

The pushed R114 production source ffcc3ae is
[pipeline 3223430154](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223430154):
all seven jobs report ci_quota_exceeded with started_at=null. Its source-qualified
status is retained in r114-hosted-ci.json; the subsequent documentation-only audit
has separate hosted metadata. Local passes do not establish
hosted or deployed-platform acceptance. The repository is already on GitLab;
restore available hosted compute capacity, or use an eligible project/group
runner on your own infrastructure. The latter avoids the instance-runner quota
and is distinct from GitLab-hosted execution. See the primary links in the plan.

The two task-started compatibility containers were restored to stopped state after
evidence collection; existing course/build services were preserved.
