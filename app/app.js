import {openPdf, readPages, validateRows, exceptionsFor, toCsv, allowedMappings, saveDecision,
  REVIEW_COLUMNS, EXCEPTION_COLUMNS, PARSER_VERSION, SOURCE_URL} from './core.js';

const $ = selector => document.querySelector(selector);
const bundledPdf = 'data/oberlin-2024-inventory.pdf';
const pageSize = 25;
let rows = [];
let filter = 'all';
let pageIndex = 0;
let selected = null;
let activePdf = null;
let documentPromise = null;
let localUrl = bundledPdf;
let loadNumber = 0;
let unsavedReview = false;

function canReplaceInventory() {
  return !unsavedReview || window.confirm('Discard review changes since your last inventory download?');
}

function releasePdf() {
  documentPromise?.then(doc => doc.loadingTask.destroy()).catch(() => {});
  documentPromise = null;
  if (localUrl.startsWith('blob:')) URL.revokeObjectURL(localUrl);
  localUrl = bundledPdf;
  activePdf = null;
}

function pdf() {
  if (!documentPromise) documentPromise = openPdf(activePdf || bundledPdf);
  return documentPromise;
}

function beginLoad() {
  loadNumber++;
  if ($('#review-dialog').open) $('#review-dialog').close();
  releasePdf();
  unsavedReview = false;
  rows = [];
  selected = null;
  pageIndex = 0;
  filter = 'all';
  $('#search').value = '';
  $('#download-status').textContent = '';
  $('#parse-status').textContent = '';
  $('#workspace').classList.add('hidden');
  $('#export').classList.add('hidden');
  return loadNumber;
}

function showRows(data, title) {
  rows = data;
  $('#dataset-title').textContent = title;
  $('#dataset-meta').textContent = 'Oberlin Water Department · 2024 inventory · ' + rows.length.toLocaleString() + ' rows';
  $('#workspace').classList.remove('hidden');
  render();
  $('#workspace').scrollIntoView();
}

function cell(tr, text, tag = 'td') {
  const el = document.createElement(tag);
  el.textContent = text;
  tr.append(el);
  return el;
}

function render() {
  const unknown = row => row.exceptions.includes('unknown_material_preserved');
  const pending = rows.filter(row => row.review_status !== 'reviewed').length;
  $('#stat-total').textContent = rows.length.toLocaleString();
  $('#stat-unknown').textContent = rows.filter(unknown).length;
  $('#stat-review').textContent = pending.toLocaleString();
  $('#stat-reviewed').textContent = rows.length - pending;
  const query = $('#search').value.trim().toLowerCase();
  const visible = rows.filter(row => {
    if (filter === 'unknown' && !unknown(row)) return false;
    if (filter === 'review' && row.review_status === 'reviewed') return false;
    return [row.service_line_id, row.street_number, row.street_name].join(' ').toLowerCase().includes(query);
  });
  pageIndex = Math.min(pageIndex, Math.max(0, Math.ceil(visible.length / pageSize) - 1));
  const first = pageIndex * pageSize;
  const shown = visible.slice(first, first + pageSize);
  const body = $('#rows');
  body.replaceChildren();
  for (const row of shown) {
    const tr = document.createElement('tr');
    const address = cell(tr, '');
    const button = cell(address, [row.street_number, row.street_name].join(' '), 'button');
    button.className = 'row-button';
    button.addEventListener('click', () => openReview(row));
    cell(address, row.service_line_id, 'small');
    cell(tr, row.system_material_raw || 'Blank');
    cell(tr, row.customer_material_raw || 'Blank');
    cell(tr, 'p. ' + row.source_page + ' · row ' + row.source_row);
    const checked = row.review_status === 'reviewed';
    cell(cell(tr, ''), checked ? 'Checked' : 'Awaiting review', 'span').className = 'pill';
    body.append(tr);
  }
  $('#row-count').textContent = visible.length
    ? 'Rows ' + (first + 1) + '–' + (first + shown.length) + ' of ' + visible.length.toLocaleString() + ' matching'
    : 'No rows match. Try another street, line ID or filter.';
  $('#prev-btn').disabled = pageIndex === 0;
  $('#next-btn').disabled = first + shown.length >= visible.length;
  for (const el of document.querySelectorAll('.filter')) el.setAttribute('aria-pressed', String(filter === el.dataset.filter));
  $('#export-meta').textContent = 'Exports include all ' + rows.length.toLocaleString() + ' records, regardless of the current filter. ' + pending.toLocaleString() + ' await review.';
}

