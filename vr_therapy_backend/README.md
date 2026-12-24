# Lumora: backend

Runs the AI models, keeps sessions in SQLite, watches for signs of danger and writes reports (FastAPI).

    pip install -r requirements.txt
    python main.py

Copy `.env.example` to `.env` first. `python diagnose_config.py` checks the settings without
starting. The models that run on this computer are explained in [LOCAL_AI.md](LOCAL_AI.md).

| File | What it does |
|---|---|
| `main.py` | The API for the game and the website |
| `dashboard_endpoints.py`, `auth_utils.py` | People, admin pages and sign-in |
| `services.py`, `local_ai.py`, `model_loading.py` | The AI models |
| `pipeline.py` | The steps of a session, from talk to report |
| `simulations.py` | The places and the rules that choose one |
| `safety.py` | Finds messages that suggest danger, and removes personal details |
| `model_trace.py` | Records what each model did and how long it took |
| `reports.py` | Session reports |
| `database.py`, `models.py`, `dashboard_models.py` | Storage and data shapes |
| `config.py` | Settings |
| `tests/` | `python -m pytest tests` |

`bert_test.py` tries the emotion reader on one sentence. `demo_vr_therapy_standalone.py`,
`test_complete_pipeline.py` and `vr_pipeline_test_endpoint.py` are earlier demo and test tools.
