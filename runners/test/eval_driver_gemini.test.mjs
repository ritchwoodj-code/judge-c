// C2 Unit 5: the openai leg behind runners/gemini_proxy.py. Every test injects io, so none starts WSL, Docker,
// the proxy or a model.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import * as drv from '../eval_driver.mjs';
import { toWsl } from '../run_one.mjs';

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'judge-c-gemini-'));
const STUB_PRICE = { input_per_mtok: 0, output_per_mtok: 0, cache_write_per_mtok: 0, cache_read_per_mtok: 0, billing: 'stub' };
const PIN = 'gemini-3.8-flash';
const REAL = { key: PIN, harness: 'openai', model_id: PIN, base_url: 'https://generativelanguage.googleapis.com/v1beta/openai/', api_key_env: 'JUDGE_C_C2_TEST_KEY', served_model_check: true };
const STUB = { key: 'stub-openai', harness: 'openai', model_id: 'stub/scripted', base_url: 'stub', api_key_env: 'JUDGE_C_STUB_KEY' };
const PRICING = { [PIN]: STUB_PRICE, 'stub-openai': STUB_PRICE, 'stub-oracle': STUB_PRICE };
const PROXY_URL = 'http://127.0.0.1:4555';
const LOOP = { timeout: 30e3 };
// ops/schedule is private; the public tree skips the tests that import it.
const SCHEDULE = path.join(import.meta.dirname, '..', '..', 'ops', 'schedule');
const NO_SCHEDULE = !fs.existsSync(SCHEDULE) && 'ops/schedule is private and absent here';

function fakeClock() {
  let t = 1_000_000;
  return { now: () => t, sleep: ms => { t += Math.max(0, ms); return new Promise(res => setImmediate(res)); } };
}

// One vf-run traces.jsonl line for task, with a reward, a stop condition and optional errors.
function vfLine(task, { reward = 1, stop = 'agent_completed', errors = [], ok = true, wall = 10 } = {}) {
  return JSON.stringify({
    task: { data: { id: task } }, ok, errors: [],
    traces: [{
      tools: [{ name: 'judge_c_tools_sql_query' }],
      nodes: [{ message: { role: 'user', content: 'p' } }, { message: { role: 'assistant', content: 'Done.' } }],
      calls: [{ usage: { prompt_tokens: 100, completion_tokens: 10 } }],
      ...(reward === null ? {} : { rewards: { outcome: { score: reward } } }),
      ok, errors, stop_condition: stop, is_timeout: stop.endsWith('_timeout'),
      timing: wall === null ? {} : { start: 10, scoring: { end: 10 + wall } },
    }],
  });
}

const state = (over = {}, rollout = {}) => ({
  rollout: { label: 'x', requests: 3, upstream_tries: 3, wait_ms: 0, pace_ms: 0, retries_429: 0, retries_5xx: 0,
    prompt_tokens: 100, completion_tokens: 10, cached_tokens: 0, statuses: { 200: 3 }, served_models: [PIN], ...rollout },
  daily_exhausted: false, reset_at: null, reset_at_ms: null, totals: {}, ...over,
});

function planFile(over = {}) {
  const dir = tmp();
  const pricing = path.join(dir, 'pricing.json');
  fs.writeFileSync(pricing, JSON.stringify(PRICING));
  const raw = { id: 'c2', out_root: path.join(dir, 'out'), pricing, rollouts: 1, tasks: ['T01-1'], models: [REAL], proxy: { rpm: 10, tpm: null }, ...over };
  const f = path.join(dir, 'plan.json');
  fs.writeFileSync(f, JSON.stringify(raw));
  return { dir, f, root: path.join(raw.out_root, raw.id) };
}

