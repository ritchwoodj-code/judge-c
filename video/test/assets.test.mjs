import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { tableRows } from '../script-lint.mjs';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const VIDEO = path.join(REPO, 'video');
const SCRIPT = path.join(VIDEO, 'script');
const CARDS = path.join(VIDEO, 'cards');
const DIAGRAMS = path.join(VIDEO, 'diagrams');
const TAPES = path.join(VIDEO, 'tapes');

// Every beat-table row of scenes 01-12, with its scene number. The lint's own table parser reads them.
const ROWS = Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, '0')).flatMap(n => {
  const text = fs.readFileSync(path.join(SCRIPT, `scene-${n}.md`), 'utf8');
  return tableRows(text).map(r => ({ ...r, scene: n, show: r.show.replace(/\s*\(point:[^)]*\)\s*$/i, '').trim() }));
});
const quotes = s => [...s.matchAll(/"([^"]+)"/g)].map(m => m[1]);
const idOf = (type, show) => (show.match(new RegExp(`^${type}:\\s*([a-z0-9][\\w-]*)`, 'i')) || [])[1];

// Card id -> its rows in script order, each with the single quote that row puts on the card.
const CARD_ROWS = new Map();
for (const r of ROWS) {
  const id = idOf('card', r.show);
  if (!id) continue;
  if (!CARD_ROWS.has(id)) CARD_ROWS.set(id, []);
  CARD_ROWS.get(id).push(r);
}

