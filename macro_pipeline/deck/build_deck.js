// Weekly Macro Tracker -> PowerPoint deck, in one of two house styles.
//   citi : investment-bank information memorandum conventions. Short descriptive title with a
//          one-line strapline, numbered sections and a contents page, dense zebra tables with a
//          navy header, negatives in red parentheses, footnotes directly under the exhibits.
//   bain : consulting due-diligence report conventions. Section tracker, sentence-style action
//          title, grey tables with horizontal rules, red-and-grey charts, one takeaway box per slide.
// Only the conventions are followed; no third-party name, logo or template is used.
//
// usage: node macro_pipeline/deck/build_deck.js <citi|bain> [dashboard.json] [out.pptx]
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const STYLE = (process.argv[2] || "citi").toLowerCase();
if (!["citi", "bain"].includes(STYLE)) throw new Error("style must be citi or bain");
const BANK = STYLE === "citi";
const DATA = process.argv[3] || path.join(ROOT, "data", "dashboard.json");
const d = JSON.parse(fs.readFileSync(DATA, "utf8"));
const AS_OF = d.meta[0].as_of;
const OUT = process.argv[4] || path.join(ROOT, "reports", "deck", `Weekly_Macro_Tracker_${AS_OF}_${BANK ? "Citi" : "Bain"}-style.pptx`);
const briefRows = d.brief || [];
const brief = (sec) => briefRows.filter((r) => r.section === sec).map((r) => r.text);

