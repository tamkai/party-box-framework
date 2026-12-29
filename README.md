# Party Box Framework

スマホをQRコードでつなぎ、大きい画面（親機）と一緒に使うアプリの土台です。パーティーゲームにも、投票や意見集めのようなワークショップの道具にも使えます。

- **部屋とQRコード**：部屋をつくり、スマホで読み取って参加する
- **自動の再接続**：電波が切れたり画面を消したりしても、同じ人として続きに戻る
- **同期と保存**：状態は全員に届く。見せる内容は人ごとに変えられる
- **3Dはオプション**：three.js の部品は、使うアプリだけが読み込む

サーバーは2種類あり、画面側の土台（`party_box/ui/static/kit/`）は共通です。新しく作るときは Cloudflare 版を使います。

| | 置き場所 | 使っているもの |
|---|---|---|
| Cloudflare 版（JavaScript） | `cloudflare/` | [電気椅子ゲーム、欲ばりエレベーター](https://github.com/tamkai/electric-chair-game) |
| Python 版（FastAPI） | `party_box/` | 電気椅子ゲームの Render 版 |

## サンプルを動かす

3Dなしの「みんなの声」（問いを出し、名前なしで意見と共感を集める）です。

    npm install
    npm run example    # http://localhost:8787/ を開く

同じWi-Fiのスマホで試すときは `npm run example -- --ip 0.0.0.0` で起動し、`http://<PCのIPアドレス>:8787/` をPCで開きます。

## 新しいアプリを作る（Cloudflare 版）

`examples/voices/` がひな形です。別のリポジトリからは、版（コミット）を固定して使います。

    npm install github:tamkai/party-box-framework#<コミット>

固定しておけば、土台を直しても、公開中のアプリは番号を上げるまで変わりません。

**1. 部屋**：アプリごとに決めるのは次の3つだけです。接続・保存・再接続・片づけは `BaseRoom` が受け持ちます。

```js
import { BaseRoom, isHost } from 'party-box/room';

export class CounterRoom extends BaseRoom {
  emptyRoom() { return { count: 0 }; }                                   // 新しい部屋の中身
  handle(who, type) {                                                    // 届いた操作。変えたら true
    if (type !== 'PUSH' || isHost(who)) return false;
    this.room.count++;
    return true;
  }
  stateFor(online) { return (who) => ({ count: this.room.count }); }     // その人に見せる状態
}
```

最後の操作から24時間たち、誰もいない部屋は消えます。変えるときは `static keepMs` を書きます。

**2. 入口**：アドレスの先頭と部屋を結びます。

```js
import { createWorker } from 'party-box/worker';

export { CounterRoom } from './room.js';
export default createWorker({ apps: { counter: 'COUNTER_ROOM' }, home: 'counter' });
```

**3. 画面**：`_pages/<アプリ>/host.html`（親機）と `play.html`（スマホ）を置きます。

```js
import { RoomConnection, myId, roomIdFromPath } from '../static/framework/kit/room.js';

const net = new RoomConnection(roomIdFromPath(), myId(), { onState: (state) => { /* 描く */ } });
net.send('PUSH');
```

**4. 組み立て**：`copyKit` が画面側の土台を配信用フォルダに置きます。3Dを使うアプリだけ `with3d` を付けます。

```js
import { copyKit } from 'party-box/build';

await copyKit('dist/counter');                     // 部屋とQRだけ
await copyKit('dist/counter', { with3d: true });   // 3Dも使う
```

部品の一覧は [kit/README.md](party_box/ui/static/kit/README.md) にあります。

---

# Python 版

## クイックスタート

### 1. インストール

```bash
pip install -r requirements.txt
```

### 2. サンプルゲームを起動

```bash
cd example_game
pip install -r requirements.txt
python main.py
```

### 3. ブラウザでアクセス

- ホスト: http://localhost:8000
- 「ゲームを作成」をクリック
- QRコードをスマートフォンで読み取り

## 新しいゲームを作る

### ディレクトリ構成

```
my_game/
├── game/
│   ├── __init__.py
│   ├── models.py    # ゲーム状態の定義
│   └── engine.py    # ゲームロジック
├── templates/
│   ├── host.html    # ホスト画面
│   └── player.html  # プレイヤー画面
└── main.py          # エントリーポイント
```

### 最小実装例

```python
# game/models.py
from pydantic import BaseModel

class MyGameState(BaseModel):
    current_word: str = ""
    scores: dict = {}

# game/engine.py
from party_box import BaseGameEngine, Room, Phase

class MyGameEngine(BaseGameEngine):
    def __init__(self):
        super().__init__()
        self.name = "マイゲーム"
        self.min_players = 2

    def setup(self, room: Room):
        room.game_state = MyGameState(current_word="Hello")
        room.phase = Phase.ANSWERING.value

    def process_message(self, room, client_id, msg_type, payload) -> bool:
        if msg_type == "GUESS":
            # ゲームロジック
            return True
        return False

# main.py
from party_box import create_app
from game.engine import MyGameEngine

app = create_app(
    game_engine=MyGameEngine(),
    title="マイゲーム",
    templates_dir="templates",
)
```

## API リファレンス

### BaseGameEngine

全ゲームの基底クラス。

| メソッド | 説明 |
|---------|------|
| `setup(room)` | ゲーム開始時の初期化 |
| `process_message(room, client_id, msg_type, payload)` | メッセージ処理 |
| `get_filtered_view(room, viewer_id)` | 状態フィルタリング |
| `on_player_join(room, player_id, name)` | プレイヤー参加時 |
| `on_player_leave(room, player_id)` | プレイヤー退出時 |

### Phase

標準的なゲームフェーズ。

| フェーズ | 説明 |
|---------|------|
| `LOBBY` | 待機中 |
| `INSTRUCTION` | ルール説明 |
| `ANSWERING` | 入力・アクション中 |
| `JUDGING` | 判定中 |
| `RESULT` | 結果表示 |

### 共通メッセージ

フレームワークが自動処理するメッセージ。

| Type | 方向 | 説明 |
|------|------|------|
| `JOIN` | Player→Server | 参加 |
| `START_GAME` | Host→Server | ゲーム開始 |
| `RESET_GAME` | Host→Server | リセット |
| `UPDATE_CONFIG` | Host→Server | 設定変更 |
| `STATE_UPDATE` | Server→All | 状態同期 |

## テスト

```bash
pip install -e . -r requirements-dev.txt
pytest          # Python 版
npm test        # Cloudflare 版と画面側の土台
```

プルリクエストごとに GitHub Actions でも実行します。依存関係は固定せず、毎回最新版で確認します。

## ライセンス

MIT
