# Viewer lifecycle disposal

`GraphVisualization.close()` and `GraphVisualizationGUI.close()` permanently
release owned resources and return `None`. Both are idempotent and expose a
read-only `closed` property. A GUI closes the renderer it constructed; callers
cannot inject a shared renderer through the current constructor. Closing one GUI
never closes another GUI or a caller-owned enclosing layout/document/server.

```python
gui = GraphVisualizationGUI(G, pos=pos)
display(gui)
# Later, on the owning notebook/server thread:
gui.close()
assert gui.closed
gui.close()  # Safe to repeat.
```

Rendering cannot reopen a closed instance. Renderer `modify_pos`, `set_signal`,
`create_figure`, `update`, `transaction`, `view`, `refresh_display`, and GUI `view`,
`update`, `transaction`, `show_signal`, `save_settings`, `load_settings` raise
`RuntimeError` after closure. Parameter assignments remain possible, but owned
bindings no longer render or update controls. Construct a new viewer to resume.
Retained panes/layouts cannot mount a closed view again.

Closing inside a transaction discards pending flags, including exception exits.
Closing from a publication observer completes synchronously; the update owner
checks terminal state before resuming pane/control work. Imperative callback
wrappers weakly reference their handlers/owner, so an already queued owned event
is inert after close. Transactions and disposal remain synchronous, not thread-safe
or cancellation APIs for user-created tasks. Invoke them on the owning UI thread.
There are no background layout jobs, periodic callbacks or delayed refresh tasks
in the current viewer. A future scheduler must add owned task cancellation and
stale-result generation checks before introducing asynchronous work.

## Ownership and cleanup

| Resource | Disposal behavior |
| --- | --- |
| GUI imperative subscriptions | Remove exact ledger handles; clear handler references |
| GUI declared Param dependencies | Remove the instance's dependency handles captured immediately after initialization |
| Owned `pn.Param` controls | Unwatch their recorded binding handles and release model/widget references |
| Owned controls and file download | Disable controls; remove download callback; release GUI references |
| Displayed GUI layout | Empty the owned subtree before cleaning models; leave enclosing views/comm intact |
| Plotly panes and hidden prewarm pane | Clean models, data sources, comms and camera initializers; prewarm uses no figure links |
| Frontend camera adapter | Remove listeners, cancel animation frame, release snapshot, restore methods on explicit disposal/view removal |
| Linked returned figures | Restore only hooks still installed by this pane; preserve a caller's replacement hook |
| Renderer graph/position/color/signal state | Drop graph/position references, numerical arrays, builders, caches, trace registry and pending updates |
| Shared immutable palette cache | Preserve process-wide cache |
| Caller-owned graph, positions, signals, returned figures | Never mutate or destroy them; retained figures keep their own numerical data |
| External Param/Bokeh observers | Preserve registrations; remove only owned handlers/bindings |

Retained Bokeh plot models are emptied of numerical sources and camera bootstrap
targets, so caller-retained model references do not retain viewer buffers. Bokeh
slider cleanup preserves exact application callback objects, decorator chains and
registration order. Only adapter-created notebook dispatch functions are unwrapped,
using a weak identity index rather than arbitrary `__wrapped__` metadata. Holding an application callback that explicitly captures a viewer,
or a bound viewer method, is a caller-owned reference and can keep it alive.

Panel normally monkey-patches methods on linked Plotly figures. The camera pane
now records these exact assignments and restores them on figure replacement or
close. A caller-retained figure therefore cannot retain the pane through our
installed callbacks. Renderer `__panel__` now returns its owned cached pane
directly, avoiding an extra unowned `ParamMethod` binding; explicit renderer
`update`/`refresh_display` remains the publication contract.

## Failed subscription release and retry

A failed subscription release does not reopen the GUI. Close still attempts
independent GUI/pane ledger entries, declared dependencies and control bindings,
and reports the exact exception (or an exception group for multiple failures).
Only unfinished release actions and exact handles remain queued. After repairing
the provider, call the same GUI's public `close()` again to retry those actions.
Completed graph/model teardown is not repeated. Recursive close during an active
attempt joins that attempt. Caller subscriptions remain registered.

