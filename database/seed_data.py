"""Seed PostgreSQL/SQLite with the application demo content."""
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "backend"))
from app import create_app
from app.seed import seed_demo_data

app = create_app()
with app.app_context():
    seed_demo_data()
    print("EduMind demo data is ready.")
