// Tests for grade.mjs. Run: node --test grader/grade.test.mjs
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { grade } from './grade.mjs';

const at = p => fileURLToPath(new URL(p, import.meta.url));
const rubric = JSON.parse(fs.readFileSync(at('./rubric.json'), 'utf8'));
const golden = JSON.parse(fs.readFileSync(at('../sample-task/golden.json'), 'utf8'));
let passed = 0;
let failed = 0;
const check = (name, fn) => test(name, () => {
  try { fn(); passed++; } catch (e) { failed++; throw e; }
});
after(() => console.log(`${passed} passed, ${failed} failed`));
const all = fn => Object.fromEntries(rubric.rows.map(r => [r.key, fn(r)]));

check('golden scores 100', () => assert.equal(grade(golden, rubric).percent, 100));
check('empty scores 0', () => assert.equal(grade({}, rubric).percent, 0));
for (const row of rubric.rows) {
  check(`${row.id} wrong alone fails only ${row.id}`, () => {
    assert.notEqual(row.nearest_wrong, row.expected);
    const g = grade({ ...golden, [row.key]: row.nearest_wrong }, rubric);
    assert.deepEqual(g.rows.filter(r => !r.ok).map(r => r.id), [row.id]);
    assert.equal(g.points, rubric.total_points - row.weight);
  });
}
check('weights sum to 24 over 16 rows', () => {
  assert.equal(rubric.rows.reduce((t, r) => t + r.weight, 0), 24);
  assert.equal(rubric.total_points, 24);
  assert.equal(rubric.rows.length, 16);
});
check('golden keys equal rubric keys', () => assert.deepEqual(Object.keys(golden), rubric.rows.map(r => r.key)));
check('the prompt names every key', () => {
  const prompt = fs.readFileSync(at('../sample-task/prompt.md'), 'utf8');
  for (const r of rubric.rows) assert.ok(prompt.includes(`${r.key}:`), r.key);
});
check('null scores 0, including the rows that expect 0', () => assert.equal(grade(all(() => null), rubric).points, 0));
check('blank text scores 0, including the rows that expect 0', () => assert.equal(grade(all(() => ' '), rubric).points, 0));
check('number strings pass', () => assert.equal(grade(all(r => ` ${r.expected} `), rubric).percent, 100));
check('case, spaces and underscores do not change a text match', () => {
  const g = grade(all(r => (r.type === 'text' ? ` ${r.expected.toUpperCase().replaceAll(' ', '_')} ` : r.expected)), rubric);
  assert.equal(g.percent, 100);
});
check('a number with a unit fails', () => assert.ok(grade({ ...golden, door_28_fd9_kick_plate_width_in: '39 in' }, rubric).percent < 100));
check('the command line prints 24/24 = 100.0% for golden', () => {
  const out = execFileSync(process.execPath, [at('./grade.mjs'), at('../sample-task/golden.json')], { encoding: 'utf8' });
  assert.equal(out.trim().split('\n').at(-1), '24/24 = 100.0%');
});
