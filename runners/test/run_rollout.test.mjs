// Tests for runRollout in run_one.mjs through its io seam. Every sandbox, call-log, grade and down step is a fake,
// so no test starts WSL or Docker. One test runs the real claude_mcp_runner.sh against fake_claude.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { EventEmitter } from 'node:events';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as run1 from '../run_one.mjs';
import { writeCostsWith } from '../costs.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const FAKE = path.join(HERE, 'fake_claude.sh');
const fwd = p => p.replace(/\\/g, '/');
const STUB_PRICE = { input_per_mtok: 0, output_per_mtok: 0, cache_write_per_mtok: 0, cache_read_per_mtok: 0, billing: 'stub' };
const MCP = ['docker', 'exec', '-i', '--user', 'agent', 'jc-fake', 'python', '-m', 'judge_c_construction.mcp_server'];

function setup(t0) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'judge-c-rollout-'));
  t0.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const out = path.join(root, 'out');
  const args = run1.parseArgs(['--model', 'fake-model', '--task', 'T01-1', '--rollout', '1', '--out', out, '--unit', 'U46']);
  return { root, out, args, dir: path.join(out, 'fake-model', 'T01-1', '1') };
}

function fakeIo(root, over = {}) {
  const seen = { runner: 0, grade: 0, down: 0, exit: [], log: [] };
  const signals = new EventEmitter();
  const io = {
    keptRoot: path.join(root, 'kept'),
    // The temp folder can sit inside the real repo, so the outside-repo checks guard a repo path of the test's own.
    repo: path.join(root, 'repo'),
    log: l => seen.log.push(String(l)),
    signals,
    exit: code => seen.exit.push(code),
    sandboxUp: async () => ({ code: 0, stdout: JSON.stringify({ name: 'jc-fake', prompt: 'Solve the task.', mcp_command: MCP }) + '\n', stderr: '' }),
    runner: async () => { seen.runner += 1; return { code: 0, stdout: '', stderr: '' }; },
    callLog: async () => ({ code: 0, stdout: '', stderr: '' }),
    grade: async () => { seen.grade += 1; return { code: 0, stdout: '{"task_id":"T01-1","score":1.0}\n', stderr: '' }; },
    down: () => { seen.down += 1; },
    ...over,
  };
  return { io, seen, signals };
}

const readJson = f => JSON.parse(fs.readFileSync(f, 'utf8'));
const assistant = (id, i, o, w, r) => JSON.stringify({ type: 'assistant', message: { id, content: [{ type: 'text', text: 'working' }], usage: { input_tokens: i, output_tokens: o, cache_creation_input_tokens: w, cache_read_input_tokens: r } } });

test('runRollout returns the infra exit 10 when sandbox up fails, and never calls the runner or the grade', async t0 => {
  const t = setup(t0);
  const { io, seen } = fakeIo(t.root, { sandboxUp: async () => ({ code: 1, stdout: '', stderr: 'docker: cannot connect to the daemon' }) });
  assert.equal(typeof run1.runRollout, 'function', 'run_one exports runRollout');
  const code = await run1.runRollout(t.args, io);
  assert.equal(run1.INFRA_EXIT, 10);
  assert.equal(code, 10);
  assert.equal(seen.runner, 0);
  assert.equal(seen.grade, 0);
  assert.equal(seen.down, 1, 'the container still goes down');
  assert.equal(fs.existsSync(path.join(t.dir, 'score.json')), false);
});

test('a runner exit of 7, a CLI crash before the model, maps to the infra exit 10 and skips the grade', async t0 => {
  const t = setup(t0);
  const { io, seen } = fakeIo(t.root, { runner: async () => ({ code: 7, stdout: '', stderr: '' }) });
  assert.equal(typeof run1.runRollout, 'function', 'run_one exports runRollout');
  assert.equal(await run1.runRollout(t.args, io), 10);
  assert.equal(seen.grade, 0);
});

