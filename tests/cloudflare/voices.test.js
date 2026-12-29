/** 土台（部屋・接続・保存・入口）を、サンプルの「みんなの声」を動かして確かめる。 */
import assert from 'node:assert/strict';
import { access } from 'node:fs/promises';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { devServer } from '../../cloudflare/dev-server.js';

const root = fileURLToPath(new URL('../../', import.meta.url));
const server = devServer(8801, 'voices', { config: `${root}examples/voices/wrangler.jsonc`, cwd: root });
const { open } = server;
before(() => server.boot());
after(async () => { await server.shutdown(); await server.clean(); });

test('入口：画面を配り、知らないアドレスは 404、3Dは読み込まれない', async () => {
  const get = (path) => fetch(`http://${server.host}${path}`);
  assert.equal((await get('/host/ROOM')).status, 200);
  assert.equal((await get('/play/ROOM')).status, 200);
  assert.equal((await get('/static/framework/kit/room.js')).status, 200);
  assert.equal((await get('/static/framework/kit/3d/view.js')).status, 404);
  assert.equal((await get('/ws/ROOM/P-1')).status, 426);
  assert.equal((await fetch(new URL('/other/play/ROOM', `http://${server.host}`))).status, 404);
  await access(`${root}party_box/ui/static/kit/3d/three.js`); // 土台には入っている
});

test('意見と共感が全員に届き、だれが書いたかは届かない', async () => {
  const host = await open('A', 'HOST-1');
  const [a, b] = [await open('A', 'P-1'), await open('A', 'P-2')];
  a.send('ASK', { question: '参加者は問いを出せない' });
  host.send('ASK', { question: 'うれしかったことは？' });
  await a.until((s) => s.open);
  assert.equal(a.state.question, 'うれしかったことは？');
  assert.equal(a.state.people, 2);
  assert.equal(a.state.host_client_id, 'HOST-1');
  a.send('ADD', { text: '晴れた' });
  const { voices: [voice] } = await b.until((s) => s.voices.length === 1);
  assert.deepEqual(voice, { id: 1, text: '晴れた', likes: 0, mine: false, liked: false });
  a.send('LIKE', { id: 1 }); // 自分の意見には押せない
  b.send('LIKE', { id: 1 });
  assert.equal((await host.until((s) => s.voices[0].likes)).voices[0].likes, 1);
  host.send('CLOSE');
  await b.until((s) => !s.open);
  b.send('ADD', { text: '締め切りのあと' });
  host.send('OPEN');
  assert.equal((await b.until((s) => s.open)).voices.length, 1);
});

test('壊れたメッセージや長すぎるメッセージが届いても動き続ける', async () => {
  const host = await open('BAD', 'HOST-1');
  for (const text of ['{', 'null', '[]', '{"type":"ASK","data":null}', '{"type":"ASK","data":{"question":{}}}', 'x'.repeat(5000)]) host.raw(text);
  host.send('ASK', { question: '届く' });
  assert.equal((await host.until((s) => s.open)).question, '届く');
});

test('つなぎ直しても、サーバーが入れ替わっても、同じ人として続きから使える', async () => {
  const host = await open('KEEP', 'HOST-1');
  const old = await open('KEEP', 'P-1');
  host.send('ASK', { question: '続く？' });
  await old.until((s) => s.open);
  old.send('ADD', { text: '続く' });
  await old.until((s) => s.voices.length === 1);
  const renewed = await open('KEEP', 'P-1'); // 古い接続が閉じる前に、新しい接続が開く
  old.close();
  host.send('CLOSE');
  assert.equal((await host.until((s) => !s.open)).people, 1);
  assert.equal(renewed.state.voices[0].mine, true);

  await server.shutdown();
  await server.boot();
  const back = await open('KEEP', 'P-1');
  assert.equal(back.state.question, '続く？');
  assert.equal(back.state.voices[0].mine, true);
});
