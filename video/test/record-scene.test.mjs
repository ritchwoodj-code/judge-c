import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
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
function dryRun(...extra) {
  const ffDir = tmp('rs-ffmpeg-');
  fs.writeFileSync(path.join(ffDir, 'ffmpeg.exe'), '');
  const gmDir = tmp('rs-ghost-');
  const r = spawnSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT, '-Scene', '03', '-DryRun', ...extra], {
    encoding: 'utf8',
    windowsHide: true,
    env: { ...process.env, FFMPEG_DIR: ffDir, GHOST_MACHINE_DIR: gmDir },
  });
  return { out: r.stdout + r.stderr, status: r.status, gmDir };
}

test('record-scene -DryRun defaults to the strip prompter, prints ffmpeg, and starts nothing', () => {
  const before = takes();
  const { out, status } = dryRun();
  assert.equal(status, 0, out);
  assert.match(out, /^Prompter: strip$/m);
  assert.match(out, /^Strip prompter: .*--app=\S*index\.html#scene-03/m);
  assert.doesNotMatch(out, /GHOST_PROMPTER|npx electron|Ghost Machine prompter:/);
  assert.match(out, /scene-03/);
  assert.ok(out.includes('-f dshow'), out);
  assert.doesNotMatch(out, /^Recording\./m);
  assert.deepEqual(takes(), before);
});

test('record-scene -DryRun -UseGhostMachine prints the Ghost Machine command with the strip as fallback', () => {
  const before = takes();
  const { out, status, gmDir } = dryRun('-UseGhostMachine');
  assert.equal(status, 0, out);
  assert.match(out, /^Prompter: Ghost Machine, strip if it can't start$/m);
  const gm = out.split(/\r?\n/).find(l => l.startsWith('Ghost Machine prompter: '));
  assert.ok(gm, out);
  assert.match(gm, /GHOST_PROMPTER_SCENE=03/);
  assert.ok(gm.includes('npx electron dist/prompter-main.js'), out);
  assert.ok(gm.includes(path.join(gmDir, 'apps', 'personal')), out);
  assert.ok(gm.includes(`GHOST_PROMPTER_SCRIPT_DIR=${path.join(REPO, 'video', 'script')}`), out);
  assert.match(out, /^Strip prompter: /m);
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

// The take records the dshow webcam and mic only. Any screen capture input would put the prompter
// in the take, so the ffmpeg line must never name one.
test('record-scene -DryRun records the camera and mic only, never the screen, and shows the strip window', () => {
  const ffDir = tmp('rs-ffmpeg-');
  fs.writeFileSync(path.join(ffDir, 'ffmpeg.exe'), '');
  const r = spawnSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT, '-Scene', '03', '-DryRun'], {
    encoding: 'utf8',
    windowsHide: true,
    env: { ...process.env, FFMPEG_DIR: ffDir, GHOST_MACHINE_DIR: tmp('rs-ghost-') },
  });
  const out = r.stdout + r.stderr;
  assert.equal(r.status, 0, out);
  const ff = out.split(/\r?\n/).find(l => l.startsWith('ffmpeg: '));
  assert.ok(ff && ff.includes('-f dshow') && ff.includes('-i "video='), out);
  assert.doesNotMatch(ff, /gdigrab|ddagrab|dxgigrab|-i desktop|-i title=|lavfi/i);
  assert.equal((ff.match(/ -i /g) || []).length, 1, 'one input only: the dshow camera and mic');
  const fb = out.split(/\r?\n/).find(l => l.startsWith('Strip prompter: '));
  assert.ok(fb, out);
  assert.match(fb, /--app=\S*index\.html#scene-03/);
  assert.match(fb, /--window-size=900,220/);
  assert.match(fb, /--window-position=\d+,0/);
  assert.match(fb, /--user-data-dir=\S*profile/);
});

// A real take run against fakes. The empty ffmpeg.exe throws when the script calls it, so every run
// takes the error path and no webcam or mic ever opens. TMP and TEMP point at a private folder, so
// the startup sweep never touches the real temp dir or another test's folders. The fake browser
// logs its arguments and the page it was given, then stays alive so cleanup has a process to stop.
// With FAKE_HOLD set, it also starts hold.ps1, which holds a file open inside the profile until
// 1 second after cleanup kills the fake browser. The helper's command line never names the folder,
// so cleanup can't kill it, and only the retry loop gets past it. Three Windows details shape it:
// it opens the file with .NET FileShare.None, since Node opens files with share-delete; it starts
// through Start-Process, since Node's own children die with their parent's job; and a detached
// Node child would get no console, so PowerShell would never run.
const killLater = [];
process.on('exit', () => {
  for (const pid of killLater) {
    try { process.kill(pid); } catch { /* already gone */ }
  }
});

function takeRun({ hold = false, plant } = {}) {
  const ffDir = tmp('rs-ffmpeg-');
  fs.writeFileSync(path.join(ffDir, 'ffmpeg.exe'), '');
  const privTemp = tmp('rs-tmp-');
  if (plant) plant(privTemp);
  const fake = tmp('rs-browser-');
  const log = path.join(fake, 'launch.json');
  const holdScript = path.join(fake, 'hold.ps1');
  fs.writeFileSync(holdScript, [
    "$f = [IO.File]::Open($env:HOLD_FILE, 'OpenOrCreate', 'ReadWrite', 'None')",
    'while (Get-Process -Id ([int]$env:HOLD_PARENT) -ErrorAction SilentlyContinue) { Start-Sleep -Milliseconds 100 }',
    'Start-Sleep -Milliseconds 1000',
    '$f.Close()',
  ].join('\r\n'));
  fs.writeFileSync(path.join(fake, 'fake.mjs'), [
    "import fs from 'node:fs';",
    "import path from 'node:path';",
    "import { spawnSync } from 'node:child_process';",
    "import { fileURLToPath } from 'node:url';",
    'const args = process.argv.slice(2);',
    "const app = args.find(a => a.startsWith('--app=')).slice(6).split('#')[0];",
    'const page = fileURLToPath(app);',
    "const html = fs.readFileSync(page, 'utf8');",
    "const profile = args.find(a => a.startsWith('--user-data-dir=')).slice(16);",
    'let holder = null;',
    'if (process.env.FAKE_HOLD) {',
    '  fs.mkdirSync(profile, { recursive: true });',
    "  process.env.HOLD_FILE = path.join(profile, 'lock.txt');",
    '  process.env.HOLD_PARENT = String(process.pid);',
    `  const start = "(Start-Process powershell -WindowStyle Hidden -PassThru -ArgumentList '-NoProfile','-File','" + ${JSON.stringify(holdScript)} + "').Id";`,
    "  const r = spawnSync('powershell', ['-NoProfile', '-Command', start], { encoding: 'utf8', windowsHide: true });",
    '  holder = Number(r.stdout.trim());',
    '  const wait = new Int32Array(new SharedArrayBuffer(4));',
    '  const until = Date.now() + 15000;',
    '  while (!fs.existsSync(process.env.HOLD_FILE) && Date.now() < until) Atomics.wait(wait, 0, 0, 100);',
    '}',
    "fs.writeFileSync(process.env.FAKE_BROWSER_LOG, JSON.stringify({ args, page, holder, sections: (html.match(/<section /g) || []).length }));",
    'setTimeout(() => {}, 30000);',
  ].join('\n'));
  const browser = path.join(fake, 'browser.cmd');
  fs.writeFileSync(browser, `@"${process.execPath}" "${path.join(fake, 'fake.mjs')}" %*\r\n`);
  const env = {
    ...process.env,
    TMP: privTemp,
    TEMP: privTemp,
    FFMPEG_DIR: ffDir,
    GHOST_MACHINE_DIR: tmp('rs-ghost-'),
    JUDGE_C_PROMPTER_BROWSER: browser,
    FAKE_BROWSER_LOG: log,
  };
  if (hold) env.FAKE_HOLD = '1';
  else delete env.FAKE_HOLD;
  const r = spawnSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT, '-Scene', '03'], {
    encoding: 'utf8',
    windowsHide: true,
    timeout: 90000,
    env,
  });
  const out = r.stdout + r.stderr;
  assert.ok(fs.existsSync(log), `the fake browser never ran:\n${out}`);
  const launch = JSON.parse(fs.readFileSync(log, 'utf8'));
  if (launch.holder) killLater.push(launch.holder);
  return { out, status: r.status, launch, privTemp, temp: path.dirname(launch.page) };
}

const alive = pid => {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
};

test('record-scene builds the strip page in a temp folder and deletes it when the take fails', () => {
  const { out, status, launch, privTemp, temp } = takeRun();
  assert.notEqual(status, 0, out);
  assert.match(path.basename(temp), /^judge-c-prompter-[0-9a-f]+$/);
  assert.equal(path.resolve(path.dirname(temp)).toLowerCase(), path.resolve(privTemp).toLowerCase());
  assert.ok(launch.sections >= 1, 'the page held the built scenes at launch');
  assert.ok(launch.args.includes(`--user-data-dir=${path.join(temp, 'profile')}`), JSON.stringify(launch.args));
  assert.equal(fs.existsSync(temp), false, `temp folder ${temp} survived:\n${out}`);
  assert.match(out, /Prompter temp folder removed \(attempt \d+\)\./);
  assert.doesNotMatch(out, /Ghost Machine|electron/i, 'a run without -UseGhostMachine never touches Ghost Machine');
});

test('record-scene sweeps an old prompter folder and the process that holds it before it builds', () => {
  const stale = { dir: '', pid: 0 };
  const { out, privTemp, temp } = takeRun({
    plant: root => {
      stale.dir = path.join(root, 'judge-c-prompter-stale0001');
      fs.mkdirSync(path.join(stale.dir, 'profile'), { recursive: true });
      fs.writeFileSync(path.join(stale.dir, 'index.html'), 'old page');
      const child = spawn(process.execPath, ['-e', 'setTimeout(() => {}, 60000)', stale.dir], {
        detached: true, stdio: 'ignore', windowsHide: true,
      });
      child.unref();
      stale.pid = child.pid;
      killLater.push(child.pid);
    },
  });
  assert.ok(stale.pid > 0);
  assert.match(out, /Old prompter temp folder found: judge-c-prompter-stale0001/);
  assert.equal(fs.existsSync(stale.dir), false, `stale folder survived:\n${out}`);
  assert.equal(alive(stale.pid), false, 'the process naming the stale folder was stopped');
  assert.equal(fs.existsSync(temp), false, out);
  assert.deepEqual(fs.readdirSync(privTemp).filter(n => n.startsWith('judge-c-prompter-')), []);
});

test('record-scene retries the delete while a stray process holds a file in the profile', () => {
  const { out, launch, temp } = takeRun({ hold: true });
  assert.ok(launch.holder, 'the helper started');
  const m = out.match(/Prompter temp folder removed \(attempt (\d+)\)\./);
  assert.ok(m, out);
  assert.ok(Number(m[1]) > 1, `the delete passed on attempt ${m[1]}, so the retry loop never ran:\n${out}`);
  assert.equal(fs.existsSync(temp), false, out);
});
