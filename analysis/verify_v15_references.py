"""Query Crossref and Europe PMC for metadata candidates for V15 references.

The output is a candidate-discovery register, not an automatic assertion that
every returned item supports the manuscript claim. Matching candidates require
human/source-level verification before citation.
"""

from __future__ import annotations

import json
import re
import time
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "literature"
OUT.mkdir(parents=True, exist_ok=True)

REFERENCES = [
    (1, "Eligibility for Early Mobilization in Mechanically Ventilated Adults: A Multicenter Study", "10.1093/annalsats/aaoag326"),
    (2, "Dose reporting and dose-stratified effects of early mobilization in mechanically ventilated adult ICU patients: a systematic review and meta-analysis", ""),
    (3, "Validation of days at home as an outcome measure after surgery: a prospective cohort study in Australia", ""),
    (4, "Days at home after surgery as a perioperative outcome: scoping review and recommendations for use in health services research", ""),
    (5, "Hospital costs and factors associated with days alive and at home after surgery (DAH30)", "10.5694/mja2.51658"),
    (6, "Association of days alive and at home at day 90 after ICU admission with mortality and physical function: a prospective cohort", "10.1001/jamanetworkopen.2023.3265"),
    (7, "Rejection of DAOH30 and recommendation of DAOH90 for ICU-based studies: a national cohort using the ANZICS registry", ""),
    (8, "Quantifying mobility in the ICU: comparison of electronic health record documentation and accelerometer-based sensors to clinician-annotated video", ""),
    (9, "Early achieved ambulation is associated with reduced venous thromboembolism among hospitalised medicine patients", "10.1136/bmjqs-2026-020720"),
    (10, "Impact of mobilization dose on outcome of critically ill patients receiving mechanical ventilation: a target trial emulation using data from the TEAM trial", ""),
    (11, "Mobilizing smarter, not harder: optimizing mobilization in critical illness", ""),
    (12, "Association of synergistic trajectories between early mobilization potential and actual implementation with clinical outcomes among ICU patients with pneumonia", ""),
    (13, "Care phenotypes and correlated missed nursing care tasks in mechanically ventilated ICU patients: a retrospective cohort using MIMIC-IV", ""),
    (14, "Behavioral telemetry in the ICU: missing orientation assessment predicts mortality in patients with low acute physiologic derangement", "10.64898/2026.02.23.26346916"),
    (15, "A cross-sectional study of early mobility practice in intensive care units in Sarawak Hospitals, Malaysia", "10.1002/nop2.619"),
    (16, "What are the barriers to mobilizing intensive care patients?", ""),
    (17, "Potentially avoidable surgical intensive care unit admissions and disposition delays", ""),
    (18, "Core concepts in pharmacoepidemiology: quantitative bias analysis", "10.1002/pds.70026"),
    (19, "Negative controls: concepts and caveats", "10.1177/09622802231181230"),
    (20, "MIMIC-IV, a freely accessible electronic health record dataset", ""),
]


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def sim(a: str, b: str) -> float:
    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def get_json(url: str) -> dict | None:
    req = Request(url, headers={"User-Agent": "MismeasuredOpportunity/0.1 (research metadata check)"})
    try:
        with urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def crossref_by_doi(doi: str) -> dict | None:
    data = get_json(f"https://api.crossref.org/works/{quote_plus(doi)}")
    return data.get("message") if data else None


def crossref_by_title(title: str) -> list[dict]:
    data = get_json(
        "https://api.crossref.org/works?rows=5&query.title=" + quote_plus(title)
    )
    items = data.get("message", {}).get("items", []) if data else []
    return items


def epmc_by_title(title: str) -> list[dict]:
    data = get_json(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize=5&query=TITLE:%22"
        + quote_plus(title)
        + "%22"
    )
    return data.get("resultList", {}).get("result", []) if data else []


def main() -> None:
    rows = []
    for ref_id, title, supplied_doi in REFERENCES:
        cr_items = []
        exact_cr = None
        if supplied_doi:
            exact_cr = crossref_by_doi(supplied_doi)
            if exact_cr:
                cr_items.append(exact_cr)
        time.sleep(0.15)
        if len(cr_items) < 5:
            cr_items.extend(crossref_by_title(title)[:5])
        time.sleep(0.15)
        ep_items = epmc_by_title(title)

        cr_best = None
        cr_best_sim = -1.0
        for item in cr_items:
            candidate_title = " ".join(item.get("title", []))
            score = sim(title, candidate_title)
            if score > cr_best_sim:
                cr_best_sim = score
                cr_best = item

        ep_best = None
        ep_best_sim = -1.0
        for item in ep_items:
            candidate_title = item.get("title", "")
            score = sim(title, candidate_title)
            if score > ep_best_sim:
                ep_best_sim = score
                ep_best = item

        if exact_cr and sim(title, " ".join(exact_cr.get("title", []))) >= 0.75:
            status = "supplied DOI resolves with close title"
        elif max(cr_best_sim, ep_best_sim) >= 0.90:
            status = "strong title candidate"
        elif max(cr_best_sim, ep_best_sim) >= 0.75:
            status = "partial title candidate"
        else:
            status = "not confirmed"

        rows.append(
            {
                "v15_ref_id": ref_id,
                "v15_title": title,
                "supplied_doi": supplied_doi,
                "auto_status": status,
                "crossref_title": " ".join(cr_best.get("title", [])) if cr_best else "",
                "crossref_title_similarity": round(cr_best_sim, 4) if cr_best else None,
                "crossref_journal": " ".join(cr_best.get("container-title", [])) if cr_best else "",
                "crossref_year": (
                    cr_best.get("published", {}).get("date-parts", [[None]])[0][0]
                    if cr_best
                    else None
                ),
                "crossref_doi": cr_best.get("DOI", "") if cr_best else "",
                "epmc_title": ep_best.get("title", "") if ep_best else "",
                "epmc_title_similarity": round(ep_best_sim, 4) if ep_best else None,
                "epmc_journal": (
                    ep_best.get("journalTitle", "") if ep_best else ""
                ),
                "epmc_year": ep_best.get("pubYear", "") if ep_best else "",
                "epmc_pmid": ep_best.get("pmid", "") if ep_best else "",
                "epmc_pmcid": ep_best.get("pmcid", "") if ep_best else "",
                "epmc_doi": ep_best.get("doi", "") if ep_best else "",
            }
        )

    df = pd.DataFrame(rows)
    out = OUT / "v15_reference_metadata_candidates.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(df[["v15_ref_id", "auto_status", "crossref_title_similarity", "crossref_doi", "epmc_title_similarity", "epmc_doi"]].to_string(index=False))


if __name__ == "__main__":
    main()

