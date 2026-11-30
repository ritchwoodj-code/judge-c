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
const AUTHORSHIP = "AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.";
const BEFORE_PROMPT = 'You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.';
const LINE = 30;
const mean = a => (a.length ? (a.reduce((t, x) => t + x, 0) / a.length).toFixed(1) : 'none');
const graded = r => /^(PASS|fail) R\d+/m.test(r.detail);
const lost = r => [...r.detail.matchAll(/^fail (R\d+)/gm)].map(m => m[1]);
const lostCell = r => (graded(r) ? lost(r).join(', ') || 'none' : 'no graded answer');
const cell = v => String(v).replaceAll('|', '\\|');
const table = (head, rows) => [head, head.map(() => '---'), ...rows.map(r => r.map(cell))].map(r => `| ${r.join(' | ')} |`).join('\n');
const list = a => (a.length > 1 ? `${a.slice(0, -1).join(', ')} and ${a.at(-1)}` : a.join(''));
const runs = n => `${n} run${n === 1 ? '' : 's'}`;

const models = [...new Set(summary.map(r => r.model))];
const capped = summary.filter(r => r.outcome === 'step_limit');
const ungraded = summary.filter(r => !graded(r));
const full = summary.length >= PLANNED;
const stats = models.map(m => {
  const mine = summary.filter(r => r.model === m);
  const done = mine.filter(r => r.outcome !== 'step_limit');
  const always = rubric.rows.map(r => r.id).filter(id => mine.every(r => lost(r).includes(id)));
  return { m, n: mine.length, capped: mine.length - done.length, done: done.length, scores: mine.map(r => r.score), all: mean(mine.map(r => r.score)), without: mean(done.map(r => r.score)), always };
});

// Rubric table.
const rubricMd = `# Rubric

The grader reads \`grader/rubric.json\`, and \`process/make-tables.mjs\` wrote this table from it. It holds ${rubric.rows.length} rows and ${rubric.total_points} points. Each row compares one field with one value. Number rows take a number or a number in quotes. The tolerance is 1 for kPa and kg, and 0.1 for L/s, psi and gpm. For text rows the grader ignores case and extra spaces, and it reads \`_\` as a space.

${table(['Row', 'Field', 'Expected value', 'Weight', 'Governing source', 'Nearest wrong answer', 'Why someone gives it'], rubric.rows.map(r => [r.id, r.key, r.expected, r.weight, r.source, r.nearest_wrong, r.nearest_wrong_reason]))}
`;

// 05: every run.
const meanTable = table(['Model', 'Runs', 'Step-limit runs', 'Scores', 'Mean, all runs', 'Mean without step-limit runs', 'Runs in the second mean'], stats.map(s => [s.m, s.n, s.capped, s.scores.join(', '), s.all, s.without, s.done]));
const meanPart = full
  ? `## Per-model means

The first mean counts a step-limit run at its score. The second mean leaves step-limit runs out.

${meanTable}

${stats.filter(s => s.capped).map(s => `The ${s.m} second mean rests on ${runs(s.done)} of ${s.n}.`).join(' ') || `The probe holds ${summary.length} runs. No run hit the step limit, so both means match.`}`
  : `## Run count

The summary holds ${summary.length} of ${PLANNED} planned runs, so this note gives no mean.`;
const probeMd = `# 05 Local probe

\`process/make-tables.mjs\` wrote this note from \`summary.json\`. The author typed no score.

${AUTHORSHIP}

## Setup

The author ran the Claude models opus, sonnet and haiku on a local command-line harness with vision. Each model had three tools: \`Bash\`, \`Read\` and \`Write\`. It saw the files that \`sample-task/prompt.md\` lists.

The harness put this text before the prompt on every run, and a blank line separated the two.

> ${BEFORE_PROMPT}

The run record gives each run a limit of 30 steps. ${capped.length} of these ${summary.length} runs ended at that limit. The command line's turn counter isn't the step count, because it passed 30 on all 6 sonnet and haiku runs, and all 6 completed. This note claims no definition of a step.

The author set the step-limit rule on 24 Nov 2026 at 16:10, after 2 such runs. Both of those runs were on another case file, case file 03. The rule counts a run that ends at the limit at the score of the answer it left, or 0 with no answer. ${capped.length ? 'The rule sets the score of each such run here.' : 'The rule changes nothing here, because no run ended at the limit.'} This note still gives each mean both ways.

All ${summary.length} runs counted on try 1. The probe used revision 2 of the prompt.

## Every run

The probe finished ${summary.length} of ${PLANNED} planned runs. ${ungraded.length} runs left no graded answer.

${table(['Model', 'Run', 'Outcome', 'Score', 'Rows failed'], summary.map(r => [r.model, r.run, r.outcome, r.score, lostCell(r)]))}

${meanPart}
`;

