import http from 'node:http';
import { config } from './lib/config.js';
import { safeHandle } from './lib/app.js';

if (config.isProd && !config.tossEnabled) {
  console.warn('[warn] NODE_ENV=production 이지만 TOSS 키가 없어 결제가 비활성화됩니다.');
}

http.createServer(safeHandle).listen(config.port, () => {
  console.log(`${config.siteName} running at ${config.baseUrl}`);
  console.log(`payments: ${config.tossEnabled ? 'Toss Payments' : config.devPayments ? 'DEV (test button)' : 'disabled'}`);
});
