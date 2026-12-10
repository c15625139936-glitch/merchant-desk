// probe3.mjs —— 第 8 章 实验 2：session 状态存活边界
// 设计：同一个"谜底"（7391）穿过三个不同生命周期，看它在哪一步会丢
//   STEP1 会话内续问  → 同一 session send 两次，上下文是否存活
//   STEP2 恢复后提问    → close 之后 resumeSession，历史是否还在
//   STEP3 全新会话提问  → 阴性对照：新会话必须不知道（否则说明题目本身可猜）

import { unstable_v2_createSession, unstable_v2_resumeSession } from '@tencent-ai/agent-sdk';

const LIMIT_MS = 240000;
const t0 = Date.now();
const watchdog = setTimeout(() => {
  console.error(`WATCHDOG_HIT limit=${LIMIT_MS}ms`);
  process.exit(124);
}, LIMIT_MS);

const PROMPT1 = '记住这个数字：7391。只回答两个字：收到';
const PROMPT2 = '刚才让你记住的数字是多少？只回答那个数字，不要其他任何字';

async function ask(session, text) {
  await session.send(text);
  let out = '';
  let sid = null;
  for await (const m of session.stream()) {
    if (m.type === 'system' && m.subtype === 'init' && m.session_id) sid = m.session_id;
    if (m.type === 'assistant' && m.message && Array.isArray(m.message.content)) {
      for (const b of m.message.content) if (b.type === 'text') out += b.text;
    }
  }
  return { text: out.trim(), sid };
}

let savedId = null;

try {
  // STEP1 —— 同一会话内续问
  const s1 = unstable_v2_createSession({});
  const r1a = await ask(s1, PROMPT1);
  console.log(`STEP1A text=${JSON.stringify(r1a.text)}`);
  const r1b = await ask(s1, PROMPT2);
  console.log(`STEP1B text=${JSON.stringify(r1b.text)}`);
  savedId = s1.sessionId || r1b.sid || r1a.sid;
  console.log(`STEP1 sessionId=${savedId}`);
  s1.close();
  console.log(`STEP1 closed t=+${Date.now() - t0}ms`);

  // STEP2 —— 恢复后提问
  const s2 = unstable_v2_resumeSession(savedId, {});
  const r2 = await ask(s2, PROMPT2);
  console.log(`STEP2 text=${JSON.stringify(r2.text)}`);
  console.log(`STEP2 newSessionId=${s2.sessionId}`);
  console.log(`STEP2 sameId=${s2.sessionId === savedId}`);
  s2.close();

  // STEP3 —— 阴性对照：全新会话
  const s3 = unstable_v2_createSession({});
  await ask(s3, PROMPT2);
  const r3 = await ask(s3, PROMPT2);
  console.log(`STEP3 text=${JSON.stringify(r3.text)}`);
  console.log(`STEP3 sessionId=${s3.sessionId}`);
  s3.close();
} catch (e) {
  console.log(`THROW ${e && e.constructor ? e.constructor.name : 'Unknown'} ${String(e && e.message).slice(0, 400)}`);
}

clearTimeout(watchdog);

console.log('--- SUMMARY ---');
console.log(`savedId=${savedId}`);
console.log(`totalMs=${Date.now() - t0}`);
process.exit(0);