// The visible text of an SVG: one entry per <text> element, tags stripped and entities decoded.
const decode = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&');
function texts(svg) {
  return [...svg.matchAll(/<text\b([^>]*)>([\s\S]*?)<\/text>/g)].map(m => ({
    attrs: m[1],
    text: decode(m[2].replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim(),
  }));
}
const read = p => fs.readFileSync(p, 'utf8');
const svgFiles = dir => (fs.existsSync(dir) ? fs.readdirSync(dir).filter(n => n.endsWith('.svg')).map(n => path.join(dir, n)) : []);

// Quote lines on a card: every <text> that isn't the draft tag, joined across its wrapped lines.
function cardLines(svg) {
  const lines = new Map();
  for (const t of texts(svg)) {
    if (/data-role="draft"/.test(t.attrs)) continue;
    const m = t.attrs.match(/data-line="(\d+)"/);
    assert.ok(m, `every card text carries data-line or the draft role, got <text${t.attrs}>${t.text}`);
    lines.set(Number(m[1]), [...(lines.get(Number(m[1])) || []), t.text]);
  }
  return [...lines.keys()].sort((a, b) => a - b).map(k => lines.get(k).join(' '));
}
const hasDraft = svg => texts(svg).some(t => /data-role="draft"/.test(t.attrs) && t.text === 'DRAFT, numbers pending');

// A card is pending while any evals/ file its SOURCE cells cite is missing from the repo.
const pending = rows => rows.some(r => [...r.source.matchAll(/(evals\/[\w./-]+\.(?:json|csv))/g)].some(m => !fs.existsSync(path.join(REPO, m[1]))));

test('the scripts name exactly the 14 cards on the VIDEO-DESIGN build list', () => {
  const design = read(path.join(VIDEO, 'VIDEO-DESIGN.md'));
  const listed = design.match(/^- Cards: (.+)\.$/m)[1].split(/,\s*/);
  assert.equal(listed.length, 14);
  assert.deepEqual([...CARD_ROWS.keys()].sort(), [...listed].sort());
});

test('every card, diagram and tape id in scenes 01-12 has an asset where the lint looks', () => {
  let n = 0;
  for (const r of ROWS) {
    const card = idOf('card', r.show);
    const diagram = idOf('diagram', r.show);
    const tape = (r.show.match(/^term:\s*([\w./-]+\.tape)/i) || [])[1];
    if (card) assert.ok(fs.existsSync(path.join(CARDS, `${card}.svg`)), `scene-${r.scene}:${r.line} card ${card}`);
    if (diagram) assert.ok(fs.existsSync(path.join(DIAGRAMS, `${diagram}.svg`)), `scene-${r.scene}:${r.line} diagram ${diagram}`);
    if (tape) assert.ok(fs.existsSync(path.join(TAPES, tape)), `scene-${r.scene}:${r.line} tape ${tape}`);
    if (card || diagram || tape) n += 1;
  }
  assert.ok(n >= 30, `expected 30 or more asset rows, found ${n}`);
});

test('every card row quotes exactly one string, and the card text equals those quotes in order', () => {
  for (const [id, rows] of CARD_ROWS) {
    const want = rows.map(r => {
      const q = quotes(r.show);
      assert.equal(q.length, 1, `scene-${r.scene}:${r.line} ${r.show}`);
      return q[0];
    });
    assert.deepEqual(cardLines(read(path.join(CARDS, `${id}.svg`))), want, `${id}.svg`);
    // A card revealed over several rows gets one frame per partial reveal: <id>-k.svg holds the first k quotes.
    for (let k = 1; k < want.length; k++) {
      assert.deepEqual(cardLines(read(path.join(CARDS, `${id}-${k}.svg`))), want.slice(0, k), `${id}-${k}.svg`);
    }
    assert.ok(!fs.existsSync(path.join(CARDS, `${id}-${want.length}.svg`)), `${id} has no frame past its last partial reveal`);
  }
});

test('the draft tag sits on every card whose cited source is still missing, and only there', () => {
  const drafts = [];
  for (const [id, rows] of CARD_ROWS) {
    const files = svgFiles(CARDS).filter(f => path.basename(f) === `${id}.svg` || path.basename(f).startsWith(`${id}-`));
    for (const f of files) assert.equal(hasDraft(read(f)), pending(rows), path.basename(f));
    if (pending(rows)) drafts.push(id);
  }
  // evals/predictor/accuracy.json is public since Joseph confirmed it (row C1-PA), so no card is a draft.
  assert.deepEqual(drafts, []);
  const list = read(path.join(CARDS, 'PENDING.md'));
  for (const id of drafts) assert.match(list, new RegExp(`\\b${id}\\.svg\\b`), `PENDING.md lists ${id}.svg`);
  assert.match(list, /node video\/cards\/build-cards\.mjs/);
});

test('the V1 card numbers match evals/predictor/accuracy.json', () => {
  const acc = JSON.parse(read(path.join(REPO, 'evals', 'predictor', 'accuracy.json')));
  const h = acc.headline;
  const r = acc.headline_bias_in_range;
  const line = id => cardLines(read(path.join(CARDS, `${id}.svg`)));
  const right = Math.round(h.agreement * h.n);
  const base = Math.round(h.base_rate * h.n);
  assert.equal(r.range, 'local<50');
  assert.ok(r.board_higher_count > r.board_lower_count, 'in-range-lean says the board sits above more often than below');
  assert.equal(line('predictor-mae')[0], `Missed by ${h.mae} points on average, across ${h.n} checks`);
  assert.equal(line('in-range-count')[0], `When I scored under 50: the board about ${Math.round(r.mean_e)} above me`);
  assert.ok(r.sign_p >= 0.05, 'in-range-count says not statistically significant');
  assert.equal(line('local-line-coverage')[0], `Under 50: the board below me or within ${r.margin_p75} above, on ${Math.round(r.margin_coverage * r.n)} of ${r.n}`);
  assert.equal(line('call-vs-baseline')[0], `Call on board under 50: right ${right} of ${h.n}`);
  assert.equal(line('call-vs-baseline')[1], `Always guess under 50: right ${base} of ${h.n}, so no edge`);
  assert.equal(right, base, 'no edge means the call and the baseline tie');
  assert.equal(line('blind-spot')[0], `Second model family: not predicted, missed by ${acc.blind_spot.mae} on average`);
});

test('the V2 and V3 card numbers match their public sources', () => {
  const summary = JSON.parse(read(path.join(REPO, 'evals', 'full', 'summary.json')));
  const holdout = JSON.parse(read(path.join(REPO, 'evals', 'full', 'holdout-summary.json')));
  const spike = JSON.parse(read(path.join(REPO, 'evals', 'v2', 'spike-summary.json')));
  const line = id => cardLines(read(path.join(CARDS, `${id}.svg`)));
  const t08 = m => summary.templates.T08[`claude-${m}-5-5`];
  const runs = summary.infra.rollouts + Object.values(holdout.models).reduce((n, m) => n + m.n, 0);
  assert.equal(line('graded-runs')[0], `${runs} graded runs, ${Object.keys(summary.models).length} models`);
  assert.equal(line('t08-gap')[0], `T08: Opus ${t08('opus').passes} of ${t08('opus').n}, Sonnet ${t08('sonnet').passes}, Haiku ${t08('haiku').passes}`);
  const csv = read(path.join(REPO, 'evals', 'full', 'undeclared-body-fields.csv')).trim().split(/\r?\n/).slice(1).map(l => l.split(','));
  const failed = csv.filter(c => c[1].startsWith('T08-') && Number(c[3]) < 1);
  const dropped = failed.filter(c => Number(c[6]) > 0);
  assert.equal(line('t08-dropped-field')[0], `${dropped.length} of ${failed.length} failures posted a dropped field`);
  assert.equal(line('v2-spike')[0], `${spike.passes} of ${spike.rollouts} at 1.0`);
  assert.equal(line('kill-gate')[0], `Kill gate: Opus hard at most ${spike.kill_gate.opus_hard_max}. Got ${spike.kill_gate.opus_hard_mean.toFixed(1)}.`);
  assert.equal(spike.kill_gate.pass, false, 'the "Stopped" stamp needs a failed kill gate');
  assert.equal(summary.pass_rule, 'score == 1.0');
  const p = m => summary.models[`claude-${m}-5-5`];
  assert.equal(line('model-passes')[0], `Opus ${p('opus').passes}, Sonnet ${p('sonnet').passes}, Haiku ${p('haiku').passes} of ${p('opus').n}`);
});

test('the predictor-method frames reveal the scene 02 and scene 04 labels in order', () => {
  const s02 = ROWS.filter(r => r.scene === '02' && idOf('diagram', r.show) === 'predictor-method');
  const s04 = ROWS.find(r => r.scene === '04' && idOf('diagram', r.show) === 'predictor-method');
  const all = f => texts(read(path.join(DIAGRAMS, f))).map(t => t.text).join(' | ');
  // Frames 1-4 follow scene 02 rows 1-4; rows 5-6 add nothing new until the arrow, which is the full diagram.
  for (let k = 0; k < 4; k++) {
    const frame = all(`predictor-method-${k + 1}.svg`);
    for (const r of s02.slice(0, k + 1)) for (const q of quotes(r.show)) assert.ok(frame.includes(q), `frame ${k + 1} shows "${q}"`);
    assert.ok(!frame.includes('my score first, board second'), `frame ${k + 1} holds the arrow back`);
  }
  assert.ok(!all('predictor-method-1.svg').includes('My score'), 'frame 1 holds My score back');
  const full = all('predictor-method.svg');
  for (const r of s02) for (const q of quotes(r.show)) assert.ok(full.includes(q), `full diagram shows "${q}"`);
  const margin = all('predictor-method-margin.svg');
  for (const q of quotes(s04.show)) assert.ok(margin.includes(q), `margin frame shows "${q}"`);
  assert.deepEqual(quotes(s04.show), ['my line: 35', '50']);
});

test('the judge-c-env frames hold the container, the 5 tools, the crossed globe and the grader', () => {
  const tools = ['read_file', 'write_file', 'sql_query', 'api_get', 'api_post'];
  const svg = f => read(path.join(DIAGRAMS, f));
  const all = f => texts(svg(f)).map(t => t.text);
  assert.equal((svg('judge-c-env-1.svg').match(/data-role="tool-arrow"/g) || []).length, 5, 'frame 1 draws five tool arrows');
  for (const t of tools) assert.ok(!all('judge-c-env-1.svg').includes(t), `frame 1 holds ${t} back`);
  for (const t of tools) assert.ok(all('judge-c-env-2.svg').includes(t), `frame 2 names ${t}`);
  assert.ok(!/data-role="globe-cross"/.test(svg('judge-c-env-5.svg')), 'the globe waits for scene 06 row 4');
  assert.ok(/data-role="globe-cross"/.test(svg('judge-c-env-6.svg')));
  const full = all('judge-c-env.svg');
  assert.ok(full.includes('pass = exactly 1.0'));
  assert.ok(!all('judge-c-env-6.svg').includes('pass = exactly 1.0'), 'the grader waits for scene 06 row 5');
  for (const t of tools) assert.ok(full.includes(t));
});

test('every SVG asset is 1920x1080, brand-clean and leak-free', () => {
  const files = [...svgFiles(CARDS), ...svgFiles(DIAGRAMS)];
  assert.ok(files.length >= 30, `found ${files.length} SVG files`);
  for (const f of files) {
    const s = read(f);
    const name = path.relative(VIDEO, f);
    assert.match(s, /<svg[^>]*\bwidth="1920"[^>]*\bheight="1080"[^>]*viewBox="0 0 1920 1080"/, name);
    assert.match(s, /fill="#fdf8ee"/, `${name} cream background`);
    assert.doesNotMatch(s, /gradient|feDropShadow|feGaussianBlur|feOffset|box-shadow/i, `${name} no gradients or shadows`);
    // Corner radius lives on <rect>; an <ellipse> rx is a shape axis, not a corner.
    for (const m of s.matchAll(/<rect\b[^>]*\br[xy]="([\d.]+)"/g)) assert.ok(Number(m[1]) <= 8, `${name} radius ${m[1]}`);
    for (const m of s.matchAll(/font-family="([^"]+)"/g)) {
      assert.match(m[1], /^'(Bricolage Grotesque|DM Sans)', sans-serif$/, `${name} font ${m[1]}`);
    }
    assert.doesNotMatch(s, /—/, `${name} em dash`);
    // The only domain an asset may show is the public repo's host.
    for (const m of s.matchAll(/\b[\w-]+\.(?:com|org|io|ai|net|dev|app)\b/gi)) {
      if (!/^(?:github\.com|w3\.org)$/i.test(m[0])) assert.fail(`${name} shows domain ${m[0]}`);
    }
  }
});

