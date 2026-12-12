"""Compare evaluation runs saved by search.py.

Reads data/eval/results/recall_<run>.csv for each run you name, and prints
three metrics for every strategy x mode, with one column per run:

  recall@1  share of questions where the FIRST result is correct
  recall@5  share of questions where a correct result is in the top 5
  MRR       mean reciprocal rank: 1/rank of the first correct result, averaged
            (rank 1 = 1.0, rank 2 = 0.5, ... rank 5 = 0.2, not found = 0)

Usage (from the project root):
  uv run scripts/report.py baseline-v2
  uv run scripts/report.py baseline-v2 synonyms rerank

Why (decision 8 in documentation/decision.md):
  - recall@5 reached 97-100% in baseline-v2, so it no longer separates the
    chunking strategies. recall@1 and MRR also reward putting the right chunk
    first, which matters because the model reads chunks in order.
  - Each experiment (synonyms, reranking, OCR) needs runs compared side by side.
  - search.py runs the searches (Azure calls, which cost time and money).
    report.py only reads the saved CSVs, so analysis is free and repeatable.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "data/eval/results"
STRATEGIES = ["fixed", "recursive", "heading"]
MODES = ["keyword", "vector", "hybrid"]


def load_run(name: str) -> list[dict]:
    path = RESULTS_DIR / f"recall_{name}.csv"
    if not path.exists():
        raise SystemExit(f"No results for run '{name}' (expected {path.relative_to(ROOT)})")
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def metrics(rows: list[dict], strategy: str, mode: str) -> dict[str, float]:
    ranks = [int(r["rank"]) if r["rank"] else None
             for r in rows if r["strategy"] == strategy and r["mode"] == mode]
    n = len(ranks)
    return {
        "recall@1": sum(1 for r in ranks if r == 1) / n,
        "recall@5": sum(1 for r in ranks if r is not None) / n,
        "MRR": sum(1 / r for r in ranks if r is not None) / n,
    }


def main() -> None:
    runs = sys.argv[1:]
    if not runs:
        raise SystemExit(__doc__)
    data = {name: load_run(name) for name in runs}

    counts = {name: len({r["question_id"] for r in rows}) for name, rows in data.items()}
    print("Questions per run: " + ", ".join(f"{n} = {c}" for n, c in counts.items()))
    if len(set(counts.values())) > 1:
        print("WARNING: runs use different question sets, so they are not directly comparable")

    for metric in ["recall@1", "recall@5", "MRR"]:
        print(f"\n{metric}")
        print(f"{'strategy':<11}{'mode':<9}" + "".join(f"{name:>14}" for name in runs))
        for strategy in STRATEGIES:
            for mode in MODES:
                line = f"{strategy:<11}{mode:<9}"
                for name in runs:
                    value = metrics(data[name], strategy, mode)[metric]
                    line += f"{value:>14.0%}" if metric != "MRR" else f"{value:>14.3f}"
                print(line)


if __name__ == "__main__":
    main()
