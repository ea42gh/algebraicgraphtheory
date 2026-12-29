# Review of adapter retirements and R160–R163

Reviewed source: **9240afd49f287c52533e5904062bb5dfe7d697f5**. Compare the
[retirement plan](viewer-adapter-retirement-plan.md),
[implementation results](viewer-adapter-retirement-results.md) and
[preceding review](viewer-r156-r159-review.md). This review changes documentation
only. The application source and dependency floors remain unchanged.

## Findings

### R164 — P2: a repeated size target after settings load is lost

Relevant code: graphvisualization_gui.py:817–819 (owned value_throttled routes),
1824–1831 and 1927–1928 (settings projection), and 1752–1765 (size handlers).

A native history reproduces the failure without fault injection:

1. Height starts at 500. Press ArrowRight; the slider and plot reach 501.
2. Upload schema-1 settings with gui.height=500. Wait for the loaded plot,
   backend state and slider to agree on 500.
3. Press ArrowRight once. The slider reaches 501, but the plot remains at 500.
4. Press ArrowRight again. The plot updates to 502; the repeated 501 release
   was lost rather than queued behind a generally stalled viewer.

The frontend Bokeh slider retains value_throttled=501 after settings reset its
value to 500. Returning to 501 therefore produces no changed throttled property
for the GUI subscription. The read-only frontend property is a value, not a
unique release receipt. Python-side IntSlider.value_throttled synchronization
does not establish a fresh native release identity.

The height history fails in all eight combinations of dimension 2/3,
Chromium/WebKit and global throttling off/on on **each** dependency stack.
Independent captured counterexamples confirm Width too: 620 -> 621, load 620,
release 621 leaves the plot at 620, then release 622 updates normally. These
width captures cover 2D and both engines on both stacks. Model identities remain
stable across the history. No gesture is retried to satisfy the missing target.

This is **inherited**, not an attributed retirement regression: the same 2D,
Chromium, nonthrottled height case fails at the same final assertion with an
installed wheel built from ba92340, containing both old raw Bokeh pane classes.
That isolated minimum environment inherits the same dependency stack; the current
test app/harness is held constant and the library import origin is checked in
its own wheel environment. This is one historical counterexample, not a claim
that the full predecessor suite was rerun.

The migration tests currently cover direct Python value changes, synthetic Param
commits and keyboard sizing followed by style changes. Those checks cannot prove
the missing native settings/repeated-target history. Returning the old adapter
would preserve this failure. Add native histories for both size controls, both
settings projection and public parameter changes, keyboard/pointer, both
throttling policies and both dimensions. Establish a commit contract that
separates native release identity from numeric equality, preserving release-only
sizing and exact owned cleanup. Qualify public routes before adding another
private bridge; onlychanged=False alone cannot manufacture a missing frontend
property event. Do not repair this with read-only Bokeh writes or duplicate
figure publication.

### R165 — P3: Python diagnostic formatting can mask the original failure

Relevant code: tests/browser/test_controls.py:576–640, particularly the str(error)
calls in snapshot capture, failure metadata and cleanup-error formatting.

R162 makes JavaScript String(error) safe, but the enclosing Python reporting path
still invokes arbitrary exception __str__ methods without a guard. A core-only
probe executes the actual _camera_failure_evidence function via the same AST
isolation pattern as its existing tests. An exception whose __str__ raises
ValueError replaces the original failure while failure metadata is being built.
Listener/handle disposal still runs, but the packet lacks its failure field.

A second probe raises an ordinary primary exception plus a cleanup exception
with a failing __str__. Formatting the cleanup list again replaces the primary
failure, before the packet can be written. Both outcomes reproduce on both core
stacks. This is test-infrastructure behavior; it does not demonstrate a viewer
rendering failure or a production listener leak. The formatting weakness also
predates these commits, but the stated end-to-end primary-error guarantee remains
incomplete after R161/R162.

Centralize exception-to-text conversion behind a bounded, nonthrowing formatter
with a type-based fallback. Guard primary metadata, each independent capture
error, cleanup errors and fallback logging. Retain the original exception object
and deferred cleanup owner. Add regressions proving original identity, explicit
fallback evidence, continued independent cleanup and repair of unfinished stages.
The ordinary RuntimeError/KeyboardInterrupt tests currently pass and do not cover
this boundary.

## Comparison with the plan

