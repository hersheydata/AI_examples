import fs from 'node:fs';
import path from 'node:path';
import { ROOT, config } from './config.js';
import { db } from './db.js';
import {
  createSession, createUser, currentUser, destroySession, findUserByEmail,
  isValidEmail, normalizeEmail, verifyPassword,
} from './auth.js';
import { canRead, findModule, loadJobs, neighbors } from './content.js';
import { completeDevOrder, confirmTossPayment, createOrder, entitlements, getProduct } from './payments.js';
import { answerQuestion, askQuestion, isAdmin, qnaFor } from './qna.js';
import * as views from './views.js';

const STATIC_DIR = path.join(ROOT, 'public');
const MIME = { '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.ico': 'image/x-icon' };

function send(res, status, body, type = 'text/html; charset=utf-8') {
  res.writeHead(status, { 'Content-Type': type });
  res.end(body);
}
const html = (res, body, status = 200) => send(res, status, body);
const json = (res, obj, status = 200) => send(res, status, JSON.stringify(obj), 'application/json; charset=utf-8');
const redirect = (res, to) => { res.writeHead(303, { Location: to }); res.end(); };

// 오픈 리다이렉트 방지: 사이트 내부 경로만 허용
function safeNext(next, fallback = '/guide') {
  return typeof next === 'string' && /^\/(?!\/)/.test(next) && !next.includes('\\') ? next : fallback;
}

async function readBody(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 100_000) throw Object.assign(new Error('Payload too large'), { status: 413 });
    chunks.push(chunk);
  }
  const raw = Buffer.concat(chunks).toString('utf8');
  if ((req.headers['content-type'] || '').includes('application/json')) {
    try { return JSON.parse(raw || '{}'); } catch { return {}; }
  }
  return Object.fromEntries(new URLSearchParams(raw));
}

// CSRF 방어 (SameSite=Lax 쿠키와 함께): 다른 출처에서 온 POST 거부
function sameOrigin(req) {
  const origin = req.headers.origin || req.headers.referer;
  if (!origin) return true;
  try { return new URL(origin).host === req.headers.host; } catch { return false; }
}

