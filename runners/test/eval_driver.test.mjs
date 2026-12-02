// Tests for runners/eval_driver.mjs. Every test injects a fake exec, so no test starts WSL or Docker.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import * as drv from '../eval_driver.mjs';
import * as run1 from '../run_one.mjs';
import { convertVf, expand, isDone, loadPlan, main, parseArgs, parseMemAvailable, rateLimitFromTranscript, runPlan, vfScript } from '../eval_driver.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DRIVER = path.join(HERE, '..', 'eval_driver.mjs');
const REPO = path.resolve(HERE, '..', '..');
const MARKER = 'judge-c-generated trace of one Judge-C rollout';
const STUB_PRICE = { input_per_mtok: 0, output_per_mtok: 0, cache_write_per_mtok: 0, cache_read_per_mtok: 0, billing: 'stub' };
const PRICING = { 'stub-oracle': STUB_PRICE, 'stub-noop': STUB_PRICE, 'stub-openai': STUB_PRICE };
const MODELS = [
  { key: 'stub-oracle', harness: 'claude', model_id: 'stub-oracle' },
  { key: 'stub-noop', harness: 'claude', model_id: 'stub-noop' },
  { key: 'stub-openai', harness: 'openai', model_id: 'stub/scripted', base_url: 'stub', api_key_env: 'JUDGE_C_STUB_KEY' },
];

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'judge-c-driver-'));
// The temp folder can sit inside the real repo, so holdout tests guard a repo folder of their own.
const fakeRepo = () => tmp();
const rawPlan = (outRoot, over = {}) => ({ id: 'dry-run', out_root: outRoot, pricing: 'unused', rollouts: 2, tasks: ['T01-1', 'T01-3'], models: MODELS, ...over });
const plan = (outRoot, over = {}) => loadPlan(rawPlan(outRoot, over), PRICING, { dryRun: true });
const pause = ms => new Promise(r => setTimeout(r, ms));

// A deterministic score and usage per key, so a serial run and a parallel run must write the same bytes.
function fixtureFor(item) {
  const score = item.model.key === 'stub-oracle' ? 1 : 0;
  const n = item.idx * 10 + (item.task === 'T01-1' ? 1 : 3);
  return {
    score: { task_id: item.task, score },
    usage: { input_tokens: n, output_tokens: n + 1, cache_creation_input_tokens: 2, cache_read_input_tokens: 3, num_turns: 4, wall_s: 6 },
  };
}

function writeTrace(dir, item, { voidLine = false } = {}) {
  fs.mkdirSync(dir, { recursive: true });
  const f = fixtureFor(item);
  fs.writeFileSync(path.join(dir, 'audit.txt'), `# ${MARKER}\nmodel: ${item.model.model_id}\n${voidLine ? 'VOID: fixture\n' : ''}`);
  fs.writeFileSync(path.join(dir, 'score.json'), JSON.stringify({ _marker: MARKER, ...f.score }) + '\n');
  fs.writeFileSync(path.join(dir, 'usage.json'), JSON.stringify({ _marker: MARKER, ...f.usage }) + '\n');
}

function fakeExec({ delay = () => 0, behave = () => 'ok', onStart = () => {} } = {}) {
  const calls = [];
  const exec = async (item, ctx) => {
    calls.push({ key: item.key, at: Date.now(), fresh: ctx.fresh });
    onStart(item, ctx);
    await pause(delay(item));
    const how = behave(item, calls.filter(c => c.key === item.key).length);
    if (how === 'fail') return { code: 1 };
    if (how === 'void') { writeTrace(ctx.dir, item, { voidLine: true }); return { code: 2 }; }
    if (how && typeof how === 'object' && how.rateLimit) { fs.mkdirSync(ctx.dir, { recursive: true }); return { code: 1, rateLimit: how.rateLimit }; }
    writeTrace(ctx.dir, item);
    return { code: 0 };
  };
  return { exec, calls };
}

function deps(over = {}) {
  const lines = [];
  return {
    lines,
    deps: {
      unit: 'U99', concurrency: 1, log: l => lines.push(l), pollMs: 5, settleMs: 0, rateFloorMs: 0,
      memAvailableGb: async () => 8, diskFreeGb: async () => 50,
      sweepRollout: async () => {}, sweepUnit: async () => ({ label: 0, vf: 0 }),
      ...over,
    },
  };
}

const status = p => JSON.parse(fs.readFileSync(path.join(p.root, 'status.json'), 'utf8'));

test('parseArgs reads the plan, flags and concurrency', () => {
  const a = parseArgs(['--plan', 'p.json', '--dry-run', '--list', '--fresh', '--unit', 'U23', '--concurrency', '3']);
  assert.deepEqual(a, { plan: 'p.json', dryRun: true, list: true, fresh: true, unit: 'U23', concurrency: 3 });
  assert.equal(parseArgs(['--plan', 'p.json']).concurrency, 1);
  assert.throws(() => parseArgs(['--plan', 'p.json', '--concurrency', '0']), /--concurrency/);
  assert.throws(() => parseArgs([]), /--plan is required/);
});

test('expand keys every rollout by model, task and rollout index', () => {
  const items = expand(plan('/x'));
  assert.equal(items.length, 12);
  assert.deepEqual(items.slice(0, 3).map(i => i.key), ['stub-oracle/T01-1/1', 'stub-oracle/T01-1/2', 'stub-oracle/T01-3/1']);
  assert.equal(items[0].template, 'T01');
});

test('loadPlan refuses a null model_id, a missing price, a non-stub dry run and a bad claude key', () => {
  const nul = rawPlan('/x', { models: [{ key: 'm', harness: 'claude', model_id: null }] });
  assert.throws(() => loadPlan(nul, PRICING, { dryRun: false }), /model_id is null or empty for m/);
  assert.throws(() => loadPlan(rawPlan('/x'), { 'stub-oracle': STUB_PRICE }, { dryRun: true }), /pricing file has no entry for stub-noop/);
  const real = rawPlan('/x', { models: [{ key: 'claude-haiku-5-5', harness: 'claude', model_id: 'claude-haiku-5-5' }] });
  assert.throws(() => loadPlan(real, { 'claude-haiku-5-5': STUB_PRICE }, { dryRun: true }), /--dry-run allows only stub models/);
  const mismatch = rawPlan('/x', { models: [{ key: 'oracle', harness: 'claude', model_id: 'stub-oracle' }] });
  assert.throws(() => loadPlan(mismatch, { oracle: STUB_PRICE }, { dryRun: true }), /claude-harness key oracle must equal its model_id/);
  const noKey = rawPlan('/x', { models: [{ key: 'stub-openai', harness: 'openai', model_id: 'stub/scripted', base_url: 'stub' }] });
  assert.throws(() => loadPlan(noKey, PRICING, { dryRun: true }), /has no api_key_env/);
  const odd = rawPlan('/x', { models: [{ key: 'stub-oracle', harness: 'other', model_id: 'stub-oracle' }] });
  assert.throws(() => loadPlan(odd, PRICING, { dryRun: true }), /unknown harness other/);
});

test('the CLI refuses a null model_id with a nonzero exit and creates no out dir', () => {
  const dir = tmp();
  const out = path.join(dir, 'out');
  const pricing = path.join(dir, 'pricing.json');
  fs.writeFileSync(pricing, JSON.stringify({ m: STUB_PRICE }));
  const planFile = path.join(dir, 'plan.json');
  fs.writeFileSync(planFile, JSON.stringify({ id: 'p', out_root: out, pricing, rollouts: 1, tasks: ['T01-1'], models: [{ key: 'm', harness: 'claude', model_id: null }] }));
  const r = spawnSync(process.execPath, [DRIVER, '--plan', planFile], { encoding: 'utf8' });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /refused: model_id is null or empty for m/);
  assert.equal(fs.existsSync(out), false);
});

