// evals/summarize.py over a run tree that runners/eval_driver.mjs wrote when the daily quota stopped it. The driver
// runs with injected io; summarize.py runs for real in WSL, the only place this repo's python lives.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import * as drv from '../eval_driver.mjs';
import { toWsl } from '../run_one.mjs';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const PIN = 'gemini-3.8-flash';
const PRICE = { input_per_mtok: 0, output_per_mtok: 0, cache_write_per_mtok: 0, cache_read_per_mtok: 0, billing: 'stub' };

function trace(task) {
  return JSON.stringify({
    task: { data: { id: task } }, ok: true, errors: [],
    traces: [{ tools: [], nodes: [{ message: { role: 'assistant', content: 'Done.' } }], calls: [{ usage: { prompt_tokens: 10, completion_tokens: 2 } }],
      rewards: { outcome: { score: 1 } }, ok: true, errors: [], stop_condition: 'agent_completed', timing: { start: 1, scoring: { end: 2 } } }],
  });
}

const rollout = (served, over = {}) => ({ label: 'x', requests: 2, upstream_tries: 2, wait_ms: 0, pace_ms: 0, retries_429: 0, retries_5xx: 0,
  prompt_tokens: 10, completion_tokens: 2, cached_tokens: 0, statuses: { 200: 2 }, served_models: served, ...over });

test('summarize.py reads a quota-stopped Gemini tree: the stopped rollout is skipped, the graded one counts', { timeout: 300e3 }, async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'judge-c-quota-tree-'));
  const pricing = path.join(dir, 'pricing.json');
  fs.writeFileSync(pricing, JSON.stringify({ [PIN]: PRICE }));
  const planFile = path.join(dir, 'plan.json');
  fs.writeFileSync(planFile, JSON.stringify({ id: 'full-gemini', out_root: path.join(dir, 'runs'), pricing, rollouts: 1, tasks: ['T01-1', 'T01-3'],
    proxy: { rpm: 10, tpm: null }, models: [{ key: PIN, harness: 'openai', model_id: PIN, base_url: 'https://example.invalid/v1/', api_key_env: 'JUDGE_C_QT_KEY', served_model_check: true }] }));
  const steps = [
    { trace: trace('T01-1'), state: { rollout: rollout([PIN]), daily_exhausted: false } },
    { state: { rollout: rollout([], { statuses: { 429: 1 } }), daily_exhausted: true, reset_at: '2026-12-03T08:00:00Z', reset_at_ms: 1796284800000 } },
  ];
  let n = 0;
  const io = {
    proxyUrl: async () => 'http://127.0.0.1:1',
    wslBash: async (script, opts) => {
      const step = steps[n++];
      if (step.trace) opts.onLine(`judge-c-vf-trace: ${step.trace}`);
      opts.onLine(`judge-c-proxy-state: ${JSON.stringify(step.state)}`);
      return { code: step.trace ? 0 : 1, stdout: '', stderr: '' };
    },
  };
  process.env.JUDGE_C_QT_KEY = 'unused';
  let t = 1e6;
  const code = await drv.main(['--plan', planFile, '--unit', 'U99'], { io, log: () => {}, error: () => {}, runDeps: { now: () => t, sleep: async ms => { t += ms; } } });
  delete process.env.JUDGE_C_QT_KEY;
  assert.equal(code, drv.QUOTA_EXIT);
  const root = path.join(dir, 'runs', 'full-gemini');
  assert.ok(fs.existsSync(path.join(root, PIN, 'T01-3', '1')), 'the stopped rollout left its folder');
  assert.ok(!fs.existsSync(path.join(root, PIN, 'T01-3', '1', 'done.json')));
  const out = path.join(dir, 'out');
  const cmd = `cd ${toWsl(REPO)} && python3 -I evals/summarize.py --runs-root '${toWsl(root)}' --out-dir '${toWsl(out)}'`;
  const r = spawnSync('wsl', ['-d', 'Ubuntu', '-e', 'bash', '-lc', cmd], { encoding: 'utf8', windowsHide: true });
  assert.equal(r.status, 0, `${r.stdout}\n${r.stderr}`);
  const s = JSON.parse(fs.readFileSync(path.join(out, 'summary.json'), 'utf8'));
  assert.deepEqual([s.tasks, s.models[PIN].n, s.models[PIN].passes, s.models[PIN].pass_at_5], [1, 1, 1, null]);
});