// A scripted wslBash: each call plays the next step's trace and proxy state lines, and records the script.
function fakeIo(steps) {
  const calls = [];
  const proxyStarts = [];
  return {
    calls, proxyStarts,
    io: {
      stubUrl: async () => 'http://127.0.0.1:4999/v1',
      proxyUrl: async (model, opts) => { proxyStarts.push({ key: model.key, ...opts }); return PROXY_URL; },
      wslBash: async (script, opts) => {
        const step = steps[Math.min(calls.length, steps.length - 1)];
        calls.push(script);
        if (step.trace) opts.onLine(`judge-c-vf-trace: ${step.trace}`);
        for (const l of step.lines ?? []) opts.onLine(l);
        if (step.state) opts.onLine(`judge-c-proxy-state: ${JSON.stringify(step.state)}`);
        return { code: step.code ?? 0, stdout: '', stderr: '' };
      },
    },
  };
}

async function runMain(f, io, extra = [], deps = {}) {
  const lines = [];
  process.env.JUDGE_C_C2_TEST_KEY = 'never-printed-c2-key';
  try {
    const code = await drv.main(['--plan', f, '--unit', 'U99', ...extra], { io, log: l => lines.push(l), error: l => lines.push(l), runDeps: { rateFloorMs: 0, ...fakeClock(), ...deps } });
    return { code, lines };
  } finally {
    delete process.env.JUDGE_C_C2_TEST_KEY;
  }
}

const statusOf = root => JSON.parse(fs.readFileSync(path.join(root, 'status.json'), 'utf8'));

// ---------- vfScript ----------

test('vfScript adds the turn cap, the rollout timeout, no network notice and the proxy base url', () => {
  const s = drv.vfScript({ unit: 'U99', label: `${PIN}.T01-1.1`, model: PIN, task: 'T01-1', baseUrl: PROXY_URL, keyVar: 'K', keptName: 'k1', requestsLog: '/mnt/c/x/T01-1/1/requests.jsonl' });
  assert.match(s, / --env\.agent\.max-turns 60 /);
  assert.match(s, / --env\.agent\.timeout\.rollout 900 /);
  assert.match(s, / --env\.agent\.network-notice False /);
  assert.match(s, /--client\.base-url 'http:\/\/127\.0\.0\.1:4555'/);
  assert.match(s, /_judge_c\/rollout/);
  assert.ok(s.includes("'/mnt/c/x/T01-1/1/requests.jsonl'"));
  assert.match(s, /judge-c-proxy-state: /);
  assert.doesNotMatch(s, /holdout-manifest/);
  assert.match(s, /KEPT="\$HOME\/\.judge-c-vf-kept\/k1"/);
});

test('vfScript takes no holdout manifest, since C2 runs public tasks only, and writes -o under keptRoot', () => {
  const s = drv.vfScript({ unit: 'U99', label: 'l', model: PIN, task: 'T01-1', baseUrl: PROXY_URL, keyVar: 'K', keptName: 'k1', requestsLog: '/mnt/c/p/requests.jsonl', keptRoot: '/mnt/c/k' });
  assert.doesNotMatch(s, /holdout/);
  assert.ok(s.includes("KEPT='/mnt/c/k'/k1"), s);
});

// ---------- order ----------

test('order rollout-major runs rollout 1 of every task before rollout 2, and task-major stays the default', () => {
  const base = { id: 'o', out_root: tmp(), pricing: 'x', rollouts: 2, tasks: ['T01-1', 'T01-3'], models: [{ key: 'stub-oracle', harness: 'claude', model_id: 'stub-oracle' }] };
  const keys = over => drv.expand(drv.loadPlan({ ...base, ...over }, PRICING, { dryRun: true })).map(i => `${i.task}/${i.idx}`);
  assert.deepEqual(keys({ order: 'rollout-major' }), ['T01-1/1', 'T01-3/1', 'T01-1/2', 'T01-3/2']);
  assert.deepEqual(keys({}), ['T01-1/1', 'T01-1/2', 'T01-3/1', 'T01-3/2']);
  assert.throws(() => keys({ order: 'random' }), /order must be task-major or rollout-major/);
});

