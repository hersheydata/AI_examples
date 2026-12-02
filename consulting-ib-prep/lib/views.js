import { config } from './config.js';
import { escapeHtml as e } from './markdown.js';
import { canRead, modules, parts } from './content.js';

const { ebook: EBOOK, member: MEMBER } = config.products;
const won = (n) => `₩${Number(n).toLocaleString('ko-KR')}`;
const freeCount = modules.filter((m) => m.tier === 'free').length;
const fmtDate = (iso) => (iso ? iso.slice(0, 10).replace(/-/g, '.') : '');
const NO_ENT = { ebook: false, member: false, memberUntil: null };

export function layout({ title, body, user, ent = NO_ENT, description = '' }) {
  const pageTitle = title ? `${title} | ${config.siteName}` : `${config.siteName} — 컨설팅·IB 업계에 관심 있는 학생을 위한 RA 합격 가이드`;
  const nav = user
    ? `<a href="/guide">가이드</a>
       <a href="/jobs">이번 주 공고</a>
       <a href="/qna">Q&amp;A</a>
       <a href="/account">내 계정</a>
       ${ent.member ? '' : `<a class="btn btn-sm" href="/#pricing">업그레이드</a>`}
       <form method="post" action="/logout" class="inline"><button class="link">로그아웃</button></form>`
    : `<a href="/guide">가이드</a>
       <a href="/jobs">이번 주 공고</a>
       <a href="/qna">Q&amp;A</a>
       <a href="/login">로그인</a>
       <a class="btn btn-sm" href="/signup">무료로 시작</a>`;
  return `<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${e(pageTitle)}</title>
<meta name="description" content="${e(description || 'SKY, 인서울 아니어도 이력서 첫 줄은 Big4가 될 수 있습니다. 비SKY 휴학생이 1주일 만에 3곳 서류 통과, Big4 컨설팅 RA에 합격한 전 과정.')}">
<link rel="stylesheet" href="/static/styles.css">
</head>
<body>
<header class="site-header">
  <div class="container header-inner">
    <a class="logo" href="/">${e(config.siteName)}</a>
    <nav class="nav">${nav}</nav>
  </div>
</header>
<main>${body}</main>
<footer class="site-footer">
  <div class="container">
    <p class="footer-links"><a href="/policies#terms">이용약관</a> · <a href="/policies#privacy">개인정보처리방침</a> · <a href="/policies#refund">환불정책</a></p>
    <p class="biz">상호 ${e(config.business.name)} · 대표 ${e(config.business.owner)} · 사업자등록번호 ${e(config.business.regNo)} · 통신판매업 ${e(config.business.mailOrderNo)} · 문의 ${e(config.business.email)}</p>
    <p class="biz">© ${new Date().getFullYear()} ${e(config.siteName)}</p>
  </div>
</footer>
</body>
</html>`;
}

function badge(m, ent) {
  if (m.tier === 'free') return '<span class="badge badge-free">무료</span>';
  if (canRead(m, ent)) return `<span class="badge badge-open">${m.minutes}분</span>`;
  return `<span class="badge badge-lock">🔒 ${m.tier === 'member' ? '멤버십' : '전자책'}</span>`;
}

function curriculum(ent) {
  return parts.map((p) => {
    const items = modules.filter((m) => m.part === p.id).map((m) => `<li class="module-row">
        <a href="/guide/${m.slug}">
          <span class="num">${String(m.number).padStart(2, '0')}</span>
          <span class="module-text"><strong>${e(m.title)}</strong><small>${e(m.summary)}</small></span>
          ${badge(m, ent)}
        </a>
      </li>`).join('');
    return `<section class="part"><h3>${e(p.title)}</h3><ul class="module-list">${items}</ul></section>`;
  }).join('');
}

function checkoutHref(user, productId) {
  const target = `/checkout?product=${productId}`;
  return user ? target : `/signup?next=${encodeURIComponent(target)}`;
}