const THEME = BANK ? {
  name: "Macro Tracker Bank",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "1A1A1A", lt1: "FFFFFF", dk2: "0B2A4A", lt2: "EEF2F6",
    accent1: "0B2A4A", accent2: "1F6FB5", accent3: "C8102E", accent4: "7A8594",
    accent5: "9DC3E6", accent6: "B8860B", hlink: "1F6FB5", folHlink: "7A8594",
  },
} : {
  name: "Macro Tracker Consulting",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "1A1A1A", lt1: "FFFFFF", dk2: "2B2B2B", lt2: "F2F2F2",
    accent1: "CC0000", accent2: "5A5A5A", accent3: "1A1A1A", accent4: "7F7F7F",
    accent5: "BFBFBF", accent6: "A07D2C", hlink: "CC0000", folHlink: "7F7F7F",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = `Weekly Macro Tracker ${AS_OF}`;
const C = pres.SchemeColor;
const W = 13.33, MX = 0.5, CW = W - 2 * MX;

pres.defineSlideMaster({
  title: "COVER",
  background: { color: BANK ? HEX.dk2 : HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: MX, y: 2.3, w: 9.5, h: 1.5, fontSize: 40, bold: true, color: BANK ? C.background1 : C.accent1, align: "left", valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: MX, y: 4.0, w: 9.5, h: 1.2, fontSize: 18, color: BANK ? C.accent5 : C.text2, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: MX, y: BANK ? 0.58 : 0.62, w: CW, h: BANK ? 0.5 : 0.95, fontSize: 24, bold: true, color: C.text2, align: "left", valign: "top", margin: 0 }, text: "" } },
    { text: { text: `Weekly Macro Tracker  |  기준일 ${AS_OF}`, options: { x: MX, y: 7.08, w: 6, h: 0.25, fontSize: 10, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: 12.33, y: 7.08, w: 0.5, h: 0.25, fontSize: 10, color: C.accent4, align: "right" },
});

// ---------- formatting ----------
const num = (v, dg) => (v == null ? "n/a" : Number(v).toLocaleString("en-US", { minimumFractionDigits: dg, maximumFractionDigits: dg }));
// bank convention: negatives in parentheses; consulting convention: plain minus sign
const chg = (v, unit) => {
  if (v == null) return "n/a";
  const dg = unit === "bp" ? 0 : 2;
  const a = num(Math.abs(v), dg) + unit;
  if (v < 0) return BANK ? `(${a})` : `-${a}`;
  return v > 0 ? `+${a}` : a;
};
const K = Object.fromEntries(d.kpis.map((k) => [k.key, k]));
const val = (k) => num(k.value, k.digits) + (k.unit === "%" ? "%" : k.unit === "bp" ? "bp" : "");

// ---------- shared pieces ----------
let section = "";
let secNo = 0;
const SHORT = {
  "EXECUTIVE SUMMARY": "Executive Summary",
  "CROSS-ASSET SNAPSHOT": "Cross-Asset Performance Summary",
  "PRICE LEVEL": "Price Level: 미국·한국 물가 지표",
  "EMPLOYMENT": "Employment: 미국·한국 고용 지표",
  "EXCHANGE RATE": "Exchange Rate: 주요 통화 동향",
  "INTEREST RATE  |  POLICY PATH": "Interest Rate: 정책금리와 시장 내재 경로",
  "INTEREST RATE  |  YIELD CURVE": "Interest Rate: 미국채 수익률 곡선과 채권 ETF",
  "OIL": "Oil: WTI·Brent 가격 동향",
  "GOLD": "Gold: 금 vs 미국 채권 vs 달러인덱스",
  "WATCH LIST & DATA CAVEATS": "Key Considerations and Data Limitations",
};
function slide(tracker, title) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  secNo += 1;
  if (BANK) {
    s.addText(`${secNo}.  ${SHORT[tracker].split(":")[0]}`, { x: MX, y: 0.3, w: CW, h: 0.25, fontSize: 11, color: C.accent4, margin: 0, isTextBox: true, objectName: "Section label" });
    s.addText(SHORT[tracker], { placeholder: "title" });
  } else {
    s.addText(tracker, { x: MX, y: 0.32, w: CW, h: 0.25, fontSize: 11, bold: true, color: C.accent1, charSpacing: 1, margin: 0, isTextBox: true, objectName: "Tracker" });
    s.addText(title, { placeholder: "title" });
  }
  return s;
}
function takeaway(s, text) {
  if (BANK) { // strapline under the title
    s.addText(text, { x: MX, y: 1.1, w: CW, h: 0.4, fontSize: 14, color: C.accent2, valign: "top", margin: 0, isTextBox: true, objectName: "Strapline" });
    return;
  }
  s.addShape(pres.ShapeType.rect, { x: MX, y: 6.05, w: CW, h: 0.6, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "Takeaway box" });
  s.addText(text, { x: MX + 0.2, y: 6.05, w: CW - 0.4, h: 0.6, fontSize: 14, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true, objectName: "Takeaway" });
}
function source(s, note, src) {
  const runs = [];
  if (note) runs.push({ text: "Note: " + note, options: { breakLine: true } });
  runs.push({ text: "Source: " + src });
  s.addText(runs, { x: MX, y: BANK ? 6.15 : 6.7, w: CW, h: 0.36, fontSize: 10, color: C.accent4, valign: "top", margin: 0, isTextBox: true, objectName: "Source" });
}
function heading(s, text, x, y, w) {
  s.addText(text, { x, y, w, h: 0.3, fontSize: 14, bold: true, color: C.text2, margin: 0, isTextBox: true });
}
function bullets(s, items, x, y, w, h, size = 14) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 6 } })),
    { x, y, w, h, fontSize: size, color: C.text1, valign: "top", margin: 0, isTextBox: true });
}
function table(s, head, rows, x, y, w, colW, opts = {}) {
  const fs_ = opts.fontSize || 11;
  const al = (i) => (i === 0 || opts.left ? "left" : "right");
  const hd = head.map((t, i) => ({ text: t, options: { bold: true, color: BANK ? C.background1 : C.text1, fill: { color: BANK ? C.text2 : C.background2 }, align: al(i), fontSize: fs_ } }));
  const body = rows.map((r, ri) => r.map((cell, i) => {
    const t = String(cell);
    const neg = BANK && i > 0 && /^\(.*\)$/.test(t);
    return { text: t, options: { color: neg ? C.accent3 : C.text1, align: al(i), bold: i === 0, fontSize: fs_, fill: { color: BANK && ri % 2 ? C.background2 : C.background1 } } };
  }));
  const line = { type: "solid", pt: 0.5, color: BANK ? "D5DBE3" : "BFBFBF" }, none = { type: "none" };
  s.addTable([hd, ...body], { x, y, w, colW, rowH: opts.rowH || 0.3, border: BANK ? line : [line, none, line, none], margin: [0.03, 0.08, 0.03, 0.08], valign: "middle", objectName: opts.name || "Table" });
}
const chartBase = () => ({
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelFontSize: 10, valAxisLabelFontSize: 10, legendFontSize: 10,
  catAxisLabelColor: "5B6573", valAxisLabelColor: "5B6573", legendColor: "5B6573",
  valGridLine: { color: "E3E7EC", size: 0.5 }, catGridLine: { style: "none" },
  showTitle: true, titleFontSize: 12, titleColor: HEX.dk2,
});
// weekly-sampled history, aligned on the first key's dates
function hist(keys, rebase) {
  const by = {};
  for (const h of d.history) (by[h.key] = by[h.key] || new Map()).set(h.date, h.value);
  const dates = [...by[keys[0]].keys()].sort().filter((dt) => keys.every((k) => by[k].has(dt)));
  const pick = dates.filter((_, i) => (dates.length - 1 - i) % 5 === 0);
  // label only the first sample of each month so the axis stays readable
  const labels = pick.map((dt, i) => (i === 0 || dt.slice(0, 7) !== pick[i - 1].slice(0, 7) ? dt.slice(2, 7).replace("-", "/") : ""));
  return keys.map((k) => {
    const base = by[k].get(pick[0]);
    return { labels, values: pick.map((dt) => (rebase ? +(by[k].get(dt) / base * 100).toFixed(1) : by[k].get(dt))) };
  });
}
function lineChart(s, title, series, x, y, w, h, colors, extra = {}) {
  s.addChart(pres.charts.LINE, series, Object.assign(chartBase(), {
    x, y, w, h, title, chartColors: colors, lineSize: 2, lineDataSymbol: "none",
    showLegend: series.length > 1, legendPos: "b", catAxisLabelRotate: 0, valAxisLabelFormatCode: "#,##0.0",
  }, extra));
}
const assetRow = (k) => [k.label, val(k), chg(k.chg_1d, k.chg_unit), chg(k.chg_1w, k.chg_unit), chg(k.chg_1m, k.chg_unit), chg(k.chg_ytd, k.chg_unit), chg(k.chg_1y, k.chg_unit)];
const ASSET_HEAD = ["자산", "종가", "1D", "1W", "1M", "YTD", "1Y"];
const macroRows = (sec) => d.macro.filter((m) => m.section === sec).map((m) => {
  const u = m.unit, f = (v) => (v == null ? "n/a" : num(v, m.digits) + u);
  return [m.indicator, f(m.us_value), m.us_period || "-", f(m.us_prev), f(m.kr_value), m.kr_period || "-", f(m.kr_prev)];
});
const MACRO_HEAD = ["지표", "미국", "기준월", "직전", "한국", "기준월", "직전"];
const SRC_MKT = "Yahoo Finance 일별 종가, U.S. Treasury Daily Par Yield Curve";

