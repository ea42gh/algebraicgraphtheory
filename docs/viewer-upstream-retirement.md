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
| Public widget lookup, event origin and callback disposal | Current code reads private widget/model/dispatch registries; Panel 1.12 already provides root-owned dispatcher lifetimes internally | Reproduce the remaining public late-registration/lookup/disposal needs on latest; avoid reproposing the now-released cleanup implementation; seek API agreement, not the whole graph-specific journal |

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
| Slider commit identity bridge | Native release/commit event distinct from unchanged property values; rapid/equal releases, model identity and cleanup parity | Deferred feature discussion |
| Root/model/dispatch/callback ownership | Supported acquisition/disposal APIs; public close idempotency, exact caller callbacks, partial failure/recovery, weak collection and transport teardown | R151 delegates current-stack dispatch cleanup to the new Panel root ledger; legacy snapshot/unwrap is minimum-only. R152 uses public hold for incremental late registration; R153 retains only a weak trusted dispatcher index from owned root ledgers. Remove the remaining adapter after widget/API parity or a separately justified floor raise |
| LiteralInput/null widget overrides | Released small Panel fixes and public validation/null semantics across supported endpoints | Deferred Panel candidates |
| pn.Param._widgets and frontend-event context | Public displayed-widget lookup and event-origin API; one-publication, settings and error-recovery behavior | Retain pending supported API |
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


The two-size-slider migration is now implemented; see the adapter retirement results.
The current late-callback path uses public hold instead of rewrapping caller
registries; exact replacement lookup is limited to dispatchers actually observed
through owned root ledgers. This is not a new guarantee for arbitrary caller-
written or foreign private dispatchers. The camera timeout remains unlocalized;
new bounded evidence and held-provider controls do not establish an upstream
Panel/Plotly/WebKit defect. The matched copy comparison is now a committed
benchmark with an isolated historical reference, not a restored production copy.


## Size-control retirement update

Both raw Bokeh dispatch subclasses and their weak identity indexes are deleted.
Height/Width use Panel IntSlider and Param subscriptions on both endpoints. The
historical R151–R156 mechanism descriptions above explain prior source; they are
not an active adapter inventory. Full GUI cross-document parity remains outside
the current contract. Other retirement gates remain active; no upstream PR is filed.
