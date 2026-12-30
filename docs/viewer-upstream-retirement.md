# Deferred upstream candidates and compatibility retirement register

Saved for later consideration as requested. This is a decision register, not
permission to file upstream issues/PRs. The [R146–R148 review](viewer-r146-r148-review.md)
contains reproductions and source references. No upstream submission is made by
R149–R151. Recheck latest release/main and duplicates before preparing any patch.

## Panel PR possibilities — deferred

| Candidate | Existing evidence | Before preparation |
| --- | --- | --- |
| NaN-aware Plotly source comparison | Pure Panel: unchanged finite arrays give zero source callbacks; NaN-gap arrays give two on 1.11.0/1.11.2; 1.12 source still uses elementwise inequality | Reproduce on latest; preserve dtype/shape/real edits, datetime/string arrays, deleted columns and buffer identity |
| LiteralInput caller-label preservation | Motor (invalid) becomes Motor after invalid parse/recovery on both pinned endpoints; 1.12 source retains text replacement | Latest public widget/browser repro; labels containing status text, relabeling while invalid, wrong-type recovery; discuss a public validation state |
| Nullable FloatInput updates | Populated value changed to None maps to NaN; initial None construction is a different path | Latest native placeholder rendering and intended null-vs-NaN semantics; narrow change with maintained conversion behavior |
| Plotly viewport target/readiness and completion API | 1.12 viewport property path uses el while ordinary relayout paths use container; local controller owns ordering and receipts | Bare two-view Panel repro; separate small target/readiness fixes from public lifecycle/completion API requests |
| Public widget lookup, event origin and callback disposal | Raw size-control dispatchers and private displayed-widget lookup are retired; remaining model/binding teardown still lacks public disposal parity | Reproduce the remaining public late-registration/lookup/disposal needs on latest; avoid reproposing the now-released cleanup implementation; seek API agreement, not the whole graph-specific journal |

Do not propose a new nested-array extraction fix: the supported Panel floor
already copies nested containers. R150 tests retirement of the redundant local
copy while preserving layout isolation and numerical buffers.

## Active mechanisms and retirement gates

| Active integration | Retirement path and acceptance gate | Status |
| --- | --- | --- |
| Trace-container copy in camera_pane.py | R150: rely on supported Panel extraction; original figure and arrays survive nested/object-list extraction and linked panes; matched timing/allocation comparison | Retired in R150; behavioral and matched preparation checks pass |
| Independent layout snapshot | Public detached layout/wire ownership guarantee or equivalent local preparation design; camera/no-op identity and atomic rollback tests | Retain |
| NaN/dtype-aware source equality | Released Panel fix qualified at minimum/current or a justified floor update; unchanged NaN gaps remain quiet and true edits publish | Deferred Panel candidate |
| Camera capture and bounded inertia sampling | Supported per-view camera-state/readiness/disposal hooks, or bare Plotly fix if isolated; first drag, style/signal refresh and reset survive in 3D | Retain pending API/parity |
| Viewport private methods/promise queue | Supported per-view relayout receipts, correct target/readiness, shared-view ordering and cleanup; retain receipt/caller/reentrancy tests and paired latency/memory evidence | Retain; highest maintenance priority |
| Tab-header method wrappers and trusted factory compilation | Bare Bokeh/Panel tab fix preserving native header/focus identity, remount, disabled/renamed/closable tabs and caller lifetimes; reassess CSP deployment behavior | Retain pending native parity |
| Accessibility reconciliation and theme CSS | Generic native widget label/ARIA/keyboard fixes upstream; keep graph-specific labels/theme decisions local; axe plus per-field native focus and desktop/AT checks | Retain application policy; migrate generic repairs when proven |
| Slider commit identity bridge | Native release/commit event distinct from unchanged property values; rapid/equal releases, model identity and cleanup parity | Shared camera/size service; R167 hardens prepared registration and retry ownership; retain pending supported release/disposal semantics |
| Root/model/dispatch/callback ownership | Supported acquisition/disposal APIs; public close idempotency, exact caller callbacks, partial failure/recovery, weak collection and transport teardown | Raw Bokeh pane subclasses, weak dispatcher indexes and subscription change route deleted. Public Panel IntSlider/Param routes now own size updates; private Param binding teardown remains gated |
| LiteralInput/null widget overrides | Released small Panel fixes and public validation/null semantics across supported endpoints | Deferred Panel candidates |
| Param displayed-widget identity and binding teardown | Public select/tags retain existing identities; public disposal still needs exact owned-binding release | Private lookup retired. Private _widgets.clear and internal callback teardown remain isolated in lifecycle.py pending public disposal parity |
| Figure hook suppression/private layout reads | Public Plotly batching/transaction hooks meeting stable trace/layout identity and one-publication requirements; validate public batch_update first | Deferred API investigation |

