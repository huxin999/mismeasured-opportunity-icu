import { pathToFileURL } from "node:url";
import { writeFileSync } from "node:fs";

const helpersUrl = pathToFileURL(
  String.raw`C:\Users\hp\.codex\skills\docx-master\scripts\_shared\xml-utils.js`,
).href;
const { g: DocxReader, h: NS, v: serializeXml, d: textContent } = await import(helpersUrl);

const [sourcePath, outputPath, reportPath] = process.argv.slice(2);
if (!sourcePath || !outputPath || !reportPath) {
  throw new Error("Usage: node format_aci_citation_superscripts.mjs <source.docx> <output.docx> <report.json>");
}

const setSuperscript = (run, ownerDocument) => {
  let rPr = run.getElementsByTagNameNS(NS.w, "rPr")[0];
  if (!rPr) {
    rPr = ownerDocument.createElementNS(NS.w, "w:rPr");
    run.insertBefore(rPr, run.firstChild);
  }
  for (const existing of Array.from(rPr.getElementsByTagNameNS(NS.w, "vertAlign"))) {
    existing.remove();
  }
  const vertAlign = ownerDocument.createElementNS(NS.w, "w:vertAlign");
  vertAlign.setAttributeNS(NS.w, "w:val", "superscript");
  rPr.appendChild(vertAlign);
};

const hasSuperscript = (run) => {
  const vertAlign = run.getElementsByTagNameNS(NS.w, "vertAlign")[0];
  return vertAlign?.getAttributeNS(NS.w, "val") === "superscript";
};

const fieldType = (run) => {
  const fieldChar = run.getElementsByTagNameNS(NS.w, "fldChar")[0];
  return fieldChar?.getAttributeNS(NS.w, "fldCharType") ?? "";
};

const instructionText = (run) =>
  Array.from(run.getElementsByTagNameNS(NS.w, "instrText"))
    .map((node) => node.textContent)
    .join("");

const runText = (run) =>
  Array.from(run.getElementsByTagNameNS(NS.w, "t"))
    .map((node) => node.textContent)
    .join("");

const splitRunAtCitations = (run, regex, ownerDocument) => {
  const textNode = run.getElementsByTagNameNS(NS.w, "t")[0];
  if (!textNode) return 0;
  const text = textNode.textContent;
  const matches = Array.from(text.matchAll(regex));
  if (!matches.length) return 0;

  const parent = run.parentNode;
  const fragments = [];
  let cursor = 0;
  for (const match of matches) {
    if (match.index > cursor) fragments.push({ text: text.slice(cursor, match.index), superscript: false });
    fragments.push({ text: match[0], superscript: true });
    cursor = match.index + match[0].length;
  }
  if (cursor < text.length) fragments.push({ text: text.slice(cursor), superscript: false });

  for (const fragment of fragments) {
    const clone = run.cloneNode(true);
    const cloneText = clone.getElementsByTagNameNS(NS.w, "t")[0];
    cloneText.textContent = fragment.text;
    cloneText.setAttributeNS("http://www.w3.org/XML/1998/namespace", "xml:space", "preserve");
    if (fragment.superscript) setSuperscript(clone, ownerDocument);
    parent.insertBefore(clone, run);
  }
  parent.removeChild(run);
  return matches.length;
};

const reader = await DocxReader.open(sourcePath);
const documentXml = await reader.readXml("word/document.xml");
const body = documentXml.getElementsByTagNameNS(NS.w, "body")[0];
const paragraphs = Array.from(body.getElementsByTagNameNS(NS.w, "p"));

let referenceHeadingIndex = paragraphs.findIndex((paragraph) => textContent(paragraph).trim() === "References");
if (referenceHeadingIndex < 0) referenceHeadingIndex = paragraphs.length;
const bodyParagraphs = paragraphs.slice(0, referenceHeadingIndex);

let refFieldCount = 0;
let refResultRunCount = 0;
let separatorRunCount = 0;
const citationTargets = [];

