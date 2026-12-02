#!/usr/bin/env node
// Gate check for the Judge-C video scripts: VIDEO-DESIGN.md "Gates before recording" 2 and 3.
//
// Usage: node video/gate-check.mjs [script-dir] [--repo <repo-root>]
//
// The script dir defaults to video/script and the repo root to this file's parent folder. The check
// reads scene-01.md to scene-12.md, prints one line per beat and a total per video, then each
// violation as `file:line rule text`, then GATE-CHECK PASS or GATE-CHECK FAIL. Exit 0 on PASS, 1 on
// FAIL. It uses no network and spawns no processes.
//
// Gate 2, pace: spoken words per SAY row, counted the way VIDEO-DESIGN.md "Timing budget" reads them.
//   A token loses its outer punctuation. A token in READ_ALOUD counts its listed words, a DOI reads
//   digit by digit after its "ten point" prefix, and other tokens split at - _ and /. Each part then
//   expands: integers in words with a compound such as ninety-nine as one word, decimals as the whole
//   number, "point" and one word per digit, percents with "percent", versions as "vee" plus their
//   numbers with "point" between, and letter+digit tokens as letter names, "oh" per leading zero and
//   the number. Any other part is one word.
//   beat-window   a beat outside its window: hook 42-68, show 60-100, proof 60-100, close 42-68.
//   video-words   a video over 290 spoken words, which is 2:00 at 145 wpm.
//   missing-scene a scene file from 01 to 12 that doesn't exist.
// Gate 3, layout alignment:
//   show-type     SHOW doesn't start with webcam full frame, webcam PiP, content area empty, doc:,
//                 term:<name>.tape, card:<id>, diagram:<id> or end card. A trailing "(point: ...)" cue is ignored.
//   full-frame    webcam full frame on any row but the first row of beats 01, 05 and 09.
//   asset-missing a card, diagram or tape that is neither under video/cards, video/diagrams or
//                 video/tapes nor on the design build list; a doc file missing from the repo (the
//                 anchor is optional); an end card that matches no build-list end card for its video,
//                 or whose card is neither under video/cards nor on the build list.
//   source-missing a SAY row with a digit and an empty SOURCE.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { tableRows } from './script-lint.mjs';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const WPM = 145;
const VIDEO_LIMIT = 290;
const BEATS = [
  { name: 'hook', lo: 42, hi: 68 },
  { name: 'show', lo: 60, hi: 100 },
  { name: 'proof', lo: 60, hi: 100 },
  { name: 'close', lo: 42, hi: 68 },
];
const FULL_FRAME_SCENES = new Set([1, 5, 9]);

// Read-aloud tokens from the design's timing budget, plus CLI and CC, which the scripts also spell out.
const READ_ALOUD = {
  'vf-run': ['vee', 'eff', 'run'], vf: ['vee', 'eff'], uv: ['you', 'vee'], WSL: ['double-you', 'ess', 'ell'],
  DOI: ['dee', 'oh', 'eye'], MBA: ['em', 'bee', 'ay'], AI: ['ay', 'eye'], CLI: ['see', 'ell', 'eye'],
  CC: ['see', 'see'],
};
const LETTERS = {
  a: 'ay', b: 'bee', c: 'see', d: 'dee', e: 'ee', f: 'eff', g: 'gee', h: 'aitch', i: 'eye', j: 'jay', k: 'kay',
  l: 'ell', m: 'em', n: 'en', o: 'oh', p: 'pee', q: 'cue', r: 'ar', s: 'ess', t: 'tee', u: 'you', v: 'vee',
  w: 'double-you', x: 'ex', y: 'why', z: 'zee',
};
const ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven',
  'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
const SCALES = ['', 'thousand', 'million', 'billion', 'trillion'];

const DOI = /^(10)\.(\d+)\/(.+)$/;
const VERSION = /^v(\d+(?:\.\d+)+)$/i;
const PERCENT = /^(\d[\d,]*(?:\.\d+)?)%$/;
const DECIMAL = /^(\d[\d,]*)\.(\d+)$/;
const INTEGER = /^\d{1,3}(?:,\d{3})+$|^\d+$/;
const LETTER_DIGIT = /^([A-Za-z]{1,2})(\d+)$/;

// An integer under 1000 in words, with a compound such as ninety-nine kept as one word.
function underThousand(n) {
  const out = [];
  if (n >= 100) {
    out.push(ONES[Math.floor(n / 100)], 'hundred');
    n %= 100;
  }
  if (n >= 20) out.push(TENS[Math.floor(n / 10)] + (n % 10 ? `-${ONES[n % 10]}` : ''));
  else if (n > 0) out.push(ONES[n]);
  return out;
}

function integerWords(digits) {
  let n = BigInt(digits.replace(/,/g, ''));
  if (n === 0n) return ['zero'];
  const groups = [];
  while (n > 0n) {
    groups.push(Number(n % 1000n));
    n /= 1000n;
  }
  if (groups.length > SCALES.length) return digits.replace(/,/g, '').split('').map(d => ONES[d]);
  const out = [];
  for (let i = groups.length - 1; i >= 0; i--) {
    if (!groups[i]) continue;
    out.push(...underThousand(groups[i]));
    if (SCALES[i]) out.push(SCALES[i]);
  }
  return out;
}

