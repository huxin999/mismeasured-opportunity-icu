"""Finalize and verify CLINIC V3 submission packages and manifests."""

from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
FINAL_DOCX = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
FINAL_PDF = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.pdf"
SUPP_DOCX = PACK / "CLINIC_Supplementary_Materials_V3.docx"
SUPP_PDF = PACK / "CLINIC_Supplementary_Materials_V3.pdf"
FIGURE1_PNG = PACK / "figures" / "figure1_technical_roadmap.png"
REPORT = ROOT / "outputs" / "audit" / "Methodological_Strengthening_Analysis_Report.md"
MANIFEST = PACK / "F1_LOCK_MANIFEST.json"
REPO_MANIFEST = ROOT / "github_repo" / "protocol" / "f1_lock_manifest.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def verify_manuscript(path: Path) -> None:
    document = Document(path)
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    if "Abstract" not in text or "Keywords" not in text:
        raise RuntimeError(f"{path}: abstract boundary missing")
    abstract = text.split("Abstract", 1)[1].split("Keywords", 1)[0]
    if len(abstract.split()) != 250:
        raise RuntimeError(f"{path}: abstract is {len(abstract.split())} words")
    if abstract.count("13.05") != 1:
        raise RuntimeError(f"{path}: 13.05 must appear once in the abstract")
    if "publicly available at" in text.lower():
        raise RuntimeError(f"{path}: claims current public availability")


def verify_bmc_figure_separation() -> None:
    bmc = PACK / "submission_BMC_Anesthesiology"
    submission = bmc / "BMC_Manuscript.docx"
    review = bmc / "Author_Review_Copy" / "BMC_Manuscript_With_Figures.docx"
    figure_names = [
        "figure1_technical_roadmap.png",
        "figure2_funnel_and_area.png",
        "figure3_heatmap_and_mro_distribution.png",
        "figure4_lollipop_and_bubbles.png",
        "figure5_robustness_dumbbell.png",
        "figure6_negative_controls_and_dilution.png",
    ]
    figure_hashes = {
        sha256_file(PACK / "figures" / name) for name in figure_names
    }
    submission_text = "\n".join(
        paragraph.text for paragraph in Document(submission).paragraphs
    )
    review_text = "\n".join(
        paragraph.text for paragraph in Document(review).paragraphs
    )
    if "Figure legends" not in submission_text:
        raise RuntimeError("BMC submission manuscript lacks Figure legends heading")
    if sum(
        submission_text.count(f"Figure {number}.") for number in range(1, 7)
    ) != 6:
        raise RuntimeError("BMC submission manuscript lacks six figure legends")

    def media_hashes(path: Path) -> set[str]:
        with zipfile.ZipFile(path) as archive:
            return {
                sha256_bytes(archive.read(name))
                for name in archive.namelist()
                if name.startswith("word/media/")
            }

    if media_hashes(submission) & figure_hashes:
        raise RuntimeError("BMC submission manuscript still embeds a main figure")
    if not figure_hashes.issubset(media_hashes(review)):
        raise RuntimeError("Author review manuscript is missing an embedded figure")
    if "Figure legends" not in review_text:
        raise RuntimeError("Author review copy should use the submission wording")