// ---------- no Gemini holdout ----------

// Joseph decided C2 runs public tasks only: no Gemini holdout on any key.
test('a holdout task or a holdout_manifest with an openai model is refused by --list and by a run, with no spawn', LOOP, async () => {
  const priv = tmp();
  const manifest = path.join(priv, 'manifest.csv');
  fs.writeFileSync(manifest, '');
  const plans = [
    { tasks: ['T01-2'], holdout_manifest: manifest, out_root: path.join(priv, 'runs'), vf_kept: path.join(priv, 'vf-kept') },
    { holdout_manifest: manifest },
    { tasks: ['T01-2'], holdout_manifest: manifest, out_root: path.join(priv, 'runs'), models: [STUB] },
  ];
  for (const over of plans) {
    const { f, root } = planFile(over);
    for (const extra of [['--list'], [], ['--dry-run']]) {
      const io = fakeIo([{ trace: vfLine('T01-2'), state: state() }]);
      const lines = [];
      process.env.JUDGE_C_C2_TEST_KEY = 'never-printed-c2-key';
      const code = await drv.main(['--plan', f, ...extra], { io: io.io, privateRoot: priv, log: l => lines.push(l), error: l => lines.push(l), runDeps: fakeClock() });
      delete process.env.JUDGE_C_C2_TEST_KEY;
      assert.notEqual(code, 0, `${JSON.stringify(over)} ${extra}`);
      assert.deepEqual([io.calls.length, io.proxyStarts.length], [0, 0]);
      const real = (over.models ?? [REAL])[0].model_id !== 'stub/scripted';
      assert.match(lines.join('\n'), extra[0] === '--dry-run' && real ? /--dry-run allows only stub models/ : /holdout .*claude harness only/);
      assert.equal(fs.existsSync(path.join(root, 'status.json')), false);
      assert.equal(fs.existsSync(path.join(priv, 'runs', 'c2')), false);
    }
  }
});

// ---------- --fresh ----------

test('--fresh is refused on an openai plan once a done.json exists for a non-stub model, and the folder stays', async () => {
  const { f, root } = planFile();
  const done = path.join(root, PIN, 'T01-1', '1', 'done.json');
  fs.mkdirSync(path.dirname(done), { recursive: true });
  fs.writeFileSync(done, '{}\n');
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state() }]);
  const r = await runMain(f, io.io, ['--fresh']);
  assert.equal(r.code, 2);
  assert.match(r.lines.join('\n'), /--fresh .*done/);
  assert.ok(fs.existsSync(done));
  assert.equal(io.calls.length, 0);
});

test('--fresh still clears a plan whose done.json files all belong to stub models', async () => {
  const { f, root } = planFile({ models: [STUB] });
  const done = path.join(root, 'stub-openai', 'T01-1', '1', 'done.json');
  fs.mkdirSync(path.dirname(done), { recursive: true });
  fs.writeFileSync(done, '{}\n');
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state({}, { served_models: ['stub/scripted'] }) }]);
  const r = await runMain(f, io.io, ['--fresh', '--dry-run']);
  assert.equal(r.code, 0, r.lines.join('\n'));
  assert.equal(io.calls.length, 1);
});

// ---------- proxy start, rpm and concurrency ----------

