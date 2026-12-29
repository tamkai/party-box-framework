/** 画面の小さな部品。ゲームにもツールにも使う。 */

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

/** 中身が変わったときだけ描き直す。入力中の文字やフォーカスを消さないため。 */
export function render(el, html) {
  if (el._html === html) return false;
  el._html = html;
  el.innerHTML = html;
  return true;
}

/** render と同じ。描き直しても、同じ名前の入力欄に入力中の文字とカーソルを残す。 */
export function renderForm(el, html) {
  const fields = () => [...el.querySelectorAll('input[name]:not([type=radio], [type=checkbox]), textarea[name]')];
  const before = fields().map((f) => ({ name: f.name, value: f.value, active: f === document.activeElement, at: f.selectionStart }));
  if (!render(el, html)) return false;
  for (const field of fields()) {
    const old = before.find((f) => f.name === field.name);
    if (!old) continue;
    field.value = old.value;
    if (!old.active) continue;
    field.focus();
    if (old.at !== null) field.setSelectionRange(old.at, old.at);
  }
  return true;
}

/** 残り時間。サーバーの時計を基準にするので、端末の時計がずれていても合う。 */
export class Countdown {
  constructor(el, onEnd) {
    this.el = el;
    this.onEnd = onEnd;
    setInterval(() => this.tick(), 250);
  }

  set(gs) {
    const running = gs?.timer_started_at && gs.current_timer_duration;
    if (!running) { this.end = null; this.id = null; } else if (this.id !== gs.timer_started_at) {
      this.id = gs.timer_started_at;
      this.end = performance.now() + (gs.current_timer_duration - (gs.server_now - gs.timer_started_at)) * 1000;
      this.fired = 0;
    }
    this.tick();
  }

  tick() {
    this.el.hidden = !this.end;
    if (!this.end) return;
    const left = Math.max(0, Math.ceil((this.end - performance.now()) / 1000));
    this.el.textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`;
    this.el.classList.toggle('is-low', left <= 10);
    // 送信に失敗しても止まらないよう、状態が進むまで数秒おきに知らせる
    if (left === 0 && performance.now() > this.end + 300 && performance.now() - this.fired > 3000) {
      this.fired = performance.now();
      this.onEnd();
    }
  }
}
