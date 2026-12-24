# Lumora

**An AI you can talk to, that takes you somewhere calm.**

You sit down with Noor, an AI companion, and say what is on your mind. She listens, understands
what is underneath, and takes you to a place made for it: a shore before sunrise, a lake of
stars or a forest stream. When you come back, six questions become one score, and you can see
what every AI model did.

Lumora runs in a web browser, on Windows, and as an app built for Meta Quest 3.

[How it works](docs/METHOD.md) · [Results](research/RESULTS.md) · [Data](research/DATA.md) · [Privacy and ethics](docs/ETHICS.md) · [How to play](HOW%20TO%20PLAY.md) · [Cite](CITATION.cff)

![Noor's room](docs/images/room.jpg)

| The shore | The lake of stars | The forest stream |
|---|---|---|
| ![The shore](docs/images/shore.jpg) | ![The lake](docs/images/lake.jpg) | ![The forest](docs/images/forest.jpg) |
| Breathe with the sea while the sun rises | Rest your eyes on one star | Put a hard thought on a leaf and let it go |

| Noor recommends a place | Six questions when you return |
|---|---|
| ![Recommendation](docs/images/recommendation.jpg) | ![Questions](docs/images/questions.jpg) |

> Lumora is a student research prototype. It is not a medical device, and Noor is not a doctor.
> If you are in danger, call your local emergency number (1122 in Pakistan).

## How it works

```mermaid
flowchart LR
  you([You speak]) --> W[Whisper<br/>speech to text]
  W --> R[RoBERTa<br/>names the feeling]
  W --> M[Mistral 7B + LoRA<br/>finds the words]
  M --> K[Kokoro<br/>gives Noor a voice]
  K --> you
  R --> T[T5-large<br/>finds what is underneath]
  W --> T
  T --> C{Written rules<br/>choose the place}
  C --> P[Shore, lake or forest]
  P --> Q[Six questions]
  Q --> S[Fixed scale or TextCNN<br/>one score out of 100]
```

| Model | Job | Trained for Lumora |
|---|---|---|
| Whisper small.en | Turns speech into text | No |
| RoBERTa | Names one of 32 feelings, or stays silent when unsure | Yes |
| Mistral 7B Instruct v0.2 | Writes Noor's replies | Yes, with LoRA |
| T5-large | Finds the underlying cause and writes a summary | Yes |
| Kokoro | Speaks the replies | No |
| TextCNN | Scores answers given in your own words | Yes |

- **It runs on one PC.** No paid AI service is needed; optional cloud keys can replace some parts.
- **Some things are written, not generated:** the choice of place, the exercise guidance, the
  points for ready-made answers, and the message shown when someone may be in danger.
- **Every model run is recorded** with its result and time, and shown at the end of a session.

### Training data

| Model | Trained on |
|---|---|
| RoBERTa | [EmpatheticDialogues](https://github.com/facebookresearch/EmpatheticDialogues), public conversations written for research |
| T5-large, TextCNN | Synthetic examples written by DeepSeek, not real patients |
| Mistral 7B (LoRA) | Ten public datasets merged into about 1.04 million rows ([list and limits](research/DATA.md)) |

## Results so far

The emotion model, on conversations it had never seen (one training run):

| Test | 32 feelings | 8 groups |
|---|---|---|
| Described situations | 60.7% | 84.7% |
| First chat messages | 50.6% | 77.2% |

On the 25 feelings it shares with the project's earlier BERT model, it is right 67.5% of the
time, against 42.4%. Scripts and full results are in [research](research).

**Known limits:** English only. Lumora has not been tested with patients or in a clinical study,
so there is no evidence yet that it helps ([more](docs/ETHICS.md)).
The TextCNN score was not reliable in a small check. The Quest build has not yet been tried on
a headset.

## What is in here

| Folder | What it is |
|---|---|
| [`vr_unity`](vr_unity) | The game: Noor, her room and the three places (Unity 6000.3.31f1) |
| [`therapy-dashboard`](therapy-dashboard) | The website and admin area (Next.js) |
| [`vr_therapy_backend`](vr_therapy_backend) | The models, sessions, safety checks and reports (FastAPI, SQLite) |
| [`research`](research) | Data, training, results and charts of the emotion model |
| [`marketing`](marketing) | Cover, launch post and how the video is made |
| [`docs`](docs) | The method, privacy and ethics, and pictures of the game |

## Run it

You need Windows, Python 3.11, Node.js, about 5 GB of free memory and, for Mistral, a graphics
card with 6 GB.

1. **Models.** They are several gigabytes, so they are not in this repository. The public ones
   and their links are in [LOCAL_AI.md](vr_therapy_backend/LOCAL_AI.md). The models trained for
   Lumora are not published; their folders are listed in `vr_therapy_backend/.env.example`.
   Without Mistral, Noor uses prepared replies.
2. **Backend.** In `vr_therapy_backend`, copy `.env.example` to `.env`, fill in `JWT_SECRET_KEY`
   and `ADMIN_ACCESS_CODE`, then run `pip install -r requirements.txt`.
3. **Website.** In `therapy-dashboard`, run `npm install`.
4. **Browser game.** Open `vr_unity` in Unity and choose *Lumora > 5 Build for browsers*. It
   builds into the website.
5. **Start.** Double-click `Start Lumora.bat`. The website opens when Noor is ready.

[HOW TO PLAY.md](HOW%20TO%20PLAY.md) explains a session and the controls. To run the backend's
tests: `python -m pytest tests` in `vr_therapy_backend`.

**Before putting it online:** set `VR_AUTH_REQUIRED=true`, use HTTPS, and read the settings in
`.env.example`. The defaults are meant for one trusted PC.

## Cite

Use the **Cite this repository** button on GitHub, or [CITATION.cff](CITATION.cff).

## Licence

Lumora's own code is under the [MIT licence](LICENSE). Datasets, AI models, 3D models, fonts and other
work made by others keep their own licences, and some allow non-commercial use only. See
[THIRD_PARTY.md](THIRD_PARTY.md) and [DATA.md](research/DATA.md).

## Credits

Made by Babar Ali and team as a final year project, BS Artificial Intelligence, Bahria University
Islamabad.

Models, textures, fonts and data made by others are listed in [THIRD_PARTY.md](THIRD_PARTY.md).
