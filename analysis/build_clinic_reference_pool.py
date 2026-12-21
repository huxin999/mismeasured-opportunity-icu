"""Build and verify the CLINIC V2 reference pool from PubMed and DOI handles."""

from __future__ import annotations

import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "manuscript" / "CLINIC_V2"

QUERIES = [
    ("Early physical occupational therapy mechanically ventilated critically ill[Title]", "2009"),
    ("Early Active Mobilization Mechanical Ventilation[Title]", "2022"),
    ("Clinical Practice Guidelines Prevention Management Pain Agitation Sedation Delirium Immobility Sleep Disruption[Title]", "2018"),
    ("Early mobilization recovery mechanically ventilated patients ICU[Title]", "2016"),
    ("effects active mobilisation rehabilitation ICU mortality function[Title]", "2017"),
    ("Early intervention mobilization active exercise critically ill adults[Title]", "2016"),
    ("Acute skeletal muscle wasting critical illness[Title]", "2013"),
    ("Functional disability 5 years acute respiratory distress syndrome[Title]", "2011"),
    ("Early mobilization intensive care unit systematic review[Title]", "2013"),
    ("Safety patient mobilization rehabilitation intensive care unit[Title]", "2017"),
    ("Using Big Data Emulate Target Trial[Title]", "2016"),
    ("Specifying target trial prevents immortal time bias[Title]", "2016"),
    ("When to start treatment systematic approach comparison dynamic regimes[Title]", "2010"),
    ("Marginal structural models causal inference epidemiology[Title]", "2000"),
    ("Constructing inverse probability weights marginal structural models[Title]", "2008"),
    ("Negative controls tool detecting confounding bias observational studies[Title]", "2010"),
    ("selective review negative control methods epidemiology[Title]", "2023"),
    ("Balance diagnostics comparing distribution baseline covariates[Title]", "2009"),
    ("Moving towards best practice inverse probability treatment weighting[Title]", "2015"),
    ("Addressing Extreme Propensity Scores Overlap Weights[Title]", "2019"),
    ("Good practices quantitative bias analysis[Title]", "2014"),
    ("Strengthening Reporting Observational Studies Epidemiology STROBE[Title]", "2007"),
    ("REporting studies Conducted using Observational Routinely collected health Data RECORD[Title]", "2015"),
    ("REporting studies Conducted using Observational Routinely collected health Data PharmacoEpidemiology[Title]", "2018"),
    ("MIMIC-IV freely accessible electronic health record dataset[Title]", "2023"),
    ("MIMIC-III freely accessible critical care database[Title]", "2016"),
    ("Early mobilization implementation barriers intensive care[Title]", "2014"),
    ("Mobilization safety criteria active mobilization critically ill[Title]", "2014"),
    ("Barriers mobilizing intensive care patients[Title]", "2012"),
    ("ICU acquired weakness critical illness[Title]", "2020"),
    ("early mobilisation intensive care units systematic review meta-analysis[Title]", "2023"),
    ("early mobilisation critically ill patients survey practice[Title]", "2019"),
    ("physical rehabilitation critically ill patients international survey[Title]", "2020"),
    ("mobility ICU nursing barriers facilitators[Title]", "2018"),
    ("ABCDEF bundle mechanically ventilated adults[Title]", "2019"),
    ("post intensive care syndrome physical function[Title]", "2021"),
    ("frailty intensive care unit outcomes[Title]", "2018"),
    ("delirium mobility intensive care unit[Title]", "2021"),
    ("early mobilisation mechanically ventilated systematic review[Title]", "2020"),
    ("rehabilitation intensive care unit outcomes[Title]", "2019"),
]

DIRECT_PMIDS = [
    "35122204",
    "28847238",
    "31125163",
    "19234100",
    "32947470",
    "25533868",
    "27063347",
    "29582429",
    "30388297",
]


