# Review of R164–R165 and adapter retirements

Reviewed source: **1ba3eeb670fc317613ad3feba18b34fbd8055e86**. Compare the
[implementation plan](viewer-r164-r165-plan.md),
[implementation results](viewer-r164-r165-results.md) and
[previous review](viewer-adapter-retirement-review.md).
This review changes documentation only; application source and dependency floors
remain unchanged. Findings below supplement the completed committed inventory.

R166 and R167 are subsequently addressed in the [ordered remediation results](viewer-r166-r167-results.md). The findings and rating below remain evidence for the reviewed predecessor.

## Findings

### R166 — P2: the size cache can acknowledge an uncommitted reentrant assignment

Relevant code: graphvisualization_gui.py:1761–1776 (size deduplication),
2185–2190 (_update_size drops work while rendering), and 2786 (_last_size records
current GUI parameters after publication callbacks).

A caller uses ordinary public Panel/Param APIs to observe the displayed Plotly
pane. During publication of height 501, its observer assigns gui.height=502.
_update_size returns because rendering is active. The figure's layout remains
501, but the outer pane/widget take 502, and _last_size is recorded as 502.
The cache has therefore acknowledged a desired value that was not committed to
the figure. A fresh valid native receipt for 502 advances the source sequence
but is discarded as already published, leaving the figure unchanged.

Core probes reproduce this for Height/Width in 2D/3D on both stacks. Native
counterexamples obtain the displayed pane through public view().select,
register a normal object observer, and use real pointer movement away/back to
release the current target. The fresh source sequence reaches 1. Height remains
GUI/pane/cache 502 versus figure 501; Width remains 622 versus figure 621.
A different subsequent target repairs the state.

**Impact must be stated precisely:** the live outer pane and native frame use
502/622 in these observations, including after a style refresh. Screenshots can
therefore look correct. The retained figure/layout still disagrees with GUI
state and native presentation; consumers exporting or inspecting the figure get
the earlier dimensions. This is a derived-state/cache and repair gap, not a
reproduced stale on-screen canvas. It is not a Plotly rendering defect.

The initial lost reentrant size request predates R164. R164 newly uses _last_size
as a deduplication authority, so its repeated-release/repair path now relies on
that invalid acknowledgement. No ordinary canvas regression relative to the
retired raw-pane implementation is established by this probe.

Queue legitimate reentrant size work through the existing GUI update owner,
snapshot the size actually committed/published, and deduplicate against that
snapshot. Use the existing source-specific widget projection guard to avoid
turning numeric projection echoes into extra renders. Preserve both distinct
caller assignments; two requested sizes may legitimately require two coherent
publications. Add convergent observer tests for both fields/dimensions, retained
figure/native coherence, same-target receipts, and throwing-publication repair.
The current repair test covers a throwing publisher, not successful publication
with a reentrant command.

### R167 — P2: native release bindings are not owned across partial failure

Relevant code: slider_commits.js:31–45 (registration before bindings.set),
57 (removed-binding release), and 64–70 (terminal guard and fail-fast disposal).

The shared native bridge registers start/change/end callbacks before publishing
the binding into its owner map. If api.on takes effect and then throws, or a later
registration fails, state.dispose cannot find those prepared native handlers.
A six-route Node probe of the actual script leaves zero handlers only when the
first registration fails before effect. Other boundaries retain one, two or
three native handlers after explicit disposal.

Disposal has a second ownership gap: it marks disposed=true before releasing
providers, stops at the first api.off exception, and every later dispose call
returns immediately. Repairing the provider and retrying therefore does not
finish release. With two bindings, a first before-effect failure leaves both
sets of three handlers; an after-effect failure removes the first set but leaves
the second set. In both cases the second provider is never attempted.

Native probes execute the unchanged production script against an actual viewer
widget's noUiSlider API in an isolated test namespace. Registration/release faults
are controlled provider decorators. A wrapper counts actual callback invocation
after disposal and retry, without reading a private native event registry. The
retired change callback is still physically invoked once by a real ArrowRight,
while its logical guard prevents a commit (sequence stays zero). The independent
caller also receives exactly one event, and the real GUI remains usable. The
probe manually removes its own namespace afterward; that manual cleanup is not
claimed as service recovery.

