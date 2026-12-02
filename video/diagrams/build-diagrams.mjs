#!/usr/bin/env node
// Builds the two Judge-C video diagrams as 1920x1080 SVG frames in video/diagrams/.
//
// Usage: node video/diagrams/build-diagrams.mjs
//
// The script lint finds a diagram by its id, so <id>.svg is always the complete diagram. Numbered
// frames carry the reveals the SHOW cells ask for:
//   predictor-method-1..4   scene 02 rows 1-4 (rows 4 and 5 share frame 4, all four steps)
//   predictor-method.svg    scene 02 row 6, the four steps plus "my score first, board second"
//   predictor-method-margin scene 04 row 1, "my line: 35" marked below "50"
//   judge-c-env-1           scene 06 row 1, the container and five unlabeled tool arrows
//   judge-c-env-2           scene 06 row 2, the five tool names
//   judge-c-env-3..5        scene 06 row 3, files, database and API labeled one at a time
//   judge-c-env-6           scene 06 row 4, the crossed-out globe outside the container wall
//   judge-c-env.svg         scene 06 row 5, the grader box "pass = exactly 1.0"
// Tool names and resources follow REPORT.md#environment.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { AMBER, BODY, CREAM, HEAD, INK, LEFT, MUTED, arrow, svgDoc, text } from '../cards/svg-kit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));