// ================= 1. Cover =================
pres.addSection({ title: "Summary" });
section = "Summary";
{
  const s = pres.addSlide({ masterName: "COVER", sectionTitle: section });
  s.addText("Weekly Macro Tracker", { placeholder: "title" });
  s.addText([{ text: "Major Macro Assets Breakdown (US, Korea)", options: { breakLine: true } }, { text: `기준일 ${AS_OF}` }], { placeholder: "body" });
  s.addText("Price Level  |  Employment  |  Exchange Rate  |  Interest Rate  |  Oil  |  Gold", { x: MX, y: 6.6, w: 12, h: 0.3, fontSize: 12, color: BANK ? C.accent5 : C.accent4, margin: 0, isTextBox: true });
}

if (BANK) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText("Table of Contents", { placeholder: "title" });
  const toc = [["1", "Executive Summary"], ["2", "Cross-Asset Performance Summary"], ["3", "Price Level"], ["4", "Employment"], ["5", "Exchange Rate"], ["6-7", "Interest Rate"], ["8", "Oil"], ["9", "Gold"], ["10", "Key Considerations and Data Limitations"]];
  s.addTable(toc.map((r) => [{ text: r[0], options: { bold: true, color: C.accent2, align: "left" } }, { text: r[1], options: { color: C.text1, align: "left" } }]),
    { x: MX, y: 1.6, w: 8, colW: [1.0, 7.0], rowH: 0.48, fontSize: 16, border: [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: "D5DBE3" }, { type: "none" }], valign: "middle", objectName: "Contents" });
}