For each future retirement: establish behavior with a minimal framework-only
reproducer, qualify the released correction, remove only the corresponding local
boundary, retain behavioral regressions, rerun notebook/native camera/settings/
cleanup checks on both stacks, and measure latency/retained memory. A successful
model test alone cannot establish browser parity. Keep application policy and
ownership bookkeeping local when it is not an upstream defect.

Bokeh submissions require bare Bokeh keyboard/ARIA/tab/release reproductions.
Plotly.js submissions require a standalone react/relayout/uirevision case outside
Panel. Public transaction requirements may be API requests. No actionable Param
or HoloViews defect is established; HoloViews is not the active rendering path.
Old transport/GridBox queue patches are retired and must not be reintroduced.


The two-size-slider migration is implemented; see the
[adapter retirement results](viewer-adapter-retirement-results.md). The former
late-callback dispatcher wrappers/indexes are deleted, rather than extended.
The camera timeout remains unlocalized; bounded evidence and held-provider
controls do not establish an upstream Panel/Plotly/WebKit defect. The matched
copy comparison is a committed benchmark with an isolated historical reference,
not a restored production copy.

## Size-control retirement update

Both raw Bokeh dispatch subclasses and their weak identity indexes are deleted.
Height/Width use Panel IntSlider and Param subscriptions on both endpoints. The
historical R151–R156 mechanism descriptions above explain prior source; they are
not an active adapter inventory. Full GUI cross-document parity remains outside
the current contract. Other retirement gates remain active; no upstream PR is filed.


## Existing-widget lookup retirement update

Viewer-owned Param forms provision public field tags through constructor specs.
Public select/tags retrieve the exact displayed widgets without creating links;
labels may change and displayed parameters may be added. No private _widgets
lookup or pn.Param.widget factory call remains in that retrieval path. The
private _widgets.clear call in lifecycle teardown is a separate boundary and is
retained with its disposal gates. Caller specs are copied, and conflicting
metadata raises rather than silently selecting a different widget.


## Native ownership qualification

[R166–R167](viewer-r166-r167-results.md) correct application queue/cache and native subscription ownership. Callbacks are owned before registration, retired before busy guards and independently released with retry. These fixes retain the existing view-tree/noUi integration; they do not establish an upstream framework defect. Retirement still requires a supported public release event with stable identities, unchanged-value releases, caller ownership, removal/replacement and physical-disposal parity. Python disposal requests are distinct from native physical acknowledgement. No upstream submission is made.


The [R166–R167 review](viewer-r166-r167-review.md) identifies R168–R171: failed-publication repair, installation-generation fencing, pending-frame ownership and observer reconciliation failures. Those corrections are implemented and qualified as recorded in [R168–R171 results](viewer-r168-r171-results.md). The native boundary still requires the public replacement gates above; fixing application ownership does not retire that boundary.


R168–R171 retain one live owner across layout calls, fence terminal generations, own exact frame tickets and separate pending observations from confirmed roots. Independent callbacks survive controlled native failures, removal and repair. These corrections add no framework method patch and establish no upstream defect. Retirement still requires supported public release identities, unchanged-value releases, removal/replacement and physical-disposal parity; Python disposal requests remain distinct from native physical acknowledgement. Deferred Panel PR candidates remain saved for later consideration.


## R172–R173 scheduler boundary

The frame ticket now fences its own in-flight cancellation. The native scheduler acquisition contract is explicit: return its handle or fail without queuing work. Out-of-contract effect-then-throw wrappers retain logical callback safety but have no physical-completion guarantee without a handle. This closes the two bounded findings without another framework override, a new registry or a changed dependency floor; see [qualification](viewer-r172-r173-results.md). Public release/disposal retirement gates and saved upstream candidates remain unchanged.


## Lifecycle maintenance

The native lifecycle record is authoritative for retirement/closing; in-flight observation count is derived from its root set. Three promoted review probes and nested-observation cases protect exact cancellation and deferred cleanup. This removes duplicate state without a new framework override or changed provider contract. Existing public replacement gates and deferred upstream candidates remain unchanged; see [maintenance qualification](viewer-maintenance-results.md).
