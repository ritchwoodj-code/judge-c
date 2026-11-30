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
const lost = r => [...r.detail.matchAll(/^fail (R\d+)/gm)].map(m => m[1]);
const cell = v => String(v).replaceAll('|', '\\|');
const table = (head, rows) => [head, head.map(() => '---'), ...rows.map(r => r.map(cell))].map(r => `| ${r.join(' | ')} |`).join('\n');

const models = [...new Set(summary.map(r => r.model))];
const capped = summary.filter(r => r.outcome === 'step_limit').length;
const full = summary.length >= PLANNED;
const stats = models.map(m => {
  const runs = summary.filter(r => r.model === m);
  const done = runs.filter(r => r.outcome !== 'step_limit');
  return { m, runs: runs.length, capped: runs.length - done.length, scores: runs.map(r => r.score), all: mean(runs.map(r => r.score)), without: mean(done.map(r => r.score)) };
});

// Rubric table.
const rubricMd = `# Rubric

The grader reads \`grader/rubric.json\`, and \`process/make-tables.mjs\` wrote this table from it. It holds ${rubric.rows.length} rows and ${rubric.total_points} points. Each row compares one field with one value. The grader ignores case and outer spaces, and it reads an underscore as a space.

${table(['Row', 'Field', 'Expected value', 'Weight', 'Governing source', 'Nearest wrong answer'], rubric.rows.map(r => [r.id, r.key, r.expected, r.weight, r.source, r.nearest_wrong]))}
`;

// 05: every run.
const meanPart = full
  ? `## Per-model means

The first mean counts a step-limit run at its score. The second mean leaves step-limit runs out.

${table(['Model', 'Runs', 'Step-limit runs', 'Scores', 'Mean, all runs', 'Mean without step-limit runs'], stats.map(s => [s.m, s.runs, s.capped, s.scores.join(', '), s.all, s.without]))}`
  : `## Run count

The summary holds ${summary.length} of ${PLANNED} planned runs, so this note gives no mean.`;
const probeMd = `# 05 Local probe

\`process/make-tables.mjs\` wrote this note from \`summary.json\`. The author typed no score.

${AUTHORSHIP}

## Setup

The author ran the Claude models opus, sonnet and haiku on a local command-line harness with vision. Each model had three tools: \`Bash\`, \`Read\` and \`Write\`. It saw the files that \`sample-task/prompt.md\` lists.

The harness put this text before the prompt on every run, and a blank line separated the two.

> ${BEFORE_PROMPT}

The run record gives each run a limit of 30 steps. ${capped} of these ${summary.length} runs hit that limit. The command line's turn counter isn't the step count, because it passes 30 on these completed runs. This note claims no definition of a step.

The author set the step-limit rule on 24 Nov 2026 at 16:10, after 2 such runs on another case file. The rule counts a run that ends at the limit at the score of the answer it left, or 0 with no answer. The author never retries such a run after that rule. Because the rule came after those 2 runs, this note gives each mean both ways.

## Every run

The probe finished ${summary.length} of ${PLANNED} planned runs.

${table(['Model', 'Run', 'Outcome', 'Score', 'Rows failed'], summary.map(r => [r.model, r.run, r.outcome, r.score, lost(r).join(', ') || 'none']))}

${meanPart}
`;

// 07: the cost of one mistake, regraded from golden.
const LEFT = 'Assuming the left car is D';
const MISTAKES = [
  [LEFT, { a302_section1_left_car: 'D', a302_section1_new_plunger_drawn_on: 'D', ep105_section1_car_e_circuit: 'PP-9' }],
  ['Keeping the M-102 letters for the physical cars', { a302_section1_left_car: 'D', a302_section1_new_plunger_drawn_on: 'D', existing_sump_car: 'D', ep105_section1_car_e_circuit: 'PP-9' }],
  ['Using the M-102 letters for the sump only', { existing_sump_car: 'D' }],
  ['Trusting the A-302 plunger labels', { new_plunger_car: 'E' }],
  ['Copying the EP105 circuits onto EP103', { ep103_car_d_pit_circuit: 'PP-9', ep103_car_e_pit_circuit: 'PP-3' }],
  ['Not applying P00005', { pump_unit_type: 'submersible', car_buffers: 'existing', jambs_and_sills: 'existing' }],
  ['Assuming the contractor replaces each unit in place', { new_car_d_unit_stands_where: 'old D unit' }],
  ['Reversing the plan north lettering', { m102_north_car: 'D', a102_north_car: 'E' }],
];
const costs = MISTAKES.map(([name, swap]) => {
  const g = grade({ ...golden, ...swap }, rubric);
  const rows = g.rows.filter(r => !r.ok).map(r => r.id);
  const points = g.total - g.points;
  return { name, rows, points, share: 100 * points / g.total };
}).sort((a, b) => b.points - a.points);
const top = costs[0];
const left = costs.find(c => c.name === LEFT);
const imperfect = summary.filter(r => lost(r).length);
const all3 = imperfect.filter(r => left.rows.every(id => lost(r).includes(id)));
const side = top.share > LINE ? 'above' : 'not above';