test('D3: a solve killed by RUN_TIMEOUT with no result event still writes usage.json with the summed tokens, and costs.csv shows them', async t0 => {
  const t = setup(t0);
  const home = path.join(t.root, 'home');
  fs.mkdirSync(path.join(home, '.claude'), { recursive: true });
  fs.writeFileSync(path.join(home, '.claude', '.credentials.json'), JSON.stringify({ claudeAiOauth: { accessToken: 'fake-access', refreshToken: 'fake-refresh', expiresAt: Date.now() + 2 * 3600e3 } }));
  const quiet = path.join(t.root, 'quiet-regex.txt');
  fs.writeFileSync(quiet, 'zz-never-matches-zz\n');
  assert.equal(typeof run1.defaultIo, 'function', 'run_one exports defaultIo');
  const real = run1.defaultIo().runner;
  const { io } = fakeIo(t.root, {
    runner: (argv, opts) => real(argv, { ...opts, env: { ...opts.env, HOME: fwd(home), CLAUDE_BIN: fwd(FAKE), FAKE_HANG: '1', RUN_TIMEOUT: '2',
      FAKE_RECORD: fwd(path.join(t.root, 'record.jsonl')), BANNED_FILE: fwd(quiet) } }),
  });
  const code = await run1.runRollout(t.args, io);
  assert.equal(code, 0, fs.existsSync(path.join(t.dir, 'audit.txt')) ? fs.readFileSync(path.join(t.dir, 'audit.txt'), 'utf8') : 'no audit');
  const audit = fs.readFileSync(path.join(t.dir, 'audit.txt'), 'utf8');
  assert.match(audit, /^FAIL: the solve timed out after 2 s \(exit 124\)$/m);
  assert.doesNotMatch(audit, /^VOID/m);
  // fake_claude streams msg_fake_1 twice (last usage 3, 9, 4, 5) and msg_fake_2 once (2, 6, 0, 7).
  // Input is 3 plus 2, which gives 5. Output is 9 plus 6, which gives 15. Cache is 4 plus 5 plus 0 plus 7, which gives 16.
  const u = readJson(path.join(t.dir, 'usage.json'));
  assert.deepEqual([u.input_tokens, u.output_tokens, u.cache_creation_input_tokens, u.cache_read_input_tokens, u.num_turns], [5, 15, 4, 12, 2]);
  assert.equal(typeof u.wall_s, 'number', 'the measured runner time fills a null wall_s');
  assert.ok(u.wall_s > 0);
  const s = readJson(path.join(t.dir, 'score.json'));
  assert.deepEqual([s.score, s.grader_score], [0, 1], 'a FAIL line forces score 0');
  const csv = path.join(t.root, 'costs.csv');
  writeCostsWith(t.out, { 'fake-model': STUB_PRICE }, csv, { unit: 'U46' });
  const row = fs.readFileSync(csv, 'utf8').trim().split('\n')[1].split(',');
  assert.deepEqual(row.slice(0, 7), ['U46', 'T01', 'fake-model', '1', '5', '15', '16']);
});

test('D4: a SIGINT mid-solve writes usage.json before the exit', async t0 => {
  const t = setup(t0);
  let usageAtSignal = null;
  const fake = fakeIo(t.root);
  fake.io.runner = async (argv, opts) => {
    fs.mkdirSync(opts.env.RAW_DIR, { recursive: true });
    fs.writeFileSync(path.join(opts.env.RAW_DIR, 'transcript.jsonl'), [assistant('m1', 7, 3, 0, 11), assistant('m2', 1, 2, 5, 0)].join('\n') + '\n');
    fake.signals.emit('SIGINT');
    const f = path.join(argv[3], 'usage.json');
    usageAtSignal = fs.existsSync(f) ? readJson(f) : null;
    return { code: 130, stdout: '', stderr: '' };
  };
  assert.equal(typeof run1.runRollout, 'function', 'run_one exports runRollout');
  await run1.runRollout(t.args, fake.io);
  assert.deepEqual(fake.seen.exit, [130]);
  assert.ok(usageAtSignal, 'usage.json exists when the exit is called');
  // Input is 7 plus 1, which gives 8. Output is 3 plus 2, which gives 5. Cache write is 5, and cache read is 11.
  assert.deepEqual([usageAtSignal.input_tokens, usageAtSignal.output_tokens, usageAtSignal.cache_creation_input_tokens, usageAtSignal.cache_read_input_tokens], [8, 5, 5, 11]);
  assert.equal(fake.seen.down >= 1, true, 'the signal path takes the container down');
});