function serveStatic(res, pathname) {
  const file = path.normalize(path.join(STATIC_DIR, pathname.replace(/^\/static\//, '')));
  if (!file.startsWith(STATIC_DIR + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    return send(res, 404, 'Not found', 'text/plain');
  }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'public, max-age=3600' });
  fs.createReadStream(file).pipe(res);
}

export async function handle(req, res) {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('Referrer-Policy', 'strict-origin-when-cross-origin');
  res.setHeader('X-Frame-Options', 'DENY');

  const url = new URL(req.url, 'http://localhost');
  const { pathname } = url;
  const method = req.method;

  if (pathname.startsWith('/static/')) return serveStatic(res, pathname);
  if (pathname === '/healthz') return send(res, 200, 'ok', 'text/plain');

  if (method === 'POST' && !sameOrigin(req)) return send(res, 403, 'Forbidden', 'text/plain');

  const user = currentUser(req);
  const ent = entitlements(user);
  const ctx = { user, ent };

  // ---------- 공개 페이지 ----------
  if (method === 'GET' && pathname === '/') return html(res, views.homePage(ctx));
  if (method === 'GET' && pathname === '/policies') return html(res, views.policiesPage(ctx));
  if (method === 'GET' && pathname === '/guide') {
    return html(res, views.guideIndexPage({ ...ctx, welcome: url.searchParams.has('welcome') }));
  }
  if (method === 'GET' && pathname.startsWith('/guide/')) {
    const mod = findModule(decodeURIComponent(pathname.slice('/guide/'.length)));
    if (!mod) return html(res, views.messagePage({ ...ctx, title: '페이지를 찾을 수 없습니다', message: '존재하지 않는 모듈입니다.', link: '/guide', linkLabel: '목차로' }), 404);
    // 환불정책(미열람 시 환불) 판단용: 유료 모듈 최초 열람 시각 기록
    if (mod.tier !== 'free' && canRead(mod, ent) && !user.firstPremiumViewAt) {
      user.firstPremiumViewAt = new Date().toISOString();
      db.save();
    }
    return html(res, views.modulePage({ ...ctx, mod, ...neighbors(mod.slug) }));
  }

  if (method === 'GET' && pathname === '/jobs') {
    const data = loadJobs();
    if (ent.member && !user.firstPremiumViewAt) {
      user.firstPremiumViewAt = new Date().toISOString();
      db.save();
    }
    return html(res, views.jobsPage({ ...ctx, data }));
  }

  if (method === 'GET' && pathname === '/qna') {
    const slug = url.searchParams.get('module');
    return html(res, views.qnaPage({ ...ctx, qna: qnaFor(user, ent), moduleSlug: findModule(slug) ? slug : '', sent: url.searchParams.has('sent') }));
  }

  // ---------- 인증 ----------
  if (method === 'GET' && (pathname === '/signup' || pathname === '/login')) {
    if (user) return redirect(res, safeNext(url.searchParams.get('next')));
    return html(res, views.authPage({ mode: pathname.slice(1), next: safeNext(url.searchParams.get('next'), '') }));
  }
  if (method === 'POST' && pathname === '/signup') {
    const body = await readBody(req);
    const email = normalizeEmail(body.email);
    const password = String(body.password || '');
    const next = safeNext(body.next, '');
    const fail = (error) => html(res, views.authPage({ mode: 'signup', error, email, next }), 400);
    if (!isValidEmail(email)) return fail('올바른 이메일 주소를 입력해 주세요.');
    if (password.length < 8 || password.length > 128) return fail('비밀번호는 8자 이상이어야 합니다.');
    if (!body.agree) return fail('이용약관 및 개인정보처리방침에 동의해 주세요.');
    if (findUserByEmail(email)) return fail('이미 가입된 이메일입니다. 로그인해 주세요.');
    const newUser = createUser(email, password, { marketingOptIn: Boolean(body.marketing) });
    createSession(res, newUser.id);
    return redirect(res, safeNext(next, '/guide'));
  }
  if (method === 'POST' && pathname === '/login') {
    const body = await readBody(req);
    const email = normalizeEmail(body.email);
    const next = safeNext(body.next, '');
    const found = findUserByEmail(email);
    if (!found || !verifyPassword(String(body.password || ''), found.passwordHash)) {
      return html(res, views.authPage({ mode: 'login', error: '이메일 또는 비밀번호가 올바르지 않습니다.', email, next }), 401);
    }
    createSession(res, found.id);
    return redirect(res, safeNext(next, '/guide'));
  }
  if (method === 'POST' && pathname === '/logout') {
    destroySession(req, res);
    return redirect(res, '/');
  }

  // ---------- 로그인 필요 ----------
  const needsLogin = ['/qna', '/qna/answer', '/account', '/checkout', '/checkout/dev', '/checkout/success', '/checkout/fail', '/api/orders'];
  if (needsLogin.includes(pathname) && !user) {
    if (pathname.startsWith('/api/')) return json(res, { error: 'login_required' }, 401);
    return redirect(res, `/login?next=${encodeURIComponent(pathname + url.search)}`);
  }

  if (method === 'GET' && pathname === '/account') {
    const orders = db.orders.filter((o) => o.userId === user.id && o.status !== 'PENDING').reverse();
    return html(res, views.accountPage({ ...ctx, orders }));
  }

  // ---------- 저자에게 질문 ----------
  if (method === 'POST' && pathname === '/qna') {
    if (!ent.member) return redirect(res, '/checkout?product=member');
    const body = await readBody(req);
    const result = askQuestion(user, { text: body.text, moduleSlug: body.module, isPublic: body.public === '1' });
    if (result.ok) return redirect(res, '/qna?sent=1');
    return html(res, views.qnaPage({ ...ctx, qna: qnaFor(user, ent), moduleSlug: body.module || '', error: result.message, draft: String(body.text || '') }), 400);
  }
  if (method === 'POST' && pathname === '/qna/answer') {
    if (!isAdmin(user)) return send(res, 403, 'Forbidden', 'text/plain');
    const body = await readBody(req);
    const result = answerQuestion(body.id, body.answer);
    if (result.ok) return redirect(res, '/qna');
    return html(res, views.qnaPage({ ...ctx, qna: qnaFor(user, ent), moduleSlug: '', error: result.message }), 400);
  }

  // ---------- 결제 ----------
  // 전자책은 이미 열람 가능하면 재구매 불필요. 멤버십은 언제든 연장 가능.
  const alreadyOwned = (product) => product.id === 'ebook' && ent.ebook;

  if (method === 'GET' && pathname === '/checkout') {
    const product = getProduct(url.searchParams.get('product') || 'member');
    if (!product) return redirect(res, '/#pricing');
    if (alreadyOwned(product)) return redirect(res, '/guide');
    return html(res, views.checkoutPage({ ...ctx, product }));
  }
  if (method === 'POST' && pathname === '/api/orders') {
    if (!config.tossEnabled) return json(res, { error: 'payments_disabled' }, 400);
    const body = await readBody(req);
    const product = getProduct(body.product);
    if (!product) return json(res, { error: 'unknown_product' }, 400);
    if (alreadyOwned(product)) return json(res, { error: 'already_purchased' }, 409);
    const order = createOrder(user, product.id);
    return json(res, {
      orderId: order.id,
      orderName: order.orderName,
      amount: order.amount,
      successUrl: `${config.baseUrl}/checkout/success`,
      failUrl: `${config.baseUrl}/checkout/fail`,
    });
  }
  if (method === 'POST' && pathname === '/checkout/dev') {
    if (!config.devPayments) return send(res, 404, 'Not found', 'text/plain');
    const product = getProduct((await readBody(req)).product);
    if (!product) return redirect(res, '/#pricing');
    if (!alreadyOwned(product)) completeDevOrder(user, product.id);
    return redirect(res, product.id === 'member' ? '/jobs' : '/guide?welcome=1');
  }
  if (method === 'GET' && pathname === '/checkout/success') {
    if (!config.tossEnabled) return send(res, 404, 'Not found', 'text/plain');
    const result = await confirmTossPayment(user, {
      paymentKey: url.searchParams.get('paymentKey'),
      orderId: url.searchParams.get('orderId'),
      amount: url.searchParams.get('amount'),
    });
    if (result.ok) return redirect(res, result.order.productId === 'member' ? '/jobs' : '/guide?welcome=1');
    const order = db.orders.find((o) => o.id === url.searchParams.get('orderId') && o.userId === user.id);
    return html(res, views.checkoutPage({ ...ctx, product: getProduct(order?.productId || 'member'), error: result.message }), 400);
  }
  if (method === 'GET' && pathname === '/checkout/fail') {
    const message = url.searchParams.get('message') || '결제가 취소되었거나 실패했습니다.';
    const order = db.orders.find((o) => o.id === url.searchParams.get('orderId') && o.userId === user.id);
    return html(res, views.checkoutPage({ ...ctx, product: getProduct(order?.productId || 'member'), error: message }), 400);
  }

  return html(res, views.messagePage({ ...ctx, title: '페이지를 찾을 수 없습니다', message: '요청하신 페이지가 존재하지 않습니다.' }), 404);
}

export async function safeHandle(req, res) {
  try {
    await handle(req, res);
  } catch (err) {
    console.error(err);
    if (!res.headersSent) send(res, err.status || 500, err.status === 413 ? 'Payload too large' : 'Internal Server Error', 'text/plain');
    else res.end();
  }
}
