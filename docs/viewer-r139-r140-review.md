# Independent review of R139–R140

Reviewed source `fb577f748eb9d298aa709a167956e424381f3d1a`, compared with
`2d45022` and the [ordered plan](viewer-r139-r140-plan.md). Review date:
2026-12-21. Production code and shipped tests remain unchanged during this review.

**Assessment: 4.4/5.** The camera snapshot comparison and contributor navigation
improvements are useful, but the new unit sensitivity tests break both required
core compatibility jobs. A separate native witness blind spot remains for
projection/up application. No new viewer runtime or cleanup regression was
reproduced; both findings concern test architecture/effectiveness and release
qualification. The earlier 4.6/5 was conditional on outstanding hosted acceptance.

## Findings

### R141 — P1: core tests load the optional browser stack through runpy

Location: `tests/test_browser_configuration.py:652`, importing
`tests/browser/test_controls.py:7–8`. Dependency contract:
`pyproject.toml:22–26`, `.github/workflows/viewer-ci.yml:50–53` and the matching
GitLab compatibility job.

The seven new `test_r139_camera_stability_assertion_rejects_non_eye_drift` cases
obtain their comparator with `runpy.run_path(test_controls.py)`. That executes
the entire UI module, including top-level imports of `axe_playwright_python`
and Playwright. Those packages belong to the optional browser extra. The
required core workflow intentionally installs only `.[dev,notebooks]`; its
collection hook excludes the browser directory unless `--ui` is requested.
Directly executing the module bypasses that boundary.

Both hosted compatibility jobs fail all seven cases with
`ModuleNotFoundError: No module named 'axe_playwright_python'`. Each runs the
remaining 2,522 tests successfully, then exits before notebook execution and
package smoke. The default documented core verification command is therefore
broken in its intended fresh environment. Installing the browser extra locally
masks the defect, which explains the earlier 2,529-pass local evidence.

Fresh virtual environments in both pinned containers reproduce seven failures
using precisely `.[dev,notebooks]`. Absence of axe, Playwright and pytest-playwright
is explicitly verified before pytest. In the pre-existing browser-equipped
environments the same cases pass. This is deterministic dependency coupling,
not an intermittent renderer, version-floor or hosted runner failure.

Recommended correction: expose the comparator through lightweight shared test
support or a fixture depending only on pytest, and use it from both core and UI
tests. Preserve the optional dependency split. Qualify the default core command
in separate fresh minimum/current environments before installing browser extras,
then run the browser matrix independently. Keep the existing CI gates and
record the installed extras in local validation evidence.

### R142 — P3: native receipt witnesses can miss discarded projection/up input

Location: `tests/browser/test_controls.py:4257–4258,4288–4294`.

The newest submitted projection is `perspective`, which is also the fixture's
initial/default projection. The submitted up scalar is the default `up.z=1`.
The native assertions check projection against perspective and check that the
up vector is normalized, orthogonal to eye-minus-center and points upward.
Those properties can also hold when the submitted projection/up fields are
never applied. The later snapshot comparison then preserves that same state.

Review-only provider mutations remove projection or all up-vector fields from
Plotly.relayout payloads after queue merging, leaving receipt/getter ordering
intact. All shipped assertions still pass for both losses across all three
inspection boundaries, both engines and both stacks: **24 undetected field-loss
cases**, alongside 12 healthy controls. Strict frontend/backend/shutdown checks
also pass. These are deliberate simulated losses, not evidence that production
currently drops these fields.

The full snapshot comparator correctly detects later projection/up drift; its
unit tests remain useful. The gap is observability of initial field application
in the native history. Existing eye/center/revision assertions are non-default
and remain effective. Thus R139 substantially improves stability coverage while
its new projection/up application witness is weaker than it appears.

Recommended correction: include a small non-default terminal projection/up
history or explicitly seed a distinct prior native state. Verify the intended
normalized orientation against an independent geometric reference. Demonstrate
that dropping each field fails the native assertion. A representative control
can cover this without multiplying the full existing parameter matrix.

## Plan comparison

| Planned work | Current state |
| --- | --- |
| R139: full native snapshot after independent caller event | Implemented. All vectors and projection are compared, and the new witness includes scene revision. |
| R139: payload/promise/scheduled two-level histories | Implemented and pass fresh native checks on both stacks/engines. R142 identifies a field-application sensitivity gap. |
| R139: comparator sensitivity cases | Implemented, but their access to the comparator introduces R141 and breaks core verification. |
| R140: shared status entrypoint and dated history | Implemented. README/AGENTS share one current status route; historical instructions/counts are clearly archived. Stable project/teaching rules are preserved. |
| R140: link-contract and browser checks | Implemented and pass. Local rendered navigation is accurately distinguished from hosted documentation rendering. |
| Ordered commits/pushes | R139 `5748191`, then R140 `fb577f7`; canonical/mirror parity was recorded. No production/dependency/workflow diff was added. |
| Final qualification | Local browser-equipped evidence passes. Fresh core environments and both hosted compatibility jobs fail, so final acceptance is incomplete. |

The previous all-green run at `7b6ec92` remains valid predecessor evidence;
it does not qualify the new tests. The results document explicitly left
final-source hosted acceptance pending, so its historical local counts should
be read with their environment limitation rather than described as fabricated.

## Hacks, regressions and maintainability

The runtime library, dependency bounds, workflows and strict lifecycle/error
predicates have zero diff for R139–R140. No new private Panel override, global
production monkey patch, timeout extension or suppression was added. The
pre-existing scoped compatibility adapters remain maintenance debt. These
changes establish no upstream Plotly/HoloViews bug.

