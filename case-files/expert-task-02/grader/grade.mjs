// Grades one answer.json against rubric.json beside this file. Usage: node grade.mjs answer.json
// Numbers are exact. Each open question entry can satisfy one row, by best assignment.
// all_of patterns run on the five joined fields; question_all_of patterns run on the question field alone.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export function grade(answer, rubric) {
  const entries = answer.open_questions || [];
  const E = entries.map(q => ['location', 'topic', 'sheet_a', 'sheet_b', 'question'].map(k => q[k] || '').join(' | '));
  const Q = rubric.rows.filter(r => r.kind === 'open_question');
  const fits = (r, i) => r.all_of.every(g => new RegExp(g, 'i').test(E[i]))
    && (r.question_all_of || []).every(g => new RegExp(g, 'i').test(entries[i].question || ''));
  const hit = Q.map(r => E.map((_, i) => (fits(r, i) ? i : -1)).filter(i => i >= 0));
  const own = {};
  const aug = (q, seen) => {
    for (const i of hit[q]) {
      if (seen.has(i)) continue;
      seen.add(i);
      if (own[i] === undefined || aug(own[i], seen)) { own[i] = q; return true; }
    }
    return false;
  };
  Q.map((_, i) => i).sort((a, b) => Q[b].weight - Q[a].weight).forEach(i => aug(i, new Set()));
  const ok = new Set(Object.values(own));
  const rows = rubric.rows.map(r => ({
    id: r.id,
    weight: r.weight,
    ok: r.kind === 'numeric_exact' ? Number(answer[r.field]) === r.expected : ok.has(Q.indexOf(r)),
  }));
  const points = rows.reduce((t, r) => t + (r.ok ? r.weight : 0), 0);
  return { rows, points, total: rubric.total_points, percent: 100 * points / rubric.total_points };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const rubric = JSON.parse(fs.readFileSync(new URL('./rubric.json', import.meta.url), 'utf8'));
  const g = grade(JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), rubric);
  for (const r of g.rows) console.log(`${r.ok ? 'PASS' : 'fail'} ${r.id} w${r.weight}`);
  console.log(`${g.points}/${g.total} = ${g.percent.toFixed(1)}%`);
}
