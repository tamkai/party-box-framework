"""
Quiz game engine.
"""

import random
from typing import Optional

from party_box import BaseGameEngine, Room, Phase
from .models import QuizState, Question


# Sample questions
DEFAULT_QUESTIONS = [
    Question(text="日本の首都は？", answer="東京"),
    Question(text="1 + 1 = ?", answer="2"),
    Question(text="太陽系で最も大きい惑星は？", answer="木星"),
    Question(text="水の化学式は？", answer="H2O"),
    Question(text="「吾輩は猫である」の作者は？", answer="夏目漱石"),
    Question(text="日本で一番高い山は？", answer="富士山"),
    Question(text="世界で最も人口が多い国は？", answer="中国"),
    Question(text="光の速さはおよそ秒速何キロメートル？", answer="30万"),
    Question(text="日本の国花は？", answer="桜"),
    Question(text="「枕草子」の作者は？", answer="清少納言"),
]


class QuizEngine(BaseGameEngine):
    """
    Simple buzz-in quiz game.

    Flow:
    1. LOBBY - Wait for players
    2. INSTRUCTION - Show question
    3. ANSWERING - Players can buzz in
    4. JUDGING - Winner answers
    5. RESULT - Show if correct, update scores
    """

    def __init__(self, questions: Optional[list] = None):
        super().__init__()
        self.name = "早押しクイズ"
        self.min_players = 1
        self.max_players = 20
        self.questions = questions or DEFAULT_QUESTIONS

    def setup(self, room: Room) -> None:
        """Initialize quiz state."""
        state = QuizState(
            questions=self.questions.copy(),
            total_questions=min(5, len(self.questions))
        )
        room.game_state = state

        # Reset player scores
        for player in room.players.values():
            player.score = 0
            player.has_answered = False

        # Start first question
        self._next_question(room)

    def process_message(
        self,
        room: Room,
        client_id: str,
        msg_type: str,
        payload: dict
    ) -> bool:
        """Handle quiz-specific messages."""
        state: QuizState = room.game_state

        if msg_type == "BUZZ":
            return self._handle_buzz(room, client_id, state)

        if msg_type == "SUBMIT_ANSWER":
            answer = payload.get("answer", "")
            return self._handle_answer(room, client_id, answer, state)

        if msg_type == "NEXT_QUESTION":
            return self._next_question(room)

        return False

    def _handle_buzz(self, room: Room, client_id: str, state: QuizState) -> bool:
        """Handle a player pressing the buzzer."""
        # Only allow buzz during ANSWERING phase
        if room.phase != Phase.ANSWERING.value:
            return False

        # Only first buzzer wins
        if state.buzzer_winner_id is not None:
            return False

        # Record winner
        state.buzzer_winner_id = client_id
        player = room.players.get(client_id)
        state.buzzer_winner_name = player.name if player else "???"

        # Move to judging (answer input)
        room.phase = Phase.JUDGING.value

        return True

    def _handle_answer(
        self,
        room: Room,
        client_id: str,
        answer: str,
        state: QuizState
    ) -> bool:
        """Handle the buzzer winner submitting an answer."""
        # Only buzzer winner can answer
        if client_id != state.buzzer_winner_id:
            return False

        if room.phase != Phase.JUDGING.value:
            return False

        state.submitted_answer = answer

        # Check answer (simple contains check)
        correct_answer = state.current_question.answer.lower()
        submitted = answer.lower().strip()

        state.is_correct = correct_answer in submitted or submitted in correct_answer

        # Award points
        if state.is_correct:
            player = room.players.get(client_id)
            if player:
                player.score += 1

        # Move to result
        room.phase = Phase.RESULT.value

        return True

    def _next_question(self, room: Room) -> bool:
        """Move to the next question."""
        state: QuizState = room.game_state

        state.question_number += 1
        state.reset_for_question()

        # Reset player answered state
        for player in room.players.values():
            player.has_answered = False

        # Check if game is over
        if state.question_number > state.total_questions:
            # Game over - stay in result
            room.phase = Phase.RESULT.value
            state.current_question = None
            return True

        # Pick a random unused question
        available = [
            i for i in range(len(state.questions))
            if i not in state.used_question_indices
        ]

        if not available:
            # No more questions
            room.phase = Phase.RESULT.value
            return True

        idx = random.choice(available)
        state.used_question_indices.append(idx)
        state.current_question = state.questions[idx]

        # Show question (INSTRUCTION), then allow buzzing (ANSWERING)
        room.phase = Phase.ANSWERING.value

        return True

    def get_filtered_view(self, room: Room, viewer_id: str) -> dict:
        """Filter state for viewers."""
        data = room.get_view(viewer_id)
        is_host = viewer_id.startswith("HOST")

        # Hide answer from players
        if not is_host and data.get("game_state"):
            gs = data["game_state"]
            # The question list contains every answer, including upcoming ones
            gs.pop("questions", None)
            gs.pop("used_question_indices", None)
            if gs.get("current_question"):
                # Don't send answer to players during question
                if room.phase in [Phase.ANSWERING.value, Phase.JUDGING.value]:
                    gs["current_question"]["answer"] = "???"

        return data
