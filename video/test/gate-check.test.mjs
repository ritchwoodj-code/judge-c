import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { spokenWords, countSpoken, checkScripts } from '../gate-check.mjs';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const GATE = path.join(REPO, 'video', 'gate-check.mjs');

const dirs = [];
process.on('exit', () => {
  for (const d of dirs) fs.rmSync(d, { recursive: true, force: true });
});

// Every example VIDEO-DESIGN.md "Timing budget" gives, with its spoken word count.
test('spoken counts match every example in the design doc', () => {
  const examples = {
    '11.9': 3, '199': 3, 'T08': 3, 'v1.0.0': 6, 'vf-run': 3, 'uv': 2, 'WSL': 3, 'DOI': 3,
    'MBA': 3, 'AI': 2, 'to_party': 2, 'cites_json': 2, 'v2': 2, 'read-only': 2,
  };
  for (const [token, n] of Object.entries(examples)) {
    assert.equal(countSpoken(token), n, `${token}: ${spokenWords(token).join(' ')}`);
  }
  assert.equal(spokenWords('11.9').join(' '), 'eleven point nine');
  assert.equal(spokenWords('199').join(' '), 'one hundred ninety-nine');
  assert.equal(spokenWords('T08').join(' '), 'tee oh eight');
  assert.equal(spokenWords('v1.0.0').join(' '), 'vee one point oh point oh');
});

test('integers, decimals, percents, versions, letter+digit tokens and DOIs expand as read aloud', () => {
  const cases = {
    '0': 'zero', '7': 'seven', '20': 'twenty', '34': 'thirty-four', '200': 'two hundred',
    '750': 'seven hundred fifty', '1,000': 'one thousand', '2026': 'two thousand twenty-six',
    '1000000': 'one million', '1.0': 'one point oh', '0.5': 'zero point five',
    '34.5': 'thirty-four point five', '3.12': 'three point one two', '50%': 'fifty percent',
    '12.5%': 'twelve point five percent', 'v2.10': 'vee two point ten', 'T10': 'tee ten',
    '10.5281/zenodo.24735717':
      'ten point five two eight one slash zenodo point two four seven three five seven one seven',
  };
  for (const [token, words] of Object.entries(cases)) assert.equal(spokenWords(token).join(' '), words, token);
});

test('a sentence counts each token after stripping punctuation and splitting hyphens, underscores and slashes', () => {
  assert.equal(countSpoken('Opus passed 199, Sonnet passed 191, and Haiku passed 179.'), 16);
  assert.equal(countSpoken("All 9 Sonnet failures named the field 'to' when the app wanted 'to_party'."), 14);
  assert.equal(countSpoken('So I treat that 7-point gap as a safety margin.'), 11);
  assert.equal(countSpoken('Judge-C is a pass/fail check, at exactly 1.0.'), 12);
  assert.equal(countSpoken('Build it inside WSL Ubuntu with Python 3.12 and a user-level uv.'), 19);
  assert.equal(countSpoken('   '), 0);
});

// A temp repo with the design build list, the asset folders and 12 scene files.
const DESIGN = '# Design\n\n## Build list (assets the scripts reference that don\'t exist yet)\n'
  + '- Cards: listed-card, other-card.\n- Diagrams: listed-diagram.\n- Tapes: listed.tape.\n'
  + '- End cards: the V1 next-videos card, the V3 DOI card, the V3 links card (repo link, REPORT.md link, '
  + 'case study link), the V3 license line and the V3 back-to-V1 card.\n\n## Gates before recording\n1. x\n';
const TABLE_HEAD = '| SAY | SHOW | SOURCE |\n|---|---|---|\n';
const row = (say, show, source = '') => `| ${say} | ${show} | ${source} |\n`;
const sayOf = n => ['I', 'built', ...Array(n - 2).fill('word')].join(' ') + '.';
const PIP = 'webcam PiP, content area empty';

