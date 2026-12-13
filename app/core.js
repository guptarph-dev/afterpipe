export const PARSER_VERSION = 'oberlin-coordinate-v1.1.0';
export const SOURCE_URL = 'https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf';

export function normalizeMaterial(raw) {
  const value = (raw || '').trim().toLowerCase().replace(/\s+/g, ' ');
  if (!value) return 'unmapped';
  if (value === 'lead') return 'lead';
  if (value === 'galvanized') return 'galvanized_requires_review';
  if (value.includes('unknown') && (value.includes('likely non') || value.includes('unlikely lead'))) return 'unknown_likely_non_lead';
  if (value.includes('unknown') && value.includes('likely lead')) return 'unknown_likely_lead';
  if (value.includes('unknown')) return 'unknown';
  if (['non-lead','non-lead - copper','non-lead - other','non-lead - plastic'].includes(value)) return 'non_lead';
  return 'unmapped';
}

export function deriveOverall(system, customer) {
  const values = [system, customer];
  if (values.includes('lead')) return 'lead_reported';
  if (values.some(v => v.startsWith('unknown'))) return 'unknown';
  if (values.includes('galvanized_requires_review')) return 'galvanized_requires_review';
  if (values.every(v => v === 'non_lead')) return 'non_lead_reported';
  return 'needs_review';
}

export function validateRows(rows) {
  const counts = new Map();
  for (const row of rows) counts.set(row.service_line_id, (counts.get(row.service_line_id) || 0) + 1);
  for (const row of rows) {
    row.system_material = normalizeMaterial(row.system_material_raw);
    row.customer_material = normalizeMaterial(row.customer_material_raw);
    row.overall_classification = deriveOverall(row.system_material, row.customer_material);
    row.review_status = 'needs_review';
    row.review_note = '';
    refreshFlags(row, counts.get(row.service_line_id) > 1);
  }
  return rows;
}

function refreshFlags(row, duplicate) {
  const flags = [];
  const sides = [row.system_material, row.customer_material];
  if (!row.service_line_id) flags.push('missing_service_line_id');
  if (!row.street_number || !row.street_name) flags.push('incomplete_location');
  if (!row.system_material_raw) flags.push('missing_system_material');
  if (!row.customer_material_raw) flags.push('missing_customer_material');
  if (row.service_line_id && duplicate) flags.push('duplicate_service_line_id');
  if (sides.includes('unmapped')) flags.push('unsupported_material_label');
  if (sides.some(value => value.startsWith('unknown'))) flags.push('unknown_material_preserved');
  const printed = [row.system_material_raw, row.customer_material_raw].map(normalizeMaterial);
  if ([...sides, ...printed].includes('galvanized_requires_review')) flags.push('galvanized_requires_history_review');
  if (row.overall_classification_raw) {
    const material = normalizeMaterial(row.overall_classification_raw);
    if (material === 'unmapped' || deriveOverall(material, material) !== row.overall_classification) {
      flags.push('classification_mismatch');
    }
  }
  row.exceptions = flags;
}

export const MATERIALS = ['lead', 'non_lead', 'unknown', 'unknown_likely_lead',
  'unknown_likely_non_lead', 'galvanized_requires_review', 'unmapped'];

export function allowedMappings(raw) {
  const original = normalizeMaterial(raw);
  if (original === 'unmapped' && String(raw || '').trim()) return MATERIALS;
  return [...new Set([original, 'unknown'])];
}

export function saveDecision(row, system, customer, note, reviewed) {
  if (!allowedMappings(row.system_material_raw).includes(system) ||
      !allowedMappings(row.customer_material_raw).includes(customer)) {
    throw new Error('Keep the printed uncertainty on each side.');
  }
  if (!note.trim() && (reviewed || system !== row.system_material || customer !== row.customer_material)) {
    throw new Error('Add a note about what you checked.');
  }
  row.system_material = system;
  row.customer_material = customer;
  row.overall_classification = deriveOverall(system, customer);
  row.review_note = note.trim();
  row.review_status = reviewed ? 'reviewed' : 'needs_review';
  refreshFlags(row, row.exceptions.includes('duplicate_service_line_id'));
}

