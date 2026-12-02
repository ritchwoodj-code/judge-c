// C2 Unit 2: the Gemini pin in evals/models.json and evals/pricing.json, and the three Gemini plan files.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { loadPlan, manifestSplits } from '../eval_driver.mjs';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const PRIVATE = path.resolve(REPO, '..', 'judge-c-private');
const read = rel => JSON.parse(fs.readFileSync(path.join(REPO, rel), 'utf8'));
const PIN = 'gemini-3.8-flash';
const BASE_URL = 'https://generativelanguage.googleapis.com/v1beta/openai/';
const GEMINI_MODEL = { key: PIN, model_id: PIN, harness: 'openai', base_url: BASE_URL, api_key_env: 'GEMINI_API_KEY', served_model_check: true };

test('models.json pins gemini-3.8-flash with its harness labels and the served-model check', () => {
  const models = read('evals/models.json').models;
  const g = models.filter(m => m.harness === 'openai');
  assert.equal(g.length, 1);
  assert.deepEqual(g[0], {
    key: PIN,
    model_id: PIN,
    harness: 'openai',
    harness_label: 'vf-run null harness via OpenAI-compatible endpoint',
    harness_short: 'vf-run',
    sampling: 'provider default (reasoning_effort unset)',
    served_model_check: true,
    base_url: BASE_URL,
    api_key_env: 'GEMINI_API_KEY',
  });
  const claude = models.filter(m => m.harness === 'claude');
  assert.deepEqual(claude.map(m => m.key), ['claude-haiku-5-5', 'claude-sonnet-5-5', 'claude-opus-5-5']);
  for (const m of claude) assert.equal(m.harness_short, 'Claude Code', m.key);
});

test('pricing.json keys the Gemini prices by the pin, keeps them and notes the 2027-01-01 doubling', () => {
  const p = read('evals/pricing.json');
  assert.equal(p.gemini, undefined);
  const g = p[PIN];
  assert.deepEqual([g.input_per_mtok, g.output_per_mtok, g.cache_read_per_mtok], [0.75, 3.75, 0.075]);
  assert.match(g.notes, /January 1, 2027/);
  assert.match(g.notes, /\$1\.50 input, \$7\.50 output and \$0\.15/);
});

const PUBLIC_IDS = [...manifestSplits(fs.readFileSync(path.join(REPO, 'evals', 'task-manifest.csv'), 'utf8'))]
  .filter(([, split]) => split === 'public').map(([id]) => id);
const HOLDOUT_IDS = [...manifestSplits(fs.readFileSync(path.join(REPO, 'evals', 'task-manifest.csv'), 'utf8'))]
  .filter(([, split]) => split === 'holdout').map(([id]) => id);

test('the Gemini pilot plan runs T02-2, T01-3 and T05-5 for 5 rollouts each under its own id', () => {
  const p = read('evals/pilot/gemini-pilot.json');
  assert.equal(p.id, 'gemini-pilot');
  assert.equal(p.out_root, 'evals/runs');
  assert.equal(p.pricing, 'evals/pricing.json');
  assert.equal(p.rollouts, 5);
  assert.equal(p.order, 'rollout-major');
  assert.deepEqual(p.tasks, ['T02-2', 'T01-3', 'T05-5']);
  assert.deepEqual(p.models, [GEMINI_MODEL]);
  assert.deepEqual(Object.keys(p.proxy).sort(), ['rpm', 'tpm']);
});

test('the full Gemini plan runs the 40 public ids rollout-major, with proxy limits left for P-L', () => {
  const p = read('evals/full/full-gemini.json');
  assert.equal(p.id, 'full-gemini');
  assert.notEqual(p.id, read('evals/full/full.json').id);
  assert.equal(p.out_root, 'evals/runs');
  assert.equal(p.rollouts, 5);
  assert.equal(p.order, 'rollout-major');
  assert.deepEqual(p.tasks, PUBLIC_IDS);
  assert.equal(p.tasks.length, 40);
  assert.deepEqual(p.models, [GEMINI_MODEL]);
  assert.deepEqual(p.proxy, { rpm: null, tpm: null });
});

// Joseph decided C2 runs public tasks only, so the private Gemini holdout plan is kept but disabled.
test('the private Gemini holdout plan is disabled, kept under a new name, and the driver refuses it', { skip: !fs.existsSync(PRIVATE) && 'judge-c-private is absent' }, () => {
  const dir = path.join(PRIVATE, 'holdout');
  assert.equal(fs.existsSync(path.join(dir, 'full-holdout-gemini.json')), false);
  const kept = path.join(dir, 'full-holdout-gemini.json.disabled-no-gemini-holdout');
  const p = JSON.parse(fs.readFileSync(kept, 'utf8'));
  assert.equal(p.id, 'full-holdout-gemini');
  assert.deepEqual([...p.tasks].sort(), [...HOLDOUT_IDS].sort());
  assert.match(fs.readFileSync(path.join(dir, 'README-gemini-holdout.md'), 'utf8'), /public tasks only/);
  const pricing = JSON.parse(fs.readFileSync(path.join(REPO, 'evals', 'pricing.json'), 'utf8'));
  assert.throws(() => loadPlan(p, pricing, { privateRoot: PRIVATE }), /holdout tasks and holdout_manifest run on the claude harness only/);
});

test('pilot.json and COMMANDS.md mark the 3-model pilot historical and point at gemini-pilot.json', () => {
  const p = read('evals/pilot/pilot.json');
  assert.match(p.note, /^Historical:/);
  assert.match(p.note, /evals\/pilot\/gemini-pilot\.json/);
  const cmds = fs.readFileSync(path.join(REPO, 'evals', 'pilot', 'COMMANDS.md'), 'utf8');
  assert.match(cmds.split('\n')[0], /historical/i);
  assert.match(cmds.split('\n')[0], /evals\/pilot\/gemini-pilot\.json/);
});
