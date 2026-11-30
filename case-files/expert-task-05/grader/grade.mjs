// Grades one answer.json against rubric.json beside this file. Usage: node grade.mjs answer.json
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const text = v => String(v ?? '').trim().toLowerCase().replaceAll('_', ' ').replace(/\s+/g, ' ');
const number = v => {
  if (typeof v === 'number') return v;
  return typeof v === 'string' && /^\s*-?\d+(\.\d+)?\s*$/.test(v) ? Number(v) : NaN;
};

export function grade(answer, rubric) {
  const rows = rubric.rows.map(r => ({
    id: r.id,
    weight: r.weight,
    key: r.key,
    ok: r.type === 'number'
      ? Math.abs(number(answer[r.key]) - r.expected) <= r.tolerance + 1e-9
      : text(answer[r.key]) === text(r.expected),
  }));
  const points = rows.reduce((t, r) => t + (r.ok ? r.weight : 0), 0);
  return { rows, points, total: rubric.total_points, percent: 100 * points / rubric.total_points };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const rubric = JSON.parse(fs.readFileSync(new URL('./rubric.json', import.meta.url), 'utf8'));
  const g = grade(JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), rubric);
  for (const r of g.rows) console.log((r.ok ? 'PASS ' : 'fail ') + r.id + ' w' + r.weight + ' ' + r.key);
  console.log(g.points + '/' + g.total + ' = ' + g.percent.toFixed(1) + '%');
}
