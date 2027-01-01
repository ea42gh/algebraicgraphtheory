# Development

Install from the root using `README.md`. Read `AGENTS.md` and the relevant
design documents before editing. Keep changes focused and preserve existing
notebooks. New Python lessons belong in `notebooks/`; reusable code belongs in
`alg_graphs/alg_graphs/`.

Run `python -m pytest tests` for starter integration and
`python -m pytest alg_graphs/tests` for the existing library suite. Report
existing failures separately. Run `python scripts/check_notebooks.py --execute`
to restart and execute the new course headlessly. This does not establish that
browser rendering or widget interaction works.

Copy `templates/lesson.ipynb` when authoring a lesson and follow
`docs/notebook-guide.md`. Keep exercises executable: use Markdown prompts or
empty code cells rather than deliberate exceptions. Clear outputs before
committing; in JupyterLab use Edit → Clear Outputs of All Cells, then save.
Executed validation copies go under ignored `build/executed/`.

Declare dependencies in root `pyproject.toml`. Keep optional teaching backends
out of core requirements. Test numerical properties with tolerances. Preserve
node order and test nonconsecutive/string labels when changing conversion code.
Keep Panel state local to each viewer instance/session.

Document sources, units, licenses, and preprocessing for future external data.
The project license remains an author decision.

When changing the camera adapter, also run
`node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/viewport.test.cjs` with Node 22 or newer.
This tests the shipped JavaScript; Node is a development tool and is not required
to execute the Python notebooks. Repeat the first-drag and explicit-reset browser
checks in `notebooks/viewer_step3_signals.ipynb` after dependency changes.

Native camera witnesses await their own submitted relayout results. For the
initialized live requests in these tests, those results cover the native
provider. A later mutable `_plot_promise` can belong to independent work;
do not drain it after owned completion. Retain the gated-provider, native-state,
caller and cleanup checks when changing witnesses. See the
[completion contract and verification](docs/viewer-r143-results.md).

Test individual receipt completion with a separately held receipt. An aggregate
barrier on every input cannot validate that property. Retain R143's provider and
later-pointer tests for their separate contract, and keep the asymmetric receipt
and wait-first sensitivity controls in the
[independent receipt coverage](docs/viewer-r144-results.md).

Before native tab input, wait for document idle and active imported stylesheets,
including open shadow roots. Plot visibility alone precedes Panel stylesheet
readiness. Keep a single ordinary click and assert native selection; do not
retry a gesture or force backend tab state to hide a loading race.
Accessibility audits must establish the exact requested header selected and
validate its aria-controls/aria-labelledby relationship with the audited visible
panel before axe or keyboard traversal. Retain the lost-input and inconsistent
identity controls; a passing audit of the default panel cannot qualify another
tab. Keep requested/actual identity packets separate from unmodified axe output.
See [R145 validation](docs/viewer-r145-results.md).
The native keyboard audit asserts the computed outline at every marked control
in the existing focus snapshot, before accepting it as reached. Keep missing-
style, 1px rejection and accepted 2px boundary controls, including the single-
control Camera panel. Completed focus ledgers are distinct from raw axe output
and intentional legacy-mode fault artifacts. See [per-field verification](docs/viewer-focus-outlines-results.md).
A repeated audit invalidates only its owned prior success ledger before input,
and publishes completed JSON atomically with owned temporary-file cleanup. Keep
before-traversal, outline, precommit publication-failure and recovery histories.
Successful atomic rename commits publication: an effect-then-raise provider still
raises while its completed ledger remains. Keep that separate postcommit history
and verify exact owned payload/file identity, cleanup and recovery. The notebook
inspector checks finite numeric geometry, required identity and complete coverage;
it cannot establish source/stack provenance or certify a later invocation. See
[R146–R148 verification](docs/viewer-r146-r148-results.md).


Viewer lifecycle changes also require the close/collection interactions in
`notebooks/viewer_step6_lifecycle.ipynb`: close a child and standalone renderer
twice, verify collection, and exercise the surviving GUI in the same parent.

