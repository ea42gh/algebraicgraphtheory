# Independent R146–R148 review and upstream assessment

Reviewed source: **7afa358e286c8c34d795caa1eb3a03d04146713c**, with R146
555fed5, R147 49a6705 and R148 7afa358 in order. Reviewed the
[plan](viewer-r146-r148-plan.md), [results](viewer-r146-r148-results.md), all changed
browser/core/notebook code, artifact consumers, contributor navigation, dependency
bounds and the active private framework adapters. This report changes no runtime
or test behavior. Fresh review evidence is distinguished from implementation and
hosted evidence below.

## Findings and remaining work

No high- or medium-severity viewer/runtime regression was found in R146–R148.
Their intended corrections are present, with three low-priority follow-ups.

### R149 — define the publication commit boundary after an effect-then-raise (low)

Location: tests/browser/test_controls.py, `_audit_tab_accessibility` at atomic
`temporary.replace(ledger)` and its finally cleanup (approximately lines 94–103).
A publication provider that performs the rename and then raises leaves the
completed success ledger present even though the audit raises. The temporary file
is gone. This is inconsistent with the broad wording that publication failures
leave no success artifact. Normal pre-rename failures are covered and cleaned.

Fresh native probes forward the real healthy audit and filesystem replacement,
then deliberately raise after the owned replacement's effect. All eight histories
reproduce the behavior across both stacks, engines and dimensions. Every browser
still closes cleanly; both owned server logs acknowledge connections=0. The ledger
contains a completed healthy native traversal, not corrupt JSON or false geometry.
**No actual operating-system after-rename error was reproduced**: this is a
fault-injected commit/acknowledgement boundary, not a demonstrated filesystem bug.

Choose the intended contract explicitly. A simple honest contract can treat the
successful atomic rename as publication commitment and scope no-success guarantees
to precommit failures. If the stronger guarantee is retained, reconcile an
exception after a possible effect using exact owned invocation/file identity;
never blindly delete a possibly newer caller's file. Add an effect-then-raise
regression for the chosen policy. Do not add general filesystem retry machinery
or imply process-crash/power-loss durability without fsync and separate evidence.

### R150 — re-audit redundant trace-container copying and its rationale (low)

Locations: camera_pane.py `_copy_json_containers` and `_plotly_json_wrapper`;
docs/viewer-compatibility.md serialization-correction paragraph.
The supported Panel 1.11.0/1.11.2 source already clones nested dictionaries and
object-list entries before popping arrays. Official v1.11.0 and v1.12.0 source
also contains that protection. A pure-Panel public pane construction probe retains
its original nested marker array on both installed endpoints, without importing
alg_graphs. Thus the old extraction-corruption rationale is historical, not a
fresh supported-floor reproduction.

Audit whether the extra recursive data-container copy can now be removed while
retaining numeric buffer identity, figure immutability, linked panes and unchanged
wire output. Clarify the dated rationale. **Do not remove the independent layout
snapshot or NaN-aware equality override merely because this one concern is
already handled upstream.** The current extra copying is defensive overhead and
private maintenance surface, not evidence of present output corruption. This is
a retirement/benchmark candidate; no production copy was removed during review.
Do not file a duplicate upstream PR for already-protected array extraction.

### R151 — refresh the current qualification endpoint (low, release maintenance)

Locations: ci/constraints-current.txt and pyproject.toml's Panel >=1.11,<2 range.
The frozen current lane still uses Panel 1.11.2/Param 2.5. Official Panel 1.12.0
was released on December 21, 2026 and is inside the allowed installation range;
the release also discusses Param 2.6. Latest source is not equivalent to a tested
replacement stack, particularly with the private adapters inventoried below.

Resolve and qualify a separate clean current snapshot on Panel 1.12 with compatible
Param/Bokeh/Plotly, preserving the minimum endpoint and all notebook/browser,
package, lifecycle and performance checks. Reassess adapters for retirement
before preparing upstream work. Keep support claims tied to qualified snapshots;
no 1.12 compatibility failure or success is asserted here. This is the known
representative-endpoint limitation made concrete by a new available release,
not an R146–R148 runtime regression or proof that dependency bounds are wrong.

## Plan comparison and regression review

