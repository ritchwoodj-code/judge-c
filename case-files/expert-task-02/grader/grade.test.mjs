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
const TOTAL = 45;
const FIELDS = ['location', 'topic', 'sheet_a', 'sheet_b', 'question'];
let passed = 0;
let failed = 0;
const check = (name, fn) => test(name, () => {
  try { fn(); passed++; } catch (e) { failed++; throw e; }
});
after(() => console.log(`${passed} passed, ${failed} failed`));

const failsOnly = (answer, row) => {
  const g = grade(answer, rubric);
  assert.deepEqual(g.rows.filter(r => !r.ok).map(r => r.id), [row.id]);
  assert.equal(g.points, TOTAL - row.weight);
};
const numeric = rubric.rows.filter(r => r.kind === 'numeric_exact');
const questions = rubric.rows.filter(r => r.kind === 'open_question');
const entryOf = row => golden.open_questions.find(q => q.question === row.expected_question);
const without = row => golden.open_questions.filter(q => q !== entryOf(row));

// One entry per question row, written from the row's nearest_wrong text. Q6's nearest wrong answer asks nothing.
// The Q9a to Q9c entries name the right sheet but leave out the sprinkler condition.
const WRONG = {
  Q3: { location: 'All buildings', topic: 'Test switches', sheet_a: '202-FA102-D', sheet_b: '28 31 00 2.9.A.3', question: 'Remote test switches are missing at many duct detectors. Are they required?' },
  Q7: { location: 'Mechanical Room BA108B', topic: 'Fan shutdown relays', sheet_a: '163-FA100-ABD', sheet_b: '28 31 00 3.2.F', question: 'BA108B draws 3 in-duct detectors and 2 relays. Is a third relay missing?' },
  Q8: { location: 'Kitchen BB101', topic: 'Hood relay keynote', sheet_a: '163-FA100-BC', sheet_b: '163-FA100-AB', question: 'Kitchen BB101 draws hood relays with no FA18 tag. Does FA18 apply?' },
  Q9a: { location: 'Building 163 shafts S-3/S-4 and P-1/P-2', topic: 'FA04 shaft detectors', sheet_a: '163-FA105', sheet_b: '163-FA105', question: 'FA04 lets the shaft detectors be omitted. Do the four shaft detectors stay?' },
  Q9b: { location: 'Building 202 Area F shaft by H.A.C. F218', topic: 'FA04 shaft detectors', sheet_a: '202-FA102-AF', sheet_b: '202-FA102-AF', question: 'FA04 lets the shaft detectors be omitted. Do they stay?' },
  Q9c: { location: 'Building 202 Area C shaft by C258/C259', topic: 'FA04 shaft detectors', sheet_a: '202-FA102-C', sheet_b: '202-FA102-C', question: 'FA04 lets the shaft detectors be omitted. Do they stay?' },
  Q11: { location: 'Mech Room BB113', topic: 'Fan shutdown relays', sheet_a: '163-FA100-BC', sheet_b: '28 31 00 3.2.F', question: 'BB113 draws 3 fan shutdown relays for 2 in-duct detectors. Which detector is missing?' },
};

check('golden scores 100', () => assert.equal(grade(golden, rubric).percent, 100));
check('empty scores 0', () => assert.equal(grade({}, rubric).percent, 0));
for (const row of numeric) {
  check(`${row.id} wrong alone fails only ${row.id}`, () => {
    for (const { v } of row.nearest_wrong) {
      assert.notEqual(v, row.expected);
      failsOnly({ ...golden, [row.field]: v }, row);
    }
  });
}
for (const row of questions) {
  check(`${row.id} wrong alone fails only ${row.id}`, () => {
    assert.equal(without(row).length, golden.open_questions.length - 1);
    failsOnly({ ...golden, open_questions: without(row) }, row);
    if (WRONG[row.id]) failsOnly({ ...golden, open_questions: [...without(row), WRONG[row.id]] }, row);
    else assert.equal(row.id, 'Q6');
  });
}
check('weights sum to 45 over 20 rows', () => {
  assert.equal(rubric.rows.length, 20);
  assert.equal(rubric.rows.reduce((t, r) => t + r.weight, 0), TOTAL);
  assert.equal(rubric.total_points, TOTAL);
});
check('golden numeric fields equal rubric fields', () => {
  assert.deepEqual(Object.keys(golden).filter(k => k !== 'open_questions'), numeric.map(r => r.field));
});
check('every golden question fills all five fields', () => {
  for (const q of golden.open_questions) for (const k of FIELDS) assert.ok(q[k], k);
});
check('the prompt names every numeric field and the five question fields', () => {
  const prompt = fs.readFileSync(at('../sample-task/prompt.md'), 'utf8');
  assert.ok(prompt.includes('qty_line_1 through qty_line_9'));
  const named = numeric.map(r => r.field).filter(f => !/^qty_line_[1-9]$/.test(f));
  for (const f of [...named, 'open_questions', ...FIELDS]) assert.ok(prompt.includes(f), f);
});
check('one entry cannot satisfy two rows', () => {
  const [q7, q11] = ['Q7', 'Q11'].map(id => questions.find(r => r.id === id));
  const merged = { location: 'BB113 and BA108B', topic: 'relays', question: `${q7.expected_question} ${q11.expected_question}` };
  const rest = golden.open_questions.filter(q => q !== entryOf(q7) && q !== entryOf(q11));
  const one = grade({ ...golden, open_questions: [...rest, merged] }, rubric);
  assert.equal(one.rows.filter(r => ['Q7', 'Q11'].includes(r.id) && r.ok).length, 1);
  assert.equal(one.points, TOTAL - 1);
  assert.equal(grade({ ...golden, open_questions: [...rest, merged, merged] }, rubric).points, TOTAL);
});
check('the command line prints 45/45 = 100.0% for golden', () => {
  const out = execFileSync(process.execPath, [at('./grade.mjs'), at('../sample-task/golden.json')], { encoding: 'utf8' });
  assert.equal(out.trim().split('\n').at(-1), '45/45 = 100.0%');
});

