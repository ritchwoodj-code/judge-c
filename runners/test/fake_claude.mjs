// Stand-in for the claude CLI in the runner tests. It never calls a model. It records how the
// runner invoked it, then plays one canned stream-json round trip against the real toy MCP
// server named in the --mcp-config file, so the test also proves the server path resolves.
//
// Knobs: FAKE_RECORD (jsonl file, one line per invocation), FAKE_CHECK (CLEAN or DIRTY),
// FAKE_EXTRA_TOOL (one more name for the init tools list), FAKE_LEAK (text put in the first reply),
// FAKE_SIGNATURE (a thinking-block signature, which the leak scan must skip), FAKE_ACCOUNT (PRESENT,
// ABSENT or NONE; NONE leaves out the account line), FAKE_RESULT (a result subtype such as
// error_during_execution, or none to leave out the result event) and FAKE_EXIT (the exit code, such as 124).
// FAKE_EXIT=124 leaves out the result event, as a solve killed by `timeout` does, unless FAKE_RESULT is set.
// FAKE_CHECK=OMIT leaves the CONTEXT line out of the first reply. FAKE_CRASH prints the init event and exits 1,
// as a CLI that dies before the model answers. FAKE_HANG skips the MCP session, prints the init event and 3
// assistant events with usage (the first 2 share one message id, as the CLI streams one message in parts),
// then sleeps 60 s so the runner's timeout kills it.
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const argv = process.argv.slice(2);
const after = flag => { const i = argv.indexOf(flag); return i >= 0 ? argv[i + 1] : undefined; };
const prompt = argv[argv.indexOf('--') + 1];
const cfgDir = process.env.CLAUDE_CONFIG_DIR;
const mcpArg = after('--mcp-config');
const mcp = JSON.parse(mcpArg.trim().startsWith('{') ? mcpArg : fs.readFileSync(mcpArg, 'utf8'));
let credKeys = null;
try { credKeys = Object.keys(JSON.parse(fs.readFileSync(path.join(cfgDir, '.credentials.json'), 'utf8'))); } catch { credKeys = null; }

// The variables that could send the CLI to another endpoint or model; the runner must clear them.
const REDIRECT_VARS = ['ANTHROPIC_BASE_URL', 'ANTHROPIC_API_URL', 'ANTHROPIC_MODEL', 'ANTHROPIC_SMALL_FAST_MODEL',
  'ANTHROPIC_BEDROCK_BASE_URL', 'ANTHROPIC_VERTEX_BASE_URL', 'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX'];
fs.appendFileSync(process.env.FAKE_RECORD, JSON.stringify({
  argv, cwd: process.cwd(), stdinIsNull: fs.fstatSync(0).isCharacterDevice(), cwdEntries: fs.readdirSync(process.cwd()), mcp, credKeys,
  cfgFiles: fs.readdirSync(cfgDir).sort(),
  env: { CLAUDE_CONFIG_DIR: cfgDir, ENABLE_CLAUDEAI_MCP_SERVERS: process.env.ENABLE_CLAUDEAI_MCP_SERVERS, DISABLE_AUTOUPDATER: process.env.DISABLE_AUTOUPDATER, NDA_BANNED_FILE: process.env.NDA_BANNED_FILE ?? null, RUNNER_ACCOUNT_EMAIL: process.env.RUNNER_ACCOUNT_EMAIL ?? null,
    ...Object.fromEntries(REDIRECT_VARS.map(k => [k, process.env[k] ?? null])) },
}) + '\n');

const check = process.env.FAKE_CHECK || 'CLEAN';
const account = process.env.FAKE_ACCOUNT || 'PRESENT';
const accountLine = account === 'NONE' ? '' : `\nACCOUNT BLOCK ${account}`;
if (after('--output-format') === 'text') {
  process.stdout.write(`CONTEXT ${check}${accountLine}\n`);
  process.exit(0);
}

