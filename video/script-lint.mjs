#!/usr/bin/env node
// Script lint for the Judge-C video scripts. It checks the CLAUDE.md rule 7 copy rules mechanically.
//
// Usage: node video/script-lint.mjs <dir|file...>
//
// The lint scans .md files only, walking folders recursively. Each hit prints as `file:line rule text`.
// Exit 0 when clean, 1 on any hit, 2 when a path is missing or no .md file is found. Warnings print
// as `file warning rule text` and never change the exit code. The walk skips *.v18nov.md and
// *.v-old.md backups.
//
// Rules:
//   em-dash         U+2014 on any line, code included.
//   banned-word     rule 7 banned words with their inflections, outside fenced code. `harness` fails
//                   only as a verb: harnessed, harnesses, harnessing, or bare harness after a subject
//                   or helper word (to, I, we, you, they, can, will, 'll).
//   banned-phrase   the 3 rule 7 phrases, with straight or curly apostrophes, outside fenced code.
//   bold-label      a list item or line that starts with **X:**, **X**: or __X__:, outside fenced code.
//   sentence-short  a prose sentence under 8 words.
//   sentence-long   a prose sentence over 20 words.
//   result-number   %, a decimal, pass@ plus a digit, N of N or N/N, outside fenced code, HTML
//                   comments, headings and the author block.
// Sentence counts skip fenced code, HTML comments and headings. A paragraph joins its lines, then
// breaks at . ! or ? followed by whitespace or the end, and the lint counts words on whitespace.
//
// Table format (VIDEO-DESIGN.md "Script format"): rows under a `| SAY | SHOW | SOURCE |` header.
//   The SAY cell is one sentence for sentence-short, sentence-long, banned-word, banned-phrase and
//   em-dash. The first SAY row of 4 to 6 words in a file is the beat's short row and passes; any
//   other SAY row under 8 words fails sentence-short. SHOW and SOURCE get em-dash and banned-word only.
//   result-number   any digit in SAY, unless SOURCE names a path or key. After removing format
//                   characters, backticks, dashes and trailing punctuation, SOURCE must not match
//                   SOURCE_PLACEHOLDER (n/a, none, see ... or a marker word), and one space-free token must hold / or
//                   # or look like name.ext or a.b. A period in prose is not enough.
//   table-cells     a data row without exactly 3 cells. An escaped \| stays inside its cell.
//   show-type       SHOW must match one shape, after an optional trailing "(point: ...)" cue:
//                   webcam, webcam full frame, webcam PiP, content area empty, doc:<file>#<anchor>, term:<name>.tape, card:<id>,
//                   diagram:<id>, or end. Text may follow the payload after a space or comma.
//   asset-missing   a warning when a SHOW asset doesn't exist yet: doc files from the repo root,
//                   tapes in video/tapes/, cards in video/cards/<id>.*, diagrams in video/diagrams/<id>.*.
// Per-video gates (01-04 = V1, 05-08 = V2, 09-12 = V3, as VIDEO-DESIGN.md maps them):
//   video-design    a hit for a SAY table in any file other than scene-01.md to scene-12.md
//                   sitting directly in a scanned folder (or named on the command line).
//   video-words     a hit when a video's SAY text runs over 300 words.
//   beat-words      a warning when a beat misses its design window (hook 55, show 80, proof 80,
//                   close 55 words) by more than 25%.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const MIN_WORDS = 8;
const MAX_WORDS = 20;
// One SAY row per beat file may run 4 to 6 words, the short row VIDEO-DESIGN.md allows for voice.
const SHORT_ROW = { min: 4, max: 6 };