function rowFromItems(items, pageNumber, sourceRow, filename, sourceUrl) {
  const columns = {
    service_line_id: [0, 147], street_number: [147, 179.65], street_name: [179.65, 256.05],
    city: [256.05, 292.8], zip_code: [292.8, 317.05], county: [317.05, 348.4],
    system_material_raw: [348.4, 424.9], previously_lead: [424.9, 461.65],
    installation_date: [461.65, 504], metered: [504, 536.55], service_use: [536.55, 572.15],
    service_size: [572.15, 615], customer_material_raw: [615, 900]
  };
  const row = {source_filename: filename, source_url: sourceUrl, source_page: pageNumber, source_row: sourceRow};
  Object.entries(columns).forEach(([key, [min, max]]) => {
    row[key] = items.filter(item => item.x >= min && item.x < max).sort((a,b) => a.x-b.x).map(item => item.str.trim()).join(' ').trim();
  });
  return row;
}

export function parsePageItems(textItems, pageNumber, filename, sourceUrl) {
  const items = textItems.filter(item => item.str.trim()).map(item => ({str:item.str, x:item.transform[4], y:item.transform[5]}));
  const lines = [];
  items.sort((a,b) => b.y-a.y || a.x-b.x).forEach(item => {
    let line = lines.find(group => Math.abs(group.y-item.y) <= 1.25);
    if (!line) { line = {y:item.y, items:[]}; lines.push(line); }
    line.items.push(item);
  });
  const rows = [];
  lines.sort((a,b) => b.y-a.y).forEach(line => {
    const id = line.items.filter(i => i.x < 147).map(i => i.str.trim()).join('');
    if (!/^\d{2}\*\d+[A-Z]?\*\d+$/.test(id)) {
      if (line.items.some(i => i.x >= 317.05 && i.x < 348.4 && i.str.trim() === 'Lorain')) {
        throw new Error(`Unrecognized service-line ID on page ${pageNumber}: ${id}`);
      }
      return;
    }
    rows.push(rowFromItems(line.items, pageNumber, rows.length + 1, filename, sourceUrl));
  });
  return rows;
}

export async function openPdf(source) {
  const pdfjs = await import('./vendor/pdf.mjs');
  pdfjs.GlobalWorkerOptions.workerSrc = new URL('./vendor/pdf.worker.mjs', import.meta.url).href;
  const options = typeof source === 'string' ? {url: source} : {data: await source.arrayBuffer()};
  return pdfjs.getDocument(options).promise;
}

export async function readPages(document, filename, sourceUrl, onProgress = () => {}) {
  const rows = [];
  for (let number = 1; number <= document.numPages; number++) {
    onProgress(number, document.numPages);
    const page = await document.getPage(number);
    const content = await page.getTextContent();
    const records = parsePageItems(content.items, number, filename, sourceUrl);
    if (!records.length) throw new Error(`No Oberlin records on page ${number}. Check the PDF layout and text layer.`);
    rows.push(...records);
    page.cleanup();
  }
  return validateRows(rows);
}

export async function parsePdf(file, sourceUrl, onProgress) {
  const document = await openPdf(file);
  try {
    return await readPages(document, file.name, sourceUrl, onProgress);
  } finally {
    await document.loadingTask.destroy();
  }
}

export function exceptionsFor(rows) {
  const output = [];
  rows.forEach(row => row.exceptions.forEach(code => output.push({
    service_line_id: row.service_line_id, source_filename: row.source_filename,
    source_page: row.source_page, source_row: row.source_row, exception: code,
    review_status: row.review_status, review_note: row.review_note, system_material_raw: row.system_material_raw,
    customer_material_raw: row.customer_material_raw, source_url: row.source_url
  })));
  return output;
}

export function toCsv(records, columns) {
  const quote = value => '"' + String(value ?? '').replaceAll('"', '""') + '"';
  const lines = records.map(record => columns.map(column => {
    if (column === 'flags') return quote((record.exceptions || []).join(';'));
    if (column === 'source_page_url') return quote(record.source_url.split('#')[0] + '#page=' + record.source_page);
    return quote(record[column]);
  }).join(','));
  return '\ufeff' + [columns.map(quote).join(','), ...lines].join('\r\n') + '\r\n';
}

export const REVIEW_COLUMNS = ['service_line_id','street_number','street_name','city','zip_code','county','previously_lead','installation_date','metered','service_use','service_size','system_material_raw','system_material','customer_material_raw','customer_material','overall_classification','flags','review_status','review_note','source_filename','source_page','source_row','source_url','source_page_url'];
export const EXCEPTION_COLUMNS = ['service_line_id','source_filename','source_page','source_row','exception','review_status','review_note','system_material_raw','customer_material_raw','source_url','source_page_url'];
