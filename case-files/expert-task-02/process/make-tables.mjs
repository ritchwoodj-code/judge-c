// Writes sample-task/rubric.md, process 05 and 07 and the README score block.
// Every score comes from summary.json and every share comes from the grader.
// Usage: node make-tables.mjs [--check | --print]   (neither flag writes; --check exits 1 on any difference, --print prints the notes)
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { grade } from '../grader/grade.mjs';

const at = p => fileURLToPath(new URL(p, import.meta.url));
const text = p => fs.readFileSync(at(p), 'utf8').replaceAll('\r\n', '\n');
const summary = JSON.parse(text('./summary.json'));
const rubric = JSON.parse(text('../grader/rubric.json'));
const golden = JSON.parse(text('../sample-task/golden.json'));
const PLANNED = 9;
const AUTHORSHIP = "AI agents drafted the submittal (quote BFL-118 and Project Instruction PI-07), the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.";
const BEFORE_PROMPT = 'You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.';
const LINE = 30;
const mean = a => (a.length ? (a.reduce((t, x) => t + x, 0) / a.length).toFixed(1) : 'none');
const lostIn = d => [...d.matchAll(/^fail ([HNQ]\d+[a-c]?)/gm)].map(m => m[1]);
const lost = r => lostIn(r.detail);
const lost3 = r => lostIn(r.detail_rev3);
const rowsIn = d => (d.match(/^(PASS|fail) /gm) || []).length;
const failOf = d => (d === '' ? 'no graded answer' : lostIn(d).length === rowsIn(d) ? `all ${rowsIn(d)} rows` : lostIn(d).join(', ') || 'none');
const RESCORED = '29 Nov 2026';
const OLD_REV = 2;
// The revision 2 note (48 points) gave this largest share for skipping every penthouse and attic plan: 29 of 48 points.
const REV2_TOP = { points: 29, total: 48 };
const cell = v => String(v).replaceAll('|', '\\|');
const table = (head, rows) => [head, head.map(() => '---'), ...rows.map(r => r.map(cell))].map(r => `| ${r.join(' | ')} |`).join('\n');
const share = p => `${(100 * p / rubric.total_points).toFixed(1)}%`;

const models = [...new Set(summary.map(r => r.model))];
const capped = summary.filter(r => r.outcome === 'step_limit').length;
const full = summary.length >= PLANNED;
const stats = models.map(m => {
  const runs = summary.filter(r => r.model === m);
  const done = runs.filter(r => r.outcome !== 'step_limit');
  return {
    m, runs: runs.length, capped: runs.length - done.length,
    scores: runs.map(r => r.score), all: mean(runs.map(r => r.score)), without: mean(done.map(r => r.score)),
    scores3: runs.map(r => r.score_rev3), all3: mean(runs.map(r => r.score_rev3)), without3: mean(done.map(r => r.score_rev3)),
  };
});

// Rubric tables.
const numeric = rubric.rows.filter(r => r.kind === 'numeric_exact');
const questions = rubric.rows.filter(r => r.kind === 'open_question');
const points = rows => rows.reduce((t, r) => t + r.weight, 0);
const rubricMd = `# Rubric

The grader reads \`grader/rubric.json\`, and \`process/make-tables.mjs\` wrote this file from it. It holds ${rubric.rows.length} rows and ${rubric.total_points} points. The ${numeric.length} number rows hold ${points(numeric)} points, and the ${questions.length} question rows hold ${points(questions)} points.

${table(['Row', 'Field', 'Expected value', 'Weight', 'Governing source', 'Nearest wrong answer'], [
    ...numeric.map(r => [r.id, r.field, r.expected, r.weight, r.source, r.nearest_wrong.map(w => `${w.v}: ${w.why}`).join('; ')]),
    ...questions.map(r => [r.id, 'open_questions', r.expected_question, r.weight, `${r.sides.join(' and ')}: ${r.governing_statement}`, r.nearest_wrong]),
  ])}

## How the grader matches

A number row passes when the field equals the expected value exactly.

A question row passes when one \`open_questions\` entry matches every pattern in its row below. The grader joins the entry's five text fields for the first pattern column, and it ignores case. Each entry can satisfy one row at most, and the grader picks the best assignment.

The grader tests the \`question_all_of\` patterns against the \`question\` field alone. So a paragraph number cited in \`sheet_b\` can't supply a count.

${table(['Row', 'Patterns that must all match the joined fields', 'Patterns that must match the question field (question_all_of)'], questions.map(r => [r.id, r.all_of.map(p => `\`${p}\``).join(' and '), (r.question_all_of || []).map(p => `\`${p}\``).join(' and ') || 'none']))}
`;

// 05: every run.
const meanPart = full
  ? `## Per-model means

