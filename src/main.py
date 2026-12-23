"""Apify Actor entrypoint with Pay-per-event (PPE) monetization support."""

from __future__ import annotations

import asyncio
import json

from apify import Actor
from pydantic import ValidationError

from .models import ActorInput
from .pipeline import run_pseo_pipeline
from .review_csv import review_csv

# Pay-per-event names (configure matching prices in Apify Console -> Publication -> Monetization)
EVENT_DOMAIN_MAPPED = "domain-mapped"
EVENT_TEMPLATE_SAMPLED = "template-sampled"


async def _safe_charge(event_name: str, count: int = 1) -> None:
    if count <= 0:
        return
    try:
        res = await Actor.charge(event_name=event_name, count=count)
        if res is not None and getattr(res, "event_charge_limit_reached", False):
            Actor.log.warning(f"Max charge limit reached for event '{event_name}'.")
    except Exception as exc:  # noqa: BLE001
        Actor.log.debug(f"Skipping PPE charge for '{event_name}' ({exc})")


async def main() -> None:
    async with Actor:
        raw_input = await Actor.get_input() or {}
        try:
            actor_input = ActorInput.model_validate(raw_input)
        except ValidationError as exc:
            Actor.log.error(f"Invalid Actor input: {exc}")
            await Actor.fail(status_message=f"Invalid Actor input: {exc}")
            return

        Actor.log.info(
            f"Starting Competitor pSEO Architecture Mapping "
            f"(target={actor_input.target_domain or 'none'}, "
            f"competitors={len(actor_input.competitor_domains)}, "
            f"max_urls_per_domain={actor_input.max_urls_per_domain})."
        )

        result = await run_pseo_pipeline(actor_input)

        # Charge per successfully mapped domain (Primary) + per successfully sampled template page
        if result.report.domains_analyzed > 0:
            await _safe_charge(EVENT_DOMAIN_MAPPED, count=result.report.domains_analyzed)
        if result.report.total_pages_sampled > 0:
            await _safe_charge(EVENT_TEMPLATE_SAMPLED, count=result.report.total_pages_sampled)

        summary_dict = result.report.model_dump(by_alias=True, exclude_none=False)
        await Actor.push_data(summary_dict)
        await Actor.set_value(
            "TEMPLATE_INVENTORY.csv",
            review_csv([f.model_dump(by_alias=True) for f in result.families]),
            content_type="text/csv; charset=utf-8",
        )

        if actor_input.include_family_details and result.families:
            await Actor.push_data([f.model_dump(by_alias=True) for f in result.families])

        await Actor.set_value(
            "PSEO_ARCHITECTURE_REPORT.json",
            json.dumps(summary_dict, ensure_ascii=False, indent=2),
            content_type="application/json; charset=utf-8",
        )
        if result.markdown_brief:
            await Actor.set_value(
                "PSEO_ARCHITECTURE_BRIEF.md",
                result.markdown_brief,
                content_type="text/markdown; charset=utf-8",
            )
        await Actor.set_value(
            "PSEO_ARCHITECTURE_REPORT.html",
            result.html_report,
            content_type="text/html; charset=utf-8",
        )

        Actor.log.info(
            f"Completed pSEO mapping: {result.report.domains_analyzed} domain(s), "
            f"{result.report.total_sitemap_urls_analyzed} sitemap URLs clustered into "
            f"{result.report.total_families_detected} families, "
            f"{result.report.total_pages_sampled} template pages reverse-engineered."
        )


if __name__ == "__main__":
    asyncio.run(main())