test('a real openai run starts the proxy with the plan rpm and tpm, and a stub run proxies the stub', LOOP, async () => {
  const real = planFile({ proxy: { rpm: 12, tpm: 90000 } });
  const a = fakeIo([{ trace: vfLine('T01-1'), state: state() }]);
  assert.equal((await runMain(real.f, a.io)).code, 0);
  assert.deepEqual(a.proxyStarts, [{ key: PIN, upstream: REAL.base_url, rpm: 12, tpm: 90000 }]);
  assert.match(a.calls[0], /--client\.base-url 'http:\/\/127\.0\.0\.1:4555'/);
  const stub = planFile({ models: [STUB], proxy: undefined });
  const b = fakeIo([{ trace: vfLine('T01-1'), state: state({}, { served_models: ['stub/scripted'] }) }]);
  assert.equal((await runMain(stub.f, b.io, ['--dry-run'])).code, 0);
  assert.deepEqual(b.proxyStarts, [{ key: 'stub-openai', upstream: 'http://127.0.0.1:4999/v1', rpm: drv.STUB_RPM, tpm: null }]);
});

test('a real openai run refuses a missing proxy rpm, yet --list still prints the plan', async () => {
  const { f } = planFile({ proxy: { rpm: null, tpm: null } });
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state() }]);
  const r = await runMain(f, io.io);
  assert.equal(r.code, 2);
  assert.match(r.lines.join('\n'), /proxy\.rpm/);
  assert.equal(io.calls.length, 0);
  assert.equal((await runMain(f, io.io, ['--list'])).code, 0);
});

test('a real openai run refuses --concurrency above 1', async () => {
  const { f } = planFile();
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state() }]);
  const r = await runMain(f, io.io, ['--concurrency', '2']);
  assert.equal(r.code, 2);
  assert.match(r.lines.join('\n'), /concurrency/);
});

// ---------- classification ----------

test('daily exhaustion uses no attempt, writes resume_after and exits 3 without starting the next rollout', LOOP, async () => {
  const { f, root } = planFile({ tasks: ['T01-1', 'T01-3'] });
  const io = fakeIo([{ code: 1, lines: ['openai.RateLimitError: Error code: 429 - RESOURCE_EXHAUSTED'], state: state({ daily_exhausted: true, reset_at: '2026-12-02T08:00:00Z', reset_at_ms: 1796198400000 }, { statuses: { 429: 1 } }) }]);
  const r = await runMain(f, io.io);
  assert.equal(r.code, 3, r.lines.join('\n'));
  assert.equal(io.calls.length, 1);
  const s = statusOf(root)[`${PIN}/T01-1/1`];
  assert.deepEqual([s.state, s.attempts], ['pending', 0]);
  const resume = JSON.parse(fs.readFileSync(path.join(root, 'resume_after.json'), 'utf8'));
  assert.equal(resume.resume_after_ms, 1796198400000);
  assert.equal(resume.resume_after, '2026-12-02T08:00:00Z');
});

test('a VOID after the proxy passed a 503 through is transient: no attempt, then void_infra', LOOP, async () => {
  const { f, root } = planFile();
  const io = fakeIo([{ code: 1, trace: vfLine('T01-1', { reward: null, ok: false, errors: [{ type: 'ProviderError', status_code: 503 }] }), state: state({}, { statuses: { 200: 2, 503: 1 } }) }]);
  const r = await runMain(f, io.io);
  assert.equal(io.calls.length, drv.INFRA_TRIES);
  const s = statusOf(root)[`${PIN}/T01-1/1`];
  assert.deepEqual([s.state, s.attempts], ['void_infra', 0]);
  assert.match(s.last_error, /503/);
  assert.equal(r.code, 1);
});

// F1: a timeout grades FAIL 0 when the solve itself used the budget: wall time minus provider and pacing waits
// reaches the 900 s rollout timeout less a 60 s margin. Otherwise the waits ate the budget, and the try is infra.
test('a timeout whose own solve time reached the budget grades FAIL at score 0, even when the grader gave a reward', LOOP, async () => {
  const { f, root } = planFile();
  const io = fakeIo([{ trace: vfLine('T01-1', { reward: 1, stop: 'agent_timeout', wall: 905 }), state: state({}, { wait_ms: 0, pace_ms: 0 }) }]);
  const r = await runMain(f, io.io);
  assert.equal(io.calls.length, 1);
  const dir = path.join(root, PIN, 'T01-1', '1');
  assert.ok(fs.existsSync(path.join(dir, 'done.json')), r.lines.join('\n'));
  assert.equal(JSON.parse(fs.readFileSync(path.join(dir, 'score.json'), 'utf8')).score, 0);
  assert.match(fs.readFileSync(path.join(dir, 'audit.txt'), 'utf8'), /^FAIL: the solve hit the 900 s rollout timeout with 905 s of its own solve time$/m);
  assert.equal(statusOf(root)[`${PIN}/T01-1/1`].attempts, 1);
});

