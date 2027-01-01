# Viewer compatibility CI

The public [GitHub mirror](github-mirror.md) runs the same twelve required jobs
on GitHub-hosted runners. Keep its workflow/image matrices aligned with the
canonical GitLab pipeline; parity is checked by tests/test_course_setup.py.

The GitLab `compatibility` matrix runs two required jobs. Each uses an official
Python image pinned by version and multi-platform manifest digest, and a complete
Linux dependency snapshot under `ci/`. These are reviewed test environments, not
a lockfile for every user platform or proof of the whole dependency Cartesian
product. The `current` snapshot is dated 2026-12-28 (R151); it does not silently advance
when an upstream release appears.

The Python interpreter and standard library come from those base images. Panel,
Param, Plotly, NumPy and the other project/test/notebook packages are installed
with pip from root pyproject.toml under the endpoint constraints; they are not a
scientific stack preinstalled by the Python image. Apt and Playwright prepare OS
and browser prerequisites separately. Browser jobs use the same endpoint Python
images plus ci/constraints-browser.txt. Local verification venvs use the image's
interpreter and those same resolved package versions.

The lightweight documentation job uses the Ubuntu runner's Python rather than
the endpoint matrix. It creates a separate venv and installs only the two
hash-locked Markdown packages from ci/requirements-docs.txt. Classification and
gating use runner Python without third-party imports. Installed versions and
source/wheel smoke checks are archived so these environments are observable.

| Endpoint | Python | Panel | Param | Plotly | NumPy / SciPy | Bokeh |
| --- | --- | --- | --- | --- | --- | --- |
| minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 | 1.26.0 / 1.12.0 | 3.10.2 |
| current | 3.15.3 | 1.12.0 | 2.6.0 | 7.3.0 | 2.5.5 / 1.18.1 | 3.10.2 |