// Rows for one beat: `total` words in rows of at most 20, first row full frame on beats 01, 05 and 09.
function beatRows(scene, total) {
  const out = [];
  let left = total;
  while (left > 0) {
    const n = left >= 28 || left === 20 ? 20 : left <= 20 ? left : left - 10;
    out.push(row(sayOf(n), out.length === 0 && [1, 5, 9].includes(scene) ? 'webcam full frame' : PIP));
    left -= n;
  }
  return out;
}

function repoFixture({ words = [55, 80, 80, 55], extra = {} } = {}) {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'gate-check-'));
  dirs.push(d);
  for (const sub of ['video/script', 'video/cards', 'video/diagrams', 'video/tapes', 'docs']) {
    fs.mkdirSync(path.join(d, sub), { recursive: true });
  }
  fs.writeFileSync(path.join(d, 'video', 'VIDEO-DESIGN.md'), DESIGN);
  fs.writeFileSync(path.join(d, 'REPORT.md'), '# Report\n');
  fs.writeFileSync(path.join(d, 'docs', 'grader.md'), '# Grader\n');
  fs.writeFileSync(path.join(d, 'video', 'cards', 'real-card.svg'), '<svg/>');
  fs.writeFileSync(path.join(d, 'video', 'diagrams', 'real-diagram.svg'), '<svg/>');
  fs.writeFileSync(path.join(d, 'video', 'tapes', 'real.tape'), 'Type "x"\n');
  for (let s = 1; s <= 12; s++) {
    const body = extra[s] ?? beatRows(s, words[(s - 1) % 4]).join('');
    fs.writeFileSync(path.join(d, 'video', 'script', `scene-${String(s).padStart(2, '0')}.md`),
      `# Scene ${s}\n\n${TABLE_HEAD}${body}`);
  }
  return d;
}

const run = (d, scriptDir = path.join(d, 'video', 'script')) => {
  const r = checkScripts({ scriptDir, repo: d });
  return { ...r, out: r.lines.join('\n') };
};

test('a clean fixture passes with one line per beat, a total per video and GATE-CHECK PASS', () => {
  const r = run(repoFixture());
  assert.equal(r.code, 0, r.out);
  const beats = r.lines.filter(l => /^scene-\d{2} V\d (hook|show|proof|close) \d+ spoken words/.test(l));
  assert.equal(beats.length, 12, r.out);
  assert.match(r.out, /^scene-01 V1 hook 55 spoken words, window 42-68, OK$/m);
  assert.match(r.out, /^scene-07 V2 proof 80 spoken words, window 60-100, OK$/m);
  assert.match(r.out, /^V1 total 270 spoken words, 111\.7 s at 145 wpm, limit 290, OK$/m);
  assert.equal(r.lines.filter(l => /^V\d total /.test(l)).length, 3);
  assert.equal(r.lines.at(-1), 'GATE-CHECK PASS');
});

test('beat windows pass at their edges and fail one word outside', () => {
  assert.equal(run(repoFixture({ words: [42, 60, 100, 68] })).code, 0);
  const low = run(repoFixture({ words: [41, 80, 80, 55] }));
  assert.equal(low.code, 1, low.out);
  assert.match(low.out, /^scene-01 V1 hook 41 spoken words, window 42-68, FAIL$/m);
  assert.match(low.out, /scene-01\.md:5 beat-window hook 41 spoken words, window 42-68/);
  const high = run(repoFixture({ words: [55, 101, 80, 55] }));
  assert.equal(high.code, 1, high.out);
  assert.match(high.out, /scene-02\.md:5 beat-window show 101 spoken words, window 60-100/);
  assert.equal(high.lines.at(-1), 'GATE-CHECK FAIL');
});

test('a video passes at 290 spoken words and fails at 291', () => {
  const ok = run(repoFixture({ words: [65, 80, 80, 65] }));
  assert.equal(ok.code, 0, ok.out);
  assert.match(ok.out, /^V1 total 290 spoken words, 120\.0 s at 145 wpm, limit 290, OK$/m);
  const over = run(repoFixture({ words: [66, 80, 80, 65] }));
  assert.equal(over.code, 1, over.out);
  assert.match(over.out, /^V2 total 291 spoken words, 120\.4 s at 145 wpm, limit 290, FAIL$/m);
  assert.match(over.out, /scene-05\.md:5 video-words V2 291 spoken words, limit 290/);
});

