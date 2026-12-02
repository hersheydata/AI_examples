// 결제: 토스페이먼츠 결제창(v2 SDK) + 서버 승인(confirm) API.
// 흐름: (1) 서버에서 주문 생성 → (2) 브라우저에서 결제창 호출 → (3) successUrl로 돌아오면
//       서버가 주문 소유자/금액을 검증한 뒤 토스 승인 API 호출 → PAID 처리.
// 멤버십은 MVP 단계에서 "30일 이용권 1회 결제" 방식. 자동결제(빌링키)는 README의 다음 단계 참고.
import crypto from 'node:crypto';
import { db } from './db.js';
import { config } from './config.js';

const DAY = 86400_000;

export function getProduct(id) {
  return config.products[id] || null;
}

// 사용자 이용 권한 계산
export function entitlements(user) {
  if (!user) return { ebook: false, member: false, memberUntil: null };
  const now = Date.now();
  const paid = db.orders.filter((o) => o.userId === user.id && o.status === 'PAID');
  const memberUntil = paid
    .filter((o) => o.productId === 'member' && o.accessUntil)
    .reduce((max, o) => Math.max(max, Date.parse(o.accessUntil)), 0);
  const member = memberUntil > now;
  const ebook = member || paid.some((o) => o.productId === 'ebook');
  return { ebook, member, memberUntil: memberUntil ? new Date(memberUntil).toISOString() : null };
}

export function createOrder(user, productId, { method = 'TOSS' } = {}) {
  const product = getProduct(productId);
  if (!product) throw new Error(`Unknown product: ${productId}`);
  const order = {
    id: `ord_${crypto.randomBytes(12).toString('hex')}`,
    userId: user.id,
    productId: product.id,
    orderName: product.name,
    amount: product.price,
    status: 'PENDING',
    method,
    createdAt: new Date().toISOString(),
  };
  db.orders.push(order);
  db.save();
  return order;
}

export function findOrder(orderId) {
  return db.orders.find((o) => o.id === orderId);
}

export function markPaid(order, extra = {}) {
  const fields = { ...extra, status: 'PAID', paidAt: new Date().toISOString() };
  if (order.productId === 'member') {
    // 남은 기간이 있으면 그 뒤로 연장
    const user = { id: order.userId };
    const current = entitlements(user).memberUntil;
    const start = Math.max(Date.now(), current ? Date.parse(current) : 0);
    fields.accessUntil = new Date(start + config.products.member.days * DAY).toISOString();
  }
  Object.assign(order, fields);
  db.save();
}

// 개발 모드 전용: 실제 결제 없이 결제 완료 처리
export function completeDevOrder(user, productId) {
  if (!config.devPayments) throw new Error('Dev payments are disabled');
  const order = createOrder(user, productId, { method: 'DEV' });
  markPaid(order);
  return order;
}

export async function confirmTossPayment(user, { paymentKey, orderId, amount }) {
  const order = findOrder(orderId);
  if (!order || order.userId !== user.id) return { ok: false, message: '주문 정보를 찾을 수 없습니다.' };
  if (order.status === 'PAID') return { ok: true, order };
  if (order.status !== 'PENDING') return { ok: false, message: '이미 처리된 주문입니다.' };
  if (Number(amount) !== order.amount) return { ok: false, message: '결제 금액이 주문 금액과 일치하지 않습니다.' };
  if (!paymentKey) return { ok: false, message: '결제 키가 없습니다.' };

  const auth = Buffer.from(`${config.tossSecretKey}:`).toString('base64');
  let res, body;
  try {
    res = await fetch('https://api.tosspayments.com/v1/payments/confirm', {
      method: 'POST',
      headers: {
        Authorization: `Basic ${auth}`,
        'Content-Type': 'application/json',
        'Idempotency-Key': order.id,
      },
      body: JSON.stringify({ paymentKey, orderId: order.id, amount: order.amount }),
    });
    body = await res.json().catch(() => ({}));
  } catch {
    return { ok: false, message: '결제 승인 서버와 통신하지 못했습니다. 잠시 후 다시 시도해 주세요.' };
  }

  if (!res.ok || body.status !== 'DONE') {
    order.status = 'FAILED';
    order.failure = { code: body.code, message: body.message };
    db.save();
    return { ok: false, message: body.message || '결제 승인에 실패했습니다.' };
  }

  markPaid(order, { paymentKey, approvedAt: body.approvedAt, receiptUrl: body.receipt?.url });
  return { ok: true, order };
}