A provider may remove a watcher and then raise. Retry checks registration by
identity before unwatching, avoiding duplicate removal. Mounted slider services
retain failed release ownership after independently disposing initializer models;
parent retirement does not repeatedly attempt a terminal failure within the same
close. Failed watcher-install rollback also retains its handles and blocks a new
installation until release succeeds. Declared layout/reset, camera and size callbacks also
check terminal state, so an unfinished physical release cannot access a dropped
graph or reopen rendering. This contract covers ordinary Python release
exceptions; it does not promise recovery from arbitrary process cancellation or
all possible third-party model teardown failures. Until repair, the failed action
can retain its source/callback references; closed-owner guards keep it inert.

## Mount and session lifetime

Each GUI layout and renderer pane records its mounted roots and weak owner.
Final-root cleanup closes its owner. Removing one of several renderer roots
leaves the others open. A document session-destroy callback cleans the owned
component/root and closes its owner after its final mount. Explicit disposal
unregisters these document callbacks. Notebook output removal uses Panel's view
cleanup; explicit `close()` is the deterministic release point when an output or
browser disappears without kernel-side cleanup notification.

Cleanup removes a `pn.state._views` entry only when that entry belongs to the
owned component itself. A shared parent entry and comm survive. The size controls now use public Panel widgets. The complete GUI's existing
single-document mounting contract remains until multi-document parity is qualified.

The compatibility boundary uses Panel's model/comm cleanup, internal callback
handle lists, root registry, and Bokeh document/model APIs. Repeat mounted tests
and browser checks when upgrading Panel/Param/Bokeh/Plotly. Weak-reference tests
establish ownership release in these scenarios, not a process-wide memory bound
or browser heap/latency budget.

## Verification

The [lifecycle notebook](../notebooks/viewer_step6_lifecycle.ipynb) includes
restart-and-run-all API/buffer/model checks and live close/collection controls.
Browser verification closed the first GUI and standalone renderer twice, checked
collection with retained controls/figure/graph, then edited node size and camera
radius/save on the remaining GUI in the same parent. The removed controls/plots
were absent, the survivor remained responsive, and the browser console had no
errors. A camera drag and node edit also worked before disposal.

Regressions cover unmounted/mounted closure, use-after-close, nested transactions
and exceptions, publication reentrancy, independent viewers/shared parents,
retained controls/figures/roots, repeated mount-update-close collection, late
callbacks, model data source release, final mount cleanup and document session
teardown. JavaScript cases cover explicit 2D/3D disposal, frame cancellation and
independent views, alongside the existing camera preservation cases.


Final validation: **591 Python tests pass on Windows and Linux** (30 additional
cases), **18 camera JavaScript tests pass** (three additional disposal cases),
and all **eight notebooks execute** on both platforms. Source/wheel packaging
succeeds. The two core close regressions fail on the preceding commit because
that public API is absent. Source notebooks remain cleared.

Existing Panel widget/Python event-loop deprecation warnings remain. Windows
notebook execution also emitted the previously observed ZeroMQ shutdown
`Connection reset by peer [10054]` diagnostic; the checker exited successfully
and reported every notebook as OK. This is recorded rather than suppressed.
Local checks do not establish remote CI or full dependency-range compatibility.


## Interrupted disposal (R45)

Close enters its terminal state before notifying application observers, so
reentrant updates and repeated close cannot start another teardown. Independent
owned cleanup stages still run when an observer raises: panes and mounts are
disposed, renderer buffers are released and GUI references are cleared. A single
failure is re-raised unchanged after cleanup; multiple failures are reported in
an ExceptionGroup. Errors are visible rather than converted to successful close.
Application observers remain caller-owned. This policy concerns ordinary Python
exceptions; process interruption and interpreter termination are not recoverable
cleanup guarantees.

Native tab reliability also has a per-root cleanup signal so containing tab
adapters survive temporary GUI view removal. Close releases this ownership even
while the GUI is hidden; shared hosts retain other viewers' ownership. Active
header-gesture release/cancel/blur listeners and pending accessibility frames are
removed on retirement/disposal. See [the tab ownership report](viewer-webkit-tab-reliability.md)
for the model/callback boundary and caller-preservation regressions.


