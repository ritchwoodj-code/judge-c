// Tests for runners/analyze.mjs on synthetic folders with hand-computed values. No real task id appears here.
// Scratch folders sit under ops/proof/U65/scratch/, and each test deletes its own.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import nodeTest, { after } from 'node:test';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import * as mod from '../analyze.mjs';
import { FILES, analyze, bootstrap, familyOf, passAtK, rolloutToolStats } from '../analyze.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ANALYZE = path.join(HERE, '..', 'analyze.mjs');
const SCRATCH = path.resolve(HERE, '..', '..', 'ops', 'proof', 'U65', 'scratch');
const HARNESS = 'Synthetic harness label';
const MODEL = 'claude-fern-9';
const PRICING = { [MODEL]: { input_per_mtok: 3, output_per_mtok: 15, cache_write_per_mtok: 3.75, cache_read_per_mtok: 0.3, billing: 'subscription' } };
const SCORES = { 'T90-1': [0.5, 0.5, 0.5, 0.5, 0.5], 'T90-2': [1, 1, 1, 1, 1], 'T90-3': [1, 1, 0.999, 0, 0], 'T90-4': [1, 1, 1, 1, 0] };
const VOID_KEY = `${MODEL}/T90-4/5`;
const HOLD = { 'T91-1': [1, 1, 1, 1, 1], 'T91-2': [1, 0, 0, 0, 0] };
const VOID_AUDIT = '# x\nVOID: synthetic fault\n';
const OK = { tool: 'read_file', status: 'ok' };

let passed = 0;
let failed = 0;
const test = (name, fn) => nodeTest(name, async t => {
  try { await fn(t); passed += 1; } catch (err) { failed += 1; throw err; }
});
after(() => console.log(`${passed} passed, ${failed} failed`));

const put = (file, text) => { fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, text); };
const jl = v => `${JSON.stringify(v)}\n`;

function writeRollout(root, key, score, calls = [OK], { audit = '# clean\n', done = true, usage = {} } = {}) {
  const dir = path.join(root, key);
  put(path.join(dir, 'score.json'), jl({ task_id: key.split('/')[1], score }));
  put(path.join(dir, 'usage.json'), jl({ input_tokens: 10000, output_tokens: 0, cache_creation_input_tokens: 0, cache_read_input_tokens: 0, num_turns: 10, wall_s: 60, ...usage }));
  put(path.join(dir, 'tools.jsonl'), jl({ calls: calls.length }) + calls.map(jl).join(''));
  put(path.join(dir, 'audit.txt'), audit);
  if (done) put(path.join(dir, 'done.json'), jl({ unit: 'U99' }));
}

function writeRun(root, scores, opts = () => ({})) {
  const status = {};
  for (const [task, list] of Object.entries(scores)) {
    list.forEach((score, i) => {
      const key = `${MODEL}/${task}/${i + 1}`;
      const o = opts(key);
      status[key] = o.status ?? { state: 'done', attempts: 1, unit: 'U99' };
      writeRollout(root, key, score, o.calls, o);
    });
  }
  put(path.join(root, 'status.json'), jl(status));
}

