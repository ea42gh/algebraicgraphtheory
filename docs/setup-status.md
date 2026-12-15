# Setup validation

Initial checks on Windows ARM64 with Python 3.14.2:

- Editable installation of the project with `dev` and `notebooks` extras succeeded.
- `pip check` reported no broken requirements.
- Starter integration: one test passed, with an existing color-cache warning.
- Both new notebooks executed all code cells without errors; the runner exited 0.
- Notebook schema, cleared-source-output, Python syntax, and local documentation
  link checks passed.
- A distributable wheel built and contains the active `alg_graphs` package.
- The `graph-gsp` Jupyter kernel is registered in the local virtual environment.

The legacy suite was run with `--maxfail=3`: 49 passed and 3 failed before
stopping. Failures were `test_assign_colors` and the node-color and edge-width
cases of `test_graph_parameter_formats`. This is a partial baseline, not a full
suite result. See `viewer-plan.md` for the observed cache issues. No existing
library code was changed during setup.

The initial dependency resolution selected a notebook exporter whose transitive
HTML parser required a failing native build on Windows ARM64. The notebook
extra now constrains `nbconvert` to the 7.16 series, which installed successfully.

The notebook runner selects the Windows selector event-loop policy for ZeroMQ
compatibility. This resolved a native shutdown error after successful cell
execution. Python 3.14 emits a deprecation notice for that compatibility API;
revisit the runner before adopting Python 3.16.

GitLab CI targets Python 3.12 on Linux; that remote job has not been run locally.
Interactive viewer rendering has not been verified. New notebooks intentionally
use NetworkX/Matplotlib while viewer integration is repaired.