function pricingCards(user, ent) {
  return `
<div class="plans">
  <div class="plan">
    <p class="plan-name">무료</p>
    <p class="price">₩0</p>
    <ul class="checks">
      <li>무료 챕터 ${freeCount}개 전체</li>
      <li>모든 유료 챕터 도입부 미리보기</li>
      <li>매주 공고 1건 + 지원 팁 맛보기</li>
    </ul>
    <a class="btn btn-ghost btn-block" href="/guide/intro">무료 챕터 읽기</a>
  </div>
  <div class="plan">
    <p class="plan-name">전자책</p>
    <p class="price">${won(EBOOK.price)}<small> 1회</small></p>
    <ul class="checks">
      <li>전체 ${modules.length}개 모듈 평생 소장</li>
      <li>3개 회사 실전 면접 회고</li>
      <li>면접 질문 은행 & 답변 템플릿</li>
      <li>채용 채널·지원 전략 체크리스트</li>
      <li>저자 Q&amp;A 답변 열람</li>
    </ul>
    ${ent.ebook
      ? '<a class="btn btn-ghost btn-block" href="/guide">이용 중 · 가이드로</a>'
      : `<a class="btn btn-ghost btn-block" href="${checkoutHref(user, 'ebook')}">전자책 구매</a>`}
  </div>
  <div class="plan plan-featured">
    <p class="plan-tag">추천</p>
    <p class="plan-name">멤버십</p>
    <p class="price">${won(MEMBER.price)}<small> / ${MEMBER.days}일</small></p>
    <ul class="checks">
      <li><strong>전자책 전체 포함</strong></li>
      <li><strong>매주 RA·인턴 공고 + 공고별 지원 팁</strong></li>
      <li><strong>저자에게 직접 질문하기</strong></li>
      <li>멤버 전용 신규 케이스·콘텐츠</li>
      <li>기간 중 언제든 연장 가능</li>
    </ul>
    ${ent.member
      ? `<a class="btn btn-block" href="${checkoutHref(user, 'member')}">기간 연장 (~${fmtDate(ent.memberUntil)})</a>`
      : `<a class="btn btn-block" href="${checkoutHref(user, 'member')}">멤버십 시작하기</a>`}
  </div>
</div>`;
}