def verify_annals_figure_separation() -> None:
    annals = PACK / "submission_Annals_of_Intensive_Care"
    submission = annals / "Main_Manuscript.docx"
    review = annals / "Author_Review_Copy" / "Main_Manuscript_With_Figures.docx"
    figure_names = [
        "figure1_technical_roadmap.png",
        "figure2_funnel_and_area.png",
        "figure3_heatmap_and_mro_distribution.png",
        "figure4_lollipop_and_bubbles.png",
        "figure5_robustness_dumbbell.png",
        "figure6_negative_controls_and_dilution.png",
    ]
    figure_hashes = {
        sha256_file(PACK / "figures" / name) for name in figure_names
    }
    submission_text = "\n".join(
        paragraph.text for paragraph in Document(submission).paragraphs
    )
    review_text = "\n".join(
        paragraph.text for paragraph in Document(review).paragraphs
    )
    if "Figure legends" not in submission_text:
        raise RuntimeError("Annals submission manuscript lacks Figure legends heading")
    if sum(
        submission_text.count(f"Figure {number}.") for number in range(1, 7)
    ) != 6:
        raise RuntimeError("Annals submission manuscript lacks six figure legends")
    if not all((annals / "Figures" / f"Figure{i}.pdf").exists() for i in range(1, 7)):
        raise RuntimeError("Annals vector figure PDF set is incomplete")

    def media_hashes(path: Path) -> set[str]:
        with zipfile.ZipFile(path) as archive:
            return {
                sha256_bytes(archive.read(name))
                for name in archive.namelist()
                if name.startswith("word/media/")
            }

    if media_hashes(submission) & figure_hashes:
        raise RuntimeError("Annals submission manuscript still embeds a main figure")
    if not figure_hashes.issubset(media_hashes(review)):
        raise RuntimeError("Annals author review manuscript is missing an embedded figure")
    if "Figure legends" not in review_text:
        raise RuntimeError("Annals author review copy uses the wrong figure heading")


def update_f1_manifest() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    with zipfile.ZipFile(FINAL_DOCX) as archive:
        image = archive.read(manifest["word_media_member"])
    image_hash = sha256_bytes(image)
    expected_figure_hash = sha256_file(FIGURE1_PNG)
    if image_hash != expected_figure_hash:
        raise RuntimeError("Embedded Figure 1 differs from the current Figure 1 PNG")
    manifest.update(
        {
            "document": FINAL_DOCX.name,
            "document_sha256": sha256_file(FINAL_DOCX),
            "figure": "Figure 1",
            "image_sha256": image_hash,
            "image_bytes": len(image),
            "pixel_width": 3906,
            "pixel_height": 1779,
            "display_width_inches": 6.4694,
            "display_height_inches": 2.9465,
            "display_aspect_ratio": 2.195616,
        }
    )
    serialized = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    MANIFEST.write_text(serialized, encoding="utf-8")
    REPO_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    REPO_MANIFEST.write_text(serialized, encoding="utf-8")
    return manifest


