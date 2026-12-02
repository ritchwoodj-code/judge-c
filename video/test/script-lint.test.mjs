import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const LINT = path.join(REPO, 'video', 'script-lint.mjs');

const dirs = [];
process.on('exit', () => {
  for (const d of dirs) fs.rmSync(d, { recursive: true, force: true });
});

// A temp folder holding one markdown file with the given body. The folder is removed on exit.
function fixture(body, name = 'scene-99.md') {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'script-lint-'));
  dirs.push(d);
  fs.writeFileSync(path.join(d, name), body);
  return { dir: d, file: path.join(d, name) };
}

function lint(...args) {
  const r = spawnSync(process.execPath, [LINT, ...args], { encoding: 'utf8', windowsHide: true, cwd: REPO });
  return { code: r.status, out: r.stdout + r.stderr };
}

const HEAD = '# Scene 99: Fixture\n\n';
const CLEAN = 'I built this checker so every script follows the same copy rules.\n'
  + 'The checker reads each paragraph and counts the words in every sentence.\n';

// Each failing fixture holds exactly one break of one rule, inside otherwise clean prose.
function expectHit(body, rule, name = 'scene-99.md') {
  const { dir } = fixture(HEAD + body, name);
  const r = lint(dir);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, new RegExp(`${name.replace('.', '\\.')}:\\d+ ${rule} `), r.out);
  return r.out;
}

test('a clean fixture passes with exit 0 and no output lines', () => {
  const { dir } = fixture(HEAD + CLEAN);
  const r = lint(dir);
  assert.equal(r.code, 0, r.out);
  assert.doesNotMatch(r.out, /scene-99\.md:/);
});

test('em dash fails on a prose line and inside a fenced code block', () => {
  expectHit('I built this checker — and it reads every single line of text.\n', 'em-dash');
  const out = expectHit(CLEAN + '\n```\nvf-run — here\n```\n', 'em-dash');
  assert.match(out, /scene-99\.md:7 em-dash /);
});

test('banned words fail on word boundaries, with inflections, case-insensitive', () => {
  expectHit('I want every reader to navigate the scripts without any extra help.\n', 'banned-word');
  expectHit('I wrote a Comprehensive checker for every script in this video folder.\n', 'banned-word');
  expectHit('The checker leverages one regex for every banned word in the list.\n', 'banned-word');
  expectHit('I dive into the method first and the results come much later.\n', 'banned-word');
  expectHit('I think this pivotal checker keeps every script file clean and short.\n', 'banned-word');
});

test('harness fails only as a verb', () => {
  const ok = fixture(HEAD + 'I run every task through the null harness with five plain tools.\n');
  assert.equal(lint(ok.dir).code, 0);
  expectHit('We harness it to run every task through five plain tools.\n', 'banned-word');
  expectHit('The runner harnessed five plain tools for every task in the set.\n', 'banned-word');
});

test('banned phrases fail with straight and curly apostrophes', () => {
  expectHit("It's not just a checker, it's a full gate for every script file.\n", 'banned-phrase');
  expectHit('It’s not just a checker, it’s a full gate for every script file.\n', 'banned-phrase');
  expectHit('This tool is more than just a checker for my eight scripts.\n', 'banned-phrase');
  expectHit('Looking to take your scripts to the next level? I can show you how today.\n', 'banned-phrase');
});

test('a sentence under 8 words fails', () => {
  expectHit('I wrote this. The checker reads each paragraph and counts every word in it.\n', 'sentence-short');
});

test('a sentence over 20 words fails, and a paragraph joins its lines first', () => {
  const long = 'I wrote this checker so that every single sentence in every script\n'
    + 'stays short enough for me to read aloud in one breath without any trouble at all.\n';
  const out = expectHit(long, 'sentence-long');
  assert.match(out, /scene-99\.md:3 sentence-long /);
  assert.doesNotMatch(out, /sentence-short/);
});

test('a bold-label list item or line fails in all 3 forms', () => {
  expectHit('- **Rule:** I check every sentence in each script file for its length.\n', 'bold-label');
  expectHit('**Rule**: I check every sentence in each script file for its length.\n', 'bold-label');
  expectHit('__Rule__: I check every sentence in each script file for its length.\n', 'bold-label');
});

test('a result number fails in each form outside the author block and code', () => {
  expectHit('My agent passed 12 of 40 tasks on the first full run today.\n', 'result-number');
  expectHit('My agent scored 75% on the first full run of the tasks.\n', 'result-number');
  expectHit('My agent scored 0.75 on the first full run of the tasks.\n', 'result-number');
  expectHit('My agent reached pass@1 on the first full run of the hard tasks.\n', 'result-number');
  expectHit('My agent passed 3/5 runs on the first full day of the tasks.\n', 'result-number');
});