async function showSourceStrip(row) {
  const target = $('#source-preview');
  if (!activePdf && row.source_page === 1 && row.source_row === 1 && row.service_line_id === '11*00100*6') {
    const image = document.createElement('img');
    image.src = 'assets/source-first-rows.png';
    image.alt = 'First three source rows. The first shows Unknown - Likely Lead and Galvanized.';
    const caption = document.createElement('p');
    caption.textContent = 'First three data rows on page 1. The selected row is at the top.';
    target.replaceChildren(image, caption);
    return;
  }
  target.textContent = 'Reading the original page…';
  try {
    const doc = await pdf();
    const page = await doc.getPage(row.source_page);
    const content = await page.getTextContent();
    const match = content.items.find(item => item.str.trim() === row.service_line_id);
    if (!match) throw new Error('Line ID unavailable');
    const scale = 3;
    const viewport = page.getViewport({scale});
    const baseline = viewport.convertToViewportPoint(0, match.transform[5])[1];
    const canvas = document.createElement('canvas');
    canvas.width = Math.ceil((704 - 147) * scale);
    canvas.height = Math.ceil(10 * scale);
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', 'Original PDF row, from street number through customer material.');
    await page.render({canvas, canvasContext: canvas.getContext('2d'), viewport,
      transform: [1, 0, 0, 1, -147 * scale, -baseline + 7 * scale]}).promise;
    if (selected === row) target.replaceChildren(canvas);
  } catch {
    if (selected === row) target.textContent = 'Use the original page link above to check this row.';
  }
}

function openReview(row) {
  selected = row;
  $('#dialog-location').textContent = [row.street_number, row.street_name].join(' ');
  const source = $('#dialog-source');
  const link = document.createElement('a');
  link.href = localUrl + '#page=' + row.source_page;
  link.target = '_blank';
  link.rel = 'noopener';
  link.textContent = 'Open original page ' + row.source_page + ' ↗';
  source.replaceChildren(link, ' · data row ' + row.source_row + ' · ' + row.service_line_id);
  $('#dialog-flags').replaceChildren(...row.exceptions.map(flag => {
    const el = document.createElement('span');
    el.className = 'pill unknown';
    el.textContent = flag.replaceAll('_', ' ');
    return el;
  }));
  for (const side of ['system', 'customer']) {
    const raw = row[side + '_material_raw'];
    $('#' + side + '-raw').textContent = raw || 'Blank';
    const select = $('#' + side + '-normalized');
    select.replaceChildren(...allowedMappings(raw).map(value => new Option(value.replaceAll('_', ' '), value)));
    select.value = row[side + '_material'];
  }
  $('#review-note').value = row.review_note;
  $('#decision-status').textContent = '';
  $('#review-dialog').showModal();
  showSourceStrip(row);
}

function save(reviewed) {
  try {
    saveDecision(selected, $('#system-normalized').value, $('#customer-normalized').value, $('#review-note').value, reviewed);
    unsavedReview = true;
    $('#review-dialog').close();
    selected = null;
    render();
  } catch (error) {
    $('#decision-status').textContent = error.message;
    $('#review-note').focus();
  }
}

function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], {type}));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  $('#download-status').textContent = 'Prepared ' + name + ' for download.';
}

$('#sample-btn').addEventListener('click', () => {
  if (!window.AFTERPIPE_SAMPLE?.length) {
    $('#parse-status').textContent = 'The bundled sample could not be read.';
    return;
  }
  if (!canReplaceInventory()) return;
  beginLoad();
  $('#pdf-file').value = '';
  showRows(validateRows(structuredClone(window.AFTERPIPE_SAMPLE)), 'First three pages');
});

