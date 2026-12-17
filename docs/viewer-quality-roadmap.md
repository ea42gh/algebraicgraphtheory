# Viewer quality roadmap

The latest [interaction fixes](viewer-interaction-plan.md) and
[post-remediation quality assessment](viewer-interaction-quality.md) supersede the
active-queue pointers below; earlier milestones remain historical evidence.

The active queue is now the [review follow-up and quality plan](viewer-review-followup-plan.md)
for `ad98f9e`, with the [control ownership matrix](viewer-control-matrix.md).
The earlier correction/milestone records below remain historical evidence.


The active corrective queue is the [viewer correctness plan](viewer-correctness-plan.md),
covering the nine findings from the review of `056c2f4`. Functional acceptance
checks take priority over additional latency optimization.

This roadmap turns the design review's remaining quality gaps into verifiable
work. The current development base is `47a006f` on remote `current`, which already
has a separate `GraphVisualizationGUI`, a Plotly builder, cache tokens, settings,
and substantial camera work. Preserve those features. The earlier
`codex/viewer-baseline-review` branch is historical evidence, not a replacement
for this implementation.

The quality goals follow the intent of ISO/IEC 25010: correctness, reliability,
performance efficiency, maintainability, compatibility, and usable interaction.
The star rating was an engineering assessment, not a certification.

Milestone 3a now adds [explicit nested update transactions](viewer-milestone3.md);
[Milestone 3b](viewer-milestone3b.md) batches signal endpoints and exact stem styles.
The [renderer camera refresh fix](viewer-camera-refresh.md) closes the observed
container notebook reset. [GUI ownership](viewer-gui-updates.md) now has one
publication path with nested transactions and counted browser checks. [Stable layer identities
and subscription ownership](viewer-layers-subscriptions.md) complete the next resource
ownership boundary. [Lifecycle disposal](viewer-lifecycle.md) now implements `close()`, session/view
teardown and retention checks. [Performance benchmarks](viewer-performance.md) now
provide seeded Python/browser measurements and repeated-lifecycle memory observations.
The first measured optimization uses numeric array payloads to remove repeated
Plotly list validation; matched large-graph Python updates improve, while browser
tail gains remain mixed. NaN-aware pane publication now removes redundant geometry transfers; a same-view
comparison records modest 3D latency gains. Guarded numeric palette callbacks now reuse node traces and avoid unchanged
camera/revision validation, improving median 3D latency. Kernel/comm scheduling
and narrower wire publication remain open; the browser tail improvement is limited. The provisional browser latency target
remains unmet. Background-job concurrency
(when introduced), broader operating-envelope budgets, compatibility and browser
release gates remain open.

## Delivery order

