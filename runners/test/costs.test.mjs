// Tests for runners/costs.mjs against a hand-computed fixture with its own price for each token type.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { buildRows, toCsv, writeCosts, writeCostsWith } from '../costs.mjs';

const COSTS = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'costs.mjs');

const HEADER = 'unit,template,model,rollouts,input_tok,output_tok,cache_tok,list_price_usd_equiv,actual_usd,wall_min,joseph_min';

// Both fixture models use the same prices per million tokens:
// input $3, output $15, cache write $3.75 and cache read $0.30.
const PRICES = { input_per_mtok: 3, output_per_mtok: 15, cache_write_per_mtok: 3.75, cache_read_per_mtok: 0.3 };
const PRICING = {
  'm-metered': { ...PRICES, billing: 'metered' },
  'm-sub': { ...PRICES, billing: 'subscription' },
};

// m-metered, T01-1, rollout 1, with no vf cost, so its actual cost is its list price.
// Step 1: 1,000,000 input tokens at $3 per million give $3.000000, running total $3.000000.
// Step 2: 200,000 output tokens at $15 per million give $3.000000, running total $6.000000.
// Step 3: 100,000 cache-write tokens at $3.75 per million give $0.375000, running total $6.375000.
// Step 4: 500,000 cache-read tokens at $0.30 per million give $0.150000, running total $6.525000.
const A = { input_tokens: 1000000, output_tokens: 200000, cache_creation_input_tokens: 100000, cache_read_input_tokens: 500000, num_turns: 9, wall_s: 90 };
// m-metered, T01-3, rollout 1, with no tokens and a vf cost of $0.50. Null cache counts count as 0.
const B = { input_tokens: 0, output_tokens: 0, cache_creation_input_tokens: null, cache_read_input_tokens: null, num_turns: 1, wall_s: 30, cost: 0.5 };
// The T01 m-metered row adds A and B.
// Its cache_tok is 100,000 plus 500,000, which gives 600,000.
// Its list price is $6.525000 plus $0, which gives $6.525000.
// Its actual cost starts at A's list price of $6.525000, and B's $0.50 brings the total to $7.025000.
// Its wall time is 90 s plus 30 s, which gives 120 s, and 120 s divided by 60 gives 2.00 min.
//
// m-sub, T02-1, rollout 1, on subscription billing, so its actual cost is $0.
// Step 1: 100 input tokens at $3 per million give $0.000300, running total $0.000300.
// Step 2: 20 output tokens at $15 per million give $0.000300, running total $0.000600.
// Step 3: 40 cache-write tokens at $3.75 per million give $0.000150, running total $0.000750.
// Step 4: 50 cache-read tokens at $0.30 per million give $0.000015, running total $0.000765.
// Its cache_tok is 40 plus 50, which gives 90. Its wall time is 45 s, and 45 s divided by 60 gives 0.75 min.
const C = { input_tokens: 100, output_tokens: 20, cache_creation_input_tokens: 40, cache_read_input_tokens: 50, num_turns: 3, wall_s: 45 };

const EXPECTED = [
  HEADER,
  'U99,T01,m-metered,2,1000000,200000,600000,6.525000,7.025000,2.00,0',
  'U99,T02,m-sub,1,100,20,90,0.000765,0.000000,0.75,0',
  '',
].join('\n');

const MARKER = 'judge-c-generated trace of one Judge-C rollout';
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'judge-c-costs-'));

function writeUsage(root, model, task, rollout, usage) {
  const dir = path.join(root, model, task, String(rollout));
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'usage.json'), JSON.stringify({ _marker: MARKER, ...usage }) + '\n');
}

test('buildRows and toCsv match the hand-computed fixture exactly', () => {
  const entries = [
    { model: 'm-sub', task: 'T02-1', rollout: '1', usage: C },
    { model: 'm-metered', task: 'T01-3', rollout: '1', usage: B },
    { model: 'm-metered', task: 'T01-1', rollout: '1', usage: A },
  ];
  assert.equal(toCsv(buildRows(entries, PRICING, { unit: 'U99' })), EXPECTED);
});

test('writeCosts walks every usage.json, strips the marker and regenerates instead of appending', () => {
  const root = tmp();
  const traces = path.join(root, 'traces');
  writeUsage(traces, 'm-metered', 'T01-1', 1, A);
  writeUsage(traces, 'm-metered', 'T01-3', 1, B);
  writeUsage(traces, 'm-sub', 'T02-1', 1, C);
  const pricingFile = path.join(root, 'pricing.json');
  fs.writeFileSync(pricingFile, JSON.stringify(PRICING));
  const out = path.join(root, 'costs.csv');
  writeCosts(traces, pricingFile, out, { unit: 'U99' });
  assert.equal(fs.readFileSync(out, 'utf8'), EXPECTED);
  writeCosts(traces, pricingFile, out, { unit: 'U99' });
  assert.equal(fs.readFileSync(out, 'utf8'), EXPECTED, 'a second write regenerates the same file');
  assert.equal(fs.existsSync(out + '.tmp'), false);
});

