import json
import time
import urllib.request
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path


INPUT_FILE = Path("data/output/research_papers_github_ranked.json")
OUTPUT_FILE = Path("data/output/research_papers_enriched.json")

ARXIV_API = "https://export.arxiv.org/api/query"

# arXiv-friendly settings
REQUEST_DELAY = 4
MAX_RETRIES = 5
BACKOFF_BASE = 10
SAVE_EVERY = 5

USER_AGENT = (
    "AI-Intelligence-Pipeline/1.0 "
    "(research metadata collection; contact: local-project)"
)


def clean_text(value):
    """Normalize whitespace in text."""
    if not value:
        return ""

    return " ".join(value.split())


def extract_arxiv_id(arxiv_url):
    """Extract the base arXiv ID without version suffix."""
    arxiv_id = arxiv_url.rstrip("/").split("/")[-1]

    if "v" in arxiv_id:
        arxiv_id = arxiv_id.rsplit("v", 1)[0]

    return arxiv_id


def fetch_arxiv_metadata(arxiv_url):
    """
    Fetch metadata for a single arXiv paper.

    Retries HTTP 429 using exponential backoff.
    """

    arxiv_id = extract_arxiv_id(arxiv_url)

    params = urllib.parse.urlencode({
        "search_query": f"id:{arxiv_id}",
        "start": 0,
        "max_results": 1
    })

    url = f"{ARXIV_API}?{params}"

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/atom+xml"
                }
            )

            with urllib.request.urlopen(
                request,
                timeout=60
            ) as response:

                xml_data = response.read()

            root = ET.fromstring(xml_data)

            namespace = {
                "atom": "http://www.w3.org/2005/Atom",
                "arxiv": "http://arxiv.org/schemas/atom"
            }

            entry = root.find("atom:entry", namespace)

            if entry is None:
                print(f"  WARNING: No arXiv entry found for {arxiv_id}")
                return None

            title = entry.find("atom:title", namespace)
            summary = entry.find("atom:summary", namespace)

            categories = []

            for category in entry.findall(
                "atom:category",
                namespace
            ):
                term = category.attrib.get("term")

                if term:
                    categories.append(term)

            primary_category = entry.find(
                "arxiv:primary_category",
                namespace
            )

            return {
                "abstract": clean_text(
                    summary.text if summary is not None else ""
                ),

                "arxiv_title": clean_text(
                    title.text if title is not None else ""
                ),

                "categories": categories,

                "primary_category": (
                    primary_category.attrib.get("term")
                    if primary_category is not None
                    else None
                )
            }

        except urllib.error.HTTPError as exc:

            if exc.code == 429:

                if attempt >= MAX_RETRIES:
                    print(
                        f"  ERROR: HTTP 429 after "
                        f"{MAX_RETRIES} attempts"
                    )
                    return None

                wait_time = BACKOFF_BASE * (2 ** (attempt - 1))

                print(
                    f"  RATE LIMITED (429) | "
                    f"Retry {attempt}/{MAX_RETRIES} "
                    f"in {wait_time}s..."
                )

                time.sleep(wait_time)

                continue

            print(
                f"  ERROR: HTTP {exc.code} "
                f"for {arxiv_id}"
            )

            return None

        except urllib.error.URLError as exc:

            if attempt >= MAX_RETRIES:
                print(
                    f"  ERROR: Network failure "
                    f"after {MAX_RETRIES} attempts: {exc}"
                )
                return None

            wait_time = BACKOFF_BASE * attempt

            print(
                f"  NETWORK ERROR | "
                f"Retry {attempt}/{MAX_RETRIES} "
                f"in {wait_time}s..."
            )

            time.sleep(wait_time)

        except ET.ParseError as exc:

            print(
                f"  ERROR: Invalid XML for "
                f"{arxiv_id}: {exc}"
            )

            return None

        except Exception as exc:

            print(
                f"  ERROR fetching "
                f"{arxiv_url}: {exc}"
            )

            return None

    return None


def save_output(records):
    """Safely save current enrichment progress."""

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_file = OUTPUT_FILE.with_suffix(".tmp")

    with open(
        temp_file,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            records,
            f,
            ensure_ascii=False,
            indent=2
        )

    temp_file.replace(OUTPUT_FILE)