## Acquisition and publication rollback (R82-R83)

GUI rows and standalone renderer panes track exact pending resources before
observable construction work. Final accessibility refresh, camera bootstrap,
public root preprocessing and terminal-state checks precede successful publication.
A failed acquisition releases its own models, initializers and session callbacks,
preserves prior/nested successful roots and caller resources, and leaves an open
owner available for retry. Rollback is distinct from removing the final committed
view, which still closes its owner normally.

Calling close from a construction observer remains terminal. An in-flight
bootstrap may unwind after that call; its late resources are rolled back before
construction can return a live view. Partial bootstrap targets and numerical
sources are cleared even when an independent cleanup observer fails. Original
construction failures and independent rollback failures remain visible together.
See the [R82-R85 results](viewer-r82-r85-plan.md) for regression and native scope.


Public root rollback is attributed to the primary construction attempt, so a
successful indirect caller parent is not adopted by a failed outer invocation.
Same-root reuse during construction raises RuntimeError before a temporary model
can be shared. As with Panel's other failed dynamic appends, remove the rejected
item from the caller container before retrying; that removal does not release the
primary pending acquisition. Removing the primary item cancels its acquisition
and leaves an otherwise open viewer available for retry. Once committed, native
same-root parent sharing and final-parent disposal remain supported. See the
[R86-R88 results](viewer-r86-r88-plan.md) for coverage and compatibility details.


Successful primary-parent edits during acquisition use Panel's native rerender
handshake so newly added caller controls remain in the final native layout. A
stable pane wrapper is cached before observable linking/bootstrap. Later caller
method wrappers survive composed camera/viewport retirement; independent cleanup
failures remain observable after owned stages and native removal are attempted.
The [R89-R92 results](viewer-r89-r92-plan.md) record these contracts, the shared
incremental-camera delivery boundary and matched-stack native verification.


## Staged ownership, retry joins and terminal installation (R115–R119)

Slider services publish staged ownership before commit subscriptions and model
construction. A failure or reentrant close drains exact staged resources, including
late provider effects; rollback errors remain reachable through repeat public
close even after the GUI clears its fields. Other committed roots remain live.

Cleanup retries join original entry identities. A release attempted by a nested
pass is not executed again by its outer snapshot; unfinished releases wait for a
later explicit attempt. Successful stages are not recreated. A process interruption
still cannot guarantee recovery, but scoped construction cancellation runs rollback
and preserves its original error alongside independent cleanup failures.

Watcher installation checks terminal state after old-handle cleanup, during
subscription acquisition and before commit. A handle returned across reentrant
close is recorded before liveness validation so rollback can release it. Closed
owners cannot resume watcher installation or become installed again. Caller-owned
subscriptions remain outside the viewer's release ledger.

Whole-axis null/empty resets are intentional input; styling/resize projections
remain subordinate. Failed restoration of the last committed viewport snapshot
retains an exact sequence-qualified release; repeat termination repairs it only
when newer intent has not superseded it. See the [ordered plan](viewer-r115-r119-plan.md),
[results and limits](viewer-r115-r119-results.md) and
[companion notebook](../notebooks/viewer_r115_r119_remediation.ipynb).


### Callback delivery phases

A registration is preparing until its provider returns and owner/generation checks
commit it. Events delivered synchronously during that preparation are discarded.
Clear retires the complete owned snapshot before invoking release providers.
Acquisition rollback also retires before physical unwatch. A retired callback is
inert even while its owner remains open and the exact physical release is pending.
Provider repair alone does not reactivate it; a fresh successful registration does.


### Complete GUI cleanup inventory

GUI close retains its control-discovery, binding, pane/model, mount/accessibility
and renderer releases before terminal commitment. Discovery or a constant/readonly
widget disabled parameter may report an error while independent graph/model
retirement completes. Repair that provider or metadata and call the same public
close again. Only unfinished releases run. The plan may retain completed component
identities until the entire inventory completes, preventing object-id reuse during
repaired discovery; it does not repeat their physical releases.


### Accepted viewport and confirmed history

