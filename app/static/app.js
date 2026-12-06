/* CSRF is taken from the signed-session page; never from editable role fields. */
const csrf = () => document.querySelector('meta[name="csrf-token"]').content;
function toast(message) {
  const box = document.getElementById('toast'); box.textContent = message; box.hidden = false;
  window.setTimeout(() => { box.hidden = true; }, 7000);
}
async function send(url, method, data, key) {
  const headers = {'Content-Type': 'application/json', 'X-CSRF-Token': csrf()};
  if (key) headers['Idempotency-Key'] = key;
  const response = await fetch(url, {method, headers, body: JSON.stringify(data), credentials: 'same-origin'});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error?.message || '请求失败，请刷新重试');
  return result;
}
document.querySelectorAll('form[data-api]').forEach(form => {
  form.addEventListener('submit', async event => {
    event.preventDefault(); const button = form.querySelector('button'); const message = form.querySelector('.form-message');
    const data = {};
    form.querySelectorAll('[name]').forEach(input => {
      data[input.name] = input.type === 'checkbox' ? input.checked : input.dataset.type === 'number' ? Number(input.value) : input.value;
    });
    // Preserve key for retries of the same intent, replace it if the payload changes.
    if (form.dataset.book) {
      const signature = JSON.stringify(data);
      if (signature !== form.dataset.signature) {
        form.dataset.signature = signature;
        form.dataset.key = Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2, '0')).join('');
      }
    }
    button.disabled = true; if (message) message.textContent = '正在提交…';
    try {
      const result = await send(form.dataset.api, form.dataset.method || 'POST', data, form.dataset.key);
      const target = form.dataset.redirect;
      if (target === 'reload') location.reload();
      else if (target === 'reservation') location.assign('/reservations/' + result.id);
      else if (target) location.assign(target);
      else { if (message) message.textContent = '操作成功'; }
    } catch (error) { if (message) message.textContent = error.message; toast(error.message); }
    finally { button.disabled = false; }
  });
});
document.querySelectorAll('[data-action]').forEach(button => {
  button.addEventListener('click', async () => {
    if (button.dataset.confirm && !window.confirm(button.dataset.confirm)) return;
    button.disabled = true;
    try { await send(button.dataset.action, 'POST', {}); location.reload(); }
    catch (error) { toast(error.message); button.disabled = false; }
  });
});
