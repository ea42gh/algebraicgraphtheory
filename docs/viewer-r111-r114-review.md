# Review of R111-R114 and cleanup retry guards

Reviewed revision: 579301f; production implementation ffcc3ae. Compared with
[the ordered plan](viewer-r111-r114-plan.md), its f8471b7 baseline, and
[implementation results](viewer-r111-r114-results.md). This is a fresh
follow-up to the 4.2 implementation self-assessment. Production code is unchanged.

## Findings, in priority order

### R115 - P2: whole-axis resets lose to older viewport work

Location: [viewport.js](../alg_graphs/alg_graphs/viewport.js):269-277.

The provenance parser recognizes explicit range/autorange paths, including nested
objects, but rejects valid whole-axis resets: `Plotly.relayout(gd, {xaxis: null})`
and `{xaxis: {}}`. Both produce a new effective autorange. During an older owned
request or a stale native render, the parser classifies their events as projections
and never accepts their input sequence. Older work then restores its range.

Actual Plotly reproduction on both stacks and Chromium/WebKit:

1. Start at [1,3]. Hold completion of the real owned [3,5] operation after its
   effect, or hold the GUI Refresh React before its effect and publish [3,5].
2. Apply the null or empty whole-axis reset on that same live view. Plotly's
   effective range becomes approximately [-0.1911,2.1911].
3. Release the old work. Accepted state, model and every display become [3,5].

No provider throws in this history. Flat `xaxis.range: null` controls retain their
own effective range through both overlaps. The controls have different effective
range values; this is a provenance/intent comparison, not a claim that Plotly
assigns numerically identical defaults to the three payloads.

The eight qualified histories per engine/stack include four reset counterexamples.
The four-case shipped-JS diagnostic also has two reset failures, a passing flat
control, and the separate R116 failure. This is an incomplete input inventory in
R113, not evidence of a new Plotly rendering bug or a failing ordinary mouse zoom.
Define whole-axis replacement/reset semantics explicitly and accept intentional
resets while retaining non-range styling projection controls. Do not make every
unmarked relayout unconditional input: that revives the earlier resize failures.

### R116 - P2, conditional: failed retained-model restoration cannot resume

Location: [viewport.js](../alg_graphs/alg_graphs/viewport.js):94-103, called at :296.

retireIntent advances the sequence and sets origin=retained, owner=null and
published=true before assigning the retained model snapshot. If that exact model
assignment throws before its effect, state claims successful publication while the
model still contains an interim projection. A repaired provider and repeated
terminate skip restoration because the native/unpublished-owner predicate is no
longer true. Independent timer/listener cancellation continues correctly.

Qualified diagnostic on both engines/stacks: publish [1,3], leave [7,9] throttled
and unpublished, install an interim projection [-5,-3], and narrowly fail the exact
restoration setter before effect. The original exception is reported. After repair
and repeat termination, accepted retained state and surviving displays are [1,3],
but the model remains [-5,-3] with published=true. A no-fault control converges.

This deliberately injects both an interim model projection and one provider fault;
it does not claim ordinary removal commonly fails. The native browser diagnostic
uses real Plotly input, timers and Bokeh property descriptors, but supplies the
projection state directly to isolate restoration. The unit fixture reproduces the
same publication mismatch. No arbitrary unhandled error is filtered.

Separate logical retirement from an unfinished exact model-restoration release.
Keep a retry handle until the write succeeds, handle before/after effects, and
ensure a retry never rolls back a newer accepted owner/sequence. Simply moving
logical retirement after the write would reopen reentry and independent-cleanup
ordering problems. This defect was introduced with R111's retirement state.

### R117 - P2, conditional and pre-existing: slider acquisition is not rolled back

Location: [slider_commits.py](../alg_graphs/alg_graphs/slider_commits.py):44-58.

The service registers its commit subscription and builds the initializer model
before recording the initializer, subscription ledger or root in its owner maps.
If initializer._get_model creates a model and then raises, public GUI mount
rollback cannot find these staged resources. A later successful mount and public
close clean the committed service maps but leave the captured first initializer
with one model, disposed=false, and its owned commit watcher still registered.

Both pinned Python stacks reproduce this with an exact after-effect acquisition
fault. Retrying the public mount creates one valid service model; subsequent close
empties the service's registered roots/models but does not dispose the orphan.
This construction sequence predates R114 (adeb82a6). R114 journals release of
committed roots only; its construction-rollback coverage does not include it.

The diagnostic retains the orphan for observation. It establishes missing explicit
rollback, not a measured process-wide graph-buffer leak, permanent GC retention or
an orphan frontend renderer: this failure happens before wrapper publication.
Closed-owner guards make the retained commit callback inert.

Publish staged ownership before the first acquisition and roll back subscriptions,
initializer data/models and wrapper caches independently. Preserve exact primary
and cleanup errors and permit a clean public remount. Test before/after effects,
reentrant close, multiple roots and min/current native model cleanup.

### R118 - P3: recursive journal retry can execute a completed action twice