| Ordered commitment | Assessment |
| --- | --- |
| R146 invalidate only the exact old success before providers run | Implemented at audit entry; unrelated evidence survives; no directory-wide deletion |
| Atomic completed publication and temporary cleanup | Closed same-directory NamedTemporaryFile, allow_nan=False, atomic replacement and owned cleanup; precommit failures/recovery covered; R149 narrows the broad post-effect claim |
| Before-traversal, outline and publication histories fail on baseline | Six genuine baseline failures; two publication cases intentionally require the new atomic provider boundary |
| R147 inspect the actual committed notebook cell | Sixty tests execute that cell with only the explicit input list changed; no separate duplicate validator or browser import |
| Finite numbers, types, identity and coverage | Enforced; bool-as-number aliases excluded, overflow rejected, repeated observations and nullable element IDs preserved |
| Preserve portable notebook/model/native distinction and close | Empty input default, stable IDs, cleared outputs, public inventory and idempotent close preserved; internal identity is not provenance |
| R148 durable source-qualified entrypoint | Corrected and linked to active plan/results/review; direct core and real Markdown navigation checks cover the inherited stale statement |
| Both-stack verification and ordered delivery | Three verified commits in order, canonical/mirror parity and exact-source new Actions run; separate branch preserves the preceding qualification |

The R148 assertion protects the particular inherited completion phrase plus the
presence of source/pending context; it is not a general natural-language verifier
of every possible paraphrased claim. Keep changing outcomes in source-qualified
results, as the corrected entrypoint now instructs. If generating status text from
CI data later, validate structured source/run/outcome records instead of expanding
a vocabulary blacklist.

R146 finally handling and unique temporary files are standard filesystem
engineering, not Panel/Plotly hacks. The notebook's narrow OverflowError handling
is an explicit numeric predicate; parser/filesystem failures remain observable.
New global-class method overrides exist only as scoped pytest fault injection,
forward actual providers and restore ownership; no new production global patch,
forced tab state, fake axe result, timeout increase or skip was introduced.

## Active hacks and compatibility boundaries

Here “hack” means a dependency-sensitive workaround or private integration, not
an assertion that the code is careless. These mechanisms predate R146–R148; all
34 canonical runtime blobs are unchanged by this remediation block.

| Mechanism and location | Why it exists / assessment | Upstream direction |
| --- | --- | --- |
| Plotly source equality override, camera_pane.py `_update_data_sources` | Avoids dirtying identical float buffers containing NaN gaps; also preserves dtype/shape and removed-column semantics. Confirmed still useful. | Focused Panel correctness/performance PR |
| Trace/layout ownership override, camera_pane.py `_plotly_json_wrapper` | Recursively copies trace containers and deeply snapshots layout while retaining buffers. Trace extraction protection already exists at the supported floor; layout isolation is a separate concern. | Retire redundant local part after verification; no duplicate extraction PR |
| Camera capture, camera_pane.js | Wraps the owned view's `_layout_data`, reads `_fullLayout.scene._scene.getCamera`, captures bounded post-release inertia frames, restores on disposal. Private frontend coupling. | Isolate Panel-vs-bare-Plotly behavior; stable camera/lifecycle hooks preferred |
| Viewport controller, viewport.js | Replaces per-view `_setViewport`, `_updateSetViewportFunction`, `_updateViewportFromProperty`, remove, and manages `_plot_promise`/relayout receipts. Fixes target/readiness, shared-view ordering and lifetime behavior. Largest frontend maintenance risk. | Small Panel bug fixes plus supported per-view render/relayout/lifecycle APIs |
| Tab-header identity, tab_headers.js | Wraps native `_update_headers` and remove to preserve headers/focus; reads private child-view structure. Trusted `new Function` isolates the shared factory's lexical lifetime. | Bare Bokeh/Panel tab repro first; retire adapter after upstream parity |
| Accessibility reconciliation, accessibility.py/js | Finds mounted model/view IDs, repairs field names, ARIA, focus/keyboard semantics and injects focus/button CSS. Graph field labels and theme choices are application policy; generic widget defects may be upstream. | Bokeh/Panel native widget accessibility tests; keep application policy local |
| Slider release bridge, slider_commits.py/js | Hidden ReactiveHTML service and native DOM listeners carry release identity separately from unchanged numeric values. Traverses model/view internals. | Possible Bokeh/Panel commit-event feature; repeated equal properties alone are not a bug |
| Mount/disposal/callback ownership, lifecycle.py, camera_pane.py, subscriptions.py | Uses Panel `_get_model`, `_models`, `_cleanup`, pn.state._views and Bokeh callback maps; tracks wrappers to preserve caller handlers and retry failed owned cleanup. Extensive tests, substantial private surface. | Public ownership/disposal hooks; do not upstream the entire application journal |
| Widget compatibility, widget_compat.py | StyleFloatInput preserves null updates; SemanticLiteralInput separates caller labels from parser decoration through `_state`/private conversion hooks; pn.Param._widgets supplies actual displayed controls. | Small Panel widget fixes and public validation/widget lookup APIs |
| Figure transaction integration, render_commit.py | Temporarily suppresses/restores Figure `_send_*_msg` hooks and reads stored `_props` for validated no-op performance. Provides stable identities and one owned publication. | Evaluate public batching; feature/API request unless a bare Plotly defect is reproduced |
| Frontend error classification, graphvisualization_gui.py `_in_process__events` | Distinguishes owned browser validation delivery from Python calls; owned invalid input is surfaced persistently while Python failures still propagate. | Supported Panel event-origin/context API if generalized |

