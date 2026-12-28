# R156–R159 implementation plan

Baseline: independent review d53e5db; executable predecessor 1f67dc0.
Implement in order on codex/viewer-r156-r159. Preserve APIs, dependency pins,
real gestures, camera target 4.2, strict cleanup and the single-document GUI limit.

1. **R156 — exact callback restoration.** Combine late acquisition with shared
   owned panes. Track only exact local dispatch identities and weak owners;
   unwrap inactive local layers after upstream cleanup without stripping caller
   decorators or another pane's active context. Add direct/guarded, same/different
   Comm, cleanup-order, explicit disconnect and collection regressions. Establish
   failures on the old current source; retain passing minimum controls. Verify
   size controls/reconnect/close in a cleared companion notebook and native
   Chromium/WebKit on both pinned stacks. Commit this verified block.
2. **R157 — diagnostic resource ownership.** Prepare observer releases before
   signal/slider registration, roll back partial/after-effect acquisition, attempt
   independent releases and retain unfinished releases for retry. Retire logical
   delivery immediately and preserve primary plus cleanup errors. Cover all
   signal/slider fault routes, caller preservation and repair, including browser
   observers on actual controls. Verify notebook evidence and native camera/style
   recovery on both stacks. Commit this verified block.
3. **R158 — bounded diagnostic errors.** Cap errors separately from events, expose
   dropped error counts, and keep failure visibility after recovery. Cover limit
   boundaries, repeated failure, disposal and packet/notebook interpretation.
   Verify real diagnostic packets and controls on both stacks. Commit this block.
4. **R159 — independent benchmark completeness.** Inventory expected per-trace
   source array paths independently of the extractor; validate complete keys,
   shape/dtype and exact source buffers on each path outside timing. Reject missing
   single/all columns, misrouting and copying; cover nested/repeated buffers.
   Execute matched quiet measurements, notebook and native interactions on both
   stacks. Commit this block.

For each step record negative-control sensitivity, exact versions and observed
Python/JS/notebook/native results in viewer-r156-r159-results.md. Use installed
imports and actual core-only kernels. Generated artifacts remain ignored.
After all steps run appropriate full Python/notebook, JS and package/wheel checks,
check the predecessor Actions outcome, then push canonical GitLab and synchronize
the native GitHub mirror. Separate completed local evidence from pending hosted
qualification. Save upstream candidates for later; no external issue/PR or license
choice. Reassess the seven-criterion rating, preserving end-to-end performance,
native desktop/AT/physical GPU release gates and the unexplained camera timeout.
