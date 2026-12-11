# Competitor Programmatic SEO (pSEO) Architecture & Template Mapper

**Reverse-engineer your competitors' entire programmatic SEO (pSEO) strategy in seconds — without crawling thousands of pages or spinning up heavy browsers.**

Built for **SEO strategists, SaaS growth teams, pSEO builders, n8n/Make workflows, and AI Agents (MCP-ready)**. Pass 1–6 competitor domains or XML sitemaps (plus your optional target domain) to automatically cluster thousands of URLs into scalable page families, reverse-engineer their Title/H1 formulas and repeating H2 skeletons, and get an executive **Visual HTML/PDF Dashboard** + structured **JSON Dataset**.

![Competitor pSEO Architecture & Template Dashboard Preview](https://raw.githubusercontent.com/tomoxaomitomy2732-pixel/seo-pseo-architecture-template-mapper/main/assets/report-preview.png)

---

## What This Actor Uncovers Automatically

1. **Automatic Sitemap & URL Pattern Clustering (Zero Browser Overhead)**
   - Reads `/robots.txt`, `/sitemap_index.xml`, `/sitemap.xml`, and `.xml.gz` files to ingest up to **5,000 URLs per domain** in seconds.
   - Automatically clusters URLs into scalable pSEO page families (`/integrations/{slug}`, `/compare/{a}-vs-{b}`, `/alternatives/{brand}-alternatives`, `/templates/{slug}`, `/glossary/{term}`, `/tools/{topic}-tool`, `/learn/seo/{slug}`).
   - Classifies each family into business **pSEO Archetypes**, computes a **0–100 pSEO Confidence Score**, and tracks 90-day / 365-day publishing velocity from `<lastmod>`.
2. **Smart Template Sampling & Formula Reverse-Engineering**
   - Fetches only 2–4 representative pages per top pSEO family (keeping runtime fast and compute tiny) to infer:
     - **Dynamic Title & H1 Formulas** (e.g., `"What Is {Variable}? - Brand"`, `"{Variable} vs {Variable}: Pricing & Features"`)
     - **Repeating H2 Section Skeletons**
     - **Schema.org JSON-LD Types**, average word depth, lists/tables, internal links, and **Template Quality Verdict** (`High-Depth pSEO`, `Standard Template`, or `Thin-Risk Template` — ideal targets to outrank!).
3. **Cross-Competitor Opportunity Gap Matrix**
   - **Gap Analysis Mode** (`targetDomain` + `competitorDomains`): Pinpoints `UNEXPLOITED_GAP` and `UNDERINVESTED` pSEO archetypes where competitors operate hundreds of pages and your domain has zero.
   - **Competitor Teardown Mode** (`competitorDomains` only): Maps every competitor's pSEO footprint and top scalable blueprints.

---

## Input Example

```json
{
  "competitorDomains": [
    "https://moz.com/sitemap.xml",
    "https://yoast.com/sitemap_index.xml"
  ],
  "maxUrlsPerDomain": 1500,
  "minFamilySize": 5,
  "samplesPerFamily": 2,
  "maxSamplePagesTotal": 12,
  "includeFamilyDetails": true,
  "includeMarkdownBrief": true
}
```

---

## Output Formats

1. **`PSEO_ARCHITECTURE_REPORT.html` (Visual Dashboard / Print PDF)**: Inline SVG archetype scale chart, Domain Footprint table, Opportunity Gap Matrix, and Reverse-Engineered Template Blueprint Cards.
2. **Default Dataset (JSON / CSV / Excel)**: Top-level summary record + individual `family` rows with `urlPattern`, `archetype`, `urlCount`, `pseoConfidence`, `inferredTitleFormula`, `repeatingH2Skeleton`, `avgWordCount`, and `schemaTypes`.
3. **`PSEO_ARCHITECTURE_BRIEF.md` & `PSEO_ARCHITECTURE_REPORT.json`**: Ready for Notion docs, n8n workflows (`templates/n8n-pseo-competitor-mapper-workflow.json`), and MCP AI Agents.

---

## Complete Your 3-Step Automated SEO/GEO Suite

1. **Discover Scalable Templates (This Actor)**: Reverse-engineer competitor pSEO URL families, Title formulas, and unexploited archetypes.
2. **Design Winning Page Outlines**: Feed competitor sample URLs into **[Competitor Content Gap, GEO & Link Structure Analyzer](https://apify.com/shui000/seo-geo-content-gap-analyzer)** to uncover missing H2s, Schema.org gaps, internal link hubs, and AI Search (GEO) signals.
3. **Prevent Overlap as You Scale**: Run **[SEO Keyword Cannibalization & Content Decay Auditor](https://apify.com/shui000/seo-cannibalization-content-decay-auditor)** on your own sitemap to catch overlapping programmatic pages and aging content automatically.

---

## Transparent Pay-Per-Event Pricing

- **`domain-mapped`** (Primary): Charged once per successfully mapped domain sitemap (unreachable domains are never charged).
- **`template-sampled`**: Charged once per successfully fetched & reverse-engineered template sample page.
