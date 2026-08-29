import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

SCRIPTS = ROOT / "scripts"
SERVICES = ROOT / "src" / "services"


STEPS = [
    (
        "Discover GitHub repositories",
        SERVICES / "github_discovery.py"
    ),
    (
        "Rank GitHub repositories",
        SCRIPTS / "rank_github_repos.py"
    ),
    (
        "Validate GitHub repository data",
        SCRIPTS / "validate_github_repos.py"
    ),
    (
        "Enrich research papers",
        SCRIPTS / "enrich_research_papers.py"
    ),
    (
        "Analyze research papers",
        SCRIPTS / "analyze_research_papers.py"
    ),
    (
        "Analyze research themes",
        SCRIPTS / "analyze_research_themes.py"
    ),
    (
        "Build research intelligence",
        SCRIPTS / "build_research_intelligence.py"
    ),
]


EXPECTED_RECORDS = 1000
EXPECTED_TOP_PAPERS = 25


def run_step(description, script_path):
    print()
    print("=" * 80)
    print(description.upper())
    print("=" * 80)
    print(f"Running: {script_path}")
    print()

    if not script_path.exists():
        print(f"ERROR: Script not found: {script_path}")
        return False

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=ROOT
    )

    if result.returncode != 0:
        print()
        print(
            f"ERROR: {script_path.name} "
            f"failed with exit code {result.returncode}"
        )
        return False

    print()
    print(f"[OK] {description} completed")

    return True


