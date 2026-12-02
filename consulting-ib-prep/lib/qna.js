// 저자에게 질문하기(Q&A).
// - 질문 작성: 멤버십 회원
// - 답변 열람: 전자책 또는 멤버십 구매자 (비구매자는 공개 질문의 제목만)
// - 답변 작성: ADMIN_EMAILS에 등록된 저자 계정
import crypto from 'node:crypto';
import { db } from './db.js';
import { config } from './config.js';
import { findModule } from './content.js';

export const MAX_QUESTION = 1000;
export const MAX_ANSWER = 4000;
export const MAX_PENDING = 3;

export const isAdmin = (user) => Boolean(user) && config.adminEmails.includes(user.email);

export function askQuestion(user, { text, moduleSlug, isPublic }) {
  const body = String(text || '').trim();
  if (body.length < 10) return { ok: false, message: '질문을 10자 이상 적어 주세요.' };
  if (body.length > MAX_QUESTION) return { ok: false, message: `질문은 ${MAX_QUESTION}자까지 쓸 수 있습니다.` };
  const pending = db.questions.filter((q) => q.userId === user.id && !q.answer).length;
  if (pending >= MAX_PENDING) return { ok: false, message: `답변을 기다리는 질문이 ${MAX_PENDING}개 있습니다. 답변을 받은 뒤 다시 질문해 주세요.` };
  db.questions.push({
    id: `q_${crypto.randomBytes(8).toString('hex')}`,
    userId: user.id,
    moduleSlug: findModule(moduleSlug) ? moduleSlug : null,
    text: body,
    isPublic: Boolean(isPublic),
    createdAt: new Date().toISOString(),
    answer: null,
    answeredAt: null,
  });
  db.save();
  return { ok: true };
}

export function answerQuestion(id, answer) {
  const q = db.questions.find((x) => x.id === id);
  const body = String(answer || '').trim();
  if (!q) return { ok: false, message: '질문을 찾을 수 없습니다.' };
  if (!body) return { ok: false, message: '답변 내용을 적어 주세요.' };
  if (body.length > MAX_ANSWER) return { ok: false, message: `답변은 ${MAX_ANSWER}자까지 쓸 수 있습니다.` };
  q.answer = body;
  q.answeredAt = new Date().toISOString();
  db.save();
  return { ok: true };
}

// 화면에 보낼 데이터만 골라낸다. 열람 권한이 없으면 답변 본문을 아예 넣지 않는다.
export function qnaFor(user, ent) {
  const admin = isAdmin(user);
  const canReadAnswers = ent.ebook || admin;
  const newest = (a, b) => String(b.answeredAt || b.createdAt).localeCompare(String(a.answeredAt || a.createdAt));
  const shape = (q, withAnswer) => ({
    id: q.id,
    moduleSlug: q.moduleSlug,
    text: q.text,
    isPublic: q.isPublic,
    createdAt: q.createdAt,
    answered: Boolean(q.answer),
    answer: withAnswer ? q.answer : null,
    answeredAt: q.answeredAt,
  });
  return {
    admin,
    canAsk: ent.member,
    canReadAnswers,
    answered: db.questions.filter((q) => q.answer && q.isPublic).sort(newest).map((q) => shape(q, canReadAnswers)),
    mine: user ? db.questions.filter((q) => q.userId === user.id).sort(newest).map((q) => shape(q, true)) : [],
    pending: admin ? db.questions.filter((q) => !q.answer).sort((a, b) => a.createdAt.localeCompare(b.createdAt)).map((q) => shape(q, true)) : [],
  };
}
