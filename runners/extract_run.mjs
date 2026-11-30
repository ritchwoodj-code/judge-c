#!/usr/bin/env node
// Reads one stream-json transcript from claude_mcp_runner.sh and writes the public proof files.
//
//   node extract_run.mjs context <transcript>
//     prints CLEAN, DIRTY or MISSING: the first `CONTEXT <answer>` token in the model's text.
//   node extract_run.mjs account <transcript>
//     prints PRESENT, ABSENT or MISSING: the first `ACCOUNT BLOCK <answer>` token in the model's text.
//   node extract_run.mjs report <transcript> <out_dir> <banned_file> <server_log>
//     writes <out_dir>/init-event.json and <out_dir>/round-trip.txt, and prints audit lines.
//     RUNNER_ACCOUNT_EMAIL, when set, is one more leak pattern. The runner passes it by env only.
//     RUNNER_SERVER_NAME names the one allowed MCP server (default toy). Only mcp__<name>__<tool>
//     tools from the init event pass. A server other than toy gets call counts instead of the toy round trip.
//
// usageFrom(events) returns the token usage, turn count and wall seconds of the last result event. A solve
// killed by timeout has no result event, so usageFrom then sums the assistant usage, keeping the last usage
// of each message id, since the CLI streams one message in several events.
// The report writes two kinds of finding. A VOID line is a harness fault, and the driver retries the rollout:
// a foreign tool in the init event, a server that never connected, a leak, a missing result event, a result
// subtype other than success or error_max_turns, a success result with is_error true, or a rejected
// rate_limit_event. A FAIL line is the model's own failure, graded at score 0 and never retried: a tool_use
// of a name the init event did not list, and a call the CLI rejected as invalid input before it reached
// the server. RUNNER_SOLVE_EXIT=124 (a solve timeout) skips the missing-result and unanswered-call VOIDs,
// since the runner writes the timeout FAIL line itself. A turn-cap ending is a real result.
// The public files never carry the session id, the message uuid, or any path under HOME.
// The leak scan prints only a count of matching lines, never the matched text.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { checksum } from './toy_mcp_server.mjs';

export const REDACTED = 'redacted by the runner';
const GRADED_ENDS = new Set(['success', 'error_max_turns']);
// The CLI's own refusal of a tool call: an unknown tool or input that fails the tool's schema.
// The CLI wraps server errors in tool_use_error too, so a refusal needs InputValidationError right after the tag.
const CLI_REJECTED = /^\s*<tool_use_error>\s*InputValidationError\b/;
const ALLOWED_RATE = new Set(['allowed', 'allowed_warning']);
const TOY_PREFIX = 'mcp__toy__';
export const SERVER_NAME_RE = /^[a-z][a-z0-9_]{0,31}$/;
// Per-run ids and paths. The socket name carries a random hex id, which can hold digit runs.
const PER_RUN_KEYS = ['session_id', 'uuid', 'cwd', 'original_cwd', 'messaging_socket_path'];
// Thinking signatures and embedded images are opaque base64. Letters in them match words by
// chance, so the leak scan removes them first (the first real run matched inside a signature).
export const stripOpaque = line => line
  .replace(/"signature":"[^"]*"/g, '"signature":""')
  .replace(/"data":"[A-Za-z0-9+/=]{100,}"/g, '"data":""');

export function parseTranscript(text) {
  return text.split(/\r?\n/).filter(l => l.trim()).map(l => {
    try { return JSON.parse(l); } catch { return { type: 'unparsed' }; }
  });
}

const blocks = (events, role) => events
  .filter(e => e.type === role && Array.isArray(e.message?.content))
  .flatMap(e => e.message.content);

function firstAnswer(events, re) {
  for (const b of blocks(events, 'assistant')) {
    const m = b.type === 'text' && re.exec(b.text || '');
    if (m) return m[1];
  }
  return 'MISSING';
}

export const contextAnswer = events => firstAnswer(events, /CONTEXT (CLEAN|DIRTY)/);
export const accountAnswer = events => firstAnswer(events, /ACCOUNT BLOCK (PRESENT|ABSENT)/);

// Replaces the per-run ids, and every string that names the home folder, in a copy of the event.
export function redact(value, homes) {
  if (typeof value === 'string') return homes.some(h => h && value.toLowerCase().includes(h)) ? REDACTED : value;
  if (Array.isArray(value)) return value.map(v => redact(v, homes));
  if (value && typeof value === 'object') {
    const out = {};
    for (const [k, v] of Object.entries(value)) out[k] = PER_RUN_KEYS.includes(k) ? REDACTED : redact(v, homes);
    return out;
  }
  return value;
}

