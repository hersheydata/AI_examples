// 토스페이먼츠 결제창 호출 (SDK v2 standard). 서버에서 주문을 먼저 만든 뒤 결제창을 연다.
(function () {
  const btn = document.getElementById('pay-btn');
  const errBox = document.getElementById('pay-error');
  if (!btn) return;

  const showError = (msg) => { errBox.textContent = msg; errBox.hidden = false; };

  btn.addEventListener('click', async () => {
    btn.disabled = true;
    errBox.hidden = true;
    try {
      const res = await fetch('/api/orders', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ product: btn.dataset.product }) });
      const order = await res.json();
      if (!res.ok) throw new Error(order.error === 'already_purchased' ? '이미 이용권을 보유하고 있습니다.' : '주문 생성에 실패했습니다.');

      const tossPayments = TossPayments(btn.dataset.clientKey);
      const payment = tossPayments.payment({ customerKey: btn.dataset.customerKey });
      await payment.requestPayment({
        method: 'CARD',
        amount: { currency: 'KRW', value: order.amount },
        orderId: order.orderId,
        orderName: order.orderName,
        successUrl: order.successUrl,
        failUrl: order.failUrl,
        customerEmail: btn.dataset.customerEmail,
      });
    } catch (err) {
      if (err && err.code === 'USER_CANCEL') showError('결제를 취소했습니다.');
      else showError((err && err.message) || '결제 중 오류가 발생했습니다.');
    } finally {
      btn.disabled = false;
    }
  });
})();
