"""Generate public-safe portfolio outputs from a built-in sample idea."""

from __future__ import annotations

import csv
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from modules.report_builder import build_markdown_report, interpret_dimension_score  # noqa: E402
from modules.sample_data import SAMPLE_IDEAS  # noqa: E402
from modules.scoring import IdeaInput, score_idea  # noqa: E402


OUTPUT_DIR = PROJECT_ROOT / "portfolio" / "sample_outputs"


def main() -> None:
    """Write deterministic Markdown and CSV examples with no private data."""

    idea = IdeaInput(**SAMPLE_IDEAS[3])  # AI 作品集项目评分器
    result = score_idea(idea)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    markdown_path = OUTPUT_DIR / "sample_idea_report.md"
    markdown_path.write_text(build_markdown_report(idea, result), encoding="utf-8")

    csv_path = OUTPUT_DIR / "sample_idea_score.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "idea_name",
                "total_score",
                "opportunity_level",
                "risk_level",
                "risk_penalty",
                "dimension",
                "dimension_score",
                "interpretation",
            ],
        )
        writer.writeheader()
        for dimension, score in result.dimension_scores.items():
            writer.writerow(
                {
                    "idea_name": idea.idea_name,
                    "total_score": result.total_score,
                    "opportunity_level": result.opportunity_level,
                    "risk_level": result.risk_level,
                    "risk_penalty": result.risk_penalty,
                    "dimension": dimension,
                    "dimension_score": score,
                    "interpretation": interpret_dimension_score(dimension, score),
                }
            )

    print(f"Generated: {markdown_path.relative_to(PROJECT_ROOT)}")
    print(f"Generated: {csv_path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