| Planned work | Reviewed implementation | Assessment |
| --- | --- | --- |
| Retire raw size-control adapters | Both pane subclasses, weak dispatcher indexes, Bokeh change acquisition and synthetic event bridges are deleted; Height/Width use Panel IntSlider and owned Param subscriptions | Completed structurally; R160 caller-publication fix is sound. R164 exposes an inherited size/settings history gap |
| Staged diagnostic ownership | Public pytest finalizer is enrolled before attachment; exact handle retained until listener disposal succeeds; stages are independently retryable | R161 is implemented and its native ownership/recovery tests pass. R165 limits the surrounding failure-reporting claim |
| Safe bounded JS errors | Message conversion is guarded before ring eviction; 128 retained errors and dropped totals survive recovery | R162 is implemented; ordinary/unprintable native observations and sensitive Node cases pass |
| Public existing-widget lookup | All eight forms provision copied field tags; public select/tags retrieves exact objects; no widget factory or private registry retrieval | Completed. Identity, watcher-count, dynamic-field, renamed-label and ambiguity checks pass |
| Correct RESTORE test acknowledgement | Test-owned completion counter plus frontend revision readiness precedes the next gesture; held-revision counterexample retained | R163 is appropriate for the test precondition. It does not change pre-acknowledgement input policy or qualify native Plotly completion |
| Full local and hosted qualification | Prior full local evidence is source-qualified; fresh review probes and hosted artifacts are audited separately below | Local planned gates completed; newly discovered histories fail. Full exact-source hosted browser qualification remains pending |

Source inspection confirms no retired implementation is hidden behind an alias,
no replacement dispatcher registry, no new dependency floor, no widened camera
target, no gesture retry and no mutable Plotly promise drain. The obsolete
wrapper tests were removed with the implementation; provider-failure and caller
preservation tests were ported to the actual Param route. The lower total test
count is explained in the implementation results rather than hidden with skips.

## Active hacks and compatibility boundaries

These are still maintenance debt; calling the ready retirements complete does
not retire the other boundaries.

| Mechanism | What remains / removal gate |
| --- | --- |
| Param/root lifecycle internals | Private model inventories, Param watcher/binding teardown, _internal_callbacks and _widgets.clear remain in lifecycle.py. Require exact public owned-binding disposal, partial-failure retry and caller preservation |
| LiteralInput and nullable FloatInput overrides | _process_property_change/_process_param_change, private validation decoration and rename maps preserve caller labels and blank/null fields. Require qualified public validation/null semantics |
| Camera capture/viewport integration | Private view/model methods, scene state and completion/order queues retain camera and per-view receipts. Require supported target/readiness, multi-view ordering and disposal parity |
| Tab-header compatibility | Native header method/factory wrappers and trusted compilation preserve focus and remount behavior. Require bare framework parity and deployment/CSP qualification |
| Native camera slider commit bridge | noUiSlider change listeners plus per-mount identities/epochs distinguish repeated releases. Require a supported release-event API; R164 shows why numeric value equality is insufficient for size controls too |
| Plotly preparation/equality/layout ownership | Panel Plotly method overrides, NaN/dtype-aware source comparison, private layout reads and figure-link handling remain. Require actual buffer/identity, atomicity and one-publication parity plus matched performance evidence |
| Accessibility reconciliation and CSS | DOM/model reconciliation repairs names, errors, focus and tab behavior; some styling is application policy. Retire generic framework repairs only after native parity; retain graph-specific semantic labels |
| Diagnostic-only instrumentation | Test observers read Bokeh/Plotly internals and controlled tests shadow revision/provider methods. Keep confined to tests, with exact owned release and negative controls; it is not production completion machinery |

The new form metadata helper uses public Panel APIs and application-owned tags;
it is not another private Panel override. Staged subscription ledgers are
application ownership logic. R164 is a framework/application synchronization gap,
not an isolated Plotly or HoloViews defect. No new upstream submission is
established or authorized. Saved Panel candidates and individual retirement gates
remain in the [deferred register](viewer-upstream-retirement.md).

## Verification evidence

Fresh checks at the reviewed runtime source:

- **31 existing focused Python tests pass per stack**: public size routes, shared
  caller publication, existing-widget identity and staged camera evidence owners.
- **24 existing native cases pass per stack**: normal/held RESTORE readiness,
  before/after-effect diagnostic listener cleanup and bounded ordinary/unprintable
  JS errors, across Chromium/WebKit and 2D/3D. Every frontend receipt is closed
  and error-free, and each server acknowledges connections=0.
