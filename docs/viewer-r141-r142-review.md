# Independent review of R141–R142

Reviewed exact source `c255a6440432d6144c301ef7ab7ed4f63ae170e3`, against
baseline `fb577f7`, independent review `10c2f55` and the
[ordered plan](viewer-r141-r142-plan.md). Review date: 2026-12-21.
Production code and shipped tests were not changed during this review.

**Assessment: 4.6/5. No new actionable code defect was reproduced.** R141 fixes
the required core/UI dependency boundary; R142 makes projection/up application
observable and repairs the related retirement-publication test race. The prior
4.4/5 findings are addressed. The remaining work is the release qualification
listed below, including completion of this exact source's hosted matrix.
This conclusion is bounded by the finite contracts and platforms actually tested.

## Findings and remaining issues

There is no newly reproduced correctness, dependency-isolation, ownership or
cleanup regression requiring another numbered remediation item. The code review
supports the current 4.6/5 assessment rather than automatically increasing it
for additional test counts.

The remaining material issues are existing qualification/maintenance gates:

- The final-source Actions matrix is still running. JavaScript and both
  compatibility jobs pass; the four complete browser jobs must finish before
  this source has full hosted acceptance. Targeted local success does not complete them.
- Representative 2D/3D update p50/p95, retained-heap and physical GPU lifecycle
  thresholds remain unqualified. Correctness and structural benchmark tests
  establish different properties from target-hardware latency/memory budgets.
- Private Panel/Bokeh/Plotly integration remains maintenance debt. The supported
  broad dependency ranges cover combinations beyond the two pinned endpoints;
  those combinations/platforms need qualification or narrower stated support.
- Native Windows/macOS keyboard/focus, spoken screen-reader and physical GPU
  checks remain distinct from Linux headless/virtual-graphics results. License
  and release decisions remain the author's.

No new priority is assigned to a hypothetical provider mutation or platform
behavior outside the documented scope. Changes should be driven by observed
failures, a specific contract or a measured release target.

## Plan comparison

| Requirement | Review result |
| --- | --- |
| R141: shared assertion without whole UI module execution | Complete. tests/conftest.py owns a pytest-only comparator, and core/UI tests receive it as a fixture. The direct runpy load of test_controls.py is removed. |
| R141: import-leak regression | Complete. A child process disables plugin autoload, blocks the three optional browser package roots and runs the seven existing sensitivity cases. Its baseline failure was recorded; fresh core-only checks now pass. |
| R141: real core environments and notebook kernels | Complete locally and independently confirmed by R141's hosted core jobs. Browser packages are verified absent, interpreter paths retain their venv identity, and execution-only guards validate the actual kernels. |
| R142: observable terminal projection/up and independent reference | Complete. Orthographic projection and tilted requested up differ from defaults; all eye/center/up coordinates and revision are checked against a scalar geometric reference. |
| R142: bounded field-loss sensitivity | Complete. Six field-loss histories cover both fields and all three inspection boundaries. The intended comparison must fail while unaffected fields and later snapshot remain correct. |
| Publication-race follow-up | Complete for the observed publisher contract. R132/R134/R137 share a complete case-specific packet wait; six ready/empty/complete controls cover callback/provider cases. Original physical cleanup assertions remain. |
| Ordered delivery | R141 `5f5637e` precedes R142 `c255a64`, with per-step dual-stack notebook/native results and canonical/mirror parity recorded. |
| Hosted final acceptance | Pending at the recorded check. R141 predecessor successes and its one WebKit failure are accurately distinguished from the final c255a64 run. |

The plan's local acceptance is supported by the implementation evidence: 2,530
clean-core tests per endpoint, 934 JavaScript cases, all 64 notebook/template
sources, the affected core-kernel notebook executions, 292 targeted native
executions and fresh source/wheel integrity checks. Those earlier full checks
are not claimed as fresh full-suite reruns during this review.

## Test architecture and hack assessment

### R141 dependency ownership

`tests/conftest.py:15–24` provides the shared comparator. It depends only on
pytest, has no mutable session state and checks all three camera vectors with
absolute 1e-6 tolerance and zero relative tolerance, plus exact projection and
revision. The component labels improve failure diagnosis without relaxing any
predicate. Core and browser consumers use the same comparison logic.

