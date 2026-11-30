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
function expectHit(body, rule) {
  const { dir } = fixture(HEAD + body);
  const r = lint(dir);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, new RegExp(`scene-99\\.md:\\d+ ${rule} `), r.out);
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

test('the real video/script folder passes the lint', () => {
  const r = lint('video/script');
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /9 files, 0 hits/);
});