test('a FAIL line in the audit forces score.json to 0 and keeps the grader score, and a count mismatch is only a note', async t0 => {
  const t = setup(t0);
  const { io } = fakeIo(t.root, {
    runner: async (argv, opts) => {
      fs.mkdirSync(opts.env.RAW_DIR, { recursive: true });
      fs.writeFileSync(path.join(opts.env.RAW_DIR, 'transcript.jsonl'), JSON.stringify({ type: 'result', subtype: 'success', num_turns: 2, duration_ms: 1500,
        usage: { input_tokens: 4, output_tokens: 2, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } }) + '\n');
      fs.mkdirSync(argv[3], { recursive: true });
      fs.writeFileSync(path.join(argv[3], 'audit.txt'), 'context check: CLEAN\nFAIL: tool_use of mcp__judgec__drop_table, which the init event did not list\ntool calls: 0, tool results: 0\ndone\n');
      return { code: 0, stdout: '', stderr: '' };
    },
    callLog: async () => ({ code: 0, stdout: '{"tool":"sql_query"}\n', stderr: '' }),
  });
  assert.equal(typeof run1.runRollout, 'function', 'run_one exports runRollout');
  assert.equal(await run1.runRollout(t.args, io), 0);
  const s = readJson(path.join(t.dir, 'score.json'));
  assert.equal(s.score, 0);
  assert.equal(s.grader_score, 1);
  assert.equal(s.task_id, 'T01-1');
  const audit = fs.readFileSync(path.join(t.dir, 'audit.txt'), 'utf8');
  assert.match(audit, /^note: the server logged 1 calls, and the transcript shows 0 calls$/m);
  assert.doesNotMatch(audit, /^VOID/m);
});

test('a clean run keeps the grader score byte for byte', async t0 => {
  const t = setup(t0);
  const { io } = fakeIo(t.root, {
    runner: async (argv, opts) => {
      fs.mkdirSync(opts.env.RAW_DIR, { recursive: true });
      fs.writeFileSync(path.join(opts.env.RAW_DIR, 'transcript.jsonl'), JSON.stringify({ type: 'result', subtype: 'success', num_turns: 1, duration_ms: 500,
        usage: { input_tokens: 1, output_tokens: 1, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } }) + '\n');
      fs.mkdirSync(argv[3], { recursive: true });
      fs.writeFileSync(path.join(argv[3], 'audit.txt'), 'context check: CLEAN\ntool calls: 0, tool results: 0\ndone\n');
      return { code: 0, stdout: '', stderr: '' };
    },
  });
  assert.equal(typeof run1.runRollout, 'function', 'run_one exports runRollout');
  assert.equal(await run1.runRollout(t.args, io), 0);
  assert.equal(fs.readFileSync(path.join(t.dir, 'score.json'), 'utf8'), `{"_marker":"${run1.MARKER}","task_id":"T01-1","score":1.0}\n`);
  assert.equal(readJson(path.join(t.dir, 'usage.json')).wall_s, 0.5);
});

// U48: --sandbox-host runs the task sandbox on a remote host through ops/remote.mjs. Every remote effect is a fake
// that pushes to one shared calls array, and scratch files sit under ops/proof/U48/scratch/.
const SCRATCH48 = path.resolve(HERE, '..', '..', 'ops', 'proof', 'U48', 'scratch');
const URL48 = 'http://127.0.0.1:54321';

function setup48(t0, name, extra = []) {
  fs.mkdirSync(SCRATCH48, { recursive: true });
  fs.writeFileSync(path.join(SCRATCH48, '.gitignore'), '*\n');
  const root = path.join(SCRATCH48, name);
  fs.rmSync(root, { recursive: true, force: true });
  fs.mkdirSync(root, { recursive: true });
  t0.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const out = path.join(root, 'out');
  const args = run1.parseArgs(['--model', 'fake-model', '--task', 'T01-1', '--rollout', '1', '--out', out, '--unit', 'U46', ...extra]);
  return { root, out, args, dir: path.join(out, 'fake-model', 'T01-1', '1') };
}