// Digits read one by one, with zero read as "oh" the way "1.0" reads "one point oh".
const digitWords = digits => digits.split('').map(d => (d === '0' ? 'oh' : ONES[d]));
// A version part: "0" reads "oh", anything else as an integer.
const versionPart = part => (/^0+$/.test(part) ? ['oh'] : integerWords(part));

// The spoken words of one part, already split at - _ and /.
function partWords(part) {
  if (!part) return [];
  if (READ_ALOUD[part]) return READ_ALOUD[part];
  let m = part.match(VERSION);
  if (m) return ['vee', ...m[1].split('.').flatMap((p, i) => (i ? ['point', ...versionPart(p)] : versionPart(p)))];
  m = part.match(PERCENT);
  if (m) return [...partWords(m[1]), 'percent'];
  m = part.match(DECIMAL);
  if (m) return [...integerWords(m[1]), 'point', ...digitWords(m[2])];
  if (INTEGER.test(part)) return integerWords(part);
  m = part.match(LETTER_DIGIT);
  if (m) {
    const lead = m[2].match(/^0*/)[0];
    const rest = m[2].slice(lead.length);
    return [...m[1].toLowerCase().split('').map(c => LETTERS[c]), ...lead.split('').map(() => 'oh'),
      ...(rest ? integerWords(rest) : [])];
  }
  return [part];
}

// The spoken words of one whitespace token, as VIDEO-DESIGN.md "Timing budget" counts them.
export function spokenWords(token) {
  const t = String(token).replace(/^[^\w%]+/, '').replace(/[^\w%]+$/, '');
  if (!t) return [];
  if (READ_ALOUD[t]) return READ_ALOUD[t];
  const doi = t.match(DOI);
  if (doi) {
    const tail = doi[3].split('.').flatMap((p, i) => {
      const words = /^\d+$/.test(p) ? digitWords(p).map(w => (w === 'oh' ? 'zero' : w)) : [p];
      return i ? ['point', ...words] : words;
    });
    return ['ten', 'point', ...digitWords(doi[2]), 'slash', ...tail];
  }
  if (VERSION.test(t) || PERCENT.test(t) || DECIMAL.test(t) || INTEGER.test(t)) return partWords(t);
  return t.split(/[-_/]+/).flatMap(partWords);
}

export const countSpoken = text => String(text).split(/\s+/).reduce((n, tok) => n + spokenWords(tok).length, 0);

