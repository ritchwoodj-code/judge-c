// Tests for runners/quota_loop.mjs with an injected driver and clock, so no test waits or starts the driver.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { MARGIN_MS, quotaLoop, readResume } from '../quota_loop.mjs';
import { markJson } from '../run_one.mjs';

function fakeClock(t = 1_000_000) {
  const sleeps = [];
  return { sleeps, now: () => t, sleep: async ms => { sleeps.push(ms); t += ms; } };
}

function deps(codes, resumes, clock) {
  const runs = [];
  const lines = [];
  return {
    runs, lines,
    d: {
      ...clock,
      log: l => lines.push(l),
      runDriver: async () => { runs.push(clock.now()); return codes[Math.min(runs.length - 1, codes.length - 1)]; },
      readResume: () => resumes.shift() ?? null,
    },
  };
}

test('an exit 3 waits until resume_after plus 5 min, then reruns, until the driver exits 0', async () => {
  const clock = fakeClock();
  const r1 = clock.now() + 3 * 3600e3;
  const r2 = r1 + MARGIN_MS + 24 * 3600e3;
  const { runs, d } = deps([3, 3, 0], [r1, r2], clock);
  assert.equal(await quotaLoop({ maxCycles: 30 }, d), 0);
  assert.equal(runs.length, 3);
  assert.equal(runs[1], r1 + MARGIN_MS);
  assert.equal(runs[2], r2 + MARGIN_MS);
  assert.equal(MARGIN_MS, 5 * 60e3);
});

test('any exit other than 3 ends the loop with that code and no wait', async () => {
  for (const code of [0, 1, 2]) {
    const clock = fakeClock();
    const { runs, d } = deps([code], [], clock);
    assert.equal(await quotaLoop({ maxCycles: 30 }, d), code);
    assert.equal(runs.length, 1);
    assert.deepEqual(clock.sleeps, []);
  }
});

test('an exit 3 with no readable resume_after ends the loop with 1 and no rerun', async () => {
  const clock = fakeClock();
  const { runs, lines, d } = deps([3], [], clock);
  assert.equal(await quotaLoop({ maxCycles: 30 }, d), 1);
  assert.equal(runs.length, 1);
  assert.match(lines.join('\n'), /resume_after/);
});

test('a resume_after already past reruns at once', async () => {
  const clock = fakeClock();
  const { runs, d } = deps([3, 0], [clock.now() - 3600e3], clock);
  assert.equal(await quotaLoop({ maxCycles: 30 }, d), 0);
  assert.equal(runs.length, 2);
  assert.deepEqual(clock.sleeps, []);
});

test('the loop stops with 3 after --max-cycles driver runs', async () => {
  const clock = fakeClock();
  const { runs, d } = deps([3], Array.from({ length: 10 }, (_, i) => clock.now() + i * 3600e3), clock);
  assert.equal(await quotaLoop({ maxCycles: 4 }, d), 3);
  assert.equal(runs.length, 4);
});

test('a long wait sleeps in chunks of at most 1 h, so a signal never waits a whole day', async () => {
  const clock = fakeClock();
  const { d } = deps([3, 0], [clock.now() + 10 * 3600e3], clock);
  await quotaLoop({ maxCycles: 30 }, d);
  assert.ok(clock.sleeps.length >= 10 && clock.sleeps.every(ms => ms <= 3600e3), clock.sleeps.join(','));
});

test('readResume reads resume_after_ms from <out_root>/<id>/resume_after.json of the plan', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'judge-c-quota-'));
  const planFile = path.join(dir, 'plan.json');
  fs.writeFileSync(planFile, JSON.stringify({ id: 'full-gemini', out_root: path.join(dir, 'runs') }));
  assert.equal(readResume(planFile), null);
  fs.mkdirSync(path.join(dir, 'runs', 'full-gemini'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'runs', 'full-gemini', 'resume_after.json'), markJson({ resume_after: '2026-12-02T08:00:00Z', resume_after_ms: 1796198400000 }));
  assert.equal(readResume(planFile), 1796198400000);
});