test('--list prints the rollout plan with no side effects', async () => {
  const dir = tmp();
  const out = path.join(dir, 'out');
  const pricing = path.join(dir, 'pricing.json');
  fs.writeFileSync(pricing, JSON.stringify(PRICING));
  const planFile = path.join(dir, 'plan.json');
  fs.writeFileSync(planFile, JSON.stringify({ ...rawPlan(out), pricing }));
  const { exec, calls } = fakeExec();
  const lines = [];
  const code = await main(['--plan', planFile, '--dry-run', '--list'], { exec, log: l => lines.push(l) });
  assert.equal(code, 0);
  assert.equal(calls.length, 0);
  assert.equal(fs.existsSync(out), false);
  assert.equal(lines.filter(l => /^stub-(oracle|noop|openai)\/T01-[13]\/[12] /.test(l)).length, 12);
  assert.ok(lines.includes('stub-openai/T01-3/2 pending attempts 0 harness openai'));
  assert.ok(lines.includes('rollouts planned: 12, done: 0, failed: 0, pending: 12'));
});

test('a rerun after an interrupt runs only the rollouts that are not done', async () => {
  const p = plan(tmp());
  const first = fakeExec();
  let stop = false;
  const a = await runPlan(p, deps({ exec: async (i, c) => { const r = await first.exec(i, c); stop = true; return r; }, shouldStop: () => stop }).deps);
  assert.equal(first.calls.length, 1);
  assert.equal(a.stopped, true);
  const second = fakeExec();
  const b = await runPlan(p, deps({ exec: second.exec }).deps);
  assert.equal(second.calls.length, 12 - 1);
  assert.equal(b.skipped, 1);
  assert.equal(b.done, 12);
  const third = fakeExec();
  const c = await runPlan(p, deps({ exec: third.exec }).deps);
  assert.equal(third.calls.length, 0);
  assert.deepEqual([c.ran, c.skipped, c.failed, c.done], [0, 12, 0, 12]);
});

test('a key that always fails gets exactly 3 attempts and ends failed in status.json', async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 2 });
  const bad = 'stub-oracle/T01-1/2';
  const f = fakeExec({ behave: i => (i.key === bad ? 'fail' : 'ok') });
  const r = await runPlan(p, deps({ exec: f.exec }).deps);
  assert.equal(f.calls.filter(c => c.key === bad).length, 3);
  assert.deepEqual(f.calls.filter(c => c.key === bad).map(c => c.fresh), [true, true, true]);
  const s = status(p);
  assert.equal(s[bad].state, 'failed');
  assert.equal(s[bad].attempts, 3);
  assert.equal(r.failed, 1);
  const again = fakeExec();
  const r2 = await runPlan(p, deps({ exec: again.exec }).deps);
  assert.equal(again.calls.length, 0, 'a failed key with 3 attempts is not retried');
  assert.equal(r2.failed, 1);
});

test('a VOID audit counts as not done and uses an attempt', async () => {
  const p = plan(tmp(), { models: [MODELS[1]], tasks: ['T01-1'], rollouts: 1 });
  const f = fakeExec({ behave: (i, n) => (n === 1 ? 'void' : 'ok') });
  await runPlan(p, deps({ exec: f.exec }).deps);
  assert.equal(f.calls.length, 2);
  const s = status(p)['stub-noop/T01-1/1'];
  assert.deepEqual([s.state, s.attempts], ['done', 2]);
  assert.equal(isDone(path.join(p.root, 'stub-noop', 'T01-1', '1')), true);
});

function snapshot(p) {
  const out = {};
  for (const item of expand(p)) {
    const dir = path.join(p.root, item.model.key, item.task, String(item.idx));
    out[item.key] = ['score.json', 'usage.json'].map(f => fs.readFileSync(path.join(dir, f), 'utf8'));
  }
  return out;
}

test('concurrency 3 writes the same per-rollout results and costs rows as concurrency 1', async () => {
  const runs = {};
  for (const n of [3, 1]) {
    const outRoot = tmp();
    const p = plan(outRoot);
    let live = 0;
    let peak = 0;
    const f = fakeExec({ delay: () => 5 + Math.floor(Math.random() * 25), onStart: () => { live += 1; peak = Math.max(peak, live); } });
    const exec = async (i, c) => { try { return await f.exec(i, c); } finally { live -= 1; } };
    const r = await runPlan(p, deps({ exec, concurrency: n }).deps);
    assert.equal(r.done, 12);
    const csv = fs.readFileSync(path.join(p.root, 'costs.csv'), 'utf8').trim().split('\n');
    runs[n] = { snap: snapshot(p), rows: new Set(csv), peak };
  }
  assert.ok(runs[3].peak > 1, 'concurrency 3 ran rollouts in parallel');
  assert.equal(runs[1].peak, 1);
  assert.deepEqual(runs[3].snap, runs[1].snap);
  assert.deepEqual(runs[3].rows, runs[1].rows);
  assert.equal(runs[1].rows.size, 4);
});

test('a rate-limit event pauses every slot until the reset, and every rollout ends exactly once', async () => {
  const p = plan(tmp(), { models: MODELS.slice(0, 2), tasks: ['T01-1', 'T01-3'], rollouts: 2 });
  let resetAt = null;
  let limitedAt = null;
  const target = 'stub-noop/T01-1/1';
  const f = fakeExec({
    delay: i => (i.key === target ? 20 : 10),
    behave: (i, n) => {
      if (i.key === target && n === 1) {
        limitedAt = Date.now();
        resetAt = limitedAt + 200;
        return { rateLimit: { resetAt } };
      }
      return 'ok';
    },
  });
  const r = await runPlan(p, deps({ exec: f.exec, concurrency: 3 }).deps);
  assert.ok(resetAt !== null, 'the rate limit fired');
  const later = f.calls.filter(c => c.at > limitedAt);
  assert.ok(later.length > 0);
  for (const c of later) assert.ok(c.at >= resetAt, `${c.key} started ${resetAt - c.at} ms before the reset`);
  assert.equal(f.calls.length, 8 + 1);
  const s = status(p);
  for (const item of expand(p)) assert.equal(s[item.key].state, 'done');
  assert.equal(s[target].attempts, 1, 'the rate-limited try used no attempt');
  assert.deepEqual([r.ran, r.done, r.failed, r.rateLimits], [8, 8, 0, 1]);
});

test('the guard waits while MemAvailable is low, then proceeds', async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 });
  const mem = [1.2, 2.0, 3.5];
  let probes = 0;
  const f = fakeExec();
  const { deps: d, lines } = deps({ exec: f.exec, memAvailableGb: async () => mem[Math.min(probes++, mem.length - 1)] });
  const r = await runPlan(p, d);
  assert.equal(probes, 3);
  assert.equal(r.done, 1);
  assert.ok(lines.some(l => /waiting: WSL MemAvailable 1\.20 GiB is under 2\.5 GiB/.test(l)));
});

test('loadPlan takes mem_min_gib from 2.25 GiB up, and only on a dry run', () => {
  const one = { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 };
  assert.equal(loadPlan(rawPlan('/x', { ...one, mem_min_gib: 2.25 }), PRICING, { dryRun: true }).memMinGib, 2.25);
  assert.equal(loadPlan(rawPlan('/x', one), PRICING, { dryRun: true }).memMinGib, null);
  assert.throws(() => loadPlan(rawPlan('/x', { ...one, mem_min_gib: 2.0 }), PRICING, { dryRun: true }), /mem_min_gib must be a number from 2\.25, got 2/);
  assert.throws(() => loadPlan(rawPlan('/x', { ...one, mem_min_gib: 2.25 }), PRICING, { dryRun: false }), /mem_min_gib is allowed only with --dry-run/);
  for (const bad of ['2.25', null, true, Number.NaN, [2.5]]) {
    assert.throws(() => loadPlan(rawPlan('/x', { ...one, mem_min_gib: bad }), PRICING, { dryRun: true }), /mem_min_gib must be a number from 2\.25/);
  }
});