def load_existing_output():
    """
    Load previously enriched records if available.
    """

    if not OUTPUT_FILE.exists():
        return {}

    try:

        with open(
            OUTPUT_FILE,
            "r",
            encoding="utf-8"
        ) as f:

            records = json.load(f)

        existing = {}

        for record in records:

            paper_url = record.get("paper_url")

            if paper_url:
                existing[paper_url] = record

        return existing

    except Exception as exc:

        print(
            f"WARNING: Could not read existing "
            f"enrichment file: {exc}"
        )

        return {}


def is_already_enriched(record):
    """
    Determine whether a record already contains
    successful enrichment.
    """

    return bool(
        record.get("abstract")
        and record.get("categories")
        and record.get("primary_category")
    )


def main():

    print("=" * 80)
    print("RESEARCH PAPER ENRICHMENT")
    print("=" * 80)

    if not INPUT_FILE.exists():

        print("ERROR: Input file not found:")
        print(f"  {INPUT_FILE}")
        return

    with open(
        INPUT_FILE,
        "r",
        encoding="utf-8"
    ) as f:

        papers = json.load(f)

    print(f"Input records: {len(papers)}")
    print(f"Output file:  {OUTPUT_FILE}")
    print()

    existing = load_existing_output()

    if existing:

        print(
            f"Existing enrichment records found: "
            f"{len(existing)}"
        )

        already_done = sum(
            1
            for paper in existing.values()
            if is_already_enriched(paper)
        )

        print(
            f"Already successfully enriched: "
            f"{already_done}"
        )

        print()

    enriched = []

    successful = 0
    failed = 0
    skipped = 0

    for index, paper in enumerate(
        papers,
        start=1
    ):

        title = paper.get(
            "title",
            "Unknown"
        )

        print(
            f"[{index:>3}/{len(papers)}] "
            f"{title}"
        )

        paper_url = paper.get("paper_url")

        # ---------------------------------------------------------
        # Resume from previous successful enrichment
        # ---------------------------------------------------------

        existing_record = existing.get(
            paper_url
        )

        if (
            existing_record
            and is_already_enriched(existing_record)
        ):

            record = existing_record

            enriched.append(record)

            skipped += 1

            print(
                "  ✓ Already enriched | "
                "Skipping API request"
            )

            continue

        # ---------------------------------------------------------
        # Start with original record
        # ---------------------------------------------------------

        record = dict(paper)

        if not paper_url:

            print(
                "  WARNING: No paper URL"
            )

            failed += 1
            enriched.append(record)

            continue

        # ---------------------------------------------------------
        # Fetch metadata
        # ---------------------------------------------------------

        metadata = fetch_arxiv_metadata(
            paper_url
        )

        if metadata:

            record["abstract"] = metadata[
                "abstract"
            ]

            record["arxiv_title"] = metadata[
                "arxiv_title"
            ]

            record["categories"] = metadata[
                "categories"
            ]

            record["primary_category"] = metadata[
                "primary_category"
            ]

            successful += 1

            print(
                "  ✓ Enriched | "
                f"Category: "
                f"{metadata['primary_category']} | "
                f"Categories: "
                f"{len(metadata['categories'])}"
            )

        else:

            failed += 1

            print(
                "  ✗ Enrichment failed"
            )

        enriched.append(record)

        # ---------------------------------------------------------
        # Save progress periodically
        # ---------------------------------------------------------

        if index % SAVE_EVERY == 0:

            save_output(enriched)

            print(
                f"  → Progress saved "
                f"({len(enriched)} records)"
            )

        # ---------------------------------------------------------
        # Delay between API requests
        # ---------------------------------------------------------

        time.sleep(REQUEST_DELAY)

    # -------------------------------------------------------------
    # Final save
    # -------------------------------------------------------------

    save_output(enriched)

    print()
    print("=" * 80)
    print("ENRICHMENT SUMMARY")
    print("=" * 80)

    print(
        f"Input records:          {len(papers)}"
    )

    print(
        f"Output records:         {len(enriched)}"
    )

    print(
        f"Newly enriched:         {successful}"
    )

    print(
        f"Already enriched:       {skipped}"
    )

    print(
        f"Failed:                 {failed}"
    )

    abstract_count = sum(
        1
        for x in enriched
        if x.get("abstract")
    )

    category_count = sum(
        1
        for x in enriched
        if x.get("categories")
    )

    print()

    print(
        f"Records with abstracts: "
        f"{abstract_count}"
    )

    print(
        f"Records with categories: "
        f"{category_count}"
    )

    print()

    print(
        f"Created: {OUTPUT_FILE}"
    )

    print("=" * 80)


if __name__ == "__main__":
    main()