Under each revision, the first mean counts a step-limit run at its score. The second mean leaves step-limit runs out.

${table(['Model', 'Runs', 'Step-limit runs', `Scores rev ${OLD_REV}`, `Mean rev ${OLD_REV}, all runs`, `Mean rev ${OLD_REV} without step-limit runs`, `Scores rev ${rubric.revision}`, `Mean rev ${rubric.revision}, all runs`, `Mean rev ${rubric.revision} without step-limit runs`], stats.map(s => [s.m, s.runs, s.capped, s.scores.join(', '), s.all, s.without, s.scores3.join(', '), s.all3, s.without3]))}`
  : `## Run count

The summary holds ${summary.length} of ${PLANNED} planned runs, so this note gives no mean.`;
const noAnswer = summary.filter(r => r.detail === '');
const probeMd = `# 05 Local probe

\`process/make-tables.mjs\` wrote this note from \`summary.json\`. The author typed no score.

${AUTHORSHIP}

## Setup

The author ran the Claude models opus, sonnet and haiku on a local command-line harness with vision. Each model had three tools: \`Bash\`, \`Read\` and \`Write\`. It saw the files that \`sample-task/prompt.md\` lists.

The harness put this text before the prompt on every run, and a blank line separated the two.

> ${BEFORE_PROMPT}

The run record gives each run a limit of 30 steps. ${capped} of these ${summary.length} runs ended at that limit. The command line's turn counter isn't the step count, because it passed 30 on the completed opus and haiku runs. This note claims no definition of a step.

The author set the step-limit rule on 24 Nov 2026 at 16:10, after 2 such runs on another case file. The rule counts a run that ends at the limit at the score of the answer it left, or 0 with no answer. The author never retries such a run after that rule. Because the rule came after those 2 runs, this note gives each mean both ways.

Sonnet run 3 had two tries. The audit voided the first try because it used a shared temp entry that already existed. That try left null in every number field. The first try isn't in the summary, and the second try counts.

## Every run

The probe finished ${summary.length} of ${PLANNED} planned runs. The summary has an empty grader detail for ${noAnswer.length} runs. Those runs left no \`answer.json\`, and they score 0.

The probe ran on revision ${OLD_REV}, which had 48 points. On ${RESCORED} the author rescored the saved answers on revision ${rubric.revision} and ran no model again. Revision ${rubric.revision} has ${rubric.total_points} points. Each run keeps its revision ${OLD_REV} score beside its revision ${rubric.revision} score.

${table(['Model', 'Run', 'Outcome', `Score rev ${OLD_REV}`, `Rows failed on rev ${OLD_REV}`, `Score rev ${rubric.revision}`, `Rows failed on rev ${rubric.revision}`], summary.map(r => [r.model, r.run, r.outcome, r.score, failOf(r.detail), r.score_rev3, failOf(r.detail_rev3)]))}

${meanPart}
`;

