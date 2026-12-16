"""Build source/wheel import evidence in isolated subprocesses with no checkout on sys.path."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import venv


def run(command, cwd):
    subprocess.run([str(value) for value in command], cwd=cwd, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--constraints", type=Path, required=True)
    parser.add_argument("--dist-dir", type=Path, default=Path("dist"))
    parser.add_argument("--output", type=Path, default=Path("build/compatibility"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    wheels = list(args.dist_dir.resolve().glob("alg_graphs-*.whl"))
    sdists = list(args.dist_dir.resolve().glob("alg_graphs-*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        parser.error("Require exactly one freshly built wheel and source distribution")
    smoke = root / "scripts" / "smoke_viewer.py"
    with tempfile.TemporaryDirectory(prefix="alg-graphs-package-") as temporary:
        external = Path(temporary)
        run([sys.executable, "-I", smoke, "--expected-root", root / "alg_graphs",
             "--report", output / "source-smoke.json"], external)
        environment = external / "wheel-env"
        venv.EnvBuilder(with_pip=True).create(environment)
        python = environment / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        run([python, "-m", "pip", "install", "-c", args.constraints.resolve(), wheels[0]], external)
        run([python, "-m", "pip", "check"], external)
        run([python, "-I", smoke, "--expected-root", environment,
             "--report", output / "wheel-smoke.json"], external)
        source = json.loads((output / "source-smoke.json").read_text(encoding="utf-8"))
        wheel = json.loads((output / "wheel-smoke.json").read_text(encoding="utf-8"))
        if source["versions"] != wheel["versions"]:
            raise RuntimeError("Editable and wheel core dependency versions differ")
    print("PASS editable and isolated wheel imports, assets, 2D/3D models and cleanup")


if __name__ == "__main__":
    main()