// 07: the cost of one mistake, regraded from golden.
const blank = ids => Object.fromEntries(rubric.rows.filter(r => ids.includes(r.id)).map(r => [r.key, null]));
const MISREADS = [
  ['Unit text added to every number', Object.fromEntries(rubric.rows.filter(r => r.type === 'number').map(r => [r.key, `${r.expected} ${r.key.split('_').at(-1)}`]))],
  ['No psi value converted to kPa', { minimum_net_pressure_at_150_percent_kpa: 81, jockey_pump_start_kpa: 120, jockey_pump_stop_kpa: 125, electric_pump_start_kpa: 110, diesel_pump_start_kpa: 100, psv_004_set_point_kpa: 150, psv_007_set_point_kpa: 100 }],
  ['Atmospheric pressure (101 kPa) added to six set points', Object.fromEntries(rubric.rows.filter(r => /^(jockey_pump_st|electric_pump_start|diesel_pump_start|psv_00\d_set)/.test(r.key) && r.type === 'number').map(r => [r.key, r.expected + 101]))],
  ['Rated flow used for 150%', { fire_pump_flow_at_150_percent_lps: 63.1, electric_pump_submitted_net_pressure_at_150_percent_kpa: 867, diesel_pump_submitted_net_pressure_at_150_percent_psi: 125.3 }],
  ['GC501 trusted for the start chain', { jockey_pump_start_kpa: 745, jockey_pump_stop_kpa: 820, electric_pump_start_kpa: 676, diesel_pump_start_kpa: 607 }],
  ['Drawings over spec', { minimum_net_pressure_at_150_percent_kpa: 493, diesel_engine_cooling: 'raw water' }],
  ['PSV-005 read for both valves', { psv_004_set_point_kpa: 965, psv_007_set_point_kpa: 965 }],
];
const SKIPPED = [
  ['Accepting the submittal on every line', Object.fromEntries(rubric.rows.map(r => [r.key, r.submitted]))],
  ['Leaving R5 to R13 blank', blank(['R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R11', 'R12', 'R13'])],
];
const price = cases => cases.map(([name, swap]) => {
  const g = grade({ ...golden, ...swap }, rubric);
  const points = g.total - g.points;
  return { name, rows: g.rows.filter(r => !r.ok).map(r => r.id), points, share: 100 * points / g.total };
}).sort((a, b) => b.points - a.points);
const misreads = price(MISREADS);
const skipped = price(SKIPPED);
const top = misreads[0];
const topForm = misreads.filter(c => c.name !== 'Unit text added to every number')[0];
const tied = misreads.filter(c => c.points === top.points);
const topSkip = skipped[0];
const accept = skipped.find(c => c.name === 'Accepting the submittal on every line');
const copyPass = rubric.rows.map(r => r.id).filter(id => !accept.rows.includes(id));
if (!copyPass.includes('R1')) throw new Error('R1 no longer passes on the submittal value');
const pct = c => `${c.share.toFixed(1)}%`;
const side = c => (c.share > LINE ? 'above' : 'not above');
const costTable = (head, cases) => table([head, 'Rows lost', 'Points lost', 'Share'], cases.map(c => [c.name, c.rows.join(', '), c.points, pct(c)]));
const cascadeMd = `# 07 Rubric and cascade

${AUTHORSHIP}

\`process/make-tables.mjs\` wrote this note. It puts one named case into the golden answer, regrades it and counts the points lost out of ${rubric.total_points}.

## One mistake

${costTable('Mistake', misreads)}

The largest share for one mistake is ${pct(top)}, which is ${top.points} of ${rubric.total_points} points. That share is ${side(top)} the author's ${LINE}% line. ${tied.length} of the ${misreads.length} mistakes costs that share. It is a format mistake, and the prompt asks for a plain number with no unit.

With the output format right, the largest share is ${pct(topForm)}, which is ${topForm.points} of ${rubric.total_points} points. The mistake is "${topForm.name}". That share is ${side(topForm)} the author's ${LINE}% line.

The author's earlier map named 24% as its largest group, 6 of 25 points. That figure left out the author's own units test answer, which scores 10 of 25 and loses 15. It also left out the psi mistake above.

## Work not done

${costTable('Skipped work', skipped)}

The largest share for skipped work is ${pct(topSkip)}, which is ${topSkip.points} of ${rubric.total_points} points. That share is ${side(topSkip)} the author's ${LINE}% line. ${topSkip.name} skips the review itself. ${skipped.filter(c => c.share > LINE).length} of the ${skipped.length} skipped-work cases are above that line. The build left the rubric unchanged, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.

## What the 27 Nov 2026 mock review added

A model can pass R1 by copying the FP-07 value. This is a disclosure, and the author changed no row, value or weight. Fixing it needs rubric changes, and the author published the rubric as measured on 30 Nov 2026, so any fix goes to v2.

## Limits of this note

These tables hold only named cases. They don't prove that no other mistake costs more. The build added the psi, atmospheric and skipped-work cases to the author's groups.
`;

const readmeBlock = `${full ? `${meanTable}

${stats.map(s => `The ${s.m} model scored 100 on ${s.scores.filter(x => x === 100).length} of ${s.n} runs, with a mean of ${s.all} over all runs.`).join(' ')}

${stats.filter(s => s.capped).map(s => `Without its ${s.capped} step-limit runs, the ${s.m} mean is ${s.without}, and that mean rests on ${runs(s.done)}.`).join(' ') || 'No run hit the step limit, so both means match.'} ${summary.every(r => r.score === 100) ? 'Every model solved the task with a full score on every run. The task doesn\'t separate these models, and the scores don\'t support calling it hard.' : ''}` : `The probe holds ${summary.length} of ${PLANNED} runs, so this file gives no mean.`}

The largest share of points one named mistake can cost is ${pct(top)}. That is ${side(top)} the author's ${LINE}% line. With the output format right, the largest share is ${pct(topForm)}, which is ${side(topForm)} that line. The largest share for named skipped work is ${pct(topSkip)}, which is ${side(topSkip)} that line.`;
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
