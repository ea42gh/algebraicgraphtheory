# Graph viewer and graph signal processing course

The [R139–R140 plan](docs/viewer-r139-r140-plan.md) and [results](docs/viewer-r139-r140-results.md) track full native camera stability coverage and contributor status cleanup.

The [R136–R138 plan](docs/viewer-r136-r138-plan.md) and [results](docs/viewer-r136-r138-results.md) record camera-field receipt order, physical callback retry scopes, conformance coverage and the current engineering assessment. The [independent review](docs/viewer-r136-r138-review.md) records the 4.6/5 assessment, two non-blocking follow-ups and exact-source validation.

The [R132–R135 plan](docs/viewer-r132-r135-plan.md) and [results](docs/viewer-r132-r135-results.md) record the current callback, queue and GUI recovery corrections, extended regression coverage, hosted follow-up diagnosis and 4.5/5 engineering assessment.

The [R128–R131 plan](docs/viewer-r128-r131-plan.md) and [results](docs/viewer-r128-r131-results.md) record the completed ordered corrections, verification and 4.4/5 assessment. The [R124–R127 plan](docs/viewer-r124-r127-plan.md) and [results](docs/viewer-r124-r127-results.md) record the preceding verification. Earlier corrective work and remaining release gates are tracked in the [quality follow-through plan](docs/viewer-quality-execution.md) and [independent review with ordered fixes](docs/viewer-quality-followthrough-review.md).

The [independent R120–R123 review](docs/viewer-r120-r123-review.md) records the R124–R127 findings addressed by the current plan.

The [independent R124–R127 review](docs/viewer-r124-r127-review.md) records the 4.3/5 baseline and R128–R131 findings addressed by the current plan.

The [independent R128–R131 review](docs/viewer-r128-r131-review.md) records the 4.4/5 baseline and R132–R135 findings addressed by the current plan.

The [independent R132–R135 review](docs/viewer-r132-r135-review.md) records the 4.5/5 baseline and R136–R138 findings addressed by the current plan.

Develop a reusable graph viewer and a Jupyter notebook course for graduate
engineering students. Existing algebraic graph theory notebooks provide source
material; the new series connects graph operators, spectral methods, filtering,
sampling, and engineering applications.

The experimental viewer lives in `alg_graphs/alg_graphs/` and uses NetworkX,
Plotly, Panel, and Param. See the [viewer release audit](docs/viewer-release-audit.md) for verified scope, API/migration references and remaining release gates.

The public [GitHub mirror](https://github.com/ea42gh/algebraicgraphtheory) provides
[hosted Actions checks](https://github.com/ea42gh/algebraicgraphtheory/actions).
GitLab remains canonical; see [mirror operation and CI](docs/github-mirror.md).

## Environment

Use Python 3.12 or newer. CI tests pinned minimum and current environments
(Python 3.12 and 3.15); see [compatibility coverage](docs/viewer-compatibility.md). From the
repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,notebooks]"
.\.venv\Scripts\python.exe -m ipykernel install --sys-prefix --name graph-gsp --display-name "Python (Graph GSP)"
.\.venv\Scripts\python.exe -m jupyterlab
```

On macOS/Linux substitute `.venv/bin/python`. Select **Python (Graph GSP)**
in JupyterLab. Explicit executable paths avoid shell activation requirements.
The dependency ranges are compatibility bounds, not a frozen environment.
The notebook exporter is constrained to the 7.16 series because a newer
transitive HTML parser failed to build on Windows ARM64 during setup.
Before a teaching release, validate target platforms and archive `pip freeze`
from a working environment with the release materials.

## Start here

For a container environment, see [Docker setup](docs/docker.md):
`make l_gsp_course` builds the local image and `make l_gsp_course_run` starts
JupyterLab. `make gsp_course` builds and publishes the multiarch Docker Hub image.

- [Environment and viewer](notebooks/00_environment_and_viewer.ipynb)
- [Graph signals and smoothness](notebooks/01_graph_signals_and_smoothness.ipynb)
- [Course plan](docs/course-plan.md) and [notebook conventions](docs/notebook-guide.md)
- [Viewer lifecycle and `close()` API](docs/viewer-lifecycle.md)
- [Viewer performance benchmarks and measured limits](docs/viewer-performance.md)
- [Development guide](CONTRIBUTING.md), [agent instructions](AGENTS.md), and [roadmap](docs/roadmap.md)

Restart the kernel and run all cells in order. Interactive Panel displays need
a live Python kernel. New lessons use small generated graphs without downloads.

## Layout and checks

| Path | Purpose |
| --- | --- |
| `alg_graphs/alg_graphs/` | Active viewer and utilities |
| `alg_graphs/tests/` | Existing library tests |
| `notebooks/` | New Python course series |
| `templates/lesson.ipynb` | Lesson template |
| `docs/` | Course and viewer design |
| Root numbered notebooks and `Index.ipynb` | Existing Python, Julia, and R material |
| `alg_graphs_orig/` | Historical implementation |

Install from the root; nested `setup.py` and requirements placeholders are
historical. The new environment does not install every backend used in legacy
notebooks, such as Julia, R, GraphBLAS, and PyGSP.

With the project environment's Python:

```text
python -m pytest tests
python scripts/check_notebooks.py
python scripts/check_notebooks.py --execute
python -m pytest alg_graphs/tests
```

GitLab and GitHub CI require both pinned compatibility stacks, the complete Python suite,
notebook execution, packaging/import checks and actual browser workflows. Local
results and remaining platform gates are recorded in the release audit; [GitHub Actions results](docs/github-actions-results.md) distinguish hosted execution from the GitLab quota blocker. No project license has been selected yet.
See [setup validation](docs/setup-status.md) for the local results and limitations.

Configuration references: [Python packaging guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
and [Panel installation guide](https://panel.holoviz.org/getting_started/installation.html).


Viewer developers: [automated browser and accessibility coverage](docs/viewer-browser-accessibility.md).

Viewer entry points and settings: [public API/migration matrix](docs/viewer-api.md), [release audit](docs/viewer-release-audit.md).