test('end cards carry the quoted titles, the DOI, the links and the licenses', () => {
  const all = f => texts(read(path.join(CARDS, f))).map(t => t.text).join(' | ');
  const ends = ROWS.filter(r => /^end\b/i.test(r.show));
  assert.equal(ends.length, 5);
  const v1 = all('end-v1-next.svg');
  for (const q of quotes(ends[0].show)) assert.ok(v1.includes(q), `V1 end card shows "${q}"`);
  assert.deepEqual(quotes(ends[0].show), ['What 750 graded runs taught me', 'Run Judge-C yourself']);
  const cff = read(path.join(REPO, 'CITATION.cff'));
  const doi = cff.match(/^doi:\s*(\S+)/m)[1];
  assert.ok(ends[1].show.includes(doi), 'scene 12 names the CITATION.cff DOI');
  assert.ok(all('end-v3-doi.svg').includes(doi));
  const repo = cff.match(/^repository-code:\s*"https:\/\/([^"]+)"/m)[1];
  const links = all('end-v3-links.svg');
  for (const u of [repo, `${repo}/blob/main/REPORT.md`, `${repo}/tree/main/case-files`]) assert.ok(links.includes(u), `links card shows ${u}`);
  assert.ok(fs.existsSync(path.join(REPO, 'REPORT.md')) && fs.existsSync(path.join(REPO, 'case-files')));
  assert.match(cff, /- Apache-2\.0/);
  assert.match(cff, /- CC-BY-4\.0/);
  const lic = all('end-v3-license.svg');
  assert.ok(lic.includes('Apache 2.0') && lic.includes('CC BY 4.0'));
  const back = all('end-v3-back-to-v1.svg');
  for (const q of quotes(ends[4].show)) assert.ok(back.includes(q), `back card shows "${q}"`);
});

