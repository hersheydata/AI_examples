import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'rapass-'));
process.env.DATA_FILE = path.join(tmp, 'db.json');
process.env.ADMIN_EMAILS = 'author@example.com';
delete process.env.TOSS_CLIENT_KEY;
delete process.env.TOSS_SECRET_KEY;
delete process.env.NODE_ENV;

const { safeHandle } = await import('../lib/app.js');
const { renderMarkdown } = await import('../lib/markdown.js');

let server, base;
before(async () => {
  server = http.createServer(safeHandle);
  await new Promise((r) => server.listen(0, r));
  base = `http://127.0.0.1:${server.address().port}`;
});
after(() => { server.close(); fs.rmSync(tmp, { recursive: true, force: true }); });

const get = (p, cookie) => fetch(base + p, { headers: cookie ? { cookie } : {}, redirect: 'manual' });
const post = (p, form, cookie) => fetch(base + p, {
  method: 'POST',
  redirect: 'manual',
  headers: { 'content-type': 'application/x-www-form-urlencoded', ...(cookie ? { cookie } : {}) },
  body: new URLSearchParams(form).toString(),
});
const cookieOf = (res) => res.headers.getSetCookie().map((c) => c.split(';')[0]).find((c) => c.startsWith('sid=') && c !== 'sid=');

async function signup(email) {
  const res = await post('/signup', { email, password: 'password123', agree: '1' });
  assert.equal(res.status, 303);
  return cookieOf(res);
}

const PREMIUM_MARKER = '실제로 받은 질문'; // case-hr 페이월 뒤 본문
const MEMBER_ONLY_JOB = 'JD에 &#39;엑셀 데이터 정리&#39;';

test('랜딩과 무료 모듈은 누구나 볼 수 있다', async () => {
  assert.equal((await get('/')).status, 200);
  const res = await get('/guide/intro');
  assert.equal(res.status, 200);
  assert.match(await res.text(), /이 가이드는 이렇게 시작됐습니다/);
});

test('유료 모듈 본문은 비구매자에게 전송되지 않는다', async () => {
  const html = await (await get('/guide/case-hr')).text();
  assert.match(html, /개요/);
  assert.ok(!html.includes(PREMIUM_MARKER));
  assert.match(html, /이어지는 내용은/);
});

test('공고 큐레이션은 비회원에게 데이터를 보내지 않는다', async () => {
  const html = await (await get('/jobs')).text();
  assert.ok(!html.includes(MEMBER_ONLY_JOB));
  assert.match(html, /멤버 전용/);
  // 맛보기(preview) 공고 1건만 지원 팁과 함께 공개된다
  assert.ok(html.includes('국문 이력서 필수'));
  assert.ok(!html.includes('buy-side는 오버스펙'));
});

test('전자책 구매 시 유료 모듈은 열리고, 공고는 여전히 잠긴다', async () => {
  const c = await signup('ebook@example.com');
  assert.equal((await get('/checkout?product=ebook', c)).status, 200);
  const pay = await post('/checkout/dev', { product: 'ebook' }, c);
  assert.equal(pay.status, 303);
  assert.ok((await (await get('/guide/case-hr', c)).text()).includes(PREMIUM_MARKER));
  assert.ok(!(await (await get('/jobs', c)).text()).includes(MEMBER_ONLY_JOB));
  // 이미 보유한 전자책 결제 페이지는 가이드로 보낸다
  assert.equal((await get('/checkout?product=ebook', c)).headers.get('location'), '/guide');
});

test('멤버십은 전자책 + 공고를 열고, 연장 시 기간이 누적된다', async () => {
  const c = await signup('member@example.com');
  await post('/checkout/dev', { product: 'member' }, c);
  assert.ok((await (await get('/guide/case-hr', c)).text()).includes(PREMIUM_MARKER));
  assert.ok((await (await get('/jobs', c)).text()).includes(MEMBER_ONLY_JOB));

  await post('/checkout/dev', { product: 'member' }, c);
  const account = await (await get('/account', c)).text();
  const until = account.match(/이용 중 \(~(\d{4}\.\d{2}\.\d{2})\)/)[1];
  const days = (Date.parse(until.replace(/\./g, '-')) - Date.now()) / 86400_000;
  assert.ok(days > 58 && days <= 60, `expected ~60 days, got ${days}`);
});