const POINT_CUE = /\s*\(point:[^)]*\)\s*$/i;
const SHOW_TYPES = [
  { type: 'webcam-full', rx: /^webcam full frame$/i },
  { type: 'webcam-pip', rx: /^webcam PiP, content area empty$/i },
  { type: 'doc', rx: /^doc:\s*([^\s#,]+)(?:#[^\s,]*)?(?:[\s,].*)?$/i },
  { type: 'term', rx: /^term:\s*([\w./-]+\.tape)(?:[\s,].*)?$/i },
  { type: 'card', rx: /^card:\s*([a-z0-9][\w-]*)(?:[\s,].*)?$/i },
  { type: 'diagram', rx: /^diagram:\s*([a-z0-9][\w-]*)(?:[\s,].*)?$/i },
  { type: 'end', rx: /^end card(?::\s*(.*))?$/i },
];
// The design's build-list end cards: the file id each would carry, the phrase that names it on the
// build list, and how a SHOW cell in its video refers to it.
const END_CARDS = [
  { id: 'end-v1-next', video: 1, phrase: 'V1 next-videos card', rx: /\bV2\b.*\bV3\b/ },
  { id: 'end-v3-doi', video: 3, phrase: 'V3 DOI card', rx: /\bDOI\b/ },
  { id: 'end-v3-links', video: 3, phrase: 'V3 links card', rx: /\blinks?\b/i },
  { id: 'end-v3-license', video: 3, phrase: 'V3 license line', rx: /\blicense\b/i },
  { id: 'end-v3-back-to-v1', video: 3, phrase: 'V3 back-to-V1 card', rx: /\bV1\b/ },
];

function showType(show) {
  const bare = show.replace(POINT_CUE, '').trim();
  for (const { type, rx } of SHOW_TYPES) {
    const m = bare.match(rx);
    if (m) return { type, asset: m[1] ?? '' };
  }
  return null;
}

// The design build list as { cards, diagrams, tapes, endCards }: id sets plus the raw end-cards line.
function buildList(repo) {
  const file = path.join(repo, 'video', 'VIDEO-DESIGN.md');
  const text = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '';
  const section = (text.split(/^## Build list\b/m)[1] || '').split(/^## /m)[0];
  const line = label => (section.match(new RegExp(`^- ${label}:\\s*(.*)$`, 'mi')) || [])[1] || '';
  const ids = label => new Set(line(label).replace(/\.\s*$/, '').split(',').map(s => s.trim()).filter(Boolean));
  return { cards: ids('Cards'), diagrams: ids('Diagrams'), tapes: ids('Tapes'), endCards: line('End cards') };
}

const inDir = (dir, id) => fs.existsSync(dir) && fs.readdirSync(dir).some(n => n.startsWith(`${id}.`));

// The asset-missing text for one SHOW cell, or null when its asset exists or is on the build list.
function assetProblem({ type, asset }, video, repo, list) {
  const cards = path.join(repo, 'video', 'cards');
  if (type === 'doc') return fs.existsSync(path.join(repo, asset)) ? null : `doc ${asset} not in the repo`;
  if (type === 'card' && !inDir(cards, asset) && !list.cards.has(asset)) {
    return `card ${asset} not under video/cards or on the build list`;
  }
  if (type === 'diagram' && !inDir(path.join(repo, 'video', 'diagrams'), asset) && !list.diagrams.has(asset)) {
    return `diagram ${asset} not under video/diagrams or on the build list`;
  }
  if (type === 'term' && !fs.existsSync(path.join(repo, 'video', 'tapes', asset)) && !list.tapes.has(asset)) {
    return `term ${asset} not under video/tapes or on the build list`;
  }
  if (type === 'end') {
    const hits = END_CARDS.filter(e => e.video === video && e.rx.test(asset));
    if (hits.length !== 1) return `end card matches no build-list end card for V${video}: ${asset || '(no text)'}`;
    const [e] = hits;
    if (!inDir(cards, e.id) && !list.endCards.includes(e.phrase)) {
      return `end card ${e.id} not under video/cards or on the build list`;
    }
  }
  return null;
}

// Run gates 2 and 3 over scene-01.md to scene-12.md in scriptDir. Returns { code, lines }.
export function checkScripts({ scriptDir = path.join(REPO, 'video', 'script'), repo = REPO } = {}) {
  const shown = f => path.relative(process.cwd(), f).split(path.sep).join('/');
  const list = buildList(repo);
  const report = [];
  const violations = [];
  const totals = [0, 0, 0];
  const firstRow = [];
  for (let scene = 1; scene <= 12; scene++) {
    const id = String(scene).padStart(2, '0');
    const file = path.join(scriptDir, `scene-${id}.md`);
    const video = Math.ceil(scene / 4);
    const beat = BEATS[(scene - 1) % 4];
    let rows = [];
    if (fs.existsSync(file)) rows = tableRows(fs.readFileSync(file, 'utf8'));
    else violations.push(`${shown(file)}:0 missing-scene scene-${id}.md not found`);
    const at = `${shown(file)}:${rows[0]?.line ?? 0}`;
    if ((scene - 1) % 4 === 0) firstRow[video - 1] = at;
    let words = 0;
    rows.forEach((r, i) => {
      words += countSpoken(r.say);
      const where = `${shown(file)}:${r.line}`;
      const shape = showType(r.show);
      if (!shape) violations.push(`${where} show-type ${r.show || '(empty SHOW cell)'}`);
      else if (shape.type === 'webcam-full' && !(i === 0 && FULL_FRAME_SCENES.has(scene))) {
        violations.push(`${where} full-frame webcam full frame only on the first row of beats 01, 05 and 09`);
      } else {
        const problem = assetProblem(shape, video, repo, list);
        if (problem) violations.push(`${where} asset-missing ${problem}`);
      }
      if (/\d/.test(r.say) && !r.source.trim()) violations.push(`${where} source-missing a digit in SAY needs a SOURCE`);
    });
    totals[video - 1] += words;
    const ok = words >= beat.lo && words <= beat.hi;
    report.push(`scene-${id} V${video} ${beat.name} ${words} spoken words, window ${beat.lo}-${beat.hi}, ${ok ? 'OK' : 'FAIL'}`);
    if (!ok) violations.push(`${at} beat-window ${beat.name} ${words} spoken words, window ${beat.lo}-${beat.hi}`);
  }
  totals.forEach((words, i) => {
    const ok = words <= VIDEO_LIMIT;
    const seconds = ((words / WPM) * 60).toFixed(1);
    report.push(`V${i + 1} total ${words} spoken words, ${seconds} s at ${WPM} wpm, limit ${VIDEO_LIMIT}, ${ok ? 'OK' : 'FAIL'}`);
    if (!ok) violations.push(`${firstRow[i]} video-words V${i + 1} ${words} spoken words, limit ${VIDEO_LIMIT}`);
  });
  const pass = violations.length === 0;
  return { code: pass ? 0 : 1, lines: [...report, ...violations, pass ? 'GATE-CHECK PASS' : 'GATE-CHECK FAIL'] };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const r = args.indexOf('--repo');
  const repo = r >= 0 ? path.resolve(args.splice(r, 2)[1]) : REPO;
  const scriptDir = args[0] ? path.resolve(args[0]) : path.join(repo, 'video', 'script');
  const out = checkScripts({ scriptDir, repo });
  process.stdout.write(`${out.lines.join('\n')}\n`);
  process.exit(out.code);
}
