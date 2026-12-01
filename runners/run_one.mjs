#!/usr/bin/env node
// Runs one Judge-C rollout end to end through claude_mcp_runner.sh and writes its trace folder.
//
// Usage: node runners/run_one.mjs --model <m> --task <id|auto-long-horizon> --rollout <n> --out <dir>
//          [--unit <label>] [--claude-bin <path>] [--replay oracle|noop] [--fresh] [--holdout-manifest <abs csv>]
//          [--sandbox-host <ssh host alias>] [--manifest <abs csv>]
//
// --manifest names a public-task csv that replaces evals/task-manifest.csv, such as the v2 spike's
// evals/v2/task-manifest.csv. run_one resolves the task from it and sandbox up reads its seed and tier from it.
// It runs the sandbox locally, so --sandbox-host with --manifest is refused.
//
// --sandbox-host runs the sandbox on that host through `node ops/remote.mjs sandbox --task`, with the same job id
// as the local sandbox name. The runner reaches the remote MCP server through the ssh tunnel's local URL and the
// remote.mjs bridge. The call log, grade and down go through remote.mjs calls, grade and stop. The model calls stay
// on this laptop. A holdout task with --sandbox-host is refused before any io call, so it never leaves the laptop.
//
// The run goes in this order:
//   1. `sandbox up` in WSL through uv. The same Python call reads the task prompt from task.json.
//   2. The prompt goes to prompt.txt beside RAW_DIR, in a kept folder outside the repo.
//   3. claude_mcp_runner.sh runs in inline check mode with MCP_SERVER_JSON built from mcp_command.
//   4. The MCP call log is copied out of the container into tools.jsonl.
//   5. `sandbox grade` writes score.json.
//   6. `sandbox down` runs in a finally block, and on SIGINT or SIGTERM.
// It writes <out>/<model>/<task>/<rollout>/ with audit.txt, init-event.json, tools.jsonl, score.json
// and usage.json. Every file's first line carries the judge-c-generated marker.
//
// --replay runs the stand-in replay_claude.mjs, which calls no model. It gets a throwaway HOME with a fake
// 2-hour credential, so a replay never copies the real token. --fresh clears only the rollout folder, and it
// first moves any usage.json and audit.txt there to <rollout>/attempts/<n>/, so a retry keeps the earlier spend.
// --holdout-manifest is the only way to run a holdout task. sandbox up reads the seed from that file, and the
// trace folder must then sit outside the public repo.
//
// Exit codes: the runner's own code for a graded or VOID attempt, 1 for a failed grade or a refused argument,
// and INFRA_EXIT (10) when the attempt never reached the model: sandbox up failed, or the runner exited 4, 5,
// 7 or 9 (token, prompt, a CLI crash before any event, a lock wait that gave up). An infra attempt skips the
// grade, and eval_driver retries it without using one of the 3 attempts. SIGINT exits 130 and SIGTERM 143.
// Every stage runs under its STAGE_TIMEOUTS_MS bound. usage.json is written once, from the finally block or
// the signal path, so a killed or interrupted solve still leaves its spend. A null wall_s takes the measured
// runner time. A FAIL line in the audit (the model's own failure) forces score.json to score 0 and keeps the
// grader's value as grader_score. A count mismatch between the server log and the transcript is then a note,
// since the cut-off call is part of the failure, and it is a VOID line otherwise.
// runRollout(args, io) runs one rollout. io replaces any of the effects in defaultIo(), so tests need no WSL.
// io.repo is the repo that the outside-repo checks guard, so a test can run with its temp folder in the repo.
import { spawn, spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseTranscript, usageFrom } from './extract_run.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..');
export const MARKER = 'judge-c-generated trace of one Judge-C rollout';
const MANIFEST = path.join(REPO, 'evals', 'task-manifest.csv');
const PKG_REL = 'environments/judge_c_construction';
const CALL_LOG = '/tmp/judge-c-mcp-calls.jsonl';
const SAFE = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,40}$/;
const FLAGS = { '--model': 'model', '--task': 'task', '--rollout': 'rollout', '--out': 'out', '--unit': 'unit', '--claude-bin': 'claudeBin', '--replay': 'replay', '--holdout-manifest': 'holdoutManifest', '--sandbox-host': 'sandboxHost', '--manifest': 'manifest' };
const REMOTE = path.join(REPO, 'ops', 'remote.mjs');
const REMOTE_TTL_S = 7200;