Python 3.12 is the minimum minor series; the image uses its patched release.
The minimum snapshot pins every direct runtime library at its declared lower
bound, including NetworkX 3.2, Matplotlib 3.8.0 and Colorcet 3.1.0. Transitive and
test/notebook dependencies are pinned to resolved compatible versions; they are
not claimed to be their oldest possible releases. Current pins track the latest
stable Python/Panel/Param/Plotly releases checked for this change. See the
[Python release](https://www.python.org/downloads/release/python-3153/) and
[Panel changelog](https://github.com/holoviz/panel/blob/main/CHANGELOG.md).

## What each job verifies

1. Install pinned build tools, then install the root project and dev/notebook
   extras with those constraints and build isolation disabled. Nested historical
   packaging files are not installation entry points. Run `pip check` and archive
   the exact installed versions.
2. Run both Python test directories with a JUnit report. No compatibility skips
   or allowed-failure jobs are used.
3. Validate cleared source notebooks and execute all course/viewer notebooks
   using the job's Python kernel.
4. Build a source distribution and then a wheel from that distribution using the
   pinned build environment (`python -m build --no-isolation`).
5. Run installed-source smoke checks from a temporary directory using `python -I`.
   Create a fresh virtual environment without system site packages, install only
   the wheel and its declared core dependencies under the same constraints, run
   `pip check`, then repeat the same smoke checks outside the repository. Compare
   core dependency versions between source and wheel.

The smoke script checks import origin, every active package module, bundled JavaScript
resources through import-time loads and explicit reads, 2D/3D basic and GUI figures, linked Bokeh model creation/JSON,
numeric marker preservation, one publication for a control edit, JSON settings
round-trips and idempotent cleanup. It does not use `PYTHONPATH` or modify
`sys.path`; a checkout cannot mask missing wheel modules/assets/dependencies.

Both jobs collect `build/compatibility/` (JUnit, installed versions and source/wheel
smoke JSON) and built distributions even on execution failure. Failures before a
runner starts cannot produce artifacts. Raw notebook outputs stay
under ignored `build/executed/` and are not committed. The separate Node 22 job
runs all shipped JavaScript suites selected by CI.

## Compatibility boundaries and corrections

The previously declared Panel 1.5.0 endpoint installs and imports, but failed
16 existing regression cases. Its `pn.Param` throttled numeric binding attempts
to write a constant `value_throttled` parameter during Python parameter batches
and settings loads. Panel's changelog records the binding fix in 1.7.5 (#8057).
That checkpoint raised the bound to Panel 1.7.5 without a global monkey patch.
R81 supersedes it: the supported floor is Python 3.12 and Panel 1.11.0, with
Bokeh originally resolved to 3.10.0; R94 now requires 3.10.2. Param remains 2.1.0 and Plotly remains 5.24.0.
Earlier Panel releases can lose pending frame futures when a WebSocket closes
mid-message. See the [R77-R81 results](viewer-r77-r81-plan.md) for reproduction,
upstream evidence and matched minimum/current verification. Python 3.11 and
Panel 1.7.5 remain historical evidence, not supported endpoints.

Tests of numeric widgets now deliver the committed frontend event, including
`value_throttled`, to the actual stored widget. Older Panel distinguishes that
commit from a Python assignment to `widget.value`; later releases can synchronize
it automatically. This change preserves the one-publication and rendered-state
assertions and avoids creating extra widgets with `pn.Param.widget()`.

Historical notebook qualification below the current Panel floor exposed nested
array extraction mutating a figure. The supported Panel >=1.11 floor already
copies nested dict/object-list containers before popping arrays. R150 retires the
redundant local recursive trace copy and relies on that tested upstream behavior,
preserving numeric buffer identity and figure data. The independent owned layout
snapshot and NaN/dtype-aware source equality remain separate requirements.
Nested marker/object-list extraction, linked-pane and layout-ownership regressions
cover this boundary. See [R149–R151 verification](viewer-r149-r151-results.md).

Plotly 7.2.0 passes the current endpoint. The declared bound expands from `<7` to
`<8`, preserving the 5.24 minimum. Private integration points remain centralized:

| Boundary | Ownership and checks |
| --- | --- |
| Panel `_plotly_json_wrapper`, `_get_sources_for_trace`, `_update_data_sources` | Supported Panel owns safe trace extraction; local pane owns the layout snapshot and NaN-aware source equality; serialization, numeric buffer identity and model-publication regressions cover it. |
| Panel `_get_model`, `_models`, `_cleanup`, `pn.state._views` | Local pane/lifecycle helpers mount and dispose owned models/callbacks; Python model/collection tests and wheel smoke cover cleanup. |
| Plotly `_send_*_msg` and figure data/layout replacement | Render commitment temporarily suppresses hooks and restores exact prior owners; atomic rollback, linked-pane and unrelated-layer tests cover it. |
| Param watcher handles, `pn.Param._widgets`, widget `_in_process__events` | Owned subscriptions release handles; control tests use stored widgets and frontend events. Only an owned active frontend event suppresses rethrow after a persistent validation alert; Python calls still raise in the same document. |
| Bokeh/Panel frontend child views and Plotly promise/camera hooks | The shipped JavaScript tests verify adapters; live notebook first-drag/refresh/reset checks remain required after dependency changes. Python-only model tests do not establish browser compatibility. |

The supported Panel >=1.11 floor supplies native child-update serialization.
R85 retires the legacy queue backport: the scoped tab adapter owns header identity
and lifetime cleanup only, never update_children. It neither guesses forwarding
calls nor extends post-destruction/private custom-view update semantics. Native
queue promises, errors, caller hooks and recovery remain framework-owned.
See [R82-R85 verification](viewer-r82-r85-plan.md).

## Reproduction and maintenance

Use the exact Python image from `.gitlab-ci.yml`. From the repository root in
that image, replace `minimum` with `current` for the other endpoint:

```text
python -m pip install -c ci/constraints-minimum.txt setuptools wheel
python -m pip install --no-build-isolation -c ci/constraints-minimum.txt -e ".[dev,notebooks]"
python -m pip check
python -m pytest tests alg_graphs/tests
python scripts/check_notebooks.py --execute
python -m build --no-isolation
python scripts/check_package.py --constraints ci/constraints-minimum.txt
```

The constraints are Linux CI snapshots. Do not apply them as a universal Windows
or macOS environment lock. Normal user installation still uses the root
`pyproject.toml` ranges. Before refreshing `current`, verify releases from the
package registry, resolve a clean environment from the root, install the build
tools, and save `python -m pip freeze --all --exclude-editable` as the constraints
snapshot. Retain the source-of-truth dependency bounds and rerun both complete
jobs, all shipped JavaScript suites and live camera checks. Refresh the image digest and
document dated evidence together. Intermediate Python/dependency combinations,
Windows/macOS CI remains additional coverage, not implied by these Linux jobs.
The shared minimum/current browser matrix now checks actual controls, axe,
keyboard/focus, settings and cameras; see [browser coverage](viewer-browser-accessibility.md).

## Validation on 2026-12-16

Local clean Linux ARM64 containers use the same pinned image digests as CI.
Final validation uses the declared bounds and the serialization fix:

| Check | Minimum | Current |
| --- | --- | --- |
| Python tests, both directories | 1,300 passed | 1,300 passed |
| Course/viewer notebooks executed | 27 passed | 27 passed |
| Cleared source notebook/template validation | Passed | Passed |
| `pip check`, editable and fresh wheel | Passed | Passed |
| Source distribution → wheel build | Passed | Passed |
| Isolated installed-source / wheel smoke | Passed / passed | Passed / passed |
| Live first-drag, refresh, reset, drag again | Passed | Passed |

Both shipped JavaScript suites pass (26 tests). Five focused smoke/ownership
regressions also pass on the existing Windows Python 3.14.2 / Panel 1.11.2 /
Param 2.5.0 / Plotly 6.9.0 environment; this is additional local evidence,
not Windows CI coverage. The numeric buffers retain identity during trace
snapshot extraction; no latency or memory improvement is inferred from this fix.

The initial Panel 1.5.0 run had 16 failures. The 1.7.5 probe fixed five binding
errors; correcting frontend-event simulation resolved the other eleven cases.
The first minimum notebook run then reproduced the marker-array mutation, fixed
by the detached-container boundary. Final complete reruns pass without skips,
relaxed timing thresholds or allowed failures. Existing dependency deprecation
warnings and the notebook kernel's unencrypted-TCP warning remain visible.

Local logs/reports are retained under ignored `build/review/step10-*`.
Fresh wheel origins point into temporary virtual environments, separate from
`/work/alg_graphs`; source and wheel report identical core dependency versions.
Temporary local Jupyter servers and their loopback forwarder were stopped after
browser checks. The unauthenticated CI lint API returned HTTP 403; parsed CI
contract tests and equivalent pinned-container commands provided pre-push checks.

After code commit `3d9323f` was pushed, GitLab accepted the configuration
(`yaml_errors=null`) and expanded both compatibility matrix jobs plus the
JavaScript job in [pipeline 3209355848](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3209355848).
All three failed before any runner started with `failure_reason=ci_quota_exceeded`.
No hosted tests or package checks ran, and no hosted artifacts were produced.
Local results above remain valid, but hosted compatibility execution is blocked
by the project's CI quota. Restore available quota or an eligible runner, then
retry the pipeline; no test skip, allowed failure or pipeline suppression was
introduced to conceal this external failure.


## Historical R42 platform gate

R42 introduced Chromium and WebKit on each pinned Python/dependency endpoint
(seven jobs at that checkpoint; R151 now shards them). See the
[R42 verification report](viewer-r42-platform-verification.md) for the actual
Linux WPE and native Windows/Adreno observations, known failing checks and the
hosted quota blocker. WebKit/WPE is not a Safari/macOS certification. Local passes
do not replace hosted jobs and no additional supported platform is certified here.


R43 adds keyboard text equivalents for native color picking and a stronger
focus outline across both pinned endpoints. The [R43 report](viewer-r43-keyboard-focus.md)
records WebKit/WPE, native Edge, notebook and regression results, with no browser
version sniff or forced focus emulation. Hosted execution and actual spoken
accessibility remain independently unverified gates.


### R94: Bokeh grid-child lifecycle correction

The minimum Bokeh floor is now 3.10.2, explicitly declared in root pyproject.toml
and pinned in ci/constraints-minimum.txt. R94 native GridSpec GUI cleanup on
3.10.0 reproduced TypeError reading parent_style when native child views lagged
model publication. The same checks pass on the current endpoint with 3.10.2.
[Bokeh 3.10.2 release notes](https://docs.bokeh.org/en/3.10.2/docs/releases.html)
identify PR 15536's fix for that condition, alongside nested-layout corrections.
Use the upstream patch instead of a viewer override of GridBoxView. All other
minimum direct dependency pins and Python/Panel floors remain unchanged. Earlier
3.10.0 results remain historical evidence; they do not qualify the new endpoint.


The [R105–R107 results](viewer-r105-r107-results.md) qualify the native viewport
publisher and transactional installation/disposal changes on both pinned endpoints.
Fresh source/wheel byte comparisons enumerate every active Python/JS file, including
all six bundled JavaScript assets; they supplement the smoke report's explicit asset
list and import-time loads. The dependency floor remains Python 3.12 / Panel 1.11.


### Hosted notebook integration: Matplotlib 3.8 and IPython

The first GitHub-hosted run exposed an unsupported minimum-stack transitive
combination during full notebook execution. Matplotlib 3.8.0's notebook display
hook imports IPython.core.pylabtools.backend2gui; IPython removed that alias in
9.16. Package installation and pip check succeed because this optional integration
is not expressed as a distribution dependency. Plain Python figure tests do not
exercise the IPython hook.

The minimum Linux snapshot therefore pins IPython 9.15.0, retaining the declared
Matplotlib 3.8.0 floor. The current snapshot keeps IPython 9.19.1 with Matplotlib
3.11.2. These are qualified combinations; the snapshots are not a claim that every
combination inside the root dependency ranges is compatible. No private IPython or
Matplotlib patch is installed, and no notebook is skipped.

A regression in tests/test_course_setup.py starts the real notebook kernel,
creates/draws a figure, verifies PNG output, closes it and checks that the kernel
uses the test environment's interpreter. It fails with the original minimum pin
and passes with the corrected pair. Full notebook execution remains a separate
required CI gate. See [hosted verification results](github-actions-results.md).

Sources: [IPython's removal note in pylabtools](https://github.com/ipython/ipython/blob/9.16.0/IPython/core/pylabtools.py)
and [Matplotlib backend integration](https://github.com/matplotlib/matplotlib/blob/v3.8.0/lib/matplotlib/pyplot.py).


## R151 browser capacity and coverage

Each endpoint/engine lane now has two deterministic shards, preserving the
60-minute GitHub job limit. Sorted node identities are partitioned round-robin;
normal local `--ui` runs remain unsharded. The additional browser-coverage job
requires both successful receipts for all four lanes at the exact source SHA,
identical inventories within each lane, disjoint selected cases, complete union,
and actual passed calls for every selected case. Collection-only, skipped,
failed, missing, duplicate or wrong-source receipts cannot qualify execution.
R151 qualified 966 cases per lane. R152–R155 adds size and camera evidence
coverage: the current inventory contains 974 cases per lane, 487 per shard. Local
reduced selections test the mechanism; they do not establish full hosted coverage.
The preceding unsharded run exhausted both WebKit jobs; see the dated
[R149–R151 results](viewer-r149-r151-results.md) for completed and pending evidence.

Historical R151 implementation: Panel 1.12 replaced legacy Bokeh notebook
wrapper factories with root-owned callback ledgers; the local adapter delegated
to that protocol while retaining a minimum-only snapshot/unwrap path. Both
local paths, their weak indexes and raw size-control Bokeh pane subclasses are
now deleted. Size controls use public Panel widgets and Param subscriptions;
viewer form lookup uses public select/tags. Private Param binding teardown and
other listed projection adapters remain gated. See the
[retirement results](viewer-adapter-retirement-results.md) for completed checks
and the [register](viewer-upstream-retirement.md) for active boundaries.
The post-retirement browser inventory is 992 cases per endpoint/engine lane,
496 per shard; only final-source hosted receipts can qualify the full matrix.