Latest accepted input and latest confirmed model write have independent sequence
orders. A newer failed/unpublished request cannot erase an earlier effective
confirmed write. Confirming that earlier frame updates history without promoting
it to latest accepted input. A later confirmed write wins over older frames.
Native retirement chooses the confirmed snapshot after checking active nested
frames; explicit retirement prevents a frame from being revived by a late effect.


### Failed viewport inspection policy

A failed acceptance or confirmation read does not confirm the input. The error is
reported. Retirement cancels that unconfirmed input and restores the latest
independently confirmed snapshot; merely repairing the getter does not replay or
retroactively confirm an abandoned publication. A fresh explicit input or another
root's successful observation may provide new confirmation. A later accepted input
keeps its own token/status even if an older acceptance getter reenters.

If restoration itself fails, its exact snapshot remains retryable until provider
repair or newer supersession. Repeated retirement retries only unfinished work.
For example, baseline [1,3] followed by unconfirmed [7,9] retires to [1,3]; independent
confirmation of [7,9] retains [7,9]; a newer confirmed [11,13] retains [11,13].
Transient publication frames/setting leases are released even when inspection
fails. There is no unbounded confirmation queue or implicit success after repair.


### Late retired writes and physical repair (R128)

A retired publisher cannot confirm input, but its in-flight setter can still take
effect after newer input was accepted. That physical effect retains a repair
obligation independently of the old retirement token. Repair uses the current
confirmed policy: published current input, or confirmed history beneath newer
unpublished input. It never accepts the retired range or confirms pending input.

Exact repair echoes are projections, not requests. Confirmed/retained repairs
reach surviving roots without a new acceptance token; unpublished input keeps
its native geometry and publication schedule. A setter/getter failure keeps the
repair obligation for explicit native termination retry and reports exact errors.
Finite synchronous successor input during repair retargets that obligation before
completion. Transient projection markers and publication frames are restored in
finally blocks. Arbitrarily nonterminating or malicious providers are outside the
supported contract. Normal Bokeh/Plotly providers need no fault instrumentation.


### Coherent owned inspection (R129)

An owned model update captures one detached viewport under the sequence that
preceded inspection. If the model getter or wire-container getters synchronously
accept successor input, the stale outer update is discarded before acceptance or
queue modification. The same captured payload is used for echo checks, acceptance
and enqueue. Native acceptance retains its separate confirmation policy. Supported
providers may perform finite synchronous reentry and report exact failures; the
adapter does not promise termination for endlessly reentrant or hostile getters.


### Nested physical disposal (R130)

Pane and renderer close APIs now latch logical terminal state separately from
physical completion. Their retained release journals are enrolled before effects;
repeated public close resolves current repaired methods and resumes only unfinished
actions. Ordinary errors and cancellation cannot skip independent hook, parameter,
model or buffer retirement. Reentrant close is inert while the current pass owns
those actions; it never resets the terminal flag to reopen the object.

Figure restoration removes each exact entry only after success or observation
that the installed hook is already gone. After-effect failures do not reinstall
or overwrite caller replacements. Per-root resource journals retain exact source,
plot model, wrapper and initializer references until each release completes,
even if Panel has removed its model cache. Mount disposal likewise retains exact
root actions independently of the live mount map. This lets a repaired parent
GUI close resume a linked standalone renderer pane without direct child cleanup
assistance. Buffered graph state and locked renderer parameter resets remain
independently retryable. These journals address local ownership contracts; they
are not evidence of an upstream Plotly/HoloViews defect or a global monkeypatch.


### Reference-model scope (R131)

Native owner retirement marks every in-flight frame, including frames already
superseded before close. Effective-write inspection runs before retirement and
its errors remain visible; marking occurs even when that inspection fails.
Completion of a retired frame owns its late physical repair independently of
which input currently owns accepted intent. The bounded references separately
model physical effects, logical confirmation, rendered roots and resource release
acknowledgement; their coverage boundaries are recorded in the R128–R131 results.


