#!/usr/bin/env node
// Regenerates a costs CSV from every usage.json under a trace root, with the plan section 8 columns.
//
// Usage: node runners/costs.mjs --root <trace root> --pricing <pricing.json> --out <costs.csv> [--unit <label>] [--joseph-min <n>]
//
// The trace root holds <model>/<task>/<rollout>/usage.json, plus <rollout>/attempts/<n>/usage.json for every earlier
// attempt that the driver or run_one archived before a retry. Each row sums the tokens, prices and wall time of
// every attempt, so billed spend from a VOID or rate-limited try stays in the file. The rollouts column counts
// distinct rollout folders. A rollout is done when its folder holds done.json, and a done rollout with a null
// token count is an error, never a 0. A null count on any other attempt counts as 0, and the CLI prints the
// number of those attempts to stderr as unpriced. The pricing file maps each model folder name to
// {input_per_mtok, output_per_mtok, cache_write_per_mtok, cache_read_per_mtok, billing}, where billing is
// subscription, metered or stub. The writer always rebuilds the whole file through a .tmp file and a rename.
// Each rollout's rows take their unit from that rollout's done.json, then its entry in <root>/status.json, and
// only then from --unit, so a rerun under a new unit label keeps the unit that ran each earlier rollout.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const COLUMNS = ['unit', 'template', 'model', 'rollouts', 'input_tok', 'output_tok', 'cache_tok', 'list_price_usd_equiv', 'actual_usd', 'wall_min', 'joseph_min'];
const BILLING = new Set(['subscription', 'metered', 'stub']);
const PRICE_KEYS = ['input_per_mtok', 'output_per_mtok', 'cache_write_per_mtok', 'cache_read_per_mtok'];
export const TOKEN_KEYS = ['input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens'];
const isCount = v => typeof v === 'number' && Number.isFinite(v);
export const hasNullUsage = u => TOKEN_KEYS.some(k => !isCount(u?.[k]));

const n = v => (typeof v === 'number' && Number.isFinite(v) ? v : 0);
const round = (v, places) => Math.round(v * 10 ** places) / 10 ** places;

export function checkPrice(model, price) {
  if (!price) throw new Error(`pricing has no entry for ${model}`);
  for (const k of PRICE_KEYS) {
    if (typeof price[k] !== 'number' || !(price[k] >= 0)) throw new Error(`pricing for ${model} needs a number ${k} of 0 or more`);
  }
  if (!BILLING.has(price.billing)) throw new Error(`pricing for ${model} has billing ${price.billing}; use subscription, metered or stub`);
}

// The list price of one usage record, each token type at its own price, before rounding.
function listPrice(u, p) {
  return (n(u.input_tokens) * p.input_per_mtok + n(u.output_tokens) * p.output_per_mtok
    + n(u.cache_creation_input_tokens) * p.cache_write_per_mtok + n(u.cache_read_input_tokens) * p.cache_read_per_mtok) / 1e6;
}

export const templateOf = task => String(task).split('-')[0];

// entries: [{model, task, rollout, usage, unit}], one per attempt. An entry with no unit takes the unit option.
// One row per (unit, template, model), sorted by template, then model, then unit. rollouts counts the distinct
// (task, rollout) pairs in the row.
export function buildRows(entries, pricing, { unit, joseph_min = 0 } = {}) {
  const groups = new Map();
  for (const e of entries) {
    const price = pricing[e.model];
    checkPrice(e.model, price);
    const template = templateOf(e.task);
    const rowUnit = e.unit ?? unit;
    const id = `${template}|${e.model}|${rowUnit}`;
    if (!groups.has(id)) groups.set(id, { unit: rowUnit, template, model: e.model, price, list: [], folders: new Set() });
    groups.get(id).list.push(e.usage);
    groups.get(id).folders.add(`${e.task}/${e.rollout}`);
  }
  const cmp = (x, y) => (x < y ? -1 : x > y ? 1 : 0);
  return [...groups.values()]
    .sort((a, b) => cmp(a.template, b.template) || cmp(a.model, b.model) || cmp(String(a.unit), String(b.unit)))
    .map(({ unit, template, model, price, list, folders }) => {
      const sum = k => list.reduce((s, u) => s + n(u[k]), 0);
      const listUsd = list.reduce((s, u) => s + listPrice(u, price), 0);
      const actual = price.billing === 'metered' ? list.reduce((s, u) => s + (typeof u.cost === 'number' ? u.cost : listPrice(u, price)), 0) : 0;
      return {
        unit, template, model,
        rollouts: folders.size,
        input_tok: sum('input_tokens'),
        output_tok: sum('output_tokens'),
        cache_tok: sum('cache_creation_input_tokens') + sum('cache_read_input_tokens'),
        list_price_usd_equiv: round(listUsd, 6),
        actual_usd: round(actual, 6),
        wall_min: round(sum('wall_s') / 60, 2),
        joseph_min,
      };
    });
}

