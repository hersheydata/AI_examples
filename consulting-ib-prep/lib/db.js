// MVP용 JSON 파일 저장소. 단일 프로세스 기준이며, 트래픽이 생기면 Postgres 등으로 교체하세요.
import fs from 'node:fs';
import path from 'node:path';
import { config } from './config.js';

let state = null;

function load() {
  if (state) return state;
  try {
    state = JSON.parse(fs.readFileSync(config.dataFile, 'utf8'));
  } catch (err) {
    if (err.code !== 'ENOENT') throw err;
    state = {};
  }
  state.users ??= [];
  state.sessions ??= [];
  state.orders ??= [];
  state.questions ??= [];
  return state;
}

function save() {
  fs.mkdirSync(path.dirname(config.dataFile), { recursive: true });
  const tmp = `${config.dataFile}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(state, null, 2));
  fs.renameSync(tmp, config.dataFile);
}

export const db = {
  get users() { return load().users; },
  get sessions() { return load().sessions; },
  get orders() { return load().orders; },
  get questions() { return load().questions; },
  save,
};
