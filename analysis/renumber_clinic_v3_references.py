"""Renumber CLINIC V3 references by first citation and reorder reference rows."""

from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_V3"
MD = PACK / "CLINIC_Manuscript_V3.md"
CSV = PACK / "references_verified_pubmed.csv"


def citation_numbers(text: str) -> list[int]:
    values = []
    for group in re.findall(r"\[([0-9]+(?:,[0-9]+)*)\]", text):
        values.extend(int(value) for value in group.split(","))
    return values


def main() -> None:
    text = MD.read_text(encoding="utf-8")
    narrative = text.split("## Tables", 1)[0]
    order = []
    for number in citation_numbers(narrative):
        if number not in order:
            order.append(number)
    if set(order) != set(range(1, 46)):
        raise RuntimeError(f"Incomplete old citation set: {sorted(set(range(1,46))-set(order))}")
    mapping = {old: new for new, old in enumerate(order, 1)}

    def replace_group(match: re.Match) -> str:
        values = [
            mapping[int(value)] for value in match.group(1).split(",")
        ]
        return "[" + ",".join(str(value) for value in values) + "]"

    body, references = text.split("## References", 1)
    body = re.sub(r"\[([0-9]+(?:,[0-9]+)*)\]", replace_group, body)
    reference_lines = {}
    for line in references.splitlines():
        match = re.match(r"^(\d+)\.\s+(.*)$", line.strip())
        if match:
            reference_lines[int(match.group(1))] = match.group(2)
    if len(reference_lines) != 45:
        raise RuntimeError(f"Expected 45 references, found {len(reference_lines)}")
    new_lines = []
    for new_number in range(1, 46):
        old_number = order[new_number - 1]
        new_lines.append(
            f"{new_number}. {reference_lines[old_number]}"
        )
    result = (
        body.rstrip()
        + "\n\n## References\n\n"
        + "\n\n".join(new_lines)
        + "\n"
    )
    MD.write_text(result, encoding="utf-8")

    with CSV.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 45:
        raise RuntimeError("Reference CSV must contain 45 rows")
    reordered = [rows[old_number - 1] for old_number in order]
    with CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(reordered)

    new_order = citation_numbers(result.split("## Tables", 1)[0])
    first_seen = []
    for number in new_order:
        if number not in first_seen:
            first_seen.append(number)
    if first_seen != list(range(1, 46)):
        raise RuntimeError("References are not ordered by first citation")
    print("Renumbered 45 references by first citation")


if __name__ == "__main__":
    main()