A backend child also exposes explicit internal cleanup acknowledgement. A parent
may skip replaying a child close only when that acknowledgement is true, never
because a terminal flag alone is set. If an observer raises after complete child
close, its first error still propagates; the next parent retry observes completion
without replaying the observer. If any owned hook, model, source, mount or parameter
release remains unfinished, the child is not acknowledged and public retry resumes
it. Frontend/device GPU byte qualification remains a separate release gate.


If a child is already closing when it calls its parent, its reentrant return is
deferred completion. The parent retains that exact stage until acknowledgement;
deferred work propagates through journal-owning cleanup groups without changing
the public close return value or inventing an error. Each pass attempts an exact
stage once. The pane owns its native source releases, and generic GUI cleanup uses
that resource protocol during reentry. Independent completed work stays released.


### Exact Document callback retirement (R132)

An unregister obligation retains its exact Document/callback pair until removal
succeeds or absence is observed. The live root entry is removed only after that
acknowledgement. Registration rollback and a registration that finishes after
reentrant disposal use the same retained release journal, even if no live root
entry remains. Repeated public close drains these obligations without removing
foreign callbacks. An after-effect error is still reported, but retry observes
absence instead of replaying the failing setter. Cleanup completion includes the
callback journal; an empty model registry alone is insufficient.


### Owned queue commit boundary (R133)

Owned axis requests recheck their intent after payload detachment and each native
promise/scheduling inspection. Queue coalescing and replacement use one captured
segment and provider snapshot. If finite inspection reentry accepts newer input,
the stale outer request does not touch that segment or its promise. A same-intent
segment change is recaptured before commitment. Existing native promise ordering,
axis ownership and scalar camera merging remain intact. Actual rendered ranges
must agree with accepted/confirmed model state after the queue settles.


### GUI provider repair (R134)

GUI after-model mount disposal and accessibility retirement resolve current owned
methods through the shared method journal. A temporary failing wrapper is not
retained as the permanent provider. Public retry after method replacement or
same-callable state repair drains remaining stages without editing journal
entries. The first error remains visible, independently completed work remains
released, and terminal GUI state never reopens.


### Extended bounded inventory (R135)

Release references inventory exact Document callback registration alongside Figure
hooks, source buffers and models. Provider histories distinguish physical
accessibility retirement from stage acknowledgement and cover current-method
replacement separately from same-callable repair. Four legal close/repair
programs remain bounded to two failed and two completed attempts.

Queue references explore eight legal hold/capture/inspection/release/settle
programs, with optional existing segments, successor input and a later healthy
request. Both scheduling reads and single/shared roots are covered. Intermediate
physical model, accepted/confirmed input and per-root rendered ranges are compared
independently; a drained axis counter alone is not success. Native witnesses
include both coalescing and new-segment boundaries. These finite grammars do not
claim exhaustive verification of arbitrary provider behavior or platform/device
resource release.


### Camera field receipt order (R136)

Accepted relayout commands receive a local receipt order before payload and
scheduler inspection. Scalar camera values are detached once for validation and
publication. A pending camera segment keeps the newest receipt per overlapping
field, while accepting older disjoint contributions. Metadata is bounded by the
11 supported scalar/revision keys and released on start/disposal. Ordinary
generic/render/axis barriers, per-source token rejection, one pending promise
and error visibility remain intact. Finite camera-command reentry through
payload/scheduler reads is supported; arbitrary hidden promise-graph mutation is
not an unlimited compatibility guarantee.


### One physical callback attempt per close pass (R137)

Public GUI/renderer/pane close and mount disposal join a synchronous cleanup pass.
Callback journals opt into one physical attempt per exact retained entry across
that pass; other journals keep their established per-journal behavior. Deferred
results propagate without deleting root/callback ownership. A failed removal
reports one original error, independent callbacks still run, and the next public
close resumes unfinished work. After-effect removal is observed without replaying
the setter. The pass uses a context-local, short-lived record, not a global viewer
registry: references are cleared on every exit, including cancellation. An async
context inherited during close sees an inactive empty record afterward and starts
a fresh pass. Public close return values and terminal state are unchanged.


### Camera and physical-attempt conformance inventory (R138)