test('ordinary pacing no longer blocks the FAIL-0 rule: 36 s of waits still leaves 869 s of solve time', LOOP, async () => {
  const { f, root } = planFile();
  const io = fakeIo([{ trace: vfLine('T01-1', { reward: 0, stop: 'agent_timeout', wall: 905 }), state: state({}, { wait_ms: 30000, pace_ms: 6000 }) }]);
  await runMain(f, io.io);
  const dir = path.join(root, PIN, 'T01-1', '1');
  assert.ok(fs.existsSync(path.join(dir, 'done.json')));
  assert.match(fs.readFileSync(path.join(dir, 'audit.txt'), 'utf8'), /^FAIL: the solve hit the 900 s rollout timeout with 869 s of its own solve time$/m);
});

test('a timeout where waits ate the budget is transient and uses no attempt', LOOP, async () => {
  const { f, root } = planFile();
  const io = fakeIo([{ trace: vfLine('T01-1', { reward: 0, stop: 'agent_timeout', wall: 905 }), state: state({}, { wait_ms: 155000 }) }]);
  await runMain(f, io.io);
  const s = statusOf(root)[`${PIN}/T01-1/1`];
  assert.deepEqual([s.state, s.attempts], ['void_infra', 0]);
  assert.match(s.last_error, /155000 ms of provider and pacing waits left 750 s of solve time/);
});

test('a timeout with no wall time in the trace is transient', LOOP, async () => {
  const dir = path.join(tmp(), 'r');
  const c = drv.convertVf(vfLine('T01-1', { reward: 0, stop: 'agent_timeout', wall: null }), dir, { model: PIN, task: 'T01-1', proxy: state().rollout, pin: PIN });
  assert.equal(c.transient, 'the solve hit the rollout timeout with no wall time to check');
});

test('a served-model mismatch VOIDs the rollout and stops the run before the next rollout', LOOP, async () => {
  const { f, root } = planFile({ tasks: ['T01-1', 'T01-3'] });
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state({}, { served_models: ['gemini-3.6-flash'] }) }]);
  const r = await runMain(f, io.io);
  assert.equal(r.code, 1);
  assert.equal(io.calls.length, 1);
  const dir = path.join(root, PIN, 'T01-1', '1');
  assert.ok(!fs.existsSync(path.join(dir, 'done.json')));
  assert.match(fs.readFileSync(path.join(dir, 'audit.txt'), 'utf8'), /^VOID: the provider served gemini-3\.6-flash, not the pin gemini-3\.8-flash$/m);
  const s = statusOf(root)[`${PIN}/T01-1/1`];
  assert.equal(s.attempts, 0);
  assert.match(s.last_error, /served-model gate/);
  assert.match(r.lines.join('\n'), /stopping: served-model gate/);
});

