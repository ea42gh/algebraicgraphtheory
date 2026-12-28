# R149–R151 implementation plan

Baseline: 7afa358 plus independent review 6c8f296. Preserve the supported minimum
endpoint, public viewer APIs, real keyboard/axe/camera evidence and strict cleanup.
Implement in this order on codex/viewer-r149-r151; commit verified steps locally,
then push canonically and verify native GitHub mirror parity and new-run identity.
The preceding branch's hosted run must remain independent.

1. **R149 — explicit publication commitment.** Treat successful atomic rename as
   the publication commit point. Precommit failures leave no success; a provider
   error after its rename effect propagates and preserves the completed ledger.
   Extend the real native regression with after-effect failure, owned payload/file
   identity, unrelated evidence and later recovery. Keep existing before-traversal,
   outline and precommit publication controls. Characterize existing correct
   filesystem behavior honestly: this is contract clarification, not a new OS bug
   or a reason for retries. Use contradictory rollback/swallowing-policy controls
   to establish regression sensitivity. Update notebook/contributor wording and
   verify both pinned stacks/engines and actual core notebook kernels.
2. **R150 — retire the redundant data-container copy.** Remove only the local
   recursive trace-copy helper/assignment now supplied by supported Panel. Retain
   independent layout copying, NaN-aware equality, array ownership and buffer
   identity. Replace private-representation assertions with behavioral nested
   extraction/linked-pane regressions, including object-list nesting. Demonstrate
   sensitivity to destructive extraction and verify 2D/3D style, signal and camera
   interactions on both stacks. Run full Python/JavaScript checks and notebook
   kernels; measure matched serialization preparation before/after without treating
   a machine timing observation as a portable threshold. Date the historical
   compatibility rationale. Verification exposed a pre-existing public camera-Param
   projection gap: repair it through the existing owned-control projector, with
   scalar-field/caller-error regressions and explicit native/visible command seed
   checks. Preserve the two rapid keyboard steps and require their actual target.
3. **R151 — qualify a fresh current endpoint.** Resolve a clean root installation
   with Panel 1.12 and compatible current dependencies in separate core/browser
   venvs; do not mutate either existing stack. Verify registry versions and pinned
   Python image identity. Capture the full core freeze and browser constraint
   separation, update the current snapshot/compatibility records, and retain the
   minimum snapshot. Add an endpoint regression; run both full core suites,
   notebook source/execution checks, package/source/isolated-wheel smoke, shipped
   JavaScript and affected native controls/cleanup on the new current and minimum.
   Panel 1.12 qualification exposed removal of the legacy notebook callback
   factories. Delegate current cleanup to its new root-owned ledger, retaining
   exact caller identity and late-registration behavior; keep the minimum legacy
   path isolated and test real mounts rather than removed private factories.
   Fix actual regressions within the narrowest supported boundary; do not hide
   them with skips, log filters or timeout increases. Record pending full hosted
   browser qualification separately from local selections. The preceding run
   actually exhausted both WebKit 60-minute jobs: add deterministic two-way
   per-engine shards and an exact-source completeness gate to canonical/mirrored
   CI, preserving every case, failure/cleanup gate and the existing timeout.

Save the Panel PR possibilities and all active compatibility retirement paths in
[the deferred upstream/retirement register](viewer-upstream-retirement.md). No
issue or PR is published in this block. Only R150's proven retirement is executed;
other removals require their listed upstream/public-API and behavior-parity gates.

Each step records actual results in [verification](viewer-r149-r151-results.md),
including source/versions, regressions, default and actual-native-ledger notebook
runs, real frontend/backend cleanup and limitations. Keep generated evidence,
probe scripts and executed outputs ignored; preserve stable cell IDs and cleared
committed notebooks. No license decision or broad framework rewrite is included.
Reassess the existing 4.7/5 rubric against reduced private surface and verified
qualification, without inferring native OS/AT/GPU certification.
