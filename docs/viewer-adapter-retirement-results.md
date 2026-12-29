# Private adapter retirement results

Work follows the [plan](viewer-adapter-retirement-plan.md) and
[independent review](viewer-r156-r159-review.md). Only completed checks are recorded.
The [subsequent retirement review](viewer-adapter-retirement-review.md) records
newly uncovered interaction gaps, a revised assessment and newer hosted evidence;
implementation-time results and rating below remain dated evidence.

## 1. Raw size-control adapters retired (R160)

Height/Width are public Panel IntSliders with owned Param value_throttled routes.
Both _OwnedBokeh and _LegacyOwnedBokeh, all dispatcher identity registries,
Bokeh-specific subscription acquisition, synthetic Bokeh-to-Param events and the
dead cleanup-context reset are deleted from active code. No compatibility alias
or dead implementation is retained. Application Param callbacks and caller
observers use the existing staged subscription ledger.

Eight new migration contract cases fail on baseline ba92340 and pass after the
replacement; four public-widget shared-mount tests demonstrate caller-only
publication after either root cleanup. Both stacks pass 117 focused tests,
including reentrant acquisition/clear, cancellation, rollback, physical release,
reconnect, exact decorated observers, collection and field labels. The thirteen
obsolete wrapper-specific functions are removed rather than skipped; existing
failure-route fixtures are ported to the actual Param provider and twelve new
public-widget cases replace the deleted implementation assumptions.

All three affected verification notebooks execute on both actual core kernels.
Their interactive retained-observer controls are ported as well as their model
cells; no stale import of a retired adapter remains. Initial notebook validation
caught a remaining raw on_change call in the interactive cell; it was migrated
before successful reruns. Notebook sources retain cleared outputs/metadata.

Both stacks pass 48 native cases across Chromium/WebKit and 2D/3D: size geometry,
settings, renamed labels, keyboard focus, after-effect registration failures and
registration attempts during release. Every frontend record closes without errors;
each backend acknowledges connections=0. Python assignment to a public slider's
value uses Panel's built-in value_throttled synchronization; native gesture
semantics are verified separately in the browser. The previous private raw-widget
Python assignment behavior is not a public GUI API.

The full GUI cross-document mounting contract is not expanded by this migration.
Remaining viewport/tab/widget conversion and Param binding teardown boundaries
are reviewed separately rather than declared removed by this change.

## 2. Diagnostic ownership and error formatting (R161–R162)

The Python context manager registers a test-owned deferred finalizer before
attachment. Listener and JSHandle release advance independently, and handle
release starts only after native listener disposal succeeds. Failed releases keep
the same handle reachable for repair; a destroyed page is recognized through its
public is_closed API. No global page registry or SDK private fields are used.
Original interaction failures remain primary, with cleanup errors recorded.

Four staged-release tests and a closed-page case join nine existing checks:
all fourteen pass per stack. Eight native cases per stack verify before/after-
effect failure, live-handle repair, actual Bokeh listener absence, surviving
caller delivery and subsequent healthy controls. The notebook inspects all eight
fresh owner packets on each core interpreter. An initial assertion expected the
SDK word disposed, but Playwright reports closed target for disposed handles;
the final test proves a nonthrowing constant cannot evaluate through the released
handle while the page and independent proof handle remain live.

Error conversion now computes a safe message before ring eviction and explicitly
records Unprintable diagnostic error when String(error) throws. Two new JS cases
fail on prior source and pass after correction. Native ordinary/unprintable
observation cases retain 128 of 200 errors plus a dropped count of 72, then recover
without clearing failure visibility. No emitter exception escapes the observer.

## Follow-up Actions and R163 acceptance barrier

Run 52398713256 completed with the R60 SAVE-feedback failure described in the
independent review; its seven other browser shards and both core jobs passed.
The failed trace records backend epoch 1/radius 2.0 and a revision-0 gesture at
2.1. SAVED was already visible before RESTORE and was not a completion receipt.

The test app now reports a native RESTORE completion counter after the GUI
callback returns. The accessibility check waits for that receipt and the
frontend's corresponding revision before starting its next gesture. Focus,
contrast >=4.5, outline >=2px, the single native key, timeouts and camera targets
are unchanged; no mutable Plotly promise is drained. Both normal and deliberately
held-revision cases pass (eight per stack). Removing the revision barrier from
the controlled case reproduces the stale-gesture/SAVED failure. The original
rapid-camera regression is unchanged, and the older rare timeout is not claimed
attributed or fixed. Pre-acknowledgement gesture policy remains separate product/
public camera-API retirement work.


## 3. Private displayed-widget lookup retired

All eight viewer-owned Param forms provision stable field identity in public
widget tags through constructor specs. Existing widgets are selected through
public select/tags; there is no private _widgets retrieval and no call to the
pn.Param.widget factory. Caller dictionaries/tags are copied. Dynamic labels and
later displayed-parameter additions preserve field identity without extra links;
conflicting objects claiming one field raise explicitly.

Five new cases cover forbidden private access/factory calls, exact identities,
unchanged watcher inventories, dynamic fields/labels, copied caller metadata,
foreign controls and ambiguity. Existing settings, labels, focus, visibility,
single-publication, cleanup and reconnect tests exercise the actual GUI forms.
The lifecycle module still clears private Param widget/binding registries during
disposal; that is a distinct, retained boundary requiring public disposal parity.

