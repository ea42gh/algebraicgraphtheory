# Private adapter retirement results

Work follows the [plan](viewer-adapter-retirement-plan.md) and
[independent review](viewer-r156-r159-review.md). Only completed checks are recorded.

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
