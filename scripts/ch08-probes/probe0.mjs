// probe0.mjs —— 第 8 章 实验 0：最小连通 + 启动耗时 + 退出原因
// 目的：在无 TTY 环境里拿到三样东西：①能不能起来 ②首个 init 消息多久到 ③结束时的 subtype 与费用
// 纪律：不接管道、不用 timeout（macOS 没有此命令），用内部看门狗；退出码在外部用重定向捕获

import { query } from '@tencent-ai/agent-sdk';

const LIMIT_MS = 120000;
const t0 = Date.now();

let msgCount = 0;
let firstInitMs = null;
let firstMsgMs = null;
let sessionId = null;
let result = null;
let thrown = null;
const seen = new Set();

const watchdog = setTimeout(() => {
  console.error(`WATCHDOG_HIT limit=${LIMIT_MS}ms totalMs=${Date.now() - t0}`);
  process.exit(124);
}, LIMIT_MS);

try {
  const q = query({
    prompt: '只输出两个字符：OK',
    options: { permissionMode: 'bypassPermissions' },
  });

  for await (const m of q) {
    msgCount++;
    const key = `${m.type}/${m.subtype ?? '-'}`;
    if (!seen.has(key)) {
      seen.add(key);
      console.log(`MSG#${msgCount} ${key} t=+${Date.now() - t0}ms`);
    }
    if (firstMsgMs === null) firstMsgMs = Date.now() - t0;
    if (m.type === 'system' && m.subtype === 'init') {
      firstInitMs = Date.now() - t0;
      if (m.session_id) {
        sessionId = m.session_id;
        console.log(`SESSION_ID ${sessionId}`);
      }
    }
    if (m.type === 'result') result = m;
  }
} catch (e) {
  thrown = e;
  console.log(`THROW ${e && e.constructor ? e.constructor.name : 'Unknown'} ${String(e && e.message).slice(0, 300)}`);
}

clearTimeout(watchdog);

console.log('--- SUMMARY ---');
console.log(`msgCount=${msgCount}`);
console.log(`typeSet=[${[...seen].sort().join(', ')}]`);
console.log(`firstMsgMs=${firstMsgMs} firstInitMs=${firstInitMs} totalMs=${Date.now() - t0}`);
if (result) {
  console.log(`result.subtype=${result.subtype}`);
  console.log(`result.is_error=${result.is_error}`);
  console.log(`result.num_turns=${result.num_turns}`);
  console.log(`result.duration_ms=${result.duration_ms}`);
  console.log(`result.total_cost_usd=${result.total_cost_usd}`);
  console.log(`result.session_id=${result.session_id ?? '-'}`);
} else {
  console.log('result=NONE');
}
console.log(`thrown=${thrown ? 'YES' : 'NO'}`);

const ok = !!result && result.subtype === 'success' && !thrown;
console.log(`VERDICT=${ok ? 'PASS' : 'FAIL'}`);
process.exit(ok ? 0 : 1);
