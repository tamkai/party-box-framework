/** 配信用のフォルダに、画面側の土台（kit）を置く。 */
import { cp } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const kit = fileURLToPath(new URL('../party_box/ui/static/kit', import.meta.url));

/**
 * 置き場所は Python 版と同じ「static/framework/kit」になる。どちらのサーバーでも同じ相対パスで読める。
 * @param {string} app 配信用フォルダの中の、アプリのフォルダ
 * @param {{ with3d?: boolean }} options 3D（約600KB）は、使うアプリだけが true にする
 */
export async function copyKit(app, { with3d = false } = {}) {
  await cp(kit, `${app}/static/framework/kit`, {
    recursive: true,
    filter: (path) => with3d || !path.startsWith(`${kit}/3d`),
  });
}
