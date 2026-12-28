# Party Box Framework - 開発ガイド

このガイドでは、Party Box Frameworkを使用して新しいパーティーゲームを開発する手順を説明します。

---

## 目次

1. [アーキテクチャ概要](#アーキテクチャ概要)
2. [新規ゲーム作成の流れ](#新規ゲーム作成の流れ)
3. [ゲームエンジンの実装](#ゲームエンジンの実装)
4. [テンプレートの実装](#テンプレートの実装)
5. [JavaScript連携](#javascript連携)
6. [デバッグとテスト](#デバッグとテスト)
7. [ベストプラクティス](#ベストプラクティス)

---

## アーキテクチャ概要

### 通信フロー

```
┌─────────────┐    WebSocket    ┌─────────────┐    WebSocket    ┌─────────────┐
│   Host      │◄──────────────►│   Server    │◄──────────────►│   Player    │
│  (Browser)  │                 │  (FastAPI)  │                 │  (Mobile)   │
└─────────────┘                 └─────────────┘                 └─────────────┘
                                      │
                                      ▼
                              ┌─────────────┐
                              │    Room     │
                              │  - players  │
                              │  - phase    │
                              │  - config   │
                              │  - game_state│
                              └─────────────┘
```

### コンポーネント責務

| コンポーネント | 責務 |
|--------------|------|
| `ConnectionManager` | WebSocket接続管理、メッセージブロードキャスト |
| `RoomManager` | ルーム作成・管理 |
| `Room` | ルーム状態保持（players, phase, config, game_state） |
| `Player` | プレイヤー情報（name, score, is_connected, metadata） |
| `BaseGameEngine` | ゲームロジックの基底クラス |
| `create_app()` | FastAPIアプリケーション生成 |

---

## 新規ゲーム作成の流れ

### Step 1: プロジェクト構成

```
my_game/
├── game/
│   ├── __init__.py       # エクスポート
│   ├── models.py         # ゲーム状態モデル（Pydantic）
│   └── engine.py         # ゲームロジック
├── templates/
│   ├── host.html         # ホスト画面（base-host.html を継承）
│   └── player.html       # プレイヤー画面（base-player.html を継承）
├── static/               # （オプション）ゲーム固有の静的ファイル
│   ├── css/
│   └── images/
├── main.py               # エントリーポイント
└── requirements.txt      # 依存関係
```

### Step 2: 依存関係

```txt
# requirements.txt

# Party Box Framework（ローカル参照）
# contents/example_game からコピーした場合、相対パスは ../.. のまま
# 別の場所に置いた場合はパスを修正してください
party-box @ file://../..

# ※ フレームワーク側で fastapi, uvicorn, pydantic 等は含まれています
```

> **ヒント**: `contents/example_game` をコピーすると `requirements.txt` が既に含まれています。

### Step 3: エントリーポイント

```python
# main.py
import sys
from pathlib import Path

# party_box パッケージへのパスを追加
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from party_box import create_app
from game import MyGameEngine

app = create_app(
    game_engine=MyGameEngine(),
    title="マイゲーム",
    templates_dir=str(Path(__file__).parent / "templates"),
    static_dir=str(Path(__file__).parent / "static"),  # オプション
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

---

## ゲームエンジンの実装

### 基本構造

```python
# game/engine.py
from party_box import BaseGameEngine, Room, Phase
from .models import MyGameState

class MyGameEngine(BaseGameEngine):
    def __init__(self):
        super().__init__()
        self.name = "マイゲーム"
        self.min_players = 2
        self.max_players = 8

    def setup(self, room: Room) -> None:
        """ゲーム開始時に呼ばれる"""
        room.game_state = MyGameState()
        self.set_phase(room, Phase.ANSWERING.value)

    def process_message(self, room: Room, client_id: str,
                        msg_type: str, payload: dict) -> bool:
        """ゲーム固有メッセージを処理"""
        if msg_type == "MY_ACTION":
            # ロジック処理
            return True  # True を返すと全員にSTATE_UPDATE送信
        return False
```

### 主要メソッド

#### `setup(room: Room) -> None`
ゲーム開始時の初期化。`START_GAME`メッセージ受信時に呼ばれる。

```python
def setup(self, room: Room):
    # ゲーム状態を初期化
    room.game_state = MyGameState(
        questions=load_questions(),
        current_index=0
    )

    # プレイヤーのラウンド状態をリセット
    room.reset_for_round()

    # フェーズを変更
    self.set_phase(room, Phase.ANSWERING.value)
```

#### `process_message(room, client_id, msg_type, payload) -> bool`
ゲーム固有のメッセージを処理。`True`を返すと全クライアントに`STATE_UPDATE`を送信。

```python
def process_message(self, room, client_id, msg_type, payload) -> bool:
    if msg_type == "SUBMIT_ANSWER":
        answer = payload.get("answer", "")
        player = room.players.get(client_id)

        if player and not player.has_answered:
            player.has_answered = True
            room.game_state.answers[client_id] = answer

            # 全員回答済みならフェーズ変更
            if self._all_answered(room):
                self.set_phase(room, Phase.RESULT.value)

            return True  # 状態を全員に通知

    return False
```

#### `get_filtered_view(room, viewer_id) -> dict`
プレイヤーごとにゲーム状態をフィルタリング。

```python
def get_filtered_view(self, room: Room, viewer_id: str) -> dict:
    data = room.get_view(viewer_id)

    # ホストには全情報を見せる
    if viewer_id.startswith("HOST"):
        return data

    # プレイヤーには他人の回答を隠す
    if data.get("game_state"):
        gs = data["game_state"]
        # 自分の回答だけ見せる
        my_answer = gs.get("answers", {}).get(viewer_id)
        gs["answers"] = {viewer_id: my_answer} if my_answer else {}

    return data
```

### ライフサイクルフック

```python
def on_player_join(self, room: Room, player_id: str, name: str) -> bool:
    """プレイヤー参加時"""
    room.add_player(player_id, name)
    # カスタム処理（例：役職割り当て）
    return True

def on_player_leave(self, room: Room, player_id: str) -> bool:
    """プレイヤー退出時"""
    room.remove_player(player_id)  # is_connected = False
    # カスタム処理（例：ゲーム続行判定）
    return True

def on_phase_change(self, room: Room, old_phase: str, new_phase: str) -> None:
    """フェーズ変更時"""
    if new_phase == Phase.RESULT.value:
        self._calculate_scores(room)
```

---

## テンプレートの実装

### ホスト画面 (host.html)

```html
{% extends "base-host.html" %}

{% block head %}
<script>
function hostApp() {
    return {
        ...baseHostApp(),

        // ゲーム固有の状態
        myGameState: null,

        // 状態更新時のフック
        onStateUpdate(data) {
            this.myGameState = data.game_state;
        },

        // ゲーム固有のアクション
        nextRound() {
            this.sendMessage('NEXT_ROUND', {});
        },

        // 計算プロパティ（関数として定義）
        getCurrentQuestion() {
            return this.myGameState?.current_question || '';
        }
    };
}
</script>
{% endblock %}

{% block game_content %}
<!-- ロビー -->
<template x-if="phase === 'LOBBY'">
    <div class="glass p-8 rounded-2xl text-center">
        <div class="text-6xl mb-4">🎮</div>
        <h2 class="text-2xl font-bold">マイゲーム</h2>
        <p>参加者を待っています...</p>
    </div>
</template>

<!-- ゲーム中 -->
<template x-if="phase === 'ANSWERING'">
    <div class="glass p-6 rounded-2xl">
        <h2 class="text-xl font-bold" x-text="getCurrentQuestion()"></h2>
        <!-- ゲームUI -->
    </div>
</template>

<!-- 結果 -->
<template x-if="phase === 'RESULT'">
    <div class="glass p-6 rounded-2xl">
        <h2>結果発表！</h2>
        <button @click="nextRound" class="btn-primary">次のラウンドへ</button>
    </div>
</template>
{% endblock %}
```

### プレイヤー画面 (player.html)

```html
{% extends "base-player.html" %}

{% block head %}
<script>
function playerApp() {
    return {
        ...basePlayerApp(),

        // ゲーム固有の状態
        myAnswer: '',
        myGameState: null,

        onStateUpdate(data) {
            this.myGameState = data.game_state;
        },

        submitAnswer() {
            if (!this.myAnswer.trim()) return;
            this.sendMessage('SUBMIT_ANSWER', { answer: this.myAnswer });
            this.myAnswer = '';
        }
    };
}
</script>
{% endblock %}

{% block game_content %}
<!-- 回答入力 -->
<template x-if="phase === 'ANSWERING' && !hasAnswered">
    <div class="glass p-6 rounded-2xl w-full">
        <h2 class="text-lg font-bold mb-4" x-text="myGameState?.question"></h2>
        <input
            type="text"
            x-model="myAnswer"
            placeholder="回答を入力..."
            class="w-full mb-4"
        >
        <button
            @click="submitAnswer"
            :disabled="!myAnswer.trim()"
            class="btn-primary w-full"
        >
            回答する
        </button>
    </div>
</template>

<!-- 回答済み -->
<template x-if="phase === 'ANSWERING' && hasAnswered">
    <div class="text-center animate-pulse-slow">
        <div class="text-6xl mb-4">✅</div>
        <p>回答しました！他のプレイヤーを待っています...</p>
    </div>
</template>
{% endblock %}
```

---

## JavaScript連携

### 使用可能な変数（Alpine.js）

#### 共通
| 変数 | 型 | 説明 |
|------|-----|------|
| `ws` | WebSocket | WebSocket接続 |
| `roomId` | string | ルームID |
| `clientId` | string | クライアントID |
| `phase` | string | 現在のフェーズ |
| `players` | object | プレイヤー辞書 |
| `config` | object | ゲーム設定 |
| `gameState` | object | ゲーム状態 |

#### プレイヤー専用
| 変数 | 型 | 説明 |
|------|-----|------|
| `hasJoined` | boolean | 参加済みか |
| `playerName` | string | 自分の名前 |
| `myScore` | number | 自分のスコア |
| `hasAnswered` | boolean | 回答済みか |

### メッセージ送信

```javascript
// 基本形
this.sendMessage('MESSAGE_TYPE', { key: 'value' });

// 例
this.sendMessage('SUBMIT_ANSWER', { answer: this.myAnswer });
this.sendMessage('BUZZ', {});
this.sendMessage('VOTE', { target: selectedPlayerId });
```

### 状態更新フック

```javascript
onStateUpdate(data) {
    // サーバーからSTATE_UPDATE受信時に呼ばれる
    // data構造:
    // {
    //   room_id: "XXXXX",
    //   phase: "ANSWERING",
    //   players: { "P-xxx": { name, score, ... } },
    //   config: {},
    //   game_state: { /* ゲーム固有 */ }
    // }

    this.myGameState = data.game_state;
}
```

### フェーズ変更フック（プレイヤー用）

```javascript
onPhaseChange(oldPhase, newPhase) {
    // デフォルトでバイブレーション
    if (newPhase === 'ANSWERING') {
        this.vibrate(200);
    }
}
```

### 注意: getterの制限

スプレッド演算子でコピーされる側（`...` の中）のgetterは、コピー時点の値で固定されます。

`baseHostApp()` の `playerList` / `playerCount` / `isLobby` / `isGameActive` と、`basePlayerApp()` の `myPlayer` / `otherPlayers` / `myRank` / `isLobby` / `isWaiting` は、状態を受信するたびに更新される通常の値なので、そのまま使えます。

```javascript
// NG: 共通部品のgetterは、スプレッドすると固定値になる
const shared = () => ({ get total() { return Object.keys(this.players).length; } });
function hostApp() {
    return { ...baseHostApp(), ...shared() };
}

// OK: 返すオブジェクトに直接書いたgetterは動的に機能する
function hostApp() {
    return {
        ...baseHostApp(),
        get total() { return Object.keys(this.players).length; }
    };
}
```

---

## デバッグとテスト

### サーバーログ

`app.py`のDEBUGログでメッセージの送受信を確認：

```
[DEBUG] Received from P-xxx: SUBMIT_ANSWER {'answer': 'test'}
[DEBUG] Result: True, Players: ['P-xxx', 'P-yyy']
```

### ブラウザコンソール

`base-host.js`/`base-player.js`のログ：

```
[PartyBox] Host init: XXXXX
[PartyBox] WebSocket connected
[PartyBox] Received: STATE_UPDATE {...}
[PartyBox] Sending: SUBMIT_ANSWER {...}
```

### 複数クライアントでのテスト

1. ブラウザの複数タブでホスト/プレイヤーを開く
2. シークレットウィンドウで別プレイヤーとして参加
3. スマートフォンの実機でQRコードから参加

### 状態の確認

ブラウザコンソールでAlpine.jsの状態を確認：

```javascript
// 現在の状態を取得
Alpine.$data(document.querySelector('[x-data]'))

// 特定のプロパティを確認
Alpine.$data(document.querySelector('[x-data]')).players
Alpine.$data(document.querySelector('[x-data]')).gameState
```

---

## ベストプラクティス

### 1. フェーズ設計

```
LOBBY → INSTRUCTION → ANSWERING → JUDGING → RESULT
  ↑                                            │
  └────────────── RESET_GAME ──────────────────┘
```

- 各フェーズで「誰が何をできるか」を明確に
- フェーズ変更時に必要な状態リセットを忘れずに

### 2. 状態設計

```python
class MyGameState(BaseModel):
    # ラウンド状態（毎ラウンドリセット）
    current_question: str = ""
    answers: Dict[str, str] = {}

    # ゲーム進行状態
    round_number: int = 1
    total_rounds: int = 5

    # 永続状態（ゲームリセットまで保持）
    # → Player.score を使用
```

### 3. メッセージ命名規則

```
# プレイヤー → サーバー
SUBMIT_*    # 入力送信
VOTE_*      # 投票
SELECT_*    # 選択
BUZZ        # 早押し

# ホスト → サーバー
START_GAME
RESET_GAME
NEXT_*      # 次のフェーズへ
SKIP_*      # スキップ
```

### 4. エラーハンドリング

```python
def process_message(self, room, client_id, msg_type, payload) -> bool:
    if msg_type == "SUBMIT_ANSWER":
        # バリデーション
        if room.phase != Phase.ANSWERING.value:
            return False  # 無視

        player = room.players.get(client_id)
        if not player or player.has_answered:
            return False  # 無視

        # 処理
        ...
        return True
```

### 5. プレイヤー体験

- フェーズ変更時にバイブレーション
- 待機状態では `animate-pulse-slow` でフィードバック
- 成功/失敗時に `animate-pop-in` / `animate-shake`
- ボタンは大きく、タップしやすく

---

## 参考：サンプルゲーム

### 早押しクイズ (examples/quiz)

- フェーズ: LOBBY → ANSWERING → JUDGING → RESULT → (次の問題)
- メッセージ: `BUZZ`, `SUBMIT_ANSWER`, `NEXT_QUESTION`
- 特徴: 早押し判定、正解/不正解表示

### 実装のポイント

1. `buzzer_winner` を `game_state` で管理
2. 早押し成功者のみ回答可能に
3. ホストが正解を見れるようにフィルタリング

---

## 次のステップ

- [デザインカスタマイズ仕様書](./design-customization.md) - UIのカスタマイズ方法
- サンプルコード: `examples/quiz/` を参考に
