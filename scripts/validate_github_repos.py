import json
from urllib.parse import urlparse
from collections import Counter, defaultdict

INPUT = "data/output/research_papers_github_ranked.json"

with open(INPUT, "r", encoding="utf-8") as f:
    data = json.load(f)

print("=" * 80)
print("GITHUB REPOSITORY DATA VALIDATION")
print("=" * 80)

errors = []
warnings = []

# -------------------------------------------------------------------
# 1. Basic record count
# -------------------------------------------------------------------

print(f"\nRecords: {len(data)}")

# -------------------------------------------------------------------
# 2. Required fields
# -------------------------------------------------------------------

required_fields = [
    "title",
    "authors",
    "paper_url",
    "github_url",
    "github_stars",
    "github_verified",
    "github_rank",
]

for i, record in enumerate(data, 1):
    for field in required_fields:
        if field not in record:
            errors.append(f"Record {i}: missing '{field}'")

# -------------------------------------------------------------------
# 3. Duplicate paper URLs
# -------------------------------------------------------------------

paper_urls = [
    r.get("paper_url")
    for r in data
    if r.get("paper_url")
]

duplicate_papers = [
    url
    for url, count in Counter(paper_urls).items()
    if count > 1
]

print(f"Duplicate papers: {len(duplicate_papers)}")

for url in duplicate_papers:
    warnings.append(f"Duplicate paper URL: {url}")

# -------------------------------------------------------------------
# 4. Shared GitHub repositories
# -------------------------------------------------------------------

repo_records = defaultdict(list)

for record in data:
    github_url = record.get("github_url")

    if github_url:
        repo_records[github_url].append(record)

shared_repositories = {
    url: records
    for url, records in repo_records.items()
    if len(records) > 1
}

print(f"Shared GitHub repositories: {len(shared_repositories)}")

for url, records in shared_repositories.items():
    print(f"\n  {url}")
    print(f"  Papers using repository: {len(records)}")

    for record in records:
        print(f"    - {record.get('title')}")

# -------------------------------------------------------------------
# 5. Validate GitHub URLs
# -------------------------------------------------------------------

invalid_urls = []

for i, record in enumerate(data, 1):
    url = record.get("github_url", "")

    try:
        parsed = urlparse(url)

        if parsed.netloc.lower() != "github.com":
            invalid_urls.append((i, url))

    except Exception:
        invalid_urls.append((i, url))

print(f"\nInvalid GitHub URLs: {len(invalid_urls)}")

for i, url in invalid_urls:
    errors.append(
        f"Record {i}: invalid GitHub URL: {url}"
    )

# -------------------------------------------------------------------
# 6. Validate GitHub stars
# -------------------------------------------------------------------

negative_stars = []
non_integer_stars = []

for i, record in enumerate(data, 1):
    stars = record.get("github_stars")

    if stars is None:
        warnings.append(
            f"Record {i}: missing GitHub stars"
        )

    elif not isinstance(stars, int):
        non_integer_stars.append((i, stars))

    elif stars < 0:
        negative_stars.append((i, stars))

print(f"Negative star counts: {len(negative_stars)}")
print(f"Non-integer star counts: {len(non_integer_stars)}")

for i, stars in non_integer_stars:
    errors.append(
        f"Record {i}: non-integer GitHub stars: {stars}"
    )

# -------------------------------------------------------------------
# 7. Validate ranks
# -------------------------------------------------------------------

ranks = [r.get("github_rank") for r in data]

expected_ranks = list(range(1, len(data) + 1))

rank_sequence_valid = ranks == expected_ranks

print(f"Ranking sequence valid: {rank_sequence_valid}")

if not rank_sequence_valid:
    errors.append(
        "github_rank is not a continuous sequence from 1..N"
    )

# -------------------------------------------------------------------
# 8. Validate descending stars
# -------------------------------------------------------------------

ranking_valid = True

for i in range(len(data) - 1):

    current = data[i].get("github_stars") or 0
    next_value = data[i + 1].get("github_stars") or 0

    if current < next_value:
        ranking_valid = False

        errors.append(
            f"Ranking error between ranks {i + 1} and {i + 2}"
        )

print(f"Stars sorted descending: {ranking_valid}")

# -------------------------------------------------------------------
# 9. Validate GitHub verification
# -------------------------------------------------------------------

verified = sum(
    1
    for record in data
    if record.get("github_verified") is True
)

print(f"GitHub verified: {verified}/{len(data)}")

# -------------------------------------------------------------------
# 10. Final summary
# -------------------------------------------------------------------

print("\n" + "=" * 80)
print("VALIDATION SUMMARY")
print("=" * 80)

print(f"Errors:                {len(errors)}")
print(f"Warnings:              {len(warnings)}")
print(f"Shared repositories:   {len(shared_repositories)}")
print(f"Duplicate papers:      {len(duplicate_papers)}")

if errors:

    print("\nERRORS:")

    for error in errors:
        print(" -", error)

else:

    print("\n✓ NO STRUCTURAL ERRORS")

if warnings:

    print("\nWARNINGS:")

    for warning in warnings:
        print(" -", warning)

print("\n" + "=" * 80)

if not errors:
    print("✓ DATASET PASSED VALIDATION")
else:
    print("✗ DATASET NEEDS ATTENTION")

print("=" * 80)