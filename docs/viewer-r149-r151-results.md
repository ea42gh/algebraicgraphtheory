# R149–R151 verification results

Implements the [ordered plan](viewer-r149-r151-plan.md). The upstream candidates
and [retirement register](viewer-upstream-retirement.md) are saved for later;
no external issue/PR is submitted. Validation is in progress. Source-qualified
completed checks, local selections and pending hosted handoffs remain separate.


## R149 — atomic rename is publication commitment

The contract now states that precommit failures invalidate the old success, while
a successful atomic rename commits the completed native traversal. A later
provider error propagates without rolling back that committed ledger. No retry,
exception swallowing or broad file deletion is introduced. This is clarification
of existing correct commit behavior, not a claim of a newly reproduced OS fault.

The native regression adds an effect-then-raise history and checks the exact owned
temporary payload and file identity, unrelated evidence, cleanup and subsequent
healthy recovery. Both pinned stacks pass **76 cases each** across both native
engines/dimensions: 152 positive frontend records close without errors, and both
owned server logs are clean and acknowledge connections=0. All **96 completed
ledgers**, **64 outline fault/restoration packets** and **32 publication/freshness
histories** pass inspection. Existing precommit failure checks remain.

The new history characterizes existing behavior rather than pretending it failed
on the old implementation. Two isolated contradictory policies establish
sensitivity: rollback after the rename and swallowing the provider error. Both
policies fail all four after-effect histories per stack: **16 intended failures**,
zero errors/skips, with clean frontend/backend teardown in each isolated run.
No injected failure is counted as a passing viewer regression.

Both core-only reader/entrypoint selections pass 63 cases. The full companion passes twice per stack in actual guarded core kernels:
portable default and explicit inspection of 48 fresh native ledgers each, then
idempotent close. All four executions and both 64-source inventories pass. Generated proof stays ignored
under build/quality/r149-* and build/executed/r149-*.
