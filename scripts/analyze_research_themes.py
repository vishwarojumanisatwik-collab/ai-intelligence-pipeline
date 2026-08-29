import json
import re
from pathlib import Path
from collections import Counter
from itertools import combinations


INPUT_FILE = Path("data/output/research_papers_enriched.json")
OUTPUT_FILE = Path("data/output/research_papers_themes.json")


# ================================================================
# REGEX-BASED RESEARCH THEME DEFINITIONS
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


# ================================================================
# COMPILE REGEX ONCE
# ================================================================

COMPILED_THEMES = {
    theme: re.compile(
        "|".join(patterns),
        flags=re.IGNORECASE
    )
    for theme, patterns in THEMES.items()
}


def normalize(text):
    """
    Normalize text before regex matching.
    """
    if not text:
        return ""

    text = str(text).lower()

    # Normalize Unicode-style hyphens
    text = re.sub(r"[\u2010-\u2015]", "-", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def detect_themes(text):
    """
    Return all themes matched by the regex rules.
    """
    matched = []

    for theme, pattern in COMPILED_THEMES.items():

        if pattern.search(text):
            matched.append(theme)

    return matched


def main():

    print("=" * 80)
    print("RESEARCH THEME ANALYSIS")
    print("=" * 80)

    if not INPUT_FILE.exists():
        print(f"ERROR: Input file not found: {INPUT_FILE}")
        return

    with open(
        INPUT_FILE,
        "r",
        encoding="utf-8"
    ) as f:
        papers = json.load(f)

    print(f"Input records: {len(papers)}")
    print()

    theme_counts = Counter()
    theme_papers = {
        theme: []
        for theme in THEMES
    }

    # ============================================================
    # DETECT THEMES
    # ============================================================

    for paper in papers:

        title = paper.get("title", "") or ""
        abstract = paper.get("abstract", "") or ""

        text = normalize(
            f"{title} {abstract}"
        )

        matched_themes = detect_themes(text)

        paper["research_themes"] = matched_themes

        for theme in matched_themes:

            theme_counts[theme] += 1

            theme_papers[theme].append({
                "title": paper.get("title"),
                "github_stars": (
                    paper.get("github_stars", 0) or 0
                ),
                "github_rank": paper.get(
                    "github_rank"
                ),
                "primary_category": paper.get(
                    "primary_category"
                )
            })

    # ============================================================
    # THEME STATISTICS
    # ============================================================

    theme_statistics = []

    for theme, count in theme_counts.most_common():

        papers_for_theme = theme_papers[theme]

        stars = [
            int(x["github_stars"])
            for x in papers_for_theme
        ]

        theme_statistics.append({
            "theme": theme,
            "paper_count": count,
            "percentage": round(
                count / len(papers) * 100,
                2
            ) if papers else 0,
            "total_github_stars": sum(stars),
            "average_github_stars": round(
                sum(stars) / len(stars),
                2
            ) if stars else 0
        })

    # ============================================================
    # TOP PAPERS BY THEME
    # ============================================================

    top_by_theme = {}

    for theme in THEMES:

        top_by_theme[theme] = sorted(
            theme_papers[theme],
            key=lambda x: int(
                x["github_stars"]
            ),
            reverse=True
        )[:5]

    # ============================================================
    # THEME COMBINATIONS
    # ============================================================

    combinations_count = Counter()

    for paper in papers:

        themes = sorted(
            set(
                paper.get(
                    "research_themes",
                    []
                )
            )
        )

        for pair in combinations(
            themes,
            2
        ):
            combinations_count[
                f"{pair[0]} + {pair[1]}"
            ] += 1

    # ============================================================
    # OUTPUT
    # ============================================================

    output = {
        "record_count": len(papers),

        "theme_statistics": theme_statistics,

        "theme_combinations": [
            {
                "combination": combination,
                "paper_count": count
            }
            for combination, count
            in combinations_count.most_common()
        ],

        "top_papers_by_theme": top_by_theme,

        "papers": papers
    }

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
            output,
            f,
            ensure_ascii=False,
            indent=2
        )

    # ============================================================
    # CONSOLE REPORT
    # ============================================================

    print("RESEARCH THEMES")
    print("-" * 80)

    for item in theme_statistics:

        print(
            f"{item['theme']:<30}"
            f"{item['paper_count']:>3} papers "
            f"({item['percentage']:>5}%)"
        )

    print()

    print("TOP THEME COMBINATIONS")
    print("-" * 80)

    for item in output[
        "theme_combinations"
    ][:15]:

        print(
            f"{item['paper_count']:>3} | "
            f"{item['combination']}"
        )

    print()

    print("=" * 80)
    print(f"Created: {OUTPUT_FILE}")
    print("=" * 80)


if __name__ == "__main__":
    main()