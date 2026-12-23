"""End-to-end async pSEO pipeline, gap analysis, Markdown, and HTML dashboard tests."""

from __future__ import annotations

import httpx
import pytest

from src.models import ActorInput
from src.pipeline import run_pseo_pipeline


@pytest.mark.asyncio
async def test_full_pseo_gap_pipeline_and_reports() -> None:
    target_sitemap = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://mine.example.com/blog/post-1</loc><lastmod>2026-11-01</lastmod></url>
      <url><loc>https://mine.example.com/blog/post-2</loc><lastmod>2026-11-02</lastmod></url>
      <url><loc>https://mine.example.com/blog/post-3</loc><lastmod>2026-11-03</lastmod></url>
      <url><loc>https://mine.example.com/blog/post-4</loc><lastmod>2026-11-04</lastmod></url>
      <url><loc>https://mine.example.com/blog/post-5</loc><lastmod>2026-11-05</lastmod></url>
    </urlset>"""

    comp_sitemap = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://rival.example.com/integrations/slack</loc><lastmod>2026-11-10</lastmod></url>
      <url><loc>https://rival.example.com/integrations/notion</loc><lastmod>2026-11-10</lastmod></url>
      <url><loc>https://rival.example.com/integrations/hubspot</loc><lastmod>2026-11-10</lastmod></url>
      <url><loc>https://rival.example.com/integrations/stripe</loc><lastmod>2026-11-10</lastmod></url>
      <url><loc>https://rival.example.com/integrations/linear</loc><lastmod>2026-11-10</lastmod></url>
      <url><loc>https://rival.example.com/compare/slack-vs-teams</loc><lastmod>2026-11-12</lastmod></url>
      <url><loc>https://rival.example.com/compare/jira-vs-linear</loc><lastmod>2026-11-12</lastmod></url>
      <url><loc>https://rival.example.com/compare/notion-vs-coda</loc><lastmod>2026-11-12</lastmod></url>
      <url><loc>https://rival.example.com/compare/asana-vs-trello</loc><lastmod>2026-11-12</lastmod></url>
      <url><loc>https://rival.example.com/compare/figma-vs-canva</loc><lastmod>2026-11-12</lastmod></url>
    </urlset>"""

    def _sample_html(title: str, h1: str) -> str:
        return f"""<!doctype html><html><head>
        <title>{title}</title>
        <script type="application/ld+json">{{"@type":"SoftwareApplication"}}</script>
        </head><body><main>
        <h1>{h1}</h1>
        <p>{'Detailed programmatic documentation content covering workflows and pricing. ' * 25}</p>
        <h2>Key Features</h2><ul><li>Sync</li><li>Webhooks</li></ul>
        <h2>Pricing Comparison</h2><table><tr><th>Tier</th><th>Price</th></tr><tr><td>Pro</td><td>$29</td></tr></table>
        </main></body></html>"""

    routes = {
        "https://mine.example.com/robots.txt": (200, "text/plain", "Sitemap: https://mine.example.com/sitemap.xml\n"),
        "https://mine.example.com/sitemap.xml": (200, "application/xml", target_sitemap),
        "https://rival.example.com/robots.txt": (200, "text/plain", "Sitemap: https://rival.example.com/sitemap.xml\n"),
        "https://rival.example.com/sitemap.xml": (200, "application/xml", comp_sitemap),
        "https://rival.example.com/integrations/slack": (200, "text/html", _sample_html("Slack Integration | Rival", "Connect Slack")),
        "https://rival.example.com/integrations/notion": (200, "text/html", _sample_html("Notion Integration | Rival", "Connect Notion")),
        "https://rival.example.com/integrations/hubspot": (200, "text/html", _sample_html("HubSpot Integration | Rival", "Connect HubSpot")),
        "https://rival.example.com/compare/slack-vs-teams": (200, "text/html", _sample_html("Slack vs Teams Comparison | Rival", "Slack vs Teams")),
        "https://rival.example.com/compare/jira-vs-linear": (200, "text/html", _sample_html("Jira vs Linear Comparison | Rival", "Jira vs Linear")),
        "https://rival.example.com/compare/notion-vs-coda": (200, "text/html", _sample_html("Notion vs Coda Comparison | Rival", "Notion vs Coda")),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        status, ctype, body = routes.get(
            str(request.url), (200, "text/html", _sample_html("Default Page | Rival", "Default"))
        )
        return httpx.Response(status_code=status, headers={"content-type": ctype}, text=body)

    actor_input = ActorInput(
        targetDomain="https://mine.example.com",
        competitorDomains=["https://rival.example.com"],
        minFamilySize=5,
        samplesPerFamily=2,
        maxSamplePagesTotal=6,
    )

    result = await run_pseo_pipeline(actor_input, transport=httpx.MockTransport(handler))

    assert result.report.mode == "gap_analysis"
    assert result.report.domains_analyzed == 2
    assert result.report.unexploited_archetypes_count == 2
    assert result.report.total_pages_sampled >= 4

    op_map = {op.archetype: op for op in result.report.archetype_opportunities}
    assert op_map["Comparison / VS"].gap_status == "UNEXPLOITED_GAP"
    assert op_map["Integrations / Apps"].gap_status == "UNEXPLOITED_GAP"

    # Verify camelCase JSON export + Markdown + HTML dashboard
    exported = result.report.model_dump(by_alias=True)
    assert exported["recordType"] == "summary"
    assert "archetypeOpportunities" in exported
    assert "topCompetitorFamilies" in exported

    assert result.markdown_brief is not None
    assert "seo-geo-content-gap-analyzer" in result.markdown_brief
    assert "seo-cannibalization-content-decay-auditor" in result.markdown_brief

    assert "<!doctype html>" in result.html_report
    assert "Reverse-Engineered Competitor Template Blueprints" in result.html_report
    assert "<svg" in result.html_report

    import csv
    import io
    from src.review_csv import review_csv
    data = review_csv([f.model_dump(by_alias=True) for f in result.families]).decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(data)))
    assert len(rows) > 1
    assert all(len(row) == len(rows[0]) for row in rows)


def test_safe_spreadsheet_text():
    from src.review_csv import cell
    assert cell(" =1") == "' =1"
    assert cell(["a","b"]) == "a | b"
    assert cell(0) == 0