const BANNED_WORDS = [
  /\bdelv\w*/i, /\bnavigat\w*/i, /\bfoster\w*/i, /\bleverag\w*/i, /\bunderscor\w*/i, /\bbolster\w*/i,
  /\bunlock\w*/i, /\bseamless\w*/i, /\bcomprehensive\b/i, /\bdiv(?:e|es|ed|ing)\s+into\b/i, /\bpivotal\b/i,
  /\bgame-changer\w*/i, /\bcutting-edge\b/i, /\bsolution-oriented\b/i,
  /\bharness(?:ed|es|ing)\b/i, /\b(?:to|i|we|you|they|can|will)\s+harness\b/i, /['’]ll\s+harness\b/i,
];
const APOS = "['’]";
const BANNED_PHRASES = [
  new RegExp(`\\bit${APOS}s not just\\b`, 'i'),
  /\bmore than just an?\b/i,
  /\blooking to take your\b.*\bnext level\b/i,
];
const BOLD_LABEL = /^\s*(?:[-*+]\s+|\d+[.)]\s+)?(?:\*\*[^*\n]+:\*\*|\*\*[^*\n]+\*\*:|__[^_\n]+__:)/;
const RESULT_NUMBER = [/%/, /\b\d+\.\d+/, /pass@\d/i, /\b\d+\s+of\s+\d+\b/i, /\b\d+\s*\/\s*\d+\b/];
const FENCE = /^\s*(```|~~~)/;
const HEADING = /^(#{1,6})\s/;
const AUTHOR_HEADING = /^(#{1,6})\s+Author\b/i;
const SHOW_SHAPES = [
  { type: 'webcam', rx: /^webcam(?: full frame| PiP, content area empty)?$/i },
  { type: 'doc', rx: /^doc:\s*([^\s#,]+)#[^\s,]+(?:[\s,].*)?$/i },
  { type: 'term', rx: /^term:\s*([\w./-]+\.tape)(?:[\s,].*)?$/i },
  { type: 'card', rx: /^card:\s*([a-z0-9][\w-]*)(?:[\s,].*)?$/i },
  { type: 'diagram', rx: /^diagram:\s*([a-z0-9][\w-]*)(?:[\s,].*)?$/i },
  { type: 'end', rx: /^end(?:\s.*)?$/i },
];
const POINT_CUE = /\s*\(point:[^)]*\)\s*$/i;
const SOURCE_PLACEHOLDER = /^(?:n\/?a|tbd|todo|none|see\b.*)$/i;
const NOT_A_KEY = /^(?:n\/a|and\/or|e\.g|i\.e|etc|vs)$/i;
const BACKUP = /\.v(?:18nov|-old)\.md$/i;
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SCENE_FILE = /^scene-(\d{2})\.md$/i;
const VIDEO_LIMIT = 300;
const BEATS = [
  { name: 'hook', words: 55 },
  { name: 'show', words: 80 },
  { name: 'proof', words: 80 },
  { name: 'close', words: 55 },
];
const BEAT_TOLERANCE = 0.25;

const wordCount = s => s.split(/\s+/).filter(Boolean).length;

// Split one pipe-table line into trimmed cells. A pipe inside backticks or after a backslash stays.
function cells(line) {
  const t = line.trim().replace(/^\|/, '').replace(/(?<!\\)\|$/, '');
  const out = [];
  let cur = '';
  let tick = false;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (c === '`') tick = !tick;
    if (c === '|' && !tick && t[i - 1] !== '\\') {
      out.push(cur.trim());
      cur = '';
    } else cur += c;
  }
  out.push(cur.trim());
  return out;
}

// Mark beat-table rows: `meta` on the header and separator, `cell` holding SAY, SHOW and SOURCE on data rows.
function markTables(rows) {
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (r.code || !r.prose.trim().startsWith('|')) continue;
    if (cells(r.prose).map(c => c.toLowerCase()).join('|') !== 'say|show|source') continue;
    const sep = rows[i + 1];
    if (!sep || sep.code || !/^\s*\|?\s*:?-{3,}/.test(sep.prose)) continue;
    r.meta = true;
    sep.meta = true;
    let j = i + 2;
    for (; j < rows.length && !rows[j].code && rows[j].prose.trim().startsWith('|'); j++) {
      const list = cells(rows[j].prose);
      const [say = '', show = '', source = ''] = list;
      rows[j].cell = { say, show, source, count: list.length };
    }
    i = j - 1;
  }
  return rows;
}

