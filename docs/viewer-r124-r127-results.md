# R124–R127 results

See the [ordered plan](viewer-r124-r127-plan.md). Follow-up
[50658901068](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50658901068)
at bf69aed completed all seven jobs successfully before implementation pushes:
2,146 Python tests, 58 source checks, 57 notebook executions and fresh package
smoke per stack; 705 cases in each browser job; 529 Node 22 cases.

## R124 — callback phases

Every prepared registration owns a preparing/active/retired phase. Acquisition-time
delivery is ignored. Delivery starts only when that registration's provider returns
and its owner/generation checks pass. Clear retires the entire snapshot before
calling the first release provider; exact physical release may remain pending
without logical delivery. Failed rollback retains its exact handle and callback
keeper, preserving callers and weak-owner behavior.

Seventeen new cases cover Param/click/Bokeh delivery during acquisition, pending
rollback before/after release effects, ordinary/cancellation errors, repaired
providers before retry, clear-time sibling delivery and successful fresh install.
The baseline had 15 failing checks and two passing controls. Both stacks pass all
131 cleanup tests, all three companion/lifecycle/signal notebooks, and 32 targeted
Chromium plus 32 WebKit cases. Browser checks exercise repaired node color/size,
3D camera radius and independent caller controls under strict shutdown guards.
