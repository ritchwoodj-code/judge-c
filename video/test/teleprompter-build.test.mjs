import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const VIDEO = path.join(REPO, 'video');
const BUILD = path.join(VIDEO, 'teleprompter', 'build.mjs');

const dirs = [];
process.on('exit', () => {
  for (const d of dirs) fs.rmSync(d, { recursive: true, force: true });
});
const tmp = prefix => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), prefix));
  dirs.push(d);
  return d;
};

const TABLE_HEAD = '| SAY | SHOW | SOURCE |\n|---|---|---|\n';

// A script folder with two beat files, a backup file and a non-scene file, in scrambled write order.
function scriptDir() {
  const d = tmp('prompter-src-');
  fs.writeFileSync(path.join(d, 'scene-02.md'), '# Scene 02: How it works\n\n' + TABLE_HEAD
    + '| Second scene, first line, with a <tag> & an ampersand, and a \\| b. | card: SHOW-TWO | SOURCE-TWO |\n');
  fs.writeFileSync(path.join(d, 'scene-01.md'), '# Scene 01: The claim\n\n<!-- note -->\n\n' + TABLE_HEAD
    + '| First scene, first line. | webcam full frame | |\n'
    + '| First scene, second line, with `score == 1.0` in it. | doc: SHOW-ONE#a | SOURCE-ONE |\n');
  fs.writeFileSync(path.join(d, 'scene-01.v18nov.md'), '# Scene 01\n\n' + TABLE_HEAD + '| BACKUP-LINE | webcam | |\n');
  fs.writeFileSync(path.join(d, 'v2.md'), '# V2\n\n' + TABLE_HEAD + '| OLD-V2-LINE | webcam | |\n');
  return d;
}

const build = (...args) => spawnSync(process.execPath, [BUILD, ...args], { encoding: 'utf8', windowsHide: true });

// Every file under a folder with its size and mtime, so a test can prove nothing there changed.
function snapshot(dir) {
  const out = {};
  const walk = d => {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) walk(p);
      else {
        const s = fs.statSync(p);
        out[path.relative(dir, p)] = `${s.size}:${s.mtimeMs}`;
      }
    }
  };
  walk(dir);
  return out;
}

test('build.mjs extracts exactly the SAY cells in scene order and skips backups', async () => {
  const { extract } = await import(pathToFileURL(BUILD).href);
  assert.deepEqual(extract(scriptDir()), [
    { id: '01', title: 'The claim', lines: ['First scene, first line.', 'First scene, second line, with `score == 1.0` in it.'] },
    { id: '02', title: 'How it works', lines: ['Second scene, first line, with a <tag> & an ampersand, and a | b.'] },
  ]);
});

test('build.mjs writes index.html with one anchor per scene, SAY text only, embedded fonts and no network', () => {
  const out = tmp('judge-c-prompter-');
  const r = build('--scripts', scriptDir(), '--out-dir', out);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const html = fs.readFileSync(path.join(out, 'index.html'), 'utf8');
  assert.match(html, /<section[^>]* id="scene-01"/);
  assert.match(html, /<section[^>]* id="scene-02"/);
  assert.equal((html.match(/<section /g) || []).length, 2);
  assert.equal((html.match(/<p class="line"/g) || []).length, 3);
  assert.ok(html.indexOf('First scene, first line.') < html.indexOf('First scene, second line'), 'scene 01 lines keep their order');
  assert.ok(html.indexOf('First scene, second line') < html.indexOf('Second scene, first line'), 'scene 01 comes before scene 02');
  assert.ok(html.includes('with a &lt;tag&gt; &amp; an ampersand, and a | b.'), 'SAY text is HTML-escaped, with \\| shown as |');
  assert.match(html, /<p class="notice" id="notice" hidden><\/p>/);
  assert.ok(html.includes("'No such scene: '"), 'the page names a missing scene');
  for (const absent of ['SHOW-ONE', 'SHOW-TWO', 'SOURCE-ONE', 'SOURCE-TWO', 'webcam full frame', 'BACKUP-LINE', 'OLD-V2-LINE', '%%']) {
    assert.ok(!html.includes(absent), `index.html must not hold ${absent}`);
  }
  assert.ok(!/\bfetch\s*\(|XMLHttpRequest|https?:\/\/|file:\/\//.test(html), 'no runtime network or file access');
  assert.equal((html.match(/src: url\('data:font\/ttf;base64,[A-Za-z0-9+/=]{1000,}'\)/g) || []).length, 2);
  assert.equal((html.match(/font-display: swap/g) || []).length, 2);
  // The build prints counts and the path only, never script text.
  assert.doesNotMatch(r.stdout + r.stderr, /First scene|Second scene/);
});

test('build.mjs writes only index.html into the given temp dir and nothing into the repo', () => {
  const before = snapshot(VIDEO);
  const out = tmp('judge-c-prompter-');
  const r = build('--scripts', scriptDir(), '--out-dir', out);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.deepEqual(fs.readdirSync(out), ['index.html']);
  assert.deepEqual(snapshot(VIDEO), before);
  assert.ok(!fs.existsSync(path.join(VIDEO, 'teleprompter', 'index.html')));
});

test('build.mjs refuses an output folder inside the repo and writes nothing there', () => {
  const inside = path.join(VIDEO, 'teleprompter');
  const before = snapshot(VIDEO);
  const r = build('--scripts', scriptDir(), '--out-dir', inside);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  assert.match(r.stderr, /inside the repo/);
  assert.deepEqual(snapshot(VIDEO), before);
});

// A folder named "..x" at the repo root is inside the repo, though its relative path starts with "..".
test('build.mjs refuses a repo folder whose name starts with two dots', () => {
  const tricky = path.join(REPO, '..judge-c-prompter-test');
  const r = build('--scripts', scriptDir(), '--out-dir', tricky);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  assert.match(r.stderr, /inside the repo/);
  assert.equal(fs.existsSync(tricky), false);
});

test('build.mjs refuses the default temp folder when the OS temp dir is inside the repo', () => {
  const before = snapshot(VIDEO);
  const r = spawnSync(process.execPath, [BUILD, '--scripts', scriptDir()], {
    encoding: 'utf8',
    windowsHide: true,
    env: { ...process.env, TMP: VIDEO, TEMP: VIDEO, TMPDIR: VIDEO },
  });
  assert.equal(r.status, 2, r.stdout + r.stderr);
  assert.match(r.stderr, /inside the repo/);
  assert.deepEqual(snapshot(VIDEO), before);
});

test('build.mjs with no --out-dir makes a fresh judge-c-prompter-* folder under the OS temp dir', () => {
  const r = build('--scripts', scriptDir());
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const m = r.stdout.match(/-> (.+index\.html)\s*$/m);
  assert.ok(m, r.stdout);
  const dir = path.dirname(m[1]);
  // Check the folder sits under the OS temp dir before registering it for cleanup, so a wrong
  // path can never get deleted.
  assert.equal(path.dirname(dir), path.resolve(os.tmpdir()));
  assert.match(path.basename(dir), /^judge-c-prompter-/);
  dirs.push(dir);
  assert.deepEqual(fs.readdirSync(dir), ['index.html']);
});
