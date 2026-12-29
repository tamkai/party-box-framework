/**
 * 部屋1つ分のサーバー（Durable Object）の土台。ゲームにもツールにも使う。同じ部屋の全員がここにつながる。
 *
 * 誰も操作していない間は Cloudflare がメモリから降ろす（接続は保たれ、その間は無料枠を使わない）。
 * だから状態は変わるたびに保存し、誰がつながっているかは覚えずに毎回接続から調べる。
 *
 * アプリごとに決めるもの:
 *   emptyRoom()              新しい部屋の中身（JSON にできるもの）。this.room に入る
 *   handle(who, type, data)  届いた操作。this.room を変えたら true を返すと、保存して全員に配る
 *   stateFor(online)         (clientId) => その人に見せる状態、を返す。秘密はここで隠す
 *   onLeft(who)              必要なら。人が出ていったときの後始末
 */
import { DurableObject } from 'cloudflare:workers';

export const isHost = (id) => id.startsWith('HOST-');

export class BaseRoom extends DurableObject {
  static keepMs = 24 * 60 * 60 * 1000; // 最後の操作からこれだけ経ち、誰もいない部屋は消す
  static maxMessage = 1000;            // 1回に受け取る文字数の上限

  constructor(ctx, env) {
    super(ctx, env);
    ctx.blockConcurrencyWhile(async () => { this.room = await ctx.storage.get('room') ?? this.emptyRoom(); });
  }

  async fetch(request) {
    const [roomId, clientId] = new URL(request.url).pathname.split('/').slice(-2);
    const { 0: client, 1: server } = new WebSocketPair();
    this.ctx.acceptWebSocket(server);
    server.serializeAttachment({ roomId, clientId });
    this.broadcast();
    return new Response(null, { status: 101, webSocket: client });
  }

  async webSocketMessage(ws, text) {
    if (typeof text !== 'string' || text.length > this.constructor.maxMessage) return;
    let message;
    try { message = JSON.parse(text); } catch { return; }
    const { clientId } = ws.deserializeAttachment();
    if (!this.handle(clientId, message?.type, message?.data ?? {})) return;
    await this.save();
    this.broadcast();
  }

  async webSocketClose(ws) { await this.left(ws); }

  async webSocketError(ws) { await this.left(ws); }

  async alarm() {
    const expiresAt = this.room.usedAt + this.constructor.keepMs;
    if (this.sockets().length || Date.now() < expiresAt) {
      return this.ctx.storage.setAlarm(Math.max(expiresAt, Date.now() + 60 * 60 * 1000));
    }
    await this.ctx.storage.deleteAll();
    this.room = this.emptyRoom();
  }

  async save() {
    this.room.usedAt = Date.now();
    await this.ctx.storage.put('room', this.room);
    if (await this.ctx.storage.getAlarm() === null) await this.ctx.storage.setAlarm(Date.now() + this.constructor.keepMs);
  }

  /* --- つながっている人 --- */

  sockets(except) {
    return this.ctx.getWebSockets().filter((ws) => ws !== except && ws.readyState === WebSocket.OPEN);
  }

  online(except) {
    return new Set(this.sockets(except).map((ws) => ws.deserializeAttachment().clientId));
  }

  async left(ws) {
    const { clientId } = ws.deserializeAttachment();
    const online = this.online(ws);
    // つなぎ直した新しい接続があるなら、まだ部屋にいる
    if (!online.has(clientId) && this.onLeft(clientId, online)) await this.save();
    this.broadcast(ws);
  }

  /** 部屋を出た人の後始末。状態を変えたら true。 */
  onLeft() { return false; }

  broadcast(except) {
    const online = this.online(except);
    const viewOf = this.stateFor(online);
    for (const ws of this.sockets(except)) {
      const { roomId, clientId } = ws.deserializeAttachment();
      const data = { room_id: roomId, host_client_id: [...online].find(isHost) ?? null, ...viewOf(clientId) };
      try { ws.send(JSON.stringify({ type: 'STATE_UPDATE', data })); } catch { /* 切れた接続は webSocketClose で片づく */ }
    }
  }
}
