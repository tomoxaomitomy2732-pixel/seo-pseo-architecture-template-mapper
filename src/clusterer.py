"""Programmatic SEO (pSEO) URL pattern clustering and archetype classification engine."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from typing import Literal
from urllib.parse import urlparse

from .models import PseoPageFamily
from .sitemap import SitemapUrlEntry

NOISE_PREFIXES = {
    "tag",
    "tags",
    "author",
    "authors",
    "page",
    "feed",
    "wp-content",
    "wp-includes",
    "cdn-cgi",
    "cart",
    "checkout",
    "login",
    "signin",
    "signup",
    "account",
    "legal",
    "privacy",
    "terms",
    "cookie",
    "search",
}

ISO_DATE_RE = re.compile(r"(20\d{2})-(\d{2})-(\d{2})")
NUMERIC_SEG_RE = re.compile(r"^\d+$")
YEAR_SEG_RE = re.compile(r"^20[12]\d$")
UUID_SEG_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-", re.IGNORECASE)

# Parametric slug templates that strongly signal Programmatic SEO
SLUG_SYNTAX_PATTERNS: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"^[a-z0-9-]+-vs-[a-z0-9-]+$", re.IGNORECASE), "{a}-vs-{b}", "Comparison / VS"),
    (
        re.compile(r"^[a-z0-9-]+-versus-[a-z0-9-]+$", re.IGNORECASE),
        "{a}-versus-{b}",
        "Comparison / VS",
    ),
    (
        re.compile(r"^[a-z0-9-]+-alternatives?$", re.IGNORECASE),
        "{brand}-alternatives",
        "Alternatives",
    ),
    (
        re.compile(r"^best-[a-z0-9-]+-for-[a-z0-9-]+$", re.IGNORECASE),
        "best-{category}-for-{use-case}",
        "Use Cases / Solutions",
    ),
    (
        re.compile(r"^what-is-[a-z0-9-]+$", re.IGNORECASE),
        "what-is-{term}",
        "Glossary / Wiki / Learn",
    ),
    (
        re.compile(r"^how-to-[a-z0-9-]+$", re.IGNORECASE),
        "how-to-{action}",
        "Glossary / Wiki / Learn",
    ),
    (
        re.compile(r"^[a-z0-9]{2,12}-to-[a-z0-9]{2,12}$", re.IGNORECASE),
        "{from}-to-{to}",
        "Free Tools / Calculators",
    ),
    (
        re.compile(r"^[a-z0-9-]+-templates?$", re.IGNORECASE),
        "{topic}-template",
        "Templates / Examples",
    ),
    (
        re.compile(r"^[a-z0-9-]+-(calculator|generator|checker|converter|validator|formatter)$", re.IGNORECASE),
        "{topic}-tool",
        "Free Tools / Calculators",
    ),
    (
        re.compile(r"^[a-z0-9-]+-integrations?$", re.IGNORECASE),
        "{app}-integration",
        "Integrations / Apps",
    ),
    (
        re.compile(r"^[a-z0-9-]+-pricing$", re.IGNORECASE),
        "{product}-pricing",
        "Directory / Pricing / Locations",
    ),
]

PREFIX_ARCHETYPE_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"/(vs|compare|comparison)/", re.IGNORECASE), "Comparison / VS"),
    (re.compile(r"/(alternatives?)/", re.IGNORECASE), "Alternatives"),
    (re.compile(r"/(integrations?|apps?|plugins?|connectors?|marketplace)/", re.IGNORECASE), "Integrations / Apps"),
    (re.compile(r"/(templates?|examples?|samples?|blueprints?|workflows?)/", re.IGNORECASE), "Templates / Examples"),
    (re.compile(r"/(tools?|calculators?|generators?|converters?|checkers?|free-tools?)/", re.IGNORECASE), "Free Tools / Calculators"),
    (re.compile(r"/(glossary|wiki|dictionary|learn|academy|definitions?|encyclopedia)/", re.IGNORECASE), "Glossary / Wiki / Learn"),
    (re.compile(r"/(use-cases?|solutions?|industries?|for|teams?|roles?)/", re.IGNORECASE), "Use Cases / Solutions"),
    (re.compile(r"/(locations?|cities|states|countries|directory|companies|pricing|salaries|jobs)/", re.IGNORECASE), "Directory / Pricing / Locations"),
    (re.compile(r"/(docs?|documentation|api|reference|sdk|features?|products?|help|support|kb)/", re.IGNORECASE), "Product / Docs / API"),
    (re.compile(r"/(blog|articles?|guides?|resources?|news|insights?|posts?)/", re.IGNORECASE), "Editorial / Content Hub"),
]

HIGH_PSEO_ARCHETYPES = {
    "Comparison / VS",
    "Alternatives",
    "Integrations / Apps",
    "Templates / Examples",
    "Free Tools / Calculators",
    "Glossary / Wiki / Learn",
    "Use Cases / Solutions",
    "Directory / Pricing / Locations",
}


def _parse_days_ago(lastmod: str | None, now: datetime) -> int | None:
    if not lastmod:
        return None
    m = ISO_DATE_RE.search(lastmod)
    if not m:
        return None
    try:
        dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=UTC)
        return max(0, (now - dt).days)
    except ValueError:
        return None


def _detect_slug_pattern(slug: str) -> tuple[str | None, str | None]:
    for rx, label, archetype in SLUG_SYNTAX_PATTERNS:
        if rx.match(slug):
            return label, archetype
    return None, None


def _classify_archetype(pattern: str, slug_archetype: str | None) -> str:
    if slug_archetype:
        return slug_archetype
    padded = pattern if pattern.endswith("/") else f"{pattern}/"
    for rx, archetype in PREFIX_ARCHETYPE_RULES:
        if rx.search(padded):
            return archetype
    return "Custom Parametric" if "{" in pattern else "Editorial / Content Hub"


def cluster_urls_into_pseo_families(
    entries: list[SitemapUrlEntry],
    *,
    domain: str,
    role: Literal["target", "competitor"],
    min_family_size: int = 5,
    reference_now: datetime | None = None,
) -> tuple[list[PseoPageFamily], int]:
    """Cluster sitemap URLs into scalable pSEO families and return (families, recent_90d_total)."""
    now = reference_now or datetime.now(tz=UTC)
    total_urls = len(entries)
    if total_urls == 0:
        return [], 0

    # First pass: inspect 2-segment prefixes so hubs like /learn/seo/{slug} stay distinct
    seg2_counts: Counter[tuple[str, str]] = Counter()
    parsed_items: list[tuple[SitemapUrlEntry, list[str], int | None]] = []
    recent_90d_total = 0

    for entry in entries:
        path = urlparse(entry.url).path.strip("/")
        segments = [s for s in path.split("/") if s]
        if not segments:
            continue
        if segments[0].lower() in NOISE_PREFIXES:
            continue
        days_ago = _parse_days_ago(entry.lastmod, now)
        if days_ago is not None and days_ago <= 90:
            recent_90d_total += 1
        parsed_items.append((entry, segments, days_ago))
        if len(segments) >= 3 and not YEAR_SEG_RE.match(segments[0]) and not NUMERIC_SEG_RE.match(segments[1]):
            seg2_counts[(segments[0].lower(), segments[1].lower())] += 1

    # Second pass: assign each URL to a structural template pattern
    grouped: dict[str, list[tuple[SitemapUrlEntry, int | None, bool, str | None]]] = defaultdict(list)

    for entry, segments, days_ago in parsed_items:
        leaf = segments[-1]
        slug_label, slug_arch = _detect_slug_pattern(leaf)
        has_param_slug = slug_label is not None
        leaf_token = slug_label or (
            "{id}" if NUMERIC_SEG_RE.match(leaf) or UUID_SEG_RE.match(leaf) else "{slug}"
        )

        if len(segments) == 1:
            pattern = f"/{leaf_token}"
        elif len(segments) == 2:
            s0 = "{year}" if YEAR_SEG_RE.match(segments[0]) else segments[0].lower()
            pattern = f"/{s0}/{leaf_token}"
        else:
            s0 = "{year}" if YEAR_SEG_RE.match(segments[0]) else segments[0].lower()
            s1_raw = segments[1].lower()
            if YEAR_SEG_RE.match(segments[0]) and NUMERIC_SEG_RE.match(s1_raw):
                pattern = f"/{{year}}/{{month}}/{leaf_token}"
            elif seg2_counts[(s0, s1_raw)] >= min_family_size:
                if len(segments) == 3:
                    pattern = f"/{s0}/{s1_raw}/{leaf_token}"
                else:
                    pattern = f"/{s0}/{s1_raw}/.../{leaf_token}"
            else:
                pattern = f"/{s0}/{{category}}/{leaf_token}"

        grouped[pattern].append((entry, days_ago, has_param_slug, slug_arch))

    families: list[PseoPageFamily] = []
    for pattern, items in grouped.items():
        count = len(items)
        if count < min_family_size:
            continue

        share_pct = round((count / total_urls) * 100.0, 1)
        recent_90 = sum(1 for _, d, _, _ in items if d is not None and d <= 90)
        recent_365 = sum(1 for _, d, _, _ in items if d is not None and d <= 365)
        has_param = any(flag for _, _, flag, _ in items)
        slug_arch = next((sa for _, _, _, sa in items if sa), None)
        archetype = _classify_archetype(pattern, slug_arch)

        # Compute 0-100 pSEO Confidence Score
        conf = 0
        if count >= 100:
            conf += 35
        elif count >= 30:
            conf += 26
        elif count >= 12:
            conf += 18
        else:
            conf += 10

        if archetype in HIGH_PSEO_ARCHETYPES:
            conf += 30
        elif archetype == "Product / Docs / API":
            conf += 18
        else:
            conf += 10

        if has_param:
            conf += 25
        elif pattern.count("/") >= 2 and pattern != "/{slug}":
            conf += 12

        if recent_365 > 0:
            conf += 10

        # Pick well-spaced representative sample URLs (not all from index 0)
        step = max(1, count // 5)
        sample_urls = [items[idx][0].url for idx in range(0, count, step)][:5]

        families.append(
            PseoPageFamily(
                role=role,
                domain=domain,
                url_pattern=pattern,
                archetype=archetype,
                url_count=count,
                share_of_site_pct=share_pct,
                recent_90d_count=recent_90,
                recent_365d_count=recent_365,
                pseo_confidence=min(100, conf),
                has_parametric_slug=has_param,
                sample_urls=sample_urls,
            )
        )

    families.sort(key=lambda f: (-f.pseo_confidence, -f.url_count, f.url_pattern))
    return families, recent_90d_total
