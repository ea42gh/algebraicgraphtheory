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

## R125 — complete resumable GUI close

Before terminal commitment or provider effects, close retains a complete plan for
subscriptions/dependencies, control discovery/bindings, layout detachment, pane
closure, model cleanup, mount/accessibility release and renderer closure. Failed
control discovery or disabling cannot prevent independent graph/model retirement.
Discovery snapshots and exact component identities remain owned until completion;
successful releases are not repeated. Retried owner closure resolves the owner's
current method, so a repaired provider replaces the failed implementation.

Fourteen new cases cover mounted/unmounted discovery before/after effects,
ordinary/cancellation errors, constant/readonly disabled metadata and a failed
later pane close. The baseline failed 13 and passed one control. Both stacks pass
998 cleanup/GUI tests. Final control-plan identity bookkeeping was rechecked with
all 145 cleanup tests, three notebooks and 12 native browser cases per engine on
each stack; the broader 40-case matrix per engine also passes. All contexts and
owned servers pass strict frontend/backend shutdown checks. Repeated public close
drains the retained plan after provider/metadata repair; caller widgets survive.
