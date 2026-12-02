// Tests for runners/claude_mcp_runner.sh. Every test runs the runner against fake_claude.mjs with
// a throwaway HOME and a fake credentials file, so no test touches real credentials or a model.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const RUNNER = path.join(HERE, '..', 'claude_mcp_runner.sh');
const FAKE = path.join(HERE, 'fake_claude.sh');
import { bashBin } from '../run_one.mjs';
const BASH = bashBin();
const fwd = p => p.replace(/\\/g, '/');
const TASK = 'Call the checksum tool with text `judge-c round trip`, then reply with one line `RESULT: <value>`.';
const WANT = crypto.createHash('sha256').update('judge-c-toy:judge-c round trip').digest('hex').slice(0, 16);

function setup({ expiresInMs = 2 * 3600e3 } = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'runner-'));
  const home = path.join(root, 'home');
  fs.mkdirSync(path.join(home, '.claude'), { recursive: true });
  fs.writeFileSync(path.join(home, '.claude', '.credentials.json'), JSON.stringify({
    claudeAiOauth: { accessToken: 'fake-access', refreshToken: 'fake-refresh', expiresAt: Date.now() + expiresInMs },
    mcpOAuth: { other: { accessToken: 'fake-mcp' } },
  }));
  const prompt = path.join(root, 'prompt.txt');
  fs.writeFileSync(prompt, TASK + '\n');
  const quiet = path.join(root, 'quiet-regex.txt');
  fs.writeFileSync(quiet, 'zz-never-matches-zz\n');
  return { root, home, prompt, out: path.join(root, 'out'), record: path.join(root, 'record.jsonl'), raw: path.join(root, 'raw'), banned: quiet };
}

function run(t, env = {}, args = null) {
  const r = spawnSync(BASH, [fwd(RUNNER), ...(args || ['haiku', fwd(t.prompt), fwd(t.out)])], {
    encoding: 'utf8', timeout: 60e3,
    env: { ...process.env, HOME: fwd(t.home), CLAUDE_BIN: fwd(FAKE), FAKE_RECORD: fwd(t.record), BANNED_FILE: fwd(t.banned), RAW_DIR: fwd(t.raw), ...env },
  });
  const calls = fs.existsSync(t.record) ? fs.readFileSync(t.record, 'utf8').trim().split('\n').filter(Boolean).map(l => JSON.parse(l)) : [];
  const read = f => (fs.existsSync(path.join(t.out, f)) ? fs.readFileSync(path.join(t.out, f), 'utf8') : '');
  return { status: r.status, stderr: r.stderr, calls, audit: read('audit.txt'), read };
}

