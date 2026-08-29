import json
from pathlib import Path
from collections import Counter
from statistics import mean, median


INPUT_FILE = Path("data/output/research_papers_enriched.json")
OUTPUT_FILE = Path("data/output/research_papers_analysis.json")


def main():
    print("=" * 80)
    print("RESEARCH PAPER ANALYTICS")
    print("=" * 80)

    if not INPUT_FILE.exists():
        print(f"ERROR: Input file not found: {INPUT_FILE}")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        papers = json.load(f)

    print(f"Input records: {len(papers)}")
    print()

    # ------------------------------------------------------------------
    # GitHub statistics
    # ------------------------------------------------------------------

    stars = [
        x.get("github_stars", 0) or 0
        for x in papers
    ]

    github_stats = {
        "total_stars": sum(stars),
        "average_stars": round(mean(stars), 2) if stars else 0,
        "median_stars": median(stars) if stars else 0,
        "zero_star_repositories": sum(1 for s in stars if s == 0),
        "repositories_with_stars": sum(1 for s in stars if s > 0),
    }

    # ------------------------------------------------------------------
    # Category statistics
    # ------------------------------------------------------------------

    primary_categories = Counter(
        x.get("primary_category")
        for x in papers
        if x.get("primary_category")
    )

    all_categories = Counter()

    for paper in papers:
        for category in paper.get("categories", []):
            all_categories[category] += 1

    # ------------------------------------------------------------------
    # Publication statistics
    # ------------------------------------------------------------------

    publication_dates = [
        x.get("published_date")
        for x in papers
        if x.get("published_date")
    ]

    # ------------------------------------------------------------------
    # Top repositories
    # ------------------------------------------------------------------

    top_repositories = sorted(
        papers,
        key=lambda x: x.get("github_stars", 0) or 0,
        reverse=True
    )[:10]

    top_papers = []

    for paper in top_repositories:
        top_papers.append({
            "github_rank": paper.get("github_rank"),
            "title": paper.get("title"),
            "github_url": paper.get("github_url"),
            "github_stars": paper.get("github_stars", 0),
            "paper_url": paper.get("paper_url"),
            "primary_category": paper.get("primary_category")
        })

    # ------------------------------------------------------------------
    # Shared repositories
    # ------------------------------------------------------------------

    repo_usage = Counter(
        x.get("github_url")
        for x in papers
        if x.get("github_url")
    )

    shared_repositories = {
        repo: count
        for repo, count in repo_usage.items()
        if count > 1
    }

    # ------------------------------------------------------------------
    # Analysis output
    # ------------------------------------------------------------------

    analysis = {
        "record_count": len(papers),

        "github_statistics": github_stats,

        "primary_category_distribution": dict(
            primary_categories.most_common()
        ),

        "all_category_distribution": dict(
            all_categories.most_common()
        ),

        "publication_statistics": {
            "records_with_dates": len(publication_dates),
            "earliest_publication": min(publication_dates)
            if publication_dates else None,
            "latest_publication": max(publication_dates)
            if publication_dates else None
        },

        "top_10_repositories": top_papers,

        "shared_repositories": shared_repositories,

        "data_quality": {
            "records_with_abstract": sum(
                1 for x in papers if x.get("abstract")
            ),
            "records_with_categories": sum(
                1 for x in papers if x.get("categories")
            ),
            "records_with_primary_category": sum(
                1 for x in papers if x.get("primary_category")
            ),
            "records_with_github": sum(
                1 for x in papers if x.get("github_url")
            ),
            "verified_github": sum(
                1 for x in papers if x.get("github_verified")
            )
        }
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(
            analysis,
            f,
            ensure_ascii=False,
            indent=2
        )

    # ------------------------------------------------------------------
    # Console report
    # ------------------------------------------------------------------

    print("GITHUB STATISTICS")
    print("-" * 80)
    print(f"Total stars:              {github_stats['total_stars']}")
    print(f"Average stars:            {github_stats['average_stars']}")
    print(f"Median stars:             {github_stats['median_stars']}")
    print(f"Zero-star repositories:   {github_stats['zero_star_repositories']}")
    print()

    print("PRIMARY CATEGORIES")
    print("-" * 80)

    for category, count in primary_categories.most_common():
        print(f"{category:<15} {count:>3}")

    print()

    print("TOP 10 REPOSITORIES")
    print("-" * 80)

    for paper in top_papers:
        print(
            f"{paper['github_rank']:>3}. "
            f"{paper['github_stars']:>6} stars | "
            f"{paper['title']}"
        )

    print()

    print("SHARED REPOSITORIES")
    print("-" * 80)

    if shared_repositories:
        for repo, count in shared_repositories.items():
            print(f"{count} papers | {repo}")
    else:
        print("None")

    print()

    print("DATA QUALITY")
    print("-" * 80)

    for key, value in analysis["data_quality"].items():
        print(f"{key:<35} {value}")

    print()
    print("=" * 80)
    print(f"Created: {OUTPUT_FILE}")
    print("=" * 80)


if __name__ == "__main__":
    main()