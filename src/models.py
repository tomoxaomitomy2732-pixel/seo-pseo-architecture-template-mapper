"""Pydantic v2 models for pSEO sitemap discovery, URL clustering, template sampling, and gap reports."""

from __future__ import annotations

from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _to_camel(snake: str) -> str:
    parts = snake.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=_to_camel,
        populate_by_name=True,
        extra="ignore",
    )


def _normalize_target(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        return ""
    if not cleaned.startswith(("http://", "https://")):
        cleaned = f"https://{cleaned}"
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid domain or sitemap URL: {raw}")
    return cleaned


class ActorInput(CamelModel):
    target_domain: str | None = None
    competitor_domains: list[str] = Field(min_length=1, max_length=6)
    max_urls_per_domain: int = Field(default=1500, ge=50, le=5000)
    min_family_size: int = Field(default=5, ge=2, le=100)
    samples_per_family: int = Field(default=2, ge=0, le=4)
    max_sample_pages_total: int = Field(default=12, ge=0, le=30)
    include_family_details: bool = True
    include_markdown_brief: bool = True
    max_concurrency: int = Field(default=6, ge=1, le=15)
    timeout_seconds: int = Field(default=20, ge=5, le=60)

    @field_validator("target_domain", mode="before")
    @classmethod
    def validate_target_domain(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip()
        return _normalize_target(cleaned) if cleaned else None

    @field_validator("competitor_domains", mode="before")
    @classmethod
    def validate_competitor_domains(cls, value: list[str]) -> list[str]:
        if not isinstance(value, list):
            raise TypeError("competitorDomains must be a list of domains or sitemap URLs")
        seen: set[str] = set()
        out: list[str] = []
        for raw in value:
            norm = _normalize_target(str(raw))
            if norm and norm not in seen:
                seen.add(norm)
                out.append(norm)
        if not out:
            raise ValueError("At least one valid competitor domain or sitemap URL is required")
        return out


class SamplePageBlueprint(CamelModel):
    url: str
    status_code: int | None = None
    title: str = ""
    h1: str = ""
    h2_list: list[str] = Field(default_factory=list)
    word_count: int = 0
    table_count: int = 0
    list_count: int = 0
    faq_signals: int = 0
    internal_link_count: int = 0
    schema_types: list[str] = Field(default_factory=list)
    error: str | None = None


class PseoPageFamily(CamelModel):
    """A clustered scalable pSEO URL pattern family discovered on a domain."""

    record_type: Literal["family"] = "family"
    role: Literal["target", "competitor"]
    domain: str
    url_pattern: str
    archetype: str
    url_count: int
    share_of_site_pct: float
    recent_90d_count: int = 0
    recent_365d_count: int = 0
    pseo_confidence: int = 0
    has_parametric_slug: bool = False
    sample_urls: list[str] = Field(default_factory=list)

    # Reverse-engineered template fields (populated when sampled)
    sampled_count: int = 0
    inferred_title_formula: str | None = None
    inferred_h1_formula: str | None = None
    repeating_h2_skeleton: list[str] = Field(default_factory=list)
    avg_word_count: int | None = None
    avg_table_count: float | None = None
    avg_list_count: float | None = None
    avg_internal_links: float | None = None
    schema_types: list[str] = Field(default_factory=list)
    template_quality: Literal[
        "High-Depth pSEO", "Standard Template", "Thin-Risk Template", "Not Sampled"
    ] = "Not Sampled"


class DomainPseoOverview(CamelModel):
    role: Literal["target", "competitor"]
    input_value: str
    domain: str
    sitemaps_discovered: list[str] = Field(default_factory=list)
    total_urls_ingested: int = 0
    pseo_urls_estimated: int = 0
    pseo_share_pct: float = 0.0
    families_detected: int = 0
    recent_90d_urls: int = 0
    top_archetypes: list[str] = Field(default_factory=list)
    error: str | None = None


class ArchetypeOpportunity(CamelModel):
    archetype: str
    competitors_using: int
    total_competitors: int
    competitor_adoption_pct: float
    total_competitor_pages: int
    target_pages: int = 0
    gap_status: Literal["UNEXPLOITED_GAP", "UNDERINVESTED", "COVERED", "TEARDOWN_BENCHMARK"]
    priority: Literal["high", "medium", "low"]
    example_patterns: list[str] = Field(default_factory=list)
    sample_title_formula: str | None = None


class PriorityPlaybookAction(CamelModel):
    priority: Literal["high", "medium", "low"]
    archetype: str
    title: str
    recommendation: str


class PseoArchitectureReport(CamelModel):
    """Top-level summary record pushed to Apify Dataset and Key-Value Store."""

    record_type: Literal["summary"] = "summary"
    mode: Literal["gap_analysis", "teardown"]
    role: str = "summary"
    domain: str = ""
    archetype: str = "SUMMARY"
    url_pattern: str = "ALL_DOMAINS"
    url_count: int = 0
    share_of_site_pct: float = 0.0
    pseo_confidence: int = 0
    inferred_title_formula: str | None = None
    avg_word_count: int | None = None
    schema_types: list[str] = Field(default_factory=list)
    template_quality: str = "SUMMARY"

    target_domain: str | None = None
    domains_analyzed: int = 0
    domains_failed: int = 0
    total_sitemap_urls_analyzed: int = 0
    total_families_detected: int = 0
    total_pages_sampled: int = 0
    unexploited_archetypes_count: int = 0

    domain_overviews: list[DomainPseoOverview] = Field(default_factory=list)
    archetype_opportunities: list[ArchetypeOpportunity] = Field(default_factory=list)
    top_competitor_families: list[PseoPageFamily] = Field(default_factory=list)
    priority_playbook: list[PriorityPlaybookAction] = Field(default_factory=list)
    markdown_brief: str | None = None