The whole-module runpy access is brittle test reuse: optional imports and future
UI module initialization become dependencies of an otherwise pure comparator
test. This directly defeats the intended core/UI separation. A clean shared
fixture/module is the appropriate ownership boundary; UI dependencies do not
belong in a core-only assertion test.

The native fixture's temporary getter interception is scoped to its test page
and restored before queue release. The independent caller event and real
`_scene.getCamera()` checks remain meaningful. The review field-loss providers
are isolated diagnostics, not shipped patches or proposed runtime behavior.
The docs browser test uses local request interception and the actual Markdown
source; it is transparent about qualifying navigation rather than a deployed
site. No issue was reproduced in R140's route or archive preservation.

The companion uses installed imports, explicit ordered positions, cleared Python
cells and separate kernel/native claims. Its kernel publication check deliberately
owns its pane route with link_figure=False. The live viewers have explicit close
cells, and the 2D control remains an independent cleanup check. No sys.path hack,
external download or new numeric-buffer copy was introduced.

## Fresh review evidence

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both pinned Linux endpoints use Bokeh 3.10.2.

| Check | Observed result |
| --- | --- |
| Hosted full core suites | Seven failures / 2,522 passes per endpoint; identical missing optional dependency |
| Fresh core-only local environments | Seven R139 failures per endpoint, with all three browser packages verified absent |
| Core-only R140 navigation regressions | Two passed per endpoint |
| Existing browser-equipped configuration/course suites | 111 passed per endpoint |
| Shipped JavaScript | 934 passed |
| Notebook/template source inventory | 63 checked per endpoint |
| Companion/lifecycle/signal notebook execution | All three per endpoint pass |
| Shipped R139/R140 native tests | Five per engine/endpoint, 20 successful executions |
| Updated current-status navigation to this review | Two per engine/endpoint, eight further successful executions |
| Deliberate native provider field-loss diagnostics | 24 losses escape the current assertions; 12 healthy controls pass |

The native diagnostics retain the shipped frontend collector, backend log checks
and acknowledged zero-connection shutdown. The fresh-environment diagnostic uses
the venv interpreter path directly, without resolving its symlink back to the
base interpreter. An initial harness draft did that incorrectly; the explicit
optional-package absence guard rejected it before it was counted as core evidence.
The corrected fresh probes reproduce the hosted failures. Production package
smoke already uses the proper venv interpreter path and is unaffected by that
review-harness correction.

Generated logs, JUnit, clean venvs and native field-loss records remain ignored
under `build/quality/review-r139-r140-*`, with executed notebook copies under
build/executed. Expected reproduction failures and escaped mutants are reported
as such, not reclassified as healthy passes. Full Python/notebook/package runs
from the previous implementation are historical evidence; this review does not
claim to rerun or repair them in a core-only environment.

## Follow-up Actions

Run [50857235804](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50857235804)
is for exact source `fb577f748eb9d298aa709a167956e424381f3d1a`.
Both compatibility jobs fail with R141. The JavaScript job succeeds. At the
2026-12-21 13:02 Eastern (18:02 UTC) check, minimum-stack Chromium also succeeds
with all 888 cases; the other three full browser jobs remain running. Their
eventual conclusions are not inferred from targeted local success. Even if all
four browser jobs pass, the required matrix cannot be green while both core
jobs fail. A subsequent final check also confirms minimum-stack WebKit succeeds
with all 888 cases; the two current-stack browser jobs remain running.

This review updates documentation locally. No same-branch push is made while
those jobs are active, preserving the source-qualified follow-up evidence.

## Rating and improvement priorities

The same seven equally weighted criteria total **30.6 / 7 = 4.37**, rounded to
**4.4/5**, down from the conditional 4.6/5. The decrease reflects demonstrated
core verification breakage and coverage sensitivity, not a newly broken viewer.
This remains an engineering judgment rather than certification.

| Criterion | / 5 | Basis |
| --- | --- | --- |
| Runtime correctness | 4.9 | Production bytes are unchanged; fresh native/kernel checks remain healthy. |
| Ownership/recovery | 4.9 | Existing core cleanup tests pass in hosted suites; affected native disposal/independent caller behavior remains healthy. |
| Performance architecture | 4.0 | No runtime overhead added; representative p95, retained-heap and physical GPU budgets remain unqualified. |
| Maintainability | 4.2 | Shared contributor status improves handoff, but whole-UI-module coupling is a brittle test boundary. |
| Test effectiveness | 4.5 | Stronger snapshot stability exists; core cases cannot run with declared extras, and default-valued fields permit escaped losses. |
| Dependency compatibility | 4.3 | Both declared core verification environments now fail; browser-equipped evidence does not replace that contract. |
| Release confidence | 3.8 | Two mandatory hosted jobs fail; local qualification used a richer environment and external release gates remain open. |

1. Address R141 first and reproduce green full core suites in fresh default
   minimum/current environments, separately from browser qualification.
2. Address R142 with observable non-default fields and explicit field-loss
   sensitivity, retaining finite representative native histories.
3. Finish the exact corrected source's complete hosted matrix and package/
   notebook checks. This should recover confidence toward the earlier 4.6/5;
   another rounded increase needs broader evidence.
4. Establish matched representative 2D/3D p50/p95 and retained-memory/GPU budgets,
   and reduce private integration through supported hooks with removal criteria.
5. Qualify intended dependency combinations or narrow support, then complete
   native Windows/macOS focus, spoken screen-reader and physical GPU lifecycle
   checks. License and release decisions remain the author's.
