import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {parsePdf, validateRows, saveDecision, normalizeMaterial, toCsv,
  REVIEW_COLUMNS, exceptionsFor, SOURCE_URL, parsePageItems} from '../core.js';

const app = new URL('../', import.meta.url);
const repo = new URL('../repo/', app);
const loadJson = async url => JSON.parse(await readFile(url, 'utf8'));
const hash = text => createHash('sha256').update(text).digest('hex');

// The shipped browser library uses newer built-ins than the local Node 20 test runner.
Promise.withResolvers ??= function () {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return {promise, resolve, reject};
};
Promise.try ??= (fn, ...args) => new Promise(resolve => resolve(fn(...args)));
Map.prototype.getOrInsertComputed ??= function (key, compute) {
  if (!this.has(key)) this.set(key, compute(key));
  return this.get(key);
};
Uint8Array.prototype.toHex ??= function () { return Buffer.from(this).toString('hex'); };
Math.sumPrecise ??= values => Array.from(values).reduce((sum, value) => sum + value, 0);

const name = 'oberlin-2024-inventory.pdf';
const bytes = await readFile(new URL('data/' + name, app));
const checks = await loadJson(new URL('data/page-checks.json', repo));
assert.equal(hash(bytes), checks.source_pdf_sha256);
const rows = await parsePdf(new File([bytes], name), SOURCE_URL);
for (const expected of checks.pages) {
  const page = rows.filter(r => r.source_page === expected.page);
  assert.equal(page.length, expected.rows);
  const text = page.map((r, i) => {
    assert.equal(r.source_row, i + 1);
    return [r.service_line_id, r.street_number + ' ' + r.street_name, r.zip_code,
      r.system_material_raw, r.customer_material_raw].join('\t');
  }).join('\n');
  assert.equal(hash(text), expected.sha256, 'source discrepancy on page ' + expected.page);
}
const sample = rows.filter(r => r.source_page <= 3);
assert.equal(rows.length, 2223);
assert.equal(sample.length, 180);
if (process.argv.includes('--refresh-data')) {
  const full = JSON.stringify(rows, null, 2) + '\n';
  const subset = JSON.stringify(sample, null, 2);
  await writeFile(new URL('data/full-extracted-rows.json', app), full);
  await writeFile(new URL('data/full-extracted-rows.json', repo), full);
  await writeFile(new URL('data/sample-rows.json', repo), subset + '\n');
  await writeFile(new URL('data/sample-rows.js', app),
    '// Rows from the first three pages of the bundled city PDF.\nwindow.AFTERPIPE_SAMPLE = ' + subset + ';\n');
}
assert.deepEqual(rows, await loadJson(new URL('data/full-extracted-rows.json', app)));
assert.deepEqual(sample, await loadJson(new URL('data/sample-rows.json', repo)));
const jsSample = await readFile(new URL('data/sample-rows.js', app), 'utf8');
assert.deepEqual(JSON.parse(jsSample.split('window.AFTERPIPE_SAMPLE = ')[1].trim().slice(0, -1)), sample);
const first = sample[0];
const before = structuredClone(first);
assert.throws(() => saveDecision(first, 'non_lead', first.customer_material, 'Test.', true));
assert.deepEqual(first, before);
assert.throws(() => saveDecision(first, first.system_material, 'lead', 'Test.', true));
assert.deepEqual(first, before);
assert.throws(() => saveDecision(first, first.system_material, first.customer_material, '', true));
assert.equal(normalizeMaterial('Unknown - Unlikely Lead'), 'unknown_likely_non_lead');
saveDecision(first, first.system_material, first.customer_material, 'Automated example, checked against page 1.', true);
assert.equal(first.review_status, 'reviewed');
assert.ok(first.exceptions.includes('galvanized_requires_history_review'));
assert.equal(sample.filter(r => r.exceptions.includes('unknown_material_preserved')).length, 106);
assert.equal(sample.filter(r => r.review_status !== 'reviewed').length, 179);
assert.ok(toCsv(sample, REVIEW_COLUMNS).includes('"Automated example, checked against page 1."'));
assert.equal(exceptionsFor(sample).length, 110);
assert.equal(validateRows([structuredClone(before)])[0].customer_material, 'galvanized_requires_review');
const bad = [{str:'unexpected', transform:[1, 0, 0, 1, 100, 50]}, {str:'Lorain', transform:[1, 0, 0, 1, 320, 50]}];
assert.throws(() => parsePageItems(bad, 18, name, SOURCE_URL), /Unrecognized service-line ID/);
const result = {engine:'PDF.js in Node', pages:checks.pages.length, full_pdf_rows:rows.length,
  independent_page_checks:checks.pages.length, sample_rows:sample.length, awaiting_review:179,
  reviewed:1, sample_unknown_rows:106, sample_flags:110, status:'PASS'};
console.log(JSON.stringify(result, null, 2));
if (process.argv.includes('--save')) {
  await writeFile(new URL('docs/test-output/core-results.json', app), JSON.stringify(result, null, 2) + '\n');
}