export function toCsv(rows) {
  const cell = (k, v) => {
    if (k === 'list_price_usd_equiv' || k === 'actual_usd') return v.toFixed(6);
    if (k === 'wall_min') return v.toFixed(2);
    return String(v);
  };
  return [COLUMNS.join(','), ...rows.map(r => COLUMNS.map(k => cell(k, r[k])).join(','))].join('\n') + '\n';
}

// A usage.json may carry the marker as a _marker key or as a leading # line; both go before parsing.
export function readUsage(file) {
  const text = fs.readFileSync(file, 'utf8').split(/\r?\n/).filter(l => l.trim() && !l.startsWith('#')).join('\n');
  const usage = JSON.parse(text);
  delete usage._marker;
  return usage;
}

const subdirs = d => (fs.existsSync(d) ? fs.readdirSync(d, { withFileTypes: true }).filter(e => e.isDirectory()).map(e => e.name).sort() : []);

const readJsonSafe = file => {
  try { return JSON.parse(fs.readFileSync(file, 'utf8')); } catch { return null; }
};
const unitOf = v => (typeof v?.unit === 'string' && v.unit ? v.unit : null);

// One entry per attempt: each archived attempts/<n>/usage.json, then the rollout's own usage.json. done is true
// only for the rollout's own usage.json when done.json sits beside it. unit is the rollout's own unit from
// done.json or status.json, or null when neither names one.
export function collect(root) {
  const entries = [];
  const status = readJsonSafe(path.join(root, 'status.json')) ?? {};
  for (const model of subdirs(root)) {
    for (const task of subdirs(path.join(root, model))) {
      for (const rollout of subdirs(path.join(root, model, task))) {
        const dir = path.join(root, model, task, rollout);
        const doneFile = path.join(dir, 'done.json');
        const unit = unitOf(fs.existsSync(doneFile) ? readJsonSafe(doneFile) : null) ?? unitOf(status[`${model}/${task}/${rollout}`]);
        for (const n of subdirs(path.join(dir, 'attempts')).filter(x => /^[1-9][0-9]*$/.test(x)).sort((a, b) => a - b)) {
          const file = path.join(dir, 'attempts', n, 'usage.json');
          if (fs.existsSync(file)) entries.push({ model, task, rollout, attempt: Number(n), done: false, unit, usage: readUsage(file) });
        }
        const file = path.join(dir, 'usage.json');
        if (fs.existsSync(file)) entries.push({ model, task, rollout, attempt: null, done: fs.existsSync(doneFile), unit, usage: readUsage(file) });
      }
    }
  }
  return entries;
}

export function writeCosts(root, pricingFile, outCsv, opts = {}) {
  return writeCostsWith(root, JSON.parse(fs.readFileSync(pricingFile, 'utf8')), outCsv, opts);
}

// The same as writeCosts, with the pricing map already parsed. Returns {rows, unpriced}, where unpriced counts the
// attempts that are not done and carry a null token count, which the sums take as 0.
export function writeCostsWith(root, pricing, outCsv, opts = {}) {
  const entries = collect(root);
  const bad = entries.filter(e => e.done && hasNullUsage(e.usage));
  if (bad.length) throw new Error(`${bad.map(e => `${e.model}/${e.task}/${e.rollout}`).join(', ')} is done but has null usage, and costs never prices that as 0`);
  const unpriced = entries.filter(e => !e.done && hasNullUsage(e.usage)).length;
  const rows = buildRows(entries, pricing, opts);
  fs.mkdirSync(path.dirname(path.resolve(outCsv)), { recursive: true });
  const tmp = `${outCsv}.tmp`;
  fs.writeFileSync(tmp, toCsv(rows));
  fs.renameSync(tmp, outCsv);
  return { rows, unpriced };
}

function cli(argv) {
  const a = { root: null, pricing: null, out: null, unit: 'judge-c-eval', joseph_min: 0 };
  const flags = { '--root': 'root', '--pricing': 'pricing', '--out': 'out', '--unit': 'unit', '--joseph-min': 'joseph_min' };
  for (let i = 0; i < argv.length; i += 2) {
    if (!(argv[i] in flags) || argv[i + 1] === undefined) throw new Error(`unknown flag or missing value: ${argv[i]}`);
    a[flags[argv[i]]] = argv[i + 1];
  }
  for (const k of ['root', 'pricing', 'out']) if (!a[k]) throw new Error(`--${k} is required`);
  const { rows, unpriced } = writeCosts(a.root, a.pricing, a.out, { unit: a.unit, joseph_min: Number(a.joseph_min) });
  console.log(`costs: wrote ${rows.length} rows to ${a.out}`);
  if (unpriced) console.error(`unpriced attempts: ${unpriced}`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { cli(process.argv.slice(2)); } catch (err) { console.error(`costs: ${err.message}`); process.exit(2); }
}
