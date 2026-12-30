import { pathToFileURL } from "node:url";

const helpersUrl = pathToFileURL(
  String.raw`C:\Users\hp\.codex\skills\docx-master\scripts\_shared\xml-utils.js`,
).href;
const { g: DocxReader, h: NS, v: serializeXml } = await import(helpersUrl);

const [sourcePath, outputPath] = process.argv.slice(2);
if (!sourcePath || !outputPath) {
  throw new Error("Usage: node replace_aci_text_fragments.mjs <source.docx> <output.docx>");
}

const replacements = [
  {
    oldText:
      "Care intensity and documentation intensity shape the observed states. In diagnostic comparisons, oral-care documentation was neutral, while missed turning showed an inverse association. Adjustment for broader non-rehabilitation care documentation reduced the primary estimate from 13.05 to 7.38 days. Narrow sedation models reproduced the strict contrast at 13.18 and 13.02 days. These patterns localize part of the association within overall care and recording intensity. The strict policy also required out-of-bed documentation every candidate day, with equipment, weekend coverage, and staff time. The grace policy retained 2,798 Strategy-A clones and increased effective support from 157.8 to 1,044.8. Its estimate was 2.01 days. The policy contrast therefore measures a composite of clinical strategy, workflow, and recording behavior. Reporting these components together is essential for interpreting EHR-derived mobilization quality. Alternative definitions produced estimates from 8.06 to 15.38 days, while one-day grace produced the strongest support among sustained strategies. Calendar-era estimates were 10.66 and 12.94 days. These contrasts showed within-database temporal consistency and identified where policy definitions altered magnitude. The documentation problem is also clinically consequential: critical illness myopathy and postextubation dysphagia are associated with impaired physical function after critical illness ",
    newText:
      "Care intensity and documentation intensity shape the observed states. In diagnostic comparisons, oral-care documentation was neutral, while missed turning showed an inverse association. Adjustment for broader non-rehabilitation care documentation reduced the primary estimate from 13.05 to 7.38 days. Narrow sedation models reproduced the strict contrast at 13.18 and 13.02 days. These patterns localize part of the association within overall care and recording intensity. The strict policy also required out-of-bed documentation every candidate day, with equipment, weekend coverage, and staff time. The grace policy retained 2,798 Strategy-A clones and increased effective support from 157.8 to 1,044.8. Its estimate was 2.01 days. The policy contrast therefore measures a composite of clinical strategy, workflow, and recording behavior. Reporting these components together is essential for interpreting EHR-derived mobilization quality. Alternative definitions produced estimates from 8.06 to 15.38 days, while one-day grace produced the strongest support among sustained strategies. Calendar-era estimates were 10.66 and 12.94 days. These contrasts showed within-database temporal consistency and identified where policy definitions altered magnitude. These measurement distinctions matter clinically: critical illness myopathy and postextubation dysphagia are associated with impaired physical function after critical illness ",
  },
  {
    oldText:
      "Clinical quality programs can use the S0-S3 framework to monitor three linked processes: eligibility recognition, out-of-bed activity delivery, and structured documentation. The stable S1 proportion identifies a high-volume target for workflow review. Cross-field discordance can guide data dictionary checks and documentation education. The policy-dependent estimates support prospective design around sustainable practice, precise eligibility, and transparent measurement. For recovery research, days outside observed acute care integrate mortality, discharge, and readmission ",
    newText:
      "Clinical quality programs can use the S0-S3 framework to monitor eligibility recognition, documented out-of-bed activity, and the completeness of activity records. The high S1 share identifies a high-volume target for workflow review. Cross-field discordance can guide data dictionary checks and documentation education. The policy-dependent estimates support prospective design around sustainable practice, precise eligibility, and transparent measurement. For recovery research, days outside observed acute care integrate mortality, discharge, and readmission ",
  },
  {
    oldText:
      ". Future trials can use the observed effective support and uncertainty for sample-size planning. EHR dashboards can display state compositions, trend stability, and record completeness alongside outcome associations. This translation keeps quality improvement focused on actionable care processes and reliable data. A quality dashboard can pair a high S1 share with low cross-field agreement and low record completeness. That display separates stable documentation burden from a downstream outcome contrast. It also gives implementation teams a concrete review target before they interpret outcome associations.",
    newText:
      ". Future trials can use the observed effective support and uncertainty for sample-size planning. EHR dashboards can display state compositions, trend stability, and record completeness alongside outcome associations. This translation keeps quality improvement focused on actionable measurement and documentation processes. A quality dashboard can pair a high S1 share with low cross-field agreement and low record completeness. That display separates stable documentation burden from a downstream outcome contrast. It also gives implementation teams a concrete review target before they interpret outcome associations.",
  },
  {
    oldText: ". Reviews of early intervention further link mobilization to weakness reduction ",
    newText: ". Reviews of early intervention further examined mobilization and weakness outcomes ",
  },
];

const reader = await DocxReader.open(sourcePath);
const documentXml = await reader.readXml("word/document.xml");
const textNodes = Array.from(documentXml.getElementsByTagNameNS(NS.w, "t"));
const counts = replacements.map(() => 0);

for (const node of textNodes) {
  for (let index = 0; index < replacements.length; index += 1) {
    if (node.textContent === replacements[index].oldText) {
      node.textContent = replacements[index].newText;
      counts[index] += 1;
      break;
    }
  }
}

const missing = replacements
  .map((replacement, index) => ({ index, count: counts[index], oldText: replacement.oldText }))
  .filter((entry) => entry.count !== 1);
if (missing.length) {
  throw new Error(`Each fragment must match exactly once: ${JSON.stringify(missing, null, 2)}`);
}

await reader.copyAndModify(
  outputPath,
  new Map([["word/document.xml", serializeXml(documentXml)]]),
);
console.log(JSON.stringify({ sourcePath, outputPath, replacementCounts: counts }, null, 2));
