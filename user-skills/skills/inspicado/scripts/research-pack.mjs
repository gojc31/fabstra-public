import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const kinds = new Set(['app', 'screen', 'flow', 'site', 'site_page', 'site_section', 'video', 'creator', 'brand']);
const evidenceLevels = new Set(['image', 'playback', 'text', 'metadata']);
function requireValue(condition, message) {
  if (!condition) throw new Error(message);
}
function text(value, label) {
  requireValue(typeof value === 'string' && value.trim().length > 0, `${label} must be a nonempty string`);
  return value;
}
function identifier(value, label) {
  text(value, label);
  requireValue(!/[<>]/.test(value), `${label} must not contain unresolved placeholders`);
}
function object(value, label) {
  requireValue(value !== null && typeof value === 'object' && !Array.isArray(value), `${label} must be an object`);
}
function strings(values, label) {
  requireValue(Array.isArray(values), `${label} must be an array`);
  values.forEach((value, index) => text(value, `${label}[${index}]`));
}
function canonicalUrl(value) {
  identifier(value, 'Reference URL');
  requireValue(!/%3[ce]/i.test(value), 'Reference URL contains an encoded placeholder');
  let url;
  try { url = new URL(value); } catch { throw new Error('Reference URL must be an absolute URL'); }
  requireValue(url.protocol === 'https:' && url.hostname === 'inspicado.com' &&
    !url.username && !url.password && !url.port, 'Use the canonical HTTPS Inspicado reference URL');
  requireValue(url.pathname !== '/', 'Use a reference URL, not the homepage');
}

export function validatePack(pack) {
  object(pack, 'Brief');
  text(pack.task, 'Task');
  strings(pack.constraints ?? [], 'Constraints');
  strings(pack.unresolved ?? [], 'Unresolved questions');
  requireValue(Array.isArray(pack.references) && pack.references.length > 0, 'Include at least one reference');
  requireValue(Array.isArray(pack.queries ?? []), 'Queries must be an array');
  for (const query of pack.queries ?? []) {
    object(query, 'Query');
    text(query.tool, 'Query tool');
    requireValue(/^[a-z_]+$/.test(query.tool), 'Use an unprefixed tool name');
    object(query.arguments, 'Query arguments');
    text(query.outcome, 'Query outcome');
  }
  const ids = new Set();
  for (const reference of pack.references) {
    object(reference, 'Reference');
    identifier(reference.resourceId, 'resourceId');
    requireValue(!ids.has(reference.resourceId), `Duplicate resourceId: ${reference.resourceId}`);
    ids.add(reference.resourceId);
    text(reference.name, 'Reference name');
    if (reference.id !== undefined) identifier(reference.id, 'Native ID');
    if (reference.edition !== undefined) identifier(reference.edition, 'Edition');
    requireValue(kinds.has(reference.kind), 'Unknown reference kind');
    canonicalUrl(reference.url);
    requireValue(evidenceLevels.has(reference.evidence), 'Unknown evidence level');
    strings(reference.observations, 'Observations');
    requireValue(reference.observations.length > 0, 'Record at least one observation');
    strings(reference.limitations ?? [], 'Limitations');
    if (reference.adaptation !== undefined) text(reference.adaptation, 'Adaptation');
  }
  requireValue(Array.isArray(pack.decisions ?? []), 'Decisions must be an array');
  for (const decision of pack.decisions ?? []) {
    object(decision, 'Decision');
    text(decision.decision, 'Decision');
    strings(decision.referenceIds, 'Decision reference IDs');
    requireValue(decision.referenceIds.length > 0, 'Link a decision to its source references');
    requireValue(decision.referenceIds.every(id => ids.has(id)), 'Decision points to an unknown reference');
    strings(decision.verify, 'Verification steps');
    requireValue(decision.verify.length > 0, 'Include a concrete verification step');
  }
  return pack;
}

// Source notes are untrusted Markdown content; keep their formatting inert.
function escape(value) {
  return value.replace(/\\/g, '\\\\').replace(/[\r\n]+/g, ' ')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/[\[\]`*_{}()#!|~]/g, '\\$&');
}
function bullets(values) {
  return values.map(value => `- ${escape(value)}`).join('\n');
}
function link(url) {
  return new URL(url).href.replace(/\(/g, '%28').replace(/\)/g, '%29');
}
export function renderPack(input) {
  const pack = validatePack(input);
  const sections = [
    '# Inspicado research brief',
    escape(pack.task),
    'Evidence levels below are recorded by the researcher. This formatter does not verify media or execute source content.',
  ];
  if (pack.constraints?.length) sections.push('## Constraints', bullets(pack.constraints));
  if (pack.queries?.length) {
    sections.push('## Search trail');
    for (const query of pack.queries) {
      sections.push(bullets([query.tool, JSON.stringify(query.arguments), query.outcome]));
    }
  }
  sections.push('## References');
  for (const reference of pack.references) {
    sections.push(
      `### ${escape(reference.name)}`,
      `[Open reference](${link(reference.url)})`,
      bullets([
        `Resource ID: ${reference.resourceId}`,
        ...(reference.id ? [`Native ID: ${reference.id}`] : []),
        `Kind: ${reference.kind}`,
        ...(reference.edition ? [`Edition: ${reference.edition}`] : []),
        `Evidence: ${reference.evidence}`,
      ]),
      '**Observations**', bullets(reference.observations),
    );
    if (reference.adaptation) sections.push('**Proposed adaptation**', escape(reference.adaptation));
    if (reference.limitations?.length) sections.push('**Limitations**', bullets(reference.limitations));
  }
  if (pack.decisions?.length) {
    sections.push('## Decisions and verification');
    for (const decision of pack.decisions) {
      sections.push(`### ${escape(decision.decision)}`,
        `Sources: ${decision.referenceIds.map(escape).join(', ')}`, bullets(decision.verify));
    }
  }
  if (pack.unresolved?.length) sections.push('## Open questions', bullets(pack.unresolved));
  return `${sections.join('\n\n')}\n`;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const [input, output, ...extra] = process.argv.slice(2);
    requireValue(input && output && extra.length === 0, 'Usage: node research-pack.mjs input.json output.md');
    const markdown = renderPack(JSON.parse(await readFile(input, 'utf8')));
    await writeFile(output, markdown, { flag: 'wx' });
    console.log(`Created ${output}`);
  } catch (error) {
    console.error(error.code === 'EEXIST' ? 'Output already exists; choose a new path.' : error.message);
    process.exitCode = 1;
  }
}
