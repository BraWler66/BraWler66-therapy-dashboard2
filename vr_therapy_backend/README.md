# Lumora: backend

Runs the AI models, keeps sessions in SQLite, watches for signs of danger and writes reports (FastAPI).

    pip install -r requirements.txt
    python main.py

Copy `.env.example` to `.env` first. `python -m tools.check_config` checks the settings without
starting. The models that run on this computer are explained in [LOCAL_AI.md](LOCAL_AI.md).

## Where things are

Start with `main.py` for the API and `session/pipeline.py` for what happens in a visit.

| Path | What it does |
|---|---|
| `main.py` | Starts the backend, and the API for the game |
| `config.py` | Settings, the six questions and their points |
| **`ai/`** | **The models, one file each** |
| `ai/conversation.py` | Mistral 7B writes Noor's replies |
| `ai/emotion.py` | RoBERTa names the feeling |
| `ai/analyzer.py` | T5-large finds the underlying cause |
| `ai/scorer.py` | TextCNN scores answers in the person's own words |
| `ai/speech.py` | Whisper listens and Kokoro speaks |
| `ai/deepseek.py` | Optional cloud model |
| `ai/local_models.py`, `ai/model_loading.py`, `ai/base.py` | Running the models on this PC, and shared parts |
| **`session/`** | **One visit from start to finish** |
| `session/pipeline.py` | The steps, prepared replies, and removing personal details |
| `session/safety.py` | Finds messages that suggest danger |
| `session/simulations.py`, `session/simulation_codes.py` | The places, and the rules that choose one |
| `session/model_trace.py` | Records what each model did and how long it took |
| `session/reports.py`, `session/pdf_report.py` | Reports |
| **`api/`** | **The API for the website** |
| `api/visitor.py`, `api/web_sessions.py` | Entering, talking and reports |
| `api/admin_accounts.py`, `api/admin_overview.py` | The admin area |
| `api/game_schemas.py`, `api/dashboard_schemas.py` | The shape of requests and answers |
| **`storage/`** | The SQLite database |
| **`common/`** | Sign-in and logging |
| **`tools/`** | Small commands: check the settings, try the emotion reader, make test users |
| **`tests/`** | `python -m pytest tests` |
