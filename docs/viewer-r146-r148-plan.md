# R146–R148 implementation plan

Baseline: d2fa3ef plus local independent review ea053fc. See the
[findings](viewer-focus-outlines-review.md). Implement in this order; keep the
existing native focus/axe/camera/cleanup contracts and the portable core notebook.

1. **R146 — current-invocation success artifacts.** Add a real healthy-then-failing
   same-identity browser regression for failures before traversal, at an early
   outline and at publication. Verify unrelated evidence survives, owned temporary
   files are removed, and a later healthy invocation recovers. Demonstrate failure
   on the baseline. Invalidate only the exact owned previous success ledger at
   entry; publish a completed report through a closed unique temporary file and
   atomic replacement. Extend notebook instructions and verify default/full
   companion execution against actual fresh native ledgers on both stacks.
2. **R147 — strict notebook ledger inspection.** Add core-only regression tests
   executing the exact committed inspection cell with an explicit input path.
   Cover healthy/2px/repeated observations, finite and non-finite invalid widths,
   malformed types, missing/empty identity, and incomplete coverage. Harden numeric,
   rendered-state, identity and coverage validation without browser imports or
   external provenance claims. Preserve the empty portable input default, stable
   cell IDs, public inventory and idempotent close. Run full Python suites and the
   companion in actual core kernels, including real browser-ledger inputs, on both
   dependency stacks; rerun affected native assertions on both engines.
3. **R148 — source-qualified status.** Replace inherited unconditional hosted
   completion wording with a durable distinction between exact-source results,
   predecessor evidence and pending runs. Link the active plan/results/review.
   Add a contributor-entrypoint regression, retain native README/AGENTS navigation
   coverage, and execute the notebook on both stacks. Record only completed
   qualification and explicit pending handoffs.

For each step record negative and positive results and clean frontend/backend
shutdown evidence in [results](viewer-r146-r148-results.md). Recheck the existing
hosted run as jobs finish, validate available source/wheel/notebook/browser
artifacts against d2fa3ef, and report any failure instead of hiding it. Preserve
raw axe output and do not weaken timeouts, skips or cleanup gates. No production
CSS/private override, dependency, packaging, workflow or license change is planned.

Commit each verified step locally in order, then push the verified block (including
the local review) on codex/viewer-r146-r148 to canonical GitLab, sync the native
GitHub mirror and verify ref parity. The separate branch lets the existing
codex/viewer-r141-r142 full run finish independently of the new hosted handoff.
Identify the new exact-source seven-job hosted handoff. Generated outputs, probe
scripts and executed notebooks remain ignored. Reassess the existing 4.7/5 rating
against concrete remaining performance, private-integration and native-platform
qualification limits rather than increasing it for test count alone.