test('the author block and fenced code are exempt from the result-number rule only', () => {
  const body = CLEAN + '\n## Author\n\n<!-- author:start -->\n'
    + 'My own tasks consistently score below 25% against the models I tested.\n'
    + '<!-- author:end -->\n';
  assert.equal(lint(fixture(HEAD + body).dir).code, 0);
  const code = CLEAN + '\n```\nvf-run -n 40 -r 3 at 50% and 0.5 navigate\n```\n';
  assert.equal(lint(fixture(HEAD + code).dir).code, 0);
});

test('headings and HTML comments are skipped before sentences are counted', () => {
  const body = '<!-- a note\nthat spans two lines -->\n' + CLEAN;
  assert.equal(lint(fixture(HEAD + body).dir).code, 0);
});

test('the lint scans .md files only and exits 2 on a missing path or no files', () => {
  const { dir } = fixture('I — x\n', 'notes.txt');
  assert.equal(lint(dir).code, 2);
  assert.equal(lint(path.join(dir, 'missing')).code, 2);
  const f = fixture(HEAD + CLEAN);
  assert.equal(lint(f.file).code, 0);
});

test('a heading is exempt from the result-number rule', () => {
  const body = '# Scene 10: Grader validation, 4 misses of 40, then 0 of 49\n\n' + CLEAN;
  assert.equal(lint(fixture(body).dir).code, 0);
});

// Table fixtures live in scene-01.md, because a SAY table anywhere else breaks the video design.
// TABLE_HEAD opens a beat table, and row() builds one `| SAY | SHOW | SOURCE |` row.
const SCENE = 'scene-01.md';
const TABLE_HEAD = '| SAY | SHOW | SOURCE |\n|---|---|---|\n';
const row = (say, show = 'webcam full frame', source = '') => `| ${say} | ${show} | ${source} |\n`;
const SAY_OK = 'I built a local predictor that stands in for a whole review board.';
const tableHit = (body, rule) => expectHit(TABLE_HEAD + body, rule, SCENE);
const tableLint = body => lint(fixture(HEAD + TABLE_HEAD + body, SCENE).dir);

test('a clean table row passes, and SHOW and SOURCE skip the sentence and number rules', () => {
  const body = row(SAY_OK)
    + row('The grader passes a task only when its score is exactly 1.0.',
      'doc: REPORT.md#pass-rates-by-model, highlight the Opus row at 0.95 and 19 of 20',
      'evals/full/summary.json `pass_rule`')
    + row('This card shows the gap I found between the three models.', 'card: t08-gap (point: left)')
    + row('This terminal shows the one command that installs my environment.', 'term: install.tape')
    + row('This diagram shows the sandbox with its five tools and locked network.', 'diagram: sandbox')
    + row('You can find the repo, the DOI and the case study right here.', 'end card: repo, DOI, case study');
  const r = tableLint(body);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /1 files, 0 hits/);
});

test('a SAY cell over 20 words fails as sentence-long on its own row', () => {
  const say = 'I built this predictor over many months so that every single task I ship lands in the hard band before review.';
  const out = tableHit(row(SAY_OK) + row(say), 'sentence-long');
  assert.match(out, /scene-01\.md:6 sentence-long 21 words: /);
});

test('a SAY cell under 4 words fails, while short SHOW and SOURCE cells pass', () => {
  const out = tableHit(row(SAY_OK) + row('Check my work.'), 'sentence-short');
  assert.match(out, /scene-01\.md:6 sentence-short 3 words: /);
});

test('one 4 to 6 word SAY row per beat passes as the short row, and a second one fails', () => {
  const one = tableLint(row(SAY_OK) + row('The board still decides.') + row(SAY_OK));
  assert.equal(one.code, 0, one.out);
  const six = tableLint(row('So the call adds no edge.'));
  assert.equal(six.code, 0, six.out);
  const out = tableHit(row('The board still decides.') + row(SAY_OK) + row('Not all of it, though.'), 'sentence-short');
  assert.match(out, /scene-01\.md:7 sentence-short 5 words: Not all of it/);
  assert.doesNotMatch(out, /scene-01\.md:5 sentence-short/);
  const seven = tableHit(row('Then I published the negative result too.'), 'sentence-short');
  assert.match(seven, /scene-01\.md:5 sentence-short 7 words: /);
});

