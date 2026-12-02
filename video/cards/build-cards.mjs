#!/usr/bin/env node
// Builds every Judge-C video card and end card as a 1920x1080 SVG in video/cards/.
//
// Usage: node video/cards/build-cards.mjs
//
// The card text comes from the scene files, never from this script: each `card:<id>` SHOW cell in
// video/script/scene-01.md to scene-12.md quotes exactly one string, and a card shows its rows'
// quotes in script order. The first row is the headline; later rows say "second line", "caption"
// or "stamp". A card revealed over k rows also gets frames <id>-1.svg to <id>-(k-1).svg, each laid
// out like the full card so nothing shifts between frames.
//
// A card whose SOURCE cells cite an evals/ file that doesn't exist yet gets the corner tag
// "DRAFT, numbers pending" and a line in PENDING.md. Once the source is public and the scene text
// is confirmed, rerunning this script drops the tag. The script owns video/cards/*.svg and removes
// any SVG it didn't build, so a renamed card can't leave a stale file behind.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { tableRows } from '../script-lint.mjs';
import { AMBER, BODY, BOTTOM, HEAD, INK, LEFT, MUTED, RIGHT, TOP, draftTag, svgDoc, text, wrap } from './svg-kit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..');
const SCRIPT = path.join(REPO, 'video', 'script');
const POINT_CUE = /\s*\(point:[^)]*\)\s*$/i;
const ROLES = ['second line', 'caption', 'stamp'];
// End-card rows map to file names in script order, per scene. A changed count fails the build.
const END_CARDS = { '04': ['end-v1-next'], 12: ['end-v3-doi', 'end-v3-links', 'end-v3-license', 'end-v3-back-to-v1'] };

function sceneRows() {
  return Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, '0')).flatMap(n => {
    const file = path.join(SCRIPT, `scene-${n}.md`);
    return tableRows(fs.readFileSync(file, 'utf8')).map(r => ({ ...r, scene: n, show: r.show.replace(POINT_CUE, '').trim() }));
  });
}

const quotesOf = s => [...s.matchAll(/"([^"]+)"/g)].map(m => m[1]);
const missingSources = source => [...source.matchAll(/(evals\/[\w./-]+\.(?:json|csv))/g)]
  .map(m => m[1]).filter(p => !fs.existsSync(path.join(REPO, p)));

// Card id -> { lines: [{ role, text }], pending, missing }, in script order.
export function cardSpecs(rows = sceneRows()) {
  const specs = new Map();
  for (const r of rows) {
    const m = r.show.match(/^card:\s*([a-z0-9][\w-]*)(.*)$/i);
    if (!m) continue;
    const [, id, rest] = m;
    const q = quotesOf(rest);
    if (q.length !== 1) throw new Error(`scene-${r.scene}.md:${r.line} card ${id} needs exactly one quote, found ${q.length}`);
    const label = rest.slice(0, rest.indexOf('"')).replace(/^[\s,]+|[\s,]+$/g, '').toLowerCase();
    if (!specs.has(id)) specs.set(id, { lines: [], missing: new Set() });
    const spec = specs.get(id);
    const role = label || 'headline';
    if ((role === 'headline') !== (spec.lines.length === 0) || (label && !ROLES.includes(label))) {
      throw new Error(`scene-${r.scene}.md:${r.line} card ${id} row role "${role}" is out of order or unknown`);
    }
    spec.lines.push({ role, text: q[0] });
    for (const p of missingSources(r.source)) spec.missing.add(p);
  }
  for (const spec of specs.values()) spec.pending = spec.missing.size > 0;
  return specs;
}

// Lay out a card's lines once, so every frame of the card puts each line in the same place.
function layout(lines) {
  const x = LEFT + 40;
  const width = RIGHT - x;
  const blocks = lines.map((l, i) => {
    if (l.role === 'headline') {
      const size = [112, 96, 84, 72].find(s => wrap(l.text, s, width, 0.5).length <= 2) || 72;
      return { i, role: l.role, size, rows: wrap(l.text, size, width, 0.5), lh: size * 1.1, gap: 0 };
    }
    if (l.role === 'second line') return { i, role: l.role, size: 56, rows: wrap(l.text, 56, width, 0.52), lh: 56 * 1.3, gap: 48 };
    if (l.role === 'caption') return { i, role: l.role, size: 40, rows: wrap(l.text, 40, width, 0.52), lh: 40 * 1.3, gap: 36 };
    return { i, role: l.role, size: 64, rows: [l.text], lh: 64 + 48, gap: 56 };
  });
  const total = blocks.reduce((h, b) => h + b.gap + b.rows.length * b.lh, 0);
  let y = (TOP + BOTTOM) / 2 - total / 2;
  for (const b of blocks) {
    y += b.gap;
    b.top = y;
    y += b.rows.length * b.lh;
  }
  return { x, blocks, top: blocks[0].top, bottom: y };
}