Location: [lifecycle.py](../alg_graphs/alg_graphs/lifecycle.py):81-104.

CleanupRetries.retry snapshots function/argument pairs. If action A recursively
retries the journal, the running-entry guard skips A and the nested pass finishes
B. The outer snapshot subsequently calls run(B); since B's entry was removed, run
creates a new entry and executes B again. With two initially failed actions, both
stacks produce [second, first, second] after repair, pending_count=0.

This contradicts the helper's completed-action and recursive-join contract. The
GUI/service _closing guards protect ordinary recursive public close, so this
probe is a direct helper-level counterexample, not demonstrated double public
Param.unwatch. Current releases are largely idempotent, reducing immediate impact.
A future or reentrant model-cleanup stage need not tolerate repeated release.

Retry original entry identities, and skip entries no longer pending; do not
recreate an entry from a stale retry snapshot. Cover recursion that completes a
sibling, failures during the nested pass, and successful stages executed once.

### R119 - P3, conditional: watcher reconnect resumes after reentrant close

Location: [graphvisualization_gui.py](../alg_graphs/graphvisualization_gui.py):771-788.

_install_watchers checks open state only before retry/release. If an exact
unwatch provider closes the GUI after removing its handle, that phase returns
successfully and installation resumes against cleared controls. Both stacks
raise AttributeError("'NoneType' object has no attribute 'on_click'") instead of
stopping at the terminal boundary. Rollback succeeds: no ledger entries remain,
watchers_installed=false, pending retries=0, and repeat close stays harmless.

This is an internal reconnect/provider-reentry diagnostic. It does not establish
leaked callbacks, normal widget failure or a reopened GUI. It nevertheless shows
that the new dependency guards and initial _require_open do not cover the whole
installation transaction. Recheck liveness after retry/release and before commit;
rollback any resources acquired during an installation that reentrantly closes.

## Comparison with the implementation plan

| Step | Assessment |
| --- | --- |
| R111 | Owner tokens, last committed snapshots, non-owner/published-input preservation and independent cancellation pass. R116 leaves a failed restoration outside retry ownership. |
| R112 | Published later input survives tested stale native renders, including no owned pending barrier. No separate new render-epoch defect was established; R115 crosses its projection boundary through an unclassified reset. |
| R113 | Flat/indexed/nested range and autorange cases pass, along with reversed ranges and style/size controls. Whole-axis reset inventory is incomplete (R115). |
| R114 | Exact-handle independent release, both ledgers, before/after effects, terminal guards for all four dependencies and repeat public close pass. Adjacent staged acquisition, journal recursion and post-retry liveness remain incomplete (R117-R119). |

The final 43-case implementation qualification correctly distinguishes its source
from the preceding 196-case matrix. This review independently reruns the final
43 cases on each engine/stack; it does not claim a fresh 196-case rerun. The plan's
current histories are useful parameterized transition tables, but there is still
no independent generated protocol model spanning the full producer/owner/effect/
publication/retirement space. Another long list of isolated regressions will not
by itself close that structural testing gap.

## Hacks, compatibility and performance

There remain substantial maintained compatibility workarounds: native viewport
publisher replacement and throttle logic; private plot/promise/flag/queue guards;
truncation of Panel's exact detached pending arrays; private model acquisition,
serialization, figure hooks and cleanup; and Plotly scene capture. These rely on
specific lifecycle semantics, not just method names. Qualification of Panel 1.11.0
and 1.11.2 does not prove the whole allowed panel<2/bokeh<4 range.

R111-R114 improve explicit ownership. Opaque tokens avoid retaining native views in
shared state. Render records are released on success/rejection; axis snapshots
avoid graph-sized copies. Python retry journals retain failed actions explicitly,
and public close guards join normal recursion. No new production global prototype
patch, dependency-source edit, broad frontend error filter, browser-version sniff,
forced click or permanent polling loop was found in the reviewed changes. Scoped
faults in tests/notebooks restore their exact provider in finally; they are test
instrumentation. Passing the enlarged forced-GC script on stdin addresses a real
Windows command-line length limit and is a test-harness portability correction.

Other broad catches in optional styling, camera representation normalization and
source-comparison fallback were inspected. Their existence alone does not prove a
hack or a new regression. This review establishes the concrete failures above,
rather than relabelling every unchanged fallback as an issue.

Palette immutability/bounded caches and numeric-buffer ownership are unchanged.
New intent state is axis-sized; cleanup scanning/retry work occurs at teardown,
not on the normal color-map hot path. Structural/GC checks and successful suites
are not representative p95 latency, retained browser heap or physical-GPU memory
measurements. Those release gates remain open. R115-R119 are viewer-owned defects
or boundaries, not established upstream Plotly/HoloViews bugs.

## Rating: 4.0/5