test('a dry-run plan floor of 2.25 GiB lets a rollout start at 2.45 GiB and the log names 2.25', { timeout: 5e3 }, async () => {
  const p = loadPlan(rawPlan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1, mem_min_gib: 2.25 }), PRICING, { dryRun: true });
  const f = fakeExec();
  const { deps: d, lines } = deps({ exec: f.exec, memAvailableGb: async () => 2.45 });
  const r = await runPlan(p, d);
  assert.equal(f.calls.length, 1);
  assert.equal(r.done, 1);
  assert.ok(lines.includes('guard: WSL MemAvailable floor is 2.25 GiB, set by the dry-run plan'), lines.join('\n'));
  assert.ok(!lines.some(l => /^waiting: WSL MemAvailable/.test(l)));
});

test('with no plan floor, 2.45 GiB still waits under the 2.5 GiB guard', async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 });
  const mem = [2.45, 2.45, 3.5];
  let probes = 0;
  const f = fakeExec();
  const { deps: d, lines } = deps({ exec: f.exec, memAvailableGb: async () => mem[Math.min(probes++, mem.length - 1)] });
  const r = await runPlan(p, d);
  assert.equal(probes, 3);
  assert.equal(r.done, 1);
  assert.ok(lines.some(l => l === 'waiting: WSL MemAvailable 2.45 GiB is under 2.5 GiB'));
  assert.ok(!lines.some(l => /floor is 2\.25/.test(l)));
});

test('the guard stops the queue cleanly when the disk drops under 3 GB', async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 2 });
  const f = fakeExec();
  const { deps: d, lines } = deps({ exec: f.exec, diskFreeGb: async () => 2.5 });
  const r = await runPlan(p, d);
  assert.equal(f.calls.length, 0);
  assert.equal(r.stopped, true);
  assert.ok(lines.some(l => /stopping: 2\.50 GB free is under 3 GB/.test(l)));
});

test('the driver logs the leftover container count after each rollout and after the last one', async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 2 });
  const f = fakeExec();
  const { deps: d, lines } = deps({ exec: f.exec });
  await runPlan(p, d);
  const sweeps = lines.filter(l => l === 'leftover containers: label judge-c-unit=U99: 0, name prefix vf-: 0');
  assert.equal(sweeps.length, 3);
  assert.ok(lines.includes('rollouts run: 2, attempts run: 2, rate-limited tries: 0, skipped: 0, failed: 0, done: 2/2'));
});

// Trimmed from a real vf-run traces.jsonl line of the stub/scripted noop run on T01-1.
const VF_LINE = JSON.stringify({
  id: 'outer',
  task: { data: { id: 'T01-1', template: 'T01' } },
  ok: true,
  errors: [],
  traces: [{
    tools: ['read_file', 'write_file', 'sql_query', 'api_get', 'api_post'].map(n => ({ type: 'function', name: `judge_c_tools_${n}` })),
    nodes: [
      { message: { role: 'user', content: 'prompt' } },
      { parent: 0, message: { role: 'assistant', content: null, tool_calls: [{ id: 'c1', type: 'function', function: { name: 'judge_c_tools_sql_query', arguments: '{"sql":"select 1"}' } }] } },
      { parent: 1, message: { role: 'tool', content: 'rows' } },
      { parent: 2, message: { role: 'assistant', content: 'Done.' } },
    ],
    calls: [
      { usage: { prompt_tokens: 12, completion_tokens: 6 } },
      { usage: { prompt_tokens: 30, completion_tokens: 6, prompt_tokens_details: { cached_tokens: 10 } } },
    ],
    rewards: { outcome: { score: 0, weight: 1 } },
    ok: true,
    stop_condition: 'agent_completed',
    timing: { start: 100, scoring: { end: 152.5 } },
  }],
  num_input_tokens: 42,
  num_output_tokens: 12,
});

test('convertVf writes the five trace files from a vf-run trace line', () => {
  const dir = path.join(tmp(), 'stub-openai', 'T01-1', '1');
  const r = convertVf(VF_LINE, dir, { model: 'stub/scripted', task: 'T01-1' });
  assert.deepEqual(r, { score: 0, void: [] });
  const read = f => fs.readFileSync(path.join(dir, f), 'utf8');
  for (const f of ['score.json', 'usage.json', 'init-event.json', 'tools.jsonl']) assert.ok(read(f).startsWith(`{"_marker":"${MARKER}"`), f);
  assert.deepEqual(JSON.parse(read('score.json')), { _marker: MARKER, task_id: 'T01-1', score: 0 });
  assert.deepEqual(JSON.parse(read('usage.json')), { _marker: MARKER, input_tokens: 32, output_tokens: 12, cache_creation_input_tokens: 0, cache_read_input_tokens: 10, num_turns: 2, wall_s: 52.5 });
  assert.deepEqual(JSON.parse(read('init-event.json')).tools, ['judge_c_tools_read_file', 'judge_c_tools_write_file', 'judge_c_tools_sql_query', 'judge_c_tools_api_get', 'judge_c_tools_api_post']);
  const tools = read('tools.jsonl').trim().split('\n').map(l => JSON.parse(l));
  assert.equal(tools[0].calls, 1);
  assert.deepEqual(tools[1], { name: 'judge_c_tools_sql_query', arguments: { sql: 'select 1' } });
  const audit = read('audit.txt');
  assert.ok(audit.startsWith(`# ${MARKER}\n`));
  assert.match(audit, /^harness: vf-run null$/m);
  assert.match(audit, /^model: stub\/scripted$/m);
  assert.match(audit, /^tool calls: 1$/m);
  assert.doesNotMatch(audit, /^VOID/m);
  assert.equal(drv.traceComplete(dir, { task: 'T01-1' }), true);
  assert.equal(isDone(dir), false, 'convertVf writes no done marker; only the driver does');
});

test('convertVf writes a VOID line when the reward is missing or the trace has an error', () => {
  const line = JSON.parse(VF_LINE);
  delete line.traces[0].rewards;
  line.traces[0].ok = false;
  line.traces[0].stop_condition = 'ProviderError';
  line.errors = ['ProviderError: All connection attempts failed'];
  line.traces[0].timing = { start: 100, scoring: { end: 0 } };
  const dir = path.join(tmp(), 'stub-openai', 'T01-1', '1');
  const r = convertVf(JSON.stringify(line), dir, { model: 'stub/scripted', task: 'T01-1', wall_s: 7.25 });
  assert.equal(JSON.parse(fs.readFileSync(path.join(dir, 'usage.json'), 'utf8')).wall_s, 7.25, 'a trace with no usable timing falls back to the measured wall time');
  assert.equal(r.score, null);
  assert.ok(r.void.length >= 2);
  assert.equal(fs.existsSync(path.join(dir, 'score.json')), false);
  assert.match(fs.readFileSync(path.join(dir, 'audit.txt'), 'utf8'), /^VOID: the trace has no outcome reward$/m);
  assert.equal(isDone(dir), false);
});