export function homePage({ user, ent }) {
  const body = `
<section class="hero">
  <div class="container">
    <p class="eyebrow">컨설팅 · IB 업계에 관심 있는 학생과 소통하기 위해 만든 사이트</p>
    <h1>SKY, 인서울 아니어도<br>이력서 첫 줄은 <span class="accent">Big4</span>가 될 수 있습니다</h1>
    <p class="lead">비SKY 휴학생이 단 1주일 동안 VC 부티크, 탑티어 HR 컨설팅펌, Big4 컨설팅 세 곳의 서류를 통과했고, Big4 컨설팅 RA에 최종 합격했습니다. 공고를 찾은 채널, 실제 면접 질문과 답변, 합격을 만든 마지막 한마디까지 전부 공개합니다.</p>
    <div class="cta-row">
      <a class="btn btn-lg" href="${ent.ebook ? '/guide' : '/guide/intro'}">${ent.ebook ? '가이드 이어 읽기' : '무료 챕터부터 읽기'}</a>
      ${ent.member ? '<a class="btn btn-lg btn-ghost" href="/jobs">이번 주 공고 보기</a>' : '<a class="btn btn-lg btn-ghost" href="#pricing">요금제 보기</a>'}
    </div>
    <ul class="stats">
      <li><strong>1주일</strong><span>3곳 서류 통과</span></li>
      <li><strong>${modules.length}개</strong><span>구조화된 모듈</span></li>
      <li><strong>20+</strong><span>실제 면접 질문</span></li>
      <li><strong>매주</strong><span>공고별 지원 팁</span></li>
    </ul>
  </div>
</section>

<section class="section why">
  <div class="container narrow">
    <h2>이 사이트를 만든 이유</h2>
    <blockquote class="quote">"컨설팅·IB 업계에 관심 있는 학생이 많아 여러 가지를 시도해 봤습니다. 그중 이 웹사이트가 그런 학생들과 소통하기에 가장 효과가 좋은 것 같습니다."<cite>— 저자</cite></blockquote>
    <p>학교도, 지역도 상관없습니다. 어느 대학에 다니든 같은 정보를 보고, 저자에게 직접 물어볼 수 있도록 만들었습니다.</p>
    <a class="btn btn-ghost" href="/qna">저자에게 질문하기</a>
  </div>
</section>

<section class="section alt">
  <div class="container narrow">
    <h2>이런 생각, 해본 적 있나요?</h2>
    <ul class="pain">
      <li>"SKY, 인서울 아니면 컨설팅·IB는 처음부터 무리 아닌가?"</li>
      <li>링크드인에 뜨는 동기의 <em>Research Assistant @ 외국계 컨설팅</em>이 부럽다.</li>
      <li>좋은 공고는 늘 마감된 뒤에야 알게 된다.</li>
      <li>케이스 책은 쌓이는데, 정작 지원서는 한 장도 못 냈다.</li>
    </ul>
  </div>
</section>

<section class="section">
  <div class="container narrow">
    <h2>학벌을 이기는 건 "경력 한 줄"입니다</h2>
    <blockquote class="quote">"다른 건 잘 모르겠고, 딜로이트에서 일한 적 있어서 한번 얘기해보고 싶었어요."<cite>— 탑티어 HR 컨설팅펌 면접관이 저자에게 직접 한 말</cite></blockquote>
    <div class="grid-3">
      <div class="card"><h4>RA는 학벌보다 실무</h4><p>RA는 제안서에 이름이 올라가는 인력이 아닙니다. 그래서 학교보다 관련 경력과 일 처리 능력을 봅니다.</p></div>
      <div class="card"><h4>스펙 경쟁 전에 정보 경쟁</h4><p>저자가 합격한 공고는 단 한 곳에만 올라왔습니다. 그 공고를 본 사람만 지원할 수 있었습니다.</p></div>
      <div class="card"><h4>타이밍이 경쟁률을 바꾼다</h4><p>9~12월, 휴학생에게 유리한 구간이 있습니다. 급하게 뽑는 공고라면 더욱 그렇습니다.</p></div>
    </div>
  </div>
</section>

<section class="section alt" id="curriculum">
  <div class="container narrow">
    <h2>커리큘럼</h2>
    <p class="muted">무료 모듈 ${freeCount}개와 모든 유료 모듈의 도입부는 가입 없이 읽을 수 있습니다.</p>
    ${curriculum(ent)}
  </div>
</section>

<section class="section">
  <div class="container narrow">
    <h2>저자의 여정</h2>
    <ol class="timeline">
      <li><strong>휴학 & 회계사 시험 낙방</strong><span>2017년부터 2년 반 휴학. 회계사 시험에 도전했지만 떨어졌습니다.</span></li>
      <li><strong>블록체인 스타트업</strong><span>엔지니어들과 확장성 소프트웨어 기획·리서치, 문서화. SI 프로젝트를 옆에서 경험.</span></li>
      <li><strong>Big4 회계법인 RA</strong><span>시니어를 도와 스타트업 펀드레이징 IM 작성과 마켓 리서치. 이 한 줄이 다음 서류를 열었습니다.</span></li>
      <li><strong>1주일, 3곳 면접</strong><span>VC 부티크와 HR 컨설팅펌은 탈락, Big4 컨설팅 RA는 최종 합격.</span></li>
    </ol>
  </div>
</section>

<section class="section alt" id="pricing">
  <div class="container">
    <h2 class="center">요금제</h2>
    <p class="muted center">전자책으로 방법을 배우고, 멤버십으로 매주 기회를 받으세요.</p>
    ${pricingCards(user, ent)}
  </div>
</section>

<section class="section">
  <div class="container narrow">
    <h2>자주 묻는 질문</h2>
    <details><summary>학벌이 안 좋아도 정말 도움이 되나요?</summary><p>RA는 제안서에 소개되는 인력이 아니기 때문에 학벌보다 관련 경력과 실무 능력이 중요합니다. 이 가이드는 저자가 그 점을 어떻게 활용했는지 실제 사례로 보여줍니다.</p></details>
    <details><summary>합격을 보장하나요?</summary><p>아니요. 이 가이드는 합격을 보장하지 않습니다. 저자도 "RA 몇 번 한다고 외국계 컨설팅 정규직으로 바로 이어지지는 않는다"고 분명히 말합니다. 대신 서류 통과율을 높이는 채널, 타이밍, 면접 답변 방식을 실제 경험 그대로 알려드립니다.</p></details>
    <details><summary>멤버십의 공고 큐레이션은 뭔가요?</summary><p>매주 컨설팅 RA, Big4, VC/PE 인턴 공고를 네이버 카페 「아이컨」과 「KKB Finance」에서 고른 뒤, 공고마다 누구에게 맞는지·무엇을 강조할지·무엇을 조심할지를 지원 팁으로 정리해 원문 링크와 함께 드립니다. 공고 원문은 각 카페에서 확인합니다. 멤버십에는 전자책 전체가 포함됩니다.</p></details>
    <details><summary>저자에게 질문할 수 있나요?</summary><p>멤버십 회원은 Q&amp;A에서 저자에게 직접 질문할 수 있습니다. 답변된 질문은 전자책 구매자도 읽을 수 있습니다. 답변 시점은 보장하지 않으며, 개인 맞춤 첨삭이 아니라 질문에 대한 답변입니다.</p></details>
    <details><summary>멤버십은 자동으로 결제되나요?</summary><p>현재는 ${MEMBER.days}일 이용권을 1회 결제하는 방식이며, 자동결제되지 않습니다. 기간이 끝나기 전에 언제든 연장할 수 있습니다.</p></details>
    <details><summary>환불이 가능한가요?</summary><p>결제 후 7일 이내이고 유료 콘텐츠를 열람하지 않았다면 전액 환불됩니다. 디지털 콘텐츠 특성상 열람 이후에는 환불이 제한됩니다.</p></details>
  </div>
</section>`;
  return layout({ body, user, ent });
}

