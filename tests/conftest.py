import os

os.environ.setdefault("TESTING", "true")
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/test.db")

from pathlib import Path

Path("data").mkdir(exist_ok=True)
