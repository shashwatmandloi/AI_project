# Placement and Interview Prep Assistant
    pip install -r requirements.txt pytest
    python make_data.py
    python -m pytest -q
    python server.py    # web UI at http://localhost:8000
    python bot.py       # terminal version
All data is synthetic. Copy .env.example to .env and add your Groq key for general answers (GROQ_MODEL overrides the model).
Definitions come live from the Microsoft Learn MCP server (needs internet) and suit Microsoft-documented topics best.
