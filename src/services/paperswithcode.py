import os
import re

import aiohttp
from bs4 import BeautifulSoup
from dotenv import load_dotenv


load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")


def extract_github_links(html: str) -> list[str]:
    """
    Extract explicit GitHub URLs from a Papers With Code page.

    We do not infer repositories from paper titles.
    """

    soup = BeautifulSoup(html, "html.parser")

    github_links = set()

    for link in soup.find_all("a", href=True):

        href = link["href"].strip()

        if re.match(
            r"^https?://(www\.)?github\.com/",
            href,
            re.IGNORECASE,
        ):
            github_links.add(
                href.rstrip("/")
            )

    return sorted(github_links)


def parse_github_repo(url: str):
    """
    Extract owner/repository from a GitHub URL.

    Only normal repository URLs are accepted.
    """

    match = re.match(
        r"^https?://(?:www\.)?github\.com/"
        r"([^/]+)/([^/#?]+)",
        url,
        re.IGNORECASE,
    )

    if not match:
        return None

    owner = match.group(1)
    repo = match.group(2)

    repo = repo.removesuffix(".git")

    # These are GitHub pages, not repositories.
    ignored_paths = {
        "issues",
        "pulls",
        "discussions",
        "actions",
        "wiki",
        "settings",
        "topics",
        "search",
        "marketplace",
        "explore",
        "collections",
    }

    if repo.lower() in ignored_paths:
        return None

    return owner, repo


async def fetch_paperswithcode_page(
    session: aiohttp.ClientSession,
    url: str,
):
    """
    Fetch a Papers With Code page.
    """

    try:

        async with session.get(
            url,
            timeout=aiohttp.ClientTimeout(total=30),
            headers={
                "User-Agent": (
                    "AI-Intelligence-Pipeline/1.0"
                )
            },
        ) as response:

            print(
                f"[PapersWithCode] "
                f"{response.status} {url}"
            )

            if response.status != 200:
                return None

            return await response.text()

    except Exception as exc:

        print(
            f"[PapersWithCode ERROR] "
            f"{url}: {exc}"
        )

        return None


async def discover_github_from_pwc(
    session: aiohttp.ClientSession,
    paper_url: str,
):
    """
    Discover explicit GitHub links from Papers With Code.
    """

    html = await fetch_paperswithcode_page(
        session,
        paper_url,
    )

    if not html:
        return []

    links = extract_github_links(html)

    print(
        f"[PapersWithCode] "
        f"GitHub links found: {len(links)}"
    )

    return links


async def verify_github_repository(
    session: aiohttp.ClientSession,
    github_url: str,
):
    """
    Verify a GitHub repository using GitHub's official API.

    The star count comes directly from GitHub.
    """

    parsed = parse_github_repo(github_url)

    if not parsed:
        return None

    owner, repo = parsed

    api_url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    if GITHUB_TOKEN:

        headers["Authorization"] = (
            f"Bearer {GITHUB_TOKEN}"
        )

    try:

        async with session.get(
            api_url,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=30),
        ) as response:

            if response.status != 200:

                print(
                    f"[GitHub REJECTED] "
                    f"{response.status} "
                    f"{owner}/{repo}"
                )

                return None

            data = await response.json()

            result = {
                "github_url": data["html_url"],
                "github_stars": data["stargazers_count"],
                "github_verified": True,
            }

            print(
                f"[GitHub VERIFIED] "
                f"{data['html_url']} "
                f"stars={data['stargazers_count']}"
            )

            return result

    except Exception as exc:

        print(
            f"[GitHub ERROR] "
            f"{github_url}: {exc}"
        )

        return None


async def verify_pwc_links(
    session: aiohttp.ClientSession,
    links: list[str],
):
    """
    Verify all GitHub links discovered from
    Papers With Code.

    Returns only repositories confirmed by GitHub.
    """

    verified = []

    for github_url in links:

        result = await verify_github_repository(
            session,
            github_url,
        )

        if result:

            result["github_source"] = (
                "PAPERS_WITH_CODE"
            )

            verified.append(result)

    return verified