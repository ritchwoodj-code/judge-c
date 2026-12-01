#!/usr/bin/env node
// Runs a plan of Judge-C rollouts on the claude and openai harnesses, resumably, then rebuilds costs.csv.
//
// Usage: node runners/eval_driver.mjs --plan <plan.json> [--dry-run] [--list] [--fresh] [--unit <label>] [--concurrency N]
//
// A plan is {id, out_root, pricing, rollouts, tasks:[ids], models:[{key, harness, model_id, base_url, api_key_env}],
// holdout_manifest?, mem_min_gib?, manifest?}. manifest is a repo-relative csv of public tasks that replaces
// evals/task-manifest.csv for the plan, such as the v2 spike's evals/v2/task-manifest.csv. A manifest plan runs on
// the claude harness only, with local sandboxes. Traces go to <out_root>/<id>/<key>/<task>/<rollout>/, and the
// queue state goes to <out_root>/<id>/status.json.
// A rollout is done only when its folder holds done.json. The driver writes that marker after a clean exit whose
// trace is complete: score.json, usage.json with every token count set, the planned task id, and no VOID line.
// A rerun skips done rollouts and gives every other one up to 3 attempts in total, kept across reruns.
// An infra try never reached the model: run_one exits INFRA_EXIT (10) when sandbox up fails or the CLI dies
// before any event, and the openai harness gives the same when the api key variable is unset or vf-run wrote
// no trace. An infra try uses no attempt. Each run allows INFRA_TRIES of them per rollout, and the rollout then
// ends void_infra, which a rerun without --fresh queues again while done rollouts stay untouched.
// Only harness faults are VOID. A model fault, like a malformed function call, is graded as a FAIL at score 0.
// Before every attempt the driver moves the folder's usage.json and audit.txt to <rollout>/attempts/<n>/ and
// clears the rest, so costs.csv still sums the spend of every VOID, failed or rate-limited try.
//
// A rate-limited try uses no attempt. Every slot pauses for the reset time or a backoff that doubles from
// rateFloorMs, whichever is later. The run stops on the 6th rate limit for one key, after 5 requeues, or once
// the pauses reach 6 h in total, and main then exits 1 with the cap text in the log.
//
// A holdout task, by the split column of evals/task-manifest.csv, needs holdout_manifest: an absolute path to a
// file inside judge-c-private. Its out_root must also sit inside judge-c-private, outside the public repo, and
// only the claude harness runs it, with run_one's --holdout-manifest. A plan with a holdout task logs counts
// only: no rollout key, task id, score or stderr tail reaches the console.
// costs.csv goes to <out_root>/<id>/costs.csv, and each row takes its unit from that rollout's own record.
//
// The claude harness runs runners/run_one.mjs. The openai harness runs vf-run in WSL with the null harness and
// the docker runtime, one task per call, and converts its traces.jsonl line into the same trace files.
// The driver passes the api key to vf-run by its variable name only, and it never prints a key value.
// --dry-run allows only the stub models. --list prints the plan and exits with no side effects.
// Each start waits while WSL MemAvailable is under 2.5 GiB. A dry-run plan may set mem_min_gib to lower that
// floor to 2.25 GiB or more, which still clears the 2 GiB container cap. A real run refuses the field.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkPrice, hasNullUsage, readUsage, templateOf, writeCostsWith } from './costs.mjs';
import { INFRA_EXIT, MARKER, markAudit, markJson, toWsl, wipeRollout } from './run_one.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..');
const PRIVATE_ROOT = path.resolve(REPO, '..', 'judge-c-private');
const MANIFEST = path.join(REPO, 'evals', 'task-manifest.csv');
const SAFE = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,40}$/;
const TASK = /^[A-Za-z0-9_-]{1,40}$/;
const UNIT = /^[A-Za-z0-9_-]{1,40}$/;
const ENV_NAME = /^[A-Za-z_][A-Za-z0-9_]{0,60}$/;
export const STUB_MODELS = new Set(['stub-oracle', 'stub-noop', 'stub/scripted']);
const REPLAY = { 'stub-oracle': 'oracle', 'stub-noop': 'noop' };
const STUB_KEY_VALUE = 'local-stub-no-secret';
export const MAX_ATTEMPTS = 3;
export const RATE_REQUEUES = 5;
export const INFRA_TRIES = 3;
// The run_one stages add up to 4680 s, so the driver allows 5400 s per rollout.
export const CLAUDE_ROLLOUT_TIMEOUT_MS = 5400e3;
export const DONE_FILE = 'done.json';
const GIB = 1024 ** 3;
export const GUARDS = { memMinGib: 2.5, diskWaitGb: 5, diskStopGb: 3 };
// A dry-run plan may lower the MemAvailable floor with mem_min_gib, but never under this value.
export const DRY_MEM_FLOOR_GIB = 2.25;

export function parseArgs(argv) {
  const a = { plan: null, dryRun: false, list: false, fresh: false, unit: null, concurrency: 1 };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    if (flag === '--dry-run') { a.dryRun = true; continue; }
    if (flag === '--list') { a.list = true; continue; }
    if (flag === '--fresh') { a.fresh = true; continue; }
    if (!['--plan', '--unit', '--concurrency'].includes(flag)) throw new Error(`unknown flag ${flag}`);
    const value = argv[i + 1];
    if (value === undefined || value.startsWith('--')) throw new Error(`${flag} needs a value`);
    i += 1;
    if (flag === '--plan') a.plan = value;
    if (flag === '--unit') a.unit = value;
    if (flag === '--concurrency') {
      if (!/^[1-9][0-9]?$/.test(value)) throw new Error(`--concurrency must be a whole number from 1 to 99, got ${value}`);
      a.concurrency = Number(value);
    }
  }
  if (!a.plan) throw new Error('--plan is required');
  if (a.unit !== null && !UNIT.test(a.unit)) throw new Error(`--unit must be letters, digits, _ or -, got ${a.unit}`);
  return a;
}

// True when child is parent or sits under it. Windows paths compare without case.
export function insideDir(child, parent) {
  let c = path.resolve(child);
  let p = path.resolve(parent);
  if (process.platform === 'win32') { c = c.toLowerCase(); p = p.toLowerCase(); }
  const rel = path.relative(p, c);
  return rel === '' || (rel.split(path.sep)[0] !== '..' && !path.isAbsolute(rel));
}