test('inline mode makes one isolated call and writes the three proof files', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', MAX_TURNS: '3', CLAUDE_CONFIG_DIR: 'inherited-config', NDA_BANNED_FILE: 'inherited-banned' });
  assert.equal(r.status, 0, r.stderr + r.audit);
  assert.equal(r.calls.length, 1);
  const [c] = r.calls;
  const a = c.argv;
  assert.ok(a.includes('--strict-mcp-config'));
  assert.equal(a[a.indexOf('--tools') + 1], '');
  assert.equal(a[a.indexOf('--model') + 1], 'haiku');
  assert.equal(a[a.indexOf('--max-turns') + 1], '3');
  assert.equal(a[a.indexOf('--setting-sources') + 1], 'local');
  assert.equal(a[a.indexOf('--disallowedTools') + 1], 'ListMcpResourcesTool,ReadMcpResourceTool');
  assert.equal(a[a.indexOf('--output-format') + 1], 'stream-json');
  assert.ok(a.includes('--no-session-persistence'));
  assert.ok(!a.includes('--append-system-prompt'));
  assert.equal(a.indexOf('--'), a.length - 2, 'the prompt follows --');
  assert.match(a.at(-1), /CONTEXT CLEAN or CONTEXT DIRTY/);
  assert.ok(a.at(-1).endsWith(TASK));
  assert.deepEqual(Object.keys(c.mcp.mcpServers), ['toy']);
  assert.deepEqual(c.cfgFiles, ['.credentials.json', 'mcp.json']);
  assert.deepEqual(c.credKeys, ['claudeAiOauth']);
  assert.deepEqual(c.cwdEntries, []);
  assert.equal(c.env.ENABLE_CLAUDEAI_MCP_SERVERS, 'false');
  assert.equal(c.env.DISABLE_AUTOUPDATER, '1');
  assert.equal(c.env.NDA_BANNED_FILE, null);
  assert.ok(fwd(c.env.CLAUDE_CONFIG_DIR).includes('.claude-judge-c-runner/run-'), c.env.CLAUDE_CONFIG_DIR);

  const lines = r.audit.trim().split('\n');
  assert.equal(lines[0], 'context check: CLEAN');
  assert.ok(lines.includes('check mode: inline'));
  assert.ok(lines.includes('model: haiku'));
  assert.ok(lines.includes('exit: 0, end: success, turns: 2'));
  assert.ok(lines.includes('init tools: mcp__toy__checksum'));
  assert.ok(lines.includes('mcp servers: toy=connected'));
  assert.ok(lines.includes('tools check: ONLY_TOY'));
  assert.ok(lines.includes('leak scan: CLEAN'));
  assert.ok(lines.includes('round trip: OK'));
  assert.equal(lines.at(-1), 'done');
  assert.ok(!lines.some(l => l.startsWith('VOID')));

  const init = JSON.parse(r.read('init-event.json'));
  assert.equal(init.type, 'system');
  assert.equal(init.subtype, 'init');
  assert.deepEqual(init.tools, ['mcp__toy__checksum']);
  assert.equal(init.session_id, 'redacted by the runner');
  assert.equal(init.uuid, 'redacted by the runner');
  assert.equal(init.cwd, 'redacted by the runner');
  assert.equal(init.original_cwd, 'redacted by the runner');
  assert.equal(init.messaging_socket_path, 'redacted by the runner');

  const rt = r.read('round-trip.txt');
  assert.match(rt, /tool_use: mcp__toy__checksum \{"text":"judge-c round trip"\}/);
  assert.ok(rt.includes(`tool_result: ${WANT}`));
  assert.ok(rt.includes(`expected value: ${WANT}`));
  assert.ok(rt.includes(`final text: RESULT: ${WANT}`));
  assert.ok(rt.includes('"tool":"checksum"'));
  assert.ok(fs.existsSync(path.join(t.raw, 'transcript.jsonl')), 'raw transcript kept outside the out dir');
  assert.ok(!fs.existsSync(path.join(t.out, 'transcript.jsonl')));

  const left = fs.readdirSync(path.join(t.home, '.claude-judge-c-runner'));
  assert.deepEqual(left.filter(n => /^(run|tmp|stage)-/.test(n) || n === 'active.lock'), [], 'the EXIT trap removes config, temp, stage and mutex');
});

test('separate mode runs the check call first, then the solve', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, {});
  assert.equal(r.status, 0, r.stderr + r.audit);
  assert.equal(r.calls.length, 2);
  const chk = r.calls[0].argv;
  assert.equal(chk[chk.indexOf('--output-format') + 1], 'text');
  assert.equal(chk[chk.indexOf('--tools') + 1], '');
  assert.equal(chk[chk.indexOf('--model') + 1], 'haiku');
  assert.deepEqual(r.calls[0].mcp, { mcpServers: {} });
  assert.ok(chk.includes('--strict-mcp-config'));
  assert.equal(r.calls[1].argv[r.calls[1].argv.indexOf('--max-turns') + 1], '60');
  assert.ok(r.calls[1].argv.at(-1).startsWith(TASK), 'separate mode sends the prompt unchanged');
  assert.equal(r.audit.split('\n')[0], 'context check: CLEAN');
  assert.ok(r.audit.includes('check mode: separate'));
});

test('a DIRTY check in separate mode stops before the solve with exit 3', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { FAKE_CHECK: 'DIRTY' });
  assert.equal(r.status, 3);
  assert.equal(r.calls.length, 1);
  assert.equal(r.audit.split('\n')[0], 'context check: DIRTY');
});

test('a DIRTY answer in inline mode voids the run with exit 3', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_CHECK: 'DIRTY' });
  assert.equal(r.status, 3);
  assert.equal(r.calls.length, 1);
  assert.equal(r.audit.split('\n')[0], 'context check: DIRTY');
  assert.ok(r.audit.includes('VOID: context check DIRTY'));
});