`tests/test_browser_configuration.py:667–689` exercises the boundary in a fresh
child process. The import finder raises for the optional automation packages;
it does not install substitutes or fake a successful import. Plugin autoload is
disabled in that child, with only the existing core asyncio plugin explicitly
loaded. The nested selection excludes the guard itself, so it does not recurse.
The seven-case result check also prevents an accidentally empty selection from
passing. The guard changes no parent-process import state.

Actual clean-core venvs provide separate evidence from that synthetic guard:
axe, Playwright and pytest-playwright are absent and all eight targeted core
cases pass on both stacks. This closes the earlier richer-environment masking
problem rather than widening the core dependencies or skipping the tests.

### R142 independent geometry and fault sensitivity

`tests/conftest.py:28–40` calculates the expected up vector from fixed inputs:
eye (11,2,3), center (.5,.4,1.3), requested up (0,1,1). With d = eye − center,
it projects up onto d's normal plane and normalizes the result. Inputs are
well-conditioned and nonparallel. The fixture uses scalar arithmetic; the
notebook independently expresses the derivation with NumPy. Neither reads
expected values from the observed native camera or the queue's receipt metadata.

The healthy native witness retains receipt-order and old-disjoint-field checks,
compares all coordinates to that reference, then checks the complete snapshot
after an independent caller/server event. Its terminal orthographic projection
and tilted up vector remove the earlier default-value ambiguity. Native up is
compared after legitimate orthonormalization, rather than against a raw scalar.

The loss tests deliberately remove only projection or up fields at the native
provider boundary after queue merging. Their first comparison must raise the
intended component-labelled assertion. Only afterward does an expected-loss
reference allow that one bad field so every unaffected coordinate/projection/
revision can be checked. The actual native snapshot is never edited. The later
snapshot must remain consistent through the caller event. This is explicit
negative testing, not a way to convert a broken healthy render into a pass.
Unexpected renderer exceptions, mismatched unaffected fields or failure to
detect the injected loss still fail the test.

### Provider ownership and packet publication

The provider filter is installed only for deliberate-loss cases in an isolated
test page. A finally block restores it only if it still owns that exact function
slot. Healthy cases use the original provider. Additional review probes verify
restoration before returning to caller work and preservation of a later foreign
replacement. All 16 ownership witnesses pass across both engines and stacks.
This is scoped test fault injection, not a new production-wide override.

The shared packet reader waits for complete case-specific JSON-shaped text,
then parses it strictly and verifies the case. It replaces the earlier negative
“not ready” predicate, which admitted an empty transitional pane. Its callers
still check physical attempts, error leaves, foreign ownership, model removal,
pending work and caller responsiveness. There is no timeout increase, fixed
production sleep, error-log filter or backend retry added to obtain a pass.
The timers in the six regressions generate controlled transient states; the
reader waits on content rather than sleeping for their duration.

The reader targets the current fixture's single final publication per action;
the backend publishes once and disables the run button. It is not presented as
an atomic streaming/multi-publication protocol. If that publisher contract is
expanded, readiness and capture should be reconsidered together. No remaining
race was reproduced under the current contract.

### Production and notebook scope

There is zero diff in runtime library code, dependency bounds and CI workflows
for this remediation. No private Panel override, compatibility branch, global
viewer registry or numeric-buffer copy was added. Existing private integration
is catalogued in [compatibility](viewer-compatibility.md). These changes establish
no upstream Plotly/HoloViews bug.

The companion has cleared outputs, stable cell IDs, Python kernel metadata,
installed imports and explicitly ordered graph positions. Kernel publication,
actual native geometry, optional-package presence and physical-device limits
are clearly separated. The core-only kernel guard is execution-only; the
committed notebook remains usable in either core or browser-equipped setups.
The source introduces no sys.path manipulation or default-path download.

## Fresh review evidence

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both pinned Linux endpoints use Bokeh 3.10.2. This is endpoint qualification,
not proof of every version combination admitted by the package ranges.

| Fresh check | Result |
| --- | --- |
| Core comparator sensitivity and import guard | Eight passed per endpoint, with browser packages verified absent |
| Core contributor-navigation contract | Two passed per endpoint |
| Notebook/template source inventory | All 64 checked per endpoint |
| Companion/lifecycle/signal notebook execution | Three per endpoint, using the actual core-only kernel and absence guard |
| Relevant shipped native cases | 23 per engine/endpoint, 92 successful executions |
| Native coverage inside those cases | Non-default camera controls, 24 detected field losses, 24 transient publication controls and 32 real callback-cleanup cases |
| Review-only provider ownership probes | Four per engine/endpoint, 16 successful executions, including foreign replacement preservation |
| Exact-source hosted JavaScript | 934 passed, zero failures |
| Exact-source hosted compatibility | Both endpoints pass full 2,530 core tests, all 63 notebooks and package smoke |
| Updated review/status navigation | Two native cases per engine/endpoint, eight further successful executions |