// The split of every task id in the public manifest, read from its header-named split column.
export function manifestSplits(csvText) {
  const [head, ...rows] = csvText.split(/\r?\n/).filter(l => l.trim());
  const keys = head.split(',');
  const id = keys.indexOf('task_id');
  const split = keys.indexOf('split');
  if (id < 0 || split < 0) throw new Error('evals/task-manifest.csv needs task_id and split columns');
  return new Map(rows.map(row => row.split(',')).map(c => [c[id], c[split]]));
}

// Checks the whole plan before any side effect. Every refusal is one line naming its reason.
export function loadPlan(raw, pricing, { dryRun = false, manifestCsv = null, repo = REPO, privateRoot = PRIVATE_ROOT } = {}) {
  if (!raw || typeof raw !== 'object') throw new Error('the plan must be a JSON object');
  if (!SAFE.test(String(raw.id))) throw new Error(`plan id must match ${SAFE}, got ${raw.id}`);
  if (typeof raw.out_root !== 'string' || !raw.out_root) throw new Error('plan out_root must be a path');
  if (!Number.isInteger(raw.rollouts) || raw.rollouts < 1 || raw.rollouts > 99) throw new Error(`plan rollouts must be a whole number from 1 to 99, got ${raw.rollouts}`);
  if (!Array.isArray(raw.tasks) || !raw.tasks.length) throw new Error('plan tasks must be a non-empty list');
  for (const t of raw.tasks) if (!TASK.test(String(t))) throw new Error(`task id ${t} must be letters, digits, _ or -`);
  if (new Set(raw.tasks).size !== raw.tasks.length) throw new Error('plan tasks list a task twice');
  if (!Array.isArray(raw.models) || !raw.models.length) throw new Error('plan models must be a non-empty list');
  const keys = new Set();
  const models = raw.models.map(m => {
    const key = m?.key;
    if (!SAFE.test(String(key))) throw new Error(`model key must match ${SAFE}, got ${key}`);
    if (keys.has(key)) throw new Error(`model key ${key} appears twice`);
    keys.add(key);
    if (m.model_id === null || m.model_id === undefined || m.model_id === '') throw new Error(`model_id is null or empty for ${key}`);
    if (typeof m.model_id !== 'string') throw new Error(`model_id must be a string for ${key}`);
    if (!pricing || !pricing[key]) throw new Error(`the pricing file has no entry for ${key}`);
    checkPrice(key, pricing[key]);
    if (dryRun && !STUB_MODELS.has(m.model_id)) throw new Error(`--dry-run allows only stub models, and ${key} uses ${m.model_id}`);
    if (m.harness === 'claude') {
      if (key !== m.model_id) throw new Error(`claude-harness key ${key} must equal its model_id ${m.model_id}, since run_one names the trace folder by model`);
      return { key, harness: 'claude', model_id: m.model_id, replay: REPLAY[m.model_id] ?? null };
    }
    if (m.harness === 'openai') {
      if (!m.api_key_env) throw new Error(`openai model ${key} has no api_key_env`);
      if (!ENV_NAME.test(m.api_key_env)) throw new Error(`api_key_env for ${key} must be an environment variable name`);
      if (typeof m.base_url !== 'string' || !m.base_url) throw new Error(`openai model ${key} has no base_url`);
      const stub = m.base_url === 'stub';
      if (stub && m.model_id !== 'stub/scripted') throw new Error(`base_url stub serves only stub/scripted, and ${key} uses ${m.model_id}`);
      if (!stub && !/^https?:\/\//.test(m.base_url)) throw new Error(`base_url for ${key} must start with http:// or https://`);
      return { key, harness: 'openai', model_id: m.model_id, base_url: m.base_url, api_key_env: m.api_key_env, stub };
    }
    throw new Error(`unknown harness ${m.harness} for ${key}; use claude or openai`);
  });
  let memMinGib = null;
  if (raw.mem_min_gib !== undefined) {
    if (!dryRun) throw new Error('mem_min_gib is allowed only with --dry-run, since a real run keeps the 2.5 GiB guard');
    const v = raw.mem_min_gib;
    if (typeof v !== 'number' || !Number.isFinite(v) || v < DRY_MEM_FLOOR_GIB) throw new Error(`mem_min_gib must be a number from ${DRY_MEM_FLOOR_GIB}, got ${v}`);
    memMinGib = v;
  }
  const outRoot = path.resolve(raw.out_root);
  const root = path.resolve(outRoot, raw.id);
  // V2-06: an optional repo-relative manifest names tasks outside the frozen v1 manifest, such as the v2 spike.
  let manifest = null;
  if (raw.manifest !== undefined) {
    const rel = String(raw.manifest);
    const abs = path.resolve(repo, rel);
    if (!rel.endsWith('.csv') || path.isAbsolute(rel) || !insideDir(abs, repo)) throw new Error(`plan manifest must be a csv inside the repo, got ${rel}`);
    if (raw.sandbox_host !== undefined) throw new Error('a manifest plan runs its sandboxes locally, so it takes no sandbox_host');
    const openai = models.find(m => m.harness === 'openai');
    if (openai) throw new Error(`a manifest plan can't use the openai harness of ${openai.key}, since vf-run loads only the v1 manifest`);
    manifest = abs;
  }
  const manifestName = manifest ? String(raw.manifest).replace(/\\/g, '/') : 'evals/task-manifest.csv';
  const splits = manifestSplits(manifest ? fs.readFileSync(manifest, 'utf8') : manifestCsv ?? fs.readFileSync(MANIFEST, 'utf8'));
  for (const t of raw.tasks) if (!splits.has(t)) throw new Error(`unknown task ${t}: ${manifestName} has no row for it`);
  if (manifest) {
    for (const t of raw.tasks) if (splits.get(t) !== 'public') throw new Error(`plan manifest task ${t} is holdout; a manifest plan runs public tasks only`);
  }
  const holdout = new Set(raw.tasks.filter(t => splits.get(t) === 'holdout'));
  let holdoutManifest = null;
  if (holdout.size) {
    const first = [...holdout][0];
    const hm = raw.holdout_manifest;
    if (typeof hm !== 'string' || !hm) throw new Error(`holdout task ${first} needs holdout_manifest, an absolute path to its seed file in judge-c-private`);
    if (!path.isAbsolute(hm)) throw new Error(`holdout_manifest must be an absolute path, got ${hm}`);
    if (!insideDir(hm, privateRoot)) throw new Error(`holdout_manifest must sit inside ${privateRoot}, got ${hm}`);
    if (!fs.statSync(hm, { throwIfNoEntry: false })?.isFile()) throw new Error(`holdout_manifest is not a file: ${hm}`);
    if (insideDir(outRoot, repo)) throw new Error(`holdout tasks need an out_root outside the public repo, and ${outRoot} is inside ${repo}`);
    if (!insideDir(outRoot, privateRoot)) throw new Error(`holdout tasks need an out_root inside ${privateRoot}, got ${outRoot}`);
    const openai = models.find(m => m.harness === 'openai');
    if (openai) throw new Error(`holdout task ${first} can't run on the openai harness of ${openai.key}, since vf-run loads only the public taskset`);
    holdoutManifest = path.resolve(hm);
  }
  const prices = Object.fromEntries(models.map(m => [m.key, pricing[m.key]]));
  // R44: an optional ssh host alias that runs public sandboxes remotely (run_one --sandbox-host); holdout never goes.
  const sandboxHost = raw.sandbox_host ?? null;
  if (sandboxHost !== null && !/^[A-Za-z0-9][A-Za-z0-9_.@-]*$/.test(String(sandboxHost))) throw new Error(`plan sandbox_host must be a plain ssh host alias, got ${sandboxHost}`);
  return { id: raw.id, outRoot, root, rollouts: raw.rollouts, tasks: [...raw.tasks], models, pricing: prices, holdout, holdoutManifest, memMinGib, sandboxHost, manifest };
}

export function expand(plan) {
  const items = [];
  for (const model of plan.models) {
    for (const task of plan.tasks) {
      for (let idx = 1; idx <= plan.rollouts; idx += 1) {
        const held = Boolean(plan.holdout?.has(task));
        items.push({ key: `${model.key}/${task}/${idx}`, model, task, idx, template: templateOf(task), holdout: held, holdoutManifest: held ? plan.holdoutManifest : null });
      }
    }
  }
  return items;
}

export const rolloutDir = (plan, item) => path.join(plan.root, item.model.key, item.task, String(item.idx));

// The only done test: the marker the driver writes on the success branch.
export const isDone = dir => fs.existsSync(path.join(dir, DONE_FILE));

// Why a rollout folder can't be marked done: VOID lines, missing files, null usage or a foreign task id.
export function incompleteReasons(dir, item) {
  const out = [];
  const audit = path.join(dir, 'audit.txt');
  if (fs.existsSync(audit)) out.push(...fs.readFileSync(audit, 'utf8').split(/\r?\n/).filter(l => l.startsWith('VOID')));
  const missing = ['score.json', 'usage.json'].filter(f => !fs.existsSync(path.join(dir, f)));
  if (missing.length) out.push(`missing ${missing.join(' and ')}`);
  if (!missing.includes('usage.json')) {
    let usage = null;
    try { usage = readUsage(path.join(dir, 'usage.json')); } catch { usage = null; }
    if (hasNullUsage(usage)) out.push('usage.json has null usage');
  }
  if (!missing.includes('score.json')) {
    let score = null;
    try { score = JSON.parse(fs.readFileSync(path.join(dir, 'score.json'), 'utf8')); } catch { score = null; }
    if (!score) out.push('score.json is not JSON');
    else if (typeof score.task_id === 'string' && item?.task && score.task_id !== item.task) out.push(`score.json names task ${score.task_id}, not ${item.task}`);
  }
  return out;
}

export const traceComplete = (dir, item) => incompleteReasons(dir, item).length === 0;

export function readScore(dir) {
  const f = path.join(dir, 'score.json');
  if (!fs.existsSync(f)) return null;
  try { return JSON.parse(fs.readFileSync(f, 'utf8')).score ?? null; } catch { return null; }
}

const statusFile = plan => path.join(plan.root, 'status.json');

export function readStatus(plan) {
  const f = statusFile(plan);
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {};
}

function saveStatus(plan, status) {
  fs.mkdirSync(plan.root, { recursive: true });
  const tmp = `${statusFile(plan)}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(status, null, 2) + '\n');
  fs.renameSync(tmp, statusFile(plan));
}

// The state of each key on disk, read only: done, failed (3 attempts used), void_infra or pending.
export function planState(plan, status = readStatus(plan)) {
  return expand(plan).map(item => {
    const s = status[item.key] ?? {};
    const attempts = s.attempts ?? 0;
    let state = 'pending';
    if (isDone(rolloutDir(plan, item))) state = 'done';
    else if (s.state === 'failed' && attempts >= MAX_ATTEMPTS) state = 'failed';
    else if (s.state === 'void_infra') state = 'void_infra';
    return { item, state, attempts };
  });
}

const fmtScore = s => (s === null || s === undefined ? 'none' : Number.isInteger(s) ? s.toFixed(1) : String(s));

// runPlan runs the queue on a pool of slots. Every outside effect goes through deps, so tests inject fakes.
export async function runPlan(plan, deps) {
  const d = {
    unit: 'judge-c-eval', concurrency: 1, log: console.log, now: Date.now,
    sleep: ms => new Promise(r => setTimeout(r, ms)),
    pollMs: 30e3, settleMs: 20e3, rateFloorMs: 60e3, rateCapMs: 6 * 3600e3, rateTotalCapMs: 6 * 3600e3,
    shouldStop: () => false, sweepRollout: async () => {}, sweepUnit: async () => ({ label: 0, vf: 0 }),
    memAvailableGb: async () => null, diskFreeGb: async () => Infinity,
    ...deps,
  };
  const log = d.log;
  // A holdout plan logs counts only, so every line that names a rollout key goes through keyLog.
  const quiet = Boolean(plan.holdout?.size);
  const keyLog = quiet ? () => {} : log;
  const status = readStatus(plan);
  const items = expand(plan);
  const queue = [];
  let skipped = 0;
  let failed = 0;
  for (const { item, state, attempts } of planState(plan, status)) {
    const base = { harness: item.model.harness, template: item.template, unit: status[item.key]?.unit ?? d.unit };
    if (state === 'done') {
      skipped += 1;
      status[item.key] = { ...status[item.key], ...base, state: 'done', attempts: Math.max(attempts, 1), score: readScore(rolloutDir(plan, item)) };
    } else if (state === 'failed') {
      skipped += 1;
      failed += 1;
    } else {
      queue.push(item);
      status[item.key] = { ...base, last_error: null, score: null, ...status[item.key], state: 'pending', attempts };
    }
  }
  saveStatus(plan, status);
  log(`queue: ${queue.length} to run, ${skipped} skipped (${skipped - failed} done, ${failed} failed after ${MAX_ATTEMPTS} attempts), ${items.length} planned`);

  const started = new Set();
  let attemptsRun = 0;
  let infraRun = 0;
  const infraTries = {};
  let rateLimits = 0;
  let pauseTotalMs = 0;
  let rateCapped = false;
  const rateCounts = {};
  let busy = 0;
  let pausedUntil = 0;
  let lastStart = -Infinity;
  let stopped = false;
  let waiters = [];
  const changed = () => new Promise(r => { waiters.push(r); });
  const notify = () => { const w = waiters; waiters = []; for (const r of w) r(); };
  let gateLock = Promise.resolve();

  const stopNow = () => stopped || (d.shouldStop() && (stopped = true));

  // Waits until a new rollout may start. One slot runs the gate at a time, so two slots can't both
  // read the same MemAvailable and start together.
  const memFloor = plan.memMinGib ?? GUARDS.memMinGib;
  if (plan.memMinGib !== null && plan.memMinGib !== undefined) log(`guard: WSL MemAvailable floor is ${memFloor} GiB, set by the dry-run plan`);
  async function gate() {
    for (;;) {
      if (stopNow()) return false;
      const t = d.now();
      if (pausedUntil > t) { await d.sleep(Math.min(pausedUntil - t, d.pollMs)); continue; }
      if (busy > 0 && t - lastStart < d.settleMs) { await d.sleep(Math.min(d.settleMs - (t - lastStart), d.pollMs)); continue; }
      const disk = await d.diskFreeGb();
      if (disk < GUARDS.diskStopGb) {
        log(`stopping: ${disk.toFixed(2)} GB free is under ${GUARDS.diskStopGb} GB, so no new rollout starts`);
        stopped = true;
        return false;
      }
      if (disk < GUARDS.diskWaitGb) {
        log(`waiting: ${disk.toFixed(2)} GB free is under ${GUARDS.diskWaitGb} GB`);
        await d.sleep(d.pollMs);
        continue;
      }
      const mem = await d.memAvailableGb();
      if (mem === null) {
        log('guard: the WSL MemAvailable probe gave no reading, so the start goes ahead');
      } else if (mem < memFloor) {
        log(`waiting: WSL MemAvailable ${mem.toFixed(2)} GiB is under ${memFloor} GiB`);
        await d.sleep(d.pollMs);
        continue;
      }
      if (stopNow()) return false;
      if (pausedUntil > d.now()) continue;
      return true;
    }
  }

  async function sweepAll() {
    const c = await d.sweepUnit();
    log(`leftover containers: label judge-c-unit=${d.unit}: ${c.label}, name prefix vf-: ${c.vf}`);
  }

  async function runOne(item) {
    const dir = rolloutDir(plan, item);
    const s = status[item.key];
    keyLog(`start ${item.key} (${item.model.harness}), attempt ${s.attempts + 1} of ${MAX_ATTEMPTS}`);
    started.add(item.key);
    const archived = wipeRollout(dir);
    if (archived !== null) keyLog(`archived the earlier files of ${item.key} to attempts/${archived}`);
    let r;
    try {
      r = await d.exec(item, { dir, root: plan.root, unit: d.unit, fresh: true, attempt: s.attempts + 1, now: d.now, sandboxHost: plan.sandboxHost, manifest: plan.manifest });
    } catch (err) {
      r = { code: 1, error: err.message };
    }
    try { await d.sweepRollout(item, r); } catch (err) { keyLog(`sweep for ${item.key} failed: ${err.message}`); }
    if (r.rateLimit && !traceComplete(dir, item)) {
      rateLimits += 1;
      const count = (rateCounts[item.key] ?? 0) + 1;
      rateCounts[item.key] = count;
      const capStop = text => {
        rateCapped = true;
        stopped = true;
        Object.assign(s, { state: 'pending', last_error: text, unit: d.unit });
        log(`stopping: ${quiet ? 'the rate-limit cap stopped a holdout run' : text}`);
      };
      if (count > RATE_REQUEUES) {
        capStop(`rate-limit cap: ${item.key} hit a rate limit ${count} times after ${RATE_REQUEUES} requeues`);
        return;
      }
      const now = d.now();
      const wait = Math.min(Math.max((Number(r.rateLimit.resetAt) || 0) - now, d.rateFloorMs * 2 ** (count - 1)), d.rateCapMs);
      pauseTotalMs += wait;
      if (pauseTotalMs >= d.rateTotalCapMs) {
        capStop(`rate-limit cap: rate-limit pauses reached ${d.rateTotalCapMs / 3600e3} h in total, the last on ${item.key}`);
        return;
      }
      pausedUntil = Math.max(pausedUntil, now + wait);
      queue.unshift(item);
      log(`rate limit ${count} of ${RATE_REQUEUES + 1} on ${quiet ? 'a holdout rollout' : item.key}: every slot pauses until ${new Date(pausedUntil).toISOString()}, and the key goes back to the front with no attempt used`);
      return;
    }
    if (r.code === INFRA_EXIT) {
      infraRun += 1;
      const tries = (infraTries[item.key] ?? 0) + 1;
      infraTries[item.key] = tries;
      const reason = [`infra exit ${r.code}`, r.error ?? null].filter(Boolean).join('; ');
      Object.assign(s, { last_error: reason, score: null, unit: d.unit });
      if (tries >= INFRA_TRIES) {
        s.state = 'void_infra';
        keyLog(`void_infra ${item.key} after ${tries} infra tries, with no attempt used: ${reason}`);
      } else {
        s.state = 'retry';
        queue.unshift(item);
        keyLog(`infra retry ${item.key}: try ${tries} of ${INFRA_TRIES} never reached the model (${reason}), so it used no attempt`);
      }
      return;
    }
    attemptsRun += 1;
    s.attempts += 1;
    const reasons = incompleteReasons(dir, item);
    if (r.code === 0 && !reasons.length) {
      fs.writeFileSync(path.join(dir, DONE_FILE), markJson({ key: item.key, attempt: s.attempts, unit: d.unit }));
      Object.assign(s, { state: 'done', last_error: null, score: readScore(dir), unit: d.unit });
      keyLog(`done ${item.key}: score ${fmtScore(s.score)}`);
    } else {
      const reason = r.code === 0
        ? `incomplete trace: ${reasons.join('; ')}`
        : [`exit ${r.code}`, r.error ?? null, reasons.join('; ') || null].filter(Boolean).join('; ');
      Object.assign(s, { last_error: reason, score: null, unit: d.unit });
      if (s.attempts >= MAX_ATTEMPTS) {
        s.state = 'failed';
        failed += 1;
        keyLog(`failed ${item.key} after ${s.attempts} attempts: ${reason}`);
      } else {
        s.state = 'retry';
        queue.unshift(item);
        keyLog(`retry ${item.key}: attempt ${s.attempts} ended with ${reason}`);
      }
    }
  }

  async function slot() {
    for (;;) {
      if (stopNow()) return;
      if (!queue.length) {
        if (!busy) return;
        await changed();
        continue;
      }
      const go = await (gateLock = gateLock.then(gate));
      if (!go) return;
      // Another slot may have hit a rate limit while this one left the gate, so the check repeats here,
      // in the same tick as the start.
      if (pausedUntil > d.now()) continue;
      const item = queue.shift();
      if (!item) continue;
      busy += 1;
      lastStart = d.now();
      try {
        await runOne(item);
      } finally {
        busy -= 1;
        saveStatus(plan, status);
        if (!busy) await sweepAll();
        notify();
      }
    }
  }

  await Promise.all(Array.from({ length: d.concurrency }, slot));
  notify();
  await sweepAll();
  saveStatus(plan, status);

  const done = items.filter(i => isDone(rolloutDir(plan, i))).length;
  const voidInfra = items.filter(i => status[i.key]?.state === 'void_infra' && !isDone(rolloutDir(plan, i))).length;
  if (infraRun) log(`infra tries: ${infraRun}, none of which used an attempt`);
  if (voidInfra) log(`void_infra: ${voidInfra} rollouts never reached the model in ${INFRA_TRIES} infra tries; a rerun without --fresh retries them`);
  log(`rollouts run: ${started.size}, attempts run: ${attemptsRun}, rate-limited tries: ${rateLimits}, skipped: ${skipped}, failed: ${failed}, done: ${done}/${items.length}`);
  if (!quiet) {
    for (const model of plan.models) {
      const scores = items.filter(i => i.model === model).map(i => `${i.task}/${i.idx}=${fmtScore(readScore(rolloutDir(plan, i)))}`);
      log(`scores ${model.key} (${model.harness} harness): ${scores.join(' ')}`);
    }
  }
  // Each plan keeps its own costs.csv, so plans that share out_root never erase each other's rows.
  const costsCsv = path.join(plan.root, 'costs.csv');
  const { rows, unpriced } = writeCostsWith(plan.root, plan.pricing, costsCsv, { unit: d.unit });
  log(`costs: wrote ${rows.length} rows to ${path.relative(process.cwd(), costsCsv).replace(/\\/g, '/')}${unpriced ? `, with ${unpriced} unpriced attempts counted as 0` : ''}`);
  return { ran: started.size, attempts: attemptsRun, infraTries: infraRun, voidInfra, skipped, failed, done, total: items.length, rateLimits, stopped, rateCapped };
}

// ---------- the real process and container effects ----------

const shq = s => `'${String(s).replace(/'/g, `'"'"'`)}'`;

