// Tests for the pure parts of run_one.mjs: arguments, task resolution, paths, the server JSON and markers.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  MARKER, assertOutsideRepo, bashBin, countLogCalls, freshTarget, markAudit, markJson, mcpServerJson, parseArgs,
  resolveTask, sandboxName, toWsl, toolCallsFromAudit,
} from '../run_one.mjs';
import * as run1 from '../run_one.mjs';

const CSV = [
  'task_id,template,trade,split,seed,tier,difficulty,difficulty_score,oracle_calls,long_horizon,canary',
  'T01-1,T01,Units,public,0,easy,easy,7,10,no,c',
  'T01-2,T01,Units,holdout,private,medium,medium,21,private,private,c',
  'T01-3,T01,Units,public,1,medium,medium,21,18,yes,c',
  'T02-1,T02,Doors,public,0,hard,hard,40,22,yes,c',
].join('\n') + '\n';

const BASE = ['--model', 'stub-oracle', '--task', 'auto-long-horizon', '--rollout', '1', '--out', 'ops/proof/U22/traces'];

test('parseArgs reads every flag and applies defaults', () => {
  const a = parseArgs([...BASE, '--claude-bin', 'runners/test/replay_claude.mjs', '--replay', 'oracle', '--unit', 'U22', '--fresh']);
  assert.deepEqual(a, { model: 'stub-oracle', task: 'auto-long-horizon', rollout: '1', out: 'ops/proof/U22/traces',
    claudeBin: 'runners/test/replay_claude.mjs', replay: 'oracle', unit: 'U22', fresh: true, holdoutManifest: null, sandboxHost: null, manifest: null });
  const d = parseArgs(BASE);
  assert.equal(d.claudeBin, 'claude');
  assert.equal(d.replay, null);
  assert.equal(d.unit, 'judge-c-manual');
  assert.equal(d.fresh, false);
});

test('parseArgs rejects bad values and unknown flags', () => {
  assert.throws(() => parseArgs(BASE.slice(2)), /--model is required/);
  assert.throws(() => parseArgs([...BASE, '--replay', 'gold']), /--replay must be oracle or noop/);
  assert.throws(() => parseArgs([...BASE, '--rollout', '0']), /--rollout/);
  assert.throws(() => parseArgs([...BASE.slice(0, 4), '--rollout', '1/..', '--out', 'x']), /--rollout/);
  assert.throws(() => parseArgs(['--model', '../x', ...BASE.slice(2)]), /--model/);
  assert.throws(() => parseArgs([...BASE, '--unit', 'U 22']), /--unit/);
  assert.throws(() => parseArgs([...BASE, '--wat']), /unknown flag --wat/);
  assert.throws(() => parseArgs([...BASE, '--model']), /--model needs a value/);
});

test('parseArgs reads --sandbox-host and refuses a host alias with a space', () => {
  assert.equal(parseArgs([...BASE, '--sandbox-host', 'kamrui']).sandboxHost, 'kamrui');
  assert.equal(parseArgs([...BASE, '--sandbox-host', 'tester@sandbox']).sandboxHost, 'tester@sandbox');
  assert.throws(() => parseArgs([...BASE, '--sandbox-host', 'a b']), /--sandbox-host/);
  assert.throws(() => parseArgs([...BASE, '--sandbox-host', '-oProxyCommand=x']), /--sandbox-host/);
});

test('remoteMcpServerJson runs the node bridge to the tunnel URL', () => {
  assert.equal(typeof run1.remoteMcpServerJson, 'function', 'run_one exports remoteMcpServerJson');
  const j = run1.remoteMcpServerJson('http://127.0.0.1:54321');
  assert.equal(j.name, 'judgec');
  assert.equal(j.command, process.execPath);
  assert.deepEqual(j.args.slice(-3), ['bridge', '--url', 'http://127.0.0.1:54321']);
  assert.match(j.args[0], /ops\/remote\.mjs$/);
  assert.deepEqual(j.env, {});
  assert.throws(() => run1.remoteMcpServerJson('http://example.com:1'), /127\.0\.0\.1/);
});