All nine current/prior-source Node observations are identical against 9240afd:
this is an **inherited production-service failure-path gap**, expanded to size
controls by R164, not a newly introduced ordinary-use listener leak. The native
API failure model is explicit; no spontaneous on/off failure or unbounded process
memory leak is established. The R157/R161/R165 diagnostic observer's stronger
ownership journal does not cover this separate production bridge.

Prepare exact release ownership before registration effects, make callbacks
inert on failed acquisition/retirement, attempt independent releases, retain
unfinished stages, and retry them after provider repair. Test all three register
boundaries, before/after effect, reentrant disposal, multiple APIs and surviving
caller handlers. Keep the existing single native service and public widgets;
restoring raw pane dispatchers would not solve this boundary.

## R165 diagnostic formatting assessment

The targeted Python formatting correction is sound. Conversion, explicit
unprintable fallback, coercion to an ordinary string and truncation all sit inside
a protected formatter. Messages are bounded at 1,024 characters with a truncation
marker. Capture, cleanup and write/logging paths use it. The original exception
and unfinished handle owner survive the tested secondary failures and
cancellation. The final print guard deliberately preserves an already in-flight
primary exception when fallback printing also fails; it is not suppression of a
GUI projection/rendering error.

No new R165 formatting regression was reproduced. Fresh focused tests and hosted
core/browser coverage support the intended failure cases. R165 is test-diagnostic
infrastructure, not a replacement for the production slider binding owner; the
R167 finding should not be attributed to the formatter.

## Plan comparison

| Planned work | Reviewed result | Remaining qualification |
| --- | --- | --- |
| Exact-source predecessor and follow-up Actions audit | Both run stages are independently audited; current head has all twelve jobs green | Does not cover histories missing from the committed inventory |
| Reuse one service for five existing sliders | Implemented; stable row placement, source/sequence/disabled validation, integer size normalization and camera-specific epochs | R167 exposes incomplete native provider failure ownership |
| Repeated size targets and one publication | Settings/public projection, keyboard/pointer, both throttling policies and both dimensions have sensitive tests; integer float artifacts are handled | R166 exposes invalid committed-size acknowledgement during nonthrowing reentry |
| Public widgets and adapter retirement | Raw Bokeh pane classes, dispatcher indexes, synthetic bridge route and private displayed-widget retrieval remain absent | Other explicitly retained framework/DOM boundaries remain |
| Bounded nonthrowing Python failure formatting | Implemented and exercised through independent primary/capture/cleanup/write/logging failures | No new formatting defect reproduced |
| Notebook/browser and package qualification | Complete at the reviewed head, with fresh review counterexamples documented separately | Native desktop/AT/physical GPU and representative performance gates remain |

Integer normalization is a legitimate typed-widget boundary: noUi can report
620.9999999999999 at pixel 621. Only size fields are normalized; camera precision
is preserved, and malformed fractional backend payloads are rejected. There is
no new read-only frontend write, forced click, gesture retry, enlarged camera
target/timeout, global throttling override or Plotly promise drain. The historical
private attribute name _camera_slider_commits holds one shared service, not a
second service or restored compatibility alias.

## Active hacks and retirement status

| Boundary | Status / next removal proof |
| --- | --- |
| Raw _OwnedBokeh/_LegacyOwnedBokeh and dispatcher registries | Retired; source search finds no active implementation or fallback alias |
| Private displayed pn.Param widget retrieval | Retired; public tags/select return existing widgets without calling a factory |
| Param/root lifecycle internals | Private model inventories, watcher/binding teardown, _internal_callbacks and _widgets.clear remain; require exact public disposal and failure/reentry parity |
| Native slider release integration | Retained and expanded to five widgets; relies on view.parent/children/shadow roots and noUi events. Fix R167 and qualify a public repeated-release/disposal API before removing it |
| LiteralInput/null conversion overrides | Private conversion, rename and validation-state boundaries preserve caller labels and blank/null fields; require qualified public semantics |
| Camera/viewport integration | Private view/model methods, scene state and completion/order queues remain; require public transaction/readiness, multi-view ordering and disposal parity |
| Tab-header compatibility | Native header method/factory wrappers and trusted compilation remain; require native keyboard/focus/remount and deployment/CSP parity |
| Plotly preparation/equality/layout handling | Panel Plotly method overrides, NaN/dtype-aware comparisons, figure hooks and detached layout ownership remain; require buffer/atomicity/publication and matched-performance parity |
| Accessibility reconciliation and CSS | Framework-specific DOM repairs remain alongside application semantic labels; retire generic repairs only after native parity |