test('a models/ prefix on the served model still matches the pin, and any other id VOIDs', () => {
  const conv = served => drv.convertVf(vfLine('T01-1'), path.join(tmp(), 'r'), { model: PIN, task: 'T01-1', proxy: state({}, { served_models: served }).rollout, pin: PIN });
  assert.deepEqual([conv([`models/${PIN}`]).score, conv([`models/${PIN}`]).void], [1, []]);
  assert.deepEqual(conv([PIN, 'gemini-3.6-flash']).mismatch, ['gemini-3.6-flash']);
  assert.deepEqual(conv([]).void, ['VOID: the proxy recorded no served model, so the pin gemini-3.8-flash is unconfirmed']);
  const none = drv.convertVf(vfLine('T01-1'), path.join(tmp(), 'r'), { model: PIN, task: 'T01-1', proxy: null, pin: PIN });
  assert.deepEqual(none.void, ['VOID: the proxy state is missing, so the pin gemini-3.8-flash is unconfirmed']);
  const off = drv.convertVf(vfLine('T01-1'), path.join(tmp(), 'r'), { model: PIN, task: 'T01-1', proxy: null, pin: null });
  assert.deepEqual(off.void, [], 'with served_model_check off, no proxy state is no VOID');
});

test('a graded rollout is never rerun, even when the quota ran out right after it', LOOP, async () => {
  const { f, root } = planFile({ tasks: ['T01-1', 'T01-3'] });
  const io = fakeIo([{ trace: vfLine('T01-1', { reward: 1 }), state: state({ daily_exhausted: true, reset_at: '2026-12-02T08:00:00Z', reset_at_ms: 1796198400000 }) }]);
  const r1 = await runMain(f, io.io);
  assert.equal(r1.code, 3);
  assert.ok(fs.existsSync(path.join(root, PIN, 'T01-1', '1', 'done.json')));
  const io2 = fakeIo([{ trace: vfLine('T01-3'), state: state() }]);
  const r2 = await runMain(f, io2.io);
  assert.equal(r2.code, 0, r2.lines.join('\n'));
  assert.equal(io2.calls.length, 1);
  assert.match(io2.calls[0], /--select\.include\.ids 'T01-3'/);
  assert.equal(fs.existsSync(path.join(root, 'resume_after.json')), false, 'a run that ends clean removes a stale resume_after.json');
});

test('usage.json gains the proxy request count and provider wait', LOOP, async () => {
  const { f, root } = planFile();
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state({}, { requests: 7, wait_ms: 12000 }) }]);
  assert.equal((await runMain(f, io.io)).code, 0);
  const u = JSON.parse(fs.readFileSync(path.join(root, PIN, 'T01-1', '1', 'usage.json'), 'utf8'));
  assert.equal(u.requests, 7);
  assert.equal(u.proxy_wait_ms, 12000);
});

test('the driver never prints the api key value', LOOP, async () => {
  const { f } = planFile();
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state() }]);
  const r = await runMain(f, io.io);
  assert.ok(!r.lines.join('\n').includes('never-printed-c2-key'));
  assert.ok(!io.calls.join('\n').includes('never-printed-c2-key'));
});

// ---------- C2 review fixes ----------

const EXEC_PRICE = JSON.parse(fs.readFileSync(path.join(import.meta.dirname, '..', '..', 'evals', 'pricing.json'), 'utf8'));