Additional details matter: label/name capability detection uses public Params and
is ordinary compatibility code. Param watcher ownership and weak references are
normal application lifecycle engineering, not themselves bugs. Trusted factory
compilation is not user-code injection, but eval-dependent deployment/CSP behavior
still needs qualification; do not claim a new vulnerability from that alone.
The old GridBox child-update queue backport and old transport patches are retired;
supported Panel/Bokeh supply those corrections. Do not count them as active hacks.

## Which upstream PRs should be prepared?

**Yes, prepare small Panel submissions first, after checking the latest release
and main and searching for duplicates.** This review looked at release source and
ran independent probes on both installed endpoints; it did not file issues or PRs.
Source review is not a substitute for running a latest-release reproducer.

1. **Panel NaN-aware source comparison — strongest immediate candidate.** Pure
   pn.pane.Plotly style updates with unchanged finite arrays produce zero source
   data callbacks; the same arrays with NaN separators produce two. No alg_graphs
   module is imported. Both pinned releases reproduce it, and v1.12 still uses
   elementwise inequality. Prepare a focused regression/patch preserving dtype,
   shape, finite edits, strings/datetimes, removed columns and buffer identity.
2. **Panel LiteralInput label preservation — strongest small correctness PR.**
   A caller label `Motor (invalid)` becomes `Motor` after an invalid parse and
   successful recovery on both pinned endpoints. v1.12 still uses replacement of
   parser-state text. Preserve only the owned decoration and ideally expose
   validation status separately. Cover labels already containing state text,
   renaming while invalid, wrong-type recovery and caller observers.
3. **Panel nullable FloatInput — issue/design confirmation, then a small PR.**
   A populated input changed to None maps to NaN on both wire models; initial
   None construction is not the same path. v1.12 retains that conversion. Verify
   actual placeholder rendering on latest native browsers and confirm intended
   null-vs-NaN semantics before changing it. Bokeh already has a null representation.
4. **Panel viewport/camera integration — isolate into several minimal submissions.**
   v1.12's ordinary relayout paths use container, while the viewport-property path
   still calls Plotly.relayout with el. Start with a bare two-view Panel repro
   of target/readiness behavior and then propose a narrow correction. Separate
   supported completion/lifecycle hooks from application coalescing policy; do
   not submit the whole local viewport controller as one PR.
5. **Bokeh native tabs/accessibility/slider release — conditional targets.**
   Reproduce each issue with bare Bokeh widgets first, omitting Panel and graph
   code. Native keyboard/ARIA/focus/lifetime fixes belong at that component layer
   when confirmed. A release-token event may be a feature request rather than an
   equal-value-change bug. Graph labels and custom colors remain local policy.
6. **Plotly.py / Plotly.js — not yet a demonstrated bug PR.** Isolate Plotly.react,
   relayout and stable uirevision in a standalone JS page before assigning camera
   or reset failures to Plotly.js. Its documented interaction-persistence behavior
   is relevant; Panel can change that behavior through its supplied layout or
   target element. For Python, assess public batch_update first; stable add/delete
   transaction hooks may justify an API request, not a claim of a renderer bug.
7. **Param / HoloViews — no actionable defect established here.** Param callback
   lifetime requirements are primarily our ownership contract. HoloViews is not
   part of the active viewer's rendering/dependency path. No speculative PR is
   warranted without a separate minimal reproducer.

For each candidate keep a reproducer free of alg_graphs, a failing test on upstream
main, the smallest change, and release/version/browser evidence. Once a released
fix is qualified at both supported endpoints, delete the local override and its
private-representation assertions while retaining behavioral regressions. Removal
and measured reduction of private surface are more valuable than accumulating
another adapter. Current issue searches for NaN Plotly and LiteralInput label
returned no matches; that limited search does not establish novelty.

Primary references checked during review:

