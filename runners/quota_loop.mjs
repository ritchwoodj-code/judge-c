#!/usr/bin/env node
// Reruns runners/eval_driver.mjs across daily quota resets. The driver exits 3 when the provider's daily quota
// runs out, after it writes <out_root>/<id>/resume_after.json. The loop then waits until resume_after plus
// 5 min and reruns the driver, which skips every done rollout. Any other exit ends the loop with that code.
//
// Usage: node runners/quota_loop.mjs --plan <plan.json> [--unit <label>] [--max-cycles N]
// --max-cycles caps the driver runs (default 30, one quota day each), and the loop then exits 3.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { QUOTA_EXIT, RESUME_FILE } from './eval_driver.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const MARGIN_MS = 5 * 60e3;
// The wait sleeps in chunks, so a signal ends the loop within this time.
const SLEEP_CHUNK_MS = 3600e3;

export function parseArgs(argv) {
  const a = { plan: null, unit: null, maxCycles: 30 };
  for (let i = 0; i < argv.length; i += 2) {
    const [flag, value] = [argv[i], argv[i + 1]];
    if (!['--plan', '--unit', '--max-cycles'].includes(flag)) throw new Error(`unknown flag ${flag}`);
    if (value === undefined || value.startsWith('--')) throw new Error(`${flag} needs a value`);
    if (flag === '--plan') a.plan = value;
    if (flag === '--unit') a.unit = value;
    if (flag === '--max-cycles') {
      if (!/^[1-9][0-9]{0,2}$/.test(value)) throw new Error(`--max-cycles must be a whole number from 1 to 999, got ${value}`);
      a.maxCycles = Number(value);
    }
  }
  if (!a.plan) throw new Error('--plan is required');
  return a;
}

// resume_after_ms from the plan's resume_after.json, or null when the file is absent or unreadable.
export function readResume(planFile) {
  try {
    const plan = JSON.parse(fs.readFileSync(planFile, 'utf8'));
    const text = fs.readFileSync(path.resolve(plan.out_root, plan.id, RESUME_FILE), 'utf8');
    const ms = JSON.parse(text).resume_after_ms;
    return Number.isFinite(ms) ? ms : null;
  } catch {
    return null;
  }
}

export async function quotaLoop({ maxCycles }, d) {
  for (let cycle = 1; ; cycle += 1) {
    const code = await d.runDriver();
    if (code !== QUOTA_EXIT) return code;
    if (cycle >= maxCycles) {
      d.log(`quota_loop: stopping after ${cycle} driver runs, the --max-cycles cap`);
      return QUOTA_EXIT;
    }
    const at = d.readResume();
    if (at === null) {
      d.log('quota_loop: the driver exited 3 but left no readable resume_after.json, so the loop stops');
      return 1;
    }
    const until = at + MARGIN_MS;
    d.log(`quota_loop: daily quota ran out; the next driver run starts at ${new Date(until).toISOString()}`);
    while (d.now() < until) await d.sleep(Math.min(until - d.now(), SLEEP_CHUNK_MS));
  }
}

function runDriver(args) {
  const argv = [path.join(HERE, 'eval_driver.mjs'), '--plan', args.plan, ...(args.unit ? ['--unit', args.unit] : [])];
  return new Promise(resolve => {
    const child = spawn(process.execPath, argv, { stdio: 'inherit', windowsHide: true });
    child.on('error', () => resolve(1));
    child.on('close', code => resolve(code ?? 1));
  });
}

export async function main(argv) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (e) {
    console.error(`quota_loop: refused: ${e.message}`);
    return 2;
  }
  return quotaLoop(args, {
    runDriver: () => runDriver(args),
    readResume: () => readResume(args.plan),
    now: Date.now,
    sleep: ms => new Promise(r => setTimeout(r, ms)),
    log: console.log,
  });
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv.slice(2)).then(code => process.exit(code), e => { console.error(`quota_loop: ${e.message}`); process.exit(1); });
}
