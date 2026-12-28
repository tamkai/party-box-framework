"""サンプルクイズを開始から終了まで進める。"""


def test_quiz_from_start_to_finish(open_client):
    host = open_client("HOST-1")
    players = {"P-1": open_client("P-1"), "P-2": open_client("P-2")}
    everyone = [host, *players.values()]
    for player_id, player in players.items():
        player.send("JOIN", name=f"プレイヤー{player_id}")
    host.wait_for(lambda s: len(s["players"]) == 2)

    host.send("START_GAME")

    # 1問ごとの (早押しする人, 正解するか)
    turns = [("P-1", True), ("P-2", True), ("P-1", False), ("P-2", True), ("P-1", False)]
    scores = {"P-1": 0, "P-2": 0}
    asked = set()

    for number, (winner, answers_correctly) in enumerate(turns, start=1):

        def in_phase(phase):
            return lambda s: s["phase"] == phase and s["game_state"]["question_number"] == number

        question = host.wait_for(in_phase("ANSWERING"))["game_state"]
        assert question["total_questions"] == len(turns)
        text = question["current_question"]["text"]
        answer = question["current_question"]["answer"]
        assert text not in asked, "同じ問題が2回出た"
        asked.add(text)
        for player in players.values():
            shown = player.wait_for(in_phase("ANSWERING"))["game_state"]["current_question"]
            assert shown["text"] == text
            assert shown["answer"] == "???"

        players[winner].send("BUZZ")
        for client in everyone:
            state = client.wait_for(in_phase("JUDGING"))
            assert state["game_state"]["buzzer_winner_id"] == winner

        players[winner].send("SUBMIT_ANSWER", answer=answer if answers_correctly else "まちがい")
        scores[winner] += answers_correctly
        for client in everyone:
            state = client.wait_for(in_phase("RESULT"))
            assert state["game_state"]["is_correct"] is answers_correctly
            assert {pid: p["score"] for pid, p in state["players"].items()} == scores

        host.send("NEXT_QUESTION")

    for client in everyone:
        state = client.wait_for(lambda s: s["game_state"]["question_number"] > len(turns))
        assert state["phase"] == "RESULT"
        assert state["game_state"]["current_question"] is None
        assert {pid: p["score"] for pid, p in state["players"].items()} == {"P-1": 1, "P-2": 2}

    host.send("RESET_GAME")
    for client in everyone:
        state = client.wait_for(lambda s: s["phase"] == "LOBBY")
        assert state["players"] == {}
