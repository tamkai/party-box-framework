# kit：画面側の土台

部屋・QRコード・接続の共通部品です。ビルドなしで、そのままブラウザで読み込めます。

| ファイル | 役割 |
|---|---|
| `room.js` | 部屋の番号、参加用のアドレスとQRコード、端末の人の番号、自動でつなぎ直す接続 |
| `ui.js` | 文字の無害化、描き直し、残り時間 |
| `3d/view.js` | **オプション**。three.js の画面、明かり、画質の自動調整、途中で止められる演出 |

`room.js` と `ui.js` は `3d/` を読み込みません。3Dを使わないアプリでは配信もされません。

## 同梱しているライブラリ

- `vendor/qrcode.js`：qrcode-generator 2.0.4（MIT、© Kazuhiko Arase）
- `3d/three.js`：three.js 0.187.0（MIT、© three.js authors）。`tools/three-entry.js` に書いた部品だけを1つにまとめたもの

### three.js を更新する

作業用の空フォルダに `tools/three-entry.js` をコピーし、そこで次を実行します。

    npm i three esbuild
    npx esbuild three-entry.js --bundle --format=esm --minify --legal-comments=inline --outfile=<このリポジトリ>/party_box/ui/static/kit/3d/three.js
