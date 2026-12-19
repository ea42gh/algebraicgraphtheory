# Why the viewer has private Panel compatibility code

A graph viewer does not inherently need private Panel overrides. This viewer
reuses Panel's Plotly pane for binary array transport, server/notebook integration,
model sharing and ordinary widgets. Its public API exposes figure and interaction
values, but not every native scheduling, completion and disposal boundary required
by this viewer's stricter contracts.

There are two distinct kinds of private use:

- Subclass extension/routing hooks stage stable models, acquire/release parents,
  project owned data, and dispose subscriptions. Their names are private even
  where subclassing necessarily uses them; they still need version qualification.
- Native instance compatibility adapters wrap specific live browser methods.
  These are more fragile than public APIs and must be scoped, independently
  tested, documented and removable. They are not a justification for global
  prototype patches or copying dependency source into the library.

| Boundary | Why it exists | Removal or alternative |
| --- | --- | --- |
| Model acquisition/linking/cleanup | Preserve stable public wrappers, exact root/parent leases and rollback across reentrancy. | Adopt an upstream/public acquisition and lifecycle contract that passes the same ownership histories. |
| Trace/layout serialization | Panel extracts mutable trace containers; detach containers while preserving numeric buffers and the committed figure. | Remove when upstream serialization preserves the figure under source/wheel and notebook regressions. |
| Source equality | NaN-separated geometry otherwise republishes unchanged numeric buffers. | Use native equal-NaN comparison once it matches correctness/performance tests. |
| Viewport/camera update ordering | Coordinate shared views, camera intent and native render promises; public figure assignment alone does not define that ordering. | Prefer upstream ordering/shared-camera APIs; otherwise a fully owned frontend renderer must supply transport and lifecycle itself. |
| Native terminal work (R97) | Panel's plot/resize/completion callbacks do not consistently check Bokeh view removal. Adapter retirement and native destruction are different lifetimes. | Use Bokeh's public abort/destroyed state now. Delete this guard layer once the upstream renderer obeys it at every dispatch/completion boundary. |
| Camera interaction capture | Retain the final displayed camera across style refresh, including inertia and explicit camera revisions. | Replace native scene reads/layout hooks when public settled-camera events provide the same behavior. |
| Owned accessibility/focus/header adapters | Preserve tested labels, keyboard focus and tab identity across framework rerenders. | Remove each adapter after native semantics/focus/remount tests pass on both endpoints. |

R97 installs one native-work layer per Bokeh view. It guards plot, resize_layout,
_updateViewportProperty, _install_callbacks and _apply_pending_updates. The last
three are completion paths: stopping new plot dispatch alone cannot stop an
already-running initial render from publishing or installing callbacks after
removal. The guards preserve live result values/errors, use Bokeh abort_signal
and is_destroyed for native lifetime, and retain terminal behavior even after a
camera/viewport adapter is replaced. They do not wrap native scheduling, replace
caller remove methods, or change global prototypes. Later custom native-method
owners remain responsible for their own contract if they bypass the retained
guarded delegate.

A fully owned Plotly frontend component could avoid these Panel internals. It
would also need maintained packaging, binary transport, model sharing, notebook
communications, resize handling, accessibility and error/lifecycle behavior. That
is a design option, not automatically a smaller or safer change. Upstreaming
minimal reproducers and adopting verified dependency fixes is usually the best
way to shrink this boundary. No upstream messages are sent without authorization.

Our queue, ownership, retry and reporting bugs remain our responsibility. Calling
something a compatibility shim does not make its design correct. The R97-R100
plan therefore tests complete lifetimes and failure propagation, and keeps
external release gates separate from local passing tests.


## Error reporting at the native boundary (R98)

Bokeh's native remove callback returns void and is called inside its child-removal
loop. Owned removal wrappers now aggregate nested camera/viewport/native stage
errors and report the same Error (or one AggregateError) in a microtask after
returning. This lets independent child removal/building continue. Framework
initializer-disposed events use the same reporting boundary. Nothing calls
preventDefault, filters global errors or converts a failed provider operation into
success. Strict browser error recording observes the reported failure.

Explicit adapter disposer functions retain synchronous throws and retry semantics.
Standalone legacy CustomJS without an owning pane keeps its synchronous fallback.
A genuinely failing native provider may still need an explicit native removal
retry; the boundary guarantees an attempt and observable error, not repair of
arbitrary dependency failure. The production-parent negative tests contain no
remove recovery wrapper. Separate caller-ownership tests exercise explicit
private disposers and are not evidence for production-parent propagation.


## Adapter ownership corrections (R99-R100)

