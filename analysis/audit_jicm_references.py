"""Audit JICM manuscript citations and DOI metadata against Crossref."""

from __future__ import annotations

import json
import html
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "manuscript" / "JICM_Submission_Package"
MAIN = PACKAGE / "JICM_Anonymized_Main_Manuscript.docx"
REPORT = ROOT / "manuscript" / "JICM_Reference_Audit_Report.json"


def normalize_title(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html.unescape(text))
    text = re.sub(r"[^a-z0-9]+", " ", text.lower())
    text = re.sub(r"(?<=[a-z])\s+(?=\d)", "", text)
    return text.strip()


def extract_references(document: Document) -> list[dict[str, object]]:
    refs: list[dict[str, object]] = []
    for paragraph in document.paragraphs:
        text = " ".join(paragraph.text.split())
        match = re.match(r"^(\d+)\.\s+(.*)$", text)
        if not match or int(match.group(1)) > 47:
            continue
        number = int(match.group(1))
        reference = match.group(2)
        doi_match = re.search(
            r"(?:https://doi\.org/|doi:)(10\.\S+)",
            reference,
            re.IGNORECASE,
        )
        refs.append(
            {
                "number": number,
                "reference": reference,
                "doi": doi_match.group(1).rstrip(".,") if doi_match else None,
            }
        )
    return refs


def citation_order(document: Document) -> list[int]:
    order: list[int] = []
    for paragraph in document.paragraphs:
        for run in paragraph.runs:
            if not run.font.superscript or not run.text.strip():
                continue
            numbers = [int(x) for x in re.findall(r"\d+", run.text)]
            if len(numbers) == 2 and ("–" in run.text or "-" in run.text):
                numbers = list(range(numbers[0], numbers[1] + 1))
            for number in numbers:
                if number not in order:
                    order.append(number)
    return order


def crossref_record(doi: str) -> dict[str, object]:
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/")
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "JICM-manuscript-reference-audit/1.0 "
                "(mailto:noreply@example.com)"
            )
        },
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                message = json.load(response)["message"]
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    title = (message.get("title") or [""])[0]
    first_author = (message.get("author") or [{}])[0]
    author = " ".join(
        value
        for value in (first_author.get("given"), first_author.get("family"))
        if value
    )
    issued = message.get("issued", {}).get("date-parts", [[None]])
    year = issued[0][0] if issued and issued[0] else None
    return {
        "title": title,
        "first_author": author,
        "year": year,
        "journal": (message.get("container-title") or [""])[0],
        "volume": message.get("volume"),
        "issue": message.get("issue"),
        "page": message.get("page") or message.get("article-number"),
    }


def main() -> None:
    document = Document(MAIN)
    references = extract_references(document)
    numbers = [int(ref["number"]) for ref in references]
    missing_dois = [int(ref["number"]) for ref in references if not ref["doi"]]

    audit: list[dict[str, object]] = []
    for ref in references:
        number = int(ref["number"])
        doi = str(ref["doi"])
        status = "verified"
        remote: dict[str, object] = {}
        error = None
        try:
            remote = crossref_record(doi)
            manuscript_text = normalize_title(str(ref["reference"]))
            remote_title = normalize_title(str(remote["title"]))
            if remote_title and remote_title not in manuscript_text:
                longest = SequenceMatcher(
                    None, remote_title, manuscript_text
                ).find_longest_match(0, len(remote_title), 0, len(manuscript_text))
                title_match = longest.size / max(1, len(remote_title))
                if title_match < 0.72:
                    status = "title_conflict"
        except urllib.error.HTTPError as exc:
            status = "doi_not_resolved"
            error = f"HTTP {exc.code}"
        except Exception as exc:  # Network diagnostics belong in the report.
            status = "verification_error"
            error = str(exc)
        audit.append(
            {
                "number": number,
                "doi": doi,
                "status": status,
                "error": error,
                "crossref": remote,
            }
        )
        time.sleep(0.05)

    order = citation_order(document)
    report = {
        "audit": "Journal of Intensive Care Medicine reference and citation audit",
        "reference_count": len(references),
        "numbers_continuous_1_to_47": numbers == list(range(1, 48)),
        "references_without_doi": missing_dois,
        "all_dois_resolved": all(item["status"] == "verified" for item in audit),
        "title_conflicts": [
            item["number"] for item in audit if item["status"] == "title_conflict"
        ],
        "verification_failures": [
            {"number": item["number"], "status": item["status"], "error": item["error"]}
            for item in audit
            if item["status"] not in {"verified"}
        ],
        "citation_first_appearance_order": order,
        "citations_numbered_in_first_appearance_order": order == list(range(1, 48)),
        "references": audit,
    }
    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({key: report[key] for key in report if key != "references"}, indent=2))
    print(REPORT)


if __name__ == "__main__":
    main()