function remoteIo(root, over = {}) {
  const calls = [];
  const seen48 = { sandboxUp: [], stop: 0, mcp: null, down: 0 };
  const fake = fakeIo(root, {
    sandboxUp: async a => {
      seen48.sandboxUp.push(a);
      calls.push({ kind: 'sandboxUp' });
      return { code: 0, stdout: JSON.stringify({ name: a.name, mcp_command: MCP, prompt: 'Solve the task.' }) + '\n', stderr: '' };
    },
    remoteUp: async argv => {
      calls.push({ kind: 'up', argv });
      return { url: URL48, task: { task_id: 'T01-1', template: 'T01', prompt: 'Solve the task.' }, stop: async () => { seen48.stop += 1; return 0; } };
    },
    remoteExec: async argv => {
      calls.push({ kind: 'exec', step: argv[0], argv });
      if (argv[0] === 'calls') return { code: 0, stdout: '{"tool":"sql_query"}\n{"tool":"api_get"}\n', stderr: '' };
      if (argv[0] === 'grade') return { code: 0, stdout: '{"name":"x","task_id":"T01-1","score":1.0,"fraction":1.0}\n', stderr: '' };
      if (argv[0] === 'stop') return { code: 0, stdout: 'left=none\n', stderr: '' };
      return { code: 2, stdout: '', stderr: 'unknown step' };
    },
    runner: async (argv, opts) => {
      seen48.mcp = JSON.parse(opts.env.MCP_SERVER_JSON);
      fs.mkdirSync(argv[3], { recursive: true });
      fs.writeFileSync(path.join(argv[3], 'audit.txt'), 'context check: CLEAN\ntool calls: 2, tool results: 2\ndone\n');
      return { code: 0, stdout: '', stderr: '' };
    },
    callLog: async () => ({ code: 0, stdout: '{"tool":"sql_query"}\n{"tool":"api_get"}\n', stderr: '' }),
    down: () => { seen48.down += 1; calls.push({ kind: 'down' }); },
    ...over,
  });
  return { ...fake, calls, seen48 };
}

const pairIn = (argv, a, b) => argv.some((x, i) => x === a && argv[i + 1] === b);

test('D1: --sandbox-host kamrui starts the remote sandbox for T01-1, hands its URL to the runner, and never calls the local sandbox up', async t0 => {
  const t = setup48(t0, 'd1', ['--sandbox-host', 'kamrui']);
  const r = remoteIo(t.root);
  assert.equal(await run1.runRollout(t.args, r.io), 0);
  assert.equal(r.seen48.sandboxUp.length, 0);
  const up = r.calls.filter(c => c.kind === 'up');
  assert.equal(up.length, 1);
  assert.ok(pairIn(up[0].argv, '--task', 'T01-1'), up[0].argv.join(' '));
  assert.ok(pairIn(up[0].argv, '--host', 'kamrui'), up[0].argv.join(' '));
  assert.ok(r.seen48.mcp.args.includes(URL48));
  assert.deepEqual(r.seen48.mcp, run1.remoteMcpServerJson(URL48));
  const exec = r.calls.filter(c => c.kind === 'exec');
  assert.deepEqual(exec.map(c => c.step), ['calls', 'grade', 'stop']);
  assert.ok(pairIn(exec[1].argv, '--task', 'T01-1'));
  assert.ok(exec.every(c => pairIn(c.argv, '--host', 'kamrui')));
  assert.equal(r.seen48.stop, 1);
  assert.equal(r.seen48.down, 0, 'the local sandbox down never runs');
  assert.equal(readJson(path.join(t.dir, 'score.json')).score, 1.0);
  const log = r.seen.log.join('\n');
  assert.match(log, /^remote sandbox up: jc-u46-t01-1-r1-[0-9a-f]{6} on kamrui for T01-1 \(T01\) at http:\/\/127\.0\.0\.1:54321$/m);
  assert.match(log, /^remote sandbox down: jc-u46-t01-1-r1-[0-9a-f]{6} exit 0$/m);
  assert.match(log, /^containers left for jc-u46-t01-1-r1-[0-9a-f]{6}: none$/m);
  assert.match(log, /^score: 1\.0$/m);
  assert.match(fs.readFileSync(path.join(t.dir, 'audit.txt'), 'utf8'), /^server log calls: 2$/m);
});

test('D1: a remote sandbox that prints no URL is an infra exit, and the remote stop still runs', async t0 => {
  const t = setup48(t0, 'd1-nourl', ['--sandbox-host', 'kamrui']);
  const r = remoteIo(t.root, { remoteUp: async () => ({ url: null, code: 10, stderr: 'remote: step clone failed (exit 1)', stop: async () => 10 }) });
  assert.equal(await run1.runRollout(t.args, r.io), run1.INFRA_EXIT);
  assert.equal(r.seen.runner, 0);
  assert.deepEqual(r.calls.filter(c => c.kind === 'exec').map(c => c.step), ['stop']);
  assert.match(r.seen.log.join('\n'), /^sandbox up failed \(exit 10\): remote: step clone failed/m);
});