// Talks to the toy server the way the CLI does: initialize, tools/list, then one tools/call.
function rpcSession(server) {
  const child = spawn(server.command, server.args, { env: { ...process.env, ...(server.env || {}) }, stdio: ['pipe', 'pipe', 'inherit'] });
  let buf = '';
  const waiting = new Map();
  child.stdout.on('data', d => {
    buf += d;
    let i;
    while ((i = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, i).trim();
      buf = buf.slice(i + 1);
      if (!line) continue;
      const msg = JSON.parse(line);
      waiting.get(msg.id)?.(msg);
    }
  });
  let id = 0;
  const call = (method, params) => new Promise(res => { id += 1; waiting.set(id, res); child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n'); });
  return { call, close: () => { child.stdin.end(); child.kill(); } };
}

const emit = o => process.stdout.write(JSON.stringify(o) + '\n');
const [name, server] = Object.entries(mcp.mcpServers)[0];
const initEvent = tools => ({ type: 'system', subtype: 'init', cwd: process.cwd(), session_id: 'fake-session', tools, mcp_servers: [{ name, status: 'connected' }], model: 'fake-haiku', permissionMode: 'bypassPermissions', uuid: 'fake-uuid', original_cwd: process.cwd(), messaging_socket_path: '\\.\pipe\LOCAL\cc-msg-fake' });
const checkText = check === 'OMIT' ? 'no check line here' : `CONTEXT ${check}`;
if (process.env.FAKE_CRASH) {
  emit(initEvent([`mcp__${name}__checksum`]));
  process.exit(1);
}
if (process.env.FAKE_HANG) {
  const usage = (i, o, w, r) => ({ input_tokens: i, output_tokens: o, cache_creation_input_tokens: w, cache_read_input_tokens: r });
  emit(initEvent([`mcp__${name}__checksum`]));
  emit({ type: 'assistant', message: { id: 'msg_fake_1', role: 'assistant', content: [{ type: 'text', text: `${checkText}${accountLine}` }], usage: usage(3, 1, 4, 5) }, session_id: 'fake-session' });
  emit({ type: 'assistant', message: { id: 'msg_fake_1', role: 'assistant', content: [{ type: 'text', text: 'still working' }], usage: usage(3, 9, 4, 5) }, session_id: 'fake-session' });
  emit({ type: 'assistant', message: { id: 'msg_fake_2', role: 'assistant', content: [{ type: 'text', text: 'more work' }], usage: usage(2, 6, 0, 7) }, session_id: 'fake-session' });
  await new Promise(res => setTimeout(res, 60e3));
  process.exit(0);
}
const s = rpcSession(server);
await s.call('initialize', { protocolVersion: 'fake-proto', capabilities: {}, clientInfo: { name: 'fake-claude', version: '0' } });
const listed = await s.call('tools/list', {});
const tools = listed.result.tools.map(t => `mcp__${name}__${t.name}`);
if (process.env.FAKE_EXTRA_TOOL) tools.push(process.env.FAKE_EXTRA_TOOL);
emit(initEvent(tools));
if (process.env.FAKE_SIGNATURE) emit({ type: 'assistant', message: { role: 'assistant', content: [{ type: 'thinking', thinking: '', signature: process.env.FAKE_SIGNATURE }] }, session_id: 'fake-session' });

const text = (prompt.match(/text `([^`]+)`/) || [])[1];
const leak = process.env.FAKE_LEAK ? ` ${process.env.FAKE_LEAK}` : '';
emit({ type: 'assistant', message: { role: 'assistant', content: [{ type: 'text', text: `${checkText}${accountLine}${leak}` }, { type: 'tool_use', id: 'toolu_fake', name: `mcp__${name}__checksum`, input: { text } }] }, session_id: 'fake-session' });
const res = await s.call('tools/call', { name: 'checksum', arguments: { text } });
s.close();
const value = res.result.content[0].text;
emit({ type: 'user', message: { role: 'user', content: [{ type: 'tool_result', tool_use_id: 'toolu_fake', content: [{ type: 'text', text: value }] }] }, session_id: 'fake-session' });
emit({ type: 'assistant', message: { role: 'assistant', content: [{ type: 'text', text: `RESULT: ${value}` }] }, session_id: 'fake-session' });
const subtype = process.env.FAKE_RESULT || (process.env.FAKE_EXIT === '124' ? 'none' : 'success');
if (subtype !== 'none') {
  emit({ type: 'result', subtype, is_error: subtype !== 'success', num_turns: 2, result: `RESULT: ${value}`, session_id: 'fake-session',
    usage: { input_tokens: 10, output_tokens: 5, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } });
}
if (process.env.FAKE_EXIT) process.exit(Number(process.env.FAKE_EXIT));
