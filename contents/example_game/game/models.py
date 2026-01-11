"""
Quiz game state models.
"""

from pydantic import BaseModel
from typing import Optional, List


class Question(BaseModel):
    """A quiz question."""
    text: str
    answer: str
    choices: List[str] = []  # Optional multiple choice


class QuizState(BaseModel):
    """State for the quiz game."""

    # Current question
    current_question: Optional[Question] = None
    question_number: int = 0
    total_questions: int = 5

    # Buzzer state
    buzzer_winner_id: Optional[str] = None
    buzzer_winner_name: Optional[str] = None

    # Answer state
    submitted_answer: Optional[str] = None
    is_correct: Optional[bool] = None

    # Question list
    questions: List[Question] = []
    used_question_indices: List[int] = []

    def reset_for_question(self):
        """Reset state for a new question."""
        self.buzzer_winner_id = None
        self.buzzer_winner_name = None
        self.submitted_answer = None
        self.is_correct = None