// The T90-1 rollouts hold the 2 tool errors: rollout 1 never recovers, and rollout 2 does.
function setup(t) {
  fs.mkdirSync(SCRATCH, { recursive: true });
  const base = fs.mkdtempSync(path.join(SCRATCH, 't-'));
  t.after(() => fs.rmSync(base, { recursive: true, force: true }));
  const repo = path.join(base, 'repo');
  const runs = path.join(repo, 'runs');
  const row = (id, split, tier, lh) => `${id},${id.split('-')[0]},Synthetic,${split},0,${tier},${tier},1,1,${lh},x`;
  put(path.join(repo, 'evals', 'task-manifest.csv'), ['task_id,template,trade,split,seed,tier,difficulty,difficulty_score,oracle_calls,long_horizon,canary',
    row('T90-1', 'public', 'easy', 'no'), row('T90-2', 'public', 'easy', 'no'), row('T90-3', 'public', 'medium', 'yes'), row('T90-4', 'public', 'hard', 'yes'),
    row('T91-1', 'holdout', 'easy', 'private'), row('T91-2', 'holdout', 'hard', 'private')].join('\n') + '\n');
  put(path.join(repo, 'evals', 'models.json'), jl({ models: [{ key: MODEL, harness: 'claude', harness_label: HARNESS }] }));
  put(path.join(repo, 'evals', 'pricing.json'), jl(PRICING));
  writeRun(runs, SCORES, key => ({
    ...(key === VOID_KEY ? { audit: VOID_AUDIT, done: false, status: { state: 'failed', attempts: 3, unit: 'U99' } } : {}),
    ...(key === `${MODEL}/T90-1/1` ? { calls: [{ tool: 'sql_query', status: 'error' }, { tool: 'api_get', status: 'ok' }] } : {}),
    ...(key === `${MODEL}/T90-1/2` ? { calls: [{ tool: 'sql_query', status: 'error' }, { tool: 'sql_query', status: 'ok' }] } : {}),
  }));
  const out = path.join(repo, 'out');
  const holdout = path.join(base, 'private', 'hold');
  const go = (extra = {}) => analyze({ repo, runs, out, ...extra });
  const read = f => fs.readFileSync(path.join(out, f), 'utf8');
  return { base, repo, runs, out, holdout, go, read };
}

// Edits one status entry in place. A null patch value removes the field.
function setStatus(root, key, patch) {
  const f = path.join(root, 'status.json');
  const s = JSON.parse(fs.readFileSync(f, 'utf8'));
  s[key] = Object.fromEntries(Object.entries({ ...s[key], ...patch }).filter(([, v]) => v !== null));
  put(f, jl(s));
}

