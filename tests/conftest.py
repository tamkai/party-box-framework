"""サンプルクイズを本物の uvicorn で起動し、ブラウザと同じ HTTP と WebSocket でつなぐ。"""

import json
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
from websockets.sync.client import connect

EXAMPLE_GAME = Path(__file__).parent.parent / "example_game"
TIMEOUT = 5


class Client:
    """画面1つ分の WebSocket 接続。"""

    def __init__(self, address, room_id, client_id):
        self.client_id = client_id
        # proxy=None: 開発環境のプロキシ設定に影響されないようにする
        self.ws = connect(f"ws://{address}/ws/{room_id}/{client_id}", proxy=None)

    def send(self, msg_type, **data):
        self.ws.send(json.dumps({"type": msg_type, "data": data}))

    def wait_for(self, condition):
        """条件を満たす状態が届くまで待って返す。届かなければ失敗する。"""
        deadline = time.monotonic() + TIMEOUT
        state = None
        while True:
            try:
                message = self.ws.recv(timeout=max(0, deadline - time.monotonic()))
            except TimeoutError:
                pytest.fail(f"期待した状態が届きませんでした。最後の状態: {state}")
            state = json.loads(message)["data"]
            if condition(state):
                return state

    def states_during(self, seconds):
        """指定した秒数の間に届いた状態をすべて返す。"""
        deadline = time.monotonic() + seconds
        states = []
        while True:
            try:
                message = self.ws.recv(timeout=max(0, deadline - time.monotonic()))
            except TimeoutError:
                return states
            states.append(json.loads(message)["data"])

    def close(self):
        self.ws.close()


@pytest.fixture(scope="session")
def server(tmp_path_factory):
    """サーバーを起動し、"host:port" を返す。"""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    log_path = tmp_path_factory.mktemp("server") / "server.log"
    with log_path.open("w") as log:
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--port", str(port)],
            cwd=EXAMPLE_GAME,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + 20
            while True:
                try:
                    socket.create_connection(("127.0.0.1", port), timeout=1).close()
                    break
                except OSError:
                    if process.poll() is not None or time.monotonic() > deadline:
                        pytest.fail(f"サーバーが起動しません:\n{log_path.read_text()}")
                    time.sleep(0.1)
            yield f"127.0.0.1:{port}"
        finally:
            process.terminate()
            process.wait(timeout=10)
            # 失敗したテストがあるとき、pytest がこの出力を表示する
            print(log_path.read_text())


@pytest.fixture
def room_id():
    return uuid.uuid4().hex[:6].upper()


@pytest.fixture
def open_client(server, room_id):
    """接続を開く関数。開いた接続はテスト後にすべて閉じる。"""
    clients = []

    def open_(client_id, room=room_id):
        client = Client(server, room, client_id)
        clients.append(client)
        return client

    yield open_
    for client in clients:
        client.close()