- [Panel 1.12 release, December 21, 2026](https://blog.holoviz.org/posts/panel_release_1.12/)
- [Panel v1.11.0 Plotly extraction](https://github.com/holoviz/panel/blob/v1.11.0/panel/pane/plotly.py)
- [Panel v1.12 Plotly comparison/extraction](https://github.com/holoviz/panel/blob/v1.12.0/panel/pane/plotly.py)
- [Panel v1.12 input conversion and parser labels](https://github.com/holoviz/panel/blob/v1.12.0/panel/widgets/input.py)
- [Panel v1.12 frontend relayout/viewport implementation](https://github.com/holoviz/panel/blob/v1.12.0/panel/models/plotly.ts)
- [Plotly documented uirevision persistence](https://plotly.com/javascript/uirevision/)

GitHub API release-file reads corroborate installed extraction behavior. Main
was observed at
4e8c5d13cee2f53158fc4aa621af873ab057dedf. No package upgrade was performed and
no claim of full Panel 1.12 runtime qualification is made.

## Fresh verification and hosted runs

| Fresh review evidence | Result |
| --- | --- |
| Exact reader/entrypoint core checks | 63 pass per stack; no failures/errors/skips |
| Effect-then-raise publication probes | Four per stack, eight reproductions; both dimensions/engines; correct raised error and surviving completed ledger |
| Latest review entrypoint navigation | Three core cases and four native browser cases per stack pass; updated review link resolves through README and AGENTS |
| Fresh frontend/backend cleanup | All sixteen fresh browser records closed/error-free; both owned Panel server logs clean and acknowledge connections=0; documentation acquires no Panel server |
| Pure Panel probes without alg_graphs imports | Both endpoints: finite source callbacks=0, identical NaN-gap callbacks=2, nested marker preserved, LiteralInput recovery strips caller suffix, dynamic FloatInput None maps to NaN |
| Source integrity | Reviewed test/notebook hashes match implementation acceptance; all 34 canonical runtime blobs unchanged |

The pure-Panel probe was refined when initial assumptions did not hold: initial
None and dynamic clearing are separate FloatInput paths, and current nested array
extraction preserves the source. These observations prevent an incorrect upstream
bug claim. Fresh reader checks execute the exact cell; full notebook/kernel runs
are supplied by the source-qualified hosted compatibility artifacts, not claimed
as additional fresh local full notebook executions.

The preceding [run 52193316000](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52193316000)
is **fully green, all seven jobs**, for exact source d2fa3ef. Both core artifacts
have 2,532 tests and 63 executed notebooks; both source/isolated-wheel checks,
versions, 34 runtime assets and canonical 4,611-byte README match. All four browser
artifacts were downloaded and independently inspected: **958 cases each, 3,832
passes total**, zero failures/errors/skips; all frontend records closed/error-free,
all three retained server-log files per lane clean and acknowledged, 120 real
axe/reciprocal-identity pairs, 64 complete focus ledgers and 64 restored fault
packets. Those are completed records, not all distinct server acquisitions.
Browser durations: minimum Chromium 41.32 min, minimum WebKit 50.83, current
Chromium 54.10 and current WebKit 41.07. JavaScript has 934 passes.

The R146–R148 [run 52198136803](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52198136803)
qualifies exact source 7afa358. At 2026-12-28T01:17:05+00:00, both compatibility jobs and
JavaScript pass; all four browser jobs remain in progress, with no reported failed
job. Both downloaded core artifacts independently validate **2,593 passes and 63
actual executed notebooks per stack**, no browser extras in core, correct pinned
versions, source/wheel smoke, matching 34 runtime assets and README. The completed
JavaScript log has 934 passes and zero failures/skips. The new **964-case per-lane**
full browser matrix is still pending and is not qualified by the preceding run.

Raw artifacts and audit/probe scripts remain ignored under
build/quality/review-r146-r148/ and build/quality/r146-r148-hosted/.


## Rating and improving it

Overall rating remains **4.7/5 for the qualified Linux stacks**, not blanket
platform/version certification. Runtime 4.9, ownership/recovery 4.9, performance
4.0, maintainability 4.3, tests 4.9, compatibility 4.8 and release confidence 4.8
sum to **32.6 / 7 = 4.66**, rounded. The new findings are narrow contract/retirement/
qualification work; they do not demonstrate a new viewer rendering defect.

Close R149 with an explicit commit policy, reduce redundant private work in R150,
and refresh qualification in R151. Then audit the pending final-source matrix.
For a meaningful move toward 5, reduce the private hooks via small upstream fixes
and supported APIs, measure representative 2D/3D latency and retained-memory
budgets, shard CI deterministically without weakening coverage/cleanup, and
qualify native Windows/macOS focus, spoken screen readers and physical GPU
lifecycle. The 54.10-minute predecessor browser lane leaves limited margin under
60 minutes. The author retains license/release decisions.