test('digits count as spoken words, so a beat short on whitespace words can still pass', () => {
  // 40 whitespace words, which would miss the 42-68 window, but "199" and "11.9" add 4 spoken words.
  const rows = beatRows(1, 20).join('')
    + row('I counted 199 runs and the miss was 11.9 points on the main model board.', PIP, 'evals/x.json#a')
    + row(sayOf(5), PIP);
  const r = run(repoFixture({ extra: { 1: rows } }));
  assert.match(r.out, /^scene-01 V1 hook 44 spoken words, window 42-68, OK$/m, r.out);
  assert.equal(r.code, 0, r.out);
});

test('a missing scene file or an empty beat fails instead of passing vacuously', () => {
  const d = repoFixture();
  fs.rmSync(path.join(d, 'video', 'script', 'scene-10.md'));
  const r = run(d);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, /scene-10\.md:0 missing-scene/);
  const empty = run(repoFixture({ extra: { 3: '' } }));
  assert.equal(empty.code, 1, empty.out);
  assert.match(empty.out, /^scene-03 V1 proof 0 spoken words, window 60-100, FAIL$/m);
});

// Scene 02 holds one beat row plus the row under test, so its line is always 6.
const withRow = (show, say = sayOf(10), source = '') => repoFixture({
  extra: { 2: beatRows(2, 70).join('') + row(say, show, source) },
});
const lineOf = (d, scene) => {
  const lines = fs.readFileSync(path.join(d, 'video', 'script', `scene-0${scene}.md`), 'utf8').split('\n');
  return lines.length - 1;
};

test('every SHOW cell must start with a defined element type', () => {
  const good = [PIP, `${PIP} (point: left)`, 'doc: REPORT.md#results, models table', 'doc:REPORT.md',
    'term: real.tape, `prime env install x`', 'card:real-card "a value" (point: left)',
    'diagram: real-diagram, step 1', 'end card: V1 "I predict how a review board will grade a task"'];
  for (const show of good) {
    const d = withRow(show);
    const r = run(d);
    assert.doesNotMatch(r.out, /show-type/, `${show}\n${r.out}`);
  }
  const bad = ['webcam', 'webcam pip', 'still: one sheet', '', 'doc:', 'term: install', 'card:', 'diagram:',
    'end', 'endcard: x', 'Card about it'];
  for (const show of bad) {
    const d = withRow(show);
    const r = run(d);
    assert.equal(r.code, 1, `${JSON.stringify(show)} passed`);
    assert.match(r.out, new RegExp(`scene-02\\.md:${lineOf(d, 2)} show-type `), show);
  }
});

test('webcam full frame is allowed only on the first row of beats 01, 05 and 09', () => {
  const d = withRow('webcam full frame');
  const r = run(d);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, new RegExp(`scene-02\\.md:${lineOf(d, 2)} full-frame `));
  const second = run(repoFixture({ extra: { 5: beatRows(5, 40).join('') + row(sayOf(15), 'webcam full frame') } }));
  assert.equal(second.code, 1, second.out);
  assert.match(second.out, /scene-05\.md:\d+ full-frame /);
  const first = run(repoFixture());
  assert.doesNotMatch(first.out, /full-frame/);
});

test('card, diagram and tape assets must exist or be on the design build list', () => {
  for (const show of ['card: real-card', 'card: listed-card', 'diagram: real-diagram', 'diagram: listed-diagram',
    'term: real.tape', 'term: listed.tape']) {
    const r = run(withRow(show));
    assert.equal(r.code, 0, `${show}\n${r.out}`);
  }
  for (const [show, shown] of [['card: ghost-card', 'card ghost-card'], ['diagram: ghost', 'diagram ghost'],
    ['term: ghost.tape', 'term ghost.tape']]) {
    const d = withRow(show);
    const r = run(d);
    assert.equal(r.code, 1, `${show} passed`);
    assert.match(r.out, new RegExp(`scene-02\\.md:${lineOf(d, 2)} asset-missing ${shown} `), r.out);
  }
});