Same seven equally weighted criteria: 28.0/7 = **4.0/5**, versus the implementation
self-assessment of 4.2. Original fixes remain useful; one non-throwing input loss and
several conditional ownership/reentry gaps limit the stronger completion claim.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 4.3 | Original histories pass; valid whole-axis resets still lose newer intent. |
| Ownership/recovery | 4.2 | Independent teardown and terminal dependency guards work; restoration and acquisition still have unowned failed work. |
| Performance architecture | 4.0 | Bounded healthy resources and palette/buffer design remain; representative p95/heap/GPU budgets are not newly qualified. |
| Maintainability | 3.6 | Explicit owners/journals help, but private coupling and incomplete cross-phase/reentrant contracts remain. |
| Test effectiveness | 4.6 | Strong strict native dual-stack coverage; new valid payload and failure-transition combinations still escape the suite. |
| Dependency compatibility | 4.3 | Both pinned endpoints, installed assets and fresh wheels pass; wider versions/platforms remain unqualified. |
| Release confidence | 3.0 | Hosted quota and deployed-platform, spoken AT, physical GPU and performance gates remain open. |

Fix R115 first, then R116 with sequence-safe retry, then staged slider acquisition
R117, then identity-safe recursive retry R118 and installation liveness R119.
Give each source-failing counterexample a regression plus native/notebook checks
appropriate to its reach; retain passing controls and exact failures. Add an
independent protocol model with deterministic generated histories and a payload
inventory derived from actual Plotly events/accepted calls. Verify model, every
surviving display, accepted intent, outstanding resources and errors after settling.
These steps can support a higher correctness/recovery rating after fresh review.

For 4.5+, qualify public/upstream publication, settled-camera and cancellation
contracts and prove private adapters removable. Evaluate an owned frontend against
binary transport, notebook sharing, accessibility and performance requirements
before another rewrite. Complete hosted CI and target Windows/macOS browser,
spoken assistive technology, physical-GPU disposal, and matched representative
p95/retained-memory qualification including shared roots/prewarm. Test counts and
changing hosting platforms alone do not justify five stars.

## Would GitHub help hosted CI?

Yes, potentially substantially if this project remains public. Standard
GitHub-hosted runners in public repositories are free independently of the
included compute allowance. Private/internal repositories draw from plan
allowances; larger runners and storage have separate billing rules. See
[GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
This avoids depending on the currently exhausted GitLab-hosted compute allowance,
subject to GitHub account/repository eligibility and Actions being enabled.

I recommend a public GitHub mirror/pilot before moving the canonical repository.
Port the existing seven jobs: two pinned Python compatibility jobs, four
minimum/current x Chromium/WebKit jobs, and one Node job. Reuse exact Linux
container digests, constraints and existing scripts; retain notebook execution,
isolated-wheel smoke, strict errors and always-uploaded failure/shutdown evidence.
Use read-only job permissions, pinned action revisions and bounded artifact
retention. Make one known revision pass on hosted runners before deciding whether
to migrate issues, branches and the canonical remote. A mirror needs explicit
synchronization; merely copying .gitlab-ci.yml does not create Actions workflows.
See [GitHub's migration guide](https://docs.github.com/en/actions/tutorials/migrate-to-github-actions/manual-migrations/migrate-from-gitlab-cicd).

There is currently no .github workflow directory. No repository, visibility,
remote, billing, runner or upstream communication was changed by this review.
Hosted Linux/virtual graphics success would still not establish physical GPU or
spoken screen-reader behavior. Reviewed-source GitLab
[pipeline 3223431216](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223431216)
remains blocked: all seven jobs have ci_quota_exceeded and started_at=null.

## Fresh verification and evidence

| Check | Current stack | Minimum stack |
| --- | --- | --- |
| Full Python suite | 2,055 passed | 2,055 passed |
| Companion, lifecycle, signal notebooks | Three executed | Three executed |
| Affected Chromium matrix | 43 passed | 43 passed |
| Affected WebKit matrix | 43 passed | 43 passed |
| Fresh editable / isolated-wheel smoke | Passed | Passed |
| All installed/fresh-wheel shipped source/assets | 34 files match byte for byte | 34 files match byte for byte |

All 466 shipped JS tests pass (Node 25.2.1). All 56 notebook/template sources
validate. Ordinary regression contexts are closed and error-free; all four owned
regression servers acknowledge shutdown with zero connections. Existing dependency,
kernel transport and pytest-playwright warnings remain visible.

Qualified diagnostics are distinct from passing regressions: 32 real-browser
histories give 20 counterexamples and 12 controls. All diagnostic contexts close
without frontend errors and all four diagnostic servers also acknowledge zero
connections. R115 uses actual unmarked Plotly resets; R116 uses a scoped exact
setter failure and an explicitly supplied interim projection. The four-case JS
diagnostic has three failures and one control. Three Python probes on each pinned
stack establish R117-R119 with the impact qualifications above. No failed
counterexample was turned into a passing regression expectation.

Raw scripts, logs, outputs, source/wheel fingerprints, browser error/shutdown proof
and manifests/archives stay under ignored build/quality and build/executed. The
review is reproducible from the reviewed source; generated evidence and executed
notebook outputs are not committed. Both task-started compatibility containers were
restored to stopped state after evidence collection, preserving existing course/build services and
unrelated main-checkout work.
