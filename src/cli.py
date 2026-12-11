"""Local CLI runner to test the pSEO Architecture & Template Mapper without Apify."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .models import ActorInput
from .pipeline import run_pseo_pipeline


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Reverse-engineer competitor Programmatic SEO (pSEO) templates locally."
    )
    parser.add_argument("--target", dest="target_domain", default=None, help="Optional target domain/sitemap.")
    parser.add_argument(
        "--competitors",
        nargs="+",
        required=True,
        help="1 to 6 competitor domains or XML sitemap URLs.",
    )
    parser.add_argument("--max-urls", type=int, default=1500, help="Max sitemap URLs per domain.")
    parser.add_argument("--min-family", type=int, default=5, help="Min URLs per family.")
    parser.add_argument("--samples", type=int, default=2, help="Samples per top family.")
    parser.add_argument("--max-samples", type=int, default=12, help="Max total sampled pages.")
    parser.add_argument("--out-dir", default="local_output", help="Output directory.")
    return parser


async def _run_cli(args: argparse.Namespace) -> None:
    actor_input = ActorInput(
        target_domain=args.target_domain,
        competitor_domains=args.competitors,
        max_urls_per_domain=args.max_urls,
        min_family_size=args.min_family,
        samples_per_family=args.samples,
        max_sample_pages_total=args.max_samples,
    )
    result = await run_pseo_pipeline(actor_input)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / "PSEO_ARCHITECTURE_REPORT.json"
    md_path = out_dir / "PSEO_ARCHITECTURE_BRIEF.md"
    html_path = out_dir / "PSEO_ARCHITECTURE_REPORT.html"

    json_path.write_text(
        json.dumps(result.report.model_dump(by_alias=True), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if result.markdown_brief:
        md_path.write_text(result.markdown_brief, encoding="utf-8")
    html_path.write_text(result.html_report, encoding="utf-8")

    r = result.report
    print(f"Mode: {r.mode} | Domains analyzed: {r.domains_analyzed} (failed: {r.domains_failed})")
    print(f"Sitemap URLs clustered: {r.total_sitemap_urls_analyzed:,} | Families: {r.total_families_detected}")
    print(f"Template pages sampled: {r.total_pages_sampled} | Unexploited archetypes: {r.unexploited_archetypes_count}")
    print(f"Saved HTML dashboard: {html_path.resolve()}")
    print(f"Saved MD brief:       {md_path.resolve()}")


def main() -> None:
    args = _build_parser().parse_args()
    asyncio.run(_run_cli(args))


if __name__ == "__main__":
    main()
