#!/usr/bin/env bash
# Genskaber skills/medieomtale-analyse/scripts/vendor/ ud fra de låste versioner
# i tools/vendor-pptxgenjs/. Kræver netadgang, Node.js og npm.
# Opdatér versionen: cd tools/vendor-pptxgenjs && npm install pptxgenjs@<ny>
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/skills/medieomtale-analyse/scripts/vendor"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp "$root/tools/vendor-pptxgenjs/package.json" "$root/tools/vendor-pptxgenjs/package-lock.json" "$tmp/"
cd "$tmp"
npm ci --ignore-scripts --no-audit --no-fund
mkdir -p "$out"
echo 'module.exports = require("pptxgenjs");' > entry.js
npx --yes esbuild@0.25.0 entry.js --bundle --platform=node --target=node18 \
  --format=cjs --legal-comments=inline --metafile=meta.json --outfile="$out/pptxgenjs.js"
node "$root/tools/collect_licenses.js" meta.json "$out/LICENSES.txt"