test('a non-toy tool in the init event writes a VOID tools line and exit 2', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_EXTRA_TOOL: 'Bash' });
  assert.equal(r.status, 2);
  assert.ok(r.audit.includes('VOID: non-toy tool Bash'));
  assert.ok(!r.audit.includes('tools check: ONLY_TOY'));
});

test('a leak voids the run without copying the matched text into any out file', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  fs.writeFileSync(t.banned, 'zebrafoxtrot\n');
  const r = run(t, { CHECK_MODE: 'inline', FAKE_LEAK: 'zebrafoxtrot' });
  assert.equal(r.status, 2);
  assert.ok(r.audit.includes('VOID: leak scan matched 1 lines'));
  for (const f of fs.readdirSync(t.out)) assert.ok(!fs.readFileSync(path.join(t.out, f), 'utf8').includes('zebrafoxtrot'), f);
});

test('the leak scan skips thinking signatures, which are opaque base64', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  fs.writeFileSync(t.banned, 'zebrafoxtrot\n');
  const r = run(t, { CHECK_MODE: 'inline', FAKE_SIGNATURE: 'CAQSiRIKEAgTGAI4AUIIdGhpbmtpbmcSDAW0s9zebrafoxtrotR+BNgXRctxRhoMgK02k61VehP488MgIjDu' });
  assert.equal(r.status, 0, r.audit);
  assert.ok(r.audit.includes('leak scan: CLEAN'));
});

test('the solve gets stdin from /dev/null, so the CLI does not wait for piped input', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline' });
  assert.equal(r.calls[0].stdinIsNull, true);
});

test('a missing banned-term file fails closed', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', BANNED_FILE: fwd(path.join(t.root, 'absent.txt')) });
  assert.equal(r.status, 2);
  assert.ok(r.audit.includes('VOID: leak scan could not read the banned-term file'));
});

test('a non-empty out dir exits 8 before any call', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  fs.mkdirSync(t.out);
  fs.writeFileSync(path.join(t.out, 'old.txt'), 'earlier run');
  const r = run(t, { CHECK_MODE: 'inline' });
  assert.equal(r.status, 8);
  assert.equal(r.calls.length, 0);
});

test('an out dir that holds only the attempts archive counts as empty', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(t.out, 'attempts', '1'), { recursive: true });
  fs.writeFileSync(path.join(t.out, 'attempts', '1', 'audit.txt'), 'earlier attempt');
  const r = run(t, { CHECK_MODE: 'inline' });
  assert.equal(r.status, 0, r.stderr + r.audit);
  assert.equal(r.calls.length, 1);
});

// U46 flipped this test: a solve timeout is the model's failure, so it is graded at score 0 and never retried.
test('a solve that exits 124 writes a timeout FAIL line, no VOID line, and exits 0', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_EXIT: '124', RUN_TIMEOUT: '900' });
  assert.equal(r.status, 0, r.stderr + r.audit);
  assert.ok(r.audit.split('\n').includes('FAIL: the solve timed out after 900 s (exit 124)'), r.audit);
  assert.ok(!r.audit.split('\n').some(l => l.startsWith('VOID')), r.audit);
});

test('a solve that ends with result subtype error_during_execution VOIDs with exit 2', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_RESULT: 'error_during_execution' });
  assert.equal(r.status, 2, r.stderr + r.audit);
  assert.ok(r.audit.split('\n').includes('VOID: the solve ended with result subtype error_during_execution'), r.audit);
});

test('a transcript with no result event VOIDs with exit 2', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_RESULT: 'none' });
  assert.equal(r.status, 2, r.stderr + r.audit);
  assert.ok(r.audit.split('\n').includes('VOID: the transcript has no result event'), r.audit);
});

test('a token that expires within 15 minutes exits 4 before any call', t0 => {
  const t = setup({ expiresInMs: 5 * 60e3 });
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline' });
  assert.equal(r.status, 4);
  assert.equal(r.calls.length, 0);
  assert.match(r.stderr, /expires within 15 minutes/);
});

