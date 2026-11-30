// Tests for the extract_run.mjs allowlist and usage reader. Each test feeds report() in-memory events.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { report, usageFrom } from '../extract_run.mjs';

const TOOLS = ['read_file', 'write_file', 'sql_query', 'api_get', 'api_post'].map(t => `mcp__judgec__${t}`);

function quietFile() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'extract-'));
  const file = path.join(dir, 'quiet-regex.txt');
  fs.writeFileSync(file, 'zz-never-matches-zz\n');
  return { dir, file };
}

const init = ({ tools = TOOLS, status = 'connected', name = 'judgec' } = {}) => ({
  type: 'system', subtype: 'init', tools, mcp_servers: [{ name, status }], model: 'stub', session_id: 's',
});
const use = (id, name, input = {}) => ({ type: 'assistant', message: { content: [{ type: 'tool_use', id, name, input }] } });
const result = id => ({ type: 'user', message: { content: [{ type: 'tool_result', tool_use_id: id, content: [{ type: 'text', text: '{}' }] }] } });
const text = t => ({ type: 'assistant', message: { content: [{ type: 'text', text: t }] } });
const end = (subtype = 'success') => ({ type: 'result', subtype, num_turns: 2, usage: { input_tokens: 1, output_tokens: 1, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } });

function run(t0, events, opts = {}) {
  const q = quietFile();
  t0.after(() => fs.rmSync(q.dir, { recursive: true, force: true }));
  const raw = events.map(e => JSON.stringify(e)).join('\n');
  return report(events, raw, { bannedFile: q.file, serverLog: path.join(q.dir, 'none.jsonl'), serverName: 'judgec', ...opts }).lines;
}

const voids = lines => lines.filter(l => l.startsWith('VOID'));

test('a judgec run with only judgec tools passes the tools check', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), use('a', 'mcp__judgec__sql_query', { sql: 'select 1' }), result('a'), text('done'), end()]);
  assert.ok(lines.includes('tools check: ONLY_SERVER'), lines.join('\n'));
  assert.ok(lines.includes('mcp servers: judgec=connected'));
  assert.ok(lines.includes('tool calls: 1, tool results: 1'));
  assert.deepEqual(voids(lines), []);
});

test('an extra Bash tool in the init list VOIDs', t0 => {
  const lines = run(t0, [init({ tools: [...TOOLS, 'Bash'] })]);
  assert.ok(lines.includes('VOID: non-judgec tool Bash'), lines.join('\n'));
  assert.ok(!lines.includes('tools check: ONLY_SERVER'));
});

test('a toy tool under the judgec server VOIDs', t0 => {
  const lines = run(t0, [init({ tools: [...TOOLS, 'mcp__toy__checksum'] })]);
  assert.ok(lines.includes('VOID: non-judgec tool mcp__toy__checksum'), lines.join('\n'));
});

// U46 flipped this test: the model picked the unlisted name, so the run is graded as a failure, never retried.
test('a tool_use named outside the init list is a FAIL line, not a VOID', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), use('a', 'mcp__judgec__drop_table'), result('a'), end()]);
  assert.ok(lines.includes('FAIL: tool_use of mcp__judgec__drop_table, which the init event did not list'), lines.join('\n'));
  assert.deepEqual(voids(lines), []);
});

test('a failed judgec server VOIDs', t0 => {
  const lines = run(t0, [init({ status: 'failed' })]);
  assert.ok(lines.includes('mcp servers: judgec=failed'));
  assert.ok(lines.includes('VOID: the judgec server is not connected'), lines.join('\n'));
});

test('a tool_use with no tool_result VOIDs', t0 => {
  const lines = run(t0, [init(), use('a', 'mcp__judgec__api_get', { path: '/x' })]);
  assert.ok(lines.includes('tool calls: 1, tool results: 0'));
  assert.ok(lines.includes('VOID: 1 tool_use blocks have no tool_result'), lines.join('\n'));
});

test('a run with zero calls reports zero and does not VOID', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), text('nothing to do'), end()]);
  assert.ok(lines.includes('tool calls: 0, tool results: 0'), lines.join('\n'));
  assert.deepEqual(voids(lines), []);
});

test('the toy server keeps its own lines', t0 => {
  const lines = run(t0, [init({ tools: ['mcp__toy__checksum'], name: 'toy' })], { serverName: 'toy' });
  assert.ok(lines.includes('tools check: ONLY_TOY'), lines.join('\n'));
  assert.ok(!lines.some(l => l.startsWith('tool calls:')));
  assert.ok(lines.includes('VOID: round trip failed: no mcp__toy__checksum tool_use'));
});

test('a transcript with no result event VOIDs', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), text('cut off')]);
  assert.ok(lines.includes('VOID: the transcript has no result event'), lines.join('\n'));
});

test('a result subtype other than success or error_max_turns VOIDs', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), end('error_during_execution')]);
  assert.ok(lines.includes('VOID: the solve ended with result subtype error_during_execution'), lines.join('\n'));
});

test('a turn-cap ending is a graded result, not a VOID', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), end('error_max_turns')]);
  assert.deepEqual(voids(lines), []);
});

test('usageFrom reads the 6 fields from the last result event', () => {
  const events = [
    { type: 'result', num_turns: 1, duration_ms: 10, usage: { input_tokens: 9 } },
    { type: 'result', subtype: 'success', num_turns: 19, duration_ms: 425,
      usage: { input_tokens: 0, output_tokens: 0, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } },
  ];
  assert.deepEqual(usageFrom(events), {
    input_tokens: 0, output_tokens: 0, cache_creation_input_tokens: 0, cache_read_input_tokens: 0, num_turns: 19, wall_s: 0.425,
  });
});

