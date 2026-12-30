# CSS and nested-observation test maintenance plan

Follow the [review](viewer-witness-timing-review.md). Production, dependencies and packaging remain unchanged.

1. Extract the linked-projection assertions into an undecorated helper shared by the two browser tests. Scope held-CSS interception to the single page instance, preserving real readiness polling and the single trusted click. Keep core ordering coverage and add a coupling regression.
2. Make test-owned nested-observation cleanup attempt every resource independently and preserve the original failure. Add native fault-injection cases for disposer/disconnect failures and original-error precedence; verify observers and hosts are released even after failure.
3. Extend the existing cleared companion to inspect fresh cleanup evidence. Run affected root, notebook and Chromium/WebKit 2D/3D checks on both stacks. Document exact scope, sensitivity, Actions and rating; commit and publish after the predecessor workflow completes so branch concurrency does not cancel it.

At planning time follow-up Actions 52838769821 has passed both core jobs, JavaScript and two browser shards; six browser shards remain running. No completed job has failed.
