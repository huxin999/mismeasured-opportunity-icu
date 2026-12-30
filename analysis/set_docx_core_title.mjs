import { pathToFileURL } from "node:url";

const helpersUrl = pathToFileURL(
  String.raw`C:\Users\hp\.codex\skills\docx-master\scripts\_shared\xml-utils.js`,
).href;
const { g: DocxReader, v: serializeXml } = await import(helpersUrl);

const [inputPath, outputPath, title] = process.argv.slice(2);
if (!inputPath || !outputPath || !title) {
  throw new Error("Usage: node set_docx_core_title.mjs <input.docx> <output.docx> <title>");
}

const reader = await DocxReader.open(inputPath);
const coreXml = await reader.readXml("docProps/core.xml");
if (!coreXml) throw new Error("docProps/core.xml not found");

const dcTitles = Array.from(coreXml.getElementsByTagNameNS(
  "http://purl.org/dc/elements/1.1/",
  "title",
));
if (dcTitles.length) {
  dcTitles[0].textContent = title;
} else {
  const titleElement = coreXml.createElementNS("http://purl.org/dc/elements/1.1/", "dc:title");
  titleElement.textContent = title;
  coreXml.documentElement.appendChild(titleElement);
}

await reader.copyAndModify(outputPath, new Map([["docProps/core.xml", serializeXml(coreXml)]]));
console.log(JSON.stringify({ inputPath, outputPath, title }, null, 2));