// Disclosures from the 27 Nov 2026 mock review. The rubric stays unchanged.
const wrongOf = r => r.nearest_wrong.split(':')[0].trim();
const CHAIN = ['R2', 'R3', 'R4', 'R5', 'R9'];
const chainGrade = grade({ ...golden, ...Object.fromEntries(rubric.rows.filter(r => CHAIN.includes(r.id)).map(r => [r.key, wrongOf(r)])) }, rubric);
const chainLost = chainGrade.rows.filter(r => !r.ok).map(r => r.id);
if (chainLost.join() !== CHAIN.join()) throw new Error('the lettering chain lost other rows');
const chain = { points: chainGrade.total - chainGrade.points, share: 100 * (chainGrade.total - chainGrade.points) / chainGrade.total };
const carRows = rubric.rows.filter(r => ['D', 'E'].includes(r.expected));
const allE = grade(Object.fromEntries(carRows.map(r => [r.key, 'E'])), rubric);
// Each field takes the value that ES-03 prints for it.
const COPY = {
  new_plunger_car: 'E',
  a302_section1_new_plunger_drawn_on: 'E',
  ep105_section1_car_e_circuit: 'PP-3',
  new_car_d_unit_stands_where: 'old D unit',
  pump_unit_type: 'submersible',
  car_buffers: 'new',
  jambs_and_sills: 'existing',
};
const copyPass = grade(COPY, rubric).rows.filter(r => r.ok).map(r => r.id);
const list = a => (a.length > 1 ? `${a.slice(0, -1).join(', ')} and ${a.at(-1)}` : a.join(''));
const cascadeMd = `# 07 Rubric and cascade

${AUTHORSHIP}

\`process/make-tables.mjs\` wrote this note. It puts one named mistake into the golden answer, regrades it and counts the points lost out of ${rubric.total_points}.

${table(['Mistake', 'Rows lost', 'Points lost', 'Share'], costs.map(c => [c.name, c.rows.join(', '), c.points, `${c.share.toFixed(1)}%`]))}

## What the table shows

The largest share is ${top.share.toFixed(1)}%. ${top.name} costs ${top.points} of ${rubric.total_points} points. That share is ${side} the author's ${LINE}% line. The build left the rubric unchanged, and the author published that share as measured on 30 Nov 2026, so any fix goes to v2.

${left.rows.join(', ')} share one orientation reading. ${left.name} costs ${left.points} of ${rubric.total_points} points, which is ${left.share.toFixed(1)}%. ${all3.length} of the ${imperfect.length} probe runs that lost points lost all ${left.rows.length} of those rows. ${all3.length === 1 ? 'That run is' : 'Those runs are'} ${all3.map(r => `${r.model} run ${r.run}`).join(' and ')}.

## What the 27 Nov 2026 mock review added

These are disclosures, and the author changed no row, value or weight.

One lettering belief can carry ${list(CHAIN)} together. The grader fails all ${CHAIN.length} rows when each takes its nearest wrong answer. That chain costs ${chain.points} of ${rubric.total_points} points, which is ${chain.share.toFixed(1)}%. That share is larger than the ${top.share.toFixed(1)}% in the table above. The author published that chain as measured on 30 Nov 2026, so any fix goes to v2.

A model that answers E on every car field earns ${allE.points} of ${rubric.total_points} points. The car fields are ${list(carRows.map(r => r.id))}.

A model that copies ES-03 into the fields passes ${list(copyPass)}. Fixing these paths needs rubric changes, and the author published the rubric as measured on 30 Nov 2026, so any fix goes to v2.

This note covers only the named mistakes. It doesn't prove that no other mistake costs more.
`;

const readmeBlock = `${full ? `${table(['Model', 'Runs', 'Scores', 'Mean'], stats.map(s => [s.m, s.runs, s.scores.join(', '), s.all]))}

${stats.map(s => `The ${s.m} model scored 100 on ${s.scores.filter(x => x === 100).length} of ${s.runs} runs, with a mean of ${s.all}.`).join(' ')} ${capped} runs hit the step limit.` : `The probe holds ${summary.length} of ${PLANNED} runs, so this file gives no mean.`}

The largest share of points one named mistake can cost is ${top.share.toFixed(1)}%. That is ${side} the author's ${LINE}% line.`;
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