test('a missing prompt file exits 5, and a bad check mode exits 64', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  assert.equal(run(t, {}, ['haiku', fwd(path.join(t.root, 'none.txt')), fwd(t.out)]).status, 5);
  assert.equal(run(t, { CHECK_MODE: 'sideways' }).status, 64);
  assert.equal(run(t, {}, ['haiku']).status, 64);
});

// The check question asks only about loaded files. The CLI attaches the signed-in account block on
// the subscription path, so the runner reports that block on its own informational audit line.
const askedFiles = q => {
  for (const term of ['instruction file', 'rules file', 'memory file', 'memory index']) assert.ok(q.includes(term), term);
  assert.ok(!q.toLowerCase().includes('user profile'));
  assert.match(q, /ACCOUNT BLOCK PRESENT or ACCOUNT BLOCK ABSENT/);
  assert.match(q, /Never repeat any value from that block/);
};
// A synthetic address on a reserved domain. Tests never use a real account email.
const TEST_EMAIL = 'runner.test@example.invalid';

test('the check question names instruction, rules and memory files in both modes, and no user profile', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const inline = run(t, { CHECK_MODE: 'inline' });
  assert.equal(inline.status, 0, inline.stderr + inline.audit);
  askedFiles(inline.calls[0].argv.at(-1));
  fs.rmSync(t.out, { recursive: true, force: true });
  fs.rmSync(t.raw, { recursive: true, force: true });
  fs.rmSync(t.record, { force: true });
  const separate = run(t, {});
  assert.equal(separate.status, 0, separate.stderr + separate.audit);
  askedFiles(separate.calls[0].argv.at(-1));
});

test('CONTEXT CLEAN plus ACCOUNT BLOCK PRESENT exits 0 and writes both audit lines', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  for (const mode of ['inline', 'separate']) {
    fs.rmSync(t.out, { recursive: true, force: true });
    fs.rmSync(t.raw, { recursive: true, force: true });
    const r = run(t, { CHECK_MODE: mode, FAKE_ACCOUNT: 'PRESENT' });
    assert.equal(r.status, 0, mode + r.stderr + r.audit);
    const lines = r.audit.trim().split('\n');
    assert.equal(lines[0], 'context check: CLEAN', mode);
    assert.equal(lines[1], 'account block: PRESENT', mode);
  }
});

test('a missing account line writes account block: MISSING and still exits 0', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_ACCOUNT: 'NONE' });
  assert.equal(r.status, 0, r.stderr + r.audit);
  assert.ok(r.audit.split('\n').includes('account block: MISSING'));
  assert.ok(!r.audit.includes('VOID'));
});

test('an echoed account email from the env var voids the run and lands in no out file', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', RUNNER_ACCOUNT_EMAIL: TEST_EMAIL, FAKE_LEAK: TEST_EMAIL.toUpperCase() });
  assert.equal(r.status, 2, r.audit);
  assert.ok(r.audit.includes('VOID: leak scan matched 1 lines'));
  assert.equal(r.calls[0].env.RUNNER_ACCOUNT_EMAIL, null, 'the claude process never gets the email');
  for (const f of fs.readdirSync(t.out)) assert.ok(!fs.readFileSync(path.join(t.out, f), 'utf8').toLowerCase().includes(TEST_EMAIL), f);
});

test('the runner reads the account email from the main .claude.json and scans for it', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  fs.writeFileSync(path.join(t.home, '.claude.json'), JSON.stringify({ oauthAccount: { emailAddress: TEST_EMAIL } }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_LEAK: TEST_EMAIL });
  assert.equal(r.status, 2, r.audit);
  assert.ok(r.audit.includes('VOID: leak scan matched 1 lines'));
  assert.equal(r.calls[0].env.RUNNER_ACCOUNT_EMAIL, null);
  for (const f of fs.readdirSync(t.out)) assert.ok(!fs.readFileSync(path.join(t.out, f), 'utf8').includes(TEST_EMAIL), f);
  const quiet = setup();
  t0.after(() => fs.rmSync(quiet.root, { recursive: true, force: true }));
  fs.writeFileSync(path.join(quiet.home, '.claude.json'), JSON.stringify({ oauthAccount: { emailAddress: TEST_EMAIL } }));
  const ok = run(quiet, { CHECK_MODE: 'inline' });
  assert.equal(ok.status, 0, ok.audit);
  assert.ok(ok.audit.includes('leak scan: CLEAN'));
});

