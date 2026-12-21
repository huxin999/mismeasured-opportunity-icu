"""Generate editable draw.io source matching CLINIC V4 Figures 1 and 4."""

from __future__ import annotations

import html
from pathlib import Path
import xml.etree.ElementTree as ET


ROOT = Path(r"D:\1219ICU")
OUT = ROOT / "manuscript" / "CLINIC_V4" / "figures"


def cell_sheet(
    diagram_id: str,
    name: str,
    page_width: int,
    page_height: int,
    cells: list[dict],
) -> ET.ElementTree:
    mxfile = ET.Element(
        "mxfile",
        {
            "host": "app.diagrams.net",
            "agent": "CLINIC-V4",
            "version": "24.0.0",
            "type": "device",
        },
    )
    diagram = ET.SubElement(mxfile, "diagram", {"id": diagram_id, "name": name})
    model = ET.SubElement(
        diagram,
        "mxGraphModel",
        {
            "dx": str(page_width),
            "dy": str(page_height),
            "grid": "1",
            "gridSize": "10",
            "page": "1",
            "pageWidth": str(page_width),
            "pageHeight": str(page_height),
            "math": "0",
            "shadow": "0",
        },
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})
    for item in cells:
        attributes = {
            "id": item["id"],
            "value": item.get("value", ""),
            "style": item["style"],
            "parent": "1",
        }
        kind = item["kind"]
        if kind == "vertex":
            attributes["vertex"] = "1"
        else:
            attributes["edge"] = "1"
            if "source" in item:
                attributes["source"] = item["source"]
            if "target" in item:
                attributes["target"] = item["target"]
        element = ET.SubElement(root, "mxCell", attributes)
        geometry = ET.SubElement(element, "mxGeometry", {"relative": "1" if kind == "edge" else "0", "as": "geometry"})
        if kind == "vertex":
            geometry.attrib.update(
                {
                    "x": str(item.get("x", 0)),
                    "y": str(item.get("y", 0)),
                    "width": str(item["width"]),
                    "height": str(item["height"]),
                }
            )
        else:
            if "points" in item:
                source_point = ET.SubElement(geometry, "mxPoint", {"x": str(item["points"][0]), "y": str(item["points"][1]), "as": "sourcePoint"})
                target_point = ET.SubElement(geometry, "mxPoint", {"x": str(item["points"][2]), "y": str(item["points"][3]), "as": "targetPoint"})
    return ET.ElementTree(mxfile)


def box(
    id_: str,
    x: int,
    y: int,
    width: int,
    height: int,
    value: str,
    fill: str = "#D9EAF3",
    text: str = "#242424",
) -> dict:
    label = "<b>" + html.escape(value) + "</b>"
    return {
        "kind": "vertex",
        "id": id_,
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "value": label,
        "style": (
            "rounded=1;whiteSpace=wrap;html=1;arcSize=10;"
            f"fillColor={fill};strokeColor=#242424;strokeWidth=2;"
            f"fontColor={text};fontFamily=Helvetica;fontSize=14;"
        ),
    }


def text_box(id_: str, x: int, y: int, width: int, height: int, value: str, size: int = 14, bold: bool = False) -> dict:
    style = (
        "text;html=1;strokeColor=none;fillColor=none;"
        f"align=left;verticalAlign=middle;fontColor=#000000;fontSize={size};"
    )
    if bold:
        style += "fontStyle=1;"
    return {
        "kind": "vertex",
        "id": id_,
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "value": html.escape(value),
        "style": style,
    }


def edge(id_: str, source: str, target: str) -> dict:
    return {
        "kind": "edge",
        "id": id_,
        "source": source,
        "target": target,
        "style": "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeColor=#242424;strokeWidth=2;",
    }


