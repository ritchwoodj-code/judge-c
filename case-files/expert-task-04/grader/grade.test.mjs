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

check('golden scores 100', () => assert.equal(grade(golden, rubric).percent, 100));
check('empty scores 0', () => assert.equal(grade({}, rubric).percent, 0));
for (const row of rubric.rows) {
  check(`${row.id} wrong alone fails only ${row.id}`, () => {
    const wrong = row.nearest_wrong.split(':')[0].trim();
    assert.notEqual(wrong.toLowerCase(), row.expected.toLowerCase());
    const g = grade({ ...golden, [row.key]: wrong }, rubric);
    assert.deepEqual(g.rows.filter(r => !r.ok).map(r => r.id), [row.id]);
    assert.equal(g.points, rubric.total_points - row.weight);
  });
}
check('weights sum to total_points', () => assert.equal(rubric.rows.reduce((t, r) => t + r.weight, 0), rubric.total_points));
check('golden keys equal rubric keys', () => assert.deepEqual(Object.keys(golden), rubric.rows.map(r => r.key)));
check('the prompt names every key', () => {
  const prompt = fs.readFileSync(at('../sample-task/prompt.md'), 'utf8');
  for (const r of rubric.rows) assert.ok(prompt.includes(r.key), r.key);
});
check('case, outer spaces and underscores do not change a match', () => {
  const g = grade({ ...golden, new_plunger_car: ' d ', new_car_d_unit_stands_where: 'OLD_E_unit', pump_unit_type: 'Either ' }, rubric);
  assert.equal(g.percent, 100);
});
check('a changed word fails', () => assert.ok(grade({ ...golden, pump_unit_type: 'either one' }, rubric).percent < 100));
check('the command line prints 21/21 = 100.0% for golden', () => {
  const out = execFileSync(process.execPath, [at('./grade.mjs'), at('../sample-task/golden.json')], { encoding: 'utf8' });
  assert.equal(out.trim().split('\n').at(-1), '21/21 = 100.0%');
});
