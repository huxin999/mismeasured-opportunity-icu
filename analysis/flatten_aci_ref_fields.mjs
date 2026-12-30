import { pathToFileURL } from "node:url";
import { writeFileSync } from "node:fs";

const helpersUrl = pathToFileURL(
  String.raw`C:\Users\hp\.codex\skills\docx-master\scripts\_shared\xml-utils.js`,
).href;
const { g: DocxReader, h: NS, v: serializeXml, d: textContent } = await import(helpersUrl);

const [sourcePath, outputPath, reportPath] = process.argv.slice(2);
if (!sourcePath || !outputPath || !reportPath) {
  throw new Error("Usage: node flatten_aci_ref_fields.mjs <source.docx> <output.docx> <report.json>");
}

const fieldType = (run) => {
  const fieldChar = run.getElementsByTagNameNS(NS.w, "fldChar")[0];
  return fieldChar?.getAttributeNS(NS.w, "fldCharType") ?? "";
};
const instructionText = (run) =>
  Array.from(run.getElementsByTagNameNS(NS.w, "instrText"))
    .map((node) => node.textContent)
    .join("");
const isSuperscript = (run) =>
  run.getElementsByTagNameNS(NS.w, "vertAlign")[0]?.getAttributeNS(NS.w, "val") === "superscript";

const reader = await DocxReader.open(sourcePath);
const documentXml = await reader.readXml("word/document.xml");
const body = documentXml.getElementsByTagNameNS(NS.w, "body")[0];
const paragraphs = Array.from(body.getElementsByTagNameNS(NS.w, "p"));
const referenceHeadingIndex = paragraphs.findIndex((paragraph) => textContent(paragraph).trim() === "References");

let flattened = 0;
const targets = [];

for (const paragraph of paragraphs.slice(0, referenceHeadingIndex < 0 ? paragraphs.length : referenceHeadingIndex)) {
  const runs = Array.from(paragraph.getElementsByTagNameNS(NS.w, "r"));
  const groups = [];

  for (let i = 0; i < runs.length; i += 1) {
    const match = instructionText(runs[i]).match(/\bREF\s+_Ref(\d+)\b/i);
    if (!match) continue;
    const target = Number(match[1]);
    let beginIndex = -1;
    for (let j = i - 1; j >= Math.max(0, i - 8); j -= 1) {
      if (fieldType(runs[j]) === "begin") {
        beginIndex = j;
        break;
      }
    }
    let separateIndex = -1;
    let endIndex = -1;
    for (let j = i + 1; j < Math.min(runs.length, i + 15); j += 1) {
      if (fieldType(runs[j]) === "separate") separateIndex = j;
      if (fieldType(runs[j]) === "end") {
        endIndex = j;
        break;
      }
    }
    if (beginIndex < 0 || separateIndex < 0 || endIndex < 0) {
      throw new Error(`Incomplete REF field for target ${target}`);
    }
    const resultRuns = runs.slice(separateIndex + 1, endIndex);
    if (!resultRuns.some(isSuperscript)) {
      throw new Error(`REF _Ref${target} result is not superscript`);
    }
    groups.push({ beginIndex, separateIndex, endIndex, target });
  }

  const remove = new Set();
  for (const group of groups) {
    for (let i = group.beginIndex; i <= group.separateIndex; i += 1) remove.add(runs[i]);
    remove.add(runs[group.endIndex]);
    targets.push(group.target);
    flattened += 1;
  }
  for (const run of remove) {
    if (run.parentNode) run.parentNode.removeChild(run);
  }
}

const report = {
  source_docx: sourcePath,
  output_docx: outputPath,
  flattened_ref_fields: flattened,
  unique_reference_targets: [...new Set(targets)].sort((a, b) => a - b),
  reference_fields_remaining: Array.from(documentXml.getElementsByTagNameNS(NS.w, "instrText"))
    .filter((node) => /\bREF\s+_Ref\d+\b/i.test(node.textContent)).length,
};

await reader.copyAndModify(outputPath, new Map([["word/document.xml", serializeXml(documentXml)]]));
writeFileSync(reportPath, `${JSON.stringify(report, null, 2)}\n`, "utf8");
console.log(JSON.stringify(report, null, 2));
