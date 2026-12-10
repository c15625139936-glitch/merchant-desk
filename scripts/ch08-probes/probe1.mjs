// probe1.mjs —— 第 8 章 实验 1：显式注入 MCP（三种模式只改一个变量）
// 用法：node probe1.mjs none|decoy|hang
// 观测点：init 消息里的 mcp_servers 字段（若存在）+ firstInitMs + result.subtype

import { query } from '@tencent-ai/agent-sdk';

const mode = process.argv[2] || 'none';
const LIMIT_MS = 180000;
const t0 = Date.now();

let mcpServers;
if (mode === 'decoy') mcpServers = { decoy: { type: 'stdio', command: '/usr/bin/true', args: [] } };
if (mode === 'hang') mcpServers = { hang: { type: 'stdio', command: '/bin/sh', args: ['-c', 'sleep 90'] } };

const options = { permissionMode: 'bypassPermissions' };
if (mcpServers) options.mcpServers = mcpServers;

let msgCount = 0;
let firstInitMs = null;
let initServers = 'NOT_PRINTED';
let result = null;
let thrown = null;
const seen = new Set();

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
      const s = m.mcp_servers ?? m.mcpServers ?? null;
      initServers = JSON.stringify(s);
      console.log(`INIT_SERVERS ${initServers}`);
      console.log(`INIT_KEYS ${Object.keys(m).sort().join(',')}`);
    }
    if (m.type === 'result') result = m;
  }
} catch (e) {
  thrown = e;
  console.log(`THROW ${e && e.constructor ? e.constructor.name : 'Unknown'} ${String(e && e.message).slice(0, 300)}`);
}

clearTimeout(watchdog);

console.log('--- SUMMARY ---');
console.log(`MODE=${mode}`);
console.log(`INIT_SERVERS=${initServers}`);
console.log(`firstInitMs=${firstInitMs}`);
console.log(`totalMs=${Date.now() - t0}`);
console.log(`msgCount=${msgCount}`);
console.log(`typeSet=[${[...seen].sort().join(', ')}]`);
console.log(`result.subtype=${result ? result.subtype : 'NONE'}`);
console.log(`thrown=${thrown ? 'YES' : 'NO'}`);
const ok = !!result && result.subtype === 'success' && !thrown;
console.log(`VERDICT=${ok ? 'PASS' : 'FAIL'}`);
process.exit(ok ? 0 : 1);