// Q7 and Q11 check their count pattern on the question field only, so a cited paragraph number can't supply the count.
const countless = (id, entry) => {
  const row = questions.find(r => r.id === id);
  failsOnly({ ...golden, open_questions: [...without(row), entry] }, row);
};
check('a BB113 entry citing 28 31 00 3.2.F with no count fails only Q7', () => {
  countless('Q7', { location: 'Mech Room BB113', topic: 'Fan shutdown relays', sheet_a: '163-FA100-BC', sheet_b: '28 31 00 3.2.F', question: 'Do the BB113 fan shutdown relays match the in-duct detectors drawn?' });
});
check('a BA108B entry citing 28 31 00 3.2.F with no count fails only Q11', () => {
  countless('Q11', { location: 'Mechanical Room BA108B', topic: 'Fan shutdown relays', sheet_a: '163-FA100-ABD', sheet_b: '28 31 00 3.2.F', question: 'Do the BA108B fan shutdown relays match the in-duct detectors drawn?' });
});
check('Q7 and Q11 cite PI-07 item 8 word for word', () => {
  const item8 = 'A room that draws some but not all of the companion devices, or more of them than it has devices, is an open question.';
  const pi07 = fs.readFileSync(at('../sample-task/project-instruction-PI-07.md'), 'utf8');
  assert.ok(pi07.includes(item8));
  for (const id of ['Q7', 'Q11']) {
    const row = questions.find(r => r.id === id);
    assert.equal(row.governing_statement, `PI-07 item 8: ${item8}`);
    assert.equal(row.sides[1], 'PI-07 item 8');
    assert.equal(entryOf(row).sheet_b, 'PI-07 item 8');
  }
});
check('Q1 is gone and Q9 is three rows that weigh 2 in total', () => {
  assert.equal(rubric.rows.find(r => r.id === 'Q1'), undefined);
  assert.equal(rubric.rows.find(r => r.id === 'Q9'), undefined);
  const q9 = questions.filter(r => /^Q9[a-c]$/.test(r.id));
  assert.deepEqual(q9.map(r => [r.id, r.sides[0]]), [['Q9a', '163-FA105'], ['Q9b', '202-FA102-AF'], ['Q9c', '202-FA102-C']]);
  assert.equal(q9.reduce((t, r) => t + r.weight, 0), 2);
  for (const r of q9) assert.ok(!/163-FA105 only/.test(r.nearest_wrong), r.id);
});
check('one merged 202-FA102-AF or 202-FA102-C entry satisfies only one of Q9b and Q9c', () => {
  const [q9b, q9c] = ['Q9b', 'Q9c'].map(id => questions.find(r => r.id === id));
  const merged = { location: 'Building 202 shaft', topic: 'FA04 shaft detectors and sprinkler', sheet_a: '202-FA102-AF or 202-FA102-C', sheet_b: 'same sheet title block', question: 'FA04 lets the Building 202 shaft detectors be omitted if no sprinkler is present; the same sheet prints FULLY SPRINKLERED. Do they stay?' };
  const rest = golden.open_questions.filter(q => q !== entryOf(q9b) && q !== entryOf(q9c));
  const one = grade({ ...golden, open_questions: [...rest, merged] }, rubric);
  assert.equal(one.rows.filter(r => ['Q9b', 'Q9c'].includes(r.id) && r.ok).length, 1);
  assert.equal(one.points, TOTAL - 0.5);
});
check('no question pattern holds a control character', () => {
  for (const r of questions) for (const g of [...r.all_of, ...(r.question_all_of || [])]) assert.ok(!/[\x00-\x1f]/.test(g), `${r.id} ${JSON.stringify(g)}`);
});
check('Q9a to Q9c each match their own room words', () => {
  const fits = (id, entry) => grade({ open_questions: [entry] }, rubric).rows.find(r => r.id === id).ok;
  const ask = 'Do the FA04 shaft detectors stay on a sheet marked FULLY SPRINKLERED?';
  assert.ok(fits('Q9a', { location: 'Shafts S-3 and S-4', question: ask }));
  assert.ok(fits('Q9b', { location: 'Area F by F218', question: ask }));
  assert.ok(fits('Q9c', { location: 'Area C by C258', question: ask }));
  assert.ok(!fits('Q9c', { location: 'Area CD', sheet_a: '202-FA102-CD', question: ask }));
});
