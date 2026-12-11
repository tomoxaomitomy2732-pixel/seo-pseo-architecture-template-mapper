"""Unit tests for pSEO URL pattern clustering, archetype classification, and formula inference."""

from __future__ import annotations

from datetime import UTC, datetime

from src.clusterer import cluster_urls_into_pseo_families
from src.sampler import infer_text_formula, parse_sample_blueprint
from src.sitemap import SitemapUrlEntry, parse_sitemap_xml


def test_cluster_detects_parametric_and_directory_pseo_families() -> None:
    ref_now = datetime(2026, 12, 11, tzinfo=UTC)
    entries = [
        # 6 Comparison / VS programmatic pages
        SitemapUrlEntry("https://comp.example.com/compare/slack-vs-teams", "2026-11-01"),
        SitemapUrlEntry("https://comp.example.com/compare/notion-vs-confluence", "2026-11-05"),
        SitemapUrlEntry("https://comp.example.com/compare/jira-vs-linear", "2026-11-10"),
        SitemapUrlEntry("https://comp.example.com/compare/hubspot-vs-salesforce", "2026-11-12"),
        SitemapUrlEntry("https://comp.example.com/compare/asana-vs-monday", "2026-11-15"),
        SitemapUrlEntry("https://comp.example.com/compare/figma-vs-sketch", "2026-11-18"),
        # 5 Integrations programmatic pages
        SitemapUrlEntry("https://comp.example.com/integrations/slack", "2026-10-01"),
        SitemapUrlEntry("https://comp.example.com/integrations/hubspot", "2026-10-02"),
        SitemapUrlEntry("https://comp.example.com/integrations/stripe", "2026-10-03"),
        SitemapUrlEntry("https://comp.example.com/integrations/shopify", "2026-10-04"),
        SitemapUrlEntry("https://comp.example.com/integrations/notion", "2026-10-05"),
        # Noise paths should be ignored
        SitemapUrlEntry("https://comp.example.com/tag/seo", "2026-01-01"),
        SitemapUrlEntry("https://comp.example.com/author/jane", "2026-01-01"),
    ]

    families, recent_90 = cluster_urls_into_pseo_families(
        entries,
        domain="comp.example.com",
        role="competitor",
        min_family_size=5,
        reference_now=ref_now,
    )

    assert recent_90 == 11
    assert len(families) == 2

    by_pattern = {f.url_pattern: f for f in families}
    assert "/compare/{a}-vs-{b}" in by_pattern
    assert by_pattern["/compare/{a}-vs-{b}"].archetype == "Comparison / VS"
    assert by_pattern["/compare/{a}-vs-{b}"].has_parametric_slug is True
    assert by_pattern["/compare/{a}-vs-{b}"].pseo_confidence >= 70

    assert "/integrations/{slug}" in by_pattern
    assert by_pattern["/integrations/{slug}"].archetype == "Integrations / Apps"


def test_infer_text_formula_detects_prefix_and_suffix() -> None:
    titles = [
        "What Is Schema Markup? - Moz",
        "What Is Internal Linking? - Moz",
        "What Is Technical SEO? - Moz",
    ]
    assert infer_text_formula(titles) == "What Is {Variable} - Moz"

    h1s = [
        "Slack Integration for Teams",
        "HubSpot Integration for Teams",
        "Stripe Integration for Teams",
    ]
    assert infer_text_formula(h1s) == "{Variable} Integration for Teams"


def test_parse_sitemap_index_and_sample_blueprint() -> None:
    index_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <sitemap><loc>https://comp.example.com/sitemap-integrations.xml</loc></sitemap>
    </sitemapindex>"""
    children, entries = parse_sitemap_xml(index_xml)
    assert children == ["https://comp.example.com/sitemap-integrations.xml"]
    assert entries == []

    html_doc = """<!doctype html><html><head>
    <title>Slack Integration | Acme</title>
    <script type="application/ld+json">{"@type":"SoftwareApplication","name":"Slack"}</script>
    </head><body><main>
      <h1>Connect Slack with Acme</h1>
      <p>Automate your team notifications with our native Slack integration in minutes.</p>
      <h2>Supported Triggers</h2>
      <ul><li>New message</li><li>New mention</li></ul>
      <h2>Pricing &amp; Limits</h2>
      <table><tr><th>Plan</th><th>Runs</th></tr><tr><td>Pro</td><td>10,000</td></tr></table>
      <a href="/integrations/hubspot">HubSpot</a>
    </main></body></html>"""
    bp = parse_sample_blueprint("https://comp.example.com/integrations/slack", 200, html_doc)
    assert bp.title == "Slack Integration | Acme"
    assert bp.h1 == "Connect Slack with Acme"
    assert bp.schema_types == ["SoftwareApplication"]
    assert bp.table_count == 1
    assert bp.list_count == 1
    assert bp.internal_link_count == 1