export function guideIndexPage({ user, ent, welcome }) {
  const body = `
<section class="section">
  <div class="container narrow">
    ${welcome ? `<div class="flash flash-ok">🎉 결제가 완료되었습니다. 지금 바로 열람할 수 있습니다.</div>` : ''}
    <h1>가이드 목차</h1>
    <p class="muted">${ent.ebook ? '모든 모듈이 열려 있습니다. 순서대로 읽는 것을 추천합니다.' : `무료 모듈 ${freeCount}개를 먼저 읽어보세요. 유료 모듈은 도입부를 미리 볼 수 있습니다.`}</p>
    ${curriculum(ent)}
    ${ent.member ? '' : `<div class="upsell">
      <div><strong>📬 이번 주 RA·인턴 공고</strong><p>공고마다 무엇을 강조해 지원할지 알려 드립니다. 이번 주 1건은 무료로 볼 수 있습니다.</p></div>
      <a class="btn" href="/jobs">공고 보러 가기</a>
    </div>`}
  </div>
</section>`;
  return layout({ title: '가이드 목차', body, user, ent });
}

function paywallBox(user, mod, ent) {
  const memberBtn = `<a class="btn btn-lg" href="${checkoutHref(user, 'member')}">멤버십 ${won(MEMBER.price)} / ${MEMBER.days}일 · 공고별 지원 팁 포함</a>`;
  const ebookBtn = mod.tier === 'ebook' && !ent.ebook
    ? `<a class="btn btn-lg btn-ghost" href="${checkoutHref(user, 'ebook')}">전자책만 소장 ${won(EBOOK.price)}</a>` : '';
  return `
<div class="paywall">
  <div class="fade"></div>
  <div class="paywall-box">
    <h3>🔒 이어지는 내용은 ${mod.tier === 'member' ? '멤버십' : '구매 후'} 열람할 수 있습니다</h3>
    <p>${e(mod.summary)}</p>
    <div class="paywall-actions">${memberBtn}${ebookBtn}</div>
    ${user ? '' : `<p class="small muted">이미 구매하셨나요? <a href="/login?next=${encodeURIComponent(`/guide/${mod.slug}`)}">로그인</a></p>`}
  </div>
</div>`;
}

export function modulePage({ user, ent, mod, prev, next }) {
  const unlocked = canRead(mod, ent);
  const part = parts.find((p) => p.id === mod.part);
  const navLink = (m, label) => m
    ? `<a class="pager-link" href="/guide/${m.slug}"><small>${label}</small>${e(m.title)}${canRead(m, ent) ? '' : ' 🔒'}</a>`
    : '<span></span>';
  const body = `
<article class="section">
  <div class="container narrow">
    <p class="crumbs"><a href="/guide">목차</a> · ${e(part?.title || '')}</p>
    <h1 class="module-title"><span class="num">${String(mod.number).padStart(2, '0')}</span> ${e(mod.title)}</h1>
    <p class="muted">읽는 시간 약 ${mod.minutes}분 · ${badge(mod, ent)}</p>
    <div class="prose">${unlocked ? mod.fullHtml : mod.previewHtml}</div>
    ${unlocked ? '' : paywallBox(user, mod, ent)}
    ${unlocked ? `<div class="upsell"><div><strong>💬 이 모듈에서 궁금한 점이 있나요?</strong><p>저자에게 직접 물어보세요.</p></div><a class="btn btn-ghost" href="/qna?module=${mod.slug}">저자에게 질문하기</a></div>` : ''}
    <nav class="pager">${navLink(prev, '← 이전')}${navLink(next, '다음 →')}</nav>
  </div>
</article>`;
  return layout({ title: mod.title, body, user, ent, description: mod.summary });
}

const TIP_LABELS = [['fit', '이런 분께 맞아요'], ['emphasize', '이렇게 강조하세요'], ['watch', '주의할 점']];

