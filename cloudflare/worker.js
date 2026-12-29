/**
 * Cloudflare 版の入口。画面のファイルは配信だけ、部屋の通信はアプリごとの部屋に渡す。
 *
 * apps は { アドレスの先頭: 部屋の binding 名 }。画面は dist/_pages/<アドレスの先頭>/{host,play}.html に置く。
 * home は、直下（/）を開いた人を送る先のアプリ。
 */
export const createWorker = ({ apps, home }) => ({
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === '/' && home) return Response.redirect(new URL(`/${home}/`, url), 302);
    const [, app, path] = url.pathname.match(/^\/([\w-]+)(\/.*)$/) ?? [];

    if (Object.hasOwn(apps, app ?? '')) {
      const page = path.match(/^\/(host|play)\/[\w-]{1,32}$/);
      if (page) return env.ASSETS.fetch(new URL(`/_pages/${app}/${page[1]}`, request.url));

      const socket = path.match(/^\/ws\/([\w-]{1,32})\/((?:HOST|P)-[\w-]{1,64})$/);
      if (socket) {
        if (request.headers.get('Upgrade') !== 'websocket') return new Response('WebSocket でつないでください', { status: 426 });
        return env[apps[app]].getByName(socket[1]).fetch(request);
      }
    }
    return new Response('ページが見つかりません', { status: 404 });
  },
});