// The typed lines of a tape: Type commands after the last Show, with whether an Enter follows each.
function typed(tape) {
  const lines = tape.split(/\r?\n/).map(l => l.trim());
  const show = lines.lastIndexOf('Show');
  const out = [];
  lines.slice(show + 1).forEach((l, i, rest) => {
    const m = l.match(/^Type\s+"(.*)"$/);
    if (!m) return;
    const next = rest.slice(i + 1).find(x => x && !/^Sleep\b/.test(x)) || '';
    out.push({ text: m[1], enter: /^Enter\b/.test(next) });
  });
  return { out, hidden: lines.slice(0, show).join('\n') };
}

test('tapes type exactly the scene 10 commands, and no visible command can run for real', () => {
  const ticks = s => [...s.matchAll(/`([^`]+)`/g)].map(m => m[1]);
  const want = {
    'install.tape': ticks(ROWS.find(r => r.show.startsWith('term:install.tape')).show),
    'build.tape': ticks(ROWS.find(r => r.show.startsWith('term:build.tape')).show),
    'run.tape': ticks(ROWS.find(r => r.show.startsWith('term:run.tape, typed only')).show),
  };
  assert.equal(want['build.tape'].length, 3);
  for (const [name, cmds] of Object.entries(want)) {
    const tape = read(path.join(TAPES, name));
    const { out, hidden } = typed(tape);
    assert.deepEqual(out.map(t => t.text), cmds, name);
    // Each visible command's program is shadowed by a no-op shell function while the tape is hidden.
    for (const prog of new Set(cmds.map(c => c.split(' ')[0]))) {
      assert.match(hidden, new RegExp(`${prog.replace(/[-.]/g, '\\$&')}\\(\\) \\{ :; \\}`), `${name} shadows ${prog}`);
    }
    assert.match(tape, /"background": "#fdf8ee"/, `${name} cream background`);
    assert.match(tape, /"cursor": "#D4900A"/, `${name} amber cursor`);
    assert.doesNotMatch(tape, /—|\.com\b/i, name);
  }
  const run = typed(read(path.join(TAPES, 'run.tape'))).out;
  assert.equal(run.at(-1).enter, false, 'run.tape never presses Enter on the vf-run line');
  assert.equal(typed(read(path.join(TAPES, 'install.tape'))).out.at(-1).enter, false);
});

test('the script lint reports 0 hits and 0 asset-missing warnings', () => {
  const r = spawnSync(process.execPath, [path.join(VIDEO, 'script-lint.mjs'), 'video/script'], { encoding: 'utf8', windowsHide: true, cwd: REPO });
  assert.doesNotMatch(r.stdout, /asset-missing/, r.stdout);
  assert.match(r.stdout, / 0 hits, /, r.stdout);
  assert.equal(r.status, 0, r.stdout);
});

test('build-cards.mjs regenerates the committed cards byte for byte', () => {
  const before = new Map(svgFiles(CARDS).map(f => [f, read(f)]));
  const r = spawnSync(process.execPath, [path.join(CARDS, 'build-cards.mjs')], { encoding: 'utf8', windowsHide: true, cwd: REPO });
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const after = svgFiles(CARDS);
  assert.deepEqual(after.sort(), [...before.keys()].sort());
  for (const f of after) assert.equal(read(f), before.get(f), path.basename(f));
});