The native checks retain the shipped frontend collector, backend log checks and
acknowledged zero-connection server shutdown. The ownership witnesses use the
actual healthy/loss test functions with their real fixtures and add a post-probe
function-identity assertion. No production code is patched. Logs, JUnit,
executed notebooks and probe records stay ignored under build/quality and
build/executed. No full performance, platform-AT or physical GPU acceptance is
inferred from these checks.

## Follow-up GitHub Actions

[50910130619](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50910130619)
builds exact head `c255a6440432d6144c301ef7ab7ed4f63ae170e3`.
At the 2026-12-21 17:20 Eastern (22:20 UTC) check, JavaScript passes all 934
cases and both compatibility jobs succeed, each with 2,530 core tests, all
63 notebook executions and editable/isolated-wheel smoke. All four full browser
jobs remain running. No failure is reported at that check. The new full browser inventory is 900 cases per job;
its eventual result is not inferred from the targeted local results.

This documentation review remains local while the same-branch run is active,
preserving its final-source qualification rather than cancelling it with a push.

## Rating and how to improve it

The same seven equally weighted criteria total **32.2 / 7 = 4.60**, supporting
**4.6/5**. The review confirms the implementation assessment; it does not award
another rounded increase merely because more probes were run. This is an
engineering judgment, not certification or unconditional release approval.

| Criterion | / 5 | Assessment |
| --- | --- | --- |
| Runtime correctness | 4.9 | Unchanged runtime passes stronger native and kernel checks within the documented scope. |
| Ownership/recovery | 4.9 | Callback/error/foreign-owner checks remain healthy; test-provider restoration and foreign replacement preservation are verified. |
| Performance architecture | 4.0 | No runtime overhead introduced; representative latency/retained-memory and physical GPU budgets remain unqualified. |
| Maintainability | 4.3 | Shared assertion and packet-reader ownership are clear; substantial private framework coupling remains. |
| Test effectiveness | 4.9 | Clean-core guard, independent non-default geometry and effective field-loss/publication controls close the preceding findings. Finite bounds remain. |
| Dependency compatibility | 4.7 | Both pinned endpoints qualify locally and R141's core jobs pass; full final-source hosted and wider combinations remain outstanding. |
| Release confidence | 4.5 | Strong local evidence; four final-source hosted browser conclusions and external release gates remain open at the recorded check. |

Prioritize release evidence and measurable targets:

1. Finish the exact c255a64 hosted matrix, retaining all core/notebook/package
   and four 900-case browser conclusions and artifacts. Investigate any actual
   failure while preserving the strict predicates.
2. Define representative graph sizes/update scenarios, matched hardware and
   2D/3D p50/p95 plus retained-heap/GPU release thresholds before optimizing.
3. Reduce private integration through supported upstream hooks as available;
   keep each remaining hook's ownership, reason, witness and removal criterion
   in one inventory. Qualify intended dependency combinations or narrow support.
4. Complete native Windows/macOS keyboard/focus, spoken screen-reader and
   physical GPU lifecycle qualification, then make the author's release/license
   decisions with those results available.

No further speculative queue/cleanup rewrite is justified by this review.
Progress toward 4.8–5.0 requires those concrete performance, portability,
compatibility and release outcomes.

## Subsequent hosted closeout

After the review's timestamped in-progress check above, run
[50910130619](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50910130619)
completed successfully for exact source c255a64. All seven jobs pass, including
900 cases in each of four browser jobs. Independent artifact audits confirm
zero core/browser failures or skips, clean frontend/acknowledged server cleanup,
all notebook executions, and exact wheel/source integrity on both stacks.
No code correction was required. The [updated results](viewer-r141-r142-results.md)
own the full counts and subsequent reassessment: compatibility 4.8 and release
confidence 4.7 bring the same equally weighted total to 32.5/7 = 4.64, still
4.6/5 rounded. This closes priority 1 above; performance/private integration,
broader compatibility, platform/AT/GPU and author release gates remain open.
The earlier review and its pending-state rating are retained as dated evidence.
