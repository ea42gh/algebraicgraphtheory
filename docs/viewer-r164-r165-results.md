# R164–R165 remediation results

Work follows the [plan](viewer-r164-r165-plan.md) and [review](viewer-adapter-retirement-review.md). Only completed checks qualify a source revision.


## Completed predecessor Actions qualification

Run [52570360213](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52570360213)
completed successfully at exact runtime head 9240afd49f287c52533e5904062bb5dfe7d697f5:
all twelve jobs pass, including the final coverage gate. Both downloaded core
artifacts independently verify 2,690 tests, zero failures/errors/skips, 65 executed
notebooks with exact Git cell sources, all nonempty code cells executed, no error
outputs, core-only dependencies and source/isolated-wheel 2D/3D smoke checks.
All 35 Python/JS wheel assets and the 4,611-byte README equal exact Git bytes;
Python and direct runtime versions match each pinned dependency stack.

All eight browser artifacts independently verify 496 actual passed calls each:
3,968 executions, no failures/errors/skips, 3,968 closed/error-free frontend
receipts, clean retained backend logs and connections=0 shutdown acknowledgements.
Embedded and separate receipts agree on exact source and actual JUnit identities.
The independently recomputed disjoint/full four-lane coverage summary equals the
hosted summary: 992 cases per lane, split 496/496. This qualifies the predecessor's
committed inventory; R164/R165 need their new regressions and new-source checks.