test('any digit in SAY needs a SOURCE that looks like a path or key', () => {
  const say = 'In 18 of 19 failed runs the model posted a field the app dropped.';
  const out = tableHit(row(say, 'card: t08-gap'), 'result-number');
  assert.match(out, /scene-01\.md:5 result-number /);
  tableHit(row('I ran my environment with Python 3 and a user-level uv.'), 'result-number');
  // The marker word is built from pieces so the repo's filler scan doesn't flag this test.
  const mark = ['TB', 'D'].join('');
  const standIns = ['-', '`—`', '​', '` `', mark, 'n/a', 'none', 'see SOURCE above',
    'n/a.', `${mark}.`, 'Joseph said so.', 'about 3.'];
  for (const standIn of standIns) {
    const r = tableLint(row(say, 'card: t08-gap', standIn));
    assert.equal(r.code, 1, `${JSON.stringify(standIn)} passed:\n${r.out}`);
    assert.match(r.out, /scene-01\.md:5 result-number /);
  }
  const sources = ['evals/full/undeclared-body-fields.csv', 'REPORT.md', 'README.md#run',
    '`pass_rule` in evals/full/summary.json', 'README.md DOI badge.', 'CITATION.cff `doi`', 'summary key templates.T08'];
  for (const source of sources) {
    const r = tableLint(row(say, 'card: t08-gap', source));
    assert.equal(r.code, 0, `${source} failed:\n${r.out}`);
  }
});

test('a data row without exactly 3 cells fails, and an escaped pipe stays inside its cell', () => {
  const out = tableHit(`| ${SAY_OK} | webcam full frame | | extra |\n`, 'table-cells');
  assert.match(out, /scene-01\.md:5 table-cells 4 cells, expected 3/);
  tableHit(`| ${SAY_OK} | webcam full frame |\n`, 'table-cells');
  const r = tableLint(row('I type the command a \\| b into the terminal by hand.', 'term: pipe.tape'));
  assert.equal(r.code, 0, r.out);
});

test('SHOW must match a defined element shape, with its payload', () => {
  const bad = ['still: one sheet of the bid set, slow Ken Burns', '', 'webcamera', 'webcam pip bottom right',
    'doc: REPORT.md', 'doc:', 'doc: #anchor', 'term: install', 'term:', 'card:', 'card: "quoted"', 'diagram:',
    'endcard', 'ending shot'];
  for (const show of bad) {
    const r = tableLint(row(SAY_OK, show));
    assert.equal(r.code, 1, `${JSON.stringify(show)} passed:\n${r.out}`);
    assert.match(r.out, /scene-01\.md:5 show-type /, show);
  }
  const good = ['webcam', 'webcam full frame', 'webcam full frame (point: left)', 'webcam PiP, content area empty',
    'webcam PiP, content area empty (point: left)', 'doc: REPORT.md#results',
    'doc:docs/grader.md#shared-rules, highlight the fraction line', 'term: install.tape, `prime env install x`',
    'card: t08-gap "18 of 19 failures posted a dropped field"', 'diagram: sandbox (container, 5 tools)', 'end',
    'end card: repo, DOI, case study'];
  for (const show of good) {
    const r = tableLint(row(SAY_OK, show));
    assert.equal(r.code, 0, `${JSON.stringify(show)} failed:\n${r.out}`);
  }
});

test('a SHOW asset that does not exist yet is a warning, not a hit', () => {
  const r = tableLint(row(SAY_OK, 'doc: NO-SUCH-FILE.md#x') + row(SAY_OK, 'doc: REPORT.md#results'));
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /scene-01\.md:5 warning asset-missing doc NO-SUCH-FILE\.md/);
  assert.doesNotMatch(r.out, /asset-missing doc REPORT\.md/);
  assert.match(tableLint(row(SAY_OK, 'term: no-such.tape')).out, /warning asset-missing term video\/tapes\/no-such\.tape/);
});

test('em dashes and banned words fail in SHOW and SOURCE, banned phrases only in SAY', () => {
  tableHit(row(SAY_OK, 'card: t08-gap — amber'), 'em-dash');
  tableHit(row(SAY_OK, 'doc: README.md#run, a seamless capture'), 'banned-word');
  tableHit(row(SAY_OK, 'webcam full frame', 'docs/comprehensive.md'), 'banned-word');
  tableHit(row("It's not just a predictor, it's a full stand-in for the board."), 'banned-phrase');
  assert.equal(tableLint(row(SAY_OK, "card: quote It's not just a card")).code, 0);
});

test('a SAY table outside scenes 01-12 fails, so a stray script cannot skip the word gate', () => {
  for (const name of ['v2.md', 'scene-13.md', 'notes.md']) {
    const out = expectHit(TABLE_HEAD + row(SAY_OK), 'video-design', name);
    assert.match(out, /video-design SAY table outside the video design \(scenes 01-12\)/);
  }
  const prose = fixture(HEAD + CLEAN, 'v2.md');
  assert.equal(lint(prose.dir).code, 0);
});