// Classify each line: code, comment text removed, heading, and whether it sits in the author block.
function classify(lines) {
  const out = [];
  let fence = null;
  let inComment = false;
  let authorLevel = 0;
  let inMarker = false;
  for (const raw of lines) {
    const row = { raw, code: false, heading: false, author: false, prose: '' };
    if (fence) {
      row.code = true;
      if (raw.trim().startsWith(fence)) fence = null;
      out.push(row);
      continue;
    }
    const f = raw.match(FENCE);
    if (f) {
      fence = f[1];
      row.code = true;
      out.push(row);
      continue;
    }
    // Remove HTML comments, which can span lines, and note the author markers inside them.
    let text = '';
    let rest = raw;
    while (rest.length) {
      if (inComment) {
        const end = rest.indexOf('-->');
        const body = end < 0 ? rest : rest.slice(0, end);
        if (/author:start\b/.test(body)) inMarker = true;
        if (/author:end\b/.test(body)) inMarker = false;
        if (end < 0) break;
        rest = rest.slice(end + 3);
        inComment = false;
      } else {
        const start = rest.indexOf('<!--');
        if (start < 0) {
          text += rest;
          break;
        }
        text += rest.slice(0, start);
        rest = rest.slice(start + 4);
        inComment = true;
      }
    }
    const h = raw.match(HEADING);
    if (h) {
      row.heading = true;
      const level = h[1].length;
      if (AUTHOR_HEADING.test(raw)) authorLevel = level;
      else if (authorLevel && level <= authorLevel) authorLevel = 0;
    }
    row.author = Boolean(authorLevel) || inMarker;
    row.prose = text;
    out.push(row);
  }
  return out;
}

function sentenceHits(rows) {
  const hits = [];
  let para = [];
  const flush = () => {
    if (!para.length) return;
    // Join the paragraph, remembering where each line starts so a sentence maps back to its line.
    let joined = '';
    const starts = [];
    for (const p of para) {
      starts.push({ at: joined.length, line: p.line });
      joined += `${p.text.trim()} `;
    }
    const lineAt = i => starts.filter(s => s.at <= i).at(-1).line;
    let buf = '';
    let bufStart = 0;
    // Split at . ! or ? only when whitespace or the end follows, so file names stay whole.
    for (let i = 0; i < joined.length; i++) {
      if (!buf.trim()) bufStart = i;
      buf += joined[i];
      if (/[.!?]/.test(joined[i]) && (i + 1 === joined.length || /\s/.test(joined[i + 1]))) {
        pushSentence(buf, bufStart);
        buf = '';
      }
    }
    if (buf.trim()) pushSentence(buf, bufStart);
    function pushSentence(s, at) {
      const text = s.trim();
      if (!text) return;
      const words = text.split(/\s+/).filter(Boolean).length;
      if (words < MIN_WORDS) hits.push({ line: lineAt(at), rule: 'sentence-short', text: `${words} words: ${text}` });
      else if (words > MAX_WORDS) hits.push({ line: lineAt(at), rule: 'sentence-long', text: `${words} words: ${text}` });
    }
    para = [];
  };
  rows.forEach((r, i) => {
    if (r.code || r.heading || r.meta || r.cell || !r.prose.trim()) {
      flush();
      return;
    }
    para.push({ line: i + 1, text: r.prose });
  });
  flush();
  return hits;
}

// Every hit in one markdown text, as { line, rule, text } sorted by line.
export function lintText(text) {
  const lines = String(text).split(/\r?\n/);
  const rows = markTables(classify(lines));
  const hits = [];
  const state = { shortUsed: false };
  rows.forEach((r, i) => {
    const line = i + 1;
    if (r.raw.includes('—')) hits.push({ line, rule: 'em-dash', text: r.raw.trim() });
    if (r.code) return;
    for (const rx of BANNED_WORDS) {
      const m = r.raw.match(rx);
      if (m) hits.push({ line, rule: 'banned-word', text: m[0] });
    }
    if (r.meta) return;
    if (r.cell) {
      hits.push(...tableRowHits(r.cell, line, state));
      return;
    }
    for (const rx of BANNED_PHRASES) {
      const m = r.raw.match(rx);
      if (m) hits.push({ line, rule: 'banned-phrase', text: m[0] });
    }
    if (BOLD_LABEL.test(r.raw)) hits.push({ line, rule: 'bold-label', text: r.raw.trim() });
    if (!r.author && !r.heading) {
      for (const rx of RESULT_NUMBER) {
        const m = r.prose.match(rx);
        if (m) hits.push({ line, rule: 'result-number', text: m[0] });
      }
    }
  });
  hits.push(...sentenceHits(rows));
  return hits.sort((a, b) => a.line - b.line);
}