The shared service now walks/observes the common viewer row rather than just the
camera column. That includes graph views and is a sensible scope to investigate
for unnecessary reconciliation during style/signal redraws. Its latency or
retained-memory cost was not quantified here; this is a performance follow-up,
not an established new bottleneck. Measure matched quiet/active histories before
claiming a regression or benefit.

R166 and R167 are local state/ownership problems, not established Panel, Plotly
or HoloViews bugs. HoloViews is not the active render path. Deferred Panel
candidates remain in the [retirement register](viewer-upstream-retirement.md);
no upstream submission is made. Application ownership journals and semantic labels
remain application responsibilities even after framework overrides are retired.

## Source-qualified evidence

[Actions run 52589218496](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52589218496)
completed successfully at **1ba3eeb670fc317613ad3feba18b34fbd8055e86**, all twelve
jobs green. Downloaded artifacts independently establish:

- 2,733 Python tests per core lane; no failures/errors/skips.
- 66 notebooks per lane with exact Git cell sources, all nonempty code executed
  and no error outputs; optional browser packages absent from core.
- Source and isolated-wheel smoke pass both dimensions with one GUI publication;
  Python/runtime versions equal each pinned stack; all 35 Python/JS wheel assets
  and the 4,611-byte README equal exact Git source.
- All eight browser shards pass 514 actual cases each: **4,112 executions**, no
  failures/errors/skips, 4,112 closed/error-free frontend receipts and clean
  acknowledged connections=0 backend shutdowns.
- Embedded and independent receipts match exact source and actual JUnit node
  identities; the independently recomputed disjoint/full four-lane coverage
  summary equals the hosted summary (1,028 cases per lane, 514/514 shards).

Fresh local positive controls pass **76 focused Python tests per stack** and all
**964 JavaScript tests**. Review-only native counterexamples pass **16 assertions
per stack** (eight R166, eight R167) across both engines/dimensions, with zero
errors/skips, closed/error-free frontend receipts and clean acknowledged server
shutdown. Their green result confirms the defects they deliberately assert; it
is not product acceptance or committed regression coverage. Core reentry probes
also reproduce both fields/dimensions, and nine Node provider-failure probes
match the pre-R164 script exactly.

Temporary review fixture errors in shadow-DOM lookup, teardown source capture
and scalar-vs-array marker observation were corrected before the final clean
counterexample run. They are not production findings. Isolated native provider
namespaces are manually reclaimed after observation. All temporary container
app/test files are restored/removed; the 145-file committed source manifest again
matches both containers. Exploratory sources, JSON, XML, logs and artifacts stay
ignored under build/quality/r164-r165-review. No production fix is folded into
this review.

## Rating and improvement priorities

**4.6/5**, revised from the implementation assessment's 4.7. Strong complete CI
and real adapter deletions improve confidence, but do not close the newly
reproduced cache and native failure-ownership gaps. This is an engineering
assessment, not a certification.

| Criterion | Rating / 5 | Principal limit |
| --- | ---: | --- |
| Correctness and interaction completeness | 4.5 | R166 retained-figure/cache incoherence under valid reentrant commands |
| Lifecycle and failure testing | 4.6 | R167 native acquisition/disposal journal is incomplete |
| Maintainability | 4.4 | Real retirements help; private projection/lifecycle and view-tree coupling remain |
| Performance evidence | 4.6 | Representative p95/retained-memory budgets and changed observer-scope costs remain unqualified |
| Compatibility qualification | 4.8 | Both hosted stacks and full browser coverage pass; deployed platform gates remain |

The mean rounds to 4.6. Prioritize R166: queue reentrant size requests and commit
an actual publication snapshot, using existing projection guards to preserve
one publication for a single change. Then fix R167 with prepared independent
native release ownership and repair proofs. Add the discovered histories as
sensitive committed regressions, execute their notebook/native counterparts and
requalify the corrected exact source. Preserve the successful public-widget
retirements and the R165 formatting fix.

After correctness/ownership, measure and scope native observer work; retire the
remaining private boundaries through qualified public replacements. The older
rapid-camera timeout is still unlocalized; a green run does not attribute or fix
it. Native Windows/macOS keyboard/focus, spoken screen-reader, physical GPU,
representative end-to-end p95 and retained-memory qualification remain release
gates. Repeating the existing green suite alone cannot establish those results.
