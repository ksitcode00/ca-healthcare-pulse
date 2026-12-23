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
  assert.deepEqual([...dataNames].filter((n) => !geoNames.has(n)), []);
  assert.deepEqual([...geoNames].filter((n) => !dataNames.has(n)), []);
});

test("Bilingual EN/ZH translation dictionaries have 100% key parity", () => {
  const appJs = read("docs/app.js");
  const enMatch = appJs.match(/en:\s*\{([\s\S]*?)\n    \},\n    zh:/);
  const zhMatch = appJs.match(/zh:\s*\{([\s\S]*?)\n    \}\n  \};/);
  assert.ok(enMatch && zhMatch, "Could not parse I18N dictionaries");
  const keys = (block) => [...block.matchAll(/^\s*([a-zA-Z0-9_]+):/gm)].map((m) => m[1]).sort();
  assert.deepEqual(keys(enMatch[1]), keys(zhMatch[1]));
});

test("HTML contains no stale hardcoded headline metrics and references required assets", () => {
  const html = read("docs/index.html");
  for (const stale of ["862.9", "1,030", "$9.62B", "$24,039", "2015 HCAI benchmark"]) {
    assert.ok(!html.includes(stale), `Found stale hardcoded string in index.html: ${stale}`);
  }
  assert.ok(fs.existsSync(path.join(ROOT, "docs/styles.css")));
  assert.ok(fs.existsSync(path.join(ROOT, "docs/app.js")));
  assert.ok(fs.existsSync(path.join(ROOT, "docs/CA_Healthcare_Policy_Brief.pdf")));
  assert.ok(fs.existsSync(path.join(ROOT, "docs/.nojekyll")));
  const dbtDocsPath = path.join(ROOT, "docs/dbt-docs/index.html");
  assert.ok(fs.existsSync(dbtDocsPath), "docs/dbt-docs/index.html missing");
  assert.ok(fs.statSync(dbtDocsPath).size > 50_000, "docs/dbt-docs/index.html unexpectedly small");
});