function renderCard(id, spec, k) {
  const { x, blocks, top } = layout(spec.lines);
  const shown = blocks.slice(0, k);
  const last = shown.at(-1);
  let body = `<rect x="${LEFT}" y="${Math.round(top)}" width="8" height="${Math.round(last.top + last.rows.length * last.lh - top)}" fill="${AMBER}"/>\n`;
  for (const b of shown) {
    const attrs = `data-line="${b.i + 1}"`;
    if (b.role === 'stamp') {
      const w = Math.round(spec.lines[b.i].text.length * b.size * 0.52 + 72);
      body += `<rect x="${x}" y="${Math.round(b.top)}" width="${w}" height="${b.lh}" rx="8" fill="${AMBER}"/>\n`;
      body += `${text(x + 36, Math.round(b.top + b.lh / 2 + b.size * 0.34), b.rows[0], { size: b.size, family: HEAD, weight: 700, attrs })}\n`;
      continue;
    }
    const style = b.role === 'headline'
      ? { size: b.size, family: HEAD, weight: 700, spacing: '-0.02em' }
      : { size: b.size, family: BODY, weight: b.role === 'caption' ? 400 : 500, fill: b.role === 'caption' ? MUTED : INK };
    b.rows.forEach((row, j) => {
      body += `${text(x, Math.round(b.top + j * b.lh + b.size * 0.9), row, { ...style, attrs })}\n`;
    });
  }
  if (spec.pending) body += draftTag();
  const what = k === spec.lines.length ? 'full card' : `frame ${k} of ${spec.lines.length}, first ${k} line${k > 1 ? 's' : ''}`;
  return svgDoc(`Judge-C video card ${id}, ${what}. Text comes from the scene files.`, body);
}

// Rows of label and value, left-aligned with an amber rule under each label.
function renderList(desc, heading, items) {
  let body = '';
  const x = LEFT + 40;
  const step = items.some(i => i.value.length > 40) ? 170 : 190;
  let y = (TOP + BOTTOM) / 2 - ((heading ? 120 : 0) + items.length * step) / 2;
  body += `<rect x="${LEFT}" y="${Math.round(y)}" width="8" height="${Math.round((heading ? 120 : 0) + items.length * step - 40)}" fill="${AMBER}"/>\n`;
  if (heading) {
    body += `${text(x, Math.round(y + 64), heading, { size: 72, family: HEAD, weight: 700, spacing: '-0.02em' })}\n`;
    y += 120;
  }
  for (const it of items) {
    body += `${text(x, Math.round(y + 40), it.label, { size: 34, weight: 500, fill: MUTED, spacing: '0.08em' })}\n`;
    body += `<rect x="${x}" y="${Math.round(y + 56)}" width="64" height="4" fill="${AMBER}"/>\n`;
    const size = it.value.length > 40 ? 40 : 64;
    body += `${text(x, Math.round(y + 56 + 16 + size), it.value, { size, family: size > 40 ? HEAD : BODY, weight: size > 40 ? 700 : 500, spacing: size > 40 ? '-0.02em' : undefined })}\n`;
    y += step;
  }
  return svgDoc(desc, body);
}