// ================= 2. Executive summary =================
{
  const s = slide("EXECUTIVE SUMMARY", "고용은 꺾였지만 시장은 추가 긴축을 가격에 반영하고 있고, 원화는 달러 강세 속에서도 2년여 만의 강세를 보였다");
  heading(s, "Key takeaways", MX, 1.75, 7.2);
  const top = brief("top").slice(0, 5);
  s.addText(top.map((t, i) => ({ text: t, options: { bullet: { type: "number" }, breakLine: i < top.length - 1, paraSpaceAfter: 8 } })),
    { x: MX, y: 2.1, w: 7.2, h: 3.8, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  heading(s, "Market snapshot", 8.1, 1.75, 4.73);
  const pol = Object.fromEntries(d.policy.map((p) => [p.area, p]));
  const rows = ["usdkrw", "dxy", "ust_1y", "ust_10y", "wti", "gold"].map((k) => [K[k].label.replace(" 선물 ($/bbl)", "").replace(" 선물 ($/oz)", ""), val(K[k]), chg(K[k].chg_1w, K[k].chg_unit), chg(K[k].chg_ytd, K[k].chg_unit)]);
  rows.push(["미국 기준금리", num(pol.US.rate, 3) + "%", "-", "-"], ["한국 기준금리", num(pol.KR.rate, 2) + "%", "-", "-"]);
  table(s, ["지표", "최신", "1W", "YTD"], rows, 8.1, 2.1, 4.73, [1.9, 0.95, 0.94, 0.94], { rowH: 0.36 });
  takeaway(s, "이번 주 관전 포인트: FOMC 결정과 점도표, 그리고 고용 둔화가 긴축 경로 가격을 되돌리는지 여부");
  source(s, "요약 문장은 수집된 뉴스 헤드라인을 근거로 작성. 한국 기준금리는 BIS 집계 기준(3.00%)이며 헤드라인은 3.25% 인상을 보도.", SRC_MKT + ", BIS, Google News");
}

// ================= 3. Cross-asset =================
{
  const s = slide("CROSS-ASSET SNAPSHOT", "연초 이후 유가가 40% 넘게 오르고 금리가 전 구간에서 상승한 반면, 금과 장기채는 두 자릿수 안팎의 손실을 냈다");
  const keys = ["usdkrw", "dxy", "usdjpy", "eurusd", "wti", "brent", "gold", "shy", "ief", "tlt", "ust_1y", "ust_10y", "spread_10y_2y"];
  table(s, ASSET_HEAD, keys.map((k) => assetRow(K[k])), MX, 1.75, 7.6, [2.6, 0.9, 0.8, 0.8, 0.8, 0.85, 0.85], { rowH: 0.295 });
  const bar = ["wti", "brent", "dxy", "shy", "ief", "tlt", "usdkrw", "gold"].map((k) => K[k]).sort((a, b) => b.chg_ytd - a.chg_ytd);
  s.addChart(pres.charts.BAR, [{ name: "YTD", labels: bar.map((k) => k.key.toUpperCase().replace("USDKRW", "USD/KRW")), values: bar.map((k) => k.chg_ytd) }], Object.assign(chartBase(), {
    x: 8.4, y: 1.7, w: 4.43, h: 4.2, barDir: "bar", title: "YTD 수익률 (%)", chartColors: [BANK ? HEX.accent2 : HEX.accent1], showLegend: false,
    showValue: true, dataLabelFormatCode: "0.0", dataLabelFontSize: 10, dataLabelColor: "1A1A1A", dataLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisLabelFormatCode: "0",
  }));
  takeaway(s, "원자재(유가) 강세 + 금리 상승 + 달러 강세 조합: 듀레이션과 금에 불리했던 한 해");
  source(s, "금리와 스프레드의 변화는 bp, 그 외는 %. 음수는 괄호로 표기. ETF는 배당 재투자 총수익 기준.", SRC_MKT);
}

// ================= 4. Price level =================
pres.addSection({ title: "Macro" });
section = "Macro";
{
  const kr = d.macro.find((m) => m.indicator === "CPI (YoY)"), krc = d.macro.find((m) => m.indicator === "Core CPI (YoY)"), ppi = d.macro.find((m) => m.indicator === "PPI (YoY)");
  const s = slide("PRICE LEVEL", `한국 물가는 ${num(kr.kr_value, 1)}%로 둔화했지만 근원이 헤드라인을 웃돌고, 미국은 생산자물가가 ${num(ppi.us_value, 1)}%로 높다`);
  table(s, MACRO_HEAD, macroRows("price"), MX, 1.75, 7.6, [2.6, 0.85, 0.85, 0.8, 0.85, 0.85, 0.8], { rowH: 0.36 });
  heading(s, "주요 내용", MX, 4.1, 7.6);
  bullets(s, [
    `한국 CPI ${num(kr.kr_value, 2)}%(직전 ${num(kr.kr_prev, 2)}%), 근원 ${num(krc.kr_value, 2)}%(직전 ${num(krc.kr_prev, 2)}%)로 근원이 헤드라인을 역전`,
    `미국 PPI ${num(ppi.us_value, 2)}%(직전 ${num(ppi.us_prev, 2)}%): 생산자 단계 압력의 소비자물가 전가 여부가 관건`,
    "미국 CPI YoY는 전년 동월 지수 미발표로 산출 불가",
  ], MX, 4.45, 7.6, 1.5);
  s.addChart(pres.charts.BAR, [
    { name: "직전", labels: ["한국 CPI", "한국 Core CPI", "미국 PPI"], values: [kr.kr_prev, krc.kr_prev, ppi.us_prev] },
    { name: "최신", labels: ["한국 CPI", "한국 Core CPI", "미국 PPI"], values: [kr.kr_value, krc.kr_value, ppi.us_value] },
  ], Object.assign(chartBase(), { x: 8.4, y: 1.7, w: 4.43, h: 4.2, barDir: "col", title: "YoY 상승률: 직전 vs 최신 (%)", chartColors: [HEX.accent5, HEX.accent1], showLegend: true, legendPos: "b",
    showValue: true, dataLabelFormatCode: "0.00", dataLabelFontSize: 10, dataLabelColor: "1A1A1A", dataLabelFontFace: "+mn-lt", valAxisLabelFormatCode: "0.0" }));
  takeaway(s, "헤드라인 둔화보다 근원·생산자물가의 끈적임이 중앙은행의 긴축 유지 논리를 뒷받침");
  source(s, "한국 PPI는 무료 API 미제공. 한국 지표는 OECD 반영 기준으로 공식 발표보다 2~4주 늦을 수 있음. 미국 지표는 BLS 호출 한도로 12/06 수집값.", "BLS, OECD Data Explorer");
}

// ================= 5. Employment =================
{
  const g = (n) => d.macro.find((m) => m.indicator.startsWith(n));
  const nfp = g("비농업"), ur = g("실업률"), wage = g("시간당");
  const s = slide("EMPLOYMENT", `미국 비농업 고용이 ${num(nfp.us_value, 0)}천명으로 감소 전환했지만, 실업률은 ${num(ur.us_value, 1)}%로 오히려 내려 신호가 엇갈린다`);
  const stats = [
    [num(nfp.us_value, 0) + "천명", "미국 비농업 고용 증감", `직전 +${num(nfp.us_prev, 0)}천명`],
    [num(ur.us_value, 1) + "%", "미국 실업률", `직전 ${num(ur.us_prev, 1)}%`],
    [num(wage.us_value, 2) + "%", "미국 시간당 임금 YoY", `직전 ${num(wage.us_prev, 2)}%`],
    [num(ur.kr_value, 1) + "%", "한국 실업률", `직전 ${num(ur.kr_prev, 1)}%`],
  ];
  const cw = (CW - 3 * 0.3) / 4;
  stats.forEach((st, i) => {
    const x = MX + i * (cw + 0.3);
    s.addShape(pres.ShapeType.rect, { x, y: 1.75, w: cw, h: 1.6, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: `Stat card ${i + 1}` });
    s.addText(st[0], { x: x + 0.2, y: 1.85, w: cw - 0.4, h: 0.7, fontSize: 32, bold: true, color: i === 0 ? C.accent3 : C.text2, margin: 0, isTextBox: true });
    s.addText([{ text: st[1], options: { bold: true, breakLine: true } }, { text: st[2], options: { color: C.accent4 } }], { x: x + 0.2, y: 2.55, w: cw - 0.4, h: 0.7, fontSize: 12, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  });
  table(s, MACRO_HEAD, macroRows("employment"), MX, 3.65, 7.6, [2.6, 0.85, 0.85, 0.8, 0.85, 0.85, 0.8], { rowH: 0.36 });
  heading(s, "주요 내용", 8.4, 3.65, 4.43);
  bullets(s, brief("employment").slice(0, 2).concat(["한국 고용률(15~64세)은 70%대 초반으로 안정적"]), 8.4, 4.0, 4.43, 1.95, 14);
  takeaway(s, "고용 증가는 멈췄지만 해고는 드물다: 연준이 긴축을 멈출 근거로 보기에는 아직 부족");
  source(s, "미국 지표는 BLS 호출 한도로 12/06 수집값. 신규 실업수당 청구 건수는 헤드라인 인용.", "BLS, OECD Data Explorer, Google News");
}

// ================= 6. FX =================
pres.addSection({ title: "Markets" });
section = "Markets";
{
  const u = K.usdkrw, x = K.dxy;
  const s = slide("EXCHANGE RATE", `달러인덱스가 연초 대비 ${num(x.chg_ytd, 1)}% 올랐는데도 원/달러는 ${num(Math.abs(u.chg_ytd), 1)}% 내려, 원화 강세는 원화 고유 요인이 이끌고 있다`);
  const [h1] = hist(["usdkrw"]), [h2] = hist(["dxy"]);
  lineChart(s, "USD/KRW (최근 1년, 주간)", [{ name: "USD/KRW", ...h1 }], MX, 1.7, 4.0, 2.75, [HEX.accent1], { valAxisLabelFormatCode: "#,##0" });
  lineChart(s, "달러인덱스 DXY (최근 1년, 주간)", [{ name: "DXY", ...h2 }], 4.6, 1.7, 4.0, 2.75, [BANK ? HEX.accent2 : HEX.accent2], { valAxisLabelFormatCode: "0" });
  table(s, ASSET_HEAD, ["usdkrw", "dxy", "usdjpy", "eurusd"].map((k) => assetRow(K[k])), MX, 4.55, 8.1, [2.3, 1.0, 0.9, 0.95, 0.95, 1.0, 1.0], { rowH: 0.28 });
  heading(s, "주요 내용", 8.9, 1.75, 3.93);
  bullets(s, [
    `USD/KRW ${val(u)}: 1W ${chg(u.chg_1w, "%")}, 1Y ${chg(u.chg_1y, "%")}`,
    ...brief("fx").slice(0, 2),
    `USD/JPY ${val(K.usdjpy)}로 엔화 약세 지속`,
  ], 8.9, 2.1, 3.93, 3.8, 13);
  takeaway(s, "달러 강세 국면의 원화 강세: 한미 금리차 축소 기대와 한국 고유 수급이 설명 변수");
  source(s, "차트는 주간 간격으로 표본 추출한 일별 종가. 음수는 괄호로 표기.", "Yahoo Finance, Google News");
}

// ================= 7. Rates I =================
{
  const pol = Object.fromEntries(d.policy.map((p) => [p.area, p]));
  const f = d.futures, f0 = f[0], fm = f.find((r) => r.contract === "2027-03") || f[3], fl = f[f.length - 1];
  const s = slide("INTEREST RATE  |  POLICY PATH", `연방기금선물은 ${fl.contract.slice(0, 4)}년 ${Number(fl.contract.slice(5))}월까지 현 기준금리 대비 +${num(fl.vs_policy_bp, 0)}bp, 약 세 차례 인상을 가격에 반영하고 있다`);
  s.addChart(pres.charts.LINE, [
    { name: "현재", labels: f.map((r) => r.contract.slice(2).replace("-", "/")), values: f.map((r) => r.implied) },
    { name: "1주 전", labels: f.map((r) => r.contract.slice(2).replace("-", "/")), values: f.map((r) => r.implied_1w) },
    { name: "현 기준금리", labels: f.map((r) => r.contract.slice(2).replace("-", "/")), values: f.map(() => pol.US.rate) },
  ], Object.assign(chartBase(), { x: MX, y: 1.7, w: 6.4, h: 4.2, title: "연방기금선물 내재금리 (%, 계약월별)", chartColors: [HEX.accent1, HEX.accent5, HEX.accent3], lineSize: 2, lineDataSymbol: "circle", lineDataSymbolSize: 5,
    showLegend: true, legendPos: "b", valAxisMinVal: 3.75, valAxisMaxVal: 4.75, valAxisMajorUnit: 0.25, valAxisLabelFormatCode: "0.00" }));
  table(s, ["정책금리", "현재", "최근 변경", "직전"], d.policy.map((p) => [p.area === "US" ? "미국 (FF 중간값)" : "한국 (기준금리)", num(p.rate, p.area === "US" ? 3 : 2) + "%", p.last_change, num(p.prev_rate, p.area === "US" ? 3 : 2) + "%"]), 7.2, 1.75, 5.63, [2.0, 1.1, 1.43, 1.1], { rowH: 0.34 });
  table(s, ["계약월", "내재금리", "1주 전", "기준금리 대비"], [f0, fm, fl].map((r) => [r.contract, num(r.implied, 3) + "%", num(r.implied_1w, 3) + "%", chg(r.vs_policy_bp, "bp")]), 7.2, 2.95, 5.63, [2.0, 1.1, 1.43, 1.1], { rowH: 0.34 });
  bullets(s, brief("rates").slice(0, 2), 7.2, 4.45, 5.63, 1.5, 13);
  takeaway(s, `12월물 내재금리 ${num(f0.implied, 2)}%(+${num(f0.vs_policy_bp, 0)}bp): 이번 FOMC 25bp 인상은 대부분 가격에 반영`);
  source(s, "내재금리 = 100 - 30일 연방기금선물 가격. +25bp는 약 1회 인상에 해당. 한국 기준금리는 BIS 집계가 늦어 3.00%로 표시되며 헤드라인은 3.25%를 보도.", "Yahoo Finance (연방기금선물), BIS, Google News");
}

// ================= 8. Rates II =================
{
  const c = d.curve, t10 = K.ust_10y, sp = K.spread_10y_2y;
  const s = slide("INTEREST RATE  |  YIELD CURVE", `미국채 수익률 곡선은 한 달 새 전 구간에서 올라 10년물이 ${val(t10)}에 도달했고, 장기채 ETF는 연초 이후 손실 구간이다`);
  s.addChart(pres.charts.LINE, [
    { name: "현재", labels: c.map((r) => r.tenor), values: c.map((r) => r.yield) },
    { name: "1주 전", labels: c.map((r) => r.tenor), values: c.map((r) => r.yield_1w) },
    { name: "1개월 전", labels: c.map((r) => r.tenor), values: c.map((r) => r.yield_1m) },
  ], Object.assign(chartBase(), { x: MX, y: 1.7, w: 5.2, h: 4.2, title: "미국채 수익률 곡선 (%)", chartColors: [HEX.accent1, HEX.accent2, HEX.accent5], lineSize: 2, lineDataSymbol: "circle", lineDataSymbolSize: 5,
    showLegend: true, legendPos: "b", valAxisMinVal: 4.0, valAxisMaxVal: 5.5, valAxisMajorUnit: 0.25, valAxisLabelFormatCode: "0.00" }));
  table(s, ["미국채", "수익률", "1D", "1W", "1M", "YTD", "1Y"], ["ust_3m", "ust_1y", "ust_2y", "ust_5y", "ust_10y", "ust_30y", "spread_10y_2y"].map((k) => assetRow(K[k])), 6.0, 1.75, 6.83, [1.83, 0.9, 0.7, 0.8, 0.8, 0.9, 0.9], { rowH: 0.29 });
  table(s, ["채권 ETF (총수익)", "종가", "1D", "1W", "1M", "YTD", "1Y"], ["shy", "ief", "tlt"].map((k) => { const r = assetRow(K[k]); r[0] = k.toUpperCase() + (k === "shy" ? " (1-3Y)" : k === "ief" ? " (7-10Y)" : " (20Y+)"); return r; }), 6.0, 4.4, 6.83, [1.83, 0.9, 0.7, 0.8, 0.8, 0.9, 0.9], { rowH: 0.29 });
  takeaway(s, `10Y-2Y 스프레드 ${val(sp)}(YTD ${chg(sp.chg_ytd, "bp")}): 단기 금리가 더 빠르게 올라 곡선이 평탄해지는 중`);
  source(s, "수익률 변화는 bp, ETF는 %. 음수는 괄호로 표기.", SRC_MKT);
}

// ================= 9. Oil =================
{
  const w = K.wti, b = K.brent;
  const s = slide("OIL", `WTI는 한 달 새 ${num(Math.abs(w.chg_1m), 1)}% 내려 ${val(w)}달러지만, 연초 대비로는 여전히 ${num(w.chg_ytd, 0)}% 높은 수준이다`);
  const [hw, hb] = hist(["wti", "brent"]);
  lineChart(s, "WTI · Brent 선물 ($/bbl, 최근 1년, 주간)", [{ name: "WTI", ...hw }, { name: "Brent", ...hb }], MX, 1.7, 7.4, 3.2, [HEX.accent1, HEX.accent2], { valAxisLabelFormatCode: "0", valAxisMinVal: 40 });
  table(s, ASSET_HEAD, [assetRow(w), assetRow(b)], MX, 5.05, 7.4, [2.3, 0.9, 0.8, 0.8, 0.85, 0.85, 0.9], { rowH: 0.29 });
  heading(s, "주요 내용", 8.2, 1.75, 4.63);
  bullets(s, brief("oil").slice(0, 2).concat([`Brent ${val(b)}달러, 1W ${chg(b.chg_1w, "%")}`]), 8.2, 2.1, 4.63, 3.8, 14);
  takeaway(s, "지정학 프리미엄보다 공급 과잉·재고 우려가 우세: 유가 반락은 물가 경로에 우호적");
  source(s, "차트는 주간 간격으로 표본 추출한 일별 종가. 음수는 괄호로 표기.", "Yahoo Finance, Google News");
}

// ================= 10. Gold =================
{
  const g = K.gold;
  const s = slide("GOLD", `금은 주간 ${chg(g.chg_1w, "%")} 반등했지만 연초 대비 ${num(Math.abs(g.chg_ytd), 1)}% 낮아, 올해는 달러에도 미국 국채에도 뒤처졌다`);
  const keys = ["gold", "tlt", "ief", "dxy"], names = ["금", "TLT (20Y+ 국채)", "IEF (7-10Y 국채)", "달러인덱스"];
  const hs = hist(keys, true);
  lineChart(s, "Rebase 100: 금 vs 미국 채권 vs 달러인덱스 (1년 전 = 100)", hs.map((h, i) => ({ name: names[i], ...h })), MX, 1.7, 7.4, 4.2, [HEX.accent6, HEX.accent1, HEX.accent2, HEX.accent3], { valAxisLabelFormatCode: "0", valAxisMinVal: 70, valAxisMaxVal: 130, valAxisMajorUnit: 10 });
  table(s, ["자산", "1년 전=100", "1W", "YTD"], keys.map((k, i) => [names[i], num(hs[i].values[hs[i].values.length - 1], 1), chg(K[k].chg_1w, "%"), chg(K[k].chg_ytd, "%")]), 8.2, 1.75, 4.63, [1.93, 1.1, 0.8, 0.8], { rowH: 0.34 });
  bullets(s, [`금 선물 ${val(g)}달러: 1M ${chg(g.chg_1m, "%")}, 1Y ${chg(g.chg_1y, "%")}`, ...brief("gold").slice(0, 2)], 8.2, 3.7, 4.63, 2.2, 13);
  takeaway(s, "실질금리 상승과 달러 강세가 이어지는 한 금의 상대 성과 회복은 제한적");
  source(s, "Rebase는 주간 표본의 첫 관측일을 100으로 환산. ETF는 배당 재투자 총수익 기준.", "Yahoo Finance, Google News");
}

// ================= 11. Watch list & caveats =================
pres.addSection({ title: "Appendix" });
section = "Appendix";
{
  const s = slide("WATCH LIST & DATA CAVEATS", "다음 주 판단은 FOMC 이후 긴축 경로 가격, 원화 강세 지속 여부, 유가 반락의 물가 전이 세 가지에 달려 있다");
  heading(s, "관전 포인트", MX, 1.75, 5.9);
  const pts = [
    ["1", "긴축 경로", "FOMC 결정 이후 연방기금선물 내재금리(현 +80bp)가 고용 둔화를 반영해 낮아지는지"],
    ["2", "원화", "달러인덱스 105선 부근에서 USD/KRW 1,310원대가 유지되는지"],
    ["3", "유가와 물가", "WTI 80달러 초반 반락이 생산자물가(6.5%)와 근원물가에 전이되는지"],
  ];
  pts.forEach((p, i) => {
    const y = 2.15 + i * 1.25;
    s.addShape(pres.ShapeType.ellipse, { x: MX, y, w: 0.5, h: 0.5, fill: { color: C.text2 }, line: { color: C.text2 }, objectName: `Point ${p[0]} marker` });
    s.addText(p[0], { x: MX, y, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText([{ text: p[1], options: { bold: true, color: C.text2, breakLine: true } }, { text: p[2] }], { x: MX + 0.7, y: y - 0.05, w: 5.2, h: 1.1, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  });
  heading(s, "데이터 한계", 6.9, 1.75, 5.93);
  table(s, ["항목", "현재 상태", "보완 방법"], [
    ["미국 CPI·고용", "BLS 호출 한도로 12/06 수집값 사용", "다음 수집 시 자동 갱신"],
    ["한국 기준금리", "BIS 집계 3.00%, 보도는 3.25%", "한국은행 발표로 확인"],
    ["한국 CPI·고용", "OECD 반영 2~4주 지연", "통계청 발표로 확인"],
    ["한국 PPI", "무료 API 미제공", "한국은행 발표 검색"],
    ["FedWatch 확률", "미수집", "연방기금선물 내재금리로 대체"],
  ], 6.9, 2.15, 5.93, [1.55, 2.38, 2.0], { rowH: 0.5, left: true });
  takeaway(s, "수치는 공개 데이터 자동 수집본, 해석은 헤드라인 기반: 투자 판단 전 원자료 확인 필요");
  source(s, "일정 날짜는 수집 대상이 아니어서 기재하지 않음.", "Yahoo Finance, U.S. Treasury, BLS, OECD, BIS, Google News");
}

(async () => {
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  await pres.writeFile({ fileName: OUT });
  if (process.env.PPTX_SKILL_DIR) {
    const { applyTheme } = require(path.join(process.env.PPTX_SKILL_DIR, "scripts", "apply_theme.js"));
    await applyTheme(OUT, THEME);
  }
  console.log(OUT);
})();
