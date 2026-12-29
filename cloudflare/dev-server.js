/** テスト用。Cloudflare と同じ実行環境（wrangler dev）を手元で動かし、ブラウザと同じ形でつなぐ。 */
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { setTimeout as sleep } from 'node:timers/promises';

export function devServer(port, app, { cwd, config = 'wrangler.jsonc' } = {}) {
  const host = `localhost:${port}/${app}`;
  let server, saved;
  return {
    host,
    async boot() {
      saved ??= await mkdtemp(join(tmpdir(), `${app}-`));
      server = spawn('npx', ['wrangler', 'dev', '-c', config, '--port', String(port), '--persist-to', saved], { stdio: 'ignore', detached: true, cwd });
      for (let i = 0; i < 120; i++) {
        if (await fetch(`http://${host}/`).then((r) => r.ok, () => false)) return;
        await sleep(500);
      }
      throw new Error('wrangler dev が起動しませんでした');
    },
    async shutdown() {
      const gone = new Promise((done) => server.once('exit', done));
      process.kill(-server.pid, 'SIGTERM');
      await gone;
    },
    clean: () => rm(saved, { recursive: true, force: true }),

    /** 画面1つ分の接続。 */
    async open(room, id) {
      const ws = new WebSocket(`ws://${host}/ws/${room}/${id}`);
      const client = {
        id,
        state: null,
        send: (type, data = {}) => ws.send(JSON.stringify({ type, data })),
        raw: (text) => ws.send(text),
        close: () => ws.close(),
        async until(condition) {
          for (let i = 0; i < 200; i++) {
            if (client.state && condition(client.state)) return client.state;
            await sleep(25);
          }
          assert.fail(`期待した状態が届きませんでした。最後の状態: ${JSON.stringify(client.state)}`);
        },
      };
      ws.onmessage = (event) => { client.state = JSON.parse(event.data).data; };
      await client.until(() => true);
      return client;
    },
  };
}