test('usageFrom gives null for missing values, never 0', () => {
  assert.deepEqual(usageFrom([{ type: 'result', usage: { output_tokens: 5 } }]), {
    input_tokens: null, output_tokens: 5, cache_creation_input_tokens: null, cache_read_input_tokens: null, num_turns: null, wall_s: null,
  });
  assert.deepEqual(usageFrom([]), {
    input_tokens: null, output_tokens: null, cache_creation_input_tokens: null, cache_read_input_tokens: null, num_turns: null, wall_s: null,
  });
});

// ---------- U46: model faults are FAIL lines, harness faults stay VOID ----------

const rejected = (id, body) => ({ type: 'user', message: { content: [{ type: 'tool_result', tool_use_id: id, is_error: true, content: body }] } });
const fails = lines => lines.filter(l => l.startsWith('FAIL'));

test('a call the CLI rejects as invalid input is a FAIL line and leaves the tool calls count', t0 => {
  const bad = '<tool_use_error>InputValidationError: mcp__judgec__sql_query failed due to the following issue:\nThe required parameter `sql` is missing</tool_use_error>';
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), use('a', 'mcp__judgec__sql_query'), rejected('a', bad),
    use('b', 'mcp__judgec__sql_query', { sql: 'select 1' }), result('b'), end()]);
  assert.equal(fails(lines).length, 1, lines.join('\n'));
  assert.ok(lines.includes('tool calls: 1, tool results: 1'), lines.join('\n'));
  assert.ok(lines.includes('rejected tool calls: 1'), lines.join('\n'));
  assert.deepEqual(voids(lines), []);
});

test('a server-side tool error is a normal call, with no FAIL line', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), use('a', 'mcp__judgec__api_get', { path: '/x' }),
    rejected('a', [{ type: 'text', text: '{"error":"404 not found"}' }]), end()]);
  assert.deepEqual(fails(lines), []);
  assert.ok(lines.includes('tool calls: 1, tool results: 1'), lines.join('\n'));
  assert.ok(!lines.some(l => l.startsWith('rejected tool calls')));
});

test('a server error the CLI wraps in tool_use_error, with no InputValidationError, is a normal call', t0 => {
  const wrapped = '<tool_use_error>Error calling tool sql_query: no such table: submittals_v2</tool_use_error>';
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), use('a', 'mcp__judgec__sql_query', { sql: 'select 1' }), rejected('a', wrapped), end()]);
  assert.deepEqual(fails(lines), [], lines.join('\n'));
  assert.ok(lines.includes('tool calls: 1, tool results: 1'), lines.join('\n'));
  assert.ok(!lines.some(l => l.startsWith('rejected tool calls')));
});

test('a result of subtype success with is_error true VOIDs', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), { ...end(), is_error: true, result: 'Claude AI usage limit reached' }]);
  assert.ok(lines.includes('VOID: the solve ended with result subtype success and is_error true'), lines.join('\n'));
});

test('a rejected rate_limit_event in the trace VOIDs, and an allowed one does not', t0 => {
  const ev = status => ({ type: 'rate_limit_event', rate_limit_info: { status, resetsAt: 100 } });
  const hit = run(t0, [init(), ev('allowed'), text('CONTEXT CLEAN'), ev('rejected'), end()]);
  assert.ok(hit.includes('VOID: the trace holds a rejected rate_limit_event'), hit.join('\n'));
  const ok = run(t0, [init(), ev('allowed_warning'), text('CONTEXT CLEAN'), end()]);
  assert.deepEqual(voids(ok), []);
});

test('an error_max_turns result with is_error true stays graded', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), { ...end('error_max_turns'), is_error: true }]);
  assert.deepEqual(voids(lines), []);
});

test('after a solve timeout (exit 124) a missing result and an unanswered call do not VOID', t0 => {
  const lines = run(t0, [init(), text('CONTEXT CLEAN'), use('a', 'mcp__judgec__api_get', { path: '/x' })], { solveExit: '124' });
  assert.deepEqual(voids(lines), [], lines.join('\n'));
  assert.ok(lines.includes('tool calls: 1, tool results: 0'), lines.join('\n'));
});

test('usageFrom with no result event sums the assistant usage, keeping the last usage per message id', () => {
  const msg = (id, i, o, w, r) => ({ type: 'assistant', message: { id, content: [], usage: { input_tokens: i, output_tokens: o, cache_creation_input_tokens: w, cache_read_input_tokens: r } } });
  // Message m1 streams twice, and only its last usage counts: 3 input, 9 output, 4 cache write and 5 cache read.
  // Message m2 adds 2 input, 6 output, 0 cache write and 7 cache read.
  // Input is 3 plus 2, which gives 5. Output is 9 plus 6, which gives 15.
  // Cache write is 4 plus 0, which gives 4. Cache read is 5 plus 7, which gives 12.
  const events = [{ type: 'system', subtype: 'init' }, msg('m1', 3, 1, 4, 5), msg('m1', 3, 9, 4, 5), msg('m2', 2, 6, 0, 7)];
  assert.deepEqual(usageFrom(events), {
    input_tokens: 5, output_tokens: 15, cache_creation_input_tokens: 4, cache_read_input_tokens: 12, num_turns: 2, wall_s: null,
  });
});
