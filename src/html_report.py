"""Zero-dependency single-file interactive HTML + inline SVG pSEO Architecture Dashboard."""

from __future__ import annotations

import html

from .models import PseoArchitectureReport


def _esc(val: object) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def _pill(text: str, variant: str = "neutral") -> str:
    return f'<span class="pill pill-{variant}">{_esc(text)}</span>'


def _status_variant(status: str) -> str:
    return {
        "UNEXPLOITED_GAP": "danger",
        "UNDERINVESTED": "warn",
        "TEARDOWN_BENCHMARK": "teal",
        "COVERED": "good",
    }.get(status, "neutral")


def _quality_variant(quality: str) -> str:
    return {
        "High-Depth pSEO": "good",
        "Standard Template": "indigo",
        "Thin-Risk Template": "danger",
        "Not Sampled": "neutral",
    }.get(quality, "neutral")


def _svg_archetype_chart(report: PseoArchitectureReport) -> str:
    """Horizontal inline SVG bar chart of top competitor pSEO archetypes by page volume."""
    ops = report.archetype_opportunities[:7]
    if not ops:
        return '<p class="muted">No scalable pSEO archetypes detected.</p>'

    max_pages = max((o.total_competitor_pages for o in ops), default=1) or 1
    row_h = 40
    svg_h = 16 + len(ops) * row_h
    max_w = 225
    palette = ["#0d9488", "#4f46e5", "#0284c7", "#7c3aed", "#10b981", "#f59e0b", "#ec4899"]

    parts = [
        f'<svg viewBox="0 0 470 {svg_h}" class="chart-svg" role="img" aria-label="Competitor pSEO Page Volume by Archetype">'
    ]
    for idx, op in enumerate(ops):
        y = 10 + idx * row_h
        w = max(4.0, (op.total_competitor_pages / max_pages) * max_w)
        color = palette[idx % len(palette)]
        short_label = op.archetype[:24]
        parts.append(
            f'<text x="156" y="{y + 18}" text-anchor="end" font-size="11.5" font-weight="600" fill="#1e293b">{_esc(short_label)}</text>'
        )
        parts.append(
            f'<rect x="166" y="{y + 5}" width="{max_w}" height="17" rx="5" fill="#f1f5f9"/>'
        )
        parts.append(
            f'<rect x="166" y="{y + 5}" width="{w:.1f}" height="17" rx="5" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{166 + max_w + 8}" y="{y + 18}" font-size="11.5" font-weight="700" fill="#0f172a">{op.total_competitor_pages:,}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def render_html_report(report: PseoArchitectureReport) -> str:
    """Render a self-contained visual HTML dashboard for competitor pSEO teardown."""
    # Priority playbook items
    pb_items = []
    for act in report.priority_playbook[:6]:
        p_cls = "danger" if act.priority == "high" else ("warn" if act.priority == "medium" else "neutral")
        pb_items.append(
            f'<li class="pb-item">'
            f'<div class="pb-head">{_pill(act.priority.upper(), p_cls)}'
            f'{_pill(act.archetype, "teal")}<strong>{_esc(act.title)}</strong></div>'
            f'<p>{_esc(act.recommendation)}</p>'
            f"</li>"
        )
    playbook_html = (
        f'<ul class="pb-list">{"".join(pb_items)}</ul>'
        if pb_items
        else '<p class="muted">No pSEO opportunities identified.</p>'
    )

    # Domain overview table
    dom_rows = []
    for ov in report.domain_overviews:
        r_pill = _pill("Target", "indigo") if ov.role == "target" else _pill("Competitor", "teal")
        if ov.error:
            dom_rows.append(
                f"<tr><td>{r_pill}</td><td><code>{_esc(ov.domain)}</code></td>"
                f'<td colspan="5" class="muted">{_esc(ov.error)}</td></tr>'
            )
        else:
            dom_rows.append(
                f"<tr>"
                f"<td>{r_pill}</td>"
                f"<td><strong><code>{_esc(ov.domain)}</code></strong></td>"
                f"<td>{ov.total_urls_ingested:,}</td>"
                f"<td><strong>{ov.pseo_urls_estimated:,}</strong> ({ov.pseo_share_pct:.1f}%)</td>"
                f"<td>{ov.families_detected}</td>"
                f"<td>{ov.recent_90d_urls:,}</td>"
                f'<td class="muted">{_esc(", ".join(ov.top_archetypes[:3]) or "—")}</td>'
                f"</tr>"
            )
    domains_html = (
        '<div class="table-scroll"><table><thead><tr>'
        "<th>Role</th><th>Domain</th><th>Sitemap URLs</th><th>Est. pSEO Pages</th>"
        "<th>Families</th><th>Updated (90d)</th><th>Top Archetypes</th>"
        f"</tr></thead><tbody>{''.join(dom_rows)}</tbody></table></div>"
    )

    # Archetype opportunity matrix
    op_rows = []
    for op in report.archetype_opportunities:
        op_rows.append(
            f"<tr>"
            f"<td><strong>{_esc(op.archetype)}</strong></td>"
            f"<td>{_pill(op.gap_status.replace('_', ' '), _status_variant(op.gap_status))}</td>"
            f"<td>{op.competitors_using}/{op.total_competitors} ({op.competitor_adoption_pct:.0f}%)</td>"
            f"<td><strong>{op.total_competitor_pages:,}</strong></td>"
            f"<td>{op.target_pages:,}</td>"
            f'<td class="muted"><code>{_esc(op.sample_title_formula or "—")}</code></td>'
            f'<td class="muted">{_esc("; ".join(op.example_patterns[:2]))}</td>'
            f"</tr>"
        )
    opportunities_html = (
        '<div class="table-scroll"><table><thead><tr>'
        "<th>pSEO Archetype</th><th>Status</th><th>Adoption</th><th>Comp. Pages</th>"
        "<th>Your Pages</th><th>Sample Title Formula</th><th>Example Patterns</th>"
        f"</tr></thead><tbody>{''.join(op_rows)}</tbody></table></div>"
        if op_rows
        else '<p class="muted">No archetype gaps computed.</p>'
    )

    # Reverse-engineered blueprint cards for sampled families
    bp_cards = []
    for fam in report.top_competitor_families[:12]:
        schemas_html = (
            " ".join(f'<span class="tag">{_esc(s)}</span>' for s in fam.schema_types[:4])
            if fam.schema_types
            else '<span class="muted">None detected</span>'
        )
        h2_html = (
            "".join(f"<li>{_esc(h)}</li>" for h in fam.repeating_h2_skeleton[:4])
            if fam.repeating_h2_skeleton
            else '<li class="muted">Not sampled</li>'
        )
        words_str = f"{fam.avg_word_count:,} words" if fam.avg_word_count is not None else "Not sampled"
        bp_cards.append(
            f'<div class="bp-card">'
            f'<div class="bp-top">'
            f'<div><div class="bp-pattern"><code>{_esc(fam.domain)}{_esc(fam.url_pattern)}</code></div>'
            f'<div class="bp-sub">{_pill(fam.archetype, "teal")} {_pill(fam.template_quality, _quality_variant(fam.template_quality))} '
            f'{_pill(f"Score {fam.pseo_confidence}/100", "indigo")}</div></div>'
            f'<div class="bp-count"><strong>{fam.url_count:,}</strong><span>pages ({fam.share_of_site_pct:.1f}%)</span></div>'
            f"</div>"
            f'<div class="bp-meta"><strong>Title Formula:</strong> <code>{_esc(fam.inferred_title_formula or "Not sampled")}</code></div>'
            f'<div class="bp-meta"><strong>Avg Depth:</strong> {_esc(words_str)} · <strong>Schemas:</strong> {schemas_html}</div>'
            f'<div class="bp-meta"><strong>Repeating H2 Skeleton:</strong><ul>{h2_html}</ul></div>'
            f"</div>"
        )
    blueprints_html = (
        f'<div class="bp-grid">{"".join(bp_cards)}</div>'
        if bp_cards
        else '<p class="muted">No competitor families detected.</p>'
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Competitor Programmatic SEO (pSEO) Architecture &amp; Template Report</title>
<style>
  :root {{
    --bg: #f8fafc; --card: #ffffff; --border: #e2e8f0;
    --text: #0f172a; --muted: #64748b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.5; padding: 26px 20px 44px;
  }}
  .container {{ max-width: 1180px; margin: 0 auto; }}
  .hero {{
    background: linear-gradient(135deg, #042f2e 0%, #0f766e 52%, #312e81 100%);
    color: #f8fafc; border-radius: 16px; padding: 24px 28px;
    display: flex; justify-content: space-between; align-items: flex-start; gap: 16px;
    margin-bottom: 20px; box-shadow: 0 10px 25px -10px rgba(4, 47, 46, 0.35);
  }}
  .hero h1 {{ margin: 0 0 8px; font-size: 22px; letter-spacing: -0.02em; }}
  .hero-meta {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: 13px; color: #ccfbf1; }}
  .print-btn {{
    background: rgba(255,255,255,0.16); color: #fff; border: 1px solid rgba(255,255,255,0.3);
    border-radius: 8px; padding: 8px 14px; font-size: 13px; font-weight: 600; cursor: pointer;
  }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin-bottom: 20px; }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; margin-bottom: 20px; }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    padding: 20px 22px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
  }}
  .grid-4 > .card, .grid-2 > .card {{ margin-bottom: 0; }}
  h2 {{ margin: 0 0 14px; font-size: 16px; }}
  .kpi-title {{ font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }}
  .kpi-big {{ font-size: 32px; font-weight: 700; line-height: 1.15; margin: 8px 0 4px; }}
  .muted {{ color: var(--muted); font-size: 13px; }}
  .chart-svg {{ width: 100%; height: auto; display: block; }}
  .pb-list {{ list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 10px; }}
  .pb-item {{ padding: 11px 13px; border: 1px solid var(--border); border-radius: 10px; background: #f8fafc; }}
  .pb-head {{ display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: 13.5px; margin-bottom: 4px; }}
  .pb-item p {{ margin: 0; font-size: 12.5px; color: #475569; }}
  .pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; white-space: nowrap; }}
  .pill-good {{ background: #dcfce7; color: #166534; }}
  .pill-warn {{ background: #fef3c7; color: #92400e; }}
  .pill-danger {{ background: #fee2e2; color: #991b1b; }}
  .pill-indigo {{ background: #e0e7ff; color: #3730a3; }}
  .pill-teal {{ background: #ccfbf1; color: #115e59; }}
  .pill-neutral {{ background: #f1f5f9; color: #475569; }}
  .tag {{ display: inline-block; background: #eef2ff; color: #3730a3; padding: 1px 6px; border-radius: 5px; font-size: 11px; margin-right: 3px; }}
  code {{ background: #f1f5f9; padding: 2px 6px; border-radius: 5px; font-size: 12px; color: #0f172a; }}
  .table-scroll {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }}
  th {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.03em; color: var(--muted); background: #f8fafc; }}
  .bp-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }}
  .bp-card {{ border: 1px solid var(--border); border-radius: 12px; padding: 15px 16px; background: #f8fafc; }}
  .bp-top {{ display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; margin-bottom: 10px; }}
  .bp-pattern code {{ font-size: 13px; font-weight: 700; background: #e2e8f0; }}
  .bp-sub {{ margin-top: 6px; display: flex; flex-wrap: wrap; gap: 5px; }}
  .bp-count {{ text-align: right; white-space: nowrap; }}
  .bp-count strong {{ display: block; font-size: 22px; line-height: 1.1; color: #0f766e; }}
  .bp-count span {{ font-size: 11px; color: var(--muted); }}
  .bp-meta {{ font-size: 12.5px; color: #334155; margin-top: 6px; }}
  .bp-meta ul {{ margin: 4px 0 0; padding-left: 18px; color: #475569; }}
  .suite-box {{
    background: linear-gradient(90deg, #f0fdfa 0%, #eef2ff 100%);
    border: 1px solid #99f6e4; border-radius: 12px; padding: 16px 20px; font-size: 13px;
  }}
  .suite-box a {{ color: #0f766e; font-weight: 700; }}
  @media (max-width: 900px) {{
    .grid-4, .grid-2, .bp-grid {{ grid-template-columns: 1fr; }}
    .hero {{ flex-direction: column; }}
  }}
  @media print {{
    body {{ background: #fff; padding: 0; }}
    .print-btn {{ display: none; }}
    .card, .bp-card {{ break-inside: avoid; box-shadow: none; }}
  }}
</style>
</head>
<body>
<div class="container">
  <header class="hero">
    <div>
      <h1>Competitor Programmatic SEO (pSEO) Architecture &amp; Template Report</h1>
      <div class="hero-meta">
        <span><strong>Mode:</strong> {"Gap Analysis" if report.mode == "gap_analysis" else "Competitor Teardown"}</span>
        <span><strong>Domains:</strong> {report.domains_analyzed} analyzed</span>
        <span><strong>Sitemap URLs:</strong> {report.total_sitemap_urls_analyzed:,}</span>
        <span><strong>Templates Sampled:</strong> {report.total_pages_sampled} pages</span>
      </div>
    </div>
    <button class="print-btn" onclick="window.print()">Print / Save PDF</button>
  </header>

  <section class="grid-4">
    <div class="card">
      <div class="kpi-title">Sitemap URLs Clustered</div>
      <div class="kpi-big">{report.total_sitemap_urls_analyzed:,}</div>
      <div class="muted">Across {report.domains_analyzed} site(s)</div>
    </div>
    <div class="card">
      <div class="kpi-title">pSEO Page Families</div>
      <div class="kpi-big">{report.total_families_detected}</div>
      <div class="muted">Scalable URL patterns detected</div>
    </div>
    <div class="card">
      <div class="kpi-title">Templates Reverse-Engineered</div>
      <div class="kpi-big">{report.total_pages_sampled}</div>
      <div class="muted">Live pages sampled for Title/H2/Schema</div>
    </div>
    <div class="card">
      <div class="kpi-title">Unexploited Archetypes</div>
      <div class="kpi-big">{report.unexploited_archetypes_count if report.mode == "gap_analysis" else len(report.archetype_opportunities)}</div>
      <div class="muted">{"Missing on your domain" if report.mode == "gap_analysis" else "Distinct competitor archetypes"}</div>
    </div>
  </section>

  <section class="grid-2">
    <div class="card">
      <h2>Competitor pSEO Scale by Archetype</h2>
      {_svg_archetype_chart(report)}
    </div>
    <div class="card">
      <h2>Priority pSEO Growth Playbook</h2>
      {playbook_html}
    </div>
  </section>

  <section class="card">
    <h2>Domain Sitemap &amp; pSEO Footprint</h2>
    {domains_html}
  </section>

  <section class="card">
    <h2>pSEO Archetype Opportunity Matrix</h2>
    {opportunities_html}
  </section>

  <section class="card">
    <h2>Reverse-Engineered Competitor Template Blueprints</h2>
    {blueprints_html}
  </section>

  <section class="suite-box">
    <strong>Complete 3-Step Automated SEO/GEO Suite:</strong>
    (1) Reverse-engineer competitor pSEO templates here →
    (2) Design winning page outlines with <a href="https://apify.com/shui000/seo-geo-content-gap-analyzer" target="_blank" rel="noopener">Competitor Content Gap, GEO &amp; Link Analyzer</a> →
    (3) Keep scaled pages healthy with <a href="https://apify.com/shui000/seo-cannibalization-content-decay-auditor" target="_blank" rel="noopener">SEO Keyword Cannibalization &amp; Content Decay Auditor</a>.
  </section>
</div>
</body>
</html>
"""
