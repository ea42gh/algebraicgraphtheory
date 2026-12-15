# Project instructions

## Goal
Develop a reusable graph viewer and a Jupyter notebook course in graph signal
processing for graduate engineering students. Connect linear algebra, signal
processing intuition, numerical experiments, and engineering applications.

## Repository map
- `alg_graphs/alg_graphs/`: active Python library; extend this package.
- `alg_graphs/tests/`: existing viewer and state-machine tests.
- `notebooks/`: new Python course sequence.
- `templates/`: notebook authoring template.
- `tests/`: setup and course integration checks.
- `docs/`: course conventions, viewer requirements, and roadmap.
- Root notebooks: existing teaching material, including Python, Julia, and R.
- `alg_graphs_orig/`: historical implementation; use for reference only.
- `Figs/`: existing figures; preserve assets referenced by notebooks.

## Working rules
- Read `README.md`, `CONTRIBUTING.md`, and relevant docs before editing.
- Preserve existing notebooks and public APIs unless the task requires changes.
- Put reusable algorithms in the library and teaching exposition in notebooks.
- Use NumPy/SciPy, NetworkX, and the existing Panel/Param/Plotly viewer.
- Root `pyproject.toml` is the dependency source of truth. Install from the root;
  the nested packaging placeholders are historical.
- Use installed imports and portable paths; no `sys.path` hacks or downloads in
  the default course execution path. Seed generators and layouts.
- Keep node ordering explicit across graphs, arrays, matrices, and signals.
- Do not commit generated outputs or choose a license on the author's behalf.

## Mathematical and teaching conventions
- Follow `docs/notebook-guide.md`. Explain assumptions and dimensions.
- Default to finite simple undirected graphs with nonnegative real weights for
  Laplacian spectral theory. Label directed/signed extensions explicitly.
- Use column signals, `A[i, j]` for the edge from i to j, `L = D - A`, and the
  orthonormal Laplacian transform `x_hat = U.T.conj() @ x`.
- Explain adjacency-shift orientation separately, especially for digraphs.
- Check reconstruction, subspaces, or residuals rather than eigenvector signs
  or arbitrary bases of repeated eigenspaces.
- Each lesson needs objectives, prerequisites, motivation, derivation,
  experiments, numerical checks, exercises, takeaways, and references.
- Commit new notebooks with cleared outputs and Python kernel metadata.

## Verification
From the root, in the project environment:
```text
python -m pip install -e ".[dev,notebooks]"
python -m pytest tests
python scripts/check_notebooks.py
python scripts/check_notebooks.py --execute
python -m pytest alg_graphs/tests
```
Run relevant checks. Report existing failures; do not hide them with skips.
New notebook checks cover `notebooks/`, not the mixed-language legacy series.
Viewer changes also need a notebook/browser check of affected interactions;
numerical tests alone do not establish that the display works.
