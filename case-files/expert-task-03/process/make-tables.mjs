// Writes sample-task/rubric.md, process 05 and 07 and the README score block.
// Every score comes from summary.json and every share comes from the grader.
// Usage: node make-tables.mjs [--check | --print]   (neither flag writes; --check exits 1 on any difference, --print prints the notes)
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { grade } from '../grader/grade.mjs';

const at = p => fileURLToPath(new URL(p, import.meta.url));
const text = p => fs.readFileSync(at(p), 'utf8').replaceAll('\r\n', '\n');
const all = JSON.parse(text('./summary.json'));
const summary = all.filter(r => r.counted !== false);
const uncounted = all.filter(r => r.counted === false);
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

The grader reads \`grader/rubric.json\`, and \`process/make-tables.mjs\` wrote this table from it. It holds ${rubric.rows.length} rows and ${rubric.total_points} points. Each row compares one field with one value. Number rows take a number or a number in quotes, and the tolerance is 0. For text rows the grader ignores case and extra spaces, and it reads \`_\` as a space.

${table(['Row', 'Field', 'Expected value', 'Weight', 'Governing source', 'Nearest wrong answer', 'Why someone gives it'], rubric.rows.map(r => [r.id, r.key, r.expected, r.weight, r.source, r.nearest_wrong, r.nearest_wrong_reason]))}
`;

// 05: every run.
const meanTable = table(['Model', 'Runs', 'Step-limit runs', 'Scores', 'Mean, all runs', 'Mean without step-limit runs', 'Runs in the second mean'], stats.map(s => [s.m, s.n, s.capped, s.scores.join(', '), s.all, s.without, s.done]));
const meanPart = full
  ? `## Per-model means

The first mean counts a step-limit run at its score. The second mean leaves step-limit runs out.

${meanTable}

${stats.filter(s => s.capped).map(s => `The ${s.m} second mean rests on ${runs(s.done)} of ${s.n}.`).join(' ') || 'No run hit the step limit, so both means match.'}`
  : `## Run count

The summary holds ${summary.length} of ${PLANNED} planned runs, so this note gives no mean.`;
// Each reading swaps one uncounted try in for its own run.
const swaps = uncounted.filter(u => u.replaces !== null);
const reading = (m, label, u) => {
  const scores = summary.filter(r => r.model === m).map(r => (u && r.run === u.replaces ? u.score : r.score));
  return { m, label, u, scores, mean: mean(scores) };
};
const readings = [...new Set(swaps.map(u => u.model))].flatMap(m => [
  reading(m, 'the counted runs, under the step-limit rule', null),
  ...swaps.filter(u => u.model === m).map(u => reading(m, `${u.outcome === 'void' ? 'void try' : 'try'} ${u.try} counted as run ${u.run}`, u)),
]);
const late = uncounted.find(u => u.outcome === 'completed');
const voids = uncounted.filter(u => u.outcome === 'void');
const meanOf = u => readings.find(r => r.u === u).mean;
const countedMean = m => readings.find(r => r.m === m && !r.u).mean;
const readingTable = table(['Model', 'Reading', 'Scores', 'Mean'], readings.map(r => [r.m, r.label, r.scores.join(', '), r.mean]));
const probeMd = `# 05 Local probe

\`process/make-tables.mjs\` wrote this note from \`summary.json\`. The author typed no score.

${AUTHORSHIP}

## Setup

The author ran the Claude models opus, sonnet and haiku on a local command-line harness with vision. Each model had three tools: \`Bash\`, \`Read\` and \`Write\`. It saw the files that \`sample-task/prompt.md\` lists.

The harness put this text before the prompt on every run, and a blank line separated the two.

> ${BEFORE_PROMPT}

The run record gives each run a limit of 30 steps. ${capped.length} of these ${summary.length} runs ended at that limit. The command line's turn counter isn't the step count, because it passed 30 on completed runs. Those are all 3 opus runs, sonnet run 2 and haiku run 2. This note claims no definition of a step.

The author set the step-limit rule on 24 Nov 2026 at 16:10, after 2 such runs. Those 2 runs were tries 1 and 2 of sonnet run 1 on this case file. The rule counts a run that ends at the limit at the score of the answer it left, or 0 with no answer. The author never retries such a run after that rule. Because the rule came after those 2 runs, this note gives each mean both ways.

## Tries left out of the counted score

Sonnet run 1 had three tries, and try 1 counts as run 1. Tries 1 and 2 ended at the step limit with no answer. The author then started try 3 under the retry rule in force at that time. The rule changed at 16:10 while try 3 was finishing. Try 3 finished, it left a full answer, and the audit found no void. An earlier internal note wrongly said that the lead stopped try 3.

So ${late.model} run ${late.run} try ${late.try} scored ${late.score}, and the new rule leaves it out of the counted score. The sonnet mean under the step-limit rule is ${countedMean(late.model)}. The sonnet mean if try 3 is run 1 is ${meanOf(late)}.

Sonnet run 2 and haiku run 2 each had two tries. The audit voided the first try of each, because it used a shared temp folder named \`ocr\` that already existed. Try 3 of sonnet run 1 had left that folder behind. The second try counts in both runs. ${voids.map(u => `The voided ${u.model} run ${u.run} try ${u.try} scored ${u.score}. The ${u.model} mean with the void try counted is ${meanOf(u)}, and without it the mean is ${countedMean(u.model)}.`).join(' ')}

${table(['Model', 'Run', 'Try', 'Outcome', 'Score', 'Why the score leaves it out'], uncounted.map(u => [u.model, u.run, u.try, u.outcome, u.score, u.reason]))}

## Means under each reading

Each reading swaps one uncounted try in for its own run and keeps the other runs.

${readingTable}

## Every run

The probe finished ${summary.length} of ${PLANNED} planned runs. ${ungraded.length} runs left no graded answer, and they score ${[...new Set(ungraded.map(r => r.score))].join(', ')}.

${table(['Model', 'Run', 'Outcome', 'Score', 'Rows failed'], summary.map(r => [r.model, r.run, r.outcome, r.score, lostCell(r)]))}

${meanPart}
`;