test('remoteSandboxArgv names the job, host and public task, and watches stdin', () => {
  assert.equal(typeof run1.remoteSandboxArgv, 'function', 'run_one exports remoteSandboxArgv');
  assert.deepEqual(run1.remoteSandboxArgv({ host: 'kamrui', job: 'jc-u48-t01-1-r1-abc123', task: 'T01-1', ttl: 7200 }),
    ['sandbox', '--job', 'jc-u48-t01-1-r1-abc123', '--host', 'kamrui', '--task', 'T01-1', '--ttl-s', '7200', '--watch-stdin']);
});

test('auto-long-horizon resolves to the first public row with long_horizon yes', () => {
  assert.deepEqual(resolveTask('auto-long-horizon', CSV), { task_id: 'T01-3', template: 'T01', split: 'public' });
  assert.deepEqual(resolveTask('T02-1', CSV), { task_id: 'T02-1', template: 'T02', split: 'public' });
  assert.throws(() => resolveTask('T01-2', CSV), /not a public task/);
  assert.throws(() => resolveTask('T09-9', CSV), /unknown task/);
  assert.throws(() => resolveTask('auto-long-horizon', CSV.replace(/,yes,/g, ',no,')), /no public long-horizon/);
});

test('a holdout task resolves only with --holdout-manifest, and parseArgs reads that flag', () => {
  assert.deepEqual(run1.resolveTask('T01-2', CSV, { holdout: true }), { task_id: 'T01-2', template: 'T01', split: 'holdout' });
  assert.throws(() => run1.resolveTask('T01-2', CSV), /not a public task/);
  assert.throws(() => run1.resolveTask('T01-2', CSV, { holdout: false }), /--holdout-manifest/);
  const abs = path.resolve(os.tmpdir(), 'holdout-manifest.csv');
  assert.equal(parseArgs([...BASE, '--holdout-manifest', abs]).holdoutManifest, abs);
  assert.equal(parseArgs(BASE).holdoutManifest, null);
  assert.throws(() => parseArgs([...BASE, '--holdout-manifest', 'relative.csv']), /--holdout-manifest must be an absolute path/);
});

test('wipeRollout moves usage.json and audit.txt to attempts/<n>/ and clears the rest', () => {
  const dir = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'wipe-')), 'm', 'T01-1', '1');
  assert.equal(run1.wipeRollout(dir), null, 'a missing folder needs no wipe');
  for (const n of [1, 2]) {
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, 'usage.json'), `{"try":${n}}\n`);
    fs.writeFileSync(path.join(dir, 'audit.txt'), `try ${n}\n`);
    fs.writeFileSync(path.join(dir, 'score.json'), '{}\n');
    assert.equal(run1.wipeRollout(dir), n);
    assert.deepEqual(fs.readdirSync(dir), ['attempts']);
    assert.equal(fs.readFileSync(path.join(dir, 'attempts', String(n), 'usage.json'), 'utf8'), `{"try":${n}}\n`);
    assert.equal(fs.readFileSync(path.join(dir, 'attempts', String(n), 'audit.txt'), 'utf8'), `try ${n}\n`);
  }
  assert.equal(run1.wipeRollout(dir), null, 'a folder with only attempts/ is already clean');
  assert.deepEqual(fs.readdirSync(path.join(dir, 'attempts')).sort(), ['1', '2']);
});

test('toWsl maps Windows drive paths to /mnt paths', () => {
  assert.equal(toWsl('C:\\Users\\x\\work\\judge-c'), '/mnt/c/Users/x/work/judge-c');
  assert.equal(toWsl('D:/data/x y'), '/mnt/d/data/x y');
  assert.equal(toWsl('/tmp/already'), '/tmp/already');
});

test('mcpServerJson adds the call log env to the sandbox exec argv', () => {
  const cmd = ['docker', 'exec', '-i', '--user', 'agent', 'jc-1', 'python', '-m', 'judge_c_construction.mcp_server'];
  assert.deepEqual(mcpServerJson(cmd), {
    name: 'judgec', command: 'docker',
    args: ['exec', '--env', 'JUDGE_C_MCP_LOG=/tmp/judge-c-mcp-calls.jsonl', '-i', '--user', 'agent', 'jc-1', 'python', '-m', 'judge_c_construction.mcp_server'],
    env: {},
  });
  assert.throws(() => mcpServerJson(['podman', 'exec', 'x']), /docker exec/);
});

