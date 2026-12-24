# Results: the emotion model

All numbers come from the test part of [EmpatheticDialogues](https://github.com/facebookresearch/EmpatheticDialogues):
2,547 conversations the model never saw in training. Each has a described situation and a first chat
message, so both are tested. Square brackets hold 95% intervals (5,000 bootstrap samples).

## All 32 feelings

| Test | Method | 32 feelings | F1 | 8 groups | F1 |
|---|---|---|---|---|---|
| Described situations | **RoBERTa** | **60.7%** [58.9, 62.6] | 0.597 | **84.7%** [83.3, 86.1] | 0.813 |
| | Word counting | 47.5% [45.6, 49.5] | 0.470 | 73.5% [71.7, 75.2] | 0.686 |
| First chat messages | **RoBERTa** | **50.6%** [48.6, 52.6] | 0.496 | **77.2%** [75.6, 78.9] | 0.730 |
| | Word counting | 40.7% [38.8, 42.6] | 0.402 | 68.2% [66.4, 70.0] | 0.624 |

F1 is the average over all feelings or groups, each counted equally. Always guessing the largest
group would be right 40.1% of the time. Word counting is TF-IDF with logistic regression, trained on
the same data.

## Against the earlier BERT

The project's first emotion model used 55 other labels. 25 feelings exist in both, so the two are
compared on those only (2,025 conversations).

![Accuracy of the three methods](figures/comparison.png)

| Test | RoBERTa | Word counting | Earlier BERT |
|---|---|---|---|
| Described situations | **67.5%** [65.5, 69.6] | 53.3% [51.1, 55.4] | 42.4% [40.2, 44.5] |
| First chat messages | **57.1%** [54.9, 59.3] | 46.2% [44.1, 48.3] | 41.2% [39.1, 43.5] |

On described situations, RoBERTa alone was right 666 times and BERT alone 157 times. All four
differences are larger than chance would explain (exact McNemar test, p < 0.001). The comparison
favours RoBERTa: it was trained on this dataset, while BERT was trained for a wider set of labels.

## Which groups get mixed up

![Confusion between the eight groups](figures/confusion.png)

About one in ten anxious situations is called *positive*. For a companion like Noor that is the worst
kind of mistake, so Lumora only accepts *positive* at 90% certainty.

## Each feeling

![F1 score of each feeling](figures/feelings.png)

Close neighbours are the hardest: *angry* against *furious* and *annoyed*, *ashamed* against
*guilty* and *embarrassed*. This is why Lumora falls back to the group.

## What the person sees

With [the rule for staying silent](../docs/METHOD.md#when-the-emotion-model-speaks-and-when-it-stays-silent):

| Test | Names something | Names the exact feeling | Right when it names something |
|---|---|---|---|
| Described situations | 75.6% | 51.2% | 81.4% |
| First chat messages | 69.7% | 44.2% | 75.1% |

## Limits

- One training run. Other random seeds may give slightly different numbers.
- Conversations written by crowd workers in English, not therapy sessions or speech.
- The other trained models (Mistral, T5, TextCNN) have not been tested on data labelled by people.

## Repeat it

    pip install -r requirements.txt
    set LUMORA_RESEARCH=path\to\folder
    python train.py 1
    python tables.py
    python charts.py

The folder needs `data/ed/empatheticdialogues/{train,valid,test}.csv`. `tables.py` also needs the
earlier BERT in `old-bert`. Its results are saved in [tables.json](tables.json).
