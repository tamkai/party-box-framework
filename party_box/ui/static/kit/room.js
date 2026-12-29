/** 部屋・QRコード・接続。ゲームにもツールにも使う。何をする部屋なのかは知らない。 */
import qrcode from './vendor/qrcode.js';

/* --- 部屋 --- */

const LETTERS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // 読み間違えやすい文字は使わない
export const newRoomId = () => Array.from(crypto.getRandomValues(new Uint8Array(6)), (n) => LETTERS[n % LETTERS.length]).join('');

/** アドレス（…/host/部屋、…/play/部屋）から部屋の番号を読む。 */
export const roomIdFromPath = () => location.pathname.split('/').pop();

/** アプリが置かれている場所。/denki-isu/play/部屋 なら /denki-isu、直下なら空。 */
export const basePath = () => location.pathname.replace(/\/(play|host)\/[^/]*$/, '');

/* --- 参加用のアドレスとQRコード --- */

/** localIp を渡すと、手元のPCで動かしているときに、スマホから届くアドレスへ置き換える。 */
export function joinUrl(roomId, { localIp } = {}) {
  const isLocal = ['localhost', '127.0.0.1'].includes(location.hostname);
  const host = isLocal && localIp ? `${localIp}${location.port ? `:${location.port}` : ''}` : location.host;
  return `${location.protocol}//${host}${basePath()}/play/${roomId}`;
}

/** QRコードを SVG の文字列で返す。 */
export function qrSvg(url) {
  const qr = qrcode(0, 'M');
  qr.addData(url);
  qr.make();
  return qr.createSvgTag({ cellSize: 4, margin: 8, scalable: true });
}

/* --- この端末の人 --- */

/** 端末に覚えておく小さな値。保存できない設定の端末でも止まらない。 */
export const store = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* 保存できなくても使える */ } },
};

/** 参加者の番号。同じ端末なら、読み込み直しても同じ人として戻れる。 */
export function myId() {
  const KEY = 'party_box_client_id';
  const id = store.get(KEY) || 'P-' + crypto.getRandomValues(new Uint32Array(2)).join('');
  store.set(KEY, id);
  return id;
}

/** 親機の番号。先頭の HOST- でサーバーが親機と見分ける。 */
export const newHostId = () => 'HOST-' + Math.random().toString(36).slice(2, 11);

const NAME = 'party_box_player_name';
export const savedName = () => store.get(NAME) ?? '';
export const saveName = (name) => store.set(NAME, name);

/* --- 接続 --- */

/** 部屋への常時接続。切れたら自動でつなぎ直す。 */
export class RoomConnection {
  constructor(roomId, clientId, { onState, onStatus = () => {} }) {
    Object.assign(this, { roomId, clientId, onState, onStatus });
    this.tries = 0;
    this.open();
    // スマホの画面を消して戻ったときは、待たずにすぐつなぎ直す
    document.addEventListener('visibilitychange', () => { if (!document.hidden) this.wake(); });
    addEventListener('online', () => this.wake());
  }

  open() {
    clearTimeout(this.retry);
    const scheme = location.protocol === 'https:' ? 'wss' : 'ws';
    const ws = this.ws = new WebSocket(`${scheme}://${location.host}${basePath()}/ws/${encodeURIComponent(this.roomId)}/${encodeURIComponent(this.clientId)}`);
    ws.onopen = () => { this.tries = 0; this.onStatus(true); };
    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.type === 'STATE_UPDATE') this.onState(message.data);
    };
    ws.onclose = () => {
      if (ws !== this.ws) return;
      this.onStatus(false);
      this.retry = setTimeout(() => this.open(), Math.min(5000, 500 * 2 ** this.tries++));
    };
  }

  wake() {
    if (this.ws.readyState === WebSocket.CLOSED) { this.tries = 0; this.open(); }
  }

  send(type, data = {}) {
    if (this.ws.readyState !== WebSocket.OPEN) return false;
    this.ws.send(JSON.stringify({ type, data }));
    return true;
  }
}
