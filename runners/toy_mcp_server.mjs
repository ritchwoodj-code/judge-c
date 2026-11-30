#!/usr/bin/env node
// Toy MCP server for the Claude Code runner round trip. It speaks newline-delimited JSON-RPC
// on stdio with Node's standard library only, and it offers one tool, `checksum(text)`.
//
// The tool returns the first 16 hex digits of sha256("judge-c-toy:" + text). A model can't
// guess that value, so a correct answer in the transcript proves this server answered.
// With TOY_MCP_LOG set, the server appends one JSON line per request to that file, which
// gives the runner evidence that doesn't depend on the model transcript.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const SALT = 'judge-c-toy:';

export function checksum(text) {
  return crypto.createHash('sha256').update(SALT + text).digest('hex').slice(0, 16);
}

const TOOLS = [{
  name: 'checksum',
  description: 'Returns the first 16 hex digits of a salted sha256 of the given text.',
  inputSchema: { type: 'object', properties: { text: { type: 'string', description: 'Text to hash.' } }, required: ['text'], additionalProperties: false },
}];

// Returns the reply for one request, or null for a notification (a message with no id).
export function handle(msg, log = () => {}) {
  const reply = body => (msg.id === undefined ? null : { jsonrpc: '2.0', id: msg.id, ...body });
  const fail = (code, message) => reply({ error: { code, message } });
  switch (msg.method) {
    case 'initialize': {
      const version = msg.params?.protocolVersion;
      if (typeof version !== 'string' || !version) return fail(-32602, 'initialize needs params.protocolVersion');
      return reply({ result: { protocolVersion: version, capabilities: { tools: {} }, serverInfo: { name: 'toy', version: '1.0.0' } } });
    }
    case 'notifications/initialized':
      return null;
    case 'ping':
      return reply({ result: {} });
    case 'tools/list':
      return reply({ result: { tools: TOOLS } });
    case 'tools/call': {
      const { name, arguments: args } = msg.params || {};
      if (name !== 'checksum' || typeof args?.text !== 'string') {
        log({ method: 'tools/call', tool: name ?? null, error: 'unknown tool or missing text' });
        return reply({ result: { content: [{ type: 'text', text: `unknown tool or missing text: ${name}` }], isError: true } });
      }
      const value = checksum(args.text);
      log({ method: 'tools/call', tool: 'checksum', text: args.text, value });
      return reply({ result: { content: [{ type: 'text', text: value }], isError: false } });
    }
    default:
      if (msg.id === undefined) return null;
      return fail(-32601, `method not found: ${msg.method}`);
  }
}

function main() {
  const logFile = process.env.TOY_MCP_LOG;
  let seq = 0;
  const log = entry => {
    if (logFile) fs.appendFileSync(logFile, JSON.stringify({ seq, ...entry }) + '\n');
  };
  let buf = '';
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', chunk => {
    buf += chunk;
    let i;
    while ((i = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, i).trim();
      buf = buf.slice(i + 1);
      if (!line) continue;
      let msg;
      try {
        msg = JSON.parse(line);
      } catch {
        process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'parse error' } }) + '\n');
        continue;
      }
      seq += 1;
      if (msg.method && msg.method !== 'tools/call') log({ method: msg.method });
      const out = handle(msg, log);
      if (out) process.stdout.write(JSON.stringify(out) + '\n');
    }
  });
  process.stdin.on('end', () => process.exit(0));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main();
