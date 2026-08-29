import aiohttp
import asyncio
import xml.etree.ElementTree as ET


ARXIV_API_URL = "https://export.arxiv.org/api/query"


async def fetch_arxiv(query: str, max_results: int = 10):
    params = {
        "search_query": query,
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }

    print("[INFO] Connecting to ArXiv...")

    async with aiohttp.ClientSession() as session:
        async with session.get(
            ARXIV_API_URL,
            params=params,
            timeout=aiohttp.ClientTimeout(total=30),
        ) as response:

            print("[INFO] HTTP status:", response.status)

            response.raise_for_status()

            xml_data = await response.text()

            print("[INFO] Response size:", len(xml_data), "characters")

    return xml_data


def parse_arxiv(xml_data: str):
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

        for author in entry.findall("atom:author", namespace):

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
            "published_date": published,
        })

    return papers


async def main():

    print("[INFO] ArXiv crawler started")

    try:

        xml_data = await fetch_arxiv(
            query="cat:cs.AI",
            max_results=10
        )

        print("[INFO] Parsing response...")

        papers = parse_arxiv(xml_data)

        print("[INFO] Papers found:", len(papers))

        for index, paper in enumerate(papers, start=1):

            print("\n" + "=" * 80)

            print(f"PAPER #{index}")

            print("TITLE:", paper["title"])

            print("AUTHORS:", paper["authors"])

            print("URL:", paper["paper_url"])

            print("PUBLISHED:", paper["published_date"])

    except Exception as error:

        print("[ERROR]", type(error).__name__)
        print("[ERROR]", error)


if __name__ == "__main__":
    asyncio.run(main())