test('doc targets must exist in the repo, with the anchor optional', () => {
  for (const show of ['doc: REPORT.md#results', 'doc:docs/grader.md', 'doc: docs/grader.md#x, highlight']) {
    assert.equal(run(withRow(show)).code, 0, show);
  }
  const d = withRow('doc: docs/missing.md#x');
  const r = run(d);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, new RegExp(`scene-02\\.md:${lineOf(d, 2)} asset-missing doc docs/missing\\.md`));
});

test('an end card must match one build-list end card for its video, and that card must exist or be listed', () => {
  const v3 = show => repoFixture({ extra: { 12: beatRows(12, 45).join('') + row(sayOf(10), show) } });
  for (const show of ['end card: DOI 10.5281/zenodo.24735717', 'end card: repo link, REPORT.md link',
    'end card: license line', 'end card: V1 "I predict"']) {
    const r = run(v3(show));
    assert.equal(r.code, 0, `${show}\n${r.out}`);
  }
  const stray = run(v3('end card: thanks for watching'));
  assert.equal(stray.code, 1, stray.out);
  assert.match(stray.out, /scene-12\.md:\d+ asset-missing end card matches no build-list end card for V3/);
  // The V1 next-videos card belongs to V1, so the same text in V3 matches nothing.
  const wrongVideo = run(v3('end card: V2 "What 750 graded runs taught me", V3 "Run Judge-C yourself"'));
  assert.equal(wrongVideo.code, 1, wrongVideo.out);
  // Off the build list and no file: the end card fails. With a file under video/cards it passes.
  const d = v3('end card: license line');
  fs.writeFileSync(path.join(d, 'video', 'VIDEO-DESIGN.md'), DESIGN.replace('the V3 license line and ', ''));
  assert.match(run(d).out, /asset-missing end card end-v3-license/);
  fs.writeFileSync(path.join(d, 'video', 'cards', 'end-v3-license.svg'), '<svg/>');
  assert.equal(run(d).code, 0);
});

test('a SAY row with a digit needs a non-empty SOURCE', () => {
  const say = 'In 18 of 19 failed runs the model posted a dropped field.';
  const d = withRow(PIP, say);
  const r = run(d);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, new RegExp(`scene-02\\.md:${lineOf(d, 2)} source-missing `));
  assert.equal(run(withRow(PIP, say, 'evals/full/undeclared-body-fields.csv')).code, 0);
  assert.equal(run(withRow(PIP, say, '  ')).code, 1);
});

test('the CLI exits 0 on a clean folder and 1 on a failing one', () => {
  const clean = repoFixture();
  const ok = spawnSync(process.execPath, [GATE, path.join(clean, 'video', 'script'), '--repo', clean],
    { encoding: 'utf8', windowsHide: true });
  assert.equal(ok.status, 0, ok.stdout + ok.stderr);
  assert.match(ok.stdout, /GATE-CHECK PASS\n$/);
  const bad = repoFixture({ words: [30, 80, 80, 55] });
  const no = spawnSync(process.execPath, [GATE, path.join(bad, 'video', 'script'), '--repo', bad],
    { encoding: 'utf8', windowsHide: true });
  assert.equal(no.status, 1, no.stdout);
  assert.match(no.stdout, /GATE-CHECK FAIL\n$/);
});

test('the committed video scripts pass gates 2 and 3, so no edit can push a video past 2 minutes unnoticed', () => {
  const r = spawnSync(process.execPath, [GATE], { cwd: REPO, encoding: 'utf8', windowsHide: true });
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /^GATE-CHECK PASS$/m);
  for (const v of ['V1', 'V2', 'V3']) assert.match(r.stdout, new RegExp(`^${v} total \\d+ spoken words, .* limit 290, OK$`, 'm'));
});