test('rateLimitFromTranscript finds a refused rate-limit event and skips allowed ones', () => {
  const allowed = JSON.stringify({ type: 'rate_limit_event', rate_limit_info: { status: 'allowed', resetsAt: 100 } });
  const warn = JSON.stringify({ type: 'rate_limit_event', rate_limit_info: { status: 'allowed_warning', resetsAt: 100 } });
  const refused = JSON.stringify({ type: 'rate_limit_event', rate_limit_info: { status: 'rejected', resetsAt: 200 } });
  assert.equal(rateLimitFromTranscript([allowed, warn].join('\n')), null);
  assert.deepEqual(rateLimitFromTranscript([allowed, refused].join('\n')), { resetAt: 200e3 });
});

test('parseMemAvailable reads MemAvailable in GiB', () => {
  assert.equal(parseMemAvailable('MemTotal: 4000000 kB\nMemAvailable:    2621440 kB\n'), 2.5);
  assert.equal(parseMemAvailable('MemTotal: 1 kB\n'), null);
});

test('vfScript names the key variable only, labels the containers and selects one task', () => {
  process.env.JUDGE_C_TEST_SECRET = 'secret-value-never-in-argv';
  const s = vfScript({ unit: 'U23', label: 'stub-openai.T01-1.1', model: 'stub/scripted', task: 'T01-1', baseUrl: 'http://127.0.0.1:1/v1', keyVar: 'JUDGE_C_TEST_SECRET', keptName: 'U23-stub-openai-T01-1-1-x', requestsLog: '/mnt/c/x/requests.jsonl' });
  assert.doesNotMatch(s, /secret-value-never-in-argv/);
  assert.match(s, /--client\.api-key-var 'JUDGE_C_TEST_SECRET'/);
  assert.match(s, /--select\.include\.ids 'T01-1'/);
  assert.match(s, /--env\.agent\.harness\.id null --env\.agent\.runtime\.type docker --env\.agent\.runtime\.cpu 2 --env\.agent\.runtime\.memory 2/);
  assert.match(s, /run --label judge-c-unit=U23 --label judge-c-rollout=stub-openai\.T01-1\.1 "\\\$@"/);
  // The unquoted heredoc needs \$ so the shim forwards its own arguments instead of the script's.
  assert.ok(s.includes('\nexec "$REAL" "\\$@"\n'));
  assert.ok(s.includes('\nif [ "\\${1:-}" = "run" ]; then\n'));
  assert.throws(() => vfScript({ unit: 'U23; rm', label: 'x', model: 'm', task: 't', baseUrl: 'u', keyVar: 'K', keptName: 'k', requestsLog: '/mnt/c/x/requests.jsonl' }), /unit must be/);
  delete process.env.JUDGE_C_TEST_SECRET;
});

// ---------- U41: rate-limit cap, attempt archive, cached tokens, infra VOIDs, done marker, holdout ----------

test('isRateLine matches real 429 and rate-limit error lines and nothing that only holds 429', () => {
  assert.equal(typeof drv.isRateLine, 'function');
  for (const l of [
    "openai.RateLimitError: Error code: 429 - {'error': {'message': 'quota exceeded'}}",
    'HTTP Request: POST http://x/v1/chat/completions "HTTP/1.1 429 Too Many Requests"',
    '{"error":{"code":"rate_limit_exceeded"}}',
    'google.api_core.exceptions.ResourceExhausted: RESOURCE_EXHAUSTED',
  ]) assert.equal(drv.isRateLine(l), true, l);
  for (const l of ['rows: 429', 'seed 14290', 'the rate limit table for T01', 'wrote 429 rows to traces.jsonl']) {
    assert.equal(drv.isRateLine(l), false, l);
  }
});

// A plan file and pricing file in a tmp folder, for tests that go through main.
function planFiles(over = {}, prices = PRICING) {
  const dir = tmp();
  const pricing = path.join(dir, 'pricing.json');
  fs.writeFileSync(pricing, JSON.stringify(prices));
  const planFile = path.join(dir, 'plan.json');
  const raw = { ...rawPlan(path.join(dir, 'out'), { rollouts: 1, tasks: ['T01-1'] }), pricing, ...over };
  fs.writeFileSync(planFile, JSON.stringify(raw));
  return { dir, planFile, raw };
}

// A clock that moves only when the driver sleeps, so a capped run ends at once. Each sleep yields to the
// event loop, so the test timeout can still fire on a driver with no cap.
const LOOP = { timeout: 30e3 };
function fakeClock() {
  let t = 1000000;
  return { now: () => t, sleep: ms => { t += Math.max(0, ms); return new Promise(res => setImmediate(res)); } };
}

const CAP = /^stopping: rate-limit cap: (stub-noop\/T01-1\/1|stub-openai\/T01-1\/1) hit a rate limit 6 times after 5 requeues$/;

test('D1 claude half: a refused rate-limit event with no reset on every call stops after 5 requeues', LOOP, async () => {
  // The guard keeps the U23 driver, which has no io hook, from spawning a real run_one.
  assert.equal(typeof drv.runOneArgs, 'function', 'the driver must take injected io');
  const { dir, planFile } = planFiles({ models: [MODELS[1]] });
  const kept = path.join(dir, 'kept');
  let calls = 0;
  const io = {
    keptRoot: () => kept,
    run: async (cmd, args) => {
      calls += 1;
      const task = args[args.indexOf('--task') + 1];
      const idx = args[args.indexOf('--rollout') + 1];
      const unit = args[args.indexOf('--unit') + 1];
      const raw = path.join(kept, `${unit}-stub-noop-${task}-${idx}-try${calls}`, 'raw');
      fs.mkdirSync(raw, { recursive: true });
      fs.writeFileSync(path.join(raw, 'transcript.jsonl'), JSON.stringify({ type: 'rate_limit_event', rate_limit_info: { status: 'rejected' } }) + '\n');
      return { code: 1, stdout: '', stderr: '' };
    },
  };
  const lines = [];
  const clock = fakeClock();
  const code = await main(['--plan', planFile, '--dry-run', '--unit', 'U99'], { io, log: l => lines.push(l), error: l => lines.push(l), runDeps: { rateFloorMs: 0, shouldStop: () => calls > 50, ...clock } });
  assert.notEqual(code, 0);
  assert.equal(calls, 6);
  assert.ok(lines.some(l => CAP.test(l)), lines.join('\n'));
  const s = JSON.parse(fs.readFileSync(path.join(dir, 'out', 'dry-run', 'status.json'), 'utf8'))['stub-noop/T01-1/1'];
  assert.equal(s.state, 'pending');
  assert.match(s.last_error, /rate-limit cap/);
});

test('D1 openai half: a 429 quota error with no retry-after on every call stops after 5 requeues', LOOP, async () => {
  assert.equal(typeof drv.runOneArgs, 'function', 'the driver must take injected io');
  const { planFile } = planFiles({ models: [MODELS[2]] });
  let calls = 0;
  const io = {
    stubUrl: async () => 'http://127.0.0.1:9/v1',
    proxyUrl: async () => 'http://127.0.0.1:8',
    wslBash: async (script, opts) => {
      calls += 1;
      opts.onLine("openai.RateLimitError: Error code: 429 - {'error': {'message': 'You exceeded your current quota', 'code': 'insufficient_quota'}}");
      opts.onLine(`judge-c-proxy-state: ${JSON.stringify({ rollout: { requests: 1, statuses: { 429: 1 }, served_models: [] }, daily_exhausted: false })}`);
      return { code: 1, stdout: '', stderr: '' };
    },
  };
  const lines = [];
  const code = await main(['--plan', planFile, '--dry-run', '--unit', 'U99'], { io, log: l => lines.push(l), error: l => lines.push(l), runDeps: { rateFloorMs: 0, shouldStop: () => calls > 50, ...fakeClock() } });
  assert.notEqual(code, 0);
  assert.equal(calls, 6);
  assert.ok(lines.some(l => CAP.test(l)), lines.join('\n'));
});

