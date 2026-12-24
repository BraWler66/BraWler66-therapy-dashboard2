# How Lumora works, step by step

This page describes the system precisely enough to be cited or rebuilt. Each step names the file that does it,
inside `vr_therapy_backend` unless it says otherwise.

## A session

| Step | What happens | Where |
|---|---|---|
| 1. Speak | Whisper small.en turns speech into text on the same PC | `ai/speech.py` |
| 2. Safety check | Fixed patterns look for suicide, self-harm, harm to others and immediate danger. On a match, a written safety message replaces the reply | `session/safety.py` |
| 3. Name the feeling | RoBERTa reads the message and names one of 32 feelings, one of 8 groups, or nothing | `ai/emotion.py` |
| 4. Reply | Mistral 7B Instruct v0.2 with a LoRA adapter writes the reply (up to 90 tokens, temperature 0.7), and Kokoro speaks it | `ai/conversation.py`, `ai/speech.py` |
| 5. Understand | At the end of the talk, T5-large writes the underlying cause and a summary | `ai/analyzer.py` |
| 6. Choose a place | Written rules combine the cause, the summary, the feelings and the person's own words | `session/simulations.py` |
| 7. Exercise | A guided exercise with written guidance: breathing, a resting gaze, or placing a thought on a leaf | `vr_unity` |
| 8. Six questions | Ready-made answers have fixed points (10, 7.5, 5 and so on). Answers in the person's own words are scored by TextCNN | `config.py`, `ai/scorer.py` |
| 9. Report | The score, the reasons and each model's part are shown and saved | `session/reports.py`, `session/model_trace.py` |

An optional cloud key (DeepSeek) can polish replies and propose a place. No results in this
repository used it.

## When the emotion model speaks, and when it stays silent

RoBERTa gives a probability to each of 32 feelings. A group's probability is the sum of its feelings.

1. If the most likely group is *positive* but below 90%, it names nothing. Calling distress
   "positive" is the most harmful mistake here.
2. Otherwise, if one feeling reaches 60%, it names that feeling.
3. Otherwise, if one group reaches 60%, it names the group.
4. Otherwise it names nothing.

The effect of this rule is measured in [RESULTS.md](../research/RESULTS.md).

## Choosing the place

Each place has a list of keywords and of feelings. For each place:

    score = matching feelings + 2 x (keywords in the analysis + keywords in the person's own words)

The highest score wins. A tie goes to the place whose keyword comes first in the analysis. With no
match at all, the gentlest place, the shore, is used. The reason is saved and shown to the person.
Rules were chosen over a model for this step because they can be read, tested and explained.

## The score

The six answers are scored from 0 to 10 and weighted into one number out of 100:

| Question | Weight |
|---|---|
| Overall experience | 20% |
| Physical health | 15% |
| State of mind | 25% |
| Handling challenges | 20% |
| Emotions | 10% |
| Unmet expectations | 10% |

The project chose these weights. They are **not a validated clinical scale**, and the score is asked
once, after the session, so on its own it cannot show that a person improved.

## What is recorded about the models

For every model run Lumora stores the step, where it ran, the time it took, a short result, its
confidence and whether it worked. The words a person says are not part of that record.
