# R141–R142 ordered remediation plan

Baseline source `fb577f7`; [independent review](viewer-r139-r140-review.md)
`10c2f55`. Preserve production APIs, dependency floors, the optional browser
extra, CI workflows and strict frontend/backend/zero-connection shutdown gates.
GitLab remains canonical and its native push mirror supplies GitHub.

Follow-up [50857235804](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50857235804)
is complete: JavaScript and all four 888-case browser jobs pass; both core
compatibility jobs fail seven R139 tests, with 2,522 other tests passing each.
Notebook/package phases in those failed jobs did not run. Browser-equipped
local success is not qualification of the default core installation.

1. **R141 — isolate shared assertions from optional UI imports.** Move the
   native-camera comparator into a lightweight shared pytest fixture. Core and
   UI consumers use that fixture without executing the UI module. Add a
   subprocess regression that disables plugin autoload and rejects imports of
   browser-only packages, then runs all seven sensitivity cases. Capture its
   baseline failure before the correction. Run full core suites in separate
   fresh `.[dev,notebooks]` environments on both pinned stacks, explicitly
   verify browser packages are absent, and retain installed-version evidence.
   Execute a cleared companion plus lifecycle/signal notebooks with each core
   environment's actual kernel. Verify affected native camera and documentation
   controls in the separate browser-equipped environments. Commit/push first.
2. **R142 — make terminal projection/up input observable.** Strengthen the three
   representative native receipt histories with a non-default terminal
   projection and up vector, fixed eye/center coordinates, and an independent
   geometric reference for the normalized up vector. Retain older disjoint
   input, newest overlap/revision, the independent caller round trip and full
   snapshot comparison. Add six bounded provider-loss regressions covering
   projection/up removal across the three inspection boundaries; each must
   detect its intended loss while healthy controls pass. Keep provider mutation
   isolated to a test page and restore it before caller/cleanup work. Update the
   notebook's geometric checks, verify both stacks/engines, then commit/push.

For each step record exact results before committing. Final acceptance runs
full core Python in the clean environments, shipped JavaScript, notebook source
checks and affected notebook executions, representative native camera/cleanup
controls, and fresh package smoke on both stacks. Core and browser qualification
remain separate. Generated logs/packages/executed notebooks stay ignored.
Assess the same seven criteria against 4.4/5; target recovery toward 4.6/5 while
retaining performance, private-hook, platform, spoken-AT, GPU and license gates.
Final-source hosted acceptance remains a separate exact-SHA follow-up.


## Validation follow-up

The hosted R141 checkpoint confirms both core compatibility jobs now pass.
Minimum-stack WebKit exposes a separate retirement-result readiness race:
`not ready` also accepts temporary empty HTML, then JSON parsing fails. R142's
qualification repairs the shared reader for R132/R134/R137, waits for a complete
case-specific packet, and adds six ready/empty/complete publication controls
across callback/provider cases. All existing physical cleanup predicates and
timeout/error/shutdown gates remain. The final native selection includes these
related retirement paths on both stacks/engines. Results distinguish this
validation repair from the non-default camera-field work.


## Completion

R141 was implemented, verified on both clean core stacks and both native engines,
then committed/pushed as `5f5637e`. Its hosted core compatibility jobs pass. R142
then adds observable non-default geometry, detected field-loss controls and the
related publication-race repair. Final local acceptance passes full clean-core
Python, source checks, affected core-kernel notebooks, native controls, package
smoke and integrity checks on both stacks. [Results](viewer-r141-r142-results.md)
record exact counts, predecessor CI outcomes, resumed environment rebuild and
4.6/5 assessment. Final-source hosted acceptance is now complete: all seven jobs
in run 50910130619 pass for c255a64, including both full 900-case browser engines
on each dependency stack. Independent artifact audits and the updated rating
are recorded in the results. No further source correction was needed.


The subsequent documentation-source run 50920023049 also passes all seven jobs
at exact b12ebb0. Its remaining conclusions and dual-stack artifact audits were
checked on 2026-12-26; the [results](viewer-r141-r142-results.md) record counts,
cleanup/integrity evidence and the unchanged 4.6/5 reassessment. No additional
implementation correction was necessary before delivering local review e3c14f5.