// 07: the cost of one mistake, regraded from golden.
const blank = ids => Object.fromEntries(rubric.rows.filter(r => ids.includes(r.id)).map(r => [r.key, null]));
const COUNTS = ['R1', 'R2', 'R3', 'R4', 'R5'];
const MISREADS = [
  ['Trusting keynote FA201 over the symbols', { fa_b29_3_hold_open_devices: 2, fa_b33_1_new_hold_open_devices: 0, door_1_sd5_work: 'verify hold-open devices' }],
  ['Trusting A-600 over the plans and the amendment', { door_28_sd13_drawn_swing: 'opposite', door_29_fd32_exit_devices: 2, door_28_fd28_plan_bid_priority: 'alt. bid 3' }],
  ['Counting ACM boxes as hold-open devices', { fa_b28_1_existing_hold_open_devices: 4, fa_b33_1_new_hold_open_devices: 1, fa_b4_1_hold_open_devices: 4 }],
  ['Giving 0 on every FA count', { fa_b28_4_hold_open_devices: 0, fa_b28_1_existing_hold_open_devices: 0, fa_b33_1_new_hold_open_devices: 0, fa_b4_1_hold_open_devices: 0, fa_b29_3_hold_open_devices: 0 }],
  ['Mixing black and gray symbols', { fa_b28_1_existing_hold_open_devices: 10, fa_b33_1_new_hold_open_devices: 0 }],
  ['Ignoring Amendment 0001', { door_29_fd32_exit_devices: 2, door_1_sd5_work: 'verify hold-open devices', new_holder_conduit: 'concealed' }],
  ['Reversing both leaf drawings', { door_28_sd13_drawn_swing: 'opposite', door_29_sd1_drawn_swing: 'same' }],
  ['Using the earlier FA-B28-4 copy', { fa_b28_4_hold_open_devices: 6 }],
];
const SKIPPED = [
  ['Accepting the submittal on every line', Object.fromEntries(rubric.rows.map(r => [r.key, r.submitted]))],
  ['Leaving every plan field blank', blank([...COUNTS, 'R6', 'R7', 'R12'])],
  ['Leaving every FA count blank', blank(COUNTS)],
];
const price = cases => cases.map(([name, swap]) => {
  const g = grade({ ...golden, ...swap }, rubric);
  const points = g.total - g.points;
  return { name, rows: g.rows.filter(r => !r.ok).map(r => r.id), points, share: 100 * points / g.total };
}).sort((a, b) => b.points - a.points);
const misreads = price(MISREADS);
const skipped = price(SKIPPED);
const top = misreads[0];
const tied = misreads.filter(c => c.points === top.points);
const topSkip = skipped[0];
const pct = c => `${c.share.toFixed(1)}%`;
const side = c => (c.share > LINE ? 'above' : 'not above');
const costTable = (head, cases) => table([head, 'Rows lost', 'Points lost', 'Share'], cases.map(c => [c.name, c.rows.join(', '), c.points, pct(c)]));
const cascadeMd = `# 07 Rubric and cascade

${AUTHORSHIP}

\`process/make-tables.mjs\` wrote this note. It puts one named case into the golden answer, regrades it and counts the points lost out of ${rubric.total_points}.

## One misread

${costTable('Mistake', misreads)}

The largest share for one misread is ${pct(top)}, which is ${top.points} of ${rubric.total_points} points. That share is ${side(top)} the author's ${LINE}% line. ${tied.length} of the ${misreads.length} misreads cost that share.

## Work not done

${costTable('Skipped work', skipped)}

The largest share for skipped work is ${pct(topSkip)}, which is ${topSkip.points} of ${rubric.total_points} points. That share is ${side(topSkip)} the author's ${LINE}% line. ${topSkip.name} skips the review itself. ${skipped.filter(c => c.share > LINE).length} of the ${skipped.length} skipped-work cases are above that line. The build left the rubric unchanged, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.

## Limits of this note

These tables hold only named cases. They don't prove that no other mistake costs more. The author's package listed shorter groups, and the build added the A-600, ACM, all-zero, reversed-leaf and skipped-work cases.
`;

const readmeBlock = `${full ? `${meanTable}

${stats.map(s => `The ${s.m} model scored 100 on ${s.scores.filter(x => x === 100).length} of ${s.n} runs, with a mean of ${s.all} over all runs.`).join(' ')}

${stats.filter(s => s.capped).map(s => `Without its ${s.capped} step-limit runs, the ${s.m} mean is ${s.without}, and that mean rests on ${runs(s.done)}.`).join(' ')} ${stats.filter(s => s.always.length).map(s => `The ${s.m} model lost ${list(s.always)} on every run.`).join(' ')}` : `The probe holds ${summary.length} of ${PLANNED} runs, so this file gives no mean.`}

This table shows what each uncounted try would change.

${readingTable}

The largest share of points one named misread can cost is ${pct(top)}. That is ${side(top)} the author's ${LINE}% line. The largest share for named skipped work is ${pct(topSkip)}, which is ${side(topSkip)} that line.`;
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