function jobCard(j, { sample = false } = {}) {
  const tips = j.tips || (j.tip ? { emphasize: j.tip } : {});
  const rows = TIP_LABELS.filter(([k]) => tips[k]).map(([k, label]) => `<div><dt>${label}</dt><dd>${e(tips[k])}</dd></div>`).join('');
  return `
        <div class="job${sample ? ' job-sample' : ''}">
          <div class="job-head"><span class="badge ${sample ? 'badge-free' : 'badge-open'}">${sample ? '무료 공개 · ' : ''}${e(j.category)}</span><span class="muted small">마감 ${e(j.deadline || '-')} · 출처 ${e(j.channel || '-')}</span></div>
          <h3>${j.url && /^https?:\/\//.test(j.url) ? `<a href="${e(j.url)}" target="_blank" rel="noopener noreferrer">${e(j.title)}</a>` : e(j.title)}</h3>
          <p class="muted">${e(j.company)}</p>
          ${rows ? `<dl class="job-tips"><p class="job-tips-title">💡 지원 팁</p>${rows}</dl>` : ''}
        </div>`;
}

export function jobsPage({ user, ent, data }) {
  const jobs = data.jobs || [];
  let content;
  if (ent.member) {
    content = jobs.length
      ? `<div class="jobs">${jobs.map((j) => jobCard(j)).join('')}</div>`
      : '<p class="muted">이번 주 공고를 준비 중입니다.</p>';
  } else {
    // 비회원에게는 맛보기(preview) 1건만 보내고, 나머지는 개수와 흐림 처리된 자리표시만 보여준다.
    const sample = jobs.find((j) => j.preview);
    const lockedCount = jobs.length - (sample ? 1 : 0);
    const placeholders = Array.from({ length: Math.min(Math.max(lockedCount, 2), 5) }, () => `
        <div class="job job-locked" aria-hidden="true">
          <div class="job-head"><span class="badge badge-lock">██████</span></div>
          <h3>████████ ███ ██████</h3>
          <p class="muted">██████████</p>
        </div>`).join('');
    content = `
      ${sample ? `<div class="jobs">${jobCard(sample, { sample: true })}</div>` : ''}
      <div class="jobs-locked">
        <div class="jobs">${placeholders}</div>
        <div class="paywall-box overlay">
          <h3>🔒 나머지 공고 ${lockedCount}건과 지원 팁은 멤버 전용입니다</h3>
          <p>공고마다 누구에게 맞는지, 이력서에서 무엇을 강조할지, 무엇을 조심할지를 정리해 드립니다.</p>
          <a class="btn btn-lg" href="${checkoutHref(user, 'member')}">멤버십 ${won(MEMBER.price)} / ${MEMBER.days}일 시작</a>
          <p class="small muted">전자책 전체 포함</p>
        </div>
      </div>`;
  }
  const body = `
<section class="section">
  <div class="container narrow">
    <h1>이번 주 RA·인턴 공고</h1>
    <p class="muted">${data.weekOf ? `${fmtDate(data.weekOf)} 주 업데이트 · ` : ''}네이버 카페 「아이컨」·「KKB Finance」의 컨설팅 RA · Big4 · VC/PE 인턴 공고를 매주 골라, 공고별 지원 팁을 붙여 드립니다.</p>
    ${content}
  </div>
</section>`;
  return layout({ title: '이번 주 공고', body, user, ent });
}

function qCard(q, { showAnswer = true, answerForm = false, mine = false } = {}) {
  const mod = q.moduleSlug ? modules.find((m) => m.slug === q.moduleSlug) : null;
  const status = q.answered ? '<span class="badge badge-free">답변 완료</span>' : '<span class="badge badge-lock">답변 대기</span>';
  let answer = '';
  if (q.answered && showAnswer && q.answer) answer = `<div class="qa-answer"><p class="qa-label">저자 답변 · ${fmtDate(q.answeredAt)}</p><p>${e(q.answer)}</p></div>`;
  else if (q.answered && !showAnswer) answer = `<div class="qa-answer qa-locked"><p>🔒 답변은 전자책 또는 멤버십 구매 후 읽을 수 있습니다.</p></div>`;
  const form = answerForm ? `
          <form method="post" action="/qna/answer" class="form">
            <input type="hidden" name="id" value="${e(q.id)}">
            <label>답변<textarea name="answer" required maxlength="4000" rows="5"></textarea></label>
            <button class="btn">답변 등록</button>
          </form>` : '';
  return `
        <div class="qa">
          <div class="job-head">${status}<span class="muted small">${fmtDate(q.createdAt)}${mod ? ` · ${e(mod.title)}` : ''}${mine && !q.isPublic ? ' · 비공개' : ''}</span></div>
          <p class="qa-q">${e(q.text)}</p>
          ${answer}${form}
        </div>`;
}