function homeForms() {
  const raw = [process.env.HOME, process.env.USERPROFILE, process.env.RUNNER_HOME_WIN].filter(Boolean);
  const forms = new Set();
  for (const h of raw) {
    const f = h.replace(/\\/g, '/').toLowerCase();
    forms.add(f);
    forms.add(f.replace(/\//g, '\\'));
    forms.add(f.replace(/\//g, '\\\\'));
  }
  return [...forms];
}

const resultText = c => (typeof c === 'string' ? c : Array.isArray(c) ? c.filter(x => x.type === 'text').map(x => x.text).join('') : '');

export function report(events, rawText, { bannedFile, serverLog, accountEmail = '', serverName = 'toy', solveExit = null }) {
  const lines = [];
  const files = {};
  const toy = serverName === 'toy';
  const prefix = `mcp__${serverName}__`;
  const init = events.find(e => e.type === 'system' && e.subtype === 'init');
  const listed = Array.isArray(init?.tools) ? init.tools : [];
  if (!init) {
    lines.push('init tools: none', 'VOID: no init event in the transcript');
  } else {
    const tools = listed;
    lines.push(`init tools: ${tools.join(',') || 'none'}`);
    const servers = (init.mcp_servers || []).map(s => `${s.name}=${s.status}`);
    lines.push(`mcp servers: ${servers.join(',') || 'none'}`);
    const foreign = tools.filter(t => !t.startsWith(prefix));
    for (const t of foreign) lines.push(`VOID: non-${serverName} tool ${t}`);
    if (!tools.length) lines.push('VOID: the init event lists no tools');
    if (!servers.includes(`${serverName}=connected`)) lines.push(`VOID: the ${serverName} server is not connected`);
    if (!foreign.length && tools.length) lines.push(toy ? 'tools check: ONLY_TOY' : 'tools check: ONLY_SERVER');
    files['init-event.json'] = JSON.stringify(redact(init, homeForms()), null, 2) + '\n';
  }
  const timedOut = String(solveExit) === '124';
  const uses = blocks(events, 'assistant').filter(b => b.type === 'tool_use');
  const results = new Map(blocks(events, 'user').filter(b => b.type === 'tool_result').map(b => [b.tool_use_id, b]));
  const unlisted = uses.filter(u => !listed.includes(u.name));
  for (const name of new Set(unlisted.map(u => u.name))) lines.push(`FAIL: tool_use of ${name}, which the init event did not list`);
  const refused = uses.filter(u => listed.includes(u.name) && results.get(u.id)?.is_error === true && CLI_REJECTED.test(resultText(results.get(u.id).content)));
  if (refused.length) lines.push(`FAIL: the CLI rejected ${refused.length} tool calls as invalid input before they reached the server`);
  const rejected = new Set([...unlisted, ...refused]);
  const reached = uses.filter(u => !rejected.has(u));

  const last = events.filter(e => e.type === 'result').at(-1);
  if (!last) { if (!timedOut) lines.push('VOID: the transcript has no result event'); }
  else if (!GRADED_ENDS.has(last.subtype)) lines.push(`VOID: the solve ended with result subtype ${last.subtype ?? 'none'}`);
  else if (last.subtype === 'success' && last.is_error === true) lines.push('VOID: the solve ended with result subtype success and is_error true');
  if (events.some(e => e.type === 'rate_limit_event' && e.rate_limit_info && !ALLOWED_RATE.has(e.rate_limit_info.status))) {
    lines.push('VOID: the trace holds a rejected rate_limit_event');
  }

  let banned = null;
  try { banned = new RegExp(fs.readFileSync(bannedFile, 'utf8').trim(), 'i'); } catch { banned = null; }
  if (!banned) lines.push('VOID: leak scan could not read the banned-term file');
  else {
    const email = accountEmail.trim().toLowerCase();
    const leaks = l => banned.test(l) || (email !== '' && l.toLowerCase().includes(email));
    const hits = rawText.split(/\r?\n/).filter(l => leaks(stripOpaque(l))).length;
    lines.push(hits ? `VOID: leak scan matched ${hits} lines` : 'leak scan: CLEAN');
  }

  if (!toy) {
    // The tool calls count holds only the calls that reached the server, so it matches the server's own log.
    const answered = reached.filter(u => results.has(u.id)).length;
    const unanswered = uses.filter(u => !results.has(u.id)).length;
    lines.push(`tool calls: ${reached.length}, tool results: ${answered}`);
    if (rejected.size) lines.push(`rejected tool calls: ${rejected.size}`);
    if (unanswered && !timedOut) lines.push(`VOID: ${unanswered} tool_use blocks have no tool_result`);
    return { lines, files };
  }

  const use = blocks(events, 'assistant').find(b => b.type === 'tool_use' && b.name === `${TOY_PREFIX}checksum`);
  const result = use && blocks(events, 'user').find(b => b.type === 'tool_result' && b.tool_use_id === use.id);
  const finals = blocks(events, 'assistant').filter(b => b.type === 'text');
  const finalText = finals.length ? finals.at(-1).text.trim() : '';
  let logLine = '';
  try {
    logLine = fs.readFileSync(serverLog, 'utf8').split(/\r?\n/).find(l => l.includes('"method":"tools/call"')) || '';
  } catch { logLine = ''; }
  if (!use) lines.push('VOID: round trip failed: no mcp__toy__checksum tool_use');
  else if (!result) lines.push('VOID: round trip failed: no tool_result for the checksum call');
  else {
    const got = resultText(result.content).trim();
    const want = checksum(String(use.input?.text ?? ''));
    files['round-trip.txt'] = [
      `round trip from one claude -p run, model ${init?.model ?? 'unknown'}`,
      `tool_use: ${use.name} ${JSON.stringify(use.input)}`,
      `tool_result: ${got}`,
      `tool_result is_error: ${result.is_error === true}`,
      `tool_use_id match: yes`,
      `expected value: ${want}`,
      `server log: ${logLine || 'none'}`,
      `final text: ${finalText}`,
      '',
    ].join('\n');
    if (got !== want) lines.push('VOID: round trip failed: tool_result does not equal the expected checksum');
    else if (!logLine) lines.push('VOID: round trip failed: the toy server logged no tools/call');
    else lines.push('round trip: OK');
  }
  return { lines, files };
}

const USAGE_KEYS = ['input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens'];
const num = v => (typeof v === 'number' && Number.isFinite(v) ? v : null);

// Reads the last result event. A missing value stays null, so an unread count never looks like 0.
// With no result event it sums the assistant usage: the last usage of each message id counts once, a key
// with no number in any message stays null, and num_turns is the count of distinct message ids.
export function usageFrom(events) {
  const last = events.filter(e => e.type === 'result').at(-1);
  const out = {};
  if (last) {
    const usage = last.usage || {};
    for (const k of USAGE_KEYS) out[k] = num(usage[k]);
    out.num_turns = num(last.num_turns);
    const ms = num(last.duration_ms);
    out.wall_s = ms === null ? null : ms / 1000;
    return out;
  }
  const byId = new Map();
  let anonymous = 0;
  for (const e of events) {
    if (e.type !== 'assistant' || !e.message?.usage) continue;
    anonymous += 1;
    byId.set(e.message.id ?? `no-id-${anonymous}`, e.message.usage);
  }
  const list = [...byId.values()];
  for (const k of USAGE_KEYS) {
    const vals = list.map(u => num(u[k])).filter(v => v !== null);
    out[k] = vals.length ? vals.reduce((a, b) => a + b, 0) : null;
  }
  out.num_turns = list.length ? list.length : null;
  out.wall_s = null;
  return out;
}

function main() {
  const [mode, transcript, outDir, bannedFile, serverLog] = process.argv.slice(2);
  const rawText = fs.existsSync(transcript) ? fs.readFileSync(transcript, 'utf8') : '';
  const events = parseTranscript(rawText);
  if (mode === 'context') {
    console.log(contextAnswer(events));
    return;
  }
  if (mode === 'account') {
    console.log(accountAnswer(events));
    return;
  }
  if (mode !== 'report' || !outDir) {
    console.error('usage: extract_run.mjs context <transcript> | account <transcript> | report <transcript> <out_dir> <banned_file> <server_log>');
    process.exit(64);
  }
  const accountEmail = process.env.RUNNER_ACCOUNT_EMAIL || '';
  const serverName = process.env.RUNNER_SERVER_NAME || 'toy';
  if (!SERVER_NAME_RE.test(serverName)) {
    console.error(`RUNNER_SERVER_NAME must match ${SERVER_NAME_RE}, got: ${serverName}`);
    process.exit(64);
  }
  const solveExit = process.env.RUNNER_SOLVE_EXIT ?? null;
  const { lines, files } = report(events, rawText, { bannedFile, serverLog, accountEmail, serverName, solveExit });
  for (const [name, body] of Object.entries(files)) fs.writeFileSync(path.join(outDir, name), body);
  console.log(lines.join('\n'));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main();