// 07: the cost of one mistake, regraded from golden. Prices come from the quote text.
const price = {};
for (const m of text('../sample-task/quote-BFL-118.md').matchAll(/^\| (\d) \| [^|]+\| [^|]+\| \d+ \| \$([\d.]+) \|/gm)) price[m[1]] = Number(m[2]);
if (Object.keys(price).length !== 9) throw new Error('quote prices not read');
const total = a => Object.entries(price).reduce((t, [line, p]) => t + p * a[`qty_line_${line}`], 0);
if (total(golden) !== golden.base_total_usd) throw new Error('golden total differs from the quote prices');
const expectedQ = id => questions.find(r => r.id === id).expected_question;
const spoil = (changes, alt = {}, drop = []) => {
  const a = { ...golden };
  for (const [line, qty] of Object.entries(changes)) a[`qty_line_${line}`] = qty;
  a.base_total_usd = total(a);
  a.open_questions = golden.open_questions.filter(q => !drop.some(id => q.question === expectedQ(id)));
  return { ...a, ...alt };
};
const MISTAKES = [
  ['Skipping every penthouse and attic plan', spoil({ 1: 124, 3: 63, 4: 15, 6: 22, 8: 0, 9: 16 }, { qty_elevator_contractor: 20 }, ['Q3'])],
  ['Skipping the 3A300 attic plan on 202-FA102-AF', spoil({ 1: 124, 3: 63, 4: 34, 8: 1 })],
  ['Moving the two Stair 7 detectors to line 4', spoil({ 3: 63, 4: 42 })],
  ['Missing the 3D300 plan', spoil({ 4: 34, 9: 16 }, {}, ['Q3'])],
  ['Missing the Building 204 door split', spoil({ 1: 134, 2: 46 })],
  ['Missing one duct note', spoil({ 3: 67, 4: 38 })],
  ['Keeping the shaft detectors and not asking Q9a, Q9b or Q9c', spoil({ 1: 133 }, { qty_alternate: 0 }, ['Q9a', 'Q9b', 'Q9c'])],
  ['Moving BC154 and BC106 to the elevator trade and not asking Q6', spoil({ 5: 6 }, { qty_elevator_contractor: 43 }, ['Q6'])],
  ['Keeping the elevator relays', spoil({ 5: 49 }, { qty_elevator_contractor: 0 })],
  ['Counting the BB116 relays twice', spoil({ 5: 16 })],
];
const costs = MISTAKES.map(([name, answer]) => {
  const g = grade(answer, rubric);
  return { name, base: answer.base_total_usd, rows: g.rows.filter(r => !r.ok).map(r => r.id), points: g.total - g.points };
}).sort((a, b) => b.points - a.points);
const top = costs[0];
const side = 100 * top.points / rubric.total_points > LINE ? 'above' : 'not above';
const over = costs.filter(c => 100 * c.points / rubric.total_points > LINE).length;

// The groups that the author's own package check used, regraded on the current points.
const GROUPS = [
  ['Door or area misread', ['H1', 'N1', 'N2']],
  ['Duct note misread', ['H1', 'N3', 'N4']],
  ['Shaft misread', ['H1', 'N1', 'N10']],
  ['Elevator relay misread', ['H1', 'N5', 'N11']],
  ['One duct symbol missed (the N4 case)', ['H1', 'N4']],
  ['BB116 counted twice', ['H1', 'N5']],
].map(([name, ids]) => ({ name, ids, points: points(rubric.rows.filter(r => ids.includes(r.id))) }));
const peak = Math.max(...GROUPS.map(g => g.points));
const OLD_TOTAL = 56;
const cappedIds = ['Q6', 'Q7', 'Q11'];
const q9Rows = questions.filter(r => /^Q9[a-c]$/.test(r.id));
const cappedRows = questions.filter(r => cappedIds.includes(r.id));
const cascadeMd = `# 07 Rubric and cascade

${AUTHORSHIP}

\`process/make-tables.mjs\` wrote this note. It puts one named mistake into the golden answer and recomputes the base total from the quote's unit prices. Then it regrades the answer and counts the points lost out of ${rubric.total_points}.

${table(['Mistake', 'Base total', 'Rows lost', 'Points lost', 'Share'], costs.map(c => [c.name, c.base, c.rows.join(', '), c.points, share(c.points)]))}

## What the table shows

The largest share is ${share(top.points)}. ${top.name} costs ${top.points} of ${rubric.total_points} points. That share is ${side} the author's ${LINE}% line. ${over} of the ${costs.length} named mistakes are above that line. On revision ${OLD_REV} the same mistake cost ${REV2_TOP.points} of ${REV2_TOP.total} points, or ${(100 * REV2_TOP.points / REV2_TOP.total).toFixed(1)}%. Revision ${rubric.revision} kept every number row weight, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.

The first two rows are floors. The author didn't place every alternate detector on an inset plan, so a model that skips an inset may also lose N10.

A wrong count also costs H1, because H1 sums the nine lines. Every named mistake in this table costs it.

## The package's own check

The author's package check listed these groups on revision 1, which had ${OLD_TOTAL} points. Its largest group was ${peak} points, or ${(100 * peak / OLD_TOTAL).toFixed(1)}% of ${OLD_TOTAL}. Revision ${rubric.revision} has ${rubric.total_points} points, so the same ${peak} points are now ${share(peak)}. The package check never listed the skipped plans.

${table(['Group', 'Rows', 'Points', `Share of ${rubric.total_points}`], GROUPS.map(g => [g.name, g.ids.join(', '), g.points, share(g.points)]))}

## Rows a model had raised before

The package notes ${cappedRows.map(r => r.id).join(', ')} as "weight capped at 2", because an earlier model run had raised them fully or in part. Their weights are ${cappedRows.map(r => `${r.id} ${r.weight}`).join(', ')}.

The package noted Q9 the same way. Revision ${rubric.revision} split Q9 into ${q9Rows.map(r => r.id).join(', ')}, one row per sheet, with weights ${q9Rows.map(r => r.weight).join(', ')}. Those weights add up to ${points(q9Rows)}, the old Q9 weight.

This note covers only the named mistakes. It doesn't prove that no other mistake costs more.
`;

