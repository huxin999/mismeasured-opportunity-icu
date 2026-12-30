from __future__ import annotations

from copy import deepcopy

from docx import Document


PATH = r"D:\1219ICU\manuscript\ACI_RulesRegenerated_Package\ACI_Main_Manuscript.docx"


def main():
    doc = Document(PATH)
    refs = {p.text[:2]: p for p in doc.paragraphs if p.text[:2].isdigit()}
    template = refs["45"]
    if template._p.pPr is None:
        raise ValueError("Reference 45 has no paragraph properties")
    template_run_props = []
    for run in template.runs:
        if run._r.rPr is not None:
            template_run_props.append(deepcopy(run._r.rPr))
    if not template_run_props:
        raise ValueError("Reference 45 has no run properties")
    run_props = template_run_props[-1]
    for key in ("46", "47"):
        target = refs[key]
        if target._p.pPr is not None:
            target._p.remove(target._p.pPr)
        target._p.insert(0, deepcopy(template._p.pPr))
        for run in target.runs:
            if run._r.rPr is not None:
                run._r.remove(run._r.rPr)
            run._r.insert(0, deepcopy(run_props))
    doc.save(PATH)
    print(PATH)


if __name__ == "__main__":
    main()
