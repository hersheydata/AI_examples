import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const port = Number(process.env.PORT || 3000);

export const config = {
  port,
  baseUrl: (process.env.BASE_URL || `http://localhost:${port}`).replace(/\/$/, ''),
  siteName: process.env.SITE_NAME || 'RA Pass',
  // 상품 사다리: 무료 챕터 → 전자책(1회 결제, 평생) → 멤버십(30일 단위, 공고 큐레이션 + 전자책 포함)
  products: {
    ebook: {
      id: 'ebook',
      name: process.env.EBOOK_NAME || 'Non-Target RA 합격 전자책 (평생 소장)',
      price: Number(process.env.EBOOK_PRICE_KRW || 19900),
    },
    member: {
      id: 'member',
      name: process.env.MEMBER_NAME || 'RA Pass 멤버십 30일',
      price: Number(process.env.MEMBER_PRICE_KRW || 9900),
      days: Number(process.env.MEMBER_DAYS || 30),
    },
  },
  tossClientKey: process.env.TOSS_CLIENT_KEY || '',
  tossSecretKey: process.env.TOSS_SECRET_KEY || '',
  dataFile: process.env.DATA_FILE || path.join(ROOT, 'data', 'db.json'),
  isProd: process.env.NODE_ENV === 'production',
  // 저자(관리자) 계정 이메일. 쉼표로 구분. 이 계정으로 로그인하면 Q&A 답변을 작성할 수 있다.
  adminEmails: (process.env.ADMIN_EMAILS || '').split(',').map((x) => x.trim().toLowerCase()).filter(Boolean),
  // 사업자 정보 (전자상거래법상 푸터 표시 의무) — 실제 값으로 교체하세요.
  business: {
    name: process.env.BIZ_NAME || '(상호명 입력)',
    owner: process.env.BIZ_OWNER || '(대표자명 입력)',
    regNo: process.env.BIZ_REG_NO || '(사업자등록번호 입력)',
    mailOrderNo: process.env.BIZ_MAIL_ORDER_NO || '(통신판매업 신고번호 입력)',
    email: process.env.BIZ_EMAIL || '(고객문의 이메일 입력)',
  },
};

// 토스페이먼츠 키가 없고 운영 환경이 아니면 "테스트 결제" 버튼으로 결제를 흉내 낸다.
config.tossEnabled = Boolean(config.tossClientKey && config.tossSecretKey);
config.devPayments = !config.tossEnabled && !config.isProd;
config.secureCookies = config.baseUrl.startsWith('https://');