Viewer benchmark changes also require
`node --test alg_graphs/tests/benchmark_browser.test.cjs` and the live
`notebooks/viewer_step7_performance.ipynb` checks. Keep the browser window visible
while sampling edits and echoes, then close each measured viewer and export its
report. For reproducible CPU/memory profiles, run
`python scripts/benchmark_viewer.py --revision <commit> --output build/benchmarks/core.json`
without concurrent heavy work. See [methodology and results](docs/viewer-performance.md).
Commit curated methodology/results and cleared notebooks; raw reports stay under
ignored `build/benchmarks/`. CI checks benchmark correctness and structural budgets,
not machine-dependent latency or byte thresholds.

The performance notebook also offers **Measure Panel comparison**: run it before
**Run measured edits** to compare source publication in the same live view.
Keep both operations and any slower restart-based runs when reporting results.
The comparison is temporary benchmark instrumentation; normal viewers always
use the local pane's NaN-aware source equality. Phase timings overlap and do not
isolate one-way transport or GPU execution.

For palette callback changes, use **Measure full node rebuild** followed by
**Run measured edits**. Both share the final camera/revision and source-equality
behavior. The probe reports renderer, camera and inclusive publication phases;
it restores temporary wrappers after each request. Total/phase timings and the
acknowledgement are sent together. Preserve the generic fallback for labels,
custom text, nonuniform sizes, pending changes and transactions.


Compatibility jobs use pinned Python images and Linux constraints in `ci/`.
See [compatibility coverage and reproduction](docs/viewer-compatibility.md).
After dependency-bound or pane-adapter changes, validate both endpoints, build
source/wheel distributions and run `scripts/check_package.py --constraints
ci/constraints-<endpoint>.txt`. Keep the isolated wheel environment free of
system site packages and run the smoke script outside the checkout. Update
pins, image digests, known incompatibilities and dated results together.


Automated viewer interaction checks use the optional `browser` extra and explicit
`python -m pytest tests/browser --ui --browser chromium`. Install Chromium with
`python -m playwright install --with-deps chromium --only-shell` first (Linux also
needs `libatomic1` for the tooling runtime). Run the shipped accessibility adapter
suite with `node --test alg_graphs/tests/accessibility.test.cjs`. Both compatibility
endpoints have required browser jobs; normal course tests do not require browser
binaries. See [coverage, reproduction and limits](docs/viewer-browser-accessibility.md).
Retain actual-control, keyboard/focus, camera and settings checks when changing
frontend adapters; repeat the step 11 notebook in a live Jupyter kernel.


For browser memory and reproducible headless timing observations, run
`python scripts/benchmark_viewer_browser.py --output build/benchmarks/browser-memory.json`
with the optional browser tooling installed. Keep timing free of concurrent heavy
work; forced GC belongs only in the separate memory pass. Report unavailable GPU
and native renderer bytes as unavailable. `memory_probe` now includes repeated
mounted edits/rebuilds and ownership counters; `update_memory_probe` isolates warm
edit allocation peaks from construction. See the dated step 12 methodology.


The [release audit](docs/viewer-release-audit.md) is the current readiness record.
Keep the [API/migration matrix](docs/viewer-api.md), control ownership matrix and
settings registry/exclusions aligned when adding entry points or Params. Preserve
old public import paths during cohesive extractions; give compatibility fallbacks
names and semantic failure/recovery tests. A passing local queue is not a green
hosted pipeline, a license decision or a production-release certification.


Camera slider commit changes also require
`node --test alg_graphs/tests/slider_commits.test.cjs` and the repeated target /
restore, keyboard/pointer, global-throttling and remount browser histories. The
adapter listens to native user `change` events, never read-only property writes
or programmatic `set` notifications. Native widget IDs and per-root ownership
must remain stable; presentation epochs must not invalidate rapid releases from
their own ongoing keyboard sequence.