// reeval writes this plan shape: the claude models of evals/models.json, no proxy, and --fresh on a done date.
test('--fresh still clears a claude plan with done rollouts, as ops/schedule/reeval.mjs --fresh needs', { ...LOOP, skip: NO_SCHEDULE }, async () => {
  const { modelsFor } = await import('../../ops/schedule/reeval.mjs');
  const models = modelsFor(false, JSON.parse(fs.readFileSync(path.join(import.meta.dirname, '..', '..', 'evals', 'models.json'), 'utf8'))).models.slice(0, 1);
  const dir = tmp();
  const pricing = path.join(dir, 'pricing.json');
  fs.writeFileSync(pricing, JSON.stringify(EXEC_PRICE));
  const raw = { id: 'public', out_root: path.join(dir, 'out'), pricing, rollouts: 1, tasks: ['T01-1'], models };
  const f = path.join(dir, 'public-plan.json');
  fs.writeFileSync(f, JSON.stringify(raw));
  const rdir = path.join(dir, 'out', 'public', models[0].key, 'T01-1', '1');
  fs.mkdirSync(rdir, { recursive: true });
  fs.writeFileSync(path.join(rdir, 'done.json'), '{}\n');
  fs.writeFileSync(path.join(rdir, 'stale.txt'), 'old\n');
  let execs = 0;
  const exec = async (item, ctx) => {
    execs += 1;
    fs.mkdirSync(ctx.dir, { recursive: true });
    fs.writeFileSync(path.join(ctx.dir, 'score.json'), JSON.stringify({ task_id: item.task, score: 1 }));
    fs.writeFileSync(path.join(ctx.dir, 'usage.json'), JSON.stringify({ input_tokens: 1, output_tokens: 1, cache_creation_input_tokens: 0, cache_read_input_tokens: 0, num_turns: 1, wall_s: 1 }));
    return { code: 0 };
  };
  const lines = [];
  const code = await drv.main(['--plan', f, '--fresh', '--unit', 'U99'], { exec, log: l => lines.push(l), error: l => lines.push(l), runDeps: fakeClock() });
  assert.equal(code, 0, lines.join('\n'));
  assert.equal(execs, 1);
  assert.equal(fs.existsSync(path.join(rdir, 'stale.txt')), false, '--fresh cleared the old folder');
  assert.ok(fs.existsSync(path.join(rdir, 'done.json')));
});

test('a proxy that fails to start uses no attempt: rollouts end void_infra, never failed, and vf-run never runs', LOOP, async () => {
  const { f, root } = planFile({ tasks: ['T01-1', 'T01-3'] });
  let starts = 0;
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state() }]);
  io.io.proxyUrl = async () => { starts += 1; throw new Error('the proxy printed no port within 60 s'); };
  const r = await runMain(f, io.io);
  assert.equal(r.code, 1);
  assert.equal(io.calls.length, 0);
  assert.equal(starts, 2 * drv.INFRA_TRIES, 'each infra try asks for the proxy again');
  for (const t of ['T01-1', 'T01-3']) {
    const s = statusOf(root)[`${PIN}/${t}/1`];
    assert.deepEqual([s.state, s.attempts], ['void_infra', 0]);
    assert.match(s.last_error, /proxy didn't start/);
  }
});

test('memoStart caches a started server and evicts a failed start, so the next try starts it again', async () => {
  let n = 0;
  const memo = drv.memoStart(async opts => { n += 1; if (n === 1) throw new Error('no port'); return { url: `u${n}`, opts }; });
  await assert.rejects(memo({ rpm: 1 }), /no port/);
  assert.equal((await memo({ rpm: 1 })).url, 'u2');
  assert.equal((await memo({ rpm: 1 })).url, 'u2');
  assert.equal(n, 2);
});

test('a 429 the proxy passed through on an ungraded trace is a rate limit, never a used attempt', LOOP, async () => {
  const { f, root } = planFile();
  const io = fakeIo([{ code: 1, trace: vfLine('T01-1', { reward: null, ok: false, errors: ['provider error'] }), state: state({}, { statuses: { 200: 3, 429: 1 } }) }]);
  const r = await runMain(f, io.io);
  const s = statusOf(root)[`${PIN}/T01-1/1`];
  assert.equal(s.attempts, 0);
  assert.equal(s.state, 'pending');
  assert.match(s.last_error, /rate-limit cap/);
  assert.equal(io.calls.length, drv.RATE_REQUEUES + 1);
  assert.equal(r.code, 1);
});

test('an empty served_models list VOIDs a served-model-checked rollout and retries it', LOOP, async () => {
  const { f, root } = planFile();
  const io = fakeIo([{ trace: vfLine('T01-1'), state: state({}, { served_models: [] }) }]);
  await runMain(f, io.io);
  const s = statusOf(root)[`${PIN}/T01-1/1`];
  assert.deepEqual([s.state, s.attempts], ['failed', drv.MAX_ATTEMPTS]);
  assert.match(s.last_error, /no served model/);
});