test('a usage.json whose model the pricing file lacks throws', () => {
  assert.throws(() => buildRows([{ model: 'm-none', task: 'T01-1', rollout: '1', usage: A }], PRICING, { unit: 'U99' }), /pricing has no entry for m-none/);
});

test('costs sums every archived attempt beside the done attempt, and counts the rollout once', () => {
  const root = tmp();
  const traces = path.join(root, 'traces');
  writeUsage(traces, 'm-metered', 'T01-1', 1, A);
  const dir = path.join(traces, 'm-metered', 'T01-1', '1');
  fs.writeFileSync(path.join(dir, 'done.json'), JSON.stringify({ _marker: MARKER, key: 'm-metered/T01-1/1', attempt: 3, unit: 'U99' }) + '\n');
  for (const [n, usage] of [['1', A], ['2', B]]) {
    fs.mkdirSync(path.join(dir, 'attempts', n), { recursive: true });
    fs.writeFileSync(path.join(dir, 'attempts', n, 'usage.json'), JSON.stringify({ _marker: MARKER, ...usage }) + '\n');
  }
  const out = path.join(root, 'costs.csv');
  const res = writeCostsWith(traces, PRICING, out, { unit: 'U99' });
  // A counts twice and B once. Input is 1,000,000 plus 1,000,000 plus 0, which gives 2,000,000.
  // Output is 200,000 plus 200,000, which gives 400,000. Cache is 600,000 plus 600,000, which gives 1,200,000.
  // The list price is $6.525000 plus $6.525000, which gives $13.050000.
  // The actual cost adds B's $0.50 to that, which gives $13.550000.
  // Wall time is 90 s plus 90 s plus 30 s, which gives 210 s, and 210 s divided by 60 gives 3.50 min.
  assert.equal(fs.readFileSync(out, 'utf8'), [HEADER, 'U99,T01,m-metered,1,2000000,400000,1200000,13.050000,13.550000,3.50,0', ''].join('\n'));
  assert.equal(res.unpriced, 1, 'attempt 2 has null cache counts');
});

test('the costs CLI exits 2 on a done rollout with null usage, never pricing it at 0', () => {
  const root = tmp();
  const traces = path.join(root, 'traces');
  writeUsage(traces, 'm-metered', 'T01-1', 1, { ...A, input_tokens: null });
  fs.writeFileSync(path.join(traces, 'm-metered', 'T01-1', '1', 'done.json'), JSON.stringify({ _marker: MARKER, key: 'k', attempt: 1, unit: 'U99' }) + '\n');
  const pricingFile = path.join(root, 'pricing.json');
  fs.writeFileSync(pricingFile, JSON.stringify(PRICING));
  const out = path.join(root, 'costs.csv');
  const r = spawnSync(process.execPath, [COSTS, '--root', traces, '--pricing', pricingFile, '--out', out], { encoding: 'utf8' });
  assert.equal(r.status, 2, r.stdout + r.stderr);
  assert.match(r.stderr, /has null usage/);
  assert.equal(fs.existsSync(out), false);
});

test('an empty trace root gives the header only', () => {
  const root = tmp();
  const pricingFile = path.join(root, 'pricing.json');
  fs.writeFileSync(pricingFile, JSON.stringify(PRICING));
  const out = path.join(root, 'costs.csv');
  writeCosts(path.join(root, 'absent'), pricingFile, out, { unit: 'U99' });
  assert.equal(fs.readFileSync(out, 'utf8'), HEADER + '\n');
});

test('each row takes its unit from the rollout done.json, then status.json, then the --unit default', () => {
  const root = tmp();
  const traces = path.join(root, 'traces');
  writeUsage(traces, 'm-sub', 'T02-1', 1, C);
  writeUsage(traces, 'm-sub', 'T02-1', 2, C);
  writeUsage(traces, 'm-sub', 'T02-3', 1, C);
  fs.writeFileSync(path.join(traces, 'm-sub', 'T02-1', '1', 'done.json'), JSON.stringify({ _marker: MARKER, key: 'm-sub/T02-1/1', attempt: 1, unit: 'U41' }) + '\n');
  fs.writeFileSync(path.join(traces, 'status.json'), JSON.stringify({ 'm-sub/T02-1/2': { state: 'retry', attempts: 1, unit: 'U44' } }) + '\n');
  const out = path.join(root, 'costs.csv');
  writeCostsWith(traces, PRICING, out, { unit: 'U99' });
  const rows = fs.readFileSync(out, 'utf8').trim().split('\n').slice(1).map(l => l.split(',').slice(0, 5).join(','));
  // Each unit holds one rollout of usage C, with 100 input tokens.
  assert.deepEqual(rows, ['U41,T02,m-sub,1,100', 'U44,T02,m-sub,1,100', 'U99,T02,m-sub,1,100']);
});