export function parseArgs(argv) {
  const a = { model: null, task: null, rollout: null, out: null, claudeBin: 'claude', replay: null, unit: 'judge-c-manual', fresh: false, holdoutManifest: null, sandboxHost: null, manifest: null };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    if (flag === '--fresh') { a.fresh = true; continue; }
    if (!(flag in FLAGS)) throw new Error(`unknown flag ${flag}`);
    const value = argv[i + 1];
    if (value === undefined || value.startsWith('--')) throw new Error(`${flag} needs a value`);
    a[FLAGS[flag]] = value;
    i += 1;
  }
  for (const k of ['model', 'task', 'rollout', 'out']) if (!a[k]) throw new Error(`--${k} is required`);
  if (!SAFE.test(a.model)) throw new Error(`--model must match ${SAFE}, got ${a.model}`);
  if (!/^[1-9][0-9]{0,3}$/.test(a.rollout)) throw new Error(`--rollout must be a whole number from 1, got ${a.rollout}`);
  if (!/^[A-Za-z0-9_-]{1,40}$/.test(a.unit)) throw new Error(`--unit must be letters, digits, _ or -, got ${a.unit}`);
  if (a.replay !== null && !['oracle', 'noop'].includes(a.replay)) throw new Error(`--replay must be oracle or noop, got ${a.replay}`);
  if (a.holdoutManifest !== null && !path.isAbsolute(a.holdoutManifest)) throw new Error(`--holdout-manifest must be an absolute path, got ${a.holdoutManifest}`);
  if (a.manifest !== null && !path.isAbsolute(a.manifest)) throw new Error(`--manifest must be an absolute path, got ${a.manifest}`);
  if (a.sandboxHost !== null && !/^[A-Za-z0-9][A-Za-z0-9_.@-]*$/.test(a.sandboxHost)) throw new Error(`--sandbox-host must be a plain ssh host alias, got ${a.sandboxHost}`);
  return a;
}

function csvRows(text) {
  const [head, ...rows] = text.split(/\r?\n/).filter(l => l.trim());
  const keys = head.split(',');
  return rows.map(r => Object.fromEntries(r.split(',').map((v, i) => [keys[i], v])));
}

// holdout is undefined for a caller that never runs holdout tasks, and a boolean when --holdout-manifest was read.
export function resolveTask(id, csvText, { holdout } = {}) {
  const rows = csvRows(csvText);
  if (id === 'auto-long-horizon') {
    const row = rows.find(r => r.split === 'public' && r.long_horizon === 'yes');
    if (!row) throw new Error('the manifest has no public long-horizon task');
    return { task_id: row.task_id, template: row.template, split: 'public' };
  }
  const row = rows.find(r => r.task_id === id);
  if (!row) throw new Error(`unknown task ${id}`);
  if (row.split === 'holdout' && holdout === true) return { task_id: row.task_id, template: row.template, split: 'holdout' };
  if (row.split === 'holdout' && holdout === false) throw new Error(`${id} is a holdout task; pass --holdout-manifest <abs csv>`);
  if (row.split !== 'public') throw new Error(`${id} is not a public task, and run_one runs public tasks only`);
  return { task_id: row.task_id, template: row.template, split: 'public' };
}