test('the rate-limit backoff doubles from the floor and stops once the pauses reach 6 h in total', LOOP, async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 });
  const f = fakeExec({ behave: () => ({ rateLimit: { resetAt: 0 } }) });
  const clock = fakeClock();
  const { deps: d, lines } = deps({ exec: f.exec, rateFloorMs: 2 * 3600e3, shouldStop: () => f.calls.length > 50, ...clock });
  const r = await runPlan(p, d);
  assert.equal(f.calls.length, 2, 'a 2 h pause, then a 4 h pause, reaches 6 h');
  assert.equal(r.rateCapped, true);
  assert.equal(r.stopped, true);
  assert.ok(lines.some(l => /^stopping: rate-limit cap: rate-limit pauses reached 6 h in total/.test(l)), lines.join('\n'));
});

test('a rate limit on a rollout whose trace is complete is graded as a normal result', LOOP, async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 });
  let calls = 0;
  const exec = async (item, ctx) => { calls += 1; writeTrace(ctx.dir, item); return { code: 0, rateLimit: { resetAt: 0 } }; };
  const r = await runPlan(p, deps({ exec, shouldStop: () => calls > 50 }).deps);
  assert.equal(calls, 1);
  assert.deepEqual([r.done, r.rateLimits], [1, 0]);
});

test('D2: two VOID attempts and a pass on attempt 3 cost all 3 attempts, and the summary counts 1 rollout and 3 attempts', async () => {
  const outRoot = tmp();
  const metered = { input_per_mtok: 1, output_per_mtok: 1, cache_write_per_mtok: 1, cache_read_per_mtok: 1, billing: 'metered' };
  const p = loadPlan(rawPlan(outRoot, { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 }), { 'stub-oracle': metered }, { dryRun: true });
  let n = 0;
  const exec = async (item, ctx) => {
    n += 1;
    fs.mkdirSync(ctx.dir, { recursive: true });
    const usage = { input_tokens: 100 * n, output_tokens: 10 * n, cache_creation_input_tokens: 1, cache_read_input_tokens: 2, num_turns: 4, wall_s: 6 };
    fs.writeFileSync(path.join(ctx.dir, 'audit.txt'), `# ${MARKER}\nattempt ${n}\n${n < 3 ? 'VOID: fixture\n' : ''}`);
    fs.writeFileSync(path.join(ctx.dir, 'score.json'), JSON.stringify({ _marker: MARKER, task_id: item.task, score: 1 }) + '\n');
    fs.writeFileSync(path.join(ctx.dir, 'usage.json'), JSON.stringify({ _marker: MARKER, ...usage }) + '\n');
    return { code: n < 3 ? 2 : 0 };
  };
  const { deps: d, lines } = deps({ exec });
  const r = await runPlan(p, d);
  assert.equal(r.done, 1);
  assert.equal(r.attempts, 3);
  const dir = path.join(p.root, 'stub-oracle', 'T01-1', '1');
  for (const a of ['1', '2']) {
    assert.ok(fs.existsSync(path.join(dir, 'attempts', a, 'usage.json')), `attempt ${a} usage kept`);
    assert.match(fs.readFileSync(path.join(dir, 'attempts', a, 'audit.txt'), 'utf8'), new RegExp(`attempt ${a}`));
  }
  // Input is 100 plus 200 plus 300, which gives 600. Output is 10 plus 20 plus 30, which gives 60.
  // Cache is 3 writes of 1 plus 3 reads of 2, which gives 9. At $1 per million, 669 tokens give $0.000669.
  // Wall time is 3 times 6 s, which gives 18 s, and 18 s divided by 60 gives 0.30 min.
  const csv = fs.readFileSync(path.join(p.root, 'costs.csv'), 'utf8').trim().split('\n');
  assert.deepEqual(csv.slice(1), ['U99,T01,stub-oracle,1,600,60,9,0.000669,0.000669,0.30,0']);
  assert.ok(lines.some(l => l.startsWith('rollouts run: 1, attempts run: 3, ')), lines.join('\n'));
});

test('D3: an openai usage of 200000 prompt tokens with 150000 cached converts to 50000 input and 150000 cache read', () => {
  const line = JSON.parse(VF_LINE);
  line.traces[0].calls = [{ usage: { prompt_tokens: 200000, completion_tokens: 900, prompt_tokens_details: { cached_tokens: 150000 } } }];
  delete line.num_input_tokens;
  delete line.num_output_tokens;
  const dir = path.join(tmp(), 'stub-openai', 'T01-1', '1');
  convertVf(JSON.stringify(line), dir, { model: 'stub/scripted', task: 'T01-1' });
  const u = JSON.parse(fs.readFileSync(path.join(dir, 'usage.json'), 'utf8'));
  assert.equal(u.input_tokens, 50000);
  assert.equal(u.cache_read_input_tokens, 150000);
  assert.equal(u.output_tokens, 900);
});

test('convertVf VOIDs a trace whose task id is not the planned task', () => {
  const dir = path.join(tmp(), 'stub-openai', 'T01-3', '1');
  const r = convertVf(VF_LINE, dir, { model: 'stub/scripted', task: 'T01-3' });
  assert.ok(r.void.some(v => /^VOID: the trace task id T01-1 is not the planned task T01-3$/.test(v)), r.void.join('\n'));
  assert.equal(drv.traceComplete(dir, { task: 'T01-3' }), false);
});

test('D4: a timeout, an error subtype and a missing result event each VOID, and the driver retries to done', async () => {
  const voidLines = ['VOID: the solve timed out after 900 s (exit 124)', 'VOID: the solve ended with result subtype error_during_execution', 'VOID: the transcript has no result event'];
  for (const voidLine of voidLines) {
    const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 });
    let n = 0;
    const exec = async (item, ctx) => {
      n += 1;
      writeTrace(ctx.dir, item);
      if (n === 1) { fs.appendFileSync(path.join(ctx.dir, 'audit.txt'), voidLine + '\n'); return { code: 2 }; }
      return { code: 0 };
    };
    const { deps: d, lines: log } = deps({ exec });
    await runPlan(p, d);
    assert.equal(n, 2, voidLine);
    const s = status(p)['stub-oracle/T01-1/1'];
    assert.deepEqual([s.state, s.attempts], ['done', 2], voidLine);
    assert.ok(log.some(l => l.startsWith('retry stub-oracle/T01-1/1') && l.includes(voidLine)), voidLine);
    assert.ok(fs.readFileSync(path.join(p.root, 'stub-oracle', 'T01-1', '1', 'attempts', '1', 'audit.txt'), 'utf8').includes(voidLine));
  }
});

test('a clean exit with null usage writes no done marker and is retried', async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 });
  let n = 0;
  const exec = async (item, ctx) => {
    n += 1;
    writeTrace(ctx.dir, item);
    if (n === 1) {
      const u = { _marker: MARKER, input_tokens: null, output_tokens: null, cache_creation_input_tokens: null, cache_read_input_tokens: null, num_turns: null, wall_s: null };
      fs.writeFileSync(path.join(ctx.dir, 'usage.json'), JSON.stringify(u) + '\n');
    }
    return { code: 0 };
  };
  const { deps: d, lines } = deps({ exec });
  await runPlan(p, d);
  assert.equal(n, 2);
  assert.ok(lines.some(l => /^retry stub-oracle\/T01-1\/1: attempt 1 ended with incomplete trace: .*null usage/.test(l)), lines.join('\n'));
});

