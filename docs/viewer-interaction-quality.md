# Viewer quality assessment and next priorities

Assessment date: 2026-12-16. Implementation: `d10cc69`, following the six ordered
[R33–R38 steps](viewer-interaction-plan.md) and the
[3.5/5 baseline review](viewer-boundary-review.md). This is an engineering judgment
using common software-quality attributes, not a certification or prescribed
scoring formula. Full verification evidence is recorded in the interaction plan.

## Assessment after remediation

**Overall: 4.0/5 stars**, conditional on the explicitly stated release limits.
The increase reflects demonstrated fixes and added lifecycle/cross-mode/numeric
histories, not merely completion of six commits. Uniform edge actions, model/view
camera sequencing, scoped feedback ownership, CSS/alpha/category presentation and
representable finite normalization/geometry now have reproducing regressions and
actual notebook/browser evidence. No dependency or public-API expansion was needed.

| Criterion | Before | Now | What keeps it below the next level |
| --- | ---: | ---: | --- |
| Functional correctness | 3.5 | 4.0 | A separate repeated native camera-slider commit edge case remains below. Arbitrary GPU coordinate support is not promised. |
| Reliability/lifecycle | 3.5 | 4.0 | Remount/model recreation and observer ownership are covered; repeat-value commit semantics and broader deployed-session/hardware histories still need evidence. |
| Maintainability | 3.5 | 3.5 | New helpers are cohesive, but duplicate load-time synchronization, inert bridge machinery and broad state-changing compatibility fallbacks remain. |
| Performance efficiency | 3.5 | 3.5 | No new matched measurement; prior p95 152.97 ms 2D / 246.55 ms 3D exceeds the 100 ms goal. |
| Verification | 4.0 | 4.5 | Reproducing regressions and complete local queues are strong; hosted jobs cannot start and real screen-reader/GPU coverage remains qualified. |
| Compatibility | 4.0 | 4.0 | Both pinned endpoints are checked locally; private adapter upgrades and target platform evidence still matter, and hosted CI is blocked. |
| Interaction/accessibility | 3.5 | 4.0 | Uniform/alpha/category controls, observer links and remounted SAVE histories work; repeat-value slider commits and manual assistive-technology checks remain. |

A local 4/5 assessment is not an unqualified production-release statement. The
following sequence offers the strongest improvement per bounded change. Do not
start another general rewrite or optimize helpers without identifying a measured
cost. Each implementation should retain the per-step regression, notebook,
browser and commit discipline used here.

## 1. Complete native camera-slider commit identity

This is the next correctness task. Browser verification exposed a separate
pre-existing event-protocol limit: issue a radius command to 2.2, RESTORE a camera
at 2.1, then commit 2.2 again. The native slider may retain `value_throttled=2.2`
while its displayed `value` was reset to 2.1, so that repeated release does not
emit another changed throttled event. It is not the camera sequence/replay defect:
the current remount tests use real opposite-direction commands and explicitly do
not certify this duplicate-value history.

Prepare a minimal supported Panel/Bokeh reproducer and determine whether an
upstream-supported control/commit interface can distinguish backend presentation
from each new user release. Prefer that interface; otherwise implement one local,
owned commit identity adapter. Avoid assigning read-only Bokeh properties through
private/deserialization bypasses, changing global throttling, accepting arbitrary
stale relayouts, or rendering every live drag update as a substitute for release.

Acceptance: same numerical target before/after SAVE/RESTORE, Python camera sync,
settings load and dynamic remount commits exactly once; keyboard and pointer
releases work on both supported stacks and both host throttling policies. Repeated
acks do not erase SAVED; old command revisions/replays remain rejected. This is
the clearest route to stronger correctness/interaction/reliability scores.

## 2. Finish one-way settings/control projection

Remove the duplicated manual widget synchronization in `_load_settings` after
shared decoding and staged render validation. Use the existing canonical
publication projector, keeping explicit handling for non-style settings and
migration intent. Remove inert private camera-bridge stubs/widgets if no supported
caller contract requires them. Preserve documented public compatibility aliases.

