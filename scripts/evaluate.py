import json
from pathlib import Path

from app.evaluation import run_evaluation


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    results = run_evaluation(ROOT)
    print(json.dumps(results, indent=2))
    output = ROOT / "storage" / "evaluation-results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote evaluation results to {output}")


if __name__ == "__main__":
    main()
