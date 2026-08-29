import json
import math
import re
from collections import Counter
from pathlib import Path
from itertools import combinations


INPUT_FILE = Path(
    "data/output/research_papers_enriched.json"
)

OUTPUT_FILE = Path(
    "data/output/research_intelligence.json"
)


# ================================================================
# REGEX THEME DEFINITIONS
# ================================================================

THEMES = {
    "AI Agents": [
        r"\bagents?\b",
        r"\bagentic\b",
        r"\bautonomous agents?\b",
        r"\bmulti[-\s]?agents?\b",
        r"\bllm[-\s]?agents?\b",
        r"\bagentic systems?\b",
        r"\bagentic search\b",
        r"\bagency\b",
    ],

    "LLM": [
        r"\bllms?\b",
        r"\blarge language models?\b",
        r"\blanguage models?\b",
        r"\btransformers?\b",
        r"\bfoundation models?\b",
    ],

    "RAG": [
        r"\brag\b",
        r"\bretrieval[-\s]?augmented generation\b",
        r"\bretrieval augmented\b",
        r"\bretrieval[-\s]?augmented\b",
        r"\bretrieval[-\s]?based generation\b",
        r"\bretrieval systems?\b",
    ],

    "Reasoning": [
        r"\breasoning\b",
        r"\bchain[-\s]?of[-\s]?thought\b",
        r"\bmathematical reasoning\b",
        r"\blogical reasoning\b",
        r"\bcommonsense reasoning\b",
        r"\bmultistep reasoning\b",
        r"\btest[-\s]?time reasoning\b",
    ],

    "Reinforcement Learning": [
        r"\breinforcement learning\b",
        r"\breinforcement[-\s]?learning\b",
        r"\bpolicy optimization\b",
        r"\bpolicy gradient\b",
        r"\breward[-\s]?(?:based|model|learning|optimization)\b",
        r"\brlhf\b",
        r"\brlvr\b",
        r"\bgrpo\b",
        r"\bppo\b",
        r"\bsrpo\b",
        r"\bdeep reinforcement learning\b",
    ],

    "Multimodal": [
        r"\bmultimodal\b",
        r"\bvision[-\s]?language\b",
        r"\bvlms?\b",
        r"\bvisual[-\s]?language\b",
        r"\baudio[-\s]?visual\b",
        r"\bvision[-\s]?language models?\b",
    ],

    "Computer Vision": [
        r"\bcomputer vision\b",
        r"\bimage classification\b",
        r"\bimage recognition\b",
        r"\bimage generation\b",
        r"\bobject detection\b",
        r"\bobject tracking\b",
        r"\bsegmentation\b",
        r"\bvisual perception\b",
        r"\bvideo understanding\b",
        r"\bvideo generation\b",
        r"\bvisual reasoning\b",
        r"\bvision models?\b",
        r"\bvisual\b",
    ],

    "Model Efficiency": [
        r"\befficient\b",
        r"\befficiency\b",
        r"\bmodel compression\b",
        r"\bcompression\b",
        r"\bpruning\b",
        r"\bquantization\b",
        r"\bdistillation\b",
        r"\binference optimization\b",
        r"\binference efficiency\b",
        r"\btest[-\s]?time scaling\b",
        r"\bparameter[-\s]?efficient\b",
        r"\bpeft\b",
        r"\blora\b",
        r"\bqlora\b",
    ],

    "Security & Safety": [
        r"\bsecurity\b",
        r"\bsafety\b",
        r"\bcybersecurity\b",
        r"\bprompt injection\b",
        r"\bprompt attacks?\b",
        r"\bdata poisoning\b",
        r"\bknowledge poisoning\b",
        r"\bpoisoning\b",
        r"\bvulnerabilit(?:y|ies)\b",
        r"\battack(?:s|ed|ing)?\b",
        r"\bdefen[cs]e\b",
        r"\bdefensive\b",
        r"\balignment\b",
        r"\btrustworthy\b",
        r"\brobustness\b",
    ],

    "Memory": [
        r"\bmemory\b",
        r"\blong[-\s]?term memory\b",
        r"\bworking memory\b",
        r"\bepisodic memory\b",
        r"\bmemory governance\b",
        r"\bexternal memory\b",
        r"\bagent memory\b",
    ],

    "Evaluation & Benchmarking": [
        r"\bevaluation\b",
        r"\bevaluating\b",
        r"\bevaluate\b",
        r"\bbenchmark(?:s|ing)?\b",
        r"\baudit(?:s|ed|ing)?\b",
        r"\bevaluation framework\b",
        r"\bevaluation dataset\b",
        r"\btest suite\b",
        r"\bempirical study\b",
    ],

    "Knowledge": [
        r"\bknowledge\b",
        r"\bknowledge editing\b",
        r"\bknowledge retrieval\b",
        r"\bknowledge base\b",
        r"\bknowledge graph\b",
        r"\bworld knowledge\b",
        r"\bknowledge representation\b",
    ],

    "Robotics": [
        r"\brobots?\b",
        r"\brobotics\b",
        r"\brobotic\b",
        r"\bautonomous driving\b",
        r"\bautonomous vehicle\b",
        r"\bmanipulation\b",
        r"\bembodied ai\b",
        r"\bembodied intelligence\b",
    ],
}


