import { pathToFileURL } from "node:url";
import { writeFileSync } from "node:fs";

const helpersUrl = pathToFileURL(
  String.raw`C:\Users\hp\.codex\skills\docx-master\scripts\_shared\xml-utils.js`,
).href;
const { g: DocxReader, h: NS, d: textContent } = await import(helpersUrl);

const docxPath = process.argv[2];
if (!docxPath) {
  throw new Error("Usage: node audit_aci_references.mjs <manuscript.docx>");
}

const sleep = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds));
const normalizeTitle = (value) =>
  value
    .replace(/<[^>]+>/g, " ")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim()
    .replace(/\s+/g, " ");
const tokenSet = (value) => new Set(normalizeTitle(value).split(" ").filter(Boolean));
const jaccard = (a, b) => {
  const aTokens = tokenSet(a);
  const bTokens = tokenSet(b);
  const union = new Set([...aTokens, ...bTokens]);
  let intersection = 0;
  for (const token of aTokens) if (bTokens.has(token)) intersection += 1;
  return union.size ? intersection / union.size : 0;
};
const targetTokenCoverage = (target, candidate) => {
  const targetTokens = tokenSet(target);
  const candidateNormalized = normalizeTitle(candidate);
  if (!targetTokens.size) return 0;
  let found = 0;
  for (const token of targetTokens) {
    if (candidateNormalized.includes(token)) found += 1;
  }
  return found / targetTokens.size;
};
const csvEscape = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;

const reader = await DocxReader.open(docxPath);
const documentXml = await reader.readXml("word/document.xml");
const paragraphs = Array.from(documentXml.getElementsByTagNameNS(NS.w, "p"));
const referenceStart = paragraphs.findIndex((paragraph) => textContent(paragraph).trim() === "References");
if (referenceStart < 0) throw new Error("References heading not found");

const references = [];
for (const paragraph of paragraphs.slice(referenceStart + 1)) {
  const entry = textContent(paragraph).trim().replace(/\s+/g, " ");
  const numberMatch = entry.match(/^(\d+)\.\s+/);
  if (!numberMatch) continue;
  const doiMatch = entry.match(/https:\/\/doi\.org\/([^\s]+)/i);
  if (!doiMatch) throw new Error(`Reference ${numberMatch[1]} has no DOI`);
  references.push({
    number: Number(numberMatch[1]),
    entry,
    doi: doiMatch[1].replace(/[.,;]+$/, ""),
  });
}

const expectedNumbers = Array.from({ length: references.length }, (_, index) => index + 1);
if (JSON.stringify(references.map((reference) => reference.number)) !== JSON.stringify(expectedNumbers)) {
  throw new Error("Reference numbering is not consecutive");
}

const pmids = [];
for (const reference of references) {
  const params = new URLSearchParams({
    db: "pubmed",
    retmode: "json",
    retmax: "1",
    term: `${reference.doi}[AID]`,
    tool: "ACI_manuscript_reference_audit",
  });
  const response = await fetch(`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?${params}`);
  if (!response.ok) throw new Error(`PubMed search failed for reference ${reference.number}: ${response.status}`);
  const payload = await response.json();
  const id = payload.esearchresult?.idlist?.[0] ?? "";
  pmids.push(id);
  await sleep(400);
}

const uniquePmids = [...new Set(pmids.filter(Boolean))];
const summaryParams = new URLSearchParams({
  db: "pubmed",
  retmode: "json",
  id: uniquePmids.join(","),
  tool: "ACI_manuscript_reference_audit",
});
const summaryResponse = await fetch(
  `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?${summaryParams}`,
);
if (!summaryResponse.ok) throw new Error(`PubMed summary failed: ${summaryResponse.status}`);
const summaryPayload = await summaryResponse.json();

const rows = references.map((reference, index) => {
  const pmid = pmids[index];
  const record = pmid ? summaryPayload.result?.[pmid] : null;
  const returnedDoi =
    record?.articleids?.find((identifier) => identifier.idtype === "doi")?.value ??
    record?.elocationid ??
    "";
  const title = record?.title ?? "";
  const referenceNormalized = normalizeTitle(reference.entry);
  const targetNormalized = normalizeTitle(title);
  const similarity = jaccard(title, reference.entry);
  const contained = Boolean(targetNormalized) && referenceNormalized.includes(targetNormalized);
  const coverage = targetTokenCoverage(title, reference.entry);
  const titleMatch = contained || similarity >= 0.85 || coverage >= 0.9;
  return {
    reference_number: reference.number,
    manuscript_doi: reference.doi,
    pubmed_pmid: pmid,
    pubmed_doi: returnedDoi.replace(/^https:\/\/doi\.org\//i, ""),
    doi_exact_match:
      Boolean(returnedDoi) &&
      returnedDoi.replace(/^https:\/\/doi\.org\//i, "").toLowerCase() === reference.doi.toLowerCase(),
    title_match: titleMatch,
    title_similarity: Number(similarity.toFixed(3)),
    pubmed_title: title,
    pubmed_journal: record?.fulljournalname ?? record?.source ?? "",
    pubmed_date: record?.pubdate ?? "",
    manuscript_reference: reference.entry,
  };
});

const summary = {
  generated_at_utc: new Date().toISOString(),
  source_docx: docxPath,
  reference_count: rows.length,
  consecutive_numbering: true,
  all_have_doi: true,
  pubmed_found_count: rows.filter((row) => row.pubmed_pmid).length,
  exact_doi_match_count: rows.filter((row) => row.doi_exact_match).length,
  title_match_count: rows.filter((row) => row.title_match).length,
  failures: rows.filter(
    (row) => !row.pubmed_pmid || !row.doi_exact_match || !row.title_match,
  ),
  results: rows,
};

const packageDirectory = docxPath.replace(/[\\/][^\\/]+$/, "");
writeFileSync(
  `${packageDirectory}\\ACI_Reference_DOI_Audit.json`,
  `${JSON.stringify(summary, null, 2)}\n`,
  "utf8",
);
const headers = [
  "reference_number",
  "manuscript_doi",
  "pubmed_pmid",
  "pubmed_doi",
  "doi_exact_match",
  "title_match",
  "title_similarity",
  "pubmed_title",
  "pubmed_journal",
  "pubmed_date",
  "manuscript_reference",
];
const csv = [
  headers.join(","),
  ...rows.map((row) => headers.map((header) => csvEscape(row[header])).join(",")),
].join("\n");
writeFileSync(`${packageDirectory}\\ACI_Reference_DOI_Audit.csv`, `${csv}\n`, "utf8");

console.log(
  JSON.stringify(
    {
      reference_count: summary.reference_count,
      pubmed_found_count: summary.pubmed_found_count,
      exact_doi_match_count: summary.exact_doi_match_count,
      title_match_count: summary.title_match_count,
      failure_count: summary.failures.length,
    },
    null,
    2,
  ),
);
if (summary.failures.length) {
  console.error(JSON.stringify(summary.failures, null, 2));
  process.exitCode = 1;
}
