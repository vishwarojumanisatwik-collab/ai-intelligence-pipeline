import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from src.services.github_discovery import discover_github_for_paper


INPUT_FILE = Path("data/output/research_papers.json")
OUTPUT_FILE = Path("data/output/research_papers_final.json")

CONCURRENCY = 5


logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


def normalize_arxiv_url(url: str) -> str:
    """
    Convert ArXiv HTTP URLs to canonical HTTPS URLs.
    """
    if not url:
        return url

    url = url.strip()

    if url.startswith("http://arxiv.org/"):
        return "https://arxiv.org/" + url[len("http://arxiv.org/"):]

    return url


async def enrich_one(paper: dict, semaphore: asyncio.Semaphore) -> dict:
    """
    Enrich one research paper with a verified GitHub repository.
    """

    async with semaphore:

        result = paper.copy()

        # Normalize ArXiv URL.
        result["paper_url"] = normalize_arxiv_url(
            result.get("paper_url")
        )

        try:
            verified = await discover_github_for_paper(
                result["paper_url"]
            )

            if verified:
                result["github_url"] = verified.get("github_url")
                result["github_stars"] = verified.get("github_stars")
                result["github_source"] = verified.get(
                    "github_source",
                    "NO_VERIFIED_REPOSITORY"
                )
                result["github_verified"] = verified.get(
                    "github_verified",
                    False
                )
            else:
                result["github_url"] = None
                result["github_stars"] = None
                result["github_source"] = "NO_VERIFIED_REPOSITORY"
                result["github_verified"] = False

        except Exception as exc:
            logger.error(
                "GitHub discovery failed for %s: %s",
                result.get("paper_url"),
                exc
            )

            # Fail safely. Never invent data.
            result["github_url"] = None
            result["github_stars"] = None
            result["github_source"] = "NO_VERIFIED_REPOSITORY"
            result["github_verified"] = False

        return result


async def main():
    logger.info("=" * 70)
    logger.info("RESEARCH PAPER GITHUB ENRICHMENT")
    logger.info("=" * 70)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        papers = json.load(file)

    logger.info("Input papers: %d", len(papers))

    semaphore = asyncio.Semaphore(CONCURRENCY)

    tasks = [
        enrich_one(paper, semaphore)
        for paper in papers
    ]

    results = []

    for index, task in enumerate(
        asyncio.as_completed(tasks),
        start=1
    ):
        result = await task
        results.append(result)

        if index % 25 == 0:
            logger.info(
                "Processed %d/%d papers",
                index,
                len(papers)
            )

    # Sort deterministically by paper URL.
    results.sort(
        key=lambda x: x.get("paper_url", "")
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False
        )

    verified_count = sum(
        x.get("github_verified") is True
        for x in results
    )

    github_count = sum(
        bool(x.get("github_url"))
        for x in results
    )

    logger.info("=" * 70)
    logger.info("ENRICHMENT COMPLETE")
    logger.info("=" * 70)

    logger.info(
        "Total papers: %d",
        len(results)
    )

    logger.info(
        "Verified GitHub repositories: %d",
        verified_count
    )

    logger.info(
        "Papers with GitHub: %d",
        github_count
    )

    logger.info(
        "Papers without GitHub: %d",
        len(results) - github_count
    )

    logger.info(
        "Output: %s",
        OUTPUT_FILE
    )


if __name__ == "__main__":
    asyncio.run(main())