def figure1_cells() -> list[dict]:
    cells = [
        text_box("title", 70, 15, 1050, 40, "CLINIC V4 technical roadmap", 22, True),
        box("cohort", 50, 90, 320, 115, "Data and cohort\n31,119 -> 27,975\n5,363 candidate -> 2,706 complete", "#D9EAF3"),
        box("states", 440, 90, 320, 115, "Candidate-day states\n3,699 days; S0-S3\nNo clinician-confirmed session", "#A7BB81"),
        box("validation", 830, 90, 320, 115, "Full structured validation\nDirect marker: 13.8% vs 82.5%\nMRO sensitivity: 90.2% -> 77.7%", "#FBE184"),
        box("outcomes", 50, 290, 320, 115, "90-day outcomes\nAcute-system; index-only\n25.49-day nursing envelope", "#F6D7DB"),
        box("bootstrap", 440, 290, 320, 115, "Uncertainty propagation\n1,000 full two-stage bootstraps\nRefit weights and models", "#D8E8C0"),
        box("policy", 830, 290, 320, 115, "Policy sensitivity\nStrict vs one-day grace\nCare-documentation diagnostics", "#F8D9C5"),
        box("interpret", 150, 500, 900, 110, "Calibrated interpretation\nDocumentation gap + strategy-dependent association\nNot delivered-care effect or general 13-day benefit", "#3283A6", "#FFFFFF"),
        edge("e1", "cohort", "states"),
        edge("e2", "states", "validation"),
        edge("e3", "cohort", "outcomes"),
        edge("e4", "states", "bootstrap"),
        edge("e5", "validation", "policy"),
        edge("e6", "outcomes", "bootstrap"),
        edge("e7", "bootstrap", "policy"),
        edge("e8", "bootstrap", "interpret"),
    ]
    return cells


def figure4_cells() -> list[dict]:
    cells = [
        text_box("title-a", 40, 20, 420, 28, "A  Estimates and uncertainty", 18, True),
        text_box("title-b", 530, 20, 420, 28, "B  Estimate versus support", 18, True),
        text_box("title-c", 1020, 20, 430, 28, "C  Full structured validation", 18, True),
        box("panel-a", 25, 55, 470, 485, "", "#FFFFFF"),
        box("panel-b", 515, 55, 470, 485, "", "#FFFFFF"),
        box("panel-c", 1005, 55, 475, 485, "", "#FFFFFF"),
    ]
    # Panel A labels and lines
    rows_a = [
        ("Strict, full bootstrap", "13.05 (8.25-16.50)", "#AC3940"),
        ("Two-part, full bootstrap", "13.50 (8.66-16.92)", "#8D4C89"),
        ("Care-documentation adj.", "7.38 (3.65-11.12)", "#008C8C"),
        ("Origin ICU-day adj.", "13.53 (9.86-17.20)", "#3E5B85"),
        ("One-day grace", "2.01 (0.64-3.32)", "#72BA28"),
    ]
    for i, (label, value, color) in enumerate(rows_a):
        y = 110 + i * 76
        cells.append(text_box(f"alabel-{i}", 45, y, 150, 30, label, 12))
        cells.append(box(f"aline-{i}", 205, y + 11, 205, 10, value, color, "#FFFFFF"))
    # Panel B bubbles
    bubbles = [
        ("Strict", 157.8, 13.05, "#AC3940", 300, 190, 38),
        ("Grace", 1044.8, 2.01, "#E73F62", 800, 430, 88),
        ("Care adj.", 157.8, 7.38, "#F2C81C", 300, 310, 38),
        ("Selection", 68, 13.57, "#28B6D1", 230, 170, 28),
    ]
    for i, (label, _, _, color, x, y, size) in enumerate(bubbles):
        cells.append(text_box(f"blabel-{i}", x + size + 10, y, 110, 26, label, 12))
        cells.append({
            "kind": "vertex", "id": f"bubble-{i}", "x": x, "y": y,
            "width": size, "height": size, "value": "",
            "style": f"ellipse;fillColor={color};strokeColor=#FFFFFF;strokeWidth=2;",
        })
    # Panel C dumbbells
    rows_c = [
        ("Direct structured marker", "13.8%", "82.5%", "RR 5.96"),
        ("Broader mobility/function", "19.9%", "83.9%", "RR 4.21"),
        ("Order history or above", "43.7%", "92.5%", "RR 2.12"),
    ]
    for i, (label, s1, s3, rr) in enumerate(rows_c):
        y = 120 + i * 105
        cells.append(text_box(f"clabel-{i}", 1020, y, 180, 28, label, 12))
        cells.append(box(f"cline-{i}", 1210, y + 8, 190, 10, f"{s1} -> {s3}   {rr}", "#E4E4E4"))
    return cells


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        OUT / "figure1_technical_roadmap.drawio": cell_sheet(
            "clinic-v4-figure1", "Figure 1 Technical roadmap", 1200, 660, figure1_cells()
        ),
        OUT / "figure4_definition_support_validation.drawio": cell_sheet(
            "clinic-v4-figure4", "Figure 4 Estimates support validation", 1520, 580, figure4_cells()
        ),
    }
    for path, tree in files.items():
        ET.indent(tree, space="  ")
        tree.write(path, encoding="utf-8", xml_declaration=True)
        print(path)


if __name__ == "__main__":
    main()