| Block | Deliverables | Completion evidence |
| --- | --- | --- |
| 2 — Color pipeline and marker rendering, implemented | Separate ordered values, normalization, immutable palettes and Plotly presentation; bounded palette caching; one graph marker trace; independent node/edge/signal scales; explicit categorical colors | [499 tests on Windows/Linux, executed notebooks, and live browser scale/palette checks](viewer-milestone2.md#verification) |
| 3 — Update transactions and resource ownership | One update owner; coalesced invalidation; batched signal endpoints and stems; stable layer identities; documented subscriptions | Tests for one publish per transaction, preserved unaffected arrays, repeated hide/show/update, and independent viewers |
| 4 — Lifecycle disposal implemented; future concurrency gated | Idempotent `close()` for GUI/renderer-owned resources; ownership table for watchers, callbacks, tasks, figures and buffers; cancellation/generation tokens for optional background layouts | Repeated mount/update/close tests; no callbacks after close; stale results ignored; no retained viewer after cleanup; notebook and server session teardown checks |
| 5 — Measured operating envelope | Reproducible browser and Python benchmarks; separate layout, mapping, construction, transport and render costs; explicit exact/approximate line modes | [24-workload Windows/Linux results, browser p50/p95, metadata, trace/snapshot sizes and 96 close cycles](viewer-performance.md); longer runs, native/GPU accounting and the 100 ms interaction target remain open |
| 6 — API and migration contract | Public entry-point inventory; typed/documented input shapes and units; snapshot-to-current migration guide; settings schema/versioning; dependency support matrix | Compatibility tests, settings round trips, supported-version CI, and documented deprecation policy before removal |
| 7 — Interaction/accessibility release gate | Keyboard-operable controls, associated labels, readable focus/error states, truthful colorbars, camera preservation, graph identity in hover/selection | Browser tests for every tab and 2D/3D transitions, keyboard checks, accessible labels, and palette/scale changes that preserve camera and geometry |

Blocks can overlap when independent, but API removal, automatic backend switching,
or performance claims require their corresponding evidence. Graph mathematics
and raw values must never change silently to meet a display budget.

## Lifecycle contract

- Each viewer owns its pane, widgets, subscriptions and scheduled tasks. Shared
  state must be explicit; immutable palette tables may be shared process-wide.
- Store actual watcher/callback handles when registering them. `close()` removes
  them, stops periodic callbacks, cancels owned tasks, clears per-viewer caches,
  and releases GUI references. It must be safe to call twice.
- Closing one view must not close a caller-owned shared data/model object or
  another viewer. A clone receives independent UI resources.
- Background work receives an immutable input snapshot plus a generation ID.
  Its result is applied only on the owning document thread if still current and
  open. Synchronous notebook/export use must not require a running event loop.
- Tests must inspect retention with weak references and bounded repeated-update
  memory, rather than relying solely on a successful `close()` return value.

## Performance and memory budget policy

Use seeded sparse graphs at 100, 1,000 and 10,000 nodes, independently varying
edge count and style cardinality. Include 2D/3D, labels, arrows, numeric/literal/
categorical colors, exact versus approximate line styles, and repeated signals.
Measure cold and warm runs. Keep graph layout fixed when measuring color updates.

An initial target is a warm p95 below 100 ms from control release to rendered
update for a 1,000-node sparse teaching graph without arrows. This is a target to
evaluate, not a claim or a hardware-independent CI threshold. Publish the
supported workload and exceptions once measured.

CI should enforce structural budgets: one graph marker trace independent of color
count; bounded palette entries and table sizes; unchanged topology/position buffers
on palette edits; no callable reevaluation for a scale-only update; no accumulated
traces, watchers, tasks or frame history. Track total retained bytes in the benchmark
report, including Python objects, Plotly arrays and browser resources. The current
harness reports traced allocations, RSS and optional browser heap observations
separately; it does not yet account for total native/GPU retained bytes.

Exact edge styling may require one trace per distinct line style. Approximation
must be opt-in, named in the interface, and reflected in the colorbar. Do not hide
edges/arrows/labels or change backend implicitly to satisfy a latency target.

## Compatibility, accessibility and release policy

- Preserve existing constructor, `create_figure`, `update`, `view`, GUI and helper
  APIs while adding explicit color-scale options. Document any changed private
  representation assumptions in tests. No dependence on raw cache dictionaries
  should leak into new public APIs.
- Introduce versioned settings with migration tests before changing field names.
  Deprecated public options need a documented replacement and at least one
  supported release carrying a warning before removal.
- Test the supported Python/Panel/Param/Plotly versions in CI. Keep minimum and
  current dependency jobs distinct; do not imply that one local environment proves
  the entire range works.
- Errors must identify the offending channel and expected shape/domain, preserve
  the last valid display, and be visible beside the relevant control. Numeric
  quantities require labeled units/ranges; color alone is insufficient.
- Include keyboard navigation, control-label association and focus visibility in
  browser checks. Treat saved settings, mouse camera changes and direct Python
  updates as equal entry points to the same state.
- A teaching release requires all relevant numerical and interaction checks,
  explicit triage of pre-existing failures, a measured operating envelope, and
  reviewed documentation. License selection remains the author's decision.

## Immediate milestone 2 boundary

Implement the color pipeline and graph marker batching against the newer renderer
and GUI. Keep line/arrow styling exact and preserve reciprocal/self-loop geometry.
Do not refactor the state machine or replace the camera bridge as part of this
milestone. Record current test failures before editing and verify that no new
unrelated failures appear. The four later quality goals remain tracked here even
when they do not block this focused milestone.

References: [ISO/IEC 25010](https://www.iso.org/standard/78176.html),
[Plotly marker/line capabilities](https://plotly.com/python/reference/scatter/),
[Panel Plotly pane](https://panel.holoviz.org/reference/panes/Plotly.html).
