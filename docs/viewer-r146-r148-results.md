# R146–R148 verification results

Implements the [ordered plan](viewer-r146-r148-plan.md), following the
[independent review](viewer-focus-outlines-review.md). Validation is in progress;
this document will record each verified step, exact-source qualification and the
new hosted handoff separately. Runtime, dependency and workflow changes are not
part of this block. Raw evidence and executed notebooks remain ignored.

## R146 — current-invocation success artifacts

Verified step commit: 555fed5.

The shared native audit invalidates only its exact same-identity success path
before any tab/provider work. It writes completed JSON with non-finite values
forbidden into a unique same-directory temporary file, closes it, then atomically
replaces the success path. Finally removes only that owned temporary file on
publication failure. Real axe, requested-panel identity, per-field geometry,
reachability/cycle and JS handle disposal remain unchanged.

New native regressions cover healthy-then-failing same-identity histories before
traversal, at a real early 1px outline, and at atomic publication. They preserve
unrelated evidence and verify subsequent healthy recovery. Against the old audit,
all six Chromium cases fail for the intended missing invalidation/publication
behavior: four stale-success failures and two missing atomic-provider failures.
No skips/errors are counted as sensitivity.

Both final native selections pass **72 cases per stack**, covering both engines,
both dimensions, all six tabs, missing/1px faults, accepted 2px boundaries, R145
CSS readiness and the six new per-engine R146 histories. Their 144 frontend
records are closed/error-free; both owned server logs are clean and acknowledge
connections=0. All **88 completed focus ledgers**, **64 outline fault/restoration
packets** and **24 freshness/recovery packets** pass inspection. Each stack's
freshness packets cover all three failure phases in both dimensions/engines.
Completed per-case axe/identity records remain unmodified and valid; repeated
audits inside R146 produce additional real axe calls, not additional test cases.

The full companion runs twice per stack in the actual guarded core-only kernel:
portable default and explicit inspection of that stack's 44 actual native ledgers.
All four executions include public 2D/3D inventory and idempotent close. Stable IDs
and cleared committed outputs remain; no default path reads artifacts or downloads
anything. Both notebook source inventories pass. Exact execution copies and
receipts stay ignored under build/quality/r146-* and build/executed/r146-*.

Both full core suites pass **2,532 tests per stack**, with zero failures/errors/skips.
All four core/browser pip checks pass; existing deprecation/kernel warnings remain
visible and unfiltered. R147 and R148 are not implemented in this snapshot.

## R147 — notebook schema and finite-number checks

The optional reader now validates the actual completed-ledger structure before
accepting geometry: nonempty distinct header/panel identity, exact minimum,
positive integer count, ordered integer reached indices, nonempty observations,
valid nullable element identity, bounded integer indices, strict rendered booleans,
nonempty/nonhidden style, finite real numeric width and complete observed coverage.
Numeric booleans are excluded. Explicit finite conversion overflow is rejected;
ordinary parser/filesystem failures remain visible. Repeated focus observations
and nullable native DOM IDs remain legitimate. No framework import is added.

The 60 core regressions execute the exact committed cell using an explicit path
in an execution copy. On the old cell **37 fail and 23 pass**: seventeen malformed
histories were incorrectly accepted, while twenty lacked the structured assertion
checks now required. The seventeen include positive infinity encoded as valid JSON
1e309 and absent/empty/inconsistent identity. Other tests retain healthy native
shape, exact 2px boundaries, repeated focus and anonymous-field acceptance, plus
already-working thin/missing-style rejection. All sixty corrected cases pass in
the quick current-stack check; full dual-stack verification is recorded below
before committing this step.

Default notebook execution remains artifact-independent. Structural identity
checks do not establish actual DOM association or source/stack provenance; those
remain native producer and independently qualified archive/run responsibilities.
The delivery plan now uses codex/viewer-r146-r148 to preserve the preceding branch's
in-flight hosted run under the existing per-ref cancellation rule.


R147's final native selections pass **72 cases per stack**, with all 144 fresh
frontend records closed/error-free and both backend logs clean with connections=0.
All 88 completed ledgers, 64 fault/restoration packets and 24 freshness/recovery
packets pass the same native inspection as R146. The revised full companion also
passes portable-default and actual-native-ledger execution in each core-only
kernel: four further full executions, consuming that phase's 44 ledgers per stack,
then idempotent close. Both 64-source notebook inventories pass. Both full core suites pass **2,592 tests per stack**, with zero failures/errors/skips; generated evidence
and kernel copies remain under ignored build/quality/r147-* and build/executed/r147-*.
