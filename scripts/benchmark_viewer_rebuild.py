"""Seeded full GUI rebuild timings; run without concurrent heavy work."""
import argparse
import json
from pathlib import Path

from alg_graphs.benchmarks import Workload, benchmark_rebuild, environment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nodes", type=int, default=1000)
    parser.add_argument("--dimensions", nargs="+", type=int, default=[2, 3])
    parser.add_argument("--callback-work", nargs="+", type=int, default=[0, 32])
    parser.add_argument("--repetitions", type=int, default=7)
    parser.add_argument("--revision", default="unspecified")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = [benchmark_rebuild(Workload(nodes=args.nodes, dimension=dim),
                                args.repetitions, work)
               for dim in args.dimensions for work in args.callback_work]
    report = dict(revision=args.revision, environment=environment(), measurements=results)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for result in results:
        print(result["workload"]["dimension"], result["callback_work"],
              result["edge_width_calls"], result["timings"]["p50_ms"], result["timings"]["p95_ms"])


if __name__ == "__main__":
    main()
