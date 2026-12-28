# R152–R155 implementation plan

Baseline: 2238567 plus local independent review 749d483. Work in order on
codex/viewer-r152-r155 so the predecessor Actions run can finish independently.
Keep public viewer APIs, dependency snapshots, real native gestures, strict
frontend/backend cleanup and the existing 4.2 camera target. Commit each verified
step; push canonically, synchronize the native mirror and verify the new head/run.

1. **R152: incremental callback acquisition.** Stop releasing/rebuilding caller
   dispatchers during late owned registration. Use Panel's public hold API around
   only the newly owned callback; preserve precise local dispatcher identity and
   final-root cleanup. Keep the minimum legacy adapter unchanged. Add before/
   after-effect registration failures and cancellation checks with real mounted
   Document/Comm, exact caller dispatcher identity, notebook pushes, rollback and
   healthy recovery. Verify Height/Width, reconnect and close in a cleared
   companion notebook and both native browser engines on both pinned stacks.
2. **R153: exact cross-pane disconnect.** Index only actual upstream dispatchers
   supplied by owned pane root ledgers, using weak identity records. Resolve
   replacement wrappers across owned panes without importing a private upstream
   callback class or trusting copied caller metadata. Cover same-document same/
   different Comm, direct and guarded delivery, physical removal, partial cleanup,
   caller observers and collection. Preserve the documented cross-document GUI
   limitation. Repeat notebook/native size/cleanup checks on both stacks. Record
   the two-size-slider migration as a separate retirement option rather than
   broadening this corrective block into a widget/API rewrite.
3. **R154: camera failure evidence and deterministic ordering.** Capture bounded
   native/model/slider, backend accepted camera/epoch/last commit and existing
   command/relayout provider state when the unchanged rapid-key regression fails.
   Retain Playwright traces in the documented local invocation. Add regressions
   for diagnostics and held-provider/transport ordering supported by observed
   healthy commit histories; do not infer a root cause from a green repeat. Keep
   real radius-4 seeding, two rapid keys and radius 4.2 after a style edit. Verify
   both dimensions/engines/stacks and inspect the new evidence in the notebook.
4. **R155: reusable matched preparation benchmark.** Commit a portable installed-
   import harness with the historical recursive-copy reference confined to the
   benchmark, safe extraction, seeded graph/layout, warmups, alternating paired
   repetitions, separate tracemalloc samples and payload/buffer/source correctness
   checks. Add meaningful regression/CLI checks; run matched measurements quietly
   on both pinned endpoints. Execute it in the notebook and check the unchanged
   affected browser interactions on both stacks. Report only scoped preparation
   timing/allocation, not whole-viewer latency or GPU-memory improvement.

Each step records versions, actual test/notebook/browser results, failure
sensitivity and remaining limitations in [results](viewer-r152-r155-results.md).
Generated outputs/probe logs remain ignored; reusable benchmark code and cleared
notebooks are tracked. Save upstream candidates for later; no external PR/issue
is filed. Reassess the seven-criterion star rating after final checks, preserving
pending hosted, native OS/AT/GPU and end-to-end performance gates.
