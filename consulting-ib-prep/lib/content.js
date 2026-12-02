import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './config.js';
import { renderMarkdown } from './markdown.js';

const CONTENT_DIR = path.join(ROOT, 'content');
const PAYWALL = '<!-- paywall -->';

const manifest = JSON.parse(fs.readFileSync(path.join(CONTENT_DIR, 'modules.json'), 'utf8'));

export const parts = manifest.parts;

// 유료 모듈은 <!-- paywall --> 앞부분만 미리보기로 노출. 마커가 없으면 첫 블록까지만.
export const modules = manifest.modules.map((m, index) => {
  const src = fs.readFileSync(path.join(CONTENT_DIR, `${m.slug}.md`), 'utf8');
  const cut = src.indexOf(PAYWALL);
  const previewSrc = cut >= 0 ? src.slice(0, cut) : src.split(/\n\s*\n/).slice(0, 2).join('\n\n');
  return {
    ...m,
    number: index + 1,
    fullHtml: renderMarkdown(src),
    previewHtml: renderMarkdown(previewSrc),
  };
});

// 공고 큐레이션은 매주 갱신되므로 요청마다 파일을 다시 읽는다(작은 파일).
export function loadJobs() {
  try {
    return JSON.parse(fs.readFileSync(path.join(CONTENT_DIR, 'jobs.json'), 'utf8'));
  } catch {
    return { weekOf: null, jobs: [] };
  }
}

// tier: free(누구나) / ebook(전자책 또는 멤버십) / member(멤버십 전용)
export function canRead(mod, ent) {
  if (mod.tier === 'free') return true;
  if (mod.tier === 'member') return ent.member;
  return ent.ebook;
}

export function findModule(slug) {
  return modules.find((m) => m.slug === slug);
}

export function neighbors(slug) {
  const i = modules.findIndex((m) => m.slug === slug);
  return { prev: modules[i - 1] || null, next: modules[i + 1] || null };
}