- **961 JavaScript tests pass** (953 camera/viewport/accessibility/slider tests
  and eight benchmark harness tests).
- The new native exploration yields **16 pointer-release passes and eight
  height/settings-history failures per stack**, with no pytest errors/skips.
  The pointer probe observes no resize during movement and the expected resize
  after release for Height/Width, both dimensions, both engines and throttling
  off/on. It is an exploratory check, not yet committed regression coverage.
- Four additional explicit counterexamples per stack assert the missing size
  update and subsequent healthy different target, capturing model/plot/backend
  state for Height/Width in 2D on both engines. Their green result confirms the
  defect; it is not product acceptance. The historical minimum-wheel probe fails
  at the same repeated-height assertion.
- Public form retrieval is independently compared with existing displayed
  identities on both stacks/dimensions; all eight forms match. Programmatic
  height=3000 remains supported beyond the slider's soft range. No public factory
  calls or extra links are introduced by lookup.
- The 137-file runtime/test/notebook manifest and prior full local source/wheel
  evidence remain applicable; application files were not edited by this review.
  The newly explored histories prevent treating the previous 2,690-test/65-book/
  96-browser-case green results as coverage of every interaction.

Exploratory sources, captured JSON, XML, logs and historical artifacts are ignored
under build/quality/adapter-review; no failing tests, outputs or temporary
browser collection files are added to the package. No production fix is folded
into this review.

## Follow-up GitHub Actions

[Run 52570360213](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52570360213)
tests exact head 9240afd49f287c52533e5904062bb5dfe7d697f5. At the 2026-12-29 17:28 UTC check, both core jobs, the JavaScript job and six
browser shards have passed. Current Chromium shard 0 and minimum WebKit shard 1
remain active;
this is not a completed full hosted qualification. The new review histories are
outside that run's committed inventory, so even a future green run would not
close R164/R165.

Both downloaded core artifacts independently pass audit: 2,690 tests per stack,
zero errors/failures/skips; all 65 notebooks per stack match exact Git cell sources, every
nonempty code cell executed and no output is an error; browser extras are absent
from core; source and isolated-wheel smoke pass 2D/3D with one GUI publication;
all 35 packaged Python/JS assets match exact Git bytes and the 4,611-byte README
matches wheel metadata. Python and direct runtime versions match each pinned
stack.

The six completed browser artifacts each contain 496 passing cases, zero
failures/errors/skips and 496 closed/error-free frontend receipts: current
Chromium-1, current WebKit-0/1, minimum Chromium-0/1 and minimum WebKit-0.
That is 2,976 audited executions.
Retained backend logs are clean and acknowledge connections=0. Independent and
embedded coverage receipts agree on the exact Git source; selected/passed node
identities equal the expected half of each 992-case lane inventory and the actual
JUnit cases. These six shards do not establish the other two shards or the final
coverage gate. Remaining browser artifacts must be audited when available;
predecessor run 52398713256 remains failed, not qualification of this head.

## Rating and improvement priorities

**4.6/5**, revised from the implementation assessment's 4.7 after discovering the
size/settings history gap. This is an evidence-based engineering judgment, not
an industry certification. No new production regression attributable to the
retirements is established; new evidence changes the completeness assessment.

| Criterion | Rating / 5 | Principal limit |
| --- | ---: | --- |
| Correctness and interaction completeness | 4.4 | R164 loses an ordinary repeated size target after settings load |
| Lifecycle and failure testing | 4.8 | Strong exact ownership/retry evidence; R165 reporting gap remains |
| Maintainability | 4.4 | Real deletions reduce coupling; private projection/lifecycle hooks remain |
| Performance evidence | 4.6 | Sensitive source/buffer checks, but representative end-to-end p95 and retained-memory gates remain |
| Compatibility qualification | 4.7 | Both local endpoints covered; complete exact-head hosted/browser and native deployed-platform gates remain |

The mean rounds to 4.6. Address R164 first with sensitive real input histories and
one publication per valid release; address R165 with nonthrowing Python failure
reporting and repair proofs. Retain the improved public size/widget design.
Then complete and audit the hosted shards/coverage gate at the reviewed or
corrected exact source. Prioritize a public camera transaction/readiness contract
and public exact binding disposal for the next private-hook retirements. The
older rare rapid-camera timeout is still unlocalized; this review does not
attribute or fix it. Native Windows/macOS keyboard/focus, spoken screen-reader,
physical GPU lifecycle, representative latency and retained-memory budgets remain
release gates. More green repeats alone do not satisfy them.