COMPILED_THEMES = {
    theme: re.compile(
        "|".join(patterns),
        flags=re.IGNORECASE
    )
    for theme, patterns in THEMES.items()
}


# ================================================================
# HELPERS
# ================================================================

def load_json(path):
    with open(
        path,
        "r",
        encoding="utf-8"
    ) as f:
        return json.load(f)


def normalize(text):
    if not text:
        return ""

    text = str(text).lower()

    text = re.sub(
        r"[\u2010-\u2015]",
        "-",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def detect_themes(text):
    return [
        theme
        for theme, pattern
        in COMPILED_THEMES.items()
        if pattern.search(text)
    ]


def normalize_value(
    value,
    minimum,
    maximum
):
    if maximum == minimum:
        return 0.0

    return (
        value - minimum
    ) / (
        maximum - minimum
    )


def log_normalize(
    value,
    maximum
):
    if maximum <= 0:
        return 0.0

    return (
        math.log1p(value)
        / math.log1p(maximum)
    )


# ================================================================
# BUILD INTELLIGENCE
# ================================================================

def build_intelligence(papers):

    stars = [
        max(
            0,
            int(
                p.get(
                    "github_stars",
                    0
                ) or 0
            )
        )
        for p in papers
    ]

    max_stars = (
        max(stars)
        if stars
        else 0
    )

    # ============================================================
    # CATEGORY STATISTICS
    # ============================================================

    category_counts = Counter(
        p.get("primary_category")
        for p in papers
        if p.get("primary_category")
    )

    # ============================================================
    # THEME DETECTION
    # ============================================================

    theme_counts = Counter()

    for paper in papers:

        text = normalize(
            f"{paper.get('title', '')} "
            f"{paper.get('abstract', '')}"
        )

        themes = detect_themes(text)

        paper["_detected_themes"] = themes

        for theme in themes:
            theme_counts[theme] += 1

    # ============================================================
    # SCORE PAPERS
    # ============================================================

    scored = []

    for paper in papers:

        star_count = max(
            0,
            int(
                paper.get(
                    "github_stars",
                    0
                ) or 0
            )
        )

        star_score = log_normalize(
            star_count,
            max_stars
        )

        # --------------------------------------------------------
        # Recency
        # --------------------------------------------------------

        recency_score = 0.0

        published = paper.get(
            "published_date",
            ""
        )

        if published:

            try:

                year = int(
                    published[:4]
                )

                recency_score = min(
                    1.0,
                    max(
                        0.0,
                        (year - 2024) / 2
                    )
                )

            except (
                ValueError,
                TypeError
            ):
                pass

        # --------------------------------------------------------
        # Metadata quality
        # --------------------------------------------------------

        abstract_score = (
            1.0
            if paper.get("abstract")
            else 0.0
        )

        github_score = (
            1.0
            if paper.get("github_verified")
            else 0.0
        )

        themes = paper.get(
            "_detected_themes",
            []
        )

        # --------------------------------------------------------
        # Theme breadth
        # --------------------------------------------------------

        theme_score = min(
            1.0,
            len(themes) / 5
        )

        # --------------------------------------------------------
        # Research score
        # --------------------------------------------------------

        research_score = (
            0.30 * star_score +
            0.25 * theme_score +
            0.20 * recency_score +
            0.15 * abstract_score +
            0.10 * github_score
        )

        record = dict(paper)

        record.pop(
            "_detected_themes",
            None
        )

        record["themes"] = themes

        record["research_score"] = round(
            research_score * 100,
            2
        )

        scored.append(record)

    scored.sort(
        key=lambda x: x[
            "research_score"
        ],
        reverse=True
    )

    # ============================================================
    # THEME COMBINATIONS
    # ============================================================

    combinations_count = Counter()

    for paper in scored:

        themes = sorted(
            set(
                paper.get(
                    "themes",
                    []
                )
            )
        )

        for pair in combinations(
            themes,
            2
        ):

            combinations_count[
                " + ".join(pair)
            ] += 1

    # ============================================================
    # THEME DISTRIBUTION
    # ============================================================

    total = len(papers)

    theme_distribution = []

    for theme, count in (
        theme_counts.most_common()
    ):

        percentage = (
            round(
                count / total * 100,
                2
            )
            if total
            else 0
        )

        theme_distribution.append({
            "theme": theme,
            "papers": count,
            "percentage": percentage
        })

    # ============================================================
    # RESEARCH OPPORTUNITIES
    # ============================================================

    opportunities = []

    for item in theme_distribution:

        if item["papers"] <= total * 0.15:

            opportunities.append({
                "theme": item["theme"],
                "papers": item["papers"],
                "percentage": item["percentage"],
                "reason":
                    "Relatively underrepresented "
                    "theme in this dataset"
            })

    # ============================================================
    # SHARED REPOSITORIES
    # ============================================================

    repo_papers = {}

    for paper in papers:

        repo = paper.get(
            "github_url"
        )

        if repo:

            repo_papers.setdefault(
                repo,
                []
            ).append(
                paper.get("title")
            )

    shared_repositories = [
        {
            "github_url": repo,
            "paper_count": len(titles),
            "papers": titles
        }

        for repo, titles
        in repo_papers.items()

        if len(titles) > 1
    ]

    # ============================================================
    # FINAL DOCUMENT
    # ============================================================

    result = {

        "schemaVersion": "1.0",

        "recordType":
            "RESEARCH_INTELLIGENCE",

        "dataset": {

            "records": len(papers),

            "records_with_abstracts":
                sum(
                    1
                    for p in papers
                    if p.get("abstract")
                ),

            "records_with_categories":
                sum(
                    1
                    for p in papers
                    if p.get("categories")
                ),

            "verified_github":
                sum(
                    1
                    for p in papers
                    if p.get("github_verified")
                ),

            "total_github_stars":
                sum(stars),

            "zero_star_repositories":
                sum(
                    1
                    for s in stars
                    if s == 0
                )
        },

        "category_distribution": [

            {
                "category": category,
                "papers": count,
                "percentage": round(
                    count / len(papers) * 100,
                    2
                )
            }

            for category, count
            in category_counts.most_common()
        ],

        "theme_distribution":
            theme_distribution,

        "top_theme_combinations": [

            {
                "combination": combo,
                "papers": count
            }

            for combo, count
            in combinations_count.most_common(20)
        ],

        "research_opportunities":
            opportunities,

        "shared_repositories":
            shared_repositories,

        "top_papers": [

            {
                "rank": index,

                "title":
                    paper.get("title"),

                "authors":
                    paper.get(
                        "authors",
                        []
                    ),

                "paper_url":
                    paper.get("paper_url"),

                "github_url":
                    paper.get("github_url"),

                "github_stars":
                    paper.get(
                        "github_stars",
                        0
                    ),

                "primary_category":
                    paper.get(
                        "primary_category"
                    ),

                "themes":
                    paper.get(
                        "themes",
                        []
                    ),

                "research_score":
                    paper.get(
                        "research_score"
                    )
            }

            for index, paper
            in enumerate(
                scored[:25],
                start=1
            )
        ],

        "papers":
            scored
    }

    return result


# ================================================================
# MAIN
# ================================================================

def main():

    print("=" * 80)
    print("RESEARCH INTELLIGENCE BUILDER")
    print("=" * 80)

    if not INPUT_FILE.exists():

        print(
            f"ERROR: Input file not found: "
            f"{INPUT_FILE}"
        )

        return

    papers = load_json(
        INPUT_FILE
    )

    print(
        f"Input records: {len(papers)}"
    )

    result = build_intelligence(
        papers
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            result,
            f,
            ensure_ascii=False,
            indent=2
        )

    # ============================================================
    # REPORT
    # ============================================================

    print()
    print("DATASET")
    print("-" * 80)

    print(
        f"Records:                 "
        f"{result['dataset']['records']}"
    )

    print(
        f"Total GitHub stars:      "
        f"{result['dataset']['total_github_stars']}"
    )

    print(
        f"Zero-star repositories:  "
        f"{result['dataset']['zero_star_repositories']}"
    )

    print()
    print("TOP 10 PAPERS")
    print("-" * 80)

    for paper in result[
        "top_papers"
    ][:10]:

        print(
            f"{paper['rank']:>2}. "
            f"{paper['research_score']:>6.2f} | "
            f"{paper['title']}"
        )

    print()
    print("TOP THEMES")
    print("-" * 80)

    for theme in result[
        "theme_distribution"
    ][:10]:

        print(
            f"{theme['theme']:<30} "
            f"{theme['papers']:>3} papers "
            f"({theme['percentage']}%)"
        )

    print()
    print("RESEARCH OPPORTUNITIES")
    print("-" * 80)

    for opportunity in result[
        "research_opportunities"
    ]:

        print(
            f"- {opportunity['theme']}: "
            f"{opportunity['papers']} papers "
            f"({opportunity['percentage']}%)"
        )

    print()
    print("=" * 80)

    print(
        f"Created: {OUTPUT_FILE}"
    )

    print("=" * 80)


if __name__ == "__main__":
    main()