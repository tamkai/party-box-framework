# Party Box Framework - デザインカスタマイズ仕様書

このドキュメントは、Party Box Frameworkのビジュアルデザインをカスタマイズする方法を説明します。
v0やClaude等のAIツールでデザインを生成する際のガイドとしても使用できます。

---

## アーキテクチャ概要

```
┌─────────────────────────────────────────────────────────────┐
│                    ゲーム固有テンプレート                      │
│  examples/quiz/templates/host.html, player.html             │
│  → ゲーム固有のUI要素、ゲーム固有のCSS/JS                      │
└─────────────────────────────────────────────────────────────┘
                              ↓ extends
┌─────────────────────────────────────────────────────────────┐
│                    ベーステンプレート                         │
│  party_box/ui/templates/base-host.html, base-player.html   │
│  → 共通レイアウト（ヘッダー、参加者リスト、QRコード等）          │
└─────────────────────────────────────────────────────────────┘
                              ↓ uses
┌─────────────────────────────────────────────────────────────┐
│                    共通スタイル/JS                            │
│  party_box/ui/static/css/party-box.css                      │
│  party_box/ui/static/js/base-host.js, base-player.js       │
│  → CSS変数、共通コンポーネント、WebSocket通信                  │
└─────────────────────────────────────────────────────────────┘
```

---

## カスタマイズレイヤー

### レイヤー1: CSS変数（最も簡単）

`party-box.css`の`:root`で定義されたCSS変数を上書きします。

```css
:root {
    /* カラーパレット */
    --color-primary: #ec4899;      /* メインカラー（ボタン、アクセント） */
    --color-primary-dark: #db2777; /* メインカラー（ホバー時） */
    --color-secondary: #8b5cf6;    /* セカンダリカラー（グラデーション用） */
    --color-accent: #06b6d4;       /* アクセントカラー */

    /* 状態カラー */
    --color-success: #10b981;      /* 正解、成功 */
    --color-warning: #f59e0b;      /* 警告 */
    --color-error: #ef4444;        /* 不正解、エラー */

    /* 背景グラデーション */
    --color-bg-start: #fdf2f8;     /* 背景グラデーション開始色 */
    --color-bg-end: #ede9fe;       /* 背景グラデーション終了色 */

    /* テキスト */
    --color-text: #4c1d95;         /* メインテキスト */
    --color-text-light: rgba(76, 29, 149, 0.7);  /* 補助テキスト */

    /* フォント */
    --font-display: 'Outfit', 'Noto Sans JP', sans-serif;  /* 見出し用 */
    --font-body: 'Noto Sans JP', sans-serif;               /* 本文用 */

    /* シャドウ */
    --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
    --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
    --shadow-glow: 0 0 20px rgba(236, 72, 153, 0.3);  /* プライマリ色に合わせる */
}
```

#### カスタマイズ例：ダークテーマ

```css
:root {
    --color-primary: #6366f1;
    --color-secondary: #8b5cf6;
    --color-bg-start: #1e1b4b;
    --color-bg-end: #312e81;
    --color-text: #e0e7ff;
    --color-text-light: rgba(224, 231, 255, 0.7);
}
```

---

### レイヤー2: 共通コンポーネント

以下のCSSクラスが共通コンポーネントとして定義されています。

#### `.glass` - グラスモーフィズムカード
```css
.glass {
    background: rgba(255, 255, 255, 0.25);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.3);
    box-shadow: var(--shadow-md);
}
```
使用箇所：メインカード、ヘッダー、パネル

#### `.btn-primary` - プライマリボタン
```css
.btn-primary {
    background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
    /* ホバー時に浮き上がり、押下時に縮小 */
}
```
使用箇所：「参加する」「ゲーム開始」「回答する」など

#### `.btn-secondary` - セカンダリボタン
```css
.btn-secondary {
    background: rgba(255, 255, 255, 0.5);
    border: 2px solid rgba(255, 255, 255, 0.5);
}
```
使用箇所：「ロビーに戻る」「URLをコピー」など

#### `.player-avatar` - プレイヤーアイコン
```css
.player-avatar {
    width: 3rem;
    height: 3rem;
    border-radius: 50%;
    background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
    /* 名前の頭文字を表示 */
}
```