// Clears a rollout folder for its next attempt. Its usage.json and audit.txt move to attempts/<n>/ first, where n
// is one more than the highest archived attempt, so costs.mjs can still sum the spend. Returns n, or null when
// the folder held nothing outside attempts/.
export function wipeRollout(dir) {
  if (!fs.existsSync(dir)) return null;
  const names = fs.readdirSync(dir).filter(n => n !== 'attempts');
  if (!names.length) return null;
  const keep = names.filter(n => n === 'usage.json' || n === 'audit.txt');
  let n = null;
  if (keep.length) {
    const archive = path.join(dir, 'attempts');
    const used = fs.existsSync(archive) ? fs.readdirSync(archive).filter(x => /^[1-9][0-9]*$/.test(x)).map(Number) : [];
    n = Math.max(0, ...used) + 1;
    fs.mkdirSync(path.join(archive, String(n)), { recursive: true });
    for (const f of keep) fs.renameSync(path.join(dir, f), path.join(archive, String(n), f));
  }
  for (const f of names.filter(x => !keep.includes(x))) fs.rmSync(path.join(dir, f), { recursive: true, force: true });
  return n;
}

export function toWsl(p) {
  const m = /^([A-Za-z]):[\\/](.*)$/.exec(p);
  if (!m) return p.replace(/\\/g, '/');
  return `/mnt/${m[1].toLowerCase()}/${m[2].replace(/\\/g, '/')}`;
}

export function mcpServerJson(mcpCommand) {
  if (!Array.isArray(mcpCommand) || mcpCommand[0] !== 'docker' || mcpCommand[1] !== 'exec') {
    throw new Error(`mcp_command must start with docker exec, got ${JSON.stringify(mcpCommand)}`);
  }
  return { name: 'judgec', command: 'docker', args: ['exec', '--env', `JUDGE_C_MCP_LOG=${CALL_LOG}`, ...mcpCommand.slice(2)], env: {} };
}

// The MCP server of a remote sandbox: the node bridge in ops/remote.mjs, joined to the ssh tunnel's local URL.
export function remoteMcpServerJson(url) {
  if (typeof url !== 'string' || !/^http:\/\/127\.0\.0\.1:\d{1,5}$/.test(url)) throw new Error(`the remote sandbox URL must be http://127.0.0.1:<port>, got ${url}`);
  return { name: 'judgec', command: process.execPath, args: [fwd(REMOTE), 'bridge', '--url', url], env: {} };
}

export function remoteSandboxArgv({ host, job, task, ttl }) {
  return ['sandbox', '--job', job, '--host', host, '--task', task, '--ttl-s', String(ttl), '--watch-stdin'];
}

export function sandboxName(unit, task, rollout, hex) {
  return `jc-${unit}-${task}-r${rollout}-${hex}`.toLowerCase();
}

// A JSON trace line with _marker as its first key. A string argument is raw JSON text, kept byte for byte.
export function markJson(value) {
  const body = typeof value === 'string' ? value.trim() : JSON.stringify(value);
  if (!body.startsWith('{')) throw new Error('markJson needs a JSON object');
  const rest = body.slice(1).trim();
  return `{"_marker":"${MARKER}"${rest === '}' ? '' : ','}${rest}\n`;
}

export const markAudit = text => `# ${MARKER}\n${text}`;
export const countLogCalls = text => text.split(/\r?\n/).filter(l => l.trim()).length;

export function toolCallsFromAudit(audit) {
  const m = /^tool calls: (\d+),/m.exec(audit);
  return m ? Number(m[1]) : null;
}

export function freshTarget(out, model, task, rollout) {
  const target = path.resolve(out, model, task, rollout);
  const rel = path.relative(path.resolve(out), target);
  if (!rel || rel.startsWith('..') || path.isAbsolute(rel) || rel.split(path.sep).length !== 3) {
    throw new Error(`the rollout folder must sit inside --out: ${target}`);
  }
  return target;
}

export function assertOutsideRepo(dir, repo = REPO, what = 'RAW_DIR') {
  const rel = path.relative(path.resolve(repo), path.resolve(dir));
  if (!rel || (!rel.startsWith('..') && !path.isAbsolute(rel))) throw new Error(`${what} must sit outside the repo: ${dir}`);
}