Eight bounded camera programs cover optional prior segments, finite nested scalar
commands and ordinary generic barriers, followed by stale and fresh input. The
reference records accepted scalar values and full render traces independently
of queue metadata, across payload/promise/scheduling inspection and overlapping/
disjoint fields. It asserts one pending promise per coalescing segment and keeps
noncommuting barriers distinct. Consecutive same-source stale tokens are rejected;
this does not invent a global sequence comparison across unrelated sources.

Four callback programs compare physical callback presence, completion and exact
setter attempts at each public close boundary, including GUI-layout ownership.
A failed before-effect removal costs one attempt per enclosing pass; absence
costs none, and repaired remaining removal costs one. Error identity, independent
failures and delayed inherited-context scope reset remain separate acceptance
checks. These finite programs do not claim exhaustive private-provider behavior,
platform assistive technology or physical GPU allocation qualification.


### R152 late notebook registration

On the current Panel root-ledger protocol, late owned callbacks use public
pn.io.hold for their own live Document/Comm contexts. Registering them does not
release or rewrap existing caller callbacks. Before/after-effect acquisition
failures retire and remove only the prepared owned route; caller dispatcher
identity and notebook push behavior survive. Final-root cleanup removes the
local callable wrapper. The supported minimum retains its legacy adapter.


### R153 trusted dispatcher identity

Current-stack disconnect recognizes actual upstream dispatchers observed through
owned pane root ledgers, including a replacement supplied by another owned pane.
The cross-pane index uses weak values keyed by identity; it does not retain
models, callbacks or sessions. Caller decorators and copied attributes cannot
transfer ownership. Direct and guarded callbacks are physically removed after
same-document Comm changes and partial cleanup. This does not expand the
single-document GUI mounting contract or certify every raw-model display layout.


### R156 final local-dispatch restoration

Current-stack local dispatch identities have weak owner records. Final cleanup
can restore an inactive function revealed by another owned pane's upstream
wrapper; it never strips an active local context or a caller decorator. Late
registration and cross-pane cleanup are tested together in both orders. This
keeps the existing minimum legacy scope and single-document GUI limitation.


### Size adapter retirement

The raw Bokeh pane/dispatch compatibility classes described in the historical
R152–R156 sections above are deleted. Height/Width now use public Panel widgets
and the same guarded Param subscription ownership as other controls. Caller
Param watchers survive disconnect/close; no local Bokeh callback table, root
wrapper ledger or dispatcher index is used for these controls. See the
[retirement results](viewer-adapter-retirement-results.md) for verified scope.


### Native slider scheduler contract

The owned slider bridge uses native requestAnimationFrame/cancelAnimationFrame. Request acquisition must either return its cancellation handle or fail without queuing work. Cancellation is idempotent for a returned handle. The bridge owns a prepared ticket during acquisition and fences physical cancellation on that exact ticket during reentry; cancellation failure remains retryable. A scheduled callback consumes only its matching ticket, and a retired/old callback cannot reconcile or consume newer work.

The private native lifecycle completion check covers resources owned under that scheduler contract. A custom wrapper which queues a callback and then throws without returning its opaque handle is outside the contract: the late callback is logically inert, but physical cancellation/completion cannot be certified. An unknown handle must not be guessed. This internal native completion check is also distinct from Python close(), which requests disposal rather than providing a cross-language physical-disposal acknowledgement. See [R172–R173 qualification](viewer-r172-r173-results.md).


### Native lifecycle state maintenance

The per-view lifecycle record is the single source of retirement and terminal-release phase. Only the redundant local JavaScript aliases were removed; the initializer's disposed Param and public close APIs are unchanged. The in-flight observation-root set supplies its own count: the same root cannot be acquired twice concurrently, and each provider scope removes its root in finally. Close/reset disconnects only after every in-flight observation returns.

Keep busy as a depth count for nested reconciliation/acquisition, ready as setup commitment, per-ticket acquiring/cancelling guards, callback activation/retirement states, confirmed/pending observation roots and the reconciliation serial. These represent distinct obligations rather than duplicate flags. See the [maintenance plan](viewer-maintenance-plan.md) and [qualification](viewer-maintenance-results.md) for invariant coverage and the three promoted review probes.
