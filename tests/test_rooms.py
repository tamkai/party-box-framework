"""部屋の作成、参加、再接続。"""


def is_connected(state, player_id):
    return state["players"][player_id]["is_connected"]


def test_host_creates_room(open_client, room_id):
    host = open_client("HOST-1")

    state = host.wait_for(lambda s: True)

    assert state["room_id"] == room_id
    assert state["phase"] == "LOBBY"
    assert state["players"] == {}


def test_player_joins_room(open_client):
    host = open_client("HOST-1")
    player = open_client("P-1")

    player.send("JOIN", name="たろう")

    for client in (host, player):
        state = client.wait_for(lambda s: "P-1" in s["players"])
        assert state["players"]["P-1"]["name"] == "たろう"
        assert is_connected(state, "P-1")


def test_rooms_are_separate(open_client, room_id):
    player = open_client("P-1")
    player.send("JOIN", name="たろう")
    player.wait_for(lambda s: "P-1" in s["players"])

    other_host = open_client("HOST-2", room=room_id + "-2")

    assert other_host.wait_for(lambda s: True)["players"] == {}


def test_player_reconnects_with_name_and_score(open_client):
    host = open_client("HOST-1")
    player = open_client("P-1")
    player.send("JOIN", name="たろう")
    host.wait_for(lambda s: "P-1" in s["players"])
    host.send("START_GAME")
    question = host.wait_for(lambda s: s["phase"] == "ANSWERING")["game_state"]
    player.send("BUZZ")
    player.send("SUBMIT_ANSWER", answer=question["current_question"]["answer"])
    host.wait_for(lambda s: s["phase"] == "RESULT")

    player.close()
    host.wait_for(lambda s: not is_connected(s, "P-1"))
    player = open_client("P-1")

    for client in (host, player):
        state = client.wait_for(lambda s: is_connected(s, "P-1"))
        assert state["phase"] == "RESULT"
        assert state["players"]["P-1"]["name"] == "たろう"
        assert state["players"]["P-1"]["score"] == 1


def test_player_stays_connected_when_old_connection_closes_late(open_client):
    """回線の切り替えなどで、古い接続が閉じる前に新しい接続が開く場合。"""
    host = open_client("HOST-1")
    old = open_client("P-1")
    old.send("JOIN", name="たろう")
    host.wait_for(lambda s: "P-1" in s["players"])

    new = open_client("P-1")
    new.wait_for(lambda s: is_connected(s, "P-1"))
    old.close()

    states = host.states_during(0.5)
    assert all(is_connected(s, "P-1") for s in states), "参加中なのに切断扱いになった"
