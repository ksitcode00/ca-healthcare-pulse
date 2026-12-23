import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(import.meta.dirname, "..");
const read = (p) => fs.readFileSync(path.join(ROOT, p), "utf8");

test("GeoJSON and dashboard payload have identical 58 California counties", () => {
  const payload = JSON.parse(read("docs/data/dashboard_payload.json"));
  const geo = JSON.parse(read("docs/data/ca_counties.geojson"));
  assert.equal(geo.features.length, 58);
  assert.equal(payload.counties.length, 58);

  const geoNames = new Set(geo.features.map((f) => f.properties.name));
  const dataNames = new Set(payload.counties.map((c) => c.county_name));
  const missingInGeo = [...dataNames].filter((n) => !geoNames.has(n));
  const missingInData = [...geoNames].filter((n) => !dataNames.has(n));
  assert.deepEqual(missingInGeo, []);
  assert.deepEqual(missingInData, []);
});

test("Bilingual EN/ZH translation dictionaries have full key parity", () => {
  const appJs = read("docs/app.js");
  const enMatch = appJs.match(/en:\s*\{([\s\S]*?)\n    \},\n    zh:/);
  const zhMatch = appJs.match(/zh:\s*\{([\s\S]*?)\n    \}\n  \};/);
  assert.ok(enMatch && zhMatch, "Could not parse I18N dictionaries");

  const extractKeys = (block) =>
    [...block.matchAll(/^\s*([a-zA-Z0-9_]+):/gm)].map((m) => m[1]).sort();
  assert.deepEqual(extractKeys(enMatch[1]), extractKeys(zhMatch[1]));
});

test("HTML references existing local assets and PDF brief", () => {
  const html = read("docs/index.html");
  assert.ok(html.includes('href="styles.css"'));
  assert.ok(html.includes('src="app.js"'));
  assert.ok(html.includes('href="CA_Healthcare_Policy_Brief.pdf"'));
  assert.ok(fs.existsSync(path.join(ROOT, "docs/styles.css")));
  assert.ok(fs.existsSync(path.join(ROOT, "docs/app.js")));
  assert.ok(fs.existsSync(path.join(ROOT, "docs/CA_Healthcare_Policy_Brief.pdf")));
  assert.ok(fs.existsSync(path.join(ROOT, "docs/.nojekyll")));
});
