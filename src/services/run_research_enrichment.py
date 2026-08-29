import asyncio
import json
import logging
from pathlib import Path

import aiohttp

from src.services.github_discovery import process_paper


INPUT_FILE = Path("data/output/research_papers.json")
OUTPUT_FILE = Path("data/output/research_papers_final.json")

# Start conservatively.
# We can increase this after confirming stability.
CONCURRENCY = 5


logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)

logger = logging.getLogger(__name__)


async def process_with_semaphore(
    session: aiohttp.ClientSession,
    paper: dict,
    semaphore: asyncio.Semaphore,
) -> dict:

    async with semaphore:

        try:
            return await process_paper(
                session,
                paper,
            )

        except Exception as exc:

            logger.error(
                "Failed paper: %s | %s",
                paper.get("paper_url"),
                exc,
            )

            # VERY IMPORTANT:
            # Never invent GitHub information after an error.
            result = dict(paper)

            result["github_url"] = None
            result["github_stars"] = None
            result["github_source"] = (
                "NO_VERIFIED_REPOSITORY"
            )
            result["github_verified"] = False

            return result


async def main():

    print("=" * 70)
    print("RESEARCH PAPER → GITHUB ENRICHMENT")
    print("=" * 70)

    if not INPUT_FILE.exists():

        raise FileNotFoundError(
            f"Input file does not exist: {INPUT_FILE}"
        )

    # --------------------------------------------------
    # Load the 1,000 real ArXiv records
    # --------------------------------------------------

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:

        papers = json.load(file)

    print(
        f"Input papers: {len(papers)}"
    )

    # --------------------------------------------------
    # Validate input count
    # --------------------------------------------------

    if len(papers) == 0:

        raise ValueError(
            "Input file contains zero papers."
        )

    # --------------------------------------------------
    # Shared HTTP session
    # --------------------------------------------------

    timeout = aiohttp.ClientTimeout(
        total=30
    )

    connector = aiohttp.TCPConnector(
        limit=20,
        limit_per_host=5,
    )

    semaphore = asyncio.Semaphore(
        CONCURRENCY
    )

    results = []

    async with aiohttp.ClientSession(
        timeout=timeout,
        connector=connector,
    ) as session:

        tasks = [
            process_with_semaphore(
                session,
                paper,
                semaphore,
            )
            for paper in papers
        ]

        completed = 0

        for task in asyncio.as_completed(tasks):

            result = await task

            results.append(result)

            completed += 1

            if completed % 25 == 0:

                print(
                    f"[PROGRESS] "
                    f"{completed}/{len(papers)}"
                )

    # --------------------------------------------------
    # Deterministic ordering
    # --------------------------------------------------

    results.sort(
        key=lambda x: x.get(
            "paper_url",
            "",
        )
    )

    # --------------------------------------------------
    # Save output
    # --------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False,
        )

    # --------------------------------------------------
    # Quality statistics
    # --------------------------------------------------

    verified = sum(
        x.get("github_verified") is True
        for x in results
    )

    with_github = sum(
        bool(x.get("github_url"))
        for x in results
    )

    without_github = sum(
        not x.get("github_url")
        for x in results
    )

    unique_urls = len(
        {
            x.get("paper_url")
            for x in results
        }
    )

    print()
    print("=" * 70)
    print("ENRICHMENT COMPLETE")
    print("=" * 70)

    print(
        f"Input papers:              {len(papers)}"
    )

    print(
        f"Output papers:             {len(results)}"
    )

    print(
        f"Unique paper URLs:         {unique_urls}"
    )

    print(
        f"Verified GitHub repos:     {verified}"
    )

    print(
        f"Papers with GitHub:        {with_github}"
    )

    print(
        f"Papers without GitHub:     {without_github}"
    )

    print(
        f"Output file:               {OUTPUT_FILE}"
    )

    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())