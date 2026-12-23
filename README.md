# Sitemap Analyzer & Programmatic SEO Template Mapper

**Which page formats does a competitor repeat?** Group sitemap URLs into families, then inspect a sample of each family for recurring title and heading patterns. Use the results to decide which templates deserve a closer look.

[Run on Apify](https://apify.com/shui000/seo-pseo-architecture-template-mapper) · [View sample output](https://github.com/tomoxaomitomy2732-pixel/actor-examples/blob/main/pseo_architecture-result.json) · [Copy sample input](https://github.com/tomoxaomitomy2732-pixel/actor-examples/blob/main/pseo_architecture-input.json)

**Open Output → URL template inventory (CSV)** after a run. One row per URL family, largest first. Use the example URLs to verify each inferred pattern. Blank heading fields can mean no pages were sampled. The CSV uses the same analysis and adds no billing event.

**Small first run** — Two mapped domains and four sample pages cost $0.06. Set maxSamplePagesTotal to 0 to group URLs only. The longer example below uses more data.

## What a saved run found

A saved run grouped **3,000 sitemap URLs into 21 families** across Moz and Yoast. It sampled 12 pages. One Moz pattern, `/blog/how-to-{action}`, matched 78 URLs. Review actual examples before assuming they use the same template.

![Example dashboard for Sitemap Analyzer & Programmatic SEO Template Mapper](https://raw.githubusercontent.com/tomoxaomitomy2732-pixel/seo-pseo-architecture-template-mapper/main/assets/report-preview.png)

## Try the example

1. In Apify, open **Input** and switch to JSON. Paste the example below.
2. Check the pricing and set a spending limit before starting. Live results depend on which public pages respond.
3. Inspect `topCompetitorFamilies` in the summary. Compare the pattern, URL count and inferred title formula. Use the visual report to share your findings.

**Example cost** — 2 mapped domains × $0.02 + 12 sampled pages × $0.005 = **$0.10**. This assumes the listed events complete. See the Pricing tab for current rates.

```json
{
  "competitorDomains": [
    "https://moz.com/sitemap.xml",
    "https://yoast.com/sitemap_index.xml"
  ],
  "maxUrlsPerDomain": 1500,
  "maxSamplePagesTotal": 12,
  "includeFamilyDetails": true
}
```

## Read the output

| File or view | When to use it |
| --- | --- |
| `TEMPLATE_INVENTORY.csv` | One row per URL family, largest first. Use the example URLs to verify each inferred pattern. Blank heading fields can mean no pages were sampled. |
| `PSEO_ARCHITECTURE_REPORT.html` | Review the dashboard or print it to PDF. |
| `PSEO_ARCHITECTURE_BRIEF.md` | Share the findings with an editor when brief generation is enabled. |
| `PSEO_ARCHITECTURE_REPORT.json` | Inspect the full structured report. |
| Dataset | Export rows to CSV or JSON for further analysis. |

## Scope and limits

Use 1–6 competitor domains or XML sitemaps. Add targetDomain to compare your site. Set maxSamplePagesTotal to 0 for sitemap grouping alone. URL counts describe the scanned portion of the sitemap. They do not measure traffic or revenue.

The Actor reads public HTML. JavaScript-only content and blocked pages can leave gaps. Inspect failures before acting on the results.

## Automate the next step

For n8n, review the [example workflow](https://github.com/tomoxaomitomy2732-pixel/seo-pseo-architecture-template-mapper/tree/main/templates) and add your own credentials before use. Start with a manual run. The [example library](https://github.com/tomoxaomitomy2732-pixel/actor-examples) also includes offline previews for job monitoring, Shopify alerts and company research.
