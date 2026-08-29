import asyncio
import aiohttp

from src.services.paperswithcode import (
    discover_github_from_pwc,
    verify_pwc_links,
)


async def main():

    url = "https://paperswithcode.com/paper/98456"

    async with aiohttp.ClientSession() as session:

        links = await discover_github_from_pwc(
            session,
            url,
        )

        print()
        print("=" * 70)
        print("PAPERS WITH CODE → GITHUB VERIFICATION")
        print("=" * 70)

        print(
            f"Candidate GitHub links: {len(links)}"
        )

        verified = await verify_pwc_links(
            session,
            links,
        )

        print()
        print("=" * 70)
        print("VERIFICATION RESULT")
        print("=" * 70)

        print(
            f"Candidate links: {len(links)}"
        )

        print(
            f"Verified repositories: {len(verified)}"
        )

        print()

        for repository in verified:

            print(
                f"{repository['github_url']} "
                f"| stars="
                f"{repository['github_stars']} "
                f"| source="
                f"{repository['github_source']}"
            )

        print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())