Full validation caught one old unit fixture still calling raw Bokeh on_event and
one historical R50–R55 notebook still reading raw slider title/id. Both are
ported to the real Param/Panel route, with caller preservation and live model
label assertions retained. The notebook now explicitly mounts a root so the
model-label checks cannot pass over an empty registry. No compatibility alias or
skip was added. These corrections extend the original three-notebook inventory.

## Final acceptance and remaining qualification

Runtime/test/notebook changes are in dfcc530, 1036850 and 65a2121; final
publication adds documentation only. A 137-file normalized-text manifest checks
library, tests, scripts, notebook sources and pyproject parity with both copied
containers. The only mismatch found was a stale subscriptions module docstring;
it was synchronized and packages rebuilt. No executable behavior differed.
Editable and isolated wheel smoke checks pass at both dependency snapshots,
including 2D/3D construction, exactly one GUI publication and cleanup. An
independent audit requires all 35 packaged Python/JS assets to equal runtime
source and confirms the wheel README equals the 4,611-byte root README. Generated
receipts, XML, logs and executed notebooks remain ignored under build/.

The full Python suites pass **2,690 tests on each stack**, with no failures,
errors or skips. The lower total than the 2,719-test predecessor reflects removal
of 51 obsolete parameterized raw-wrapper cases, replacement by 12 public-widget
cases, and addition of five public-lookup plus five staged-diagnostic cases.
The final native selection passes **96 cases per stack**, covering Chromium and
WebKit in 2D and 3D: size controls, settings, renamed labels, focus/keyboard tabs,
whole-tab accessibility, camera commands and diagnostics, bounded errors and
repair after cleanup failure. Every frontend receipt is closed/error-free and
each backend acknowledges connections=0. This is affected-interaction coverage,
not a claim that the entire new 3,968-case hosted browser matrix has run locally.

All **65 notebooks execute successfully on each actual core interpreter**.
The 66-file metadata inventory includes the authoring template. An independent
source-cell/hash audit verifies each executed notebook matches its committed
input, every nonempty code cell executed and no output is an error. The four
affected companions are included; fresh diagnostic evidence is additionally
injected into the R156–R159 companion in a separate execution.

| Completed local gate | Minimum | Current |
| --- | ---: | ---: |
| Python tests, no failures/errors/skips | 2,690 | 2,690 |
| Executed notebooks, actual core kernel | 65 | 65 |
| Native affected-interaction cases, no failures/errors/skips | 96 | 96 |
| Closed/error-free frontend receipts | 96 | 96 |
| Acknowledged server shutdown, connections=0 | 1 | 1 |
| Editable/isolated wheel checks and asset equality | pass | pass |

All **961 JavaScript tests** pass. Fresh native evidence is also inspected by the
R156–R159 companion on both actual core kernels, including retained cleanup
owners, bounded ordinary/unprintable errors, observer failures and camera command
receipts. Optional browser tooling is absent from both core environments.

Minimum: Python 3.12.16, Panel 1.11.0, Param 2.1.0, Plotly 5.24.0, Bokeh 3.10.2,
NumPy 1.26.0 and NetworkX 3.2. Current: Python 3.15.3, Panel 1.12.0, Param 2.6.0,
Plotly 7.3.0, Bokeh 3.10.2, NumPy 2.5.5 and NetworkX 3.7. Dependency floors and
public viewer APIs are unchanged. Existing deprecation warnings remain visible;
intentional NumPy shape/dtype fault probes also warn on the current stack.

An independent audit of predecessor Actions run 52398713256 confirms 2,719 Python
tests and 65 executed notebooks per core lane; 35 wheel/runtime assets and README
match its exact Git source. All eight browser shards collected 492 cases each:
3,935 passed, one failed, no errors/skips. All 3,936 frontend receipts and retained
shutdown logs are clean, but the recomputed coverage validator correctly rejects
the failed invocation. That run remains failed. The new source needs its own
hosted result; predecessor artifacts are not final-source acceptance.

## Remaining private hooks and rating

**Post-change rating: 4.7/5**, up from the independent baseline review's 4.6.
This is an engineering assessment, not certification: correctness 4.7,
lifecycle/testing 4.8, maintainability 4.4, performance evidence 4.6 and
compatibility qualification 4.8. The average rounds to 4.7; hosted and deployed
platform gates prevent a 5-star claim.

The active compatibility mechanisms still include private Param binding/watcher
teardown, nullable FloatInput and LiteralInput conversion/status, camera/viewport
methods and completion queues, tab-header factories/wrappers, accessibility
reconciliation, and Plotly preparation/equality/layout handling. These should be
retired one boundary at a time after the public replacement meets the behavioral
regressions on both endpoints. Application subscription ownership, semantic
labels and camera epoch policy remain application responsibilities rather than
upstream bugs. This change adds no dispatch wrappers, dependency bump, gesture
retry, widened camera target or Plotly promise drain.

The highest-value follow-ups are the unresolved rare rapid-camera timeout,
a public camera transaction/readiness API with an explicit input-during-restore
policy, public exact binding disposal, representative p95/retained-memory budgets,
and native Windows/macOS, spoken screen-reader and physical GPU qualification.
Linux aarch64 software rendering does not establish those deployed results.
Saved Panel candidates stay deferred; no upstream PR is prepared or filed and no
HoloViews defect is established. See the updated
[retirement register](viewer-upstream-retirement.md) for individual removal gates.
