# Emotion model: training and results

`train.py SEED` fine-tunes RoBERTa on EmpatheticDialogues (32 feelings). Set `LUMORA_RESEARCH`
to a folder that holds `data/ed/empatheticdialogues/{train,valid,test}.csv`; the model is
saved in its `models` folder. The test split is read once, at the end.

`compare.py` compares it with the earlier BERT tagger on the labels they share, and checks the
rule Lumora uses to name a feeling. It needs the old model's `label_mappings.json` in
`old-bert/`. `emotion-seed1.json` holds the results of seed 1.

| Test (2,547 conversations never seen in training) | 32 feelings | 8 groups |
|---|---|---|
| Described situations | 60.7% | 84.7% |
| First chat messages | 50.6% | 77.2% |

These are the results of one training run. The dataset's licence (CC BY-NC 4.0) allows non-commercial use only.

| File | What it does |
|---|---|
| `train.py` | Trains and tests the emotion model |
| `baseline.py` | Word counting on the same labels, for comparison |
| `old_bert.py`, `old-bert.json` | Tests the project's earlier BERT tagger |
| `compare.py` | Old and new model side by side |
| `pleasant.py` | How sure the model must be before it calls something pleasant |
