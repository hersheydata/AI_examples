// 콘텐츠 작성용 최소 마크다운 렌더러 (외부 의존성 없음).
// 지원: ## / ### 제목, 문단, - 목록, 1. 목록, > 인용, ---, **굵게**, [링크](https://..),
//       :::tip / :::note / :::warn 콜아웃 블록. 원문 HTML은 모두 이스케이프된다.

export function escapeHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function inline(text) {
  let out = escapeHtml(text);
  out = out.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  out = out.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g,
    (_, label, url) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`);
  return out;
}

const CALLOUT_LABELS = { tip: '💡 TIP', note: '📌 NOTE', warn: '⚠️ 주의' };

export function renderMarkdown(src) {
  const lines = src.replace(/\r\n/g, '\n').split('\n');
  const html = [];
  let i = 0;

  const isBlockStart = (l) =>
    /^#{2,3}\s/.test(l) || /^[-*]\s/.test(l) || /^\d+\.\s/.test(l) ||
    /^>\s?/.test(l) || /^---\s*$/.test(l) || /^:::/.test(l) || /^<!--/.test(l);

  while (i < lines.length) {
    const line = lines[i];

    if (!line.trim() || /^<!--.*-->\s*$/.test(line)) { i++; continue; }

    let m;
    if ((m = line.match(/^(#{2,3})\s+(.*)$/))) {
      const level = m[1].length;
      html.push(`<h${level}>${inline(m[2])}</h${level}>`);
      i++; continue;
    }

    if (/^---\s*$/.test(line)) { html.push('<hr>'); i++; continue; }

    if ((m = line.match(/^:::(tip|note|warn)\s*$/))) {
      const kind = m[1];
      const body = [];
      i++;
      while (i < lines.length && !/^:::\s*$/.test(lines[i])) body.push(lines[i++]);
      i++; // 닫는 :::
      html.push(`<aside class="callout callout-${kind}"><div class="callout-label">${CALLOUT_LABELS[kind]}</div>${renderMarkdown(body.join('\n'))}</aside>`);
      continue;
    }

    if (/^>\s?/.test(line)) {
      const body = [];
      while (i < lines.length && /^>\s?/.test(lines[i])) body.push(lines[i++].replace(/^>\s?/, ''));
      html.push(`<blockquote>${body.map(inline).join('<br>')}</blockquote>`);
      continue;
    }

    if (/^[-*]\s/.test(line) || /^\d+\.\s/.test(line)) {
      const ordered = /^\d+\.\s/.test(line);
      const re = ordered ? /^\d+\.\s+/ : /^[-*]\s+/;
      const items = [];
      while (i < lines.length && re.test(lines[i])) items.push(lines[i++].replace(re, ''));
      const tag = ordered ? 'ol' : 'ul';
      html.push(`<${tag}>${items.map((t) => `<li>${inline(t)}</li>`).join('')}</${tag}>`);
      continue;
    }

    const para = [];
    while (i < lines.length && lines[i].trim() && !isBlockStart(lines[i])) para.push(lines[i++]);
    html.push(`<p>${para.map(inline).join('<br>')}</p>`);
  }
  return html.join('\n');
}
