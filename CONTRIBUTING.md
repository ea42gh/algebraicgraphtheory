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
`node --test alg_graphs/tests/camera_pane.test.cjs` with Node 22 or newer.
This tests the shipped JavaScript; Node is a development tool and is not required
to execute the Python notebooks. Repeat the first-drag and explicit-reset browser
checks in `notebooks/viewer_step3_signals.ipynb` after dependency changes.

Viewer lifecycle changes also require the close/collection interactions in
`notebooks/viewer_step6_lifecycle.ipynb`: close a child and standalone renderer
twice, verify collection, and exercise the surviving GUI in the same parent.