#### `.phase-indicator` - フェーズ表示バッジ
```css
.phase-indicator { /* ベーススタイル */ }
.phase-lobby { background: gray; }
.phase-active { background: green; }
.phase-result { background: pink; }
```

---

### レイヤー3: アニメーション

定義済みアニメーションクラス：

| クラス | 効果 | 使用場面 |
|--------|------|----------|
| `.animate-fade-in` | フェードイン + 下から上へ | カード出現時 |
| `.animate-pop-in` | バウンス付き拡大出現 | 結果表示、正解演出 |
| `.animate-shake` | 左右に揺れる | エラー、不正解 |
| `.animate-pulse-slow` | ゆっくり点滅 | 待機中 |

---

### レイヤー4: テンプレートブロック

Jinja2テンプレートの拡張ポイント：

#### base-host.html
```html
{% block head %}{% endblock %}        <!-- 追加CSS/JS -->
{% block game_content %}{% endblock %} <!-- ゲーム固有UI -->
{% block scripts %}{% endblock %}      <!-- 追加スクリプト -->
```

#### base-player.html
```html
{% block head %}{% endblock %}         <!-- 追加CSS/JS -->
{% block game_content %}{% endblock %} <!-- ゲーム固有UI -->
{% block scripts %}{% endblock %}      <!-- 追加スクリプト -->
```

---

## ホスト画面の構造

```
┌─────────────────────────────────────────────────────────────┐
│ [Header]  ゲームタイトル | Room: XXXXX | Phase | 👥 N      │
├──────────────────┬──────────────────────────────────────────┤
│ [Left Panel]     │ [Game Content]                          │
│ ┌──────────────┐ │                                          │
│ │ QRコード      │ │   ← {% block game_content %}            │
│ │ 参加URL      │ │      ゲーム固有のUIをここに配置           │
│ └──────────────┘ │                                          │
│ ┌──────────────┐ │                                          │
│ │ 参加者リスト  │ │                                          │
│ │ Player1  0pt │ │                                          │
│ │ Player2  0pt │ │                                          │
│ └──────────────┘ │                                          │
│ [ゲーム開始]     │                                          │
└──────────────────┴──────────────────────────────────────────┘
```

---

## プレイヤー画面の構造

```
┌─────────────────────────────────────┐
│ [Header] ゲームタイトル @ プレイヤー名 │
├─────────────────────────────────────┤
│                                     │
│         [Game Content]              │
│                                     │
│    ← {% block game_content %}       │
│       ゲーム固有のUIをここに配置      │
│       （早押しボタン、回答入力等）    │
│                                     │
│                                     │
└─────────────────────────────────────┘

※ モバイルファースト設計
※ max-width: 28rem (448px) でセンタリング
```

---

## AIツール向けプロンプト例

### v0 / Claude でデザイン生成する場合

```
以下の制約でパーティーゲームのUIをデザインしてください：

【技術スタック】
- HTML + Tailwind CSS
- Alpine.js（x-data, x-show, x-text, @click等）
- CSS変数でカラー定義（--color-primary等）

【画面サイズ】
- プレイヤー画面: モバイル縦向き（max-width: 448px）
- ホスト画面: タブレット/PC横向き（3カラムグリッド）

【必須要素 - プレイヤー画面】
- ヘッダー（ゲームタイトル + プレイヤー名）
- ゲーム固有コンテンツエリア（中央）

【必須要素 - ホスト画面】
- ヘッダー（タイトル、ルームID、フェーズ、参加者数）
- 左カラム：QRコード、参加者リスト、コントロールボタン
- 右カラム（2/3幅）：ゲームコンテンツ

【使用可能なCSSクラス】
- .glass: グラスモーフィズムカード
- .btn-primary: メインボタン（グラデーション）
- .btn-secondary: サブボタン（半透明）
- .player-avatar: プレイヤーアイコン（円形）
- .animate-fade-in, .animate-pop-in: 出現アニメーション

【Alpine.js で使用可能な変数】
- phase: 現在のフェーズ（'LOBBY', 'ANSWERING', 'RESULT'等）
- players: プレイヤー辞書 {player_id: {name, score, is_connected}}
- gameState: ゲーム固有の状態オブジェクト
- hasJoined: プレイヤーが参加済みか
- playerName: 自分の名前

【ゲーム内容】
（ここにゲームの説明を記載）
```

