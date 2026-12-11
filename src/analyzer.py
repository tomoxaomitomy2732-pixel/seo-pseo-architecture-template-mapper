"""Cross-competitor Programmatic SEO (pSEO) Opportunity Gap & Playbook Analyzer."""

from __future__ import annotations

from collections import Counter, defaultdict

from .models import (
    ArchetypeOpportunity,
    DomainPseoOverview,
    PriorityPlaybookAction,
    PseoArchitectureReport,
    PseoPageFamily,
)


def build_pseo_architecture_report(
    *,
    target_domain: str | None,
    overviews: list[DomainPseoOverview],
    families: list[PseoPageFamily],
    total_pages_sampled: int,
) -> PseoArchitectureReport:
    """Aggregate competitor pSEO families against target domain to build an opportunity matrix."""
    ok_overviews = [o for o in overviews if o.error is None]
    failed_overviews = [o for o in overviews if o.error is not None]
    comp_overviews = [o for o in ok_overviews if o.role == "competitor"]
    target_overview = next((o for o in ok_overviews if o.role == "target"), None)

    mode = "gap_analysis" if target_overview is not None else "teardown"
    total_comps = max(len(comp_overviews), 1)

    # Aggregate competitor families by pSEO Archetype
    comp_arch_domains: dict[str, set[str]] = defaultdict(set)
    comp_arch_pages: Counter[str] = Counter()
    comp_arch_patterns: dict[str, list[str]] = defaultdict(list)
    comp_arch_formula: dict[str, str] = {}

    target_arch_pages: Counter[str] = Counter()

    for fam in families:
        if fam.role == "target":
            target_arch_pages[fam.archetype] += fam.url_count
        else:
            comp_arch_domains[fam.archetype].add(fam.domain)
            comp_arch_pages[fam.archetype] += fam.url_count
            label = f"{fam.domain}{fam.url_pattern} ({fam.url_count})"
            if len(comp_arch_patterns[fam.archetype]) < 4:
                comp_arch_patterns[fam.archetype].append(label)
            if fam.archetype not in comp_arch_formula and fam.inferred_title_formula:
                comp_arch_formula[fam.archetype] = fam.inferred_title_formula

    opportunities: list[ArchetypeOpportunity] = []
    for archetype, total_pages in comp_arch_pages.most_common():
        comp_using = len(comp_arch_domains[archetype])
        adoption_pct = round((comp_using / total_comps) * 100.0, 1)
        t_pages = int(target_arch_pages.get(archetype, 0))

        if target_overview is None:
            gap_status = "TEARDOWN_BENCHMARK"
            priority = "high" if (total_pages >= 50 or adoption_pct >= 50.0) else "medium"
        elif t_pages == 0:
            gap_status = "UNEXPLOITED_GAP"
            priority = "high" if (total_pages >= 20 or comp_using >= 2) else "medium"
        elif t_pages < max(5, int((total_pages / comp_using) * 0.4)):
            gap_status = "UNDERINVESTED"
            priority = "medium"
        else:
            gap_status = "COVERED"
            priority = "low"

        opportunities.append(
            ArchetypeOpportunity(
                archetype=archetype,
                competitors_using=comp_using,
                total_competitors=len(comp_overviews),
                competitor_adoption_pct=adoption_pct,
                total_competitor_pages=total_pages,
                target_pages=t_pages,
                gap_status=gap_status,
                priority=priority,
                example_patterns=comp_arch_patterns[archetype],
                sample_title_formula=comp_arch_formula.get(archetype),
            )
        )

    opportunities.sort(
        key=lambda op: (
            {"UNEXPLOITED_GAP": 0, "UNDERINVESTED": 1, "TEARDOWN_BENCHMARK": 2, "COVERED": 3}[
                op.gap_status
            ],
            -op.total_competitor_pages,
        )
    )

    comp_families = sorted(
        (f for f in families if f.role == "competitor"),
        key=lambda f: (-f.pseo_confidence, -f.url_count),
    )

    playbook: list[PriorityPlaybookAction] = []
    for op in opportunities[:6]:
        if op.gap_status == "UNEXPLOITED_GAP":
            formula_hint = (
                f" Observed title pattern: `{op.sample_title_formula}`."
                if op.sample_title_formula
                else ""
            )
            playbook.append(
                PriorityPlaybookAction(
                    priority=op.priority,
                    archetype=op.archetype,
                    title=f"Launch unexploited '{op.archetype}' pSEO template ({op.total_competitor_pages} competitor pages)",
                    recommendation=(
                        f"{op.competitors_using}/{op.total_competitors} competitor(s) operate scalable "
                        f"{op.archetype} pages ({', '.join(op.example_patterns[:2])}) while your domain has 0.{formula_hint}"
                    ),
                )
            )
        elif op.gap_status == "UNDERINVESTED":
            playbook.append(
                PriorityPlaybookAction(
                    priority="medium",
                    archetype=op.archetype,
                    title=f"Expand '{op.archetype}' coverage ({op.target_pages} vs {op.total_competitor_pages} competitor pages)",
                    recommendation=(
                        f"Your domain already has {op.target_pages} page(s), but competitors scale this archetype aggressively "
                        f"({', '.join(op.example_patterns[:2])}). Expand your dataset to capture long-tail demand."
                    ),
                )
            )
        elif op.gap_status == "TEARDOWN_BENCHMARK":
            formula_hint = (
                f" Title formula: `{op.sample_title_formula}`." if op.sample_title_formula else ""
            )
            playbook.append(
                PriorityPlaybookAction(
                    priority=op.priority,
                    archetype=op.archetype,
                    title=f"Proven competitor pSEO archetype: {op.archetype} ({op.total_competitor_pages} pages)",
                    recommendation=(
                        f"Active across {op.competitors_using}/{op.total_competitors} competitor(s): "
                        f"{', '.join(op.example_patterns[:2])}.{formula_hint}"
                    ),
                )
            )

    # Flag any Thin-Risk competitor templates (easy targets to outrank!)
    thin_comp_fams = [f for f in comp_families if f.template_quality == "Thin-Risk Template"]
    if thin_comp_fams:
        sample = thin_comp_fams[0]
        playbook.append(
            PriorityPlaybookAction(
                priority="high",
                archetype=sample.archetype,
                title=f"Outrank thin competitor pSEO template on {sample.domain}{sample.url_pattern}",
                recommendation=(
                    f"Sampled pages averaged only {sample.avg_word_count} words ({sample.url_count} pages). "
                    "Building a richer, table/FAQ-backed template can realistically outrank thin competitor hubs."
                ),
            )
        )

    total_urls = sum(o.total_urls_ingested for o in ok_overviews)
    unexploited = sum(1 for op in opportunities if op.gap_status == "UNEXPLOITED_GAP")
    top_fam = comp_families[0] if comp_families else None

    return PseoArchitectureReport(
        mode=mode,
        domain=target_overview.domain if target_overview else (comp_overviews[0].domain if comp_overviews else ""),
        url_count=total_urls,
        share_of_site_pct=top_fam.share_of_site_pct if top_fam else 0.0,
        pseo_confidence=top_fam.pseo_confidence if top_fam else 0,
        inferred_title_formula=top_fam.inferred_title_formula if top_fam else None,
        avg_word_count=top_fam.avg_word_count if top_fam else None,
        schema_types=top_fam.schema_types if top_fam else [],
        target_domain=target_domain,
        domains_analyzed=len(ok_overviews),
        domains_failed=len(failed_overviews),
        total_sitemap_urls_analyzed=total_urls,
        total_families_detected=len(families),
        total_pages_sampled=total_pages_sampled,
        unexploited_archetypes_count=unexploited,
        domain_overviews=overviews,
        archetype_opportunities=opportunities,
        top_competitor_families=comp_families[:20],
        priority_playbook=playbook[:8],
    )