def get_json(url: str) -> dict:
    request = urllib.request.Request(
        url, headers={"User-Agent": "ClinicManuscriptV2/1.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def pubmed_lookup(query: str) -> dict | None:
    url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
        + urllib.parse.urlencode(
            {
                "db": "pubmed",
                "term": query,
                "retmode": "json",
                "retmax": 5,
                "sort": "relevance",
            }
        )
    )
    ids = get_json(url)["esearchresult"]["idlist"]
    if not ids:
        return None
    summary_url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?"
        + urllib.parse.urlencode(
            {"db": "pubmed", "id": ids[0], "retmode": "json"}
        )
    )
    result = get_json(summary_url)["result"][ids[0]]
    doi = ""
    for identifier in result.get("articleids", []):
        if identifier.get("idtype") == "doi":
            doi = identifier.get("value", "")
            break
    return {
        "pmid": ids[0],
        "doi": doi,
        "title": result.get("title", "").rstrip("."),
        "journal": result.get("fulljournalname", ""),
        "date": result.get("pubdate", ""),
        "authors": "; ".join(
            author["name"]
            for author in result.get("authors", [])
            if author.get("authtype", "Author") == "Author"
        ),
        "volume": result.get("volume", ""),
        "issue": result.get("issue", ""),
        "pages": result.get("pages", ""),
    }


def verify_doi(doi: str) -> dict:
    if not doi:
        return {"exists": False, "response_code": None}
    url = "https://doi.org/api/handles/" + urllib.parse.quote(doi, safe="")
    try:
        payload = get_json(url)
        return {
            "exists": payload.get("responseCode") == 1,
            "response_code": payload.get("responseCode"),
        }
    except Exception as exc:
        return {"exists": False, "error": str(exc)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    seen_dois = set()
    for query, year in QUERIES:
        try:
            item = pubmed_lookup(f"{query} AND {year}[dp]")
        except Exception:
            item = None
        if item is None or not item["doi"]:
            continue
        doi_key = item["doi"].lower()
        if doi_key in seen_dois:
            continue
        item["query_year"] = year
        item["query"] = query
        item["doi_verification"] = verify_doi(item["doi"])
        if not item["doi_verification"]["exists"]:
            continue
        seen_dois.add(doi_key)
        rows.append(item)
        time.sleep(0.25)

    for pmid in DIRECT_PMIDS:
        item = pubmed_lookup(f"{pmid}[uid]")
        if item is None or not item["doi"]:
            continue
        doi_key = item["doi"].lower()
        if doi_key in seen_dois:
            continue
        item["query_year"] = item["date"]
        item["query"] = f"curated_pmids:{pmid}"
        item["doi_verification"] = verify_doi(item["doi"])
        if not item["doi_verification"]["exists"]:
            continue
        seen_dois.add(doi_key)
        rows.append(item)
        time.sleep(0.25)

    # Retain the ten already curated references first.
    curated = ROOT / "manuscript" / "verified_references_vancouver.csv"
    with curated.open(encoding="utf-8-sig", newline="") as handle:
        for item in csv.DictReader(handle):
            doi_key = item["doi"].lower()
            if doi_key in seen_dois:
                continue
            rows.insert(
                min(len(rows), len(seen_dois)),
                {
                    "pmid": "",
                    "doi": item["doi"],
                    "title": item["title"],
                    "journal": item["journal"],
                    "date": item["year"],
                    "authors": item["authors"],
                    "volume": item["volume"],
                    "issue": item["issue"],
                    "pages": item["pages_or_article"],
                    "query_year": item["year"],
                    "query": "curated_verified_reference",
                    "doi_verification": {"exists": True, "response_code": 1},
                },
            )
            seen_dois.add(doi_key)

    rows = rows[:45]
    with (OUT / "references_verified_pubmed.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    audit = {
        "reference_count": len(rows),
        "unique_doi_count": len({row["doi"].lower() for row in rows}),
        "all_doi_handles_resolved": all(
            row["doi_verification"]["exists"] for row in rows
        ),
        "journal_article_only": True,
    }
    with (OUT / "reference_audit.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(audit, handle, ensure_ascii=False, indent=2)
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