// One labeled box: the label is centered, the box outline is ink at 3 px, radius 8.
function box(x, y, w, h, label, { size = 44, fill = CREAM, stroke = INK, family = HEAD, weight = 700 } = {}) {
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="${fill}" stroke="${stroke}" stroke-width="3"/>\n`
    + `${text(x + w / 2, Math.round(y + h / 2 + size * 0.34), label, { size, family, weight, anchor: 'middle' })}\n`;
}

// predictor-method: Task -> Local runs -> My score -> Board score, left to right.
const STEPS = ['Task', 'Local runs', 'My score', 'Board score'];
const SX = [LEFT, 424, 752, 1080];
const SW = 264;
const SY = 260;
const SH = 150;

function predictor({ steps, note, order, margin }) {
  let body = `<g${margin ? ' opacity="0.4"' : ''}>\n`;
  for (let i = 0; i < steps; i++) {
    body += box(SX[i], SY, SW, SH, STEPS[i], { size: 38, fill: i === 3 ? AMBER : CREAM });
    if (i > 0) body += arrow(SX[i - 1] + SW + 8, SY + SH / 2, SX[i] - 8, SY + SH / 2);
  }
  body += '</g>\n';
  if (note) {
    // One <text> with a tspan per line, so the note reads as the single quote scene 02 gives it.
    const rows = ['Stand-ins built from', 'real pass and fail', 'outcomes'];
    const spans = rows.map((l, j) => `<tspan x="${SX[1]}" y="${SY + SH + 56 + j * 40}">${l}</tspan>`).join(' ');
    body += `<text font-family="${BODY}" font-size="30" font-weight="400" fill="${MUTED}">${spans}</text>\n`;
  }
  if (order) {
    body += arrow(SX[2] + 24, SY + SH + 70, SX[3] + SW - 24, SY + SH + 70, { stroke: AMBER, width: 6, head: 22 });
    body += `${text(SX[2] + 24, SY + SH + 130, 'my score first, board second', { size: 34, weight: 500 })}\n`;
  }
  if (margin) {
    const bar = 600;
    const local = 760;
    body += `<line x1="${LEFT}" y1="${bar}" x2="1040" y2="${bar}" stroke="${INK}" stroke-width="6"/>\n`;
    body += `${text(1072, bar + 14, '50', { size: 44, family: HEAD, weight: 700 })}\n`;
    body += `<line x1="${LEFT}" y1="${local}" x2="1040" y2="${local}" stroke="${AMBER}" stroke-width="6" stroke-dasharray="24 16"/>\n`;
    body += `${text(LEFT, local + 76, 'my line: 35', { size: 44, family: HEAD, weight: 700 })}\n`;
    body += arrow(560, bar + 12, 560, local - 12, { stroke: AMBER, width: 4, head: 18 });
    body += `${text(592, (bar + local) / 2 + 12, 'safety margin', { size: 34, weight: 500 })}\n`;
  }
  return body;
}

// judge-c-env: the agent on the left, five tool arrows into the Docker container, the resources
// inside it, the crossed-out globe outside its wall and the grader below it.
const TOOLS = [
  { name: 'read_file', y: 352 },
  { name: 'write_file', y: 412 },
  { name: 'sql_query', y: 492 },
  { name: 'api_get', y: 572 },
  { name: 'api_post', y: 632 },
];
const RESOURCES = [
  { label: 'Workspace files', y: 342 },
  { label: 'Read-only database', y: 452 },
  { label: 'Paged API', y: 562 },
];
const CX = 600;
const CY = 196;
const CW = 560;
const CH = 500;

function env({ names, resources, globe, grader }) {
  let body = box(LEFT, 322, 200, 340, 'Agent');
  body += `<rect x="${CX}" y="${CY}" width="${CW}" height="${CH}" rx="8" fill="none" stroke="${INK}" stroke-width="4"/>\n`;
  body += `${text(CX + 32, CY + 58, 'Document-control app', { size: 40, family: HEAD, weight: 700 })}\n`;
  body += `${text(CX + 32, CY + 98, 'Docker container', { size: 28, fill: MUTED })}\n`;
  RESOURCES.slice(0, resources).forEach(r => {
    body += box(700, r.y, 420, 80, r.label, { size: 32, family: BODY, weight: 500 });
  });
  for (const t of TOOLS) {
    body += arrow(LEFT + 200 + 8, t.y, 692, t.y, { attrs: 'data-role="tool-arrow"' });
    if (names) body += `${text(LEFT + 224, t.y - 12, t.name, { size: 26, weight: 500 })}\n`;
  }
  if (globe) {
    const gx = 1264;
    const gy = 300;
    body += `<g data-role="globe-cross"><circle cx="${gx}" cy="${gy}" r="56" fill="none" stroke="${INK}" stroke-width="4"/>`
      + `<ellipse cx="${gx}" cy="${gy}" rx="24" ry="56" fill="none" stroke="${INK}" stroke-width="3"/>`
      + `<line x1="${gx - 56}" y1="${gy}" x2="${gx + 56}" y2="${gy}" stroke="${INK}" stroke-width="3"/>`
      + `<line x1="${gx - 70}" y1="${gy - 70}" x2="${gx + 70}" y2="${gy + 70}" stroke="${AMBER}" stroke-width="10"/>`
      + `<line x1="${gx + 70}" y1="${gy - 70}" x2="${gx - 70}" y2="${gy + 70}" stroke="${AMBER}" stroke-width="10"/></g>\n`;
    body += `${text(gx, gy + 112, 'Network locked', { size: 24, weight: 500, anchor: 'middle' })}\n`;
  }
  if (grader) {
    body += arrow(CX + CW / 2, CY + CH + 4, CX + CW / 2, 744);
    body += `<rect x="${CX}" y="748" width="${CW}" height="104" rx="8" fill="${AMBER}" stroke="${INK}" stroke-width="3"/>\n`;
    body += `${text(CX + 32, 792, 'Deterministic grader', { size: 34, family: HEAD, weight: 700 })}\n`;
    body += `${text(CX + 32, 834, 'pass = exactly 1.0', { size: 32, weight: 500 })}\n`;
  }
  return body;
}

export function build() {
  const frames = new Map([
    ['predictor-method-1.svg', ['Task to Local runs', predictor({ steps: 2 })]],
    ['predictor-method-2.svg', ['stand-ins built from real outcomes', predictor({ steps: 2, note: true })]],
    ['predictor-method-3.svg', ['My score', predictor({ steps: 3, note: true })]],
    ['predictor-method-4.svg', ['Board score beside My score, all four steps', predictor({ steps: 4, note: true })]],
    ['predictor-method.svg', ['full method with the order arrow', predictor({ steps: 4, note: true, order: true })]],
    ['predictor-method-margin.svg', ['clear-at-35 line marked below 50', predictor({ steps: 4, margin: true })]],
    ['judge-c-env-1.svg', ['container with five tool arrows', env({})]],
    ['judge-c-env-2.svg', ['the five tool names', env({ names: true })]],
    ['judge-c-env-3.svg', ['files labeled', env({ names: true, resources: 1 })]],
    ['judge-c-env-4.svg', ['database labeled', env({ names: true, resources: 2 })]],
    ['judge-c-env-5.svg', ['API labeled', env({ names: true, resources: 3 })]],
    ['judge-c-env-6.svg', ['crossed-out globe outside the container wall', env({ names: true, resources: 3, globe: true })]],
    ['judge-c-env.svg', ['full diagram with the grader', env({ names: true, resources: 3, globe: true, grader: true })]],
  ]);
  for (const n of fs.readdirSync(HERE)) if (n.endsWith('.svg') && !frames.has(n)) fs.rmSync(path.join(HERE, n));
  for (const [name, [desc, body]] of frames) {
    fs.writeFileSync(path.join(HERE, name), svgDoc(`Judge-C video diagram ${name.replace('.svg', '')}: ${desc}.`, body));
  }
  return [...frames.keys()];
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.stdout.write(`build-diagrams: ${build().length} SVG files\n`);
}