function run(cmd, args, { env = process.env, timeoutMs = 600e3, onLine = null, input = null } = {}) {
  return new Promise(resolve => {
    const child = spawn(cmd, args, { env, stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
    let stdout = '';
    let stderr = '';
    let partial = '';
    const timer = setTimeout(() => child.kill(), timeoutMs);
    child.stdout.on('data', chunk => {
      stdout += chunk;
      if (!onLine) return;
      partial += chunk;
      const lines = partial.split(/\r?\n/);
      partial = lines.pop();
      for (const l of lines) onLine(l);
    });
    child.stderr.on('data', chunk => { stderr += chunk; });
    child.on('error', err => { stderr += String(err); });
    child.on('close', code => {
      clearTimeout(timer);
      if (onLine && partial) onLine(partial);
      resolve({ code: code ?? 1, stdout, stderr });
    });
    child.stdin.end(input ?? undefined);
  });
}

const wsl = (args, opts) => run('wsl', ['-d', 'Ubuntu', '-e', ...args], opts);
const wslBash = (script, opts) => wsl(['bash', '-lc', script], opts);

export function parseMemAvailable(text) {
  const m = /^MemAvailable:\s+(\d+)\s+kB/m.exec(text);
  return m ? (Number(m[1]) * 1024) / GIB : null;
}

async function memAvailableGb() {
  const r = await wsl(['cat', '/proc/meminfo'], { timeoutMs: 60e3 });
  return r.code === 0 ? parseMemAvailable(r.stdout) : null;
}

async function diskFreeGb() {
  const s = fs.statfsSync(REPO);
  return (s.bavail * s.bsize) / GIB;
}

async function dockerIds(filter) {
  const r = await wsl(['docker', 'ps', '-aq', '--filter', filter], { timeoutMs: 60e3 });
  return r.code === 0 ? r.stdout.split(/\s+/).filter(Boolean) : [];
}

async function dockerRemove(ids) {
  if (ids.length) await wsl(['docker', 'rm', '-f', ...ids], { timeoutMs: 120e3 });
}

export const rolloutLabel = item => item.key.replace(/\//g, '.');

async function sweepRollout(item, result) {
  const filters = [`label=judge-c-rollout=${rolloutLabel(item)}`];
  if (result?.sandbox) filters.push(`label=judge-c-sandbox=${result.sandbox}`);
  for (const f of filters) await dockerRemove(await dockerIds(f));
}

function makeSweepUnit(unit, log) {
  return async () => {
    const labelled = await dockerIds(`label=judge-c-unit=${unit}`);
    const vf = await dockerIds('name=^vf-');
    if (labelled.length) {
      await dockerRemove(labelled);
      log(`removed ${labelled.length} leftover containers with label judge-c-unit=${unit}`);
    }
    return { label: labelled.length, vf: vf.length };
  };
}

const keptRoot = () => path.join(os.homedir(), '.claude-judge-c-runner', 'kept');

// Finds a refused-request rate-limit event in a claude stream-json transcript, or an is_error result whose text
// names a usage or rate limit. Returns its reset in ms, 0 when unknown, or null.
const LIMIT_TEXT = /\b(usage|rate) limit\b/i;
export function rateLimitFromTranscript(text) {
  for (const line of text.split(/\r?\n/)) {
    if (!line.includes('rate_limit_event') && !line.includes('is_error')) continue;
    let ev;
    try { ev = JSON.parse(line); } catch { continue; }
    if (ev?.type === 'result' && ev.is_error === true && LIMIT_TEXT.test(String(ev.result ?? ''))) return { resetAt: 0 };
    const info = ev?.rate_limit_info;
    if (ev?.type !== 'rate_limit_event' || !info) continue;
    if (info.status === 'allowed' || info.status === 'allowed_warning') continue;
    return { resetAt: typeof info.resetsAt === 'number' ? info.resetsAt * 1000 : 0 };
  }
  return null;
}

// The run_one.mjs argv for one claude rollout. A holdout item adds --holdout-manifest with its absolute path, and a
// manifest plan adds --manifest with the absolute path of its manifest.
export function runOneArgs(item, ctx) {
  const m = item.model;
  const args = [path.join(HERE, 'run_one.mjs'), '--model', m.model_id, '--task', item.task, '--rollout', String(item.idx),
    '--out', ctx.root, '--unit', ctx.unit, '--fresh'];
  if (m.replay) args.push('--replay', m.replay, '--claude-bin', path.join(HERE, 'test', 'replay_claude.mjs'));
  if (item.holdout) args.push('--holdout-manifest', item.holdoutManifest);
  else if (ctx.sandboxHost) args.push('--sandbox-host', ctx.sandboxHost);
  if (ctx.manifest) args.push('--manifest', ctx.manifest);
  return args;
}

function claudeExec(log, io, quiet = false) {
  const kept = () => io.keptRoot();
  const listed = () => (fs.existsSync(kept()) ? fs.readdirSync(kept()) : []);
  return async (item, ctx) => {
    const m = item.model;
    const args = runOneArgs(item, ctx);
    const before = new Set(listed());
    let sandbox = null;
    const r = await io.run(process.execPath, args, {
      timeoutMs: CLAUDE_ROLLOUT_TIMEOUT_MS,
      onLine: l => {
        const up = /^sandbox up: (\S+)/.exec(l);
        if (up) sandbox = up[1];
        if (!quiet) log(`  [${item.key}] ${l}`);
      },
    });
    if (!quiet && r.stderr.trim()) log(`  [${item.key}] stderr: ${r.stderr.trim().split(/\r?\n/).slice(-5).join(' | ')}`);
    const prefix = `${ctx.unit}-${m.model_id}-${item.task}-${item.idx}-`;
    let rateLimit = null;
    for (const name of listed().filter(n => !before.has(n) && n.startsWith(prefix))) {
      const t = path.join(kept(), name, 'raw', 'transcript.jsonl');
      if (fs.existsSync(t)) rateLimit = rateLimit ?? rateLimitFromTranscript(fs.readFileSync(t, 'utf8'));
    }
    return { code: r.code, sandbox, rateLimit };
  };
}

// Converts one vf-run traces.jsonl line into audit.txt, init-event.json, tools.jsonl, score.json and usage.json.
// The driver clears the folder before each attempt, so this only writes. OpenAI prompt_tokens include the cached
// tokens, so input_tokens is prompt_tokens minus cached_tokens and the cached part goes to cache_read_input_tokens.
// A trace whose task id isn't the planned task gets a VOID line.
export function convertVf(traceLine, dir, { model, task, wall_s = null }) {
  const outer = JSON.parse(traceLine);
  const tr = outer.traces?.[0] ?? {};
  fs.mkdirSync(dir, { recursive: true });
  const assistant = (tr.nodes ?? []).map(n => n.message).filter(m => m?.role === 'assistant');
  const calls = assistant.flatMap(m => m.tool_calls ?? []).map(c => {
    let args = c.function?.arguments;
    try { args = JSON.parse(args); } catch { /* keeps the raw argument text */ }
    return { name: c.function?.name ?? null, arguments: args };
  });
  const usageCalls = (tr.calls ?? []).map(c => c.usage ?? {});
  const sum = f => usageCalls.reduce((s, u) => s + (Number(f(u)) || 0), 0);
  const prompt = typeof outer.num_input_tokens === 'number' ? outer.num_input_tokens : sum(u => u.prompt_tokens);
  const cached = sum(u => u.prompt_tokens_details?.cached_tokens);
  const input = Math.max(0, prompt - cached);
  const output = typeof outer.num_output_tokens === 'number' ? outer.num_output_tokens : sum(u => u.completion_tokens);
  const end = tr.timing?.scoring?.end ?? tr.timing?.agent?.end;
  const start = tr.timing?.start;
  const timed = typeof start === 'number' && typeof end === 'number' && end >= start;
  const wall = timed ? Math.round((end - start) * 1000) / 1000 : wall_s === null ? null : Math.round(wall_s * 1000) / 1000;
  const errors = [...(outer.errors ?? []), ...(tr.errors ?? []), ...(tr.error ? [tr.error] : [])];
  const errText = errors.map(e => (typeof e === 'string' ? e : JSON.stringify(e)));
  // When every error is the model's own fault, like a provider 400 for a malformed function call, the trace grades 0.
  const modelFault = errText.length > 0 && errText.every(e => MODEL_FAULT.test(e));
  const fails = modelFault ? [`FAIL: the provider refused the model's output: ${errText.join(' | ').slice(0, 300)}`] : [];
  const reward = typeof tr.rewards?.outcome?.score === 'number' ? tr.rewards.outcome.score : modelFault ? 0 : undefined;
  const voids = [];
  if (typeof reward !== 'number') voids.push('VOID: the trace has no outcome reward');
  if (errors.length && !modelFault) voids.push(`VOID: the trace has ${errors.length} errors: ${errText.join(' | ').slice(0, 300)}`);
  if ((tr.ok === false || outer.ok === false) && !modelFault) voids.push(`VOID: the trace is not ok (stop: ${tr.stop_condition ?? 'unknown'})`);
  const traceTask = outer.task?.data?.id ?? null;
  if (traceTask !== task) voids.push(`VOID: the trace task id ${traceTask ?? 'none'} is not the planned task ${task}`);
  const tools = (tr.tools ?? []).map(t => t.name ?? t.function?.name).filter(Boolean);

  const audit = [
    `harness: vf-run null`,
    `model: ${model}`,
    `task: ${task}`,
    `stop: ${tr.stop_condition ?? 'unknown'}`,
    `turns: ${assistant.length}`,
    `init tools: ${tools.join(',')}`,
    `tool calls: ${calls.length}`,
    `reward: ${typeof reward === 'number' ? reward : 'none'}`,
    ...fails,
    ...voids,
    '',
  ].join('\n');
  fs.writeFileSync(path.join(dir, 'audit.txt'), markAudit(audit));
  fs.writeFileSync(path.join(dir, 'init-event.json'), markJson({ type: 'system', subtype: 'init', harness: 'vf-run null', model, tools }));
  fs.writeFileSync(path.join(dir, 'tools.jsonl'), markJson({ source: 'vf-run traces.jsonl', calls: calls.length }) + calls.map(c => JSON.stringify(c) + '\n').join(''));
  if (typeof reward === 'number') fs.writeFileSync(path.join(dir, 'score.json'), markJson({ task_id: task, score: reward }));
  const usage = { input_tokens: input, output_tokens: output, cache_creation_input_tokens: 0,
    cache_read_input_tokens: cached, num_turns: assistant.length, wall_s: wall };
  if (typeof outer.cost === 'number') usage.cost = outer.cost;
  fs.writeFileSync(path.join(dir, 'usage.json'), markJson(usage));
  return { score: typeof reward === 'number' ? reward : null, void: voids, ...(fails.length ? { fail: fails } : {}) };
}

const TRACE_TAG = 'judge-c-vf-trace: ';
// A provider 400 that rejects a malformed function call is the model's fault, never the harness's.
const MODEL_FAULT = /\b400\b[\s\S]*MALFORMED_FUNCTION_CALL/;
// Only real HTTP 429 and provider rate-limit error shapes match. A bare 429 in a count, a seed or prose never does.
const RATE_LINE = /\bRateLimitError\b|HTTP\/\d(\.\d)? 429\b|Error code: 429\b|429 Too Many Requests|\brate_limit_exceeded\b|RESOURCE_EXHAUSTED/;
export const isRateLine = line => RATE_LINE.test(line);

// One bash script per openai rollout. A docker shim adds the unit and rollout labels to `docker run`, as in
// environments/spike/prove.sh, and vf-run writes its run folder under ~/.judge-c-vf-kept, outside the repo.
// The script prints the first traces.jsonl line after TRACE_TAG. Its argv names the key variable, never its value.
export function vfScript({ unit, label, model, task, baseUrl, keyVar, keptName }) {
  for (const [k, v] of Object.entries({ unit, label, keptName })) {
    if (!/^[A-Za-z0-9_.-]+$/.test(v)) throw new Error(`${k} must be letters, digits, _, . or -, got ${v}`);
  }
  return [
    'set -u',
    `cd ${shq(toWsl(REPO))}`,
    'export PATH="$HOME/.local/bin:$PATH"',
    `KEPT="$HOME/.judge-c-vf-kept/${keptName}"`,
    'mkdir -p "$KEPT"',
    'SHIM="$(mktemp -d)"',
    'trap \'rm -rf "$SHIM"\' EXIT',
    'REAL="$(command -v docker)"',
    'cat > "$SHIM/docker" <<SHIM',
    '#!/usr/bin/env bash',
    'if [ "\\${1:-}" = "run" ]; then',
    '  shift',
    `  exec "$REAL" run --label judge-c-unit=${unit} --label judge-c-rollout=${label} "\\$@"`,
    'fi',
    'exec "$REAL" "\\$@"',
    'SHIM',
    'chmod +x "$SHIM/docker"',
    `PATH="$SHIM:$PATH" uv run --project environments/judge_c_construction vf-run judge-c-construction -m ${shq(model)} -n 1 -r 1 `
      + `--select.include.ids ${shq(task)} --client.base-url ${shq(baseUrl)} --client.api-key-var ${shq(keyVar)} `
      + '--env.agent.harness.id null --env.agent.runtime.type docker --env.agent.runtime.cpu 2 --env.agent.runtime.memory 2 '
      + '-o "$KEPT" 2>&1',
    'rc=$?',
    'f="$(find "$KEPT" -name traces.jsonl | head -1)"',
    `if [ -n "$f" ] && [ -s "$f" ]; then printf '%s' ${shq(TRACE_TAG)}; head -1 "$f"; fi`,
    'exit $rc',
  ].join('\n');
}

function openaiExec(log, stubUrl, io, quiet = false) {
  return async (item, ctx) => {
    const m = item.model;
    const stamp = new Date().toISOString().replace(/[-:.]/g, '').replace('T', '-').slice(0, 15);
    const baseUrl = m.stub ? await stubUrl() : m.base_url;
    const env = { ...process.env, WSLENV: [process.env.WSLENV, m.api_key_env].filter(Boolean).join(':') };
    if (m.stub) env[m.api_key_env] = STUB_KEY_VALUE;
    else if (!process.env[m.api_key_env]) return { code: INFRA_EXIT, error: `environment variable ${m.api_key_env} is not set` };
    const script = vfScript({ unit: ctx.unit, label: rolloutLabel(item), model: m.model_id, task: item.task, baseUrl,
      keyVar: m.api_key_env, keptName: `${ctx.unit}-${m.key}-${item.task}-${item.idx}-${stamp}` });
    const started = Date.now();
    let traceLine = null;
    let rateText = null;
    const tail = [];
    const r = await io.wslBash(script, {
      env,
      timeoutMs: CLAUDE_ROLLOUT_TIMEOUT_MS,
      onLine: l => {
        if (l.startsWith(TRACE_TAG)) { traceLine = l.slice(TRACE_TAG.length); return; }
        tail.push(l);
        if (tail.length > 20) tail.shift();
        if (RATE_LINE.test(l)) rateText = l;
        if (!quiet && (/rollout (start|done)|episodes ok|ERROR|Traceback/.test(l) || RATE_LINE.test(l))) log(`  [${item.key}] ${l.trim()}`);
      },
    });
    const conv = traceLine ? convertVf(traceLine, ctx.dir, { model: m.model_id, task: item.task, wall_s: (Date.now() - started) / 1000 }) : null;
    if (rateText && (!conv || conv.void.length)) {
      const ra = /retry.?after[":= ]+(\d+)/i.exec(rateText);
      const now = ctx.now ? ctx.now() : Date.now();
      return { code: r.code || 1, rateLimit: { resetAt: ra ? now + Number(ra[1]) * 1000 : null } };
    }
    if (!conv) {
      if (!quiet) log(`  [${item.key}] vf-run wrote no traces.jsonl line (exit ${r.code}); last output: ${tail.slice(-5).join(' | ')}`);
      return { code: INFRA_EXIT, error: `vf-run wrote no trace (exit ${r.code})` };
    }
    if (!quiet) log(`  [${item.key}] converted the vf-run trace: score ${fmtScore(conv.score)}${conv.void.length ? `, ${conv.void.join('; ')}` : ''}`);
    // A graded model fault can end with a nonzero vf-run exit, and it still counts as a clean, graded trace.
    return { code: conv.void.length === 0 && (r.code === 0 || Boolean(conv.fail)) ? 0 : r.code || 2 };
  };
}

// The scripted stub server runs in WSL, so vf-run reaches it on 127.0.0.1. Its first stdout line is the
// wrapper's pid line, and its second is the bound port. A failed start throws, and the rollout's exec
// catch in runPlan counts that as one used attempt.
async function startStub(log) {
  const script = `cd ${shq(toWsl(REPO))} && python3 environments/spike/stub_server.py --port 0 --script runners/stub/noop-script.json & echo "pid:$!"; wait $!`;
  const child = spawn('wsl', ['-d', 'Ubuntu', '-e', 'bash', '-lc', script], { stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
  let pid = null;
  let port = null;
  let buf = '';
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('the stub server printed no port within 60 s')), 60e3);
    child.stdout.on('data', chunk => {
      buf += chunk;
      const p = /pid:(\d+)/.exec(buf);
      if (p) pid = p[1];
      const q = /^(\d+)\r?\n/m.exec(buf.replace(/pid:\d+\r?\n/, ''));
      if (pid && q) { port = q[1]; clearTimeout(timer); resolve(); }
    });
    child.on('close', code => { clearTimeout(timer); reject(new Error(`the stub server exited with ${code}`)); });
  });
  const url = `http://127.0.0.1:${port}/v1`;
  log(`stub server: listening on ${url} with runners/stub/noop-script.json`);
  let stopped = false;
  return {
    url,
    async stop() {
      if (stopped) return;
      stopped = true;
      await wsl(['kill', pid], { timeoutMs: 30e3 });
      child.kill();
      const alive = await wsl(['bash', '-c', `kill -0 ${pid} 2>/dev/null && echo alive || echo gone`], { timeoutMs: 30e3 });
      log(`stub server: stopped (${alive.stdout.trim()})`);
    },
  };
}

function freshRemove(plan) {
  const rel = path.relative(plan.outRoot, plan.root);
  if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) throw new Error(`the plan folder must sit inside out_root: ${plan.root}`);
  fs.rmSync(plan.root, { recursive: true, force: true });
}

export async function main(argv, inject = {}) {
  const log = inject.log ?? console.log;
  const err = inject.error ?? console.error;
  let args;
  let plan;
  let pricing;
  try {
    args = parseArgs(argv);
    const raw = JSON.parse(fs.readFileSync(args.plan, 'utf8'));
    if (typeof raw.pricing !== 'string') throw new Error('plan pricing must name a pricing file');
    pricing = JSON.parse(fs.readFileSync(raw.pricing, 'utf8'));
    plan = loadPlan(raw, pricing, { dryRun: args.dryRun, ...(inject.privateRoot ? { privateRoot: inject.privateRoot } : {}), ...(inject.repo ? { repo: inject.repo } : {}) });
  } catch (e) {
    err(`eval_driver: refused: ${e.message}`);
    return 2;
  }
  const unit = args.unit ?? 'judge-c-eval';

  if (args.list) {
    const states = planState(plan);
    if (!plan.holdout.size) for (const { item, state, attempts } of states) log(`${item.key} ${state} attempts ${attempts} harness ${item.model.harness}`);
    const count = s => states.filter(x => x.state === s).length;
    log(`rollouts planned: ${states.length}, done: ${count('done')}, failed: ${count('failed')}, pending: ${count('pending')}`);
    log(`void_infra: ${count('void_infra')}`);
    return 0;
  }

  if (args.fresh) freshRemove(plan);
  log(`eval_driver: plan ${plan.id}, unit ${unit}, ${plan.models.length} models x ${plan.tasks.length} tasks x ${plan.rollouts} rollouts, concurrency ${args.concurrency}${args.dryRun ? ', dry run' : ''}`);
  if (args.concurrency > 1 && plan.models.some(m => m.harness === 'claude' && !m.replay)) {
    log('note: real claude rollouts share the runner lock under ~/.claude-judge-c-runner, so those slots run one at a time');
  }

  let stopping = false;
  let stub = null;
  const onSignal = sig => {
    if (stopping) { if (stub) stub.stop().finally(() => process.exit(130)); else process.exit(130); return; }
    stopping = true;
    log(`eval_driver: ${sig}: no new rollout starts; waiting for running rollouts to finish`);
  };
  const signals = inject.exec ? [] : ['SIGINT', 'SIGTERM'];
  for (const s of signals) process.on(s, onSignal);
  try {
    // The stub server starts on the first stub rollout, so a rerun with nothing to run spawns nothing.
    let stubStart = null;
    const stubUrl = async () => {
      stubStart ??= startStub(log).then(s => { stub = s; return s; });
      return (await stubStart).url;
    };
    const io = { run, wslBash, keptRoot, ...(inject.io ?? {}) };
    const quiet = plan.holdout.size > 0;
    const claude = claudeExec(log, io, quiet);
    const openai = openaiExec(log, io.stubUrl ?? stubUrl, io, quiet);
    const exec = inject.exec ?? ((item, ctx) => (item.model.harness === 'claude' ? claude(item, ctx) : openai(item, ctx)));
    const fake = Boolean(inject.exec || inject.io);
    const result = await runPlan(plan, {
      unit, concurrency: args.concurrency, log, exec,
      shouldStop: () => stopping,
      memAvailableGb: fake ? async () => null : memAvailableGb,
      diskFreeGb: fake ? async () => Infinity : diskFreeGb,
      sweepRollout: fake ? async () => {} : sweepRollout,
      sweepUnit: fake ? async () => ({ label: 0, vf: 0 }) : makeSweepUnit(unit, log),
      ...(inject.runDeps ?? {}),
    });
    if (result.rateCapped) return 1;
    return result.failed === 0 && result.done === result.total ? 0 : 1;
  } catch (e) {
    err(`eval_driver: ${e.message}`);
    return 1;
  } finally {
    if (stub) await stub.stop();
    for (const s of signals) process.off(s, onSignal);
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv.slice(2)).then(code => process.exit(code), e => { console.error(`eval_driver: ${e.message}`); process.exit(1); });
}

export { MARKER };