// Words of SAY text, as a row of n words: "I built ... word".
const sayOf = n => ['I', 'built', ...Array(n - 2).fill('word')].join(' ') + '.';
// A beat file with SAY rows that add up to `total` words, using rows of 20 words plus one remainder row.
function beat(total) {
  let body = HEAD + TABLE_HEAD;
  let left = total;
  while (left > 0) {
    const n = left >= 28 || left === 20 ? 20 : left <= 20 ? left : left - 10;
    body += row(sayOf(n));
    left -= n;
  }
  return body;
}

function videoDir(words) {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'script-lint-video-'));
  dirs.push(d);
  words.forEach((w, i) => fs.writeFileSync(path.join(d, `scene-0${i + 1}.md`), beat(w)));
  return d;
}

test('a video at 300 SAY words or fewer passes, with beats inside their windows', () => {
  const r = lint(videoDir([55, 80, 80, 55]));
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /4 files, 0 hits, 0 warnings/);
});

test('a video over 300 SAY words fails with video-words naming the video and its total', () => {
  const r = lint(videoDir([60, 100, 100, 60]));
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, /^V1 video-words 320 words of SAY text in scenes 01-04, limit 300$/m);
});

test('a beat outside its window by more than 25% warns without failing the lint', () => {
  const r = lint(videoDir([40, 80, 80, 55]));
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /scene-01\.md warning beat-words 40 words, hook window 42-68 \(about 55\)/);
  assert.match(r.out, /4 files, 0 hits, 1 warnings/);
});

test('the walk skips the *.v18nov.md and *.v-old.md backup files', () => {
  const d = videoDir([55, 80, 80, 55]);
  fs.writeFileSync(path.join(d, 'scene-01.v18nov.md'), HEAD + 'I — x\n');
  fs.writeFileSync(path.join(d, 'v2.v-old.md'), HEAD + TABLE_HEAD + row('I — x'));
  const r = lint(d);
  assert.equal(r.code, 0, r.out);
  assert.doesNotMatch(r.out, /v18nov|v-old/);
});

test('a scene file nested below the scanned folder is not a scene, so its SAY table fails', () => {
  const d = videoDir([55, 80, 80, 55]);
  fs.mkdirSync(path.join(d, 'old'));
  fs.writeFileSync(path.join(d, 'old', 'scene-05.md'), HEAD + TABLE_HEAD + row(SAY_OK));
  const r = lint(d);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, /old\/scene-05\.md:5 video-design SAY table outside the video design/);
  assert.doesNotMatch(r.out, /^V2 /m);
});

// A frozen copy of video/script/scene-01..12 as they stood on 2026-12-01, the 7.9-minute drafts
// written before the 2-minute design. The pin keeps every rule regression-tested on real content:
// any new hit, or any lost one, fails it. The live video/script folder is checked by the CLI gate
// at rewrite time (node video/script-lint.mjs video/script must exit 0), not by a unit test.
// scene-02.md result-number: its SOURCE says "Joseph confirmed 1 Dec; not in any published file",
// which names no path or key.
const FIXTURE = 'video/test/fixtures/pre-rewrite';
const KNOWN = {
  'V1 video-words': 1,
  'V2 video-words': 1,
  'V3 video-words': 1,
  'scene-01.md show-type': 4,
  'scene-02.md result-number': 1,
  'scene-02.md show-type': 5,
  'scene-03.md show-type': 9,
  'scene-04.md show-type': 5,
  'scene-05.md show-type': 4,
  'scene-06.md show-type': 6,
  'scene-07.md show-type': 6,
  'scene-08.md show-type': 12,
  'scene-09.md show-type': 8,
  'scene-10.md show-type': 6,
  'scene-11.md show-type': 5,
  'scene-12.md show-type': 3,
};

test('the frozen pre-rewrite scenes match their pinned hits exactly', () => {
  const r = lint(FIXTURE);
  assert.equal(r.code, 1, r.out);
  const got = {};
  for (const line of r.out.split(/\r?\n/)) {
    const m = line.match(/^(?:video\/test\/fixtures\/pre-rewrite\/(\S+?):\d+|(V\d)) (\S+) /);
    if (!m || m[3] === 'warning') continue;
    const key = `${m[1] || m[2]} ${m[3]}`;
    got[key] = (got[key] || 0) + 1;
  }
  const sorted = o => Object.fromEntries(Object.entries(o).sort(([a], [b]) => a.localeCompare(b)));
  assert.deepEqual(sorted(got), sorted(KNOWN));
  assert.match(r.out, /script-lint: 12 files, \d+ hits, \d+ warnings$/m);
});
