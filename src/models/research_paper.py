from datetime import datetime
from typing import Literal

from pydantic import BaseModel, HttpUrl, field_validator


class ResearchPaper(BaseModel):
    schemaVersion: str = "1.0"
    recordType: str = "RESEARCH_PAPER"

    title: str
    authors: list[str]

    paper_url: HttpUrl

    github_url: HttpUrl | None = None
    github_stars: int | None = None

    github_source: Literal[
        "ARXIV_EXPLICIT_LINK",
        "PAPERS_WITH_CODE",
        "NO_VERIFIED_REPOSITORY"
    ] = "NO_VERIFIED_REPOSITORY"

    github_verified: bool = False

    published_date: datetime
    collectedAt: datetime

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return " ".join(value.split())