test('D5: a folder with score.json and usage.json but no done marker is not done anywhere', async () => {
  const dir = tmp();
  const pricing = path.join(dir, 'pricing.json');
  fs.writeFileSync(pricing, JSON.stringify(PRICING));
  const planFile = path.join(dir, 'plan.json');
  const raw = { ...rawPlan(path.join(dir, 'out'), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 }), pricing };
  fs.writeFileSync(planFile, JSON.stringify(raw));
  const p = loadPlan(raw, PRICING, { dryRun: true });
  const [item] = expand(p);
  writeTrace(drv.rolloutDir(p, item), item);
  assert.equal(drv.planState(p)[0].state, 'pending');
  const listed = [];
  await main(['--plan', planFile, '--dry-run', '--list'], { exec: async () => ({ code: 1 }), log: l => listed.push(l) });
  assert.ok(listed.includes('stub-oracle/T01-1/1 pending attempts 0 harness claude'), listed.join('\n'));
  const none = fakeExec();
  const { deps: d0, lines: l0 } = deps({ exec: none.exec, shouldStop: () => true });
  await runPlan(p, d0);
  assert.equal(none.calls.length, 0);
  assert.ok(l0.some(l => / done: 0\/1$/.test(l)), l0.join('\n'));
  const f = fakeExec();
  const r = await runPlan(p, deps({ exec: f.exec }).deps);
  assert.equal(f.calls.length, 1);
  assert.equal(r.done, 1);
  assert.ok(fs.existsSync(path.join(drv.rolloutDir(p, item), 'done.json')));
});

test('D6: a holdout task with an out_root inside the public repo is refused before any call', async () => {
  const priv = tmp();
  const manifest = path.join(priv, 'holdout-manifest.csv');
  fs.writeFileSync(manifest, '');
  const outRoot = path.join(REPO, 'ops', 'proof', 'U41', 'never');
  const { planFile } = planFiles({ models: [MODELS[0]], tasks: ['T01-2'], out_root: outRoot, holdout_manifest: manifest });
  const f = fakeExec();
  const errs = [];
  try {
    const code = await main(['--plan', planFile, '--dry-run', '--unit', 'U99'], { exec: f.exec, privateRoot: priv, log: () => {}, error: l => errs.push(l) });
    assert.equal(code, 2);
    assert.equal(f.calls.length, 0);
    assert.equal(fs.existsSync(outRoot), false);
    assert.match(errs.join('\n'), /holdout/);
  } finally {
    fs.rmSync(outRoot, { recursive: true, force: true });
  }
});

test('D6: loadPlan refuses holdout plans with a bad manifest, an out_root outside judge-c-private or the openai harness', () => {
  const priv = tmp();
  const manifest = path.join(priv, 'manifest.csv');
  fs.writeFileSync(manifest, '');
  const base = { models: [MODELS[0]], tasks: ['T01-2'], out_root: path.join(priv, 'traces'), holdout_manifest: manifest };
  const repo = fakeRepo();
  const load = over => loadPlan(rawPlan('/unused', { ...base, ...over }), PRICING, { dryRun: true, privateRoot: priv, repo });
  assert.doesNotThrow(() => load({}));
  assert.throws(() => load({ holdout_manifest: undefined }), /holdout task T01-2 needs holdout_manifest/);
  assert.throws(() => load({ holdout_manifest: 'manifest.csv' }), /holdout_manifest must be an absolute path/);
  assert.throws(() => load({ holdout_manifest: path.join(tmp(), 'x.csv') }), /holdout_manifest must sit inside/);
  assert.throws(() => load({ holdout_manifest: path.join(priv, 'absent.csv') }), /holdout_manifest is not a file/);
  assert.throws(() => load({ out_root: tmp() }), /holdout tasks need an out_root inside/);
  assert.throws(() => load({ models: [MODELS[2]] }), /holdout .*openai/);
  assert.throws(() => load({ tasks: ['T99-1'] }), /unknown task T99-1/);
  if (process.platform === 'win32') {
    assert.throws(() => load({ out_root: path.join(repo.toUpperCase(), 'x') }), /holdout tasks need an out_root outside the public repo/);
  }
});

test('D6: a holdout task with an out_root under judge-c-private passes --holdout-manifest to run_one', () => {
  const priv = tmp();
  const manifest = path.join(priv, 'manifest.csv');
  fs.writeFileSync(manifest, '');
  const raw = rawPlan(path.join(priv, 'traces'), { models: [MODELS[0]], tasks: ['T01-1', 'T01-2'], rollouts: 1, holdout_manifest: manifest });
  const p = loadPlan(raw, PRICING, { dryRun: true, privateRoot: priv, repo: fakeRepo() });
  const [pub, held] = expand(p);
  const ctx = { root: p.root, unit: 'U41' };
  const a = drv.runOneArgs(held, ctx);
  const i = a.indexOf('--holdout-manifest');
  assert.ok(i > 0, a.join(' '));
  assert.equal(a[i + 1], manifest);
  assert.ok(a.includes('T01-2'));
  assert.equal(drv.runOneArgs(pub, ctx).includes('--holdout-manifest'), false);
});

// R44: a plan's sandbox_host sends public rollouts to that host through run_one --sandbox-host.
// Holdout rollouts never get it, so holdout tasks stay on the laptop.
test('R44: plan sandbox_host passes --sandbox-host to public rollouts only, and a bad alias is refused', () => {
  const priv = tmp();
  const manifest = path.join(priv, 'manifest.csv');
  fs.writeFileSync(manifest, '');
  const raw = rawPlan(path.join(priv, 'traces'), { models: [MODELS[0]], tasks: ['T01-1', 'T01-2'], rollouts: 1, holdout_manifest: manifest, sandbox_host: 'kamrui' });
  const p = loadPlan(raw, PRICING, { dryRun: true, privateRoot: priv, repo: fakeRepo() });
  assert.equal(p.sandboxHost, 'kamrui');
  const [pub, held] = expand(p);
  const ctx = { root: p.root, unit: 'U41', sandboxHost: p.sandboxHost };
  const a = drv.runOneArgs(pub, ctx);
  assert.equal(a[a.indexOf('--sandbox-host') + 1], 'kamrui', a.join(' '));
  assert.equal(drv.runOneArgs(held, ctx).includes('--sandbox-host'), false);
  assert.equal(drv.runOneArgs(pub, { root: p.root, unit: 'U41' }).includes('--sandbox-host'), false, 'no host, no flag');
  assert.throws(() => loadPlan({ ...raw, sandbox_host: 'kamrui extra' }, PRICING, { dryRun: true, privateRoot: priv, repo: fakeRepo() }), /sandbox_host/);
});

// ---------- U46: infra tries, VOID only for harness faults, timeouts, per-plan costs and quiet holdout logs ----------

const argOf = (args, flag) => args[args.indexOf(flag) + 1];

// A fake io.run for the claude harness. behave gets the rollout's key, its call count, a fixture item and its folder.
function claudeIo(kept, behave) {
  const calls = [];
  const io = {
    keptRoot: () => kept,
    run: async (cmd, args, opts) => {
      const model = argOf(args, '--model');
      const task = argOf(args, '--task');
      const idx = Number(argOf(args, '--rollout'));
      const key = `${model}/${task}/${idx}`;
      calls.push(key);
      const item = { key, model: { key: model, model_id: model }, task, idx };
      return behave({ key, n: calls.filter(k => k === key).length, item, dir: path.join(argOf(args, '--out'), model, task, String(idx)), unit: argOf(args, '--unit'), opts });
    },
  };
  return { io, calls };
}

const readStatusAt = dir => JSON.parse(fs.readFileSync(path.join(dir, 'out', 'dry-run', 'status.json'), 'utf8'));