export function qnaPage({ user, ent, qna, moduleSlug = '', error = '', draft = '', sent = false }) {
  const options = ['<option value="">특정 모듈과 무관한 질문</option>']
    .concat(modules.map((m) => `<option value="${m.slug}"${m.slug === moduleSlug ? ' selected' : ''}>${String(m.number).padStart(2, '0')}. ${e(m.title)}</option>`)).join('');
  const askArea = qna.canAsk ? `
    <form method="post" action="/qna" class="form qa-form">
      <label>어떤 내용에 대한 질문인가요?<select name="module">${options}</select></label>
      <label>질문<textarea name="text" required minlength="10" maxlength="1000" rows="5" placeholder="상황과 궁금한 점을 구체적으로 적어 주세요. 예: 인턴 경험이 스타트업 한 곳뿐인데, Big4 RA 지원 시 무엇을 강조해야 할까요?">${e(draft)}</textarea></label>
      <label class="check"><input type="checkbox" name="public" value="1" checked> <span>답변이 달리면 다른 구매자도 볼 수 있게 공개합니다. (이메일 등 개인정보는 표시되지 않습니다)</span></label>
      <button class="btn btn-lg">질문 보내기</button>
      <p class="small muted">답변을 기다리는 질문은 3개까지 둘 수 있습니다. 답변 시점은 보장하지 않습니다.</p>
    </form>` : `
    <div class="paywall-box">
      <h3>💬 저자에게 직접 질문하기는 멤버 전용입니다</h3>
      <p>내 상황에 맞는 지원 전략, 이력서에서 강조할 점, 면접 답변을 저자에게 직접 물어보세요.</p>
      <a class="btn btn-lg" href="${checkoutHref(user, 'member')}">멤버십 ${won(MEMBER.price)} / ${MEMBER.days}일 시작</a>
      <p class="small muted">전자책 전체 + 공고별 지원 팁 포함</p>
    </div>`;
  const pending = qna.admin ? `
    <h2>답변 대기 (${qna.pending.length})</h2>
    ${qna.pending.length ? `<div class="jobs">${qna.pending.map((q) => qCard(q, { answerForm: true, mine: true })).join('')}</div>` : '<p class="muted">답변을 기다리는 질문이 없습니다.</p>'}` : '';
  const mine = qna.mine.length ? `
    <h2>내 질문</h2>
    <div class="jobs">${qna.mine.map((q) => qCard(q, { mine: true })).join('')}</div>` : '';
  const answered = `
    <h2>답변된 질문</h2>
    ${qna.answered.length
      ? `<div class="jobs">${qna.answered.map((q) => qCard(q, { showAnswer: qna.canReadAnswers })).join('')}</div>`
      : '<p class="muted">아직 공개된 질문이 없습니다. 첫 질문을 남겨 보세요.</p>'}`;
  const body = `
<section class="section">
  <div class="container narrow qna">
    <h1>저자에게 질문하기</h1>
    <p class="muted">컨설팅·IB 업계에 관심 있는 학생과 소통하려고 만든 공간입니다. 비SKY 휴학생으로 Big4 컨설팅 RA에 합격한 저자가 직접 답합니다.</p>
    ${sent ? '<div class="flash flash-ok">질문을 보냈습니다. 답변이 달리면 이 페이지의 "내 질문"에서 확인할 수 있습니다.</div>' : ''}
    ${error ? `<div class="flash flash-err">${e(error)}</div>` : ''}
    ${pending}
    ${askArea}
    ${mine}
    ${answered}
  </div>
</section>`;
  return layout({ title: '저자에게 질문하기', body, user, ent });
}

