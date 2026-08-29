import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INTELLIGENCE_FILE = (
    PROJECT_ROOT /
    "data" /
    "output" /
    "research_intelligence.json"
)

ENRICHED_FILE = (
    PROJECT_ROOT /
    "data" /
    "output" /
    "research_papers_enriched.json"
)

ANALYSIS_FILE = (
    PROJECT_ROOT /
    "data" /
    "output" /
    "research_papers_analysis.json"
)

THEMES_FILE = (
    PROJECT_ROOT /
    "data" /
    "output" /
    "research_papers_themes.json"
)


def load_json(path):
    assert path.exists(), f"Missing output file: {path}"

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def test_research_intelligence_file_exists():
    assert INTELLIGENCE_FILE.exists()


def test_dataset_contains_expected_records():
    data = load_json(INTELLIGENCE_FILE)

    assert data["dataset"]["records"] == 112
    assert len(data["papers"]) == 112


def test_all_papers_have_required_research_score():
    data = load_json(INTELLIGENCE_FILE)

    papers = data["papers"]

    assert len(papers) == 112

    for paper in papers:
        assert "research_score" in paper

        score = paper["research_score"]

        assert isinstance(score, (int, float))
        assert 0 <= score <= 100


def test_top_papers_are_generated():
    data = load_json(INTELLIGENCE_FILE)

    top_papers = data["top_papers"]

    assert len(top_papers) == 25

    for index, paper in enumerate(top_papers, start=1):
        assert paper["rank"] == index
        assert paper.get("title")
        assert "research_score" in paper


def test_theme_distribution_is_generated():
    data = load_json(INTELLIGENCE_FILE)

    themes = data["theme_distribution"]

    assert len(themes) > 0

    for theme in themes:
        assert theme.get("theme")
        assert isinstance(theme.get("papers"), int)
        assert isinstance(theme.get("percentage"), (int, float))

        assert theme["papers"] >= 0
        assert 0 <= theme["percentage"] <= 100


def test_theme_combinations_are_generated():
    data = load_json(INTELLIGENCE_FILE)

    combinations = data["top_theme_combinations"]

    assert len(combinations) > 0

    for item in combinations:
        assert item.get("combination")
        assert isinstance(item.get("papers"), int)
        assert item["papers"] > 0


def test_research_opportunities_are_valid():
    data = load_json(INTELLIGENCE_FILE)

    opportunities = data["research_opportunities"]

    assert len(opportunities) > 0

    for opportunity in opportunities:
        assert opportunity.get("theme")
        assert isinstance(opportunity.get("papers"), int)
        assert isinstance(
            opportunity.get("percentage"),
            (int, float)
        )
        assert opportunity.get("reason")


def test_enriched_dataset_is_complete():
    data = load_json(ENRICHED_FILE)

    assert isinstance(data, list)
    assert len(data) == 112

    for paper in data:
        assert paper.get("title")
        assert paper.get("abstract")
        assert paper.get("primary_category") is not None


def test_analysis_output_is_complete():
    data = load_json(ANALYSIS_FILE)

    assert data["record_count"] == 112

    assert "github_statistics" in data
    assert "category_distribution" in data


def test_analysis_output_is_complete():
    data = load_json(ANALYSIS_FILE)

    assert data["record_count"] == 112

    assert "github_statistics" in data
    assert "all_category_distribution" in data

    assert isinstance(
        data["all_category_distribution"],
        dict
    )

    assert len(data["all_category_distribution"]) > 0


def test_research_scores_are_sorted():
    data = load_json(INTELLIGENCE_FILE)

    scores = [
        paper["research_score"]
        for paper in data["papers"]
    ]

    assert scores == sorted(scores, reverse=True)


def test_github_statistics_are_consistent():
    data = load_json(INTELLIGENCE_FILE)

    dataset = data["dataset"]

    assert dataset["records"] == 112

    assert dataset["total_github_stars"] >= 0
    assert dataset["zero_star_repositories"] >= 0
    assert (
        dataset["zero_star_repositories"]
        <= dataset["records"]
    )


def test_github_verification_is_complete():
    data = load_json(INTELLIGENCE_FILE)

    dataset = data["dataset"]

    assert dataset["verified_github"] == 112