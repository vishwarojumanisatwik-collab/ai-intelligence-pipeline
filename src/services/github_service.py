import os
import asyncio

import aiohttp
from dotenv import load_dotenv


load_dotenv()


GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

GITHUB_API_URL = "https://api.github.com"


async def get_repository(owner: str, repo: str):

    url = f"{GITHUB_API_URL}/repos/{owner}/{repo}"

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    async with aiohttp.ClientSession() as session:

        async with session.get(
            url,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=30)
        ) as response:

            print("HTTP status:", response.status)

            if response.status != 200:
                print("GitHub API request failed")
                print("Response:", await response.text())
                return None

            return await response.json()


async def main():

    print("GitHub API test started")

    if not GITHUB_TOKEN:
        print("WARNING: GITHUB_TOKEN was not found")
        return

    repository = await get_repository(
        owner="openai",
        repo="openai-python"
    )

    if repository:

        print()
        print("Repository:", repository["full_name"])
        print("GitHub URL:", repository["html_url"])
        print("Stars:", repository["stargazers_count"])


if __name__ == "__main__":
    asyncio.run(main())