To measure a stack endpoint with the same installed native Chromium browser, use
`benchmark_viewer_browser.py --server-url <app-url>` with `--visible --rendering
hardware --executable-path <browser>`. An explicitly supplied server is
caller-owned. Remote reports distinguish driver environment from the actual
server environment and workload. Use separate runs for `--profile` and memory
collection. Repeat balanced before/after blocks with the same measurement code,
versions and workload; retain slower observations. See the [R41 methodology and
limits](docs/viewer-r41-performance.md). Kernel-only notebook timings are distinct
from browser/Jupyter comm/paint observations.


### Browser shards (R151)

Normal `pytest tests/browser --ui` runs keep the full selection. CI uses one
engine and `--browser-shard 0/2` or `--browser-shard 1/2` per invocation, with
`COMPATIBILITY=minimum` or `current`. A receipt under `build/browser-coverage/`
starts incomplete and records actual passed calls plus final process status.
The separate gate runs `python scripts/check_browser_shards.py --source SHA`
after merging all eight exact-source receipts. Collection-only output or a
reduced `-k` integration selection must not be reported as full browser execution.
All CI browser invocations retain the whole inventory and existing failure,
frontend/backend cleanup and timeout requirements.


### Camera failure evidence (R154)

Keep the original seeded radius and rapid-key target when investigating camera
latency. Run local browser checks with `--tracing retain-on-failure --screenshot
only-on-failure --output build/browser`. The rapid-key regression writes bounded
`build/browser-proof/camera-failure-*.json` on failure, preserving the original
exception. Packets combine separately timed native/model/slider observations,
backend camera/epoch/commit state and provider flags; pointer presence is not a
completion receipt. Held-provider controls write camera-held packets. Inspect
explicit local paths in the R152–R155 notebook; a complete observation bundle does
not imply that its underlying check succeeded. Do not retry gestures or enlarge
the target timeout to hide a failure, and do not infer a root cause from a green
repeat. The test-only backend capture button does not alter viewer state.


Camera failure observers acquire their handle before attachment. Keep prepared
exact signal/slider releases, independent failure reporting and retry of unfinished
cleanup; JSHandle disposal alone does not remove JavaScript listeners. Concurrent
observers use separate event namespaces. A close acknowledgement must assert the
JSON flag is true: the presence of the key closed is not completion evidence.


Camera evidence registers a public pytest finalizer before attachment. Listener
cleanup must succeed before disposing the JSHandle; keep unfinished stages owned
for repair, including attachment failure. Disposed-handle checks must establish
that a constant evaluation fails while the page stays live, rather than depend
on SDK error text. RESTORE accessibility checks await an actual operation receipt
and frontend epoch; an already-visible SAVED label is not acknowledgement. Keep
the held-revision sensitivity control and the unchanged rapid-key regression.


Size slider changes require the native repeated-target histories after settings
and public parameter projection, for Height/Width, keyboard/pointer, both global
throttling policies and 2D/3D. A numeric value is not a release receipt. Preserve
one publication per valid change, no live-drag resizing, integer pixel semantics,
exact source ownership and recovery after publication failure. Do not write
read-only frontend throttled properties to manufacture a release event.


Keep Python camera-failure formatting nonthrowing and bounded, including cleanup,
file-write and fallback-log paths. Preserve the original exception object and
unfinished release owner. Unit checks must cover unprintable exceptions and
cancellation during string conversion; native checks must prove actual listener
absence and surviving caller handlers after repair. A formatted message or a
JSHandle disposal call alone is not native cleanup acknowledgement.


For report-only changes under docs/, use normal commits without CI skip directives.
The [documentation CI contract](docs/documentation-ci.md) explains the lightweight
checks and the `viewer-ci` aggregate. Code, notebooks, README/package description,
dependencies, packaging and CI changes retain full validation.

The CI classifier and temporary-history regressions require the Git executable.
Both compatibility-provider bootstraps install it before running Python checks.

Documentation QA uses the root dev markdown-it-py requirement. The lightweight
GitHub job installs only ci/requirements-docs.txt into its own venv; classification
and gating remain standard-library-only. Keep that hash lock aligned with root
metadata and both stack constraints when updating the parser.