// Hits for one beat-table row. lintText already checked em dashes and banned words on the whole line.
function tableRowHits({ say, show, source, count }, line, state = { shortUsed: false }) {
  const hits = [];
  if (count !== 3) hits.push({ line, rule: 'table-cells', text: `${count} cells, expected 3` });
  for (const rx of BANNED_PHRASES) {
    const m = say.match(rx);
    if (m) hits.push({ line, rule: 'banned-phrase', text: m[0] });
  }
  if (/\d/.test(say) && !sourceOk(source)) {
    hits.push({ line, rule: 'result-number', text: `a digit in SAY needs a path or key SOURCE, got "${source}"` });
  }
  const words = wordCount(say);
  const shortRow = words >= SHORT_ROW.min && words <= SHORT_ROW.max && !state.shortUsed;
  if (shortRow) state.shortUsed = true;
  else if (words < MIN_WORDS) hits.push({ line, rule: 'sentence-short', text: `${words} words: ${say}` });
  else if (words > MAX_WORDS) hits.push({ line, rule: 'sentence-long', text: `${words} words: ${say}` });
  if (!showShape(show)) hits.push({ line, rule: 'show-type', text: show || '(empty SHOW cell)' });
  return hits;
}

// A SOURCE counts when, stripped of format characters, backticks and dashes, it names a path or key.
// A bare period in prose isn't enough: one token must hold / or #, or look like name.ext or a.b.
function sourceOk(source) {
  const s = source.replace(/\p{Cf}/gu, '').replace(/[`\-\u2010-\u2015]/g, '').trim().replace(/[.,;:!?]+$/, '');
  if (!s || SOURCE_PLACEHOLDER.test(s)) return false;
  return s.split(/\s+/).some(t => {
    const tok = t.replace(/^[("'[]+/, '').replace(/[)"'\],;:!?.]+$/, '');
    if (NOT_A_KEY.test(tok)) return false;
    return /\w[/#]|[/#]\w/.test(tok) || /^[A-Za-z_][\w-]*(?:\.[\w-]+)+$/.test(tok);
  });
}

// The element type and asset name of a SHOW cell, or null when it matches no shape.
function showShape(show) {
  const bare = show.replace(POINT_CUE, '').trim();
  for (const { type, rx } of SHOW_SHAPES) {
    const m = bare.match(rx);
    if (m) return { type, asset: m[1] };
  }
  return null;
}

// Where a SHOW asset lives as { shown, exists }, or null for webcam and end, which need none.
function assetCheck({ type, asset }) {
  const inDir = (dir, id) => fs.existsSync(dir) && fs.readdirSync(dir).some(n => n.startsWith(`${id}.`));
  if (type === 'doc') return { shown: asset, exists: fs.existsSync(path.join(REPO, asset)) };
  if (type === 'term') return { shown: `video/tapes/${asset}`, exists: fs.existsSync(path.join(REPO, 'video', 'tapes', asset)) };
  if (type === 'card') return { shown: `video/cards/${asset}.*`, exists: inDir(path.join(REPO, 'video', 'cards'), asset) };
  if (type === 'diagram') return { shown: `video/diagrams/${asset}.*`, exists: inDir(path.join(REPO, 'video', 'diagrams'), asset) };
  return null;
}

// The SAY, SHOW and SOURCE cells of every beat-table row in one markdown text, in file order.
export function tableRows(text) {
  const out = [];
  markTables(classify(String(text).split(/\r?\n/))).forEach((r, i) => {
    if (r.cell) out.push({ line: i + 1, ...r.cell });
  });
  return out;
}

function walk(dir, out) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (/\.md$/i.test(e.name) && !BACKUP.test(e.name)) out.push(p);
  }
}

// Per-video gates: a hit for a SAY table outside scenes 01-12 and for each video over the limit,
// warnings for beats outside their windows and for SHOW assets that don't exist yet. A scene-NN.md
// below a scanned folder's top level is not a scene, so its SAY table counts as outside the design.
function videoGates(files, texts, top) {
  const errors = [];
  const warnings = [];
  const totals = new Map();
  files.forEach((f, k) => {
    const shown = f.split(path.sep).join('/');
    const rows = tableRows(texts[k]);
    for (const r of rows) {
      const shape = showShape(r.show);
      const asset = shape && assetCheck(shape);
      if (asset && !asset.exists) warnings.push(`${shown}:${r.line} warning asset-missing ${shape.type} ${asset.shown}`);
    }
    const m = top.has(f) && path.basename(f).match(SCENE_FILE);
    const scene = m ? Number(m[1]) : 0;
    if (scene < 1 || scene > 12) {
      if (rows.length) errors.push(`${shown}:${rows[0].line} video-design SAY table outside the video design (scenes 01-12)`);
      return;
    }
    const video = Math.ceil(scene / 4);
    const words = rows.reduce((n, r) => n + wordCount(r.say), 0);
    totals.set(video, (totals.get(video) || 0) + words);
    const beat = BEATS[(scene - 1) % 4];
    const lo = Math.ceil(beat.words * (1 - BEAT_TOLERANCE));
    const hi = Math.floor(beat.words * (1 + BEAT_TOLERANCE));
    if (words < lo || words > hi) {
      warnings.push(`${shown} warning beat-words ${words} words, ${beat.name} window ${lo}-${hi} (about ${beat.words})`);
    }
  });
  for (const [video, words] of [...totals].sort((a, b) => a[0] - b[0])) {
    if (words <= VIDEO_LIMIT) continue;
    const first = String(video * 4 - 3).padStart(2, '0');
    const last = String(video * 4).padStart(2, '0');
    errors.push(`V${video} video-words ${words} words of SAY text in scenes ${first}-${last}, limit ${VIDEO_LIMIT}`);
  }
  return { errors, warnings };
}

// Lint every .md file under the given paths. Returns { code, lines }.
export function lintPaths(paths) {
  if (!paths.length) return { code: 2, lines: ['usage: node video/script-lint.mjs <dir|file...>'] };
  const files = [];
  // Only a file directly under a scanned folder, or named on the command line, can be a scene.
  const top = new Set();
  for (const p of paths) {
    if (!fs.existsSync(p)) return { code: 2, lines: [`script-lint: missing path ${p}`] };
    if (fs.statSync(p).isDirectory()) {
      const found = [];
      walk(p, found);
      for (const f of found) if (path.dirname(path.resolve(f)) === path.resolve(p)) top.add(f);
      files.push(...found);
    } else if (/\.md$/i.test(p)) {
      files.push(p);
      top.add(p);
    }
  }
  if (!files.length) return { code: 2, lines: ['script-lint: no .md files found'] };
  const lines = [];
  let count = 0;
  files.sort();
  const texts = files.map(f => fs.readFileSync(f, 'utf8'));
  files.forEach((f, k) => {
    const shown = f.split(path.sep).join('/');
    for (const h of lintText(texts[k])) {
      count += 1;
      lines.push(`${shown}:${h.line} ${h.rule} ${h.text}`);
    }
  });
  const gates = videoGates(files, texts, top);
  count += gates.errors.length;
  lines.push(...gates.errors, ...gates.warnings);
  lines.push(`script-lint: ${files.length} files, ${count} hits, ${gates.warnings.length} warnings`);
  return { code: count ? 1 : 0, lines };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const out = lintPaths(process.argv.slice(2));
  process.stdout.write(`${out.lines.join('\n')}\n`);
  process.exit(out.code);
}
