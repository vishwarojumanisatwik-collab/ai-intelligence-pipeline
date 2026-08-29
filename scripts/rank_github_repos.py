import json

INPUT = "data/output/research_papers_github.json"
OUTPUT = "data/output/research_papers_github_ranked.json"

with open(INPUT, "r", encoding="utf-8") as f:
    data = json.load(f)

# Sort by GitHub stars, highest first
data.sort(
    key=lambda x: x.get("github_stars") or 0,
    reverse=True
)

# Add ranking
for rank, record in enumerate(data, start=1):
    record["github_rank"] = rank

with open(OUTPUT, "w", encoding="utf-8") as f:
    json.dump(
        data,
        f,
        ensure_ascii=False,
        indent=2
    )

print(f"Created: {OUTPUT}")
print(f"Records: {len(data)}")

print("\nTop 10 repositories:")
print("-" * 100)

for record in data[:10]:
    stars = record.get("github_stars") or 0
    title = record.get("title", "Unknown")
    github = record.get("github_url", "N/A")
    rank = record["github_rank"]

    print(f"{rank:2}. {stars:6} stars | {title}")
    print(f"    {github}")