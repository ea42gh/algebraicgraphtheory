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
