// Samler licensteksterne for de pakker, esbuild har taget med i bundtet.
const fs = require("fs");
const path = require("path");

const [metaPath, outPath] = process.argv.slice(2);
const inputs = Object.keys(JSON.parse(fs.readFileSync(metaPath, "utf8")).inputs);
const dirs = new Set();
for (const input of inputs) {
  const m = input.match(/^(.*node_modules\/(?:@[^/]+\/)?[^/]+)\//);
  if (m) dirs.add(m[1]);
}
const blocks = [...dirs].sort().map((dir) => {
  const pkg = JSON.parse(fs.readFileSync(path.join(dir, "package.json"), "utf8"));
  const files = fs.readdirSync(dir).filter((f) => /^(licen[cs]e|copying)/i.test(f)).sort();
  let text = files.map((f) => fs.readFileSync(path.join(dir, f), "utf8").trim()).join("\n\n");
  // Enkelte ældre pakker har kun licensen som et afsnit i README.
  const readme = path.join(dir, "README.md");
  if (!text && fs.existsSync(readme)) {
    const m = fs.readFileSync(readme, "utf8").match(/^## Licen[cs]e\b[\s\S]*/im);
    if (m) text = m[0].trim();
  }
  if (!text) console.warn(`ADVARSEL: ingen licensfil i ${pkg.name}`);
  return `${"=".repeat(72)}\n${pkg.name} ${pkg.version} (${pkg.license})\n${"=".repeat(72)}\n\n${text || "(ingen licensfil i pakken)"}\n`;
});
fs.writeFileSync(outPath, "Tredjepartspakker bundtet i pptxgenjs.js. Pakker med valgfri licens\n(\"MIT OR ...\") anvendes under MIT.\n\n" + blocks.join("\n"));
console.log(`${dirs.size} pakker, licenser skrevet til ${outPath}`);