function csv(text) {
  const [head, ...rows] = text.trim().split('\n').filter(l => !l.startsWith('#')).map(l => l.split(','));
  return rows.map(r => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}
const tier = (c, name) => csv(c.read('passk.csv')).find(r => r.set === 'public' && r.tier === name);
const num = (cell, want) => assert.ok(Math.abs(Number(cell) - want) < 0.000051, `${cell} is not ${want}`);
const nothing = c => assert.equal(fs.existsSync(c.out), false);

// passAtK(5,2,2): C(3,2) is 3. C(5,2) is 10. 1 - 3/10 is 0.7.
// passAtK(6,1,5): C(5,5) is 1. C(6,5) is 6. 1 - 1/6.
test('passAtK matches the hand-computed values, c=0, c=n and n<k', () => {
  assert.ok(Math.abs(passAtK(5, 2, 2) - 0.7) < 1e-12);
  assert.ok(Math.abs(passAtK(6, 1, 5) - (1 - 1 / 6)) < 1e-12);
  assert.equal(passAtK(5, 0, 5), 0);
  assert.equal(passAtK(5, 5, 5), 1);
  assert.equal(passAtK(4, 4, 5), null);
});

// Easy: pass@1 is (0 + 1) / 2 = 0.5. pass@5 is (0 + 1) / 2 = 0.5. Reward is (0.5 + 1) / 2 = 0.75.
test('easy tier: c=0 and c=n tasks average to 0.5, with their intervals', t => {
  const c = setup(t);
  c.go();
  const r = tier(c, 'easy');
  assert.deepEqual([r.tasks_planned, r.tasks_scored, r.rollouts, r.harness], ['2', '2', '10', HARNESS]);
  num(r.pass_at_1, 0.5); num(r.pass_at_1_lo, 0); num(r.pass_at_1_hi, 1);
  num(r.pass_at_5, 0.5); num(r.pass_at_5_lo, 0); num(r.pass_at_5_hi, 1);
  num(r.mean_reward, 0.75); num(r.mean_reward_lo, 0.5); num(r.mean_reward_hi, 1);
});

// Medium: 2 of 5 pass, so pass@1 is 0.4. 5 - 2 = 3 is under k, so pass@5 is 1. Reward is 2.999 / 5.
test('score 0.999 is not a pass', t => {
  const c = setup(t);
  c.go();
  const r = tier(c, 'medium');
  num(r.pass_at_1, 0.4); num(r.pass_at_5, 1); num(r.mean_reward, 2.999 / 5);
});

// Hard: 4 scored rollouts all pass, so pass@1 is 1, and 4 is under 5, so pass@5 is n/a.
test('a VOID rollout is excluded and counted, and n<k prints n/a', t => {
  const c = setup(t);
  const { lines } = c.go();
  assert.ok(lines.includes('VOID rollouts excluded: 1'));
  const r = tier(c, 'hard');
  assert.equal(r.rollouts, '4');
  num(r.pass_at_1, 1); num(r.mean_reward, 1);
  assert.deepEqual([r.pass_at_5, r.pass_at_5_lo, r.pass_at_5_hi], ['n/a', 'n/a', 'n/a']);
  assert.match(c.read('passk.md'), /VOID rollouts excluded: 1/);
});

// All tiers: (0 + 1 + 0.4 + 1) / 4 = 0.6. Reward: (0.5 + 1 + 2.999/5 + 1) / 4 = 0.77495.
test('all-tiers row takes the mean over tasks, and one short task makes pass@5 n/a', t => {
  const c = setup(t);
  const { lines } = c.go();
  const r = tier(c, 'all');
  assert.deepEqual([r.tasks_planned, r.rollouts, r.pass_at_5], ['4', '19', 'n/a']);
  num(r.pass_at_1, 0.6); num(r.mean_reward, 0.77495);
  // Passes: 0 + 5 + 2 + 4 = 11 of 19.
  assert.ok(lines.some(l => l.includes('Fern 11 of 19')));
  assert.ok(lines.some(l => l.includes('20261124')));
  assert.match(c.read('passk.md'), /20261124/);
});

test('a VOID rollout with no score file or done marker is VOID, not missing', t => {
  const c = setup(t);
  for (const f of ['score.json', 'usage.json', 'tools.jsonl']) fs.rmSync(path.join(c.runs, VOID_KEY, f));
  assert.ok(c.go().lines.includes('VOID rollouts excluded: 1'));
});

test('a missing rollout is refused and writes no file', t => {
  for (const what of ['', 'done.json', 'score.json', 'usage.json', 'tools.jsonl', 'audit.txt']) {
    const c = setup(t);
    fs.rmSync(path.join(c.runs, MODEL, 'T90-2', '5', what), { recursive: true });
    assert.throws(() => c.go(), /1 of 20 planned rollouts missing.*--partial/);
    nothing(c);
  }
});

// 18 scored plus 1 VOID is 19 done of 20.
test('--partial writes all 7 files, each with the PARTIAL counts', t => {
  const c = setup(t);
  fs.rmSync(path.join(c.runs, MODEL, 'T90-2', '5'), { recursive: true });
  c.go({ partial: true });
  assert.equal(FILES.length, 7);
  assert.deepEqual(fs.readdirSync(c.out).sort(), [...FILES].sort());
  for (const f of FILES) {
    assert.match(c.read(f).split('\n')[0], /judge-c-generated/);
    assert.match(c.read(f).split('\n')[1], /PARTIAL: done 19 of 20 planned/);
  }
  assert.equal(tier(c, 'easy').pass_at_5, 'n/a');
  num(tier(c, 'easy').pass_at_1, 0.5);
});

test('a task with no scored rollout leaves pass@1 to the scored tasks and pass@5 at n/a', t => {
  const c = setup(t);
  fs.rmSync(path.join(c.runs, MODEL, 'T90-2'), { recursive: true });
  c.go({ partial: true });
  const r = tier(c, 'easy');
  assert.deepEqual([r.tasks_planned, r.tasks_scored, r.rollouts, r.pass_at_5], ['2', '1', '5', 'n/a']);
  num(r.pass_at_1, 0);
});

test('a complete run carries no PARTIAL line, and two runs are byte-identical', t => {
  const c = setup(t);
  c.go();
  const first = FILES.map(c.read);
  assert.ok(first.every(x => !x.includes('PARTIAL') && !x.includes('\r') && !x.includes(c.base)));
  assert.ok(first.every(x => x.includes(HARNESS)));
  c.go();
  assert.deepEqual(FILES.map(c.read), first);
  c.go({ out: path.join(c.repo, 'out2') });
  assert.deepEqual(FILES.map(f => fs.readFileSync(path.join(c.repo, 'out2', f), 'utf8')), first);
});

// sql_query: 1 + 2 = 3 calls, 2 errors. Both error rollouts hold 1 error each, and 1 recovers.
// All tools: 3 sql_query + 1 api_get + 17 read_file = 21 calls over 19 scored rollouts.
test('tool rates are exact, and another tool ok call is not a recovery', t => {
  const c = setup(t);
  c.go();
  const rows = csv(c.read('tool-scores.csv'));
  assert.deepEqual(rows.map(r => r.tool), ['read_file', 'write_file', 'sql_query', 'api_get', 'api_post', 'all']);
  const sql = rows.find(r => r.tool === 'sql_query');
  assert.deepEqual([sql.rollouts, sql.calls, sql.errors, sql.rollouts_with_error, sql.rollouts_recovered], ['19', '3', '2', '2', '1']);
  num(sql.calls_per_rollout, 3 / 19);
  num(sql.error_rate, 2 / 3);
  num(sql.recovered_share_of_rollouts, 1 / 19);
  num(sql.recovered_share_of_error_rollouts, 0.5);
  const all = rows.find(r => r.tool === 'all');
  assert.deepEqual([all.calls, all.errors, all.rollouts_recovered], ['21', '2', '1']);
  num(all.error_rate, 2 / 21);
  const none = rows.find(r => r.tool === 'write_file');
  assert.deepEqual([none.calls, none.error_rate, none.recovered_share_of_error_rollouts], ['0', 'n/a', 'n/a']);
});

test('an error after the last ok call of its tool is not recovered', () => {
  const call = (tool, status) => ({ tool, status });
  assert.deepEqual(rolloutToolStats([call('a', 'ok'), call('a', 'error'), call('b', 'ok')]), { calls: 3, errors: 1, unknown: 0, recovered: false });
  assert.equal(rolloutToolStats([call('a', 'error'), call('b', 'ok'), call('a', 'ok')]).recovered, true);
});

test('calls with no status give n/a errors, and a foreign tool gets its own row', t => {
  const c = setup(t);
  writeRollout(c.runs, `${MODEL}/T90-2/1`, 1, [{ name: 'odd, tool', arguments: {} }]);
  c.go();
  const text = c.read('tool-scores.csv');
  assert.match(text, /"odd, tool",19,1,/);
  const all = csv(text).find(r => r.tool === 'all');
  assert.deepEqual([all.errors, all.error_rate, all.rollouts_recovered], ['n/a', 'n/a', 'n/a']);
});

// Each of the 20 rollouts, the VOID one too, has 10,000 input tokens at $3 per million, so $0.03.
// 20 x $0.03 is $0.60, and the subscription path pays 0.00.
test('costs.csv and cost.md keep the VOID spend and show 0.00 actual', t => {
  const c = setup(t);
  c.go();
  const rows = csv(c.read('costs.csv'));
  assert.equal(rows.length, 1);
  assert.deepEqual([rows[0].template, rows[0].rollouts, rows[0].input_tok, rows[0].actual_usd], ['T90', '20', '200000', '0.000000']);
  num(rows[0].list_price_usd_equiv, 0.6);
  assert.match(c.read('cost.md'), /\| 200000 \| 0 \| 0 \| 0\.600000 \| 0\.00 \|/);
  assert.match(c.read('cost.md'), /VOID/);
});

// The yes split holds T90-3 and T90-4: pass@1 is (0.4 + 1) / 2 = 0.7, with 5 + 4 = 9 rollouts.
// The no split holds 10 rollouts and 2 + 2 + 8 = 12 calls, so 1.20 calls per rollout.
test('difficulty.md and long-horizon.md carry splits and denominators', t => {
  const c = setup(t);
  c.go();
  assert.match(c.read('difficulty.md'), /Tiers are labels from a formula over the generator's knobs, set before any run\./);
  assert.match(c.read('difficulty.md'), /\| T90 \| 4 \| 4 \| 19 \| 0\.6/);
  assert.match(c.read('long-horizon.md'), /\| yes \| 2 \| 2 \| 9 \| 0\.70/);
  assert.match(c.read('long-horizon.md'), /\| no \| 2 \| 2 \| 10 \| .* \| 10\.00 \| 1\.20 \|/);
});

test('a null num_turns prints n/a for the turn mean', t => {
  const c = setup(t);
  writeRollout(c.runs, `${MODEL}/T90-1/1`, 0.5, [OK], { usage: { num_turns: null } });
  c.go();
  assert.match(c.read('long-horizon.md'), /\| no \| 2 \| 2 \| 10 \| .* \| n\/a \| 1\.10 \|/);
});

test('broken input is refused even with --partial, and writes no file', t => {
  const one = `${MODEL}/T90-1/1`;
  const score = v => c => put(path.join(c.runs, one, 'score.json'), v);
  const status = fn => c => {
    const f = path.join(c.runs, 'status.json');
    const s = JSON.parse(fs.readFileSync(f, 'utf8'));
    fn(s);
    put(f, jl(s));
  };
  const cases = [
    [c => fs.rmSync(path.join(c.runs, 'status.json')), /status\.json/],
    [c => writeRollout(c.runs, `${MODEL}/T90-1/6`, 1), /no status key/],
    [c => writeRollout(c.runs, 'claude-moss-9/T90-1/1', 1), /no status key/],
    [status(s => { delete s[`${MODEL}/T90-1/3`]; }), /grid/],
    [status(s => { s['other/T90-1/1'] = {}; }), /unknown model/],
    [status(s => { s[`${MODEL}/T99-9/1`] = {}; }), /manifest/],
    [status(s => { s['../x'] = {}; }), /not model\/task\/rollout/],
    [score(jl({ task_id: 'T90-2', score: 1 })), /task_id/],
    [score(jl({ task_id: 'T90-1', score: 1.01 })), /score/],
    [score(jl({ task_id: 'T90-1', score: -0.1 })), /score/],
    [score(jl({ task_id: 'T90-1', score: null })), /score/],
    [score('{"task_id":"T90-1","score":1e999}'), /score/],
    [score('{'), /score\.json/],
    [c => put(path.join(c.runs, one, 'tools.jsonl'), jl({ calls: 2 }) + jl(OK)), /tools\.jsonl/],
    [c => put(path.join(c.runs, one, 'tools.jsonl'), jl({ calls: 1 }) + jl({ tool: 'x', status: 'maybe' })), /tools\.jsonl/],
    [c => writeRollout(c.runs, one, 1, [OK], { usage: { input_tokens: null } }), /usage\.json/],
    [c => writeRollout(c.runs, `${MODEL}/T91-1/1`, 1), /no status key/],
    [status(s => { for (let i = 1; i <= 5; i += 1) s[`${MODEL}/T91-1/${i}`] = {}; }), /holdout/],
    [c => put(path.join(c.repo, 'evals', 'pricing.json'), '{}'), /pricing/],
  ];
  for (const [breakIt, want] of cases) {
    const c = setup(t);
    breakIt(c);
    assert.throws(() => c.go({ partial: true }), err => want.test(err.message) && !err.message.includes('T91'));
    nothing(c);
  }
});

test('an out folder inside the run folder is refused', t => {
  const c = setup(t);
  const out = path.join(c.runs, 'tables');
  assert.throws(() => c.go({ out }), /--out/);
  assert.throws(() => c.go({ out: c.runs }), /--out/);
  assert.equal(fs.existsSync(out), false);
});

// Holdout: pass@1 is (1 + 0.2) / 2 = 0.6. pass@5 is (1 + 1) / 2 = 1. Reward is (1 + 0.2) / 2 = 0.6. n is 10.
test('holdout adds one aggregate row per model and no task detail', t => {
  const c = setup(t);
  writeRun(c.holdout, HOLD);
  const { lines } = c.go({ holdout: c.holdout });
  const rows = csv(c.read('passk.csv')).filter(r => r.set === 'holdout');
  assert.equal(rows.length, 1);
  const r = rows[0];
  assert.deepEqual([r.model, r.harness, r.rollouts, r.tier, r.tasks_planned, r.pass_at_1_lo], [MODEL, HARNESS, '10', '', '', '']);
  num(r.pass_at_1, 0.6); num(r.pass_at_5, 1); num(r.mean_reward, 0.6);
  assert.match(c.read('passk.md'), /## Holdout aggregates/);
  for (const text of [...FILES.map(c.read), lines.join('\n')]) assert.ok(!/T91|private/.test(text));
  // The 20 public rollouts still make up the whole cost table.
  assert.equal(csv(c.read('costs.csv'))[0].rollouts, '20');
  assert.match(c.read('cost.md'), / Holdout rollout spend is not included\.\n/);
});

test('holdout n<k prints n/a, and a missing holdout rollout needs --partial', t => {
  const c = setup(t);
  writeRun(c.holdout, HOLD);
  fs.rmSync(path.join(c.holdout, MODEL, 'T91-2', '5'), { recursive: true });
  assert.throws(() => c.go({ holdout: c.holdout }), /^Error: holdout: 1 of 10 planned rollouts missing/);
  nothing(c);
  c.go({ holdout: c.holdout, partial: true });
  const r = csv(c.read('passk.csv')).find(x => x.set === 'holdout');
  assert.deepEqual([r.rollouts, r.pass_at_5], ['9', 'n/a']);
  for (const f of FILES) assert.match(c.read(f), /PARTIAL holdout: done 9 of 10 planned/);
});

test('every holdout error prints a fixed reason with no task id and no path', t => {
  const breaks = [
    c => put(path.join(c.holdout, MODEL, 'T91-1', '1', 'score.json'), jl({ task_id: 'T91-2', score: 1 })),
    c => put(path.join(c.holdout, MODEL, 'T91-1', '1', 'usage.json'), '{'),
    c => fs.rmSync(path.join(c.holdout, 'status.json')),
    c => writeRollout(c.holdout, `${MODEL}/T91-1/6`, 1),
    c => put(path.join(c.holdout, 'status.json'), jl({ [`${MODEL}/T90-1/1`]: {} })),
    c => fs.rmSync(c.holdout, { recursive: true }),
  ];
  for (const b of breaks) {
    const c = setup(t);
    writeRun(c.holdout, HOLD);
    b(c);
    assert.throws(() => c.go({ holdout: c.holdout, partial: true }), err => /^holdout: /.test(err.message) && !/T9\d|private|[\\/]/.test(err.message) && !err.cause);
    nothing(c);
  }
  const c = setup(t);
  const inside = path.join(c.repo, 'hold');
  writeRun(inside, HOLD);
  assert.throws(() => c.go({ holdout: inside }), /^Error: holdout: the run folder must sit outside the repo$/);
  assert.throws(() => c.go({ holdout: c.runs }), /^Error: holdout: /);
  writeRun(c.holdout, HOLD);
  assert.throws(() => c.go({ holdout: c.holdout, out: path.join(c.holdout, 'o') }), /^Error: --out must not sit inside a run folder$/);
});

test('the bootstrap is seeded per cell, and family names come from the model key', () => {
  const vals = [0, 0.2, 0.4, 1];
  assert.deepEqual(bootstrap(vals, 'a|easy|p1'), bootstrap(vals, 'a|easy|p1'));
  assert.deepEqual(bootstrap([1, 1, 1], 'x'), [1, 1]);
  assert.equal(bootstrap([], 'x'), null);
  assert.equal(familyOf('claude-opus-5-5'), 'Opus');
  assert.equal(familyOf('gemini'), 'Gemini');
});

test('adding a model moves no other model interval', t => {
  const c = setup(t);
  c.go();
  const before = csv(c.read('passk.csv'));
  const other = 'claude-moss-9';
  const f = path.join(c.runs, 'status.json');
  const s = JSON.parse(fs.readFileSync(f, 'utf8'));
  for (const key of Object.keys(s)) {
    const k2 = key.replace(MODEL, other);
    s[k2] = { state: 'done' };
    writeRollout(c.runs, k2, 1);
  }
  put(f, jl(s));
  put(path.join(c.repo, 'evals', 'models.json'), jl({ models: [MODEL, other].map(key => ({ key, harness_label: HARNESS })) }));
  put(path.join(c.repo, 'evals', 'pricing.json'), jl({ ...PRICING, [other]: PRICING[MODEL] }));
  c.go();
  assert.deepEqual(csv(c.read('passk.csv')).filter(r => r.model === MODEL), before);
});

// 3 tasks x 5 rollouts is 15 planned. Passes: 5 + 5 + 4 = 14 of 15. The copy turns the one failing rollout into a VOID.
test('an unresolved VOID is refused by name, and --partial never prints 14 of 14', t => {
  const c = setup(t);
  const runs = path.join(c.repo, 'full');
  writeRun(runs, { 'T90-1': [1, 1, 1, 1, 1], 'T90-2': [1, 1, 1, 1, 1], 'T90-3': [1, 1, 0, 1, 1] });
  assert.ok(c.go({ runs, out: path.join(c.repo, 'out-full') }).lines.some(l => l.includes('Fern 14 of 15')));
  const copy = path.join(c.repo, 'copy');
  fs.cpSync(runs, copy, { recursive: true });
  const key = `${MODEL}/T90-3/3`;
  put(path.join(copy, key, 'audit.txt'), VOID_AUDIT);
  setStatus(copy, key, { state: 'retry' });
  for (const f of ['done.json', 'score.json']) fs.rmSync(path.join(copy, key, f));
  assert.throws(() => c.go({ runs: copy }), err => err.message.includes('1 of 15 planned rollouts missing') && err.message.includes(key));
  nothing(c);
  const { lines } = c.go({ runs: copy, partial: true });
  for (const text of [...FILES.map(c.read), lines.join('\n')]) {
    assert.ok(!text.includes('14 of 14'));
    assert.ok(text.includes('PARTIAL: done 14 of 15 planned, of which VOID 0'));
  }
  assert.ok(lines.some(l => l.includes('PARTIAL passes: Fern 14, scored 14, VOID 0, missing 1, planned 15')), lines.join('\n'));
});

// The second model passes all 20 rollouts, and its one pending rollout leaves 19 scored.
test('a model with no missing rollout keeps its plain count line in a partial run', t => {
  const c = setup(t);
  const other = 'claude-moss-9';
  const f = path.join(c.runs, 'status.json');
  const s = JSON.parse(fs.readFileSync(f, 'utf8'));
  for (const key of Object.keys(s)) {
    s[key.replace(MODEL, other)] = { state: 'done' };
    writeRollout(c.runs, key.replace(MODEL, other), 1);
  }
  put(f, jl(s));
  put(path.join(c.repo, 'evals', 'models.json'), jl({ models: [MODEL, other].map(key => ({ key, harness_label: HARNESS })) }));
  put(path.join(c.repo, 'evals', 'pricing.json'), jl({ ...PRICING, [other]: PRICING[MODEL] }));
  setStatus(c.runs, `${other}/T90-1/1`, { state: 'pending' });
  const { lines } = c.go({ partial: true });
  assert.ok(lines.includes(`${MODEL} (${HARNESS}) passes: Fern 11 of 19`));
  assert.ok(lines.includes(`${other} (${HARNESS}) PARTIAL passes: Moss 19, scored 19, VOID 0, missing 1, planned 20`));
});

// The default run holds 20 planned rollouts, with VOID_KEY as its one final VOID.
test('only a failed VOID with 3 attempts and no done.json is final', t => {
  const one = `${MODEL}/T90-2/5`;
  const doneFile = (c, key) => path.join(c.runs, key, 'done.json');
  const cases = [
    ...['pending', 'retry', 'void_infra', 'done', null, 'odd'].map(state => [VOID_KEY, c => setStatus(c.runs, VOID_KEY, { state })]),
    [VOID_KEY, c => setStatus(c.runs, VOID_KEY, { attempts: 2 })],
    [VOID_KEY, c => setStatus(c.runs, VOID_KEY, { attempts: null })],
    [VOID_KEY, c => put(doneFile(c, VOID_KEY), jl({ unit: 'U99' }))],
    ...['pending', 'retry', 'void_infra', 'failed', null].map(state => [one, c => setStatus(c.runs, one, { state })]),
    [one, c => { setStatus(c.runs, one, { state: 'failed', attempts: 3 }); fs.rmSync(doneFile(c, one)); }],
  ];
  for (const [key, change] of cases) {
    const c = setup(t);
    change(c);
    assert.throws(() => c.go(), err => err.message.includes('1 of 20 planned rollouts missing') && err.message.includes(key));
    nothing(c);
    const voids = key === VOID_KEY ? 0 : 1;
    c.go({ partial: true });
    for (const f of FILES) assert.ok(c.read(f).includes(`PARTIAL: done 19 of 20 planned, of which VOID ${voids}`));
  }
});

test('the final-attempt limit equals the one in the driver', () => {
  const driver = fs.readFileSync(path.join(HERE, '..', 'eval_driver.mjs'), 'utf8');
  assert.equal(String(mod.MAX_ATTEMPTS), driver.match(/export const MAX_ATTEMPTS = (\d+);/)[1]);
});

test('an unresolved holdout rollout is refused with counts and causes and no task id', t => {
  const c = setup(t);
  writeRun(c.holdout, HOLD);
  setStatus(c.holdout, `${MODEL}/T91-2/5`, { state: 'retry' });
  assert.throws(() => c.go({ holdout: c.holdout }), err => /^holdout: 1 of 10 planned rollouts missing/.test(err.message)
    && err.message.includes('state retry 1') && !/T91|private|claude/.test(err.message));
  nothing(c);
});

// 10,000 x 0.025 is 250 values in each tail, so each bound sits 250 places in from its end.
test('the interval bounds leave the same count in each tail', () => {
  assert.equal(mod.RESAMPLES, 10000);
  assert.deepEqual(mod.BOUNDS, [250, 10000 - 1 - 250]);
  const values = Array.from({ length: 12 }, (_, i) => Math.sqrt(i + 1));
  const [lo, hi] = bootstrap(values, 'cell');
  assert.ok(lo < hi);
  assert.deepEqual(bootstrap(values.map(v => -v), 'cell'), [-hi, -lo]);
});

// T90-3: the fifth score is 1 - 1e-4, so the reward is 1 - 2e-5, which toFixed(4) alone rounds up to a full 1.
test('a value just below 1 never prints as a full 1, and a true 1 does', t => {
  const ONE = (1).toFixed(4);
  const BELOW = (1 - 1e-4).toFixed(4);
  const c = setup(t);
  put(path.join(c.runs, MODEL, 'T90-3', '3', 'score.json'), jl({ task_id: 'T90-3', score: 1 }));
  put(path.join(c.runs, MODEL, 'T90-3', '4', 'score.json'), jl({ task_id: 'T90-3', score: 1 }));
  put(path.join(c.runs, MODEL, 'T90-3', '5', 'score.json'), jl({ task_id: 'T90-3', score: 1 - 1e-4 }));
  c.go();
  const r = tier(c, 'medium');
  assert.deepEqual([r.mean_reward, r.mean_reward_lo, r.mean_reward_hi], [BELOW, BELOW, BELOW]);
  assert.ok(c.read('difficulty.md').includes(`| medium | 1 | 1 | 5 | ${(0.8).toFixed(4)} | ${BELOW} |`));
  assert.deepEqual([tier(c, 'easy').mean_reward_hi, tier(c, 'hard').mean_reward], [ONE, ONE]);
});

test('the CLI refuses bad flags and an in-repo holdout folder without echoing a path', t => {
  const run = (...args) => spawnSync(process.execPath, [ANALYZE, ...args], { encoding: 'utf8' });
  assert.equal(run('--runs', 'x').status, 2);
  const stray = run('hidden-path');
  assert.equal(stray.status, 2);
  assert.ok(stray.stderr.includes('usage') && !stray.stderr.includes('hidden-path'));
  const c = setup(t);
  writeRun(c.holdout, HOLD);
  const r = run('--runs', c.runs, '--holdout', c.holdout, '--out', c.out);
  assert.equal(r.status, 2);
  assert.match(r.stderr, /holdout: the run folder must sit outside the repo/);
  assert.ok(!/T91|hold[\\/]/.test(r.stdout + r.stderr));
  nothing(c);
});
