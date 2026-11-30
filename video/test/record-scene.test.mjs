import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const SCRIPT = path.join(REPO, 'video', 'record-scene.ps1');
const TAKES = path.join(REPO, 'video', 'takes');

const dirs = [];
process.on('exit', () => {
  for (const d of dirs) fs.rmSync(d, { recursive: true, force: true });
});
const tmp = prefix => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), prefix));
  dirs.push(d);
  return d;
};

const takes = () => (fs.existsSync(TAKES) ? fs.readdirSync(TAKES).sort() : null);

// The empty ffmpeg.exe isn't a valid program, so any call to it throws and fails the run.
// That makes the fake binary the proof that the dry run never starts ffmpeg.
test('record-scene -DryRun prints the prompter and ffmpeg commands and starts nothing', () => {
  const ffDir = tmp('rs-ffmpeg-');
  fs.writeFileSync(path.join(ffDir, 'ffmpeg.exe'), '');
  const gmDir = tmp('rs-ghost-');
  const before = takes();
  const r = spawnSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT, '-Scene', '03', '-DryRun'], {
    encoding: 'utf8',
    windowsHide: true,
    env: { ...process.env, FFMPEG_DIR: ffDir, GHOST_MACHINE_DIR: gmDir },
  });
  const out = r.stdout + r.stderr;
  assert.equal(r.status, 0, out);
  assert.match(out, /GHOST_PROMPTER_SCENE=03/);
  assert.match(out, /scene-03/);
  assert.ok(out.includes('npx electron dist/prompter-main.js'), out);
  assert.ok(out.includes('-f dshow'), out);
  assert.ok(out.includes(path.join(gmDir, 'apps', 'personal')), out);
  assert.ok(out.includes(`GHOST_PROMPTER_SCRIPT_DIR=${path.join(REPO, 'video', 'script')}`), out);
  assert.doesNotMatch(out, /^Recording\./m);
  assert.deepEqual(takes(), before);
});

test('record-scene still rejects a scene number that is not two digits', () => {
  const r = spawnSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT, '-Scene', '3', '-DryRun'], {
    encoding: 'utf8',
    windowsHide: true,
    env: { ...process.env, FFMPEG_DIR: tmp('rs-ffmpeg-'), GHOST_MACHINE_DIR: tmp('rs-ghost-') },
  });
  assert.notEqual(r.status, 0);
});