These steps add no private native method overrides. Camera retirement separates
immediate inertness from retryable completion; viewport retirement separately
owns the native setting flag through final model publication. Both preserve exact
later owners. These are fixes to our adapter protocols, not evidence of new
upstream Plotly/HoloViews defects. The native guard layer deliberately survives
adapter disposal until its Bokeh view is collected; restoring it during live
replacement would revive terminal scheduled work.


## Active native drain cancellation (R101)

A guarded native drain retains a lease on the exact pending array that Panel
synchronously detaches, then cancels its remaining entries on terminal intent or
Bokeh abort. Panel's own async loop consults that array's length between awaited
operations. Live order and restyle batching remain native; there is no copied
queue implementation or global Plotly interception. The abort listener belongs
to the native view and survives adapter retirement. One returned finally
continuation releases a completed lease and preserves result/error semantics,
including an ignored rejection. The drain promise's identity changes; other
native guard results remain exact. No active Plotly operation is force-cancelled.

This is an additional private array-lifetime assumption, qualified by real active
drains on both endpoints, not a public Panel API. Prefer an upstream abort-aware
native drain and remove these leases when the same cancellation/order/error tests
pass without them. Do not infer complete cancellation from method-entry guards.


## Exact viewport intent and all owned producers (R102)

Only the detached value being synchronously published by the viewport adapter is
an owned echo. Distinct observer requests remain external intent even in the same
generation. A model's mutable publication value cannot serve as that snapshot.
The hidden GUI-owned prewarm renderer now uses the same owned pane and close path;
leaving one plain Plotly producer outside the boundary allowed post-purge resize.
No separate prewarm native patch was introduced. Headless construction regressions
cover both main and auxiliary producers with exact target identity.


## Transactional camera acquisition (R103)

Each camera lifetime publishes cleanup ownership first, records attempted binding/
listener acquisitions before provider calls, and rolls back failures. A provider
can throw after its effect, so attempted stages must be releasable. Retirement
requested during acquisition becomes inert immediately and defers physical cleanup
until that provider call unwinds. Setup and rollback errors remain observable;
incomplete rollback retains the exact retry handle. This changes viewer-owned
protocols, not Panel/Plotly source. Native private methods and scene reads are
unchanged and still require endpoint qualification.


## Camera cleanup attempt ownership (R104)

A disposer owns its in-progress attempt through a try/finally scope. Reentrant
calls join/defer to that attempt, rather than recursively running its current
provider stage. The scope is released even after failure so a later call can
retry unfinished stages. Successful identity-checked stages do not overwrite a
later owner. Errors are reported by the outer attempt after independent stages
run; the native framework reporting boundary remains unchanged.

| Phase | installing | retired | disposing | cleanupComplete | Meaning |
| --- | --- | --- | --- | --- | --- |
| Acquiring | true | false | false | false | Disposer is published before provider acquisition. |
| Retirement requested during acquisition | true | true | false | false | Callbacks are inert; physical cleanup waits for the provider to unwind. |
| Active | false | false | false | false | Installed bindings and listeners own interaction state. |
| Cleanup running | false | true | true | false | Nested requests defer to the outer attempt. |
| Cleanup incomplete | false | true | false | false | Remaining owned stages can retry; a completed effect need not be repeated. |
| Complete | false | true | false | true | Saved retired handles are no-ops and preserve later owners. |

These are viewer-owned protocols, not new Panel or Plotly method overrides.
Installation cancellation and disposal reentrancy are separate phases. Returning
from a nested request does not claim that a provider still on the stack has
already completed. The outer attempt supplies completion/error observability.


## Native viewport publication ownership (R105)

The view owns its native viewport publisher and leading/latest-trailing throttle.
The factory is recreated at Panel's existing render/policy boundary; reconfiguration,
abort and terminal removal cancel the timer. A generation check also makes an
already released callback inert. A detached publication snapshot distinguishes
self-observation from newer synchronous observer intent across adapter replacement.
A finally scope restores the prior setting flag while preserving the exact error.
This replaces Panel's private `_updateSetViewportFunction`/generated `_setViewport`
contract, which lacks exception-safe flag restoration and throttle cancellation.
It is local to the view, not a Plotly/HoloViews bug fix or global dependency patch.
Native throttle remains leading plus the latest trailing call. Qualify both pinned
endpoints before changing/removing this private boundary.


## Viewport cleanup attempt ownership (R106)

The viewport disposer now shares the camera protocol's in-progress attempt rule:
reentrant calls return to the active cleanup stage, and finally releases the
attempt even on error. Retirement makes queued work inert immediately. Independent
identity-checked stages still execute, incomplete cleanup remains retryable, and
saved retired handles preserve successor ownership. This fixes viewer-owned
lifecycle logic; no additional Panel/Plotly override is introduced.