// README score block.
const numberIds = numeric.map(r => r.id);
const opus = summary.filter(r => r.model === 'opus');
const opusNumbers = opus.filter(r => r.detail !== '' && !lost(r).some(id => numberIds.includes(id))).length;
const always = f => [...new Set(opus.flatMap(f))].filter(id => !numberIds.includes(id) && opus.every(r => f(r).includes(id)));
const at100 = summary.filter(r => r.score === 100 || r.score_rev3 === 100).length;
const readmeBlock = `${full ? `${table(['Model', 'Runs', `Scores rev ${OLD_REV}`, `Mean rev ${OLD_REV}`, `Scores rev ${rubric.revision}`, `Mean rev ${rubric.revision}`], stats.map(s => [s.m, s.runs, s.scores.join(', '), s.all, s.scores3.join(', '), s.all3]))}

The probe ran on revision ${OLD_REV}. On ${RESCORED} the author rescored the saved answers on revision ${rubric.revision} and ran no model again.

${at100 ? `${at100} of the ${summary.length} runs scored 100 on a revision.` : `No model scored 100 on any of the ${summary.length} runs under either revision.`} ${stats.map(s => `The ${s.m} mean is ${s.all} on revision ${OLD_REV} and ${s.all3} on revision ${rubric.revision}.`).join(' ')} ${capped} runs ended at the step limit.

The opus model passed every number row on ${opusNumbers} of ${opus.length} runs. Every point it lost was on a question row. On revision ${OLD_REV} it lost ${always(lost).join(', ')} on all ${opus.length} runs. On revision ${rubric.revision} it lost ${always(lost3).join(', ')} on all ${opus.length} runs.` : `The probe holds ${summary.length} of ${PLANNED} runs, so this file gives no mean.`}

The largest share of points one named mistake can cost is ${share(top.points)}. That is ${side} the author's ${LINE}% line. On revision ${OLD_REV} that share was ${(100 * REV2_TOP.points / REV2_TOP.total).toFixed(1)}%.`;
const START = '<!-- scores: make-tables.mjs writes this block -->';
const END = '<!-- scores end -->';
const readme = text('../README.md');
const a = readme.indexOf(START);
const b = readme.indexOf(END);
if (a < 0 || b < a) throw new Error('README.md has no score block');

const outputs = {
  '../sample-task/rubric.md': rubricMd,
  './05-local-probe.md': probeMd,
  './07-rubric-and-cascade.md': cascadeMd,
  '../README.md': `${readme.slice(0, a)}${START}\n\n${readmeBlock}\n\n${readme.slice(b)}`,
};
if (process.argv.includes('--print')) {
  console.log(`README score block\n\n${readmeBlock}\n\n${probeMd}\n${cascadeMd}`);
  process.exit(0);
}
const checkOnly = process.argv.includes('--check');
let differ = 0;
for (const [file, body] of Object.entries(outputs)) {
  const name = file.split('/').at(-1);
  if (checkOnly) {
    const same = fs.existsSync(at(file)) && text(file) === body;
    if (!same) differ++;
    console.log(`${same ? 'same' : 'DIFFERS'} ${name}`);
  } else {
    fs.mkdirSync(at(file.slice(0, file.lastIndexOf('/') + 1)), { recursive: true });
    fs.writeFileSync(at(file), body);
    console.log(`wrote ${name}`);
  }
}
if (differ) process.exit(1);