test('D1: claude tries that exit 10 use no attempt, end void_infra, and a rerun without --fresh retries only them', LOOP, async () => {
  const { dir, planFile } = planFiles({ models: [MODELS[0]], rollouts: 2 });
  const kept = path.join(dir, 'kept');
  const bad = 'stub-oracle/T01-1/2';
  const first = claudeIo(kept, ({ key, item, dir: d }) => {
    if (key === bad) return { code: 10, stdout: '', stderr: 'sandbox up failed (exit 1)' };
    writeTrace(d, item);
    return { code: 0, stdout: '', stderr: '' };
  });
  const lines = [];
  const code1 = await main(['--plan', planFile, '--dry-run', '--unit', 'U99'], { io: first.io, log: l => lines.push(l), error: l => lines.push(l) });
  assert.equal(code1, 1);
  assert.equal(first.calls.filter(k => k === bad).length, 3);
  const s1 = readStatusAt(dir);
  assert.deepEqual([s1[bad].state, s1[bad].attempts], ['void_infra', 0]);
  assert.equal(s1['stub-oracle/T01-1/1'].state, 'done');
  assert.ok(lines.some(l => /^void_infra: 1 /.test(l)), lines.join('\n'));
  const doneFile = path.join(dir, 'out', 'dry-run', 'stub-oracle', 'T01-1', '1', 'done.json');
  const before = fs.readFileSync(doneFile);
  const listed = [];
  assert.equal(await main(['--plan', planFile, '--dry-run', '--list'], { io: first.io, log: l => listed.push(l) }), 0);
  assert.ok(listed.includes(`${bad} void_infra attempts 0 harness claude`), listed.join('\n'));
  assert.ok(listed.includes('rollouts planned: 2, done: 1, failed: 0, pending: 0'), listed.join('\n'));
  assert.ok(listed.some(l => /^void_infra: 1/.test(l)), listed.join('\n'));
  const second = claudeIo(kept, ({ item, dir: d }) => { writeTrace(d, item); return { code: 0, stdout: '', stderr: '' }; });
  const code2 = await main(['--plan', planFile, '--dry-run', '--unit', 'U99'], { io: second.io, log: () => {}, error: () => {} });
  assert.equal(code2, 0);
  assert.deepEqual(second.calls, [bad]);
  assert.deepEqual(fs.readFileSync(doneFile), before, 'the done rollout stays untouched');
  const s2 = readStatusAt(dir);
  assert.deepEqual([s2[bad].state, s2[bad].attempts], ['done', 1]);
});

test('D1: an openai rollout whose api key variable is unset ends void_infra without calling vf-run', LOOP, async () => {
  const keyVar = 'JUDGE_C_U46_UNSET_KEY';
  delete process.env[keyVar];
  const model = { key: 'oa-test', harness: 'openai', model_id: 'test/model', base_url: 'http://127.0.0.1:9/v1', api_key_env: keyVar };
  const { dir, planFile } = planFiles({ models: [model], proxy: { rpm: 10, tpm: null } }, { 'oa-test': STUB_PRICE });
  let bashCalls = 0;
  const io = { wslBash: async () => { bashCalls += 1; return { code: 0, stdout: '', stderr: '' }; } };
  const lines = [];
  const code = await main(['--plan', planFile, '--unit', 'U99'], { io, log: l => lines.push(l), error: l => lines.push(l) });
  assert.equal(code, 1);
  assert.equal(bashCalls, 0);
  const s = readStatusAt(dir)['oa-test/T01-1/1'];
  assert.deepEqual([s.state, s.attempts], ['void_infra', 0]);
  assert.match(s.last_error, /JUDGE_C_U46_UNSET_KEY is not set/);
});

test('D5: a FAIL trace with exit 0 is done at score 0 after 1 attempt, never retried', async () => {
  const p = plan(tmp(), { models: [MODELS[0]], tasks: ['T01-1'], rollouts: 1 });
  let n = 0;
  const exec = async (item, ctx) => {
    n += 1;
    writeTrace(ctx.dir, item);
    fs.appendFileSync(path.join(ctx.dir, 'audit.txt'), 'FAIL: the solve timed out after 900 s (exit 124)\n');
    fs.writeFileSync(path.join(ctx.dir, 'score.json'), JSON.stringify({ _marker: MARKER, task_id: item.task, score: 0, grader_score: 1 }) + '\n');
    return { code: 0 };
  };
  await runPlan(p, deps({ exec }).deps);
  assert.equal(n, 1);
  const s = status(p)['stub-oracle/T01-1/1'];
  assert.deepEqual([s.state, s.score, s.attempts], ['done', 0, 1]);
});

test('D5: convertVf grades a provider 400 for a malformed function call as score 0 with no VOID', () => {
  const line = JSON.parse(VF_LINE);
  delete line.traces[0].rewards;
  line.traces[0].ok = false;
  line.traces[0].stop_condition = 'error';
  line.errors = ["openai.BadRequestError: Error code: 400 - [{'error': {'code': 400, 'message': 'MALFORMED_FUNCTION_CALL', 'status': 'INVALID_ARGUMENT'}}]"];
  const dir = path.join(tmp(), 'm', 'T01-1', '1');
  const r = convertVf(JSON.stringify(line), dir, { model: 'test/model', task: 'T01-1' });
  assert.deepEqual(r.void, []);
  assert.equal(r.score, 0);
  assert.equal(JSON.parse(fs.readFileSync(path.join(dir, 'score.json'), 'utf8')).score, 0);
  assert.match(fs.readFileSync(path.join(dir, 'audit.txt'), 'utf8'), /^FAIL: /m);
  assert.equal(drv.traceComplete(dir, { task: 'T01-1' }), true);
  const other = JSON.parse(VF_LINE);
  delete other.traces[0].rewards;
  other.errors = ['ProviderError: All connection attempts failed'];
  const r2 = convertVf(JSON.stringify(other), path.join(tmp(), 'm', 'T01-1', '1'), { model: 'test/model', task: 'T01-1' });
  assert.ok(r2.void.length > 0, 'a connection error stays VOID');
});

test('D6: rateLimitFromTranscript treats an is_error result about a usage or rate limit as a rate limit', () => {
  const hit = JSON.stringify({ type: 'result', subtype: 'success', is_error: true, result: 'Claude AI usage limit reached' });
  assert.notEqual(rateLimitFromTranscript(hit), null);
  const graded = JSON.stringify({ type: 'result', subtype: 'success', is_error: false, result: 'the rate limit table is done' });
  assert.equal(rateLimitFromTranscript(graded), null);
});

test('D6: a claude try with a rejected rate_limit_event and a VOID audit is requeued with no attempt used, then done', LOOP, async () => {
  const { dir, planFile } = planFiles({ models: [MODELS[1]] });
  const kept = path.join(dir, 'kept');
  let doneBeforeSecond = null;
  const c = claudeIo(kept, ({ n, item, dir: d, unit }) => {
    if (n === 1) {
      const raw = path.join(kept, `${unit}-stub-noop-T01-1-1-try1`, 'raw');
      fs.mkdirSync(raw, { recursive: true });
      fs.writeFileSync(path.join(raw, 'transcript.jsonl'), [
        JSON.stringify({ type: 'rate_limit_event', rate_limit_info: { status: 'rejected' } }),
        JSON.stringify({ type: 'result', subtype: 'success', is_error: true, result: 'usage limit reached' }),
      ].join('\n') + '\n');
      writeTrace(d, item, { voidLine: true });
      return { code: 2, stdout: '', stderr: '' };
    }
    doneBeforeSecond = fs.existsSync(path.join(d, 'done.json'));
    writeTrace(d, item);
    return { code: 0, stdout: '', stderr: '' };
  });
  const lines = [];
  const code = await main(['--plan', planFile, '--dry-run', '--unit', 'U99'], { io: c.io, log: l => lines.push(l), error: l => lines.push(l), runDeps: { rateFloorMs: 0, ...fakeClock() } });
  assert.equal(code, 0, lines.join('\n'));
  assert.equal(c.calls.length, 2);
  assert.equal(doneBeforeSecond, false, 'the rate-limited try wrote no done.json');
  const s = readStatusAt(dir)['stub-noop/T01-1/1'];
  assert.deepEqual([s.state, s.attempts], ['done', 1]);
});