test('sandboxName builds a safe lower-case container name', () => {
  assert.equal(sandboxName('U22', 'T01-3', '1', 'a1b2c3'), 'jc-u22-t01-3-r1-a1b2c3');
  assert.match(sandboxName('judge-c-manual', 'T10-5', '12', 'ffffff'), /^[A-Za-z0-9][A-Za-z0-9_.-]{0,62}$/);
});

test('markJson puts the marker key first on one line, and markAudit prepends a comment', () => {
  const line = markJson({ score: 1 });
  assert.ok(line.startsWith(`{"_marker":"${MARKER}",`));
  assert.equal(line.split('\n').filter(Boolean).length, 1);
  assert.deepEqual(Object.keys(JSON.parse(line)), ['_marker', 'score']);
  assert.equal(markJson('{"name":"x","score":1.0}'), `{"_marker":"${MARKER}","name":"x","score":1.0}\n`);
  assert.equal(markAudit('context check: CLEAN\n'), `# ${MARKER}\ncontext check: CLEAN\n`);
  assert.match(MARKER, /^judge-c-generated /);
});

test('countLogCalls and toolCallsFromAudit read the two call counts', () => {
  assert.equal(countLogCalls('{"tool":"sql_query"}\n\n{"tool":"api_get"}\n'), 2);
  assert.equal(countLogCalls(''), 0);
  assert.equal(toolCallsFromAudit('x\ntool calls: 18, tool results: 18\ndone\n'), 18);
  assert.equal(toolCallsFromAudit('no counts here'), null);
});

test('freshTarget only allows a rollout folder inside --out', () => {
  const out = path.resolve('ops/proof/U22/traces');
  assert.equal(freshTarget(out, 'stub', 'T01-3', '1'), path.join(out, 'stub', 'T01-3', '1'));
  assert.throws(() => freshTarget(out, '..', '..', '..'), /inside --out/);
  assert.throws(() => freshTarget(out, '', '', ''), /inside --out/);
});

test('assertOutsideRepo refuses a raw dir inside the repo', () => {
  const repo = fs.mkdtempSync(path.join(os.tmpdir(), 'repo-'));
  try {
    assert.throws(() => assertOutsideRepo(path.join(repo, 'kept', 'x'), repo), /outside the repo/);
    assert.throws(() => assertOutsideRepo(repo, repo), /outside the repo/);
    assert.doesNotThrow(() => assertOutsideRepo(path.join(os.homedir(), '.claude-judge-c-runner', 'kept', 'x'), repo));
  } finally {
    fs.rmSync(repo, { recursive: true, force: true });
  }
});

const OPS_CONFIG = path.join(import.meta.dirname, '..', '..', 'ops', 'config.json');
test('bashBin prefers JUDGE_C_BASH, then the config git_bash path', { skip: !fs.existsSync(OPS_CONFIG) && 'ops/config.json is private and absent here' }, () => {
  const saved = process.env.JUDGE_C_BASH;
  try {
    process.env.JUDGE_C_BASH = '/opt/custom/bash';
    assert.equal(bashBin(), '/opt/custom/bash');
    delete process.env.JUDGE_C_BASH;
    const cfg = JSON.parse(fs.readFileSync(OPS_CONFIG, 'utf8'));
    const want = cfg.git_bash && fs.existsSync(cfg.git_bash) ? cfg.git_bash : 'bash';
    assert.equal(bashBin(), want);
  } finally {
    if (saved === undefined) delete process.env.JUDGE_C_BASH;
    else process.env.JUDGE_C_BASH = saved;
  }
});

test('V2-06: parseArgs reads --manifest and needs an absolute path', () => {
  assert.throws(() => parseArgs([...BASE, '--manifest', 'evals/v2/task-manifest.csv']), /--manifest must be an absolute path/);
  const abs = path.resolve('evals', 'v2', 'task-manifest.csv');
  assert.equal(parseArgs([...BASE, '--manifest', abs]).manifest, abs);
});
