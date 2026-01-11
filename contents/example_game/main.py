"""
Quiz Game - Example Party Box Application

This demonstrates how to create a game using the Party Box framework.
"""

from pathlib import Path
from party_box import create_app
from game import QuizEngine

# Create the game engine
engine = QuizEngine()

# Create the FastAPI app
app = create_app(
    game_engine=engine,
    title="早押しクイズ",
    templates_dir=str(Path(__file__).parent / "templates"),
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