export function authPage({ mode, error = '', email = '', next = '' }) {
  const isSignup = mode === 'signup';
  const body = `
<section class="section">
  <div class="container auth">
    <h1>${isSignup ? '무료 회원가입' : '로그인'}</h1>
    ${isSignup ? '<p class="muted">가입하면 무료 챕터와 모든 유료 챕터 도입부를 바로 읽을 수 있습니다.</p>' : ''}
    ${error ? `<div class="flash flash-err">${e(error)}</div>` : ''}
    <form method="post" action="/${mode}" class="form">
      <input type="hidden" name="next" value="${e(next)}">
      <label>이메일<input type="email" name="email" required autocomplete="email" value="${e(email)}"></label>
      <label>비밀번호<input type="password" name="password" required minlength="8" autocomplete="${isSignup ? 'new-password' : 'current-password'}"></label>
      ${isSignup ? `<label class="check"><input type="checkbox" name="agree" value="1" required> <span><a href="/policies#terms" target="_blank">이용약관</a> 및 <a href="/policies#privacy" target="_blank">개인정보처리방침</a>에 동의합니다. (필수)</span></label>
      <label class="check"><input type="checkbox" name="marketing" value="1"> <span>신규 공고·콘텐츠 소식을 이메일로 받겠습니다. (선택)</span></label>` : ''}
      <button class="btn btn-lg btn-block">${isSignup ? '가입하기' : '로그인'}</button>
    </form>
    <p class="muted small">${isSignup
      ? `이미 계정이 있나요? <a href="/login${next ? `?next=${encodeURIComponent(next)}` : ''}">로그인</a>`
      : `처음이신가요? <a href="/signup${next ? `?next=${encodeURIComponent(next)}` : ''}">회원가입</a>`}</p>
  </div>
</section>`;
  return layout({ title: isSignup ? '회원가입' : '로그인', body });
}

export function checkoutPage({ user, ent, product, error = '' }) {
  const payArea = config.tossEnabled
    ? `<button id="pay-btn" class="btn btn-lg btn-block"
         data-product="${e(product.id)}"
         data-client-key="${e(config.tossClientKey)}"
         data-customer-key="${e(user.id)}"
         data-customer-email="${e(user.email)}">${won(product.price)} 결제하기</button>
       <p id="pay-error" class="flash flash-err" hidden></p>
       <script src="https://js.tosspayments.com/v2/standard"></script>
       <script src="/static/checkout.js"></script>`
    : config.devPayments
      ? `<form method="post" action="/checkout/dev">
           <input type="hidden" name="product" value="${e(product.id)}">
           <button class="btn btn-lg btn-block">테스트 결제 완료하기 (개발 모드)</button>
         </form>
         <p class="small muted">TOSS_CLIENT_KEY / TOSS_SECRET_KEY가 설정되지 않아 개발용 테스트 결제가 표시됩니다. 운영 환경에서는 표시되지 않습니다.</p>`
      : `<div class="flash flash-err">결제 설정이 완료되지 않았습니다. 관리자에게 문의해 주세요.</div>`;
  const isMember = product.id === 'member';
  const switchLink = isMember
    ? (ent.ebook ? '' : `<p class="small muted">공고 큐레이션 없이 전자책만 원하시나요? <a href="/checkout?product=ebook">전자책 ${won(EBOOK.price)}</a></p>`)
    : `<p class="small muted">매주 공고 큐레이션까지 받으려면 <a href="/checkout?product=member">멤버십 ${won(MEMBER.price)} / ${MEMBER.days}일</a> (전자책 포함)</p>`;
  const body = `
<section class="section">
  <div class="container auth">
    <h1>결제하기</h1>
    ${error ? `<div class="flash flash-err">${e(error)}</div>` : ''}
    <div class="order-summary">
      <div><span>상품</span><strong>${e(product.name)}</strong></div>
      ${isMember ? `<div><span>이용 기간</span><strong>${ent.member ? `현재 만료일(${fmtDate(ent.memberUntil)})부터 ` : '결제일부터 '}${product.days}일</strong></div>` : '<div><span>이용 기간</span><strong>평생</strong></div>'}
      <div><span>구매자</span><strong>${e(user.email)}</strong></div>
      <div class="total"><span>결제 금액</span><strong>${won(product.price)}</strong></div>
    </div>
    ${payArea}
    ${switchLink}
    <p class="small muted">${isMember ? '멤버십은 자동결제되지 않습니다. ' : ''}결제 시 <a href="/policies#refund" target="_blank">환불정책</a>에 동의한 것으로 간주합니다. 디지털 콘텐츠 특성상 유료 콘텐츠 열람 후에는 청약철회가 제한됩니다.</p>
  </div>
</section>`;
  return layout({ title: '결제', body, user, ent });
}

export function messagePage({ user, ent, title, message, link = '/', linkLabel = '홈으로' }) {
  const body = `
<section class="section">
  <div class="container auth">
    <h1>${e(title)}</h1>
    <p>${e(message)}</p>
    <a class="btn" href="${e(link)}">${e(linkLabel)}</a>
  </div>
</section>`;
  return layout({ title, body, user, ent });
}

