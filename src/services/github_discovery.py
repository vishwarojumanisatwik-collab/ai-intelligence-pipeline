import asyncio
import json
import os
import re
from pathlib import Path
from urllib.parse import urljoin

import aiohttp
from bs4 import BeautifulSoup
from dotenv import load_dotenv


load_dotenv()


GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

INPUT_FILE = (
    Path("data")
    / "output"
    / "research_papers.json"
)

OUTPUT_FILE = (
    Path("data")
    / "output"
    / "research_papers_github.json"
)

ARXIV_BASE = "https://arxiv.org"


def extract_github_links(html: str):
    """
    Extract explicit GitHub links from an ArXiv HTML page.

    Only URLs that actually point to github.com are accepted.
    No LLM inference is performed.
    """

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    github_links = set()

    for link in soup.find_all(
        "a",
        href=True
    ):

        href = link["href"].strip()

        absolute_url = urljoin(
            ARXIV_BASE,
            href
        )

        if re.match(
            r"^https?://(www\.)?github\.com/",
            absolute_url,
            re.IGNORECASE
        ):

            github_links.add(
                absolute_url.rstrip("/")
            )

    return sorted(github_links)


def parse_github_repo(url: str):
    """
    Convert:

        https://github.com/owner/repository

    into:

        owner, repository

    Only normal GitHub repository URLs are accepted.
    """

    match = re.match(
        r"^https?://(?:www\.)?github\.com/([^/]+)/([^/#?]+)",
        url,
        re.IGNORECASE
    )

    if not match:
        return None

    owner = match.group(1)
    repo = match.group(2)

    repo = repo.removesuffix(".git")

    ignored = {
        "issues",
        "pulls",
        "discussions",
        "actions",
        "wiki",
        "settings",
        "topics",
        "search",
        "marketplace",
    }

    if owner.lower() in ignored:
        return None

    if repo.lower() in ignored:
        return None

    return owner, repo


async def fetch_arxiv_page(
    session,
    paper_url
):
    """
    Fetch an ArXiv paper page.
    """

    try:

        async with session.get(
            paper_url,
            timeout=aiohttp.ClientTimeout(
                total=30
            )
        ) as response:

            print(
                f"[ArXiv] "
                f"{response.status} "
                f"{paper_url}"
            )

            if response.status != 200:
                return None

            return await response.text()

    except Exception as exc:

        print(
            f"[ArXiv ERROR] "
            f"{paper_url}: {exc}"
        )

        return None


async def verify_github_repository(
    session,
    github_url
):
    """
    Verify a GitHub repository through
    the GitHub API.
    """

    parsed = parse_github_repo(
        github_url
    )

    if not parsed:
        return None

    owner, repo = parsed

    api_url = (
        "https://api.github.com/repos/"
        f"{owner}/{repo}"
    )

    headers = {
        "Accept": (
            "application/vnd.github+json"
        ),
        "X-GitHub-Api-Version": (
            "2022-11-28"
        ),
    }

    if GITHUB_TOKEN:

        headers["Authorization"] = (
            f"Bearer {GITHUB_TOKEN}"
        )

    try:

        async with session.get(
            api_url,
            headers=headers,
            timeout=aiohttp.ClientTimeout(
                total=30
            )
        ) as response:

            print(
                f"[GitHub] "
                f"{response.status} "
                f"{owner}/{repo}"
            )

            if response.status != 200:
                return None

            data = await response.json()

            return {
                "github_url": data["html_url"],
                "github_stars": data[
                    "stargazers_count"
                ],
            }

    except Exception as exc:

        print(
            f"[GitHub ERROR] "
            f"{github_url}: {exc}"
        )

        return None


async def process_paper(
    session,
    paper
):
    """
    Process one research paper and attempt
    to find a verified GitHub repository.
    """

    result = dict(paper)

    result["github_url"] = None
    result["github_stars"] = None
    result["github_source"] = (
        "NO_VERIFIED_REPOSITORY"
    )
    result["github_verified"] = False

    paper_url = paper.get("paper_url")

    if not paper_url:

        print(
            "[WARNING] Paper has no paper_url"
        )

        return result

    html = await fetch_arxiv_page(
        session,
        paper_url
    )

    if not html:
        return result

    github_links = extract_github_links(
        html
    )

    title = paper.get(
        "title",
        "Unknown"
    )

    print(
        f"[Discovery] "
        f"{title[:70]}..."
    )

    print(
        "[Discovery] GitHub links found: "
        f"{len(github_links)}"
    )

    for github_url in github_links:

        verified = (
            await verify_github_repository(
                session,
                github_url
            )
        )

        if verified:

            result["github_url"] = (
                verified["github_url"]
            )

            result["github_stars"] = (
                verified["github_stars"]
            )

            result["github_source"] = (
                "ARXIV_EXPLICIT_LINK"
            )

            result["github_verified"] = True

            print(
                "[VERIFIED] "
                f"{verified['github_url']} "
                f"stars="
                f"{verified['github_stars']} "
                "source=ARXIV_EXPLICIT_LINK"
            )

            break

    if not result["github_verified"]:

        print(
            "[Discovery] "
            "No verified GitHub repository found"
        )

    return result


async def main():

    print("=" * 80)
    print("GITHUB REPOSITORY DISCOVERY")
    print("=" * 80)

    if not INPUT_FILE.exists():

        print(
            f"ERROR: Input file not found: "
            f"{INPUT_FILE}"
        )

        return 1

    with open(
        INPUT_FILE,
        "r",
        encoding="utf-8"
    ) as f:

        papers = json.load(f)

    if not isinstance(
        papers,
        list
    ):

        print(
            "ERROR: Input JSON must contain "
            "a list of papers"
        )

        return 1

    print(
        f"Input papers: {len(papers)}"
    )

    connector = aiohttp.TCPConnector(
        limit=5
    )

    async with aiohttp.ClientSession(
        connector=connector
    ) as session:

        results = []

        for index, paper in enumerate(
            papers,
            start=1
        ):

            print()
            print(
                f"Processing paper "
                f"{index}/{len(papers)}"
            )

            result = await process_paper(
                session,
                paper
            )

            results.append(result)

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
            results,
            f,
            indent=2,
            ensure_ascii=False
        )

    verified_count = sum(
        1
        for paper in results
        if paper.get("github_verified")
    )

    print()
    print("=" * 80)
    print("GITHUB DISCOVERY COMPLETE")
    print("=" * 80)
    print(
        f"Papers processed: "
        f"{len(results)}"
    )
    print(
        f"Verified GitHub repositories: "
        f"{verified_count}"
    )
    print(
        f"Output: {OUTPUT_FILE}"
    )

    return 0


if __name__ == "__main__":

    exit_code = asyncio.run(main())

    raise SystemExit(exit_code)