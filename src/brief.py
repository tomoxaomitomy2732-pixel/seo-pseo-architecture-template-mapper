"""Markdown Programmatic SEO (pSEO) Architecture & Template Teardown Brief renderer."""

from __future__ import annotations

from .models import PseoArchitectureReport


def render_markdown_brief(report: PseoArchitectureReport) -> str:
    mode_title = (
        "Competitor Programmatic SEO (pSEO) Gap & Architecture Teardown"
        if report.mode == "gap_analysis"
        else "Competitor Programmatic SEO (pSEO) Architecture Teardown"
    )
    lines: list[str] = [
        f"# {mode_title}",
        "",
        f"- **Domains Analyzed:** {report.domains_analyzed}"
        + (f" ({report.domains_failed} failed)" if report.domains_failed else ""),
        (
            f"- **Sitemap URLs Clustered:** {report.total_sitemap_urls_analyzed:,} | "
            f"**pSEO Page Families Detected:** {report.total_families_detected} | "
            f"**Template Pages Sampled:** {report.total_pages_sampled}"
        ),
    ]
    if report.target_domain:
        lines.append(
            f"- **Target Domain:** `{report.target_domain}` | "
            f"**Unexploited pSEO Archetypes:** `{report.unexploited_archetypes_count}`"
        )
    lines.append("")

    if report.priority_playbook:
        lines.append("## 1. Priority pSEO Growth Playbook")
        lines.append("")
        for idx, action in enumerate(report.priority_playbook, 1):
            lines.append(
                f"{idx}. **[{action.priority.upper()}] {action.title}** — {action.recommendation}"
            )
        lines.append("")

    if report.domain_overviews:
        lines.append("## 2. Domain Sitemap & pSEO Scale Overview")
        lines.append("")
        lines.append("| Role | Domain | URLs Ingested | Est. pSEO URLs | pSEO Share | Families | Updated (90d) |")
        lines.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: |")
        for ov in report.domain_overviews:
            if ov.error:
                lines.append(f"| {ov.role} | `{ov.domain}` | ERR | — | — | — | — |")
            else:
                lines.append(
                    f"| {ov.role} | `{ov.domain}` | {ov.total_urls_ingested:,} | "
                    f"{ov.pseo_urls_estimated:,} | {ov.pseo_share_pct:.1f}% | "
                    f"{ov.families_detected} | {ov.recent_90d_urls:,} |"
                )
        lines.append("")

    if report.archetype_opportunities:
        lines.append("## 3. pSEO Archetype Opportunity Matrix")
        lines.append("")
        lines.append(
            "| pSEO Archetype | Status | Comp. Adoption | Comp. Pages | Your Pages | Example Patterns |"
        )
        lines.append("| :--- | :--- | :---: | :---: | :---: | :--- |")
        for op in report.archetype_opportunities:
            examples = "; ".join(op.example_patterns[:2]).replace("|", "\\|")
            lines.append(
                f"| **{op.archetype}** | `{op.gap_status}` | "
                f"{op.competitors_using}/{op.total_competitors} ({op.competitor_adoption_pct:.0f}%) | "
                f"{op.total_competitor_pages:,} | {op.target_pages:,} | {examples} |"
            )
        lines.append("")

    if report.top_competitor_families:
        lines.append("## 4. Reverse-Engineered Competitor pSEO Templates")
        lines.append("")
        lines.append(
            "| Domain | URL Pattern | Archetype | Pages | Confidence | Avg Words | Quality | Inferred Title Formula |"
        )
        lines.append("| :--- | :--- | :--- | :---: | :---: | :---: | :--- | :--- |")
        for fam in report.top_competitor_families[:15]:
            formula = (fam.inferred_title_formula or "—").replace("|", "\\|")
            words = f"{fam.avg_word_count:,}" if fam.avg_word_count is not None else "—"
            lines.append(
                f"| `{fam.domain}` | `{fam.url_pattern}` | {fam.archetype} | "
                f"{fam.url_count:,} | {fam.pseo_confidence}/100 | {words} | "
                f"`{fam.template_quality}` | {formula} |"
            )
        lines.append("")

        sampled_fams = [f for f in report.top_competitor_families if f.sampled_count > 0][:6]
        if sampled_fams:
            lines.append("### Sampled Template Blueprint Details")
            lines.append("")
            for fam in sampled_fams:
                lines.append(f"#### `{fam.domain}{fam.url_pattern}` ({fam.archetype} · {fam.url_count:,} pages)")
                if fam.inferred_title_formula:
                    lines.append(f"- **Title Formula:** `{fam.inferred_title_formula}`")
                if fam.inferred_h1_formula:
                    lines.append(f"- **H1 Formula:** `{fam.inferred_h1_formula}`")
                if fam.schema_types:
                    lines.append(
                        f"- **Schema.org Types:** {', '.join(f'`{s}`' for s in fam.schema_types)}"
                    )
                if fam.repeating_h2_skeleton:
                    lines.append(
                        f"- **Repeating H2 Skeleton:** {' | '.join(fam.repeating_h2_skeleton[:5])}"
                    )
                if fam.sample_urls:
                    lines.append(f"- **Sample URLs:** {', '.join(fam.sample_urls[:3])}")
                lines.append("")

    lines.append("## 5. Complete Your Automated SEO/GEO Workflow")
    lines.append("")
    lines.append(
        "- **Step 2 (Design Winning Page Templates):** Compare sample competitor template URLs above with "
        "[Competitor Content Gap, GEO & Link Structure Analyzer](https://apify.com/shui000/seo-geo-content-gap-analyzer) "
        "to uncover exact missing H2s, Schema.org markup, and AI Search (GEO) signals."
    )
    lines.append(
        "- **Step 3 (Prevent Internal Overlap as You Scale):** Audit your own sitemap with "
        "[SEO Keyword Cannibalization & Content Decay Auditor](https://apify.com/shui000/seo-cannibalization-content-decay-auditor) "
        "to catch overlapping programmatic pages and aging content automatically."
    )
    lines.append("")

    return "\n".join(lines).strip() + "\n"
