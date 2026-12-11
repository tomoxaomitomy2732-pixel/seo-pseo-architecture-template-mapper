"""Template page sampler: reverse-engineers Title/H1 formulas, H2 skeletons, and depth."""

from __future__ import annotations

import asyncio
import json
import re
from collections import Counter
from statistics import mean
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup, Tag

from .models import PseoPageFamily, SamplePageBlueprint

NOISE_TAGS = ["script", "style", "noscript", "svg", "iframe", "canvas", "template", "form"]
BOILERPLATE_TAGS = ["nav", "header", "footer", "aside"]
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*|[\u4e00-\u9fff]")
MAX_HTML_BYTES = 4 * 1024 * 1024


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def _canonical_host(netloc: str) -> str:
    return netloc.lower().split(":", 1)[0].removeprefix("www.")


def _extract_top_schemas(soup: BeautifulSoup) -> list[str]:
    found: list[str] = []

    def _walk(obj: Any) -> None:
        if isinstance(obj, dict):
            t = obj.get("@type")
            if isinstance(t, str):
                clean = t.split("/")[-1].strip()
                if clean and clean not in found:
                    found.append(clean)
            elif isinstance(t, list):
                for item in t:
                    if isinstance(item, str):
                        clean = item.split("/")[-1].strip()
                        if clean and clean not in found:
                            found.append(clean)
            if isinstance(obj.get("@graph"), list):
                for node in obj["@graph"]:
                    _walk(node)
        elif isinstance(obj, list):
            for item in obj:
                _walk(item)

    for script in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.IGNORECASE)}):
        raw = script.string or script.get_text()
        if not raw or not raw.strip():
            continue
        try:
            _walk(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return found


def _select_main(soup: BeautifulSoup) -> tuple[Tag, bool]:
    for tag_name in ("article", "main"):
        best: Tag | None = None
        best_words = 0
        for cand in soup.find_all(tag_name):
            w = _count_words(cand.get_text(" ", strip=True))
            if w > best_words:
                best = cand
                best_words = w
        if best is not None and best_words >= 60:
            return best, True
    return (soup.body if soup.body is not None else soup), False


def parse_sample_blueprint(url: str, status_code: int, html_text: str) -> SamplePageBlueprint:
    """Parse a single sampled page into its structural pSEO blueprint metrics."""
    soup = BeautifulSoup(html_text, "lxml")
    title = _clean(soup.title.get_text(" ", strip=True)) if soup.title else ""
    schemas = _extract_top_schemas(soup)

    container, uses_semantic = _select_main(soup)
    frag = BeautifulSoup(str(container), "lxml")
    for tag in frag.find_all(NOISE_TAGS):
        tag.decompose()
    if not uses_semantic:
        for tag in frag.find_all(BOILERPLATE_TAGS):
            tag.decompose()

    h1_tag = frag.find("h1") or soup.find("h1")
    h1 = _clean(h1_tag.get_text(" ", strip=True)) if h1_tag else ""
    h2_list = [
        _clean(h.get_text(" ", strip=True))
        for h in frag.find_all("h2")
        if _clean(h.get_text(" ", strip=True))
    ]

    main_text = _clean(frag.get_text(" ", strip=True))
    word_count = _count_words(main_text)
    table_count = len(frag.find_all("table"))
    list_count = len(frag.find_all(["ul", "ol"]))
    faq_signals = len(frag.find_all("details")) + sum(1 for h in h2_list if h.endswith("?"))

    base_host = _canonical_host(urlparse(url).netloc)
    internal_links = 0
    for a_tag in frag.find_all("a", href=True):
        href = str(a_tag["href"]).strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        host = _canonical_host(urlparse(urljoin(url, href)).netloc)
        if not host or host == base_host or host.endswith(f".{base_host}"):
            internal_links += 1

    return SamplePageBlueprint(
        url=url,
        status_code=status_code,
        title=title,
        h1=h1,
        h2_list=h2_list[:15],
        word_count=word_count,
        table_count=table_count,
        list_count=list_count,
        faq_signals=faq_signals,
        internal_link_count=internal_links,
        schema_types=schemas,
    )


def infer_text_formula(strings: list[str]) -> str | None:
    """Infer a dynamic template formula (e.g. 'What Is {Variable}? | Brand') from sample strings."""
    cleaned = [_clean(s) for s in strings if _clean(s)]
    if not cleaned:
        return None
    if len(cleaned) == 1:
        return cleaned[0][:100]

    tokenized = [s.split() for s in cleaned]

    # Longest common word prefix (case-insensitive)
    min_len = min(len(t) for t in tokenized)
    prefix_len = 0
    while prefix_len < min_len:
        word = tokenized[0][prefix_len].lower()
        if all(t[prefix_len].lower() == word for t in tokenized[1:]):
            prefix_len += 1
        else:
            break

    # Longest common word suffix (not overlapping prefix)
    suffix_len = 0
    while suffix_len < (min_len - prefix_len):
        word = tokenized[0][-1 - suffix_len].lower()
        if all(t[-1 - suffix_len].lower() == word for t in tokenized[1:]):
            suffix_len += 1
        else:
            break

    prefix = " ".join(tokenized[0][:prefix_len])
    suffix = " ".join(tokenized[0][len(tokenized[0]) - suffix_len :]) if suffix_len > 0 else ""

    if prefix and suffix:
        return f"{prefix} {{Variable}} {suffix}"
    if prefix:
        return f"{prefix} {{Variable}}"
    if suffix:
        return f"{{Variable}} {suffix}"
    return f"{{Variable}} (e.g. '{cleaned[0][:55]}')"


def enrich_family_from_samples(
    family: PseoPageFamily,
    samples: list[SamplePageBlueprint],
) -> None:
    """Populate reverse-engineered template metrics onto a PseoPageFamily in-place."""
    ok = [s for s in samples if s.error is None]
    family.sampled_count = len(ok)
    if not ok:
        return

    family.inferred_title_formula = infer_text_formula([s.title for s in ok])
    family.inferred_h1_formula = infer_text_formula([s.h1 for s in ok])

    # Identify repeating H2 skeleton headings across sampled pages
    h2_counter: Counter[str] = Counter()
    h2_display: dict[str, str] = {}
    for sample in ok:
        seen_in_page: set[str] = set()
        for h2 in sample.h2_list:
            key = h2.lower().strip(" :?")
            if key and key not in seen_in_page:
                seen_in_page.add(key)
                h2_counter[key] += 1
                h2_display.setdefault(key, h2)

    if len(ok) >= 2:
        repeating = [h2_display[k] for k, cnt in h2_counter.most_common(8) if cnt >= 2]
        if not repeating:
            repeating = [h2_display[k] for k, _ in h2_counter.most_common(5)]
    else:
        repeating = [h2_display[k] for k, _ in h2_counter.most_common(5)]
    family.repeating_h2_skeleton = repeating

    avg_words = round(float(mean(s.word_count for s in ok)))
    avg_tables = round(float(mean(s.table_count for s in ok)), 1)
    avg_lists = round(float(mean(s.list_count for s in ok)), 1)
    avg_links = round(float(mean(s.internal_link_count for s in ok)), 1)

    schema_counts: Counter[str] = Counter()
    for s in ok:
        for st in set(s.schema_types):
            schema_counts[st] += 1

    family.avg_word_count = avg_words
    family.avg_table_count = avg_tables
    family.avg_list_count = avg_lists
    family.avg_internal_links = avg_links
    family.schema_types = [st for st, _ in schema_counts.most_common(6)]

    if avg_words < 400:
        family.template_quality = "Thin-Risk Template"
    elif avg_words >= 900 and (family.schema_types or avg_lists >= 2 or avg_tables >= 1):
        family.template_quality = "High-Depth pSEO"
    else:
        family.template_quality = "Standard Template"


async def sample_top_families(
    client: httpx.AsyncClient,
    families: list[PseoPageFamily],
    *,
    samples_per_family: int = 2,
    max_total_samples: int = 12,
    max_concurrency: int = 6,
) -> int:
    """Concurrently fetch sample pages for top competitor families and enrich them in-place."""
    if samples_per_family <= 0 or max_total_samples <= 0 or not families:
        return 0

    # Prioritize competitor families with highest pSEO confidence & scale
    ranked = sorted(
        families,
        key=lambda f: (0 if f.role == "competitor" else 1, -f.pseo_confidence, -f.url_count),
    )

    plan: list[tuple[PseoPageFamily, list[str]]] = []
    budget = max_total_samples
    for fam in ranked:
        if budget <= 0:
            break
        take = min(samples_per_family, budget, len(fam.sample_urls))
        if take <= 0:
            continue
        plan.append((fam, fam.sample_urls[:take]))
        budget -= take

    sem = asyncio.Semaphore(max_concurrency)

    async def _fetch_one(url: str) -> SamplePageBlueprint:
        async with sem:
            try:
                resp = await client.get(url)
                if resp.status_code >= 400:
                    return SamplePageBlueprint(
                        url=url, status_code=resp.status_code, error=f"HTTP {resp.status_code}"
                    )
                html_text = resp.content[:MAX_HTML_BYTES].decode(
                    resp.encoding or "utf-8", errors="replace"
                )
                return parse_sample_blueprint(str(resp.url), resp.status_code, html_text)
            except Exception as exc:  # noqa: BLE001
                return SamplePageBlueprint(url=url, error=f"{type(exc).__name__}")

    all_urls = [u for _, urls in plan for u in urls]
    fetched_list = await asyncio.gather(*(_fetch_one(u) for u in all_urls))
    by_url = dict(zip(all_urls, fetched_list, strict=False))

    total_ok = 0
    for fam, urls in plan:
        bps = [by_url[u] for u in urls]
        enrich_family_from_samples(fam, bps)
        total_ok += fam.sampled_count

    return total_ok
