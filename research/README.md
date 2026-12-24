# Research

| Page | What it answers |
|---|---|
| [RESULTS.md](RESULTS.md) | How good is the emotion model, and against what? |
| [DATA.md](DATA.md) | What was the conversation model trained on? |
| [METHOD.md](../docs/METHOD.md) | How does each step of Lumora work? |
| [ETHICS.md](../docs/ETHICS.md) | What is stored, and what must not be claimed? |

| File | What it does |
|---|---|
| `train.py SEED` | Fine-tunes RoBERTa on EmpatheticDialogues (32 feelings). The test part is read once, at the end |
| `tables.py`, `tables.json` | Every number in RESULTS.md, with 95% intervals |
| `charts.py`, `figures/` | The charts |
| `baseline.py` | Word counting on the same labels |
| `old_bert.py`, `old-bert.json` | Tests the project's earlier BERT tagger |
| `compare.py` | Old and new model side by side, and the choice of the 60% limits |
| `pleasant.py` | How sure the model must be before it calls something pleasant |
| `emotion-seed1.json` | Results of the training run |

EmpatheticDialogues is licensed for non-commercial use only (CC BY-NC 4.0). Treat the model trained on it the same way.