test('로그인/로그아웃과 잘못된 비밀번호', async () => {
  await signup('login@example.com');
  const bad = await post('/login', { email: 'login@example.com', password: 'wrongpass1' });
  assert.equal(bad.status, 401);
  const ok = await post('/login', { email: 'LOGIN@example.com', password: 'password123', next: '//evil.com' });
  assert.equal(ok.status, 303);
  assert.equal(ok.headers.get('location'), '/guide'); // 오픈 리다이렉트 차단
  const c = cookieOf(ok);
  assert.equal((await get('/account', c)).status, 200);
  await post('/logout', {}, c);
  assert.equal((await get('/account', c)).status, 303);
});

test('중복 가입과 약관 미동의는 거부된다', async () => {
  await signup('dup@example.com');
  assert.equal((await post('/signup', { email: 'dup@example.com', password: 'password123', agree: '1' })).status, 400);
  assert.equal((await post('/signup', { email: 'new@example.com', password: 'password123' })).status, 400);
});

test('다른 출처의 POST는 거부된다', async () => {
  const res = await fetch(base + '/login', { method: 'POST', headers: { origin: 'https://evil.com' }, body: '' });
  assert.equal(res.status, 403);
});

test('로그인 없이 결제 페이지 접근 시 로그인으로 이동', async () => {
  const res = await get('/checkout?product=member');
  assert.equal(res.status, 303);
  assert.match(res.headers.get('location'), /^\/login\?next=/);
});

test('정적 파일 경로 탈출 차단', async () => {
  assert.equal((await get('/static/../lib/config.js')).status, 404);
  assert.equal((await get('/static/styles.css')).status, 200);
});

test('Q&A: 멤버만 질문, 저자만 답변, 구매자만 답변 열람', async () => {
  const QUESTION = '스타트업 인턴 경험만 있는데 무엇을 강조해야 할까요?';
  const SECRET = '비공개로 묻고 싶은 개인적인 질문입니다.';
  const ANSWER = '산출물 이름을 첫 줄에 적으세요.';

  // 전자책 구매자는 질문할 수 없다
  const eb = await signup('qna-ebook@example.com');
  await post('/checkout/dev', { product: 'ebook' }, eb);
  assert.equal((await post('/qna', { text: QUESTION, public: '1' }, eb)).headers.get('location'), '/checkout?product=member');

  // 멤버는 질문할 수 있고, 너무 짧은 질문은 거부된다
  const mem = await signup('qna-member@example.com');
  await post('/checkout/dev', { product: 'member' }, mem);
  assert.equal((await post('/qna', { text: '짧음', public: '1' }, mem)).status, 400);
  assert.equal((await post('/qna', { text: QUESTION, module: 'case-pwc', public: '1' }, mem)).headers.get('location'), '/qna?sent=1');
  await post('/qna', { text: SECRET }, mem);

  // 답변 전에는 다른 사람에게 보이지 않는다
  assert.ok(!(await (await get('/qna', eb)).text()).includes(QUESTION));

  // 저자가 아니면 답변할 수 없다
  const author = await signup('author@example.com');
  const pendingHtml = await (await get('/qna', author)).text();
  const ids = [...pendingHtml.matchAll(/name="id" value="(q_[0-9a-f]+)"/g)].map((m) => m[1]);
  assert.equal(ids.length, 2);
  assert.equal((await post('/qna/answer', { id: ids[0], answer: ANSWER }, mem)).status, 403);
  for (const id of ids) assert.equal((await post('/qna/answer', { id, answer: ANSWER }, author)).status, 303);

  // 비구매자: 공개 질문은 보이지만 답변 본문은 전송되지 않는다
  const guest = await (await get('/qna')).text();
  assert.ok(guest.includes(QUESTION));
  assert.ok(!guest.includes(ANSWER));
  assert.ok(!guest.includes(SECRET));
  // 전자책 구매자: 공개 질문의 답변을 읽는다. 비공개 질문은 보이지 않는다
  const buyer = await (await get('/qna', eb)).text();
  assert.ok(buyer.includes(ANSWER));
  assert.ok(!buyer.includes(SECRET));
  // 질문자 본인은 비공개 질문과 답변을 본다
  assert.ok((await (await get('/qna', mem)).text()).includes(SECRET));
});

test('마크다운 렌더러는 HTML을 이스케이프한다', () => {
  const out = renderMarkdown('<script>alert(1)</script> **굵게** [x](javascript:alert(1))');
  assert.ok(!out.includes('<script>'));
  assert.ok(out.includes('<strong>굵게</strong>'));
  assert.ok(!out.includes('href="javascript'));
});
