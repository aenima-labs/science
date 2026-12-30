"""Refresh the popularity numbers in datasets.csv and the tables in README.md.

Run from this folder: python3 collect.py   (standard library only, about a minute)
"""
import concurrent.futures
import csv
import datetime
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HF = "https://huggingface.co/api/datasets/"
OPENALEX = "https://api.openalex.org/works?"
YEAR = 2026
HALVES = {"named_h1": ("2026-01-01", "2026-06-30"), "named_h2": ("2026-07-01", "2026-12-31")}


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=40) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as error:
            if error.code in (401, 403, 404):
                raise
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"no answer from {url}")


def key(title):
    return re.sub(r"\W", "", title or "").lower()[:40]


def refresh(row):
    if row["hf"]:
        card = get(HF + row["hf"])
        row["downloads_30d"], row["likes"] = card["downloads"], card["likes"]
        tags = [tag[8:] for tag in card["tags"] if tag.startswith("license:")]
        if not row["licence"]:
            row["licence"] = ", ".join(tags) or "not stated on the card"
    if row["openalex_title"]:
        # The first words are enough, and numbers such as 3,632 break the search.
        title = " ".join(re.sub(r"[^\w\s-]", " ", row["openalex_title"]).split()[:6])
        query = {"filter": "title.search:" + title, "per-page": 50,
                 "select": "title,cited_by_count,counts_by_year"}
        works = [w for w in get(OPENALEX + urllib.parse.urlencode(query))["results"]
                 if key(w["title"]) == key(row["openalex_title"])]
        if works:
            row["citations"] = sum(w["cited_by_count"] for w in works)
            row["citations_2026"] = sum(y["cited_by_count"] for w in works
                                        for y in w["counts_by_year"] if y["year"] == YEAR)
    if row["phrase"]:
        for column, (start, end) in HALVES.items():
            query = {"filter": f'title_and_abstract.search:"{row["phrase"]}",'
                               f"from_publication_date:{start},to_publication_date:{end}",
                     "per-page": 1, "select": "id"}
            row[column] = get(OPENALEX + urllib.parse.urlencode(query))["meta"]["count"]
    return row


def number(value):
    return f"{int(value):,}" if value not in ("", None) else "–"


def table(rows):
    out, area = [], None
    for row in rows:
        if row["area"] != area:
            area = row["area"]
            out += ["", f"### {area}", "",
                    "| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes "
                    "| Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |",
                    "|---|---|---|---|---|---|---|---|---|---|---|"]
        link = (f"https://huggingface.co/datasets/{row['hf']}" if row["hf"]
                else f"https://arxiv.org/abs/{row['arxiv']}")
        name = f"[{row['name']}]({link})"
        if row["hf"] and row["arxiv"]:
            name += f" ([paper](https://arxiv.org/abs/{row['arxiv']}))"
        cited = f"{number(row['citations'])} ({number(row['citations_2026'])})" if row["citations"] != "" else "–"
        loads = f"{number(row['downloads_30d'])}, {number(row['likes'])}" if row["hf"] else "–"
        named = f"{number(row['named_h1'])} → {number(row['named_h2'])}" if row["phrase"] else "–"
        cells = [f"{name}, {row['released'][:7]}", row["what"], row["size"], row["origin"], cited, loads, named,
                 row["sample"], row["licence"], row["laptop"], row["open"] or "–"]
        out.append("| " + " | ".join(str(cell) for cell in cells) + " |")
    return "\n".join(out)


def main():
    with open("datasets.csv", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(refresh, rows))
    with open("datasets.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with open("README.md", encoding="utf-8") as file:
        text = file.read()
    start, end = "<!-- tables -->", "<!-- /tables -->"
    head, rest = text.split(start)
    tail = rest.split(end)[1]
    day = datetime.date.today().isoformat()
    with open("README.md", "w", encoding="utf-8") as file:
        file.write(f"{head}{start}\n\nNumbers read on {day}.\n{table(rows)}\n\n{end}{tail}")


if __name__ == "__main__":
    main()