---

## ゲーム固有スタイルの追加方法

### 方法1: headブロックでインラインCSS

```html
{% block head %}
<style>
    .quiz-question {
        font-size: 1.5rem;
        text-align: center;
        padding: 2rem;
    }
    .buzz-button {
        width: 200px;
        height: 200px;
        border-radius: 50%;
        font-size: 2rem;
    }
</style>
{% endblock %}
```

### 方法2: 別CSSファイルを追加

```html
{% block head %}
<link href="/static/game/css/quiz.css" rel="stylesheet">
{% endblock %}
```

`create_app()`で`static_dir`を指定：
```python
app = create_app(
    game_engine=QuizEngine(),
    templates_dir=str(Path(__file__).parent / "templates"),
    static_dir=str(Path(__file__).parent / "static"),  # ← 追加
)
```

---

## 背景画像・装飾の追加

### 背景画像

```css
body {
    background:
        url('/static/game/images/bg-pattern.svg') repeat,
        linear-gradient(135deg, var(--color-bg-start), var(--color-bg-end));
    background-attachment: fixed;
}
```

### 装飾要素（浮遊アイコン等）

```html
{% block body %}
<!-- 装飾レイヤー -->
<div class="fixed inset-0 pointer-events-none overflow-hidden z-0">
    <div class="absolute top-10 left-10 text-6xl opacity-20 animate-bounce">🎯</div>
    <div class="absolute bottom-20 right-10 text-4xl opacity-20 animate-pulse">✨</div>
</div>

<!-- メインコンテンツ（デフォルトをそのまま使う場合） -->
{{ super() }}
{% endblock %}
```

---

## フェーズごとのUI切り替えパターン

```html
<!-- ロビー時 -->
<template x-if="phase === 'LOBBY'">
    <div>参加者を待っています...</div>
</template>

<!-- ゲーム中 -->
<template x-if="phase === 'ANSWERING'">
    <div>回答してください！</div>
</template>

<!-- 結果表示 -->
<template x-if="phase === 'RESULT'">
    <div>結果発表！</div>
</template>

<!-- 複合条件 -->
<template x-if="phase !== 'LOBBY' && phase !== 'RESULT'">
    <div>ゲーム進行中...</div>
</template>
```

---

## 注意事項

### Alpine.js getter の制限

スプレッド演算子でベースアプリを継承する場合、getterは静的値になります：

```javascript
// NG: getterが動的に機能しない
function hostApp() {
    return {
        ...baseHostApp(),
        get playerCount() { return Object.values(this.players).length; }
    };
}

// OK: テンプレート内で直接計算
<span x-text="Object.values(players).length"></span>

// OK: 関数として定義
function hostApp() {
    return {
        ...baseHostApp(),
        getPlayerCount() { return Object.values(this.players).length; }
    };
}
```

### Tailwind CSS との併用

フレームワークはTailwind CDNを使用しています。独自CSSとの競合に注意：

```html
<!-- Tailwind クラスと独自クラスの併用 -->
<button class="btn-primary px-8 py-4 text-xl">
    大きなボタン
</button>
```

---

## テーマプリセット例

### ポップ＆カラフル（デフォルト）
```css
--color-primary: #ec4899;
--color-secondary: #8b5cf6;
--color-bg-start: #fdf2f8;
--color-bg-end: #ede9fe;
```

### クール＆ダーク
```css
--color-primary: #3b82f6;
--color-secondary: #6366f1;
--color-bg-start: #0f172a;
--color-bg-end: #1e293b;
--color-text: #e2e8f0;
```

### ナチュラル＆ウォーム
```css
--color-primary: #f97316;
--color-secondary: #eab308;
--color-bg-start: #fffbeb;
--color-bg-end: #fef3c7;
--color-text: #78350f;
```

### ゲーミング＆ネオン
```css
--color-primary: #22d3ee;
--color-secondary: #a855f7;
--color-bg-start: #020617;
--color-bg-end: #0f172a;
--color-text: #f0f9ff;
--shadow-glow: 0 0 30px rgba(34, 211, 238, 0.5);
```
