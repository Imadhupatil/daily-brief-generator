from pathlib import Path

from dotenv import load_dotenv

# Load the repo-root .env (one level above backend/) so integration tests
# that need a real OPENAI_API_KEY can find it when pytest is invoked from
# the repo root.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