const shq = s => `'${String(s).replace(/'/g, `'"'"'`)}'`;

export const INFRA_EXIT = 10;
// Runner exits that never reached the model: 4 token, 5 prompt, 7 a CLI crash before any event, 9 a lock wait gave up.
export const RUNNER_INFRA_EXITS = new Set([4, 5, 7, 9]);
// The bound of each stage. The runner stage outlasts the runner's RUN_TIMEOUT plus LOCK_WAIT_S defaults:
// 900 s plus 900 s gives 1800 s, under the 2100 s bound. The stages add up to 4680 s, and eval_driver's
// per-rollout timeout of 5400 s stays above that sum.
export const STAGE_TIMEOUTS_MS = { sandboxUp: 1200e3, runner: 2100e3, callLog: 60e3, grade: 1200e3, down: 60e3, leftCheck: 60e3 };

function exec(cmd, args, { input = null, env = process.env, timeoutMs }) {
  return new Promise(resolve => {
    const child = spawn(cmd, args, { env, stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
    let stdout = '';
    let stderr = '';
    const timer = setTimeout(() => child.kill(), timeoutMs);
    child.stdout.on('data', d => { stdout += d; });
    child.stderr.on('data', d => { stderr += d; });
    child.on('error', err => { stderr += String(err); });
    child.on('close', code => { clearTimeout(timer); resolve({ code: code ?? 1, stdout, stderr }); });
    child.stdin.end(input ?? undefined);
  });
}

// One bash -lc command in WSL Ubuntu, run from the repo root.
const wslArgs = command => ['-d', 'Ubuntu', '--', 'bash', '-lc', `cd ${shq(toWsl(REPO))} && ${command}`];
const uvPython = `uv run --project ${PKG_REL} python`;

const UP_SCRIPT = `
import contextlib, io, json, sys
from judge_c_construction import sandbox, taskset
task, name = sys.argv[1], sys.argv[2]
holdout = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
manifest = sys.argv[4] if len(sys.argv) > 4 else None
extra = (["--holdout-manifest", holdout] if holdout else []) + (["--manifest", manifest] if manifest else [])
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = sandbox.main(["up", "--task", task, "--name", name, *extra])
if rc != 0:
    sys.stdout.write(buf.getvalue())
    sys.exit(rc)
up = json.loads(buf.getvalue().strip().splitlines()[-1])
up["prompt"] = json.loads((taskset.task_dir(*sandbox.resolve_task(task, holdout, manifest)) / "task.json").read_text(encoding="utf-8"))["prompt"]
print(json.dumps(up))
`;

const lastJson = text => JSON.parse(text.trim().split(/\r?\n/).at(-1));

export function bashBin() {
  if (process.env.JUDGE_C_BASH) return process.env.JUDGE_C_BASH;
  try {
    const cfg = JSON.parse(fs.readFileSync(path.join(REPO, 'ops', 'config.json'), 'utf8'));
    if (cfg.git_bash && fs.existsSync(cfg.git_bash)) return cfg.git_bash;
  } catch { /* falls through to bash on PATH */ }
  return 'bash';
}

const fwd = p => p.replace(/\\/g, '/');

function replayHome() {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'judge-c-replay-home-'));
  fs.mkdirSync(path.join(home, '.claude'), { recursive: true });
  fs.writeFileSync(path.join(home, '.claude', '.credentials.json'), JSON.stringify({
    claudeAiOauth: { accessToken: 'replay-access', refreshToken: 'replay-refresh', expiresAt: Date.now() + 2 * 3600e3 },
  }), { mode: 0o600 });
  return home;
}

const fmtScore = s => (Number.isInteger(s) ? s.toFixed(1) : String(s));