async function loadFull(file) {
  let citation = SOURCE_URL;
  if (file) {
    try {
      const url = new URL($('#source-url').value);
      if (!['https:', 'http:'].includes(url.protocol)) throw new Error();
      citation = url.href;
    } catch {
      $('#parse-status').textContent = 'Enter an http or https URL for the public citation.';
      return;
    }
  }
  const token = ++loadNumber;
  let candidate = null;
  $('#parse-status').textContent = 'Opening the PDF…';
  try {
    candidate = await openPdf(file || bundledPdf);
    if (token !== loadNumber) return;
    const records = await readPages(candidate, file?.name || 'oberlin-2024-inventory.pdf', citation, (number, total) => {
      if (token === loadNumber) $('#parse-status').textContent = 'Reading page ' + number + ' of ' + total + '…';
    });
    if (token !== loadNumber) return;
    if (!canReplaceInventory()) {
      $('#parse-status').textContent = 'Kept the current inventory and its review notes.';
      return;
    }
    // Keep the old document available until every replacement page has been read.
    beginLoad();
    activePdf = file;
    if (file) localUrl = URL.createObjectURL(file);
    documentPromise = Promise.resolve(candidate);
    $('#parse-status').textContent = 'Read ' + records.length.toLocaleString() + ' rows on ' + candidate.numPages + ' pages.';
    candidate = null;
    showRows(records, file?.name || 'Full 2024 inventory');
  } catch (error) {
    if (token === loadNumber) $('#parse-status').textContent = 'Could not read this PDF. ' + error.message;
  } finally {
    if (candidate) await candidate.loadingTask.destroy();
  }
}

$('#full-btn').addEventListener('click', () => { $('#pdf-file').value = ''; loadFull(null); });
$('#pdf-file').addEventListener('change', event => { if (event.target.files[0]) loadFull(event.target.files[0]); });
$('#new-btn').addEventListener('click', () => {
  if (!canReplaceInventory()) return;
  beginLoad();
  $('#pdf-file').value = '';
  $('#sample-btn').focus();
});
$('#search').addEventListener('input', () => { pageIndex = 0; render(); });
for (const button of document.querySelectorAll('.filter')) {
  button.addEventListener('click', () => { filter = button.dataset.filter; pageIndex = 0; render(); });
}
$('#prev-btn').addEventListener('click', () => { pageIndex--; render(); });
$('#next-btn').addEventListener('click', () => { pageIndex++; render(); });
$('#save-review').addEventListener('click', () => save(true));
$('#save-draft').addEventListener('click', () => save(false));
$('#review-dialog').addEventListener('close', () => { selected = null; });
$('#export-next').addEventListener('click', () => {
  $('#export').classList.remove('hidden');
  $('#export').scrollIntoView();
});
$('#csv-btn').addEventListener('click', () => {
  download('afterpipe_reviewed_inventory.csv', toCsv(rows, REVIEW_COLUMNS), 'text/csv;charset=utf-8');
  unsavedReview = false;
});
$('#queue-btn').addEventListener('click', () => download('afterpipe_review_queue.csv', toCsv(rows.filter(row => row.review_status !== 'reviewed'), REVIEW_COLUMNS), 'text/csv;charset=utf-8'));
$('#exceptions-btn').addEventListener('click', () => download('afterpipe_exceptions.csv', toCsv(exceptionsFor(rows), EXCEPTION_COLUMNS), 'text/csv;charset=utf-8'));
$('#manifest-btn').addEventListener('click', () => {
  const reviewed = rows.filter(row => row.review_status === 'reviewed').length;
  const manifest = {parser_version: PARSER_VERSION, input: $('#dataset-title').textContent,
    generated_at: new Date().toISOString(), source_filename: rows[0].source_filename,
    source_url: rows[0].source_url, row_count: rows.length, reviewed_count: reviewed,
    needs_review_count: rows.length - reviewed, exception_count: exceptionsFor(rows).length,
    unknown_rows_preserved: rows.filter(row => row.exceptions.includes('unknown_material_preserved')).length,
    limits: 'Transcription of the 2024 inventory. Pipe material and water quality have not been independently established.'};
  download('afterpipe_run_manifest.json', JSON.stringify(manifest, null, 2), 'application/json');
});
