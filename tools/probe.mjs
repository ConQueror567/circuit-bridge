// Exercise the same stdio server definition that the plugin gives its host.
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { createInterface } from 'node:readline';
import { once } from 'node:events';

const [configPath, serverName, tool, jsonArgs] = process.argv.slice(2);
if (!configPath || !serverName) throw Error('Usage: node probe.mjs CONFIG SERVER [TOOL JSON_ARGS]');
const server = JSON.parse(readFileSync(configPath, 'utf8').replace(/^\uFEFF/, '')).mcpServers[serverName];
if (!server) throw Error(`Server not configured: ${serverName}`);
const child = spawn(server.command, server.args, {
  env: { ...process.env, ...server.env }, stdio: ['pipe', 'pipe', 'inherit'], windowsHide: true,
});
const stopped = once(child, 'close');
const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator]();
const timeout = setTimeout(() => child.kill(), 120_000);
let sequence = 0;
function send(message) {
  child.stdin.write(JSON.stringify({ jsonrpc: '2.0', ...message }) + '\n');
}
async function request(method, params) {
  const id = ++sequence;
  send({ id, method, params });
  for (;;) {
    const line = await lines.next();
    if (line.done) throw Error(`Server stopped before replying to ${method}`);
    const reply = JSON.parse(line.value);
    if (reply.id !== id) continue;
    if (reply.error) throw Error(JSON.stringify(reply.error));
    return reply.result;
  }
}
try {
  await once(child, 'spawn');
  await request('initialize', {
    protocolVersion: '2025-06-18', capabilities: {},
    clientInfo: { name: 'circuit-bridge-probe', version: '0.1.0' },
  });
  send({ method: 'notifications/initialized' });
  const { tools } = await request('tools/list', {});
  if (tool) {
    if (!tools.some(item => item.name === tool)) throw Error(`Unavailable tool: ${tool}`);
    const result = await request('tools/call', { name: tool, arguments: JSON.parse(jsonArgs || '{}') });
    console.log(JSON.stringify(result, null, 2));
    if (result.isError) process.exitCode = 1;
  } else {
    console.log(tools.map(item => item.name).join('\n'));
  }
} finally {
  child.stdin.end();
  const grace = setTimeout(() => child.kill(), 3_000);
  try { await stopped; } finally { clearTimeout(grace); clearTimeout(timeout); }
}