// The real effects of one rollout. Each one runs under its STAGE_TIMEOUTS_MS bound.
export function defaultIo() {
  return {
    keptRoot: path.join(os.homedir(), '.claude-judge-c-runner', 'kept'),
    repo: REPO,
    log: console.log,
    signals: process,
    exit: code => process.exit(code),
    sandboxUp: ({ task, name, holdoutManifest, unit, env, manifest = null }) => {
      const holdArg = (holdoutManifest ? ` ${shq(toWsl(holdoutManifest))}` : manifest ? ' -' : '')
        + (manifest ? ` ${shq(toWsl(manifest))}` : '');
      return exec('wsl', wslArgs(`JUDGE_C_UNIT=${unit} ${uvPython} - ${task} ${name}${holdArg}`), { input: UP_SCRIPT, env, timeoutMs: STAGE_TIMEOUTS_MS.sandboxUp });
    },
    runner: (argv, { env }) => exec(bashBin(), argv, { env, timeoutMs: STAGE_TIMEOUTS_MS.runner }),
    callLog: name => exec('wsl', ['-d', 'Ubuntu', '--', 'docker', 'exec', '--user', '0', name, 'cat', CALL_LOG], { timeoutMs: STAGE_TIMEOUTS_MS.callLog }),
    grade: ({ name, env }) => exec('wsl', wslArgs(`${uvPython} -m judge_c_construction.sandbox grade --name ${name}`), { env, timeoutMs: STAGE_TIMEOUTS_MS.grade }),
    down: name => {
      const d = spawnSync('wsl', wslArgs(`${uvPython} -m judge_c_construction.sandbox down --name ${name}`), { encoding: 'utf8', windowsHide: true, timeout: STAGE_TIMEOUTS_MS.down });
      const left = spawnSync('wsl', ['-d', 'Ubuntu', '--', 'docker', 'ps', '-aq', '--filter', `label=judge-c-sandbox=${name}`], { encoding: 'utf8', windowsHide: true, timeout: STAGE_TIMEOUTS_MS.leftCheck });
      return [
        `sandbox down: ${(d.stdout || '').trim().split(/\r?\n/).at(-1) || (d.stderr || '').trim() || `no output (exit ${d.status ?? 'none'})`}`,
        `containers left for ${name}: ${(left.stdout || '').trim() || 'none'}`,
      ];
    },
    remoteUp: argv => remoteUp(argv),
    // grade, calls and stop of ops/remote.mjs, each under the bound of its local stage.
    remoteExec: argv => exec(process.execPath, [REMOTE, ...argv], {
      timeoutMs: { calls: STAGE_TIMEOUTS_MS.callLog, grade: STAGE_TIMEOUTS_MS.grade, stop: STAGE_TIMEOUTS_MS.down }[argv[0]] ?? STAGE_TIMEOUTS_MS.down,
    }),
  };
}