function endCards(rows) {
  const cff = fs.readFileSync(path.join(REPO, 'CITATION.cff'), 'utf8');
  const doi = cff.match(/^doi:\s*(\S+)/m)[1];
  const repo = cff.match(/^repository-code:\s*"https:\/\/([^"]+)"/m)[1];
  const licenses = [...cff.matchAll(/^\s+- (Apache-2\.0|CC-BY-4\.0)$/gm)].map(m => m[1]);
  if (licenses.join() !== 'Apache-2.0,CC-BY-4.0') throw new Error(`CITATION.cff licenses changed: ${licenses.join(', ')}`);
  const out = new Map();
  for (const [scene, names] of Object.entries(END_CARDS)) {
    const ends = rows.filter(r => r.scene === String(scene).padStart(2, '0') && /^end\b/i.test(r.show));
    if (ends.length !== names.length) throw new Error(`scene-${scene}.md has ${ends.length} end-card rows, expected ${names.length}`);
    names.forEach((name, i) => out.set(name, ends[i]));
  }
  const titled = (row, labels) => {
    const q = quotesOf(row.show);
    if (q.length !== labels.length) throw new Error(`scene-${row.scene}.md:${row.line} expected ${labels.length} quoted titles`);
    return q.map((value, i) => ({ label: labels[i], value }));
  };
  const doiRow = out.get('end-v3-doi');
  if (!doiRow.show.includes(doi)) throw new Error(`scene-${doiRow.scene}.md:${doiRow.line} DOI differs from CITATION.cff ${doi}`);
  return new Map([
    ['end-v1-next', renderList('Judge-C V1 end card: the next two videos.', 'Watch next', titled(out.get('end-v1-next'), ['VIDEO 2', 'VIDEO 3']))],
    ['end-v3-doi', renderList('Judge-C V3 end card: the DOI from CITATION.cff.', 'Cite Judge-C', [{ label: 'DOI', value: doi }])],
    ['end-v3-links', renderList('Judge-C V3 end card: repo, full report and case study links.', 'Links', [
      { label: 'REPO', value: repo },
      { label: 'FULL REPORT', value: `${repo}/blob/main/REPORT.md` },
      { label: 'CASE STUDY', value: `${repo}/tree/main/case-files` },
    ])],
    ['end-v3-license', renderList('Judge-C V3 end card: the licenses from CITATION.cff.', 'Licenses', [
      { label: 'CODE', value: 'Apache 2.0' },
      { label: 'DATA', value: 'CC BY 4.0' },
    ])],
    ['end-v3-back-to-v1', renderList('Judge-C V3 end card: back to the first video.', 'Watch next', titled(out.get('end-v3-back-to-v1'), ['VIDEO 1']))],
  ]);
}

function pendingList(specs) {
  if (![...specs].some(([, spec]) => spec.pending)) {
    return [
      '# Pending cards',
      '',
      'No card is pending. Every card cites a public source, so none carries the "DRAFT, numbers pending" tag.',
      '',
      'Run this from the repo root after a cited source changes, and it rewrites this list:',
      '',
      '```',
      'node video/cards/build-cards.mjs',
      '```',
      '',
    ].join('\n');
  }
  const lines = [
    '# Pending cards',
    '',
    'These cards carry the corner tag "DRAFT, numbers pending" because a source they cite is not public yet.',
    'Joseph confirms every predictor number in writing before any of these cards is recorded.',
    '',
    'After confirmation, update the scene text if a number changed, publish the cited source, then run this from the repo root:',
    '',
    '```',
    'node video/cards/build-cards.mjs',
    '```',
    '',
    'The build drops the tag from a card once every evals/ file it cites exists, and it rewrites this list.',
    '',
  ];
  for (const [id, spec] of specs) {
    if (!spec.pending) continue;
    const frames = Array.from({ length: spec.lines.length - 1 }, (_, i) => `${id}-${i + 1}.svg`);
    lines.push(`- ${[`${id}.svg`, ...frames].join(', ')}, waiting on ${[...spec.missing].join(', ')}`);
  }
  return `${lines.join('\n')}\n`;
}

export function build() {
  const rows = sceneRows();
  const specs = cardSpecs(rows);
  const files = new Map();
  for (const [id, spec] of specs) {
    files.set(`${id}.svg`, renderCard(id, spec, spec.lines.length));
    for (let k = 1; k < spec.lines.length; k++) files.set(`${id}-${k}.svg`, renderCard(id, spec, k));
  }
  for (const [name, svg] of endCards(rows)) files.set(`${name}.svg`, svg);
  for (const n of fs.readdirSync(HERE)) if (n.endsWith('.svg') && !files.has(n)) fs.rmSync(path.join(HERE, n));
  for (const [n, svg] of files) fs.writeFileSync(path.join(HERE, n), svg);
  fs.writeFileSync(path.join(HERE, 'PENDING.md'), pendingList(specs));
  return { files: [...files.keys()], pending: [...specs].filter(([, s]) => s.pending).map(([id]) => id) };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const r = build();
  process.stdout.write(`build-cards: ${r.files.length} SVG files, ${r.pending.length} pending (${r.pending.join(', ')})\n`);
}