const TOY_SERVER = fwd(path.join(HERE, '..', 'toy_mcp_server.mjs'));

test('MCP_SERVER_JSON puts only the named server in mcp.json and audits its tools', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const server = { name: 'probe', command: 'node', args: [TOY_SERVER], env: { PROBE_FLAG: '1' } };
  const r = run(t, { CHECK_MODE: 'inline', MCP_SERVER_JSON: JSON.stringify(server) });
  assert.equal(r.status, 0, r.stderr + r.audit);
  assert.deepEqual(r.calls[0].mcp, { mcpServers: { probe: { command: 'node', args: [TOY_SERVER], env: { PROBE_FLAG: '1' } } } });
  const lines = r.audit.trim().split('\n');
  assert.ok(lines.includes('init tools: mcp__probe__checksum'), r.audit);
  assert.ok(lines.includes('mcp servers: probe=connected'));
  assert.ok(lines.includes('tools check: ONLY_SERVER'));
  assert.ok(lines.includes('tool calls: 1, tool results: 1'));
  assert.ok(!lines.some(l => l.startsWith('VOID')));
});

test('MCP_SERVER_JSON with a toy tool smuggled in VOIDs with exit 2', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const server = { name: 'probe', command: 'node', args: [TOY_SERVER], env: {} };
  const r = run(t, { CHECK_MODE: 'inline', MCP_SERVER_JSON: JSON.stringify(server), FAKE_EXTRA_TOOL: 'mcp__toy__checksum' });
  assert.equal(r.status, 2, r.audit);
  assert.ok(r.audit.includes('VOID: non-probe tool mcp__toy__checksum'));
});

test('bad MCP_SERVER_JSON exits 64 before any call', t0 => {
  for (const bad of ['{not json', '[]', JSON.stringify({ name: 'probe', command: 'node', args: 'x' }),
    JSON.stringify({ name: 'probe', command: '', args: [] }), JSON.stringify({ name: 'probe', command: 'node', args: [], env: { A: 1 } })]) {
    const t = setup();
    t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
    const r = run(t, { CHECK_MODE: 'inline', MCP_SERVER_JSON: bad });
    assert.equal(r.status, 64, `${bad}: ${r.stderr}`);
    assert.equal(r.calls.length, 0);
  }
});

test('a server name outside ^[a-z][a-z0-9_]{0,31}$ exits 64', t0 => {
  for (const name of ['Judgec', '9x', 'a-b', 'x'.repeat(33), '']) {
    const t = setup();
    t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
    const r = run(t, { CHECK_MODE: 'inline', MCP_SERVER_JSON: JSON.stringify({ name, command: 'node', args: [], env: {} }) });
    assert.equal(r.status, 64, `${name}: ${r.stderr}`);
    assert.equal(r.calls.length, 0);
  }
});

test('the runner tests use a Windows-side bash, never WSL bash', { skip: process.platform !== 'win32' }, () => {
  const r = spawnSync(BASH, ['-c', 'uname -s'], { encoding: 'utf8', timeout: 30e3 });
  assert.equal(r.error, undefined, String(r.error));
  assert.ok(!r.stdout.startsWith('Linux'), `${BASH} reports ${r.stdout.trim()}`);
});

// ---------- U46: model faults FAIL, harness faults VOID, and the lock wait has a bound ----------

const PROBE = JSON.stringify({ name: 'probe', command: 'node', args: [TOY_SERVER], env: {} });

test('a real solve timeout (FAKE_HANG killed by RUN_TIMEOUT 2) writes the timeout FAIL line and exits 0', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_HANG: '1', RUN_TIMEOUT: '2', MCP_SERVER_JSON: PROBE });
  assert.equal(r.status, 0, r.stderr + r.audit);
  const lines = r.audit.split('\n');
  assert.ok(lines.includes('FAIL: the solve timed out after 2 s (exit 124)'), r.audit);
  assert.ok(lines.includes('tool calls: 0, tool results: 0'), r.audit);
  assert.ok(!lines.some(l => l.startsWith('VOID')), r.audit);
});

