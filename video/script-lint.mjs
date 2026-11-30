#!/usr/bin/env node
// Script lint for the Judge-C video scripts. It checks the CLAUDE.md rule 7 copy rules mechanically.
//
// Usage: node video/script-lint.mjs <dir|file...>
//
// The lint scans .md files only, walking folders recursively. Each hit prints as `file:line rule text`.
// Exit 0 when clean, 1 on any hit, 2 when a path is missing or no .md file is found.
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
//                   comments and the author block.
// Sentence counts skip fenced code, HTML comments and headings. A paragraph joins its lines, then
// breaks at . ! or ? followed by whitespace or the end, and the lint counts words on whitespace.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const MIN_WORDS = 8;
const MAX_WORDS = 20;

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
    if (r.code || r.heading || !r.prose.trim()) {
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
  const rows = classify(lines);
  const hits = [];
  rows.forEach((r, i) => {
    const line = i + 1;
    if (r.raw.includes('—')) hits.push({ line, rule: 'em-dash', text: r.raw.trim() });
    if (r.code) return;
    for (const rx of BANNED_WORDS) {
      const m = r.raw.match(rx);
      if (m) hits.push({ line, rule: 'banned-word', text: m[0] });
    }
    for (const rx of BANNED_PHRASES) {
      const m = r.raw.match(rx);
      if (m) hits.push({ line, rule: 'banned-phrase', text: m[0] });
    }
    if (BOLD_LABEL.test(r.raw)) hits.push({ line, rule: 'bold-label', text: r.raw.trim() });
    if (!r.author) {
      for (const rx of RESULT_NUMBER) {
        const m = r.prose.match(rx);
        if (m) hits.push({ line, rule: 'result-number', text: m[0] });
      }
    }
  });
  hits.push(...sentenceHits(rows));
  return hits.sort((a, b) => a.line - b.line);
}

function walk(dir, out) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (/\.md$/i.test(e.name)) out.push(p);
  }
}

// Lint every .md file under the given paths. Returns { code, lines }.
export function lintPaths(paths) {
  if (!paths.length) return { code: 2, lines: ['usage: node video/script-lint.mjs <dir|file...>'] };
  const files = [];
  for (const p of paths) {
    if (!fs.existsSync(p)) return { code: 2, lines: [`script-lint: missing path ${p}`] };
    if (fs.statSync(p).isDirectory()) walk(p, files);
    else if (/\.md$/i.test(p)) files.push(p);
  }
  if (!files.length) return { code: 2, lines: ['script-lint: no .md files found'] };
  const lines = [];
  let count = 0;
  for (const f of files.sort()) {
    const shown = f.split(path.sep).join('/');
    for (const h of lintText(fs.readFileSync(f, 'utf8'))) {
      count += 1;
      lines.push(`${shown}:${h.line} ${h.rule} ${h.text}`);
    }
  }
  lines.push(`script-lint: ${files.length} files, ${count} hits`);
  return { code: count ? 1 : 0, lines };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const out = lintPaths(process.argv.slice(2));
  process.stdout.write(`${out.lines.join('\n')}\n`);
  process.exit(out.code);
}
