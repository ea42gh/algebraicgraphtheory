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
