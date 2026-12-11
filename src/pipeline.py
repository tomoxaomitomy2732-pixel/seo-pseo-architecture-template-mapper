"""End-to-end async pSEO architecture mapping pipeline."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Literal

import httpx

from .analyzer import build_pseo_architecture_report
from .brief import render_markdown_brief
from .clusterer import HIGH_PSEO_ARCHETYPES, cluster_urls_into_pseo_families
from .html_report import render_html_report
from .models import (
    ActorInput,
    DomainPseoOverview,
    PseoArchitectureReport,
    PseoPageFamily,
)
from .sampler import sample_top_families
from .sitemap import canonical_domain, discover_domain_sitemaps_and_urls

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; pSEOArchitectureMapper/0.1; +https://apify.com)"
)


@dataclass
class PseoPipelineResult:
    overviews: list[DomainPseoOverview]
    families: list[PseoPageFamily]
    report: PseoArchitectureReport
    markdown_brief: str | None
    html_report: str


async def run_pseo_pipeline(
    actor_input: ActorInput,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> PseoPipelineResult:
    """Discover sitemaps for target + competitors, cluster pSEO URL patterns, sample templates, and build reports."""
    headers = {
        "User-Agent": DEFAULT_USER_AGENT,
        "Accept": "text/html,application/xml,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
    }

    async with httpx.AsyncClient(
        headers=headers,
        follow_redirects=True,
        timeout=httpx.Timeout(actor_input.timeout_seconds),
        limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        transport=transport,
    ) as client:

        async def _map_domain(
            raw_input: str, role: Literal["target", "competitor"]
        ) -> tuple[DomainPseoOverview, list[PseoPageFamily]]:
            dom = canonical_domain(raw_input)
            sitemaps, entries, err = await discover_domain_sitemaps_and_urls(
                client,
                raw_input,
                max_urls=actor_input.max_urls_per_domain,
            )
            if err or not entries:
                return (
                    DomainPseoOverview(
                        role=role,
                        input_value=raw_input,
                        domain=dom,
                        sitemaps_discovered=sitemaps,
                        error=err or "No URLs discovered",
                    ),
                    [],
                )

            fams, recent_90 = cluster_urls_into_pseo_families(
                entries,
                domain=dom,
                role=role,
                min_family_size=actor_input.min_family_size,
            )
            pseo_urls = sum(
                f.url_count
                for f in fams
                if f.archetype in HIGH_PSEO_ARCHETYPES or f.has_parametric_slug or f.pseo_confidence >= 60
            )
            if pseo_urls == 0:
                pseo_urls = sum(f.url_count for f in fams)
            pseo_share = round((pseo_urls / max(len(entries), 1)) * 100.0, 1)
            top_archs = list(dict.fromkeys(f.archetype for f in fams))[:4]

            overview = DomainPseoOverview(
                role=role,
                input_value=raw_input,
                domain=dom,
                sitemaps_discovered=sitemaps[:10],
                total_urls_ingested=len(entries),
                pseo_urls_estimated=pseo_urls,
                pseo_share_pct=pseo_share,
                families_detected=len(fams),
                recent_90d_urls=recent_90,
                top_archetypes=top_archs,
            )
            return overview, fams

        tasks = []
        if actor_input.target_domain:
            tasks.append(_map_domain(actor_input.target_domain, "target"))
        for comp in actor_input.competitor_domains:
            tasks.append(_map_domain(comp, "competitor"))

        mapped_results = await asyncio.gather(*tasks)

        overviews: list[DomainPseoOverview] = []
        all_families: list[PseoPageFamily] = []
        for ov, fams in mapped_results:
            overviews.append(ov)
            all_families.extend(fams)

        total_sampled = await sample_top_families(
            client,
            all_families,
            samples_per_family=actor_input.samples_per_family,
            max_total_samples=actor_input.max_sample_pages_total,
            max_concurrency=actor_input.max_concurrency,
        )

    report = build_pseo_architecture_report(
        target_domain=actor_input.target_domain,
        overviews=overviews,
        families=all_families,
        total_pages_sampled=total_sampled,
    )

    brief: str | None = None
    if actor_input.include_markdown_brief:
        brief = render_markdown_brief(report)
        report.markdown_brief = brief

    html_dashboard = render_html_report(report)
    return PseoPipelineResult(
        overviews=overviews,
        families=all_families,
        report=report,
        markdown_brief=brief,
        html_report=html_dashboard,
    )
