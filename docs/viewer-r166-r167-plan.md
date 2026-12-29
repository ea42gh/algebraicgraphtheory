# R166–R167 implementation plan

The [independent review](viewer-r164-r165-review.md) identifies two local ownership defects. Preserve public APIs, dependency floors, camera semantics, caller observers and retired adapters. Neither finding establishes an upstream Panel, Plotly or HoloViews bug.

## R166 — coherent size publications

1. Add sensitive regressions for both dimensions and fields: a public Plotly-pane observer assigns another size during publication; retained figure, pane, widgets and publication cache must eventually agree. Cover release/property ordering and publication failure recovery.
2. Queue reentrant public size requests through the existing GUI update owner. Publish the actual committed figure size snapshot. Guard owned widget projections by source, preserving foreign observers and one publication for one ordinary release.
3. Exercise the history in a cleared companion notebook and ordinary native browser interactions on minimum/current stacks, Chromium/WebKit, 2D/3D. Commit the verified step locally.

## R167 — native subscription ownership

1. Add shipped-script tests for start/change/end acquisition faults before/after effect, reentrant disposal, multiple independent releases, repair/retry, removal and replacement; caller handlers survive.
2. Prepare binding ownership before provider calls. Activate only complete acquisitions; retire before release. Attempt independent cleanup, retain unsuccessful release stages and retry them after provider repair. Roll back failed acquisition without hiding the initiating exception.
3. Verify with actual noUiSlider APIs in both browser engines/stacks and notebook evidence. Retain normal camera, size, close and remount coverage. Commit the verified step locally.

## Final qualification

Run full Python, shipped-JavaScript, notebook and package/import checks on both pinned stacks. Record exact scope, sensitivity controls, counts and limitations in [results](viewer-r166-r167-results.md). Push the verified batch to canonical GitLab, synchronize GitHub, and distinguish newly pending hosted checks from the fully green predecessor run 52589218496 at 1ba3eeb. Reassess the 4.6/5 review rating using correctness, lifecycle, maintainability, performance and compatibility evidence. No upstream submission is authorized; private boundary retirements and platform/performance gates remain open.

## Completion

R166 (b94f1be) and R167 (53d0a0f) are implemented in order as separate locally verified commits. The final ownership pass also covers reentrant removal/replacement during registration. All planned local gates are complete; the [results](viewer-r166-r167-results.md) distinguish full-suite evidence, final affected-source requalification, exact Git/container parity, browser receipts and remaining hosted/platform gates. Qualification/documentation edits after R167 do not change runtime or tests. Publish the verified batch once to canonical GitLab and synchronize the GitHub mirror; a new exact-head Actions result is still required.


Follow-up Actions run 52632079042 subsequently passed all twelve jobs at 379554d, with independent core and complete browser artifact audits. The [independent review](viewer-r166-r167-review.md) records remaining R168–R171; these findings supplement the completed step inventory and its covered histories.