test('D1b: a SIGTERM while the runner is pending stops the remote sandbox once, then exits 143', async t0 => {
  const t = setup48(t0, 'd1b', ['--sandbox-host', 'kamrui']);
  let release = null;
  const r = remoteIo(t.root);
  r.io.runner = () => new Promise(res => { release = res; r.signals.emit('SIGTERM'); });
  const run = run1.runRollout(t.args, r.io);
  for (let i = 0; i < 2000 && !r.seen.exit.length; i++) await new Promise(res => setImmediate(res));
  assert.deepEqual(r.seen.exit, [143]);
  assert.equal(r.seen48.stop, 1);
  assert.deepEqual(r.calls.filter(c => c.kind === 'exec').map(c => c.step), ['stop']);
  release({ code: 143, stdout: '', stderr: '' });
  await run;
  assert.equal(r.seen48.stop, 1, 'the finally block never stops it twice');
  assert.equal(r.calls.filter(c => c.step === 'stop').length, 1);
});

test('D2: a holdout task with --sandbox-host is refused under the holdout rule before any io call', async t0 => {
  const manifest = path.join(SCRATCH48, 'd2-holdout.csv');
  for (const [name, extra] of [['d2-manifest', ['--holdout-manifest', manifest]], ['d2-plain', []]]) {
    const t = setup48(t0, name, ['--sandbox-host', 'kamrui', ...extra]);
    t.args.task = 'T01-2';
    const r = remoteIo(t.root);
    await assert.rejects(run1.runRollout(t.args, r.io), /holdout rule/);
    assert.deepEqual(r.calls, []);
    assert.equal(r.seen48.sandboxUp.length, 0);
    assert.equal(fs.existsSync(path.join(t.root, 'kept')), false);
  }
  const t = setup48(t0, 'd2-cli');
  const cli = spawnSync(process.execPath, [path.join(HERE, '..', 'run_one.mjs'), '--model', 'fake-model', '--task', 'T01-2', '--rollout', '1',
    '--out', t.out, '--sandbox-host', 'kamrui'], { encoding: 'utf8', timeout: 30e3 });
  assert.equal(cli.status, 1, cli.stderr);
  assert.match(cli.stderr, /T01-2 is a holdout task, and the holdout rule keeps holdout tasks, seeds and manifests off remote hosts/);
});

test('D4: without --sandbox-host the local WSL sandbox up runs exactly as before', async t0 => {
  const t = setup48(t0, 'd4');
  const r = remoteIo(t.root);
  assert.equal(await run1.runRollout(t.args, r.io), 0);
  assert.equal(r.seen48.sandboxUp.length, 1);
  const a = r.seen48.sandboxUp[0];
  assert.deepEqual(Object.keys(a), ['task', 'name', 'holdoutManifest', 'unit', 'env']);
  assert.match(a.name, /^jc-u46-t01-1-r1-[0-9a-f]{6}$/);
  assert.deepEqual({ ...a, env: null }, { task: 'T01-1', name: a.name, holdoutManifest: null, unit: 'U46', env: null });
  assert.equal(a.env.JUDGE_C_UNIT, 'U46');
  assert.deepEqual(r.seen48.mcp, run1.mcpServerJson(MCP));
  assert.equal(r.calls.filter(c => c.kind === 'up' || c.kind === 'exec').length, 0);
  assert.equal(r.seen48.down, 1);
  assert.deepEqual(r.calls.map(c => c.kind), ['sandboxUp', 'down']);
  assert.match(r.seen.log.join('\n'), /^sandbox up: jc-u46-t01-1-r1-[0-9a-f]{6} for T01-1 \(T01\)$/m);
});

test('V2-06: --manifest resolves a v2 task from that file and hands the file to sandbox up', async t0 => {
  const t = setup(t0);
  const manifest = path.join(t.root, 'task-manifest.csv');
  fs.writeFileSync(manifest, 'task_id,template,trade,split,seed,tier,difficulty,difficulty_score,oracle_calls,long_horizon,canary\n'
    + 'T11-1,T11,Submittal review clock,public,0,medium,medium,24,25,yes,c\n');
  const args = run1.parseArgs(['--model', 'fake-model', '--task', 'T11-1', '--rollout', '1', '--out', t.out, '--unit', 'V2-06', '--manifest', manifest]);
  let seen = null;
  const { io } = fakeIo(t.root, { sandboxUp: async a => { seen = a; return { code: 1, stdout: '', stderr: 'stop here' }; } });
  assert.equal(await run1.runRollout(args, io), 10);
  assert.equal(seen.task, 'T11-1');
  assert.equal(seen.manifest, manifest);
  await assert.rejects(run1.runRollout({ ...args, sandboxHost: 'kamrui' }, io), /--manifest runs the sandbox locally/);
  await assert.rejects(run1.runRollout({ ...args, task: 'T01-1' }, io), /unknown task T01-1/);
});
