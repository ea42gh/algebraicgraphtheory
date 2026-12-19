# R105–R107 implementation plan

Baseline: 2384bac. Resolve the findings in [the independent review](viewer-r101-r104-review.md) in order, with one implementation commit/push per step. Preserve public APIs and the existing dependency floor.

| Step | Change and acceptance |
| --- | --- |
| R105 | Own native viewport publication, including throttle callbacks. Identify exact publication echoes, accept distinct synchronous observer intent, restore the setting flag on exceptions, cancel pending timers on termination and make released callbacks inert. Test continuous, mouseup and throttle, errors, recovery and replacement. |
| R106 | Join synchronous reentrant viewport disposal, while retaining incomplete cleanup for a later retry. Preserve independent cleanup stages, exact errors and later binding owners. Test 2D/3D restoration interposition and recovery. |
| R107 | Make viewport and persistent native-controller acquisition transactional. Publish rollback ownership before effects, track attempted resources, defer retirement until providers unwind, preserve original plus rollback errors and retain retry handles. Avoid capturing orphan wrappers on retry. |

For each step add failing shipped-source regressions, execute the companion plus lifecycle and signals notebooks on both pinned dependency stacks, verify affected controls and cleanup in Chromium and WebKit with strict frontend/backend recording, build and smoke-test the isolated wheel, document evidence, commit and push before implementing the next step. Finish with full Python suites, all shipped JS tests, notebook-source validation and endpoint source fingerprints. Generated evidence stays under ignored build/.

Use a shared explicit ownership protocol for native publication and adapter publication, with separate native-view and replaceable-adapter lifetimes. Native throttle semantics (leading call plus latest trailing call) remain; cancellation is local to the view. Keep errors observable, preserve native batching, and avoid global patches, swallowed errors, forced clicks and gesture sleeps.

Reassess the seven equally weighted criteria from the review. Fixes can improve correctness, recovery and maintainability; hosted CI quota, deployed OS/spoken AT/physical GPU and full p95/heap gates remain independent release limitations. Do not award stars based on test counts alone.


## Acquisition/disposal protocol

A replaceable viewport lifetime and the persistent native installation must both
publish a rollback handle before observable bindings or listeners are acquired.
Record an attempted acquisition before calling its provider, since the provider
may throw after performing the effect. Check for retirement after it returns.
While installing, retirement makes callbacks inert immediately and defers physical
rollback until the active provider has unwound. During cleanup, nested requests
join the current attempt. Successful identity-checked releases preserve later
owners; failed releases remain retryable. Delete the ownership handle only when
all releases have completed. Report the original installation failure together
with any rollback failure, keeping their identities.

Use the same small acquisition journal for native and viewport transactions rather
than adding independent success-only flags to each installer. A normal adapter
retirement restores viewport methods but keeps successful native guards for the
view's lifetime. Native installation rollback restores only that failed attempt;
terminal native removal keeps its guards inert until collection. An incomplete
native rollback must block adapter acquisition and guard stacking until retried.

Regression histories include before/after-effect setters, deferred retirement,
reentrant restoration, simultaneous acquisition/rollback faults, retry, replacement,
old saved callbacks, exact identities and surviving independent callers. Essential
native capabilities and full allowed-version qualification remain separate debt;
these changes do not claim to remove the existing private compatibility surface.

R105 complete: see [results](viewer-r105-r107-results.md).


R107 transaction checks will cover viewport update/remove/submit bindings and
native plot/resize/factory bindings; abort listener acquisition/removal uses a
real AbortController. Inject faults before and after effects, including retirement
from inside acquisition, and combine setup with rollback faults. Assert exact
original identity restoration, no stacked wrappers/listeners, blocked replacement
while rollback is incomplete, successful later retry, and inert saved delegates.
Native browser viewport installation will use the actual initializer's viewport-
only script so camera installation cannot intercept the injected remove fault.

R106 complete: see [results](viewer-r105-r107-results.md).

R107 complete: see [results and rating](viewer-r105-r107-results.md).

Completed commits: R105 d10bdff, R106 e264dcf, R107 92a96c4.
Hosted quota and remaining release gates are recorded with the final results.
