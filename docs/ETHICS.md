# Privacy, safety and ethics

Lumora is a student research prototype. It is **not a medical device**, does not diagnose, and does
not replace a doctor or therapist.

## What happens to the data

| Data | What happens |
|---|---|
| Voice | Turned into text on the PC that runs Lumora. With an optional cloud key, audio goes to that service instead |
| Conversation text | **Stored** in a database file (SQLite) on that PC, so that sessions and reports can be opened again |
| Emails, Pakistani ID numbers and phone numbers | Removed by fixed patterns before storage. Names, places and other details are **not** removed |
| Model records | Stored without the person's words |

With the default local models, no conversation is sent to an online service. The database file is not encrypted by Lumora.

## Safety

- Fixed patterns, including some Roman Urdu, watch each message for signs of danger. They need no
  network and give the same result every time.
- They will miss some messages and flag some harmless ones. They are **not a clinical risk assessment**.
- When they match, the person sees a written safety message with emergency contacts, and the session is
  flagged for the administrator.

## Limits to state in any publication

- No patients and no recruited volunteers have tested Lumora. There is no evidence yet that it helps.
- It understands English only.
- The emotion model was trained on short conversations written by crowd workers, not on therapy sessions.
- T5 and TextCNN were trained on examples written by another language model, so they copy its judgement,
  not a clinician's.
- Mistral's training data includes public posts by real people ([DATA.md](../research/DATA.md)).

## Before a study with people

1. Approval from an ethics committee, before recruiting anyone.
2. Written consent that explains the AI, what is stored and for how long, and the right to leave.
3. A trained person present, and a plan for when someone is in distress.
4. A validated questionnaire before **and** after, and a comparison group.