// ---------- re-review fixes F2 to F4 ----------

test('F2: a claude-harness model_id must start with claude- or be a stub, so a Gemini id on claude is refused', () => {
  const priv = tmp();
  const manifest = path.join(priv, 'manifest.csv');
  fs.writeFileSync(manifest, '');
  const probe = { key: PIN, harness: 'claude', model_id: PIN };
  const load = over => drv.loadPlan({ id: 'p', out_root: path.join(priv, 'runs'), pricing: 'x', rollouts: 1, tasks: ['T01-1'], models: [probe], ...over }, PRICING, { privateRoot: priv, repo: tmp() });
  assert.throws(() => load({ tasks: ['T01-2'], holdout_manifest: manifest }), /claude-harness model_id must start with claude-/);
  assert.throws(() => load({}), /claude-harness model_id must start with claude-/);
  const ok = drv.loadPlan({ id: 'p', out_root: tmp(), pricing: 'x', rollouts: 1, tasks: ['T01-1'], models: [{ key: 'stub-oracle', harness: 'claude', model_id: 'stub-oracle' }] }, PRICING, { dryRun: true });
  assert.equal(ok.models[0].model_id, 'stub-oracle');
});

test('F2: holdout_one.mjs refuses a --model that is neither claude- nor a stub', { skip: NO_SCHEDULE }, async () => {
  const { parseArgs } = await import('../../ops/schedule/holdout_one.mjs');
  const base = ['--task', 'T01-2', '--rollout', '1', '--out', 'o', '--holdout-manifest', 'm.csv'];
  assert.throws(() => parseArgs(['--model', PIN, ...base]), /--model must start with claude- or be a stub model/);
  assert.equal(parseArgs(['--model', 'claude-haiku-5-5', ...base]).model, 'claude-haiku-5-5');
  assert.equal(parseArgs(['--model', 'stub-oracle', ...base]).model, 'stub-oracle');
});

test('F3: --fresh on a claude plan is refused when a foreign Gemini folder under its root has a done.json', async () => {
  const dir = tmp();
  const pricing = path.join(dir, 'pricing.json');
  fs.writeFileSync(pricing, JSON.stringify({ 'stub-oracle': STUB_PRICE }));
  const f = path.join(dir, 'plan.json');
  fs.writeFileSync(f, JSON.stringify({ id: 'mixed', out_root: path.join(dir, 'out'), pricing, rollouts: 1, tasks: ['T01-1'], models: [{ key: 'stub-oracle', harness: 'claude', model_id: 'stub-oracle' }] }));
  const done = path.join(dir, 'out', 'mixed', PIN, 'T01-1', '1', 'done.json');
  fs.mkdirSync(path.dirname(done), { recursive: true });
  fs.writeFileSync(done, '{}\n');
  let execs = 0;
  const lines = [];
  const code = await drv.main(['--plan', f, '--fresh', '--dry-run'], { exec: async () => { execs += 1; return { code: 0 }; }, log: l => lines.push(l), error: l => lines.push(l), runDeps: fakeClock() });
  assert.equal(code, 2);
  assert.equal(execs, 0);
  assert.ok(fs.existsSync(done), 'the foreign Gemini rollout survives');
  assert.match(lines.join('\n'), new RegExp(`--fresh would delete done rollouts of ${PIN.replace(/\./g, '\\.')}`));
});

test('F4: a rollout with no proxy state is an infra try, not a used attempt', LOOP, async () => {
  const { f, root } = planFile();
  const io = fakeIo([{ trace: vfLine('T01-1') }]);
  await runMain(f, io.io);
  const s = statusOf(root)[`${PIN}/T01-1/1`];
  assert.deepEqual([s.state, s.attempts], ['void_infra', 0]);
  assert.match(s.last_error, /the proxy state is missing/);
});