Then audit broad exception/retry paths: keep diagnostics best effort, but localize
state-changing camera transport fallbacks behind named capability boundaries with
clear failure/recovery behavior. Extract cohesive helpers when that reduces
ownership ambiguity; keep one GUI update/publication owner. Do not split the large
class into competing state machines or add another serializer/cache.

Acceptance: legacy/current dictionary/path/download/upload histories, partial
loads, custom palettes/families, mixed/alpha sources, external observers, failed
render recovery and close all retain exact state with bounded publications.
Source/AST inventory and both endpoint/browser suites remain green. This bounded
cleanup has greater maintainability value than formatting or new abstractions
alone, and can raise maintainability toward 4/5.

## 3. Restore hosted verification as an external release gate

All five required jobs must actually execute for the exact release candidate:
minimum/current compatibility and browser jobs plus JavaScript. Retain the
current required jobs, assertions and artifacts. An eligible runner or restored
quota requires project-owner infrastructure/billing action; this work did not
change either. Do not add skips, allowed failures or CI suppression to manufacture
a green status. Record artifacts against the checked commit, including isolated
package imports and notebook executions.

This can materially improve compatibility/release confidence. It does not repair
a functional defect or establish hardware latency by itself.

## 4. Measure target-browser latency, then optimize the dominant phase

Reproduce the existing exact-style 1,000-node/2,000-edge workload on the intended
classroom hardware/browser, with a visible foreground window and matched pins,
camera and signal settings. Keep timing separate from forced-GC memory passes
and concurrent correctness work. Preserve raw runs and report variability.

Profile 3D first because its recorded p95 has the largest gap to 100 ms. Attribute
cost among preparation, publication/serialization/transport, Plotly/WebGL update
and acknowledgement before choosing a change. Optimize the dominant phase with
an exact fallback, then compare under matched conditions. Verify raw signal/color
values, category history, trace identity, labels, camera and settings remain exact;
stride/dense approximations must stay explicit opt-ins.

Acceptance: report p95 against the 100 ms goal on named hardware and workload;
retain failures as well as improvements. Measure Python allocation/RSS, browser
heap and mounted-resource counters separately; claim native/GPU bytes only when
actually observed. No speed or memory improvement is claimed for R33–R38 merely
because functional benchmark-driver smoke tests pass. Successful matched results
can improve efficiency toward 4–4.5/5.

## 5. Validate deployed accessibility and lifecycle limits

Use a real screen reader on the target platform (including the intended Windows
ARM environment) and at least one additional supported browser engine. Exercise
keyboard order, focus after tab/remount/settings/error recovery, disabled alpha
pickers/uniform actions, SAVE/RESTORE and labels. Keep axe/DOM assertions, while
recognizing they do not certify spoken output.

Repeat mounted rebuild/remount/disposal histories on physical GPU hardware;
observe DOM/canvas ownership and available native/GPU allocation tools rather
than inferring VRAM reclamation from JavaScript heap. Record an explicit supported
numeric/display envelope and unresolved platform behavior. Licensing and release
remain author decisions.

## Rating milestones

- Toward **4.5/5**: close the repeat-value commit defect, remove redundant settings
  projection/fallback ownership, obtain actual hosted passes, and add target
  browser/accessibility/performance evidence against named acceptance criteria.
- Toward **5/5**: demonstrate sustained compatibility across releases, reliable
  deployed histories, measured performance/memory goals and a release process
  with explicit platform support and known limits. A finite checklist or a larger
  test count alone does not justify this rating.

The recommended immediate sequence is native commit identity, then settings
projection cleanup, while the independent hosted/hardware gates are arranged.
Performance work should follow profiling evidence rather than another speculative
rewrite. This document plans those future tasks; they were not implemented as
extra changes to the six requested fixes.
