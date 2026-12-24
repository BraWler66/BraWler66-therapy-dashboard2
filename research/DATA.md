# The merged conversation dataset

Ten public datasets were cleaned and merged into 1,042,243 rows with three columns: `role`, `content`
and `therapy_tags`. The merged file is not in this repository, because several sources limit how it may be shared.

| Dataset | What it holds | Licence stated by the source |
|---|---|---|
| [Counsel Chat](https://huggingface.co/datasets/nbertagnolli/counsel-chat) | Questions from the public, answered by counsellors | MIT (its GitHub repository) |
| [EmpatheticDialogues](https://huggingface.co/datasets/facebook/empathetic_dialogues) | Conversations about emotional situations | CC BY-NC 4.0 |
| Reddit Mental Health Data (Kaggle) | Public Reddit posts | Not confirmed |
| [DailyDialog](http://yanran.li/dailydialog.html) | Everyday conversations | CC BY-NC-SA 4.0 |
| [GoEmotions](https://huggingface.co/datasets/google-research-datasets/go_emotions) | Comments labelled with 27 emotions | Apache 2.0 |
| [MELD](https://github.com/declare-lab/MELD) | TV dialogue labelled with emotions | GPL 3.0 |
| [Blended Skill Talk](https://huggingface.co/datasets/ParlAI/blended_skill_talk) | Chatbot conversations | Unknown |
| [Persona-Chat](https://huggingface.co/datasets/AlekseyKorshuk/persona-chat) | Conversations between invented characters | Not stated |
| [MultiMedQA](https://huggingface.co/datasets/openlifescienceai/multimedqa) | Medical questions and answers | Not stated |
| [TyDi QA](https://huggingface.co/datasets/khalidalt/tydiqa-primary) | Questions and answers in many languages | Apache 2.0 |

## Known limits

- 503,716 texts are unique, about 48% of the rows.
- 185,586 rows (about 18%) hold only an empty `[Context]:` label.
- 65% of rows share one tag, `counseling-fundamentals`, and another 10% have none.
- Some sources contain the public words of real people, so the text should be treated with care.

These figures come from the project's own dataset report.
