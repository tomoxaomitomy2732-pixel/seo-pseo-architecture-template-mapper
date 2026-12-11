"""Fast async XML sitemap auto-discovery (robots.txt + sitemap_index + .xml.gz)."""

from __future__ import annotations

import gzip
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

SKIP_ASSET_EXTS = (
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".svg",
    ".webp",
    ".zip",
    ".mp4",
    ".mp3",
    ".xml",
    ".json",
    ".css",
    ".js",
)


@dataclass
class SitemapUrlEntry:
    url: str
    lastmod: str | None = None


def canonical_domain(url: str) -> str:
    return urlparse(url).netloc.lower().split(":", 1)[0].removeprefix("www.")


def extract_origin(url: str) -> str:
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def parse_sitemap_xml(xml_bytes: bytes) -> tuple[list[str], list[SitemapUrlEntry]]:
    """Parse XML or gzipped XML sitemap into (child_sitemaps, url_entries)."""
    if xml_bytes[:2] == b"\x1f\x8b":
        try:
            xml_bytes = gzip.decompress(xml_bytes)
        except OSError:
            return [], []

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return [], []

    root_tag = _strip_ns(root.tag)
    children: list[str] = []
    entries: list[SitemapUrlEntry] = []

    if root_tag == "sitemapindex":
        for node in root:
            if _strip_ns(node.tag) != "sitemap":
                continue
            for child in node:
                if _strip_ns(child.tag) == "loc" and child.text:
                    loc = child.text.strip()
                    if loc:
                        children.append(loc)
                    break
    elif root_tag == "urlset":
        for node in root:
            if _strip_ns(node.tag) != "url":
                continue
            loc = None
            lastmod = None
            for child in node:
                cname = _strip_ns(child.tag)
                if cname == "loc" and child.text:
                    loc = child.text.strip()
                elif cname == "lastmod" and child.text:
                    lastmod = child.text.strip()[:32]
            if loc:
                entries.append(SitemapUrlEntry(url=loc, lastmod=lastmod))

    return children, entries


def _is_direct_sitemap_url(url: str) -> bool:
    path_lower = urlparse(url).path.lower()
    return path_lower.endswith((".xml", ".xml.gz")) or "sitemap" in path_lower


async def discover_domain_sitemaps_and_urls(
    client: httpx.AsyncClient,
    domain_or_sitemap: str,
    *,
    max_urls: int = 1500,
    max_sitemaps: int = 20,
) -> tuple[list[str], list[SitemapUrlEntry], str | None]:
    """Discover sitemaps for a domain (via direct URL, robots.txt, or defaults) and ingest URLs."""
    seed_sitemaps: list[str] = []
    origin = extract_origin(domain_or_sitemap)

    if _is_direct_sitemap_url(domain_or_sitemap):
        seed_sitemaps.append(domain_or_sitemap)
    else:
        # 1. Check /robots.txt for Sitemap: lines
        try:
            robots_resp = await client.get(f"{origin}/robots.txt")
            if robots_resp.status_code == 200 and "html" not in robots_resp.headers.get("content-type", "").lower():
                for line in robots_resp.text.splitlines():
                    m = re.match(r"^\s*sitemap\s*:\s*(\S+)", line, re.IGNORECASE)
                    if m:
                        sm = m.group(1).strip()
                        if sm not in seed_sitemaps:
                            seed_sitemaps.append(sm)
        except Exception:  # noqa: BLE001, S110
            pass

        # 2. Add standard sitemap fallbacks if none declared in robots.txt
        if not seed_sitemaps:
            seed_sitemaps.extend(
                [
                    f"{origin}/sitemap_index.xml",
                    f"{origin}/sitemap.xml",
                    f"{origin}/sitemap-index.xml",
                ]
            )

    discovered_sitemaps: list[str] = []
    visited_sitemaps: set[str] = set()
    queue: list[str] = list(seed_sitemaps)
    entries: list[SitemapUrlEntry] = []
    seen_urls: set[str] = set()

    # Prefer content/page sitemaps over image/video/author/tag sub-sitemaps when expanding an index
    skip_sub_re = re.compile(r"(author|tag|image|video|attachment|category-sitemap)", re.IGNORECASE)

    while queue and len(entries) < max_urls and len(visited_sitemaps) < max_sitemaps:
        sm_url = queue.pop(0)
        if sm_url in visited_sitemaps:
            continue
        visited_sitemaps.add(sm_url)

        try:
            resp = await client.get(sm_url)
            if resp.status_code >= 400:
                continue
            children, sm_entries = parse_sitemap_xml(resp.content)
        except Exception:  # noqa: BLE001, S112
            continue

        if children or sm_entries:
            discovered_sitemaps.append(sm_url)

        # Prioritize non-boilerplate child sitemaps first
        normal_children = [c for c in children if not skip_sub_re.search(c)]
        fallback_children = [c for c in children if skip_sub_re.search(c)]
        for child in normal_children + fallback_children:
            if child not in visited_sitemaps and child not in queue and len(queue) < max_sitemaps * 2:
                queue.append(child)

        for entry in sm_entries:
            if entry.url in seen_urls:
                continue
            parsed = urlparse(entry.url)
            if parsed.scheme not in ("http", "https"):
                continue
            if parsed.path.lower().endswith(SKIP_ASSET_EXTS):
                continue
            seen_urls.add(entry.url)
            entries.append(entry)
            if len(entries) >= max_urls:
                break

    if not entries:
        return (
            discovered_sitemaps,
            [],
            f"No indexable HTML URLs found in XML sitemaps for {domain_or_sitemap}",
        )
    return discovered_sitemaps, entries, None