test('D7: the driver per-rollout timeout is greater than the sum of the run_one stage timeouts', () => {
  const stages = run1.STAGE_TIMEOUTS_MS;
  assert.ok(stages && typeof stages === 'object', 'run_one exports STAGE_TIMEOUTS_MS');
  const sum = Object.values(stages).reduce((s, v) => s + v, 0);
  assert.ok(sum > 0);
  assert.ok(drv.CLAUDE_ROLLOUT_TIMEOUT_MS > sum, `driver ${drv.CLAUDE_ROLLOUT_TIMEOUT_MS} ms, stages ${sum} ms`);
});

test('D7: the run_one runner stage outlasts RUN_TIMEOUT plus LOCK_WAIT_S, both read from the runner script defaults', () => {
  const text = fs.readFileSync(path.join(HERE, '..', 'claude_mcp_runner.sh'), 'utf8');
  const def = k => { const m = new RegExp(`^${k}="\\$\\{${k}:-(\\d+)\\}"`, 'm').exec(text); return m ? Number(m[1]) : null; };
  const runS = def('RUN_TIMEOUT');
  const lockS = def('LOCK_WAIT_S');
  assert.ok(runS > 0 && lockS > 0, `RUN_TIMEOUT ${runS}, LOCK_WAIT_S ${lockS}`);
  assert.ok(run1.STAGE_TIMEOUTS_MS?.runner > (runS + lockS) * 1000, `runner stage ${run1.STAGE_TIMEOUTS_MS?.runner} ms`);
});

test('D8: two plans on one out_root each write <out_root>/<id>/costs.csv, and each row keeps its rollout unit', async () => {
  const outRoot = tmp();
  const pa = plan(outRoot, { id: 'plan-a', models: [MODELS[0]], tasks: ['T01-1'], rollouts: 2 });
  const pb = plan(outRoot, { id: 'plan-b', models: [MODELS[1]], tasks: ['T01-1'], rollouts: 1 });
  let stop = false;
  const f1 = fakeExec();
  await runPlan(pa, deps({ unit: 'U41', exec: async (i, c) => { const r = await f1.exec(i, c); stop = true; return r; }, shouldStop: () => stop }).deps);
  await runPlan(pa, deps({ unit: 'U99', exec: fakeExec().exec }).deps);
  await runPlan(pb, deps({ unit: 'U99', exec: fakeExec().exec }).deps);
  const rows = id => fs.readFileSync(path.join(outRoot, id, 'costs.csv'), 'utf8').trim().split('\n').slice(1).map(l => l.split(',').slice(0, 4).join(',')).sort();
  assert.deepEqual(rows('plan-a'), ['U41,T01,stub-oracle,1', 'U99,T01,stub-oracle,1']);
  assert.deepEqual(rows('plan-b'), ['U99,T01,stub-noop,1']);
  assert.equal(fs.existsSync(path.join(outRoot, 'costs.csv')), false);
});

test('D8: a holdout plan run prints only counts, with no task id, score or stderr tail', LOOP, async () => {
  const priv = tmp();
  const manifest = path.join(priv, 'manifest.csv');
  fs.writeFileSync(manifest, '');
  const { planFile } = planFiles({ models: [MODELS[0]], tasks: ['T01-2'], out_root: path.join(priv, 'traces'), holdout_manifest: manifest });
  const c = claudeIo(path.join(priv, 'kept'), ({ item, dir: d, opts }) => {
    opts.onLine('sandbox up: jc-u99-t01-2-r1-abcdef for T01-2 (T01)');
    opts.onLine('score: 1.0');
    writeTrace(d, item);
    return { code: 0, stdout: 'score: 1.0\n', stderr: 'tail-text' };
  });
  const lines = [];
  const code = await main(['--plan', planFile, '--dry-run', '--unit', 'U99'], { io: c.io, privateRoot: priv, repo: fakeRepo(), log: l => lines.push(l), error: l => lines.push(l) });
  assert.equal(code, 0, lines.join('\n'));
  assert.equal(c.calls.length, 1);
  const text = lines.join('\n');
  assert.doesNotMatch(text, /T01-2/);
  assert.doesNotMatch(text, /score/);
  assert.doesNotMatch(text, /tail-text/);
  assert.ok(lines.some(l => / done: 1\/1$/.test(l)), text);
});

// ---------- V2-06: a plan's manifest names v2 tasks without touching evals/task-manifest.csv ----------

const V2_HEAD = 'task_id,template,trade,split,seed,tier,difficulty,difficulty_score,oracle_calls,long_horizon,canary';
function v2Repo(rows = ['T11-1,T11,Submittal review clock,public,0,medium,medium,24,25,yes,c']) {
  const repo = fakeRepo();
  fs.mkdirSync(path.join(repo, 'evals', 'v2'), { recursive: true });
  fs.writeFileSync(path.join(repo, 'evals', 'v2', 'task-manifest.csv'), [V2_HEAD, ...rows].join('\n') + '\n');
  return repo;
}

test('V2-06: plan manifest resolves its tasks and passes --manifest to run_one', () => {
  const repo = v2Repo();
  const raw = rawPlan(path.join(repo, 'runs'), { models: [MODELS[0]], tasks: ['T11-1'], rollouts: 1, manifest: 'evals/v2/task-manifest.csv' });
  const p = loadPlan(raw, PRICING, { dryRun: true, repo });
  const want = path.join(repo, 'evals', 'v2', 'task-manifest.csv');
  assert.equal(p.manifest, want);
  const [item] = expand(p);
  assert.equal(item.template, 'T11');
  const a = drv.runOneArgs(item, { root: p.root, unit: 'V2-06', manifest: p.manifest });
  assert.equal(a[a.indexOf('--manifest') + 1], want, a.join(' '));
  assert.throws(() => loadPlan({ ...raw, tasks: ['T01-1'] }, PRICING, { dryRun: true, repo }), /unknown task T01-1: evals\/v2\/task-manifest.csv has no row for it/);
});

test('V2-06: a plan without manifest keeps the v1 manifest and passes no --manifest', () => {
  const p = plan('/x');
  assert.equal(p.manifest, null);
  assert.equal(drv.runOneArgs(expand(p)[0], { root: p.root, unit: 'U1', manifest: p.manifest }).includes('--manifest'), false);
});

test('V2-06: plan manifest refuses a path outside the repo, a holdout row, sandbox_host and the openai harness', () => {
  const repo = v2Repo(['T11-1,T11,Submittal review clock,public,0,medium,medium,24,25,yes,c', 'T11-9,T11,x,holdout,private,hard,hard,53,private,private,c']);
  const base = rawPlan(path.join(repo, 'runs'), { models: [MODELS[0]], tasks: ['T11-1'], rollouts: 1, manifest: 'evals/v2/task-manifest.csv' });
  const load = over => loadPlan({ ...base, ...over }, PRICING, { dryRun: true, repo });
  assert.throws(() => load({ manifest: '../outside.csv' }), /plan manifest must be a csv inside the repo/);
  assert.throws(() => load({ tasks: ['T11-9'] }), /plan manifest task T11-9 is holdout; a manifest plan runs public tasks only/);
  assert.throws(() => load({ sandbox_host: 'kamrui' }), /a manifest plan runs its sandboxes locally/);
  assert.throws(() => load({ models: [MODELS[2]] }), /vf-run loads only the v1 manifest/);
});