// Starts `node ops/remote.mjs sandbox ... --watch-stdin` and resolves once it prints its URL line and task= line,
// or once it exits or passes the sandboxUp bound without them. stop() ends the child's stdin, which tears down the
// container and the tunnel, and resolves with the child's exit code. A child that outlasts the down bound is killed.
function remoteUp(argv) {
  return new Promise(resolve => {
    const child = spawn(process.execPath, [REMOTE, ...argv], { stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
    let stdout = '';
    let stderr = '';
    let exitCode = null;
    let settled = false;
    const exited = new Promise(r => child.on('close', c => { exitCode = c ?? 1; r(exitCode); }));
    child.on('error', err => { stderr += String(err); });
    child.stdin.on('error', () => {});
    const stop = async () => {
      if (exitCode === null) {
        child.stdin.end();
        const t = setTimeout(() => child.kill(), STAGE_TIMEOUTS_MS.down);
        await exited;
        clearTimeout(t);
      }
      return { code: exitCode, stderr: stderr.trim() };
    };
    const finish = v => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve({ ...v, stop });
    };
    const timer = setTimeout(() => finish({ url: null, code: INFRA_EXIT, stderr: `no sandbox URL within ${STAGE_TIMEOUTS_MS.sandboxUp / 1000} s` }), STAGE_TIMEOUTS_MS.sandboxUp);
    child.stdout.on('data', d => {
      stdout += d;
      const parts = stdout.split(/\r?\n/);
      if (parts.length < 3) return;
      const [url, task] = parts;
      try {
        if (!/^http:\/\/127\.0\.0\.1:\d{1,5}$/.test(url) || !task.startsWith('task=')) throw new Error('bad lines');
        finish({ url, task: JSON.parse(task.slice(5)), code: 0 });
      } catch {
        finish({ url: null, code: INFRA_EXIT, stderr: `ops/remote.mjs printed an unexpected start: ${JSON.stringify(stdout.slice(0, 200))}` });
      }
    });
    exited.then(c => finish({ url: null, code: c, stderr: (stderr || stdout).trim() }));
  });
}

export async function runRollout(args, over = {}) {
  const io = { ...defaultIo(), ...over };
  const log = io.log;
  const holdout = args.holdoutManifest !== null;
  if (args.manifest && args.sandboxHost) throw new Error('--manifest runs the sandbox locally, so it takes no --sandbox-host');
  const manifestText = fs.readFileSync(args.manifest ?? MANIFEST, 'utf8');
  const host = args.sandboxHost;
  // The holdout rule comes before any io call: no holdout task, seed or manifest goes to a remote host.
  if (host && (holdout || csvRows(manifestText).find(r => r.task_id === args.task)?.split === 'holdout')) {
    throw new Error(`${args.task} is a holdout task, and the holdout rule keeps holdout tasks, seeds and manifests off remote hosts: run it without --sandbox-host`);
  }
  const { task_id: task, template, split } = resolveTask(args.task, manifestText, { holdout });
  const out = path.resolve(args.out);
  if (split === 'holdout') {
    assertOutsideRepo(out, io.repo, 'the --out folder of a holdout task');
    if (!fs.statSync(args.holdoutManifest, { throwIfNoEntry: false })?.isFile()) throw new Error(`--holdout-manifest is not a file: ${args.holdoutManifest}`);
  }
  const dir = freshTarget(out, args.model, task, args.rollout);
  if (args.fresh) wipeRollout(dir);
  if (fs.existsSync(dir) && fs.readdirSync(dir).some(n => n !== 'attempts')) throw new Error(`the rollout folder is not empty; pass --fresh: ${dir}`);
  const claudeBin = args.claudeBin === 'claude' ? 'claude' : fwd(path.resolve(args.claudeBin));
  const stamp = new Date().toISOString().replace(/[-:.]/g, '').replace('T', '-').slice(0, 15);
  // The runner wants an empty RAW_DIR, so the prompt sits beside it in the same kept folder.
  const kept = path.join(io.keptRoot, `${args.unit}-${args.model}-${task}-${args.rollout}-${stamp}`);
  const rawDir = path.join(kept, 'raw');
  const transcript = path.join(rawDir, 'transcript.jsonl');
  assertOutsideRepo(kept, io.repo);
  fs.mkdirSync(kept, { recursive: true });
  const name = sandboxName(args.unit, task, args.rollout, crypto.randomBytes(3).toString('hex'));
  const wslEnv = { ...process.env, WSLENV: [process.env.WSLENV, 'JUDGE_C_UNIT'].filter(Boolean).join(':'), JUDGE_C_UNIT: args.unit };

  let upDone = false;
  let downing = null;
  let remote = null;
  // The local io.down stays synchronous, so the local order and output don't change. The remote down ends the
  // sandbox child first, then runs the idempotent stop, which removes the container, clone, cache and lane.
  const down = () => {
    if (!upDone) return Promise.resolve();
    if (downing) return downing;
    if (!host) {
      downing = Promise.resolve();
      const lines = io.down(name);
      if (Array.isArray(lines)) for (const l of lines) log(l);
      return downing;
    }
    downing = (async () => {
      const ended = remote && typeof remote.stop === 'function' ? await remote.stop() : null;
      const endCode = typeof ended === 'number' ? ended : ended?.code;
      if (remote?.url && ended?.stderr) log(`remote sandbox stderr: ${ended.stderr.slice(-1500)}`);
      const stop = await io.remoteExec(['stop', '--job', name, '--host', host]);
      const left = (/^left=(.*)$/m.exec(stop.stdout || '') || [])[1]?.trim() || `unknown (stop exit ${stop.code})`;
      log(`remote sandbox down: ${name} exit ${endCode ?? stop.code}`);
      log(`containers left for ${name}: ${left}`);
    })();
    return downing;
  };
  // usage.json is written once the runner has started, by whichever of the finally block and the signal
  // path comes first. An attempt that never started the runner spent nothing, so it writes none.
  let runnerT0 = null;
  let runnerMs = null;
  let usageDone = false;
  const writeUsage = () => {
    if (usageDone || runnerT0 === null) return;
    usageDone = true;
    const usage = usageFrom(parseTranscript(fs.existsSync(transcript) ? fs.readFileSync(transcript, 'utf8') : ''));
    if (usage.wall_s === null) usage.wall_s = Math.round(runnerMs ?? Date.now() - runnerT0) / 1000;
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, 'usage.json'), markJson(usage));
  };
  // A local down finishes before the handler returns, as before. A remote down awaits the remote stop first.
  const handlers = Object.fromEntries(['SIGINT', 'SIGTERM'].map(sig => [sig, () => {
    const finish = () => { writeUsage(); io.exit(sig === 'SIGINT' ? 130 : 143); };
    const pending = down();
    if (host) return pending.then(finish, finish);
    finish();
    return pending;
  }]));
  for (const [sig, h] of Object.entries(handlers)) io.signals.on(sig, h);

  let home = null;
  let code = 0;
  try {
    // (1) and (2): sandbox up and the prompt, in one uv run.
    upDone = true;
    let info = null;
    let up;
    if (host) {
      up = await io.remoteUp(remoteSandboxArgv({ host, job: name, task, ttl: REMOTE_TTL_S }));
      remote = up;
      if (up.url && up.task && typeof up.task.prompt === 'string') {
        info = { prompt: up.task.prompt, server: remoteMcpServerJson(up.url) };
        log(`remote sandbox up: ${name} on ${host} for ${task} (${template}) at ${up.url}`);
      }
    } else {
      up = await io.sandboxUp({ task, name, holdoutManifest: split === 'holdout' ? args.holdoutManifest : null, unit: args.unit, env: wslEnv, ...(args.manifest ? { manifest: args.manifest } : {}) });
      if (up.code === 0) {
        try { info = lastJson(up.stdout); } catch { info = null; }
      }
      if (info) {
        info.server = mcpServerJson(info.mcp_command);
        log(`sandbox up: ${name} for ${task} (${template})`);
      }
    }
    if (!info) {
      log(`sandbox up failed (exit ${up.code}): ${(up.stderr || up.stdout || '').trim().slice(-1500)}`);
      log('the attempt never reached the model, so it skips the solve and the grade');
      code = INFRA_EXIT;
    } else {
      const promptFile = path.join(kept, 'prompt.txt');
      fs.writeFileSync(promptFile, info.prompt + '\n');

      // (3): the runner, with the one judgec server.
      const env = { ...process.env, CHECK_MODE: 'inline', MAX_TURNS: '60', CLAUDE_BIN: claudeBin, RAW_DIR: fwd(rawDir),
        MCP_SERVER_JSON: JSON.stringify(info.server) };
      if (args.replay) {
        home = replayHome();
        Object.assign(env, { HOME: fwd(home), JUDGE_C_REPLAY_MODE: args.replay, JUDGE_C_REPLAY_TEMPLATE: template });
      }
      runnerT0 = Date.now();
      const runner = await io.runner([fwd(path.join(HERE, 'claude_mcp_runner.sh')), args.model, fwd(promptFile), fwd(dir)], { env });
      runnerMs = Date.now() - runnerT0;
      if ((runner.stderr || '').trim()) log(`runner stderr: ${runner.stderr.trim().slice(-1500)}`);

      fs.mkdirSync(dir, { recursive: true });
      const auditPath = path.join(dir, 'audit.txt');
      const audit = fs.existsSync(auditPath) ? fs.readFileSync(auditPath, 'utf8') : '';
      if (RUNNER_INFRA_EXITS.has(runner.code)) {
        code = INFRA_EXIT;
        fs.writeFileSync(auditPath, markAudit(`${audit}VOID: infra: the runner exited ${runner.code}, so the attempt never reached the model\n`));
        log(`runner exit ${runner.code}: the attempt never reached the model, so it skips the grade`);
      } else {
        code = runner.code;
        const fails = audit.split(/\r?\n/).filter(l => l.startsWith('FAIL'));
        // (4): the server's own call log, then the cross-check against the transcript count.
        const callLog = host ? await io.remoteExec(['calls', '--job', name, '--host', host]) : await io.callLog(name);
        const logText = callLog.code === 0 ? callLog.stdout : '';
        fs.writeFileSync(path.join(dir, 'tools.jsonl'), markJson({ server_log: CALL_LOG, calls: countLogCalls(logText) }) + logText.split(/\r?\n/).filter(l => l.trim()).map(l => l + '\n').join(''));
        const logged = countLogCalls(logText);
        const seen = toolCallsFromAudit(audit);
        let extra = `server log calls: ${logged}\n`;
        if (seen !== logged) {
          const what = `the server logged ${logged} calls, and the transcript shows ${seen ?? 'no count of'} calls`;
          if (fails.length) extra += `note: ${what}\n`;
          else {
            extra += `VOID: ${what}\n`;
            if (code === 0) code = 2;
          }
        }
        fs.writeFileSync(auditPath, markAudit(audit + extra));
        const initPath = path.join(dir, 'init-event.json');
        if (fs.existsSync(initPath)) fs.writeFileSync(initPath, markJson(JSON.parse(fs.readFileSync(initPath, 'utf8'))));

        // (5): the grade. A FAIL line forces score 0 and keeps the grader's value beside it.
        const grade = host ? await io.remoteExec(['grade', '--job', name, '--host', host, '--task', task]) : await io.grade({ name, env: wslEnv });
        if (grade.code !== 0) {
          log(`sandbox grade failed (exit ${grade.code}): ${(grade.stderr || '').trim().slice(-1500)}`);
          code = 1;
        } else {
          const line = grade.stdout.trim().split(/\r?\n/).at(-1);
          const graded = JSON.parse(line);
          if (fails.length) {
            fs.writeFileSync(path.join(dir, 'score.json'), markJson({ ...graded, score: 0, grader_score: graded.score }));
            log(`score: 0.0 (${fails.length} FAIL lines force 0; grader score ${fmtScore(graded.score)})`);
          } else {
            fs.writeFileSync(path.join(dir, 'score.json'), markJson(line));
            log(`score: ${fmtScore(graded.score)}`);
          }
        }
      }
    }
  } finally {
    // (6): always remove the container, then write the spend.
    await down();
    writeUsage();
    for (const [sig, h] of Object.entries(handlers)) io.signals.off(sig, h);
    if (home) fs.rmSync(home, { recursive: true, force: true });
  }

  for (const f of ['audit.txt', 'usage.json']) {
    const file = path.join(dir, f);
    if (!fs.existsSync(file)) continue;
    log(`--- ${f}`);
    log(fs.readFileSync(file, 'utf8').trimEnd());
  }
  if (fs.existsSync(dir)) {
    log('--- trace files');
    for (const f of fs.readdirSync(dir).sort()) log(fwd(path.relative(REPO, path.join(dir, f))));
  }
  log('raw transcript: kept in RAW_DIR outside the repo');
  return code;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  Promise.resolve().then(() => runRollout(parseArgs(process.argv.slice(2))))
    .then(code => process.exit(code), err => { console.error(`run_one: ${err.message}`); process.exit(1); });
}
