import { pathToFileURL } from "node:url";

const helpersUrl = pathToFileURL(
  String.raw`C:\Users\hp\.codex\skills\docx-master\scripts\_shared\xml-utils.js`,
).href;
const { g: DocxReader, h: NS, v: serializeXml } = await import(helpersUrl);

const [sourcePath, outputPath] = process.argv.slice(2);
if (!sourcePath || !outputPath) {
  throw new Error("Usage: node populate_aci_ref_results.mjs <source.docx> <output.docx>");
}

const reader = await DocxReader.open(sourcePath);
const documentXml = await reader.readXml("word/document.xml");
const runs = Array.from(documentXml.getElementsByTagNameNS(NS.w, "r"));
const patched = [];
const missing = [];

for (let i = 0; i < runs.length; i += 1) {
  const instrTexts = Array.from(runs[i].getElementsByTagNameNS(NS.w, "instrText"));
  for (const instr of instrTexts) {
    const match = instr.textContent.match(/\bREF\s+_Ref(\d+)\b/i);
    if (!match) continue;

    const referenceNumber = Number(match[1]);
    let separateIndex = -1;
    for (let j = i + 1; j < Math.min(runs.length, i + 10); j += 1) {
      const fieldChars = Array.from(runs[j].getElementsByTagNameNS(NS.w, "fldChar"));
      if (fieldChars.some((node) => node.getAttributeNS(NS.w, "fldCharType") === "separate")) {
        separateIndex = j;
        break;
      }
      if (fieldChars.some((node) => node.getAttributeNS(NS.w, "fldCharType") === "end")) break;
    }
    if (separateIndex < 0) {
      missing.push({ referenceNumber, reason: "separate marker not found" });
      continue;
    }

    let resultTextNode = null;
    for (let j = separateIndex + 1; j < Math.min(runs.length, separateIndex + 8); j += 1) {
      const fieldChars = Array.from(runs[j].getElementsByTagNameNS(NS.w, "fldChar"));
      if (fieldChars.some((node) => node.getAttributeNS(NS.w, "fldCharType") === "end")) break;
      const textNodes = Array.from(runs[j].getElementsByTagNameNS(NS.w, "t"));
      if (textNodes.length) {
        resultTextNode = textNodes[0];
        break;
      }
    }
    if (!resultTextNode) {
      missing.push({ referenceNumber, reason: "result run not found" });
      continue;
    }

    if (!resultTextNode.textContent.trim()) {
      resultTextNode.textContent = String(referenceNumber);
      resultTextNode.setAttributeNS(
        "http://www.w3.org/XML/1998/namespace",
        "xml:space",
        "preserve",
      );
      patched.push(referenceNumber);
    }
  }
}

if (missing.length) {
  throw new Error(`Unable to populate REF results: ${JSON.stringify(missing)}`);
}

const replacements = new Map([["word/document.xml", serializeXml(documentXml)]]);
await reader.copyAndModify(outputPath, replacements);
console.log(
  JSON.stringify(
    {
      sourcePath,
      outputPath,
      populatedRefResults: patched,
      populatedCount: patched.length,
    },
    null,
    2,
  ),
);
