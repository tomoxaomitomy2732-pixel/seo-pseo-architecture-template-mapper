import csv
import io


def cell(value):
    if isinstance(value, list):
        value = " | ".join(str(x) for x in value)
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def rows(report):
    header = [
        "domain",
        "pattern",
        "pages",
        "share_percent",
        "sample_count",
        "title_formula",
        "h1_formula",
        "repeating_h2",
        "example_urls",
    ]
    yield header
    for row in sorted(report, key=lambda x: -x["urlCount"]):
        yield [
            row["domain"],
            row["urlPattern"],
            row["urlCount"],
            row["shareOfSitePct"],
            row["sampledCount"],
            row.get("inferredTitleFormula"),
            row.get("inferredH1Formula"),
            row.get("repeatingH2Skeleton"),
            row.get("sampleUrls", [])[:3],
        ]


def review_csv(report):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerows([cell(v) for v in row] for row in rows(report))
    return stream.getvalue().encode("utf-8-sig")