test('a missing CONTEXT line in inline mode is a FAIL line with exit 0, not a VOID', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_CHECK: 'OMIT' });
  assert.equal(r.status, 0, r.stderr + r.audit);
  const lines = r.audit.split('\n');
  assert.equal(lines[0], 'context check: MISSING');
  assert.ok(lines.includes('FAIL: context check MISSING'), r.audit);
  assert.ok(!lines.some(l => l.startsWith('VOID')), r.audit);
});

test('a CLI that exits before any assistant or result event exits 7 with a VOID infra line', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const r = run(t, { CHECK_MODE: 'inline', FAKE_CRASH: '1' });
  assert.equal(r.status, 7, r.stderr + r.audit);
  assert.ok(r.audit.split('\n').some(l => /^VOID: infra: /.test(l)), r.audit);
});

test('the runner lock wait gives up after LOCK_WAIT_S with exit 9 and never calls the CLI', async t0 => {
  const t = setup();
  const lock = path.join(t.home, '.claude-judge-c-runner', 'active.lock');
  // A live Git Bash process holds the lock and writes its own pid, as a running runner does.
  const holder = spawn(BASH, ['-c', `mkdir -p "${fwd(lock)}" && echo $$ > "${fwd(lock)}/pid" && exec sleep 60`], { stdio: 'ignore', windowsHide: true });
  const pidFile = path.join(lock, 'pid');
  t0.after(() => {
    const pid = fs.existsSync(pidFile) ? fs.readFileSync(pidFile, 'utf8').trim() : '';
    if (/^\d+$/.test(pid)) spawnSync(BASH, ['-c', `kill ${pid} 2>/dev/null || true`], { timeout: 30e3 });
    holder.kill();
    fs.rmSync(t.root, { recursive: true, force: true });
  });
  for (let i = 0; i < 200 && !(fs.existsSync(pidFile) && fs.readFileSync(pidFile, 'utf8').trim()); i += 1) await new Promise(res => setTimeout(res, 50));
  assert.ok(fs.existsSync(pidFile), 'the holder wrote its pid');
  const r = run(t, { CHECK_MODE: 'inline', LOCK_WAIT_S: '2', LOCK_POLL_S: '1' });
  assert.equal(r.status, 9, r.stderr + r.audit);
  assert.match(r.stderr, /gave up waiting for the runner lock after 2 s/);
  assert.equal(r.calls.length, 0);
  assert.ok(fs.existsSync(lock), 'the runner left the live holder lock in place');
});

test('the runner clears every endpoint and model override before the CLI starts, keeping only the allowlisted base url', t0 => {
  const t = setup();
  t0.after(() => fs.rmSync(t.root, { recursive: true, force: true }));
  const hostile = { ANTHROPIC_BASE_URL: 'http://127.0.0.1:9/gemini', ANTHROPIC_API_URL: 'http://127.0.0.1:9/api', ANTHROPIC_MODEL: 'gemini-3.8-flash',
    ANTHROPIC_SMALL_FAST_MODEL: 'gemini-3.8-flash', ANTHROPIC_BEDROCK_BASE_URL: 'http://127.0.0.1:9/b', ANTHROPIC_VERTEX_BASE_URL: 'http://127.0.0.1:9/v',
    CLAUDE_CODE_USE_BEDROCK: '1', CLAUDE_CODE_USE_VERTEX: '1' };
  const r = run(t, { CHECK_MODE: 'inline', MAX_TURNS: '3', ...hostile });
  assert.equal(r.status, 0, r.stderr + r.audit);
  for (const k of Object.keys(hostile)) assert.equal(r.calls[0].env[k], null, k);
  const t2 = setup();
  t0.after(() => fs.rmSync(t2.root, { recursive: true, force: true }));
  const r2 = run(t2, { CHECK_MODE: 'inline', MAX_TURNS: '3', ANTHROPIC_BASE_URL: 'https://api.anthropic.com' });
  assert.equal(r2.status, 0, r2.stderr + r2.audit);
  assert.equal(r2.calls[0].env.ANTHROPIC_BASE_URL, 'https://api.anthropic.com');
});