for (const paragraph of bodyParagraphs) {
  const runs = Array.from(paragraph.getElementsByTagNameNS(NS.w, "r"));
  const resultRuns = [];

  for (let index = 0; index < runs.length; index += 1) {
    const run = runs[index];
    const instruction = instructionText(run);
    const match = instruction.match(/\bREF\s+_Ref(\d+)\b/i);
    if (!match) continue;
    refFieldCount += 1;
    citationTargets.push(Number(match[1]));

    let separateIndex = -1;
    for (let j = index + 1; j < Math.min(runs.length, index + 10); j += 1) {
      if (fieldType(runs[j]) === "separate") {
        separateIndex = j;
        break;
      }
      if (fieldType(runs[j]) === "end") break;
    }
    if (separateIndex < 0) throw new Error(`Missing separate marker for REF _Ref${match[1]}`);

    for (let j = separateIndex + 1; j < Math.min(runs.length, separateIndex + 12); j += 1) {
      const type = fieldType(runs[j]);
      if (type === "end") break;
      if (runText(runs[j])) {
        setSuperscript(runs[j], documentXml);
        resultRuns.push(runs[j]);
        refResultRunCount += 1;
      }
    }
  }

  if (resultRuns.length >= 2) {
    const runIndex = new Map(runs.map((run, index) => [run, index]));
    for (let i = 0; i < resultRuns.length - 1; i += 1) {
      const leftIndex = runIndex.get(resultRuns[i]);
      const rightIndex = runIndex.get(resultRuns[i + 1]);
      const between = runs.slice(leftIndex + 1, rightIndex).filter((run) => runText(run));
      const separatorText = between.map(runText).join("");
      if (separatorText && /^[\s,–-]+$/.test(separatorText)) {
        for (const separatorRun of between) {
          setSuperscript(separatorRun, documentXml);
          separatorRunCount += 1;
        }
      }
    }
  }
}

let staticCitationCount = 0;
for (const paragraph of bodyParagraphs) {
  const fullText = textContent(paragraph);
  const runs = Array.from(paragraph.getElementsByTagNameNS(NS.w, "r"));
  if (fullText.startsWith("Current evidence on early mobilization in mechanically ventilated adults")) {
    for (const run of runs) {
      if (!run.parentNode) continue;
      staticCitationCount += splitRunAtCitations(
        run,
        /(?<=95% CI 0\.89-1\.42\) )1(?=\.)/g,
        documentXml,
      );
    }
  } else if (fullText.startsWith("Applied Clinical Informatics recently standardized ICU Liberation data elements")) {
    for (const run of runs) {
      if (!run.parentNode) continue;
      staticCitationCount += splitRunAtCitations(run, /(?<=OMOP )46(?=\.)/g, documentXml);
    }
    for (const run of Array.from(paragraph.getElementsByTagNameNS(NS.w, "r"))) {
      if (!run.parentNode) continue;
      staticCitationCount += splitRunAtCitations(run, /(?<=density )47(?=\.)/g, documentXml);
    }
  }
}

const allResultRuns = Array.from(documentXml.getElementsByTagNameNS(NS.w, "r")).filter(
  (run) => /\bREF\s+_Ref\d+\b/i.test(instructionText(run)),
);

const report = {
  source_docx: sourcePath,
  output_docx: outputPath,
  reference_field_occurrences: refFieldCount,
  unique_reference_targets: [...new Set(citationTargets)].sort((a, b) => a - b),
  superscript_field_result_runs: refResultRunCount,
  superscript_group_separator_runs: separatorRunCount,
  superscript_static_citations: staticCitationCount,
  unresolved_ref_instruction_runs_without_superscript_result: allResultRuns.filter((run) => {
    const runs = Array.from(run.parentNode.getElementsByTagNameNS(NS.w, "r"));
    const index = runs.indexOf(run);
    for (let j = index + 1; j < Math.min(runs.length, index + 10); j += 1) {
      if (fieldType(runs[j]) === "separate") {
        const result = runs.slice(j + 1).find((candidate) => runText(candidate));
        return result ? !hasSuperscript(result) : true;
      }
    }
    return true;
  }).length,
};

await reader.copyAndModify(outputPath, new Map([["word/document.xml", serializeXml(documentXml)]]));
writeFileSync(reportPath, `${JSON.stringify(report, null, 2)}\n`, "utf8");
console.log(JSON.stringify(report, null, 2));