## Shared viewport/native acquisition journal (R107)

Viewport adapters and native controller installation share attempted-resource,
installation, retirement, disposal-attempt and completion rules. Rollback handles
are published first. Providers may throw before or after effects; cancellation
inside a provider defers physical cleanup until it returns. Completed releases are
not repeated, failed stages retain retry ownership, and later bindings are preserved
by identity checks. Setup plus rollback failures remain observable together.

Successful native guards remain for the native view lifetime; their rollback handle
only retires an unfinished installation. Normal adapter retirement restores only
adapter bindings. Incomplete native rollback blocks new guard/adapter acquisition.
Initializer requests require an active viewport lifetime and the exact submit
function it owns, including during reentrant setup and failed rollback. Camera
acquisition retains its separately tested earlier implementation of the same phase
protocol; this change does not claim all frontend lifecycle code is unified.

R106/R107 fix viewer-owned installation/disposal logic. R105 replaces the private
Panel viewport publisher contract; removal requires upstream exception-safe,
abort-aware publication/throttle behavior plus the viewer's exact echo/intent tests.
No HoloViews code, dependency source fork, global prototype/error patch, forced click
or gesture sleep is added. Existing private native queue, camera scene and Python
model hooks remain version-qualified compatibility debt.


## Native/owned viewport capture order (R108)

Flag leases own suppression state; they do not establish intent order. The native
view now assigns capture-time sequences to native observations and accepted model
requests, invalidating older delayed publications and unstarted jobs. New native
input during older owned work is reconciled behind the existing render barrier,
including across adapter replacement. Exact echoes do not advance intent. One
pending native timer remains bounded and older callbacks become logically inert;
terminal/configuration retirement still owns physical cancellation. This is a
viewer coordination correction, with no additional native method override.


Render-completion projections are not new input. A synchronous exact projection
marker on the shared model prevents either root from treating that projection as
accepted intent, while retaining normal model/commit observers. Owned public
Plotly relayout/relayouting subscriptions distinguish real input during rendering;
they are registered before native callbacks and retired with the native lifetime.
Acquisition and rollback use the shared journal, including attempted registrations.


## Active publisher configuration (R109)

The persistent native owner gives each replaceable publisher a child acquisition
journal. Prepare/commit/retire applies to subsequent policy and render calls as
well as first installation. The previous publisher remains active through failed
preparation. Incomplete rollback remains owned and exposes explicit retry; native
ready and publisherReady describe different scopes. Successful replacements retain
no chain of rollback setters. Retirement makes callbacks inert before cancelling
exact timer handles and carries still-current pending input to the new publisher.
Provider-fault regressions describe the supported recovery contract, not the
frequency of exceptions from ordinary writable Panel view properties.


## Independent native cancellation (R110)

Terminal cancellation attempts timers, input subscriptions, each detached active
array and the current queue independently. Termination also preserves rollback
and rendered-flag failures without skipping other releases. Timer cancellation
retires callbacks logically before physical clear and retains failed exact handles
for retry. Aggregation preserves all original error objects; errors remain visible
through normal native removal/abort reporting. The private Panel detached-array
contract remains unchanged and must still be checked against each supported stack.


The final R108 audit also treats accepted native input waiting for publication as
pending intent. A different root's old render/resize projection cannot supersede
it merely because the owned-axis count is zero. Real input still advances capture
order. This follow-up was established with failing unit and native WebKit controls
before the final R110 acceptance, and is recorded explicitly in the results.


## Shared intent owner retirement (R111)

Accepted state now distinguishes owned, native and retained origins. An opaque
native-owner token and axis-sized committed snapshot let terminal cleanup cancel
only the retiring root's still-current unpublished input. A temporary model
projection is restored to that retained snapshot; other roots' newer/published
input is preserved. Shared state holds no native view reference. Logical intent
retirement and physical timer/input/queue release are independent attempts.


## Native render settlement (R112)

The existing plot guard captures accepted intent at dispatch and releases its
record on either outcome. An older successful native render reconciles newer
published native/retained axes after settling; it does not await its dependent
repair. The plot and pending-drain wrappers return completion continuations, so
their Promise identities differ from the original; values and exact rejections
remain unchanged. Other live guard return values are forwarded directly. Actual
input frames retain precedence during rendering, and fresh layout axes with no
intervening input remain authoritative. Rejected render effects require a later
valid render/input; the guard does not turn that failure into successful repair.


R113 normalizes only axis-input provenance: flat range, indexed endpoints and
nested range/autorange objects share the same native-input classification.
Effective coordinates still come from Plotly. Size and non-range axis style
updates are projections, including while older owned work is settling.
