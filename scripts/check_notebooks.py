"""Validate the new course; optionally execute copies without editing sources."""

import argparse
import asyncio
import os
import sys
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.execute and sys.platform == "win32":
        # ZeroMQ needs add_reader, which the Windows Proactor loop lacks.
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    notebooks = sorted((ROOT / "notebooks").glob("*.ipynb"))
    if not notebooks:
        raise SystemExit("No course notebooks found")
    for path in [*notebooks, ROOT / "templates" / "lesson.ipynb"]:
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        if notebook.metadata.get("kernelspec", {}).get("language") != "python":
            raise ValueError(f"{path.name}: expected a Python kernel")
        for cell in notebook.cells:
            if cell.cell_type == "code" and (cell.outputs or cell.execution_count is not None):
                raise ValueError(f"{path.name}: clear outputs and execution counts")
        if args.execute and path in notebooks:
            from nbclient import NotebookClient

            # Keep kernel profiles and plotting caches inside the workspace.
            environment = os.environ.copy()
            for variable, directory in {
                "IPYTHONDIR": "ipython",
                "JUPYTER_RUNTIME_DIR": "jupyter-runtime",
                "MPLCONFIGDIR": "matplotlib",
            }.items():
                location = ROOT / "build" / directory
                location.mkdir(parents=True, exist_ok=True)
                environment[variable] = str(location)
            NotebookClient(
                notebook, timeout=180, kernel_name="python3",
                resources={"metadata": {"path": str(path.parent)}},
            ).execute(env=environment)
            destination = ROOT / "build" / "executed" / path.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            nbformat.write(notebook, destination)
        print(f"OK: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
