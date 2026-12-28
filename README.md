# Party Box Framework

ホスト/プレイヤー型のマルチプレイヤーパーティゲームを簡単に構築できるフレームワーク。

## 特徴

- **WebSocket双方向通信**: リアルタイムな状態同期
- **QRコード参加**: スマートフォンから簡単に参加
- **ホスト/プレイヤー分離**: 役割に応じた画面表示
- **プレイヤー別フィルタリング**: 機密情報の自動隠蔽
- **再接続対応**: 切断時も自動復帰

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
pytest
```

プルリクエストごとに GitHub Actions でも実行します。依存関係は固定せず、毎回最新版で確認します。

## ライセンス

MIT