def final_validation():
    print()
    print("=" * 80)
    print("FINAL PIPELINE VALIDATION")
    print("=" * 80)

    output = (
        ROOT
        / "data"
        / "output"
        / "research_intelligence.json"
    )

    if not output.exists():
        print(f"ERROR: Missing final output: {output}")
        return False

    try:
        with open(
            output,
            "r",
            encoding="utf-8"
        ) as f:
            data = json.load(f)

    except Exception as exc:
        print(f"ERROR: Could not read final output: {exc}")
        return False

    errors = []

    # --------------------------------------------------
    # Validate top-level structure
    # --------------------------------------------------

    if not isinstance(data, dict):
        errors.append(
            f"Final output must be a JSON object, "
            f"got {type(data).__name__}"
        )
        print_validation_errors(errors)
        return False

    if "dataset" not in data:
        errors.append("Missing 'dataset' section.")

    if "papers" not in data:
        errors.append("Missing 'papers' section.")

    if "top_papers" not in data:
        errors.append("Missing 'top_papers' section.")

    if errors:
        print_validation_errors(errors)
        return False

    # --------------------------------------------------
    # Extract sections safely
    # --------------------------------------------------

    dataset = data["dataset"]
    papers = data["papers"]
    top_papers = data["top_papers"]

    if not isinstance(dataset, dict):
        errors.append(
            "'dataset' must be a JSON object."
        )

    if not isinstance(papers, list):
        errors.append(
            "'papers' must be a JSON array."
        )

    if not isinstance(top_papers, list):
        errors.append(
            "'top_papers' must be a JSON array."
        )

    if errors:
        print_validation_errors(errors)
        return False

    # --------------------------------------------------
    # Validate dataset record count
    # --------------------------------------------------

    dataset_records = dataset.get("records")

    if dataset_records != EXPECTED_RECORDS:
        errors.append(
            f"dataset.records = {dataset_records}, "
            f"expected {EXPECTED_RECORDS}"
        )

    # --------------------------------------------------
    # Validate paper count
    # --------------------------------------------------

    if len(papers) != EXPECTED_RECORDS:
        errors.append(
            f"papers contains {len(papers)} records, "
            f"expected {EXPECTED_RECORDS}"
        )

    # --------------------------------------------------
    # Validate top papers
    # --------------------------------------------------

    if len(top_papers) != EXPECTED_TOP_PAPERS:
        errors.append(
            f"top_papers contains {len(top_papers)} records, "
            f"expected {EXPECTED_TOP_PAPERS}"
        )

    # --------------------------------------------------
    # Validate research scores
    # --------------------------------------------------

    missing_scores = []
    invalid_scores = []

    for index, paper in enumerate(papers, start=1):

        if not isinstance(paper, dict):
            errors.append(
                f"Paper #{index} is not a JSON object."
            )
            continue

        if "research_score" not in paper:
            missing_scores.append(index)
            continue

        score = paper["research_score"]

        if not isinstance(score, (int, float)):
            invalid_scores.append(
                f"#{index}: non-numeric score={score!r}"
            )
            continue

        if not 0 <= score <= 100:
            invalid_scores.append(
                f"#{index}: score={score}"
            )

    if missing_scores:
        errors.append(
            f"{len(missing_scores)} papers are missing "
            f"'research_score'. "
            f"Examples: {missing_scores[:10]}"
        )

    if invalid_scores:
        errors.append(
            f"{len(invalid_scores)} papers have invalid "
            f"research_score values. "
            f"Examples: {invalid_scores[:10]}"
        )

    # --------------------------------------------------
    # Validate abstracts
    # --------------------------------------------------

    missing_abstracts = []

    for index, paper in enumerate(papers, start=1):

        if not isinstance(paper, dict):
            continue

        if not paper.get("abstract"):
            missing_abstracts.append(index)

    if missing_abstracts:
        errors.append(
            f"{len(missing_abstracts)} papers are missing "
            f"abstracts. "
            f"Examples: {missing_abstracts[:10]}"
        )

    # --------------------------------------------------
    # Validate primary categories
    # --------------------------------------------------

    missing_categories = []

    for index, paper in enumerate(papers, start=1):

        if not isinstance(paper, dict):
            continue

        if not paper.get("primary_category"):
            missing_categories.append(index)

    if missing_categories:
        errors.append(
            f"{len(missing_categories)} papers are missing "
            f"'primary_category'. "
            f"Examples: {missing_categories[:10]}"
        )

    # --------------------------------------------------
    # Validate unique paper URLs
    # --------------------------------------------------

    paper_urls = [
        paper.get("paper_url")
        for paper in papers
        if isinstance(paper, dict)
    ]

    unique_urls = len(
        {
            url
            for url in paper_urls
            if url
        }
    )

    if unique_urls != len(
        [url for url in paper_urls if url]
    ):
        errors.append(
            "Duplicate paper URLs detected."
        )

    # --------------------------------------------------
    # Validate GitHub data consistency
    # --------------------------------------------------

    verified_github = 0
    papers_with_github = 0

    for paper in papers:

        if not isinstance(paper, dict):
            continue

        if paper.get("github_url"):
            papers_with_github += 1

        if paper.get("github_verified") is True:
            verified_github += 1

    if verified_github > papers_with_github:
        errors.append(
            "github_verified count cannot exceed "
            "papers with GitHub URLs."
        )

    # --------------------------------------------------
    # Report validation errors
    # --------------------------------------------------

    if errors:
        print_validation_errors(errors)
        return False

    # --------------------------------------------------
    # Successful validation
    # --------------------------------------------------

    print()
    print("VALIDATION RESULTS")
    print("-" * 80)

    print(
        f"Records:                 {len(papers)}"
    )

    print(
        f"Papers with abstracts:   "
        f"{sum(bool(p.get('abstract')) for p in papers)}"
    )

    print(
        f"Papers with categories:  "
        f"{sum(bool(p.get('primary_category')) for p in papers)}"
    )

    print(
        f"Top papers:              {len(top_papers)}"
    )

    print(
        f"Research scores:         "
        f"{sum('research_score' in p for p in papers)}/{len(papers)}"
    )

    print(
        f"Unique paper URLs:       {unique_urls}"
    )

    print(
        f"Papers with GitHub:      {papers_with_github}"
    )

    print(
        f"Verified GitHub repos:   {verified_github}"
    )

    print()
    print("[OK] FINAL PIPELINE VALIDATION PASSED")

    return True


def print_validation_errors(errors):
    print()
    print("=" * 80)
    print("FINAL VALIDATION ERRORS")
    print("=" * 80)

    for number, error in enumerate(errors, start=1):
        print(f"{number}. {error}")

    print()
    print(
        "The pipeline generated the output files, "
        "but one or more validation checks failed."
    )


def main():
    print("=" * 80)
    print("AI RESEARCH INTELLIGENCE PIPELINE")
    print("=" * 80)
    print()
    print(f"Project root: {ROOT}")
    print(f"Python:       {sys.executable}")
    print(
        f"Expected research records: {EXPECTED_RECORDS}"
    )

    for description, script_path in STEPS:

        if not run_step(
            description,
            script_path
        ):
            print()
            print("=" * 80)
            print("PIPELINE FAILED")
            print("=" * 80)
            sys.exit(1)

    if not final_validation():

        print()
        print("=" * 80)
        print("PIPELINE FAILED FINAL VALIDATION")
        print("=" * 80)

        sys.exit(1)

    print()
    print("=" * 80)
    print("PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 80)
    print()
    print("Final output:")
    print(
        "  data/output/research_intelligence.json"
    )
    print()


if __name__ == "__main__":
    main()