export function accountPage({ user, ent, orders }) {
  const statusLabel = { PAID: '결제완료', FAILED: '실패', REFUNDED: '환불' };
  const rows = orders.length
    ? orders.map((o) => `<tr><td>${e(fmtDate(o.createdAt))}</td><td>${e(o.orderName)}</td><td>${won(o.amount)}</td><td>${e(statusLabel[o.status] || o.status)}${o.method === 'DEV' ? ' (테스트)' : ''}</td></tr>`).join('')
    : '<tr><td colspan="4" class="muted">결제 내역이 없습니다.</td></tr>';
  const memberLine = ent.member
    ? `✅ 이용 중 (~${fmtDate(ent.memberUntil)}) · <a href="/checkout?product=member">연장하기</a>`
    : ent.memberUntil ? `만료됨 (${fmtDate(ent.memberUntil)}) · <a href="/checkout?product=member">다시 시작하기</a>` : `없음 · <a href="/checkout?product=member">시작하기</a>`;
  const body = `
<section class="section">
  <div class="container narrow">
    <h1>내 계정</h1>
    <div class="card">
      <p><strong>이메일</strong> ${e(user.email)}</p>
      <p><strong>전자책</strong> ${ent.ebook ? '✅ 열람 가능' : '없음 · <a href="/checkout?product=ebook">구매하기</a>'}</p>
      <p><strong>멤버십</strong> ${memberLine}</p>
    </div>
    <h3>결제 내역</h3>
    <div class="table-wrap"><table><thead><tr><th>일자</th><th>상품</th><th>금액</th><th>상태</th></tr></thead><tbody>${rows}</tbody></table></div>
    <p class="small muted">환불 문의: ${e(config.business.email)}</p>
  </div>
</section>`;
  return layout({ title: '내 계정', body, user, ent });
}

export function policiesPage({ user, ent }) {
  const body = `
<section class="section">
  <div class="container narrow prose">
    <h1>약관 및 정책</h1>
    <p class="muted">※ 아래는 MVP용 초안입니다. 서비스 오픈 전 반드시 법률 검토 후 실제 내용으로 교체하세요.</p>
    <h2 id="terms">이용약관</h2>
    <ul>
      <li>전자책(${e(EBOOK.name)}) 구매자는 전자책 모듈 전체를 기간 제한 없이 열람할 수 있습니다.</li>
      <li>멤버십(${e(MEMBER.name)}) 구매자는 결제일(또는 기존 만료일)부터 ${MEMBER.days}일간 전자책 전체와 멤버 전용 콘텐츠(공고 큐레이션 등)를 열람할 수 있습니다. 멤버십은 자동결제되지 않습니다.</li>
      <li>본 서비스는 취업·합격을 보장하지 않습니다.</li>
      <li>저자 Q&amp;A는 멤버십 회원이 질문할 수 있으며, 답변 시점과 답변 여부는 보장하지 않습니다. 공개에 동의한 질문과 답변은 다른 구매자에게 익명으로 표시됩니다.</li>
      <li>콘텐츠의 저작권은 운영자에게 있으며, 무단 복제·배포·공유(계정 공유 포함)를 금지합니다.</li>
    </ul>
    <h2 id="privacy">개인정보처리방침</h2>
    <ul>
      <li>수집 항목: 이메일, 비밀번호(암호화 저장), 마케팅 수신 동의 여부, 결제 내역(결제대행사 결제키 포함), Q&amp;A에 작성한 질문</li>
      <li>수집 목적: 회원 식별, 콘텐츠 제공, 결제 및 환불 처리, (동의 시) 신규 콘텐츠 안내</li>
      <li>보유 기간: 회원 탈퇴 시까지. 단, 전자상거래법에 따라 대금결제 기록은 5년간 보관합니다.</li>
      <li>결제 처리는 결제대행사(토스페이먼츠)에 위탁하며, 카드 정보는 본 서비스에 저장되지 않습니다.</li>
    </ul>
    <h2 id="refund">환불정책</h2>
    <ul>
      <li>결제일로부터 7일 이내이고 유료 콘텐츠를 한 번도 열람하지 않은 경우 전액 환불됩니다.</li>
      <li>디지털 콘텐츠 특성상 유료 콘텐츠를 열람한 이후에는 전자상거래법 제17조 제2항에 따라 청약철회가 제한됩니다.</li>
      <li>환불 요청: ${e(config.business.email)}</li>
    </ul>
  </div>
</section>`;
  return layout({ title: '약관 및 정책', body, user, ent });
}
