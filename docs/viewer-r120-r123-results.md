# R120â€“R123 results

See the [ordered plan](viewer-r120-r123-plan.md). The follow-up hosted run is
[50641085323](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50641085323)
at d62294e. Its completed outcome will be recorded before the first push; pushes
are held while it runs to preserve acceptance evidence.

## R120 â€” prepared registration ownership

The ledger now prepares a unique weak guarded callback and its exact release
before calling native Param, Button or Bokeh registration. A throwing provider
may leave a callback without returning a handle: rollback finds only that prepared
identity, including traceable notebook dispatch wrappers. Reentrant caller
registrations are preserved. A failed release remains owned; acquisition and
cleanup error objects remain visible. Reentrant terminal acquisition is reclaimed
before rollback. No broad before/after watcher difference or error suppression is
used. Callback keepers belong to the ledger, not the native weak guards.

Fifteen new Python cases cover native before/after effects, ordinary exceptions
and cancellation, public slider orphan cleanup, caller preservation, foreign
reentry and failed exact rollback. Before the fix, eight failed and seven controls
passed. The companion notebook checks failed open-owner installation is inert,
then a repaired registration updates the renderer and closes twice in 2D/3D.
Browser recovery checks exercise native node controls, 3D camera radius, remount,
terminal reconnect and independent caller survival under strict error/shutdown
guards. Both stacks pass all 2,001 library tests (including the 15 new cases),
all three notebook executions, 58 Chromium cases and 58 WebKit cases. The latter
include 24 new native registration histories and the existing staged-mount and
terminal-reconnect controls. No unexpected frontend/backend shutdown errors were
reported. The initial checkpoint is committed locally while the follow-up CI
finishes; its push is held to avoid cancelling that run.

Generated notebook outputs, logs, JUnit, screenshots and traces stay ignored in
build/executed and build/quality. Notebook sources are cleared. Dependency floors,
CI gates and frontend/backend failure filters are unchanged.