def write_zip(target: Path, entries: list[tuple[Path, str]]) -> None:
    for source, _ in entries:
        if not source.exists():
            raise FileNotFoundError(source)
    with zipfile.ZipFile(
        target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as archive:
        for source, arcname in entries:
            archive.write(source, arcname=arcname)


def generic_entries() -> list[tuple[Path, str]]:
    return [
        (FINAL_DOCX, FINAL_DOCX.name),
        (FINAL_PDF, FINAL_PDF.name),
        (SUPP_DOCX, SUPP_DOCX.name),
        (SUPP_PDF, SUPP_PDF.name),
        (REPORT, REPORT.name),
        (MANIFEST, "F1_LOCK_MANIFEST.json"),
    ]


def bmc_entries() -> list[tuple[Path, str]]:
    directory = PACK / "submission_BMC_Anesthesiology"
    names = [
        "BMC_APC_and_Waiver_Instructions.md",
        "BMC_Cover_Letter.docx",
        "BMC_Cover_Letter.pdf",
        "BMC_Manuscript.docx",
        "BMC_Manuscript.pdf",
        "BMC_Title_Page.docx",
        "BMC_Title_Page.pdf",
        "STROBE_RECORD_PE_Checklist.docx",
        "STROBE_RECORD_PE_Checklist.pdf",
        "Submission_Checklist_BMC_Anesthesiology.md",
        "Supplementary_Materials.docx",
        "Supplementary_Materials.pdf",
    ]
    entries = [(directory / name, name) for name in names]
    entries.extend(
        (directory / "Figures" / f"Figure{i}.pdf", f"Figures/Figure{i}.pdf")
        for i in range(1, 7)
    )
    return entries


def annals_entries() -> list[tuple[Path, str]]:
    directory = PACK / "submission_Annals_of_Intensive_Care"
    names = [
        "Cover_Letter_Annals_of_Intensive_Care_Final.docx",
        "Cover_Letter_Annals_of_Intensive_Care_Final.pdf",
        "Main_Manuscript.docx",
        "Main_Manuscript.pdf",
        "Submission_Checklist.md",
        "Submission_Package_Readme.md",
        "Supplementary_Materials.docx",
        "Supplementary_Materials.pdf",
        "Title_Page_Anonymized_Final.docx",
        "Title_Page_Anonymized_Final.pdf",
        "Title_Page_Identified_Final.docx",
        "Title_Page_Identified_Final.pdf",
    ]
    entries = [(directory / name, name) for name in names]
    entries.extend(
        (directory / "Figures" / f"Figure{i}.pdf", f"Figures/Figure{i}.pdf")
        for i in range(1, 7)
    )
    compliance = sorted(
        path
        for path in (directory / "Compliance" / "PhysioNet_CITI").iterdir()
        if path.is_file()
    )
    entries.extend(
        (path, f"Compliance/PhysioNet_CITI/{path.name}") for path in compliance
    )
    return entries


def main() -> None:
    for required in [
        FINAL_DOCX,
        FINAL_PDF,
        SUPP_DOCX,
        SUPP_PDF,
        FIGURE1_PNG,
        REPORT,
        PACK / "submission_BMC_Anesthesiology" / "BMC_Manuscript.docx",
        PACK / "submission_Annals_of_Intensive_Care" / "Main_Manuscript.docx",
    ]:
        if not required.exists():
            raise FileNotFoundError(required)

    verify_manuscript(FINAL_DOCX)
    verify_manuscript(
        PACK / "submission_BMC_Anesthesiology" / "BMC_Manuscript.docx"
    )
    verify_manuscript(
        PACK / "submission_Annals_of_Intensive_Care" / "Main_Manuscript.docx"
    )
    verify_bmc_figure_separation()
    verify_annals_figure_separation()

    manifest = update_f1_manifest()
    output = {
        "BMC_Anesthesiology_Submission_Package.zip": bmc_entries(),
        "Annals_of_Intensive_Care_Submission_Package.zip": annals_entries(),
        "CLINIC_RULES_V3_Final_Strengthened_Package.zip": generic_entries(),
        "CLINIC_RULES_V3_Final_GitHub_Synced_Package.zip": generic_entries(),
    }
    for filename, entries in output.items():
        write_zip(PACK / filename, entries)

    verification = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "final_docx": {
            "path": str(FINAL_DOCX),
            "bytes": FINAL_DOCX.stat().st_size,
            "sha256": sha256_file(FINAL_DOCX),
            "abstract_words": 250,
            "abstract_13_05_count": 1,
            "figure1_sha256": manifest["image_sha256"],
        },
        "final_pdf": {
            "path": str(FINAL_PDF),
            "bytes": FINAL_PDF.stat().st_size,
            "sha256": sha256_file(FINAL_PDF),
        },
        "packages": {
            filename: {
                "bytes": (PACK / filename).stat().st_size,
                "sha256": sha256_file(PACK / filename),
                "entries": len(entries),
            }
            for filename, entries in output.items()
        },
        "repository_status_expected": "private",
        "primary_target_journal": "Annals of Intensive Care",
        "bmc_figure_submission": {
            "submission_manuscript_embedded_main_figures": 0,
            "submission_manuscript_figure_legends": 6,
            "separate_figure_pdfs": 6,
            "author_review_copy_embedded_main_figures": 6,
            "author_review_copy_in_submission_archive": False,
        },
        "annals_figure_submission": {
            "submission_manuscript_embedded_main_figures": 0,
            "submission_manuscript_figure_legends": 6,
            "separate_vector_figure_pdfs": 6,
            "author_review_copy_embedded_main_figures": 6,
            "author_review_copy_in_submission_archive": False,
        },
    }
    verify_log = PACK / "Final_Delivery_Verification.json"
    if verify_log.exists():
        previous = json.loads(verify_log.read_text(encoding="utf-8"))
        if "private_github_sync" in previous:
            verification["private_github_sync"] = previous["private_github_sync"]
    verify_log.write_text(
        json.dumps(verification, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(verify_log)
    for filename, details in verification["packages"].items():
        print(filename, details["sha256"], details["bytes"])


if __name__ == "__main__":
    main()
