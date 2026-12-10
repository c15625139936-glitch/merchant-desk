// probe2.mjs —— 第 8 章 实验 1 收尾：阳性对照 + 不可用字段
// 用法：node probe2.mjs sqlite|obj|path
//   sqlite : 对象形式注入真能握手的 /opt/homebrew/bin/mcp-server-sqlite（阳性对照）
//   obj    : 对象形式注入 /usr/bin/true（阴性：进程秒退）
//   path   : 文件路径形式注入 ./mcp-config.json（里面是 sqlite）

import { query } from '@tencent-ai/agent-sdk';

const mode = process.argv[2] || 'sqlite';
const LIMIT_MS = 180000;
const t0 = Date.now();

const SQLITE = '/opt/homebrew/bin/mcp-server-sqlite';

let mcpServers;
if (mode === 'sqlite') mcpServers = { sqlite: { type: 'stdio', command: SQLITE, args: [] } };
if (mode === 'obj') mcpServers = { decoy: { type: 'stdio', command: '/usr/bin/true', args: [] } };
if (mode === 'path') mcpServers = './mcp-config.json';

const options = { permissionMode: 'bypassPermissions' };
if (mcpServers) options.mcpServers = mcpServers;

let result = null;
let thrown = null;
let firstInitMs = null;
let mcpServersField = 'NOT_PRINTED';
let unavailableField = 'NOT_PRINTED';
let permissionModeField = 'NOT_PRINTED';
let mcpToolNames = [];
let totalTools = 0;
const seen = new Set();
let msgCount = 0;

const watchdog = setTimeout(() => {
  console.error(`WATCHDOG_HIT limit=${LIMIT_MS}ms totalMs=${Date.now() - t0}`);
  process.exit(124);
}, LIMIT_MS);

try {
  const q = query({ prompt: '只输出两个字符：OK', options });
  for await (const m of q) {
    msgCount++;
    const key = `${m.type}/${m.subtype ?? '-'}`;
    if (!seen.has(key)) {
      seen.add(key);
      console.log(`MSG#${msgCount} ${key} t=+${Date.now() - t0}ms`);
    }
    if (m.type === 'system' && m.subtype === 'init') {
      firstInitMs = Date.now() - t0;
      mcpServersField = JSON.stringify(m.mcp_servers ?? null);
      unavailableField = JSON.stringify(m.mcp_servers_unavailable ?? null);
      permissionModeField = JSON.stringify(m.permissionMode ?? null);
      const tools = Array.isArray(m.tools) ? m.tools : [];
      totalTools = tools.length;
      mcpToolNames = tools.filter((t) => String(t).toLowerCase().includes('mcp'));
    }
    if (m.type === 'result') result = m;
  }
} catch (e) {
  thrown = e;
  console.log(`THROW ${e && e.constructor ? e.constructor.name : 'Unknown'} ${String(e && e.message).slice(0, 400)}`);
}

clearTimeout(watchdog);

console.log('--- SUMMARY ---');
console.log(`MODE=${mode}`);
console.log(`options.mcpServers=${typeof options.mcpServers === 'string' ? options.mcpServers : JSON.stringify(options.mcpServers)}`);
console.log(`init.permissionMode=${permissionModeField}`);
console.log(`init.mcp_servers=${mcpServersField}`);
console.log(`init.mcp_servers_unavailable=${unavailableField}`);
console.log(`init.tools.total=${totalTools}`);
console.log(`init.tools.mcpLike=${JSON.stringify(mcpToolNames)}`);
console.log(`firstInitMs=${firstInitMs}`);
console.log(`totalMs=${Date.now() - t0}`);
console.log(`msgCount=${msgCount}`);
console.log(`result.subtype=${result ? result.subtype : 'NONE'}`);
console.log(`thrown=${thrown ? 'YES' : 'NO'}`);
const ok = !!result && result.subtype === 'success' && !thrown;
console.log(`VERDICT=${ok ? 'PASS' : 'FAIL'}`);
process.exit(ok ? 0 : 1);
