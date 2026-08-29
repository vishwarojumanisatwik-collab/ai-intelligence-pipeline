import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

import aiohttp

from src.models.research_paper import ResearchPaper


ARXIV_API_URL = "https://export.arxiv.org/api/query"

PAGE_SIZE = 100
TARGET_PAPERS = 1000

OUTPUT_DIR = Path("data/output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


async def fetch_arxiv_page(
    session: aiohttp.ClientSession,
    query: str,
    start: int,
    max_results: int
) -> str:

    params = {
        "search_query": query,
        "start": start,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }

    logger.info(
        f"Fetching ArXiv page: start={start}, "
        f"size={max_results}"
    )

    async with session.get(
        ARXIV_API_URL,
        params=params,
        timeout=aiohttp.ClientTimeout(total=60)
    ) as response:

        logger.info(
            f"ArXiv HTTP status: {response.status}"
        )

        response.raise_for_status()

        return await response.text()


def parse_arxiv(xml_data: str) -> list[dict]:

    root = ET.fromstring(xml_data)

    namespace = {
        "atom": "http://www.w3.org/2005/Atom"
    }

    papers = []

    for entry in root.findall("atom:entry", namespace):

        title = entry.findtext(
            "atom:title",
            default="",
            namespaces=namespace
        )

        summary = entry.findtext(
            "atom:summary",
            default="",
            namespaces=namespace
        )

        published = entry.findtext(
            "atom:published",
            default="",
            namespaces=namespace
        )

        paper_id = entry.findtext(
            "atom:id",
            default="",
            namespaces=namespace
        )

        authors = []

        for author in entry.findall(
            "atom:author",
            namespace
        ):

            name = author.findtext(
                "atom:name",
                default="",
                namespaces=namespace
            )

            if name:
                authors.append(name)

        papers.append({
            "title": " ".join(title.split()),
            "summary": " ".join(summary.split()),
            "authors": authors,
            "paper_url": paper_id,
            "published_date": published
        })

    return papers


def convert_to_model(raw_paper: dict) -> ResearchPaper:

    return ResearchPaper(
        title=raw_paper["title"],
        authors=raw_paper["authors"],
        paper_url=raw_paper["paper_url"],
        published_date=raw_paper["published_date"],
        collectedAt=datetime.now(timezone.utc)
    )


async def collect_papers(
    query: str,
    target: int
) -> list[ResearchPaper]:

    papers = []

    async with aiohttp.ClientSession() as session:

        for start in range(0, target, PAGE_SIZE):

            remaining = target - start
            page_size = min(PAGE_SIZE, remaining)

            try:

                xml_data = await fetch_arxiv_page(
                    session=session,
                    query=query,
                    start=start,
                    max_results=page_size
                )

                page_papers = parse_arxiv(xml_data)

                logger.info(
                    f"Papers returned: {len(page_papers)}"
                )

                for raw_paper in page_papers:

                    try:

                        paper = convert_to_model(
                            raw_paper
                        )

                        papers.append(paper)

                    except Exception as error:

                        logger.error(
                            f"Invalid paper skipped: {error}"
                        )

                logger.info(
                    f"Total valid papers: {len(papers)}"
                )

                if len(page_papers) < page_size:
                    logger.info(
                        "ArXiv returned fewer records than requested."
                    )
                    break

                # Be respectful of the source API.
                await asyncio.sleep(3)

            except aiohttp.ClientError as error:

                logger.error(
                    f"ArXiv request failed: {error}"
                )

                break

    return papers


def save_json(papers: list[ResearchPaper]):

    output_file = OUTPUT_DIR / "research_papers.json"

    data = [
        paper.model_dump(mode="json")
        for paper in papers
    ]

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )

    logger.info(
        f"JSON saved: {output_file}"
    )


async def main():

    logger.info("====================================")
    logger.info("ArXiv Research Paper Pipeline")
    logger.info("====================================")

    papers = await collect_papers(
        query="cat:cs.AI",
        target=TARGET_PAPERS
    )

    logger.info(
        f"FINAL PAPER COUNT: {len(papers)}"
    )

    save_json(papers)


if __name__ == "__main__":
    asyncio.run(main())