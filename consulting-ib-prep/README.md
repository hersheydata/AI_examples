# RA Pass — a consulting/IB RA guide for non-target students (MVP)

A paid content site that turns the source write-up ("A non-SKY undergrad breaking into IB/consulting") into a free chapter → ebook → membership ladder.
It runs with no external dependencies on Node.js 20 or later.

```bash
cd consulting-ib-prep
npm start          # http://localhost:3000
npm test           # 12 integration tests
```

If no Toss keys are set, the checkout page shows a **"테스트 결제" (test payment) button** that grants access without a real charge. This button is never shown when `NODE_ENV=production`.

## Revenue structure

| Stage | Product | Price (env var) | Role |
|---|---|---|---|
| Free | Modules 1–2 + the intro of every paid module | ₩0 | Search/social traffic → sign-ups |
| One-time | Ebook (all 10 modules, yours to keep) | `EBOOK_PRICE_KRW` = 19,900 | First purchase |
| Recurring | Membership (30 days, includes the ebook + weekly job-posting curation) | `MEMBER_PRICE_KRW` = 9,900 | Recurring revenue |

- On the paywall the membership button is the primary option and the ebook button is secondary.
- Buying the membership again before it ends extends the expiry date.

## How to run it

- **Edit content:** `content/*.md`, with order, tier and summaries in `content/modules.json`.
  - `tier` is one of `free`, `ebook` or `member`.
  - Put `<!-- paywall -->` in a file to set where the free preview stops.
- **Weekly job curation:** edit `content/jobs.json`. Changes show up without a restart.
  - ⚠️ The current entries are **samples marked `[예시]`**. Replace them with real postings before launch. Postings come from two Naver cafes, 아이컨 (consulting) and KKB Finance (finance/IB internships): put the link to the original post in `url` and do not copy the post body. Each posting takes three tips (`fit`, `emphasize`, `watch`), and the one marked `preview: true` is shown to non-members as a free sample.
- **Ask the author (Q&A):** `/qna`. Members ask, ebook buyers and members read answers, everyone else sees public questions only.
  - Set `ADMIN_EMAILS` to the author's account email. Logged in as that account, `/qna` shows the questions waiting for an answer.
  - ⚠️ Sign-up has no email verification yet, so register the author account before launch. Otherwise someone else could sign up with that address.
- **Payments:** set `TOSS_CLIENT_KEY` and `TOSS_SECRET_KEY` (Toss Payments, payment window SDK v2).
  - The server checks that the order belongs to the logged-in user and that the amount matches, then calls the confirm API.
- **Business info and policies:** fill in the `BIZ_*` variables in `.env.example`.
  - Have the terms and refund policy in `/policies` reviewed by a lawyer.

## Structure

```
server.js            entry point
lib/app.js           routing, paywall, checkout flow
lib/auth.js          sign-up/login (scrypt, HttpOnly session cookie)
lib/payments.js      products, entitlements, Toss confirmation
lib/qna.js           ask-the-author questions and answers
lib/content.js       content/jobs loading, access checks
lib/views.js         HTML templates (landing, guide, jobs, checkout, account, policies)
lib/markdown.js      minimal markdown renderer (escapes HTML)
content/             original content (10 modules) + job curation
data/db.json         user/session/order storage (gitignored)
```
