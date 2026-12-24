# Lumora for Meta Quest 3

The headset version of the therapy app, made with Unity 6000.3.31f1. It uses the same
backend as the web version. One session: talk to Noor, the doctor; the conversation is
analysed, she recommends one of three places, you go there, come back, answer six
questions, and get a score and a report. At the end you can see what each AI model did.

## Build it again from nothing

Everything in `Assets/App/Made` and the scene `Assets/App/Visit.unity` is generated.
In Unity use the menu **Lumora**: set up the project, rebuild the room, build for
Windows, build for Quest. Changes made by hand to generated files are lost.

## Run it on a headset connected by USB

1. Start the backend: `python main.py` in `vr_therapy_backend`.
2. `adb install -r Build/Quest/Lumora.apk`
3. `adb reverse tcp:8000 tcp:8000`, so the headset can reach the backend. Repeat this
   each time the cable is connected.

## Self-test on Windows

- `Lumora.exe -pictures FOLDER` saves a picture of every place.
- `Lumora.exe -walk FOLDER` goes through a whole session on its own. The backend must be running.

## Where things are

| Folder | What |
|---|---|
| `Assets/App/Runtime` | The app: session, doctor, places, sound, headset, server |
| `Assets/App/Shaders` | Sky, sea, stars, forest and glass |
| `Assets/App/Editor` | Builds the project, room and apps |
| `Assets/ThirdParty` | Models and textures made by others |

### The code, file by file

All in `Assets/App/Runtime`. Start with `Visit.cs`: it runs the whole session.

| File | What it does |
|---|---|
| `Visit.cs` | One whole session, from the welcome to the score |
| `Doctor.cs` | Noor: her voice, lips, eyes and movements |
| `Ears.cs` | Listens through the microphone until a thought is finished |
| `Server.cs` | Talks to the backend |
| `Board.cs` | Panels, buttons and text |
| `Minds.cs` | The view at the end that shows what each AI model did |
| `Rig.cs` | The visitor: head, hands, controllers or mouse |
| `Shore.cs`, `Lake.cs`, `Forest.cs` | The three places and their exercises |
| `World.cs`, `Shapes.cs` | Light and time shared by all places, and the generated landscapes |
| `Ambience.cs` | Sea, wind, birds and music, all made by code |
| `Browser.cs` | What only the browser version needs |
| `Trial.cs` | Self-tests, pictures and filming |

`Assets/App/Editor/Setup.cs` builds the project, the room and the apps. `Manifest.cs` sets the
headset's permissions.

## Credits

- Doctor and her movements: Microsoft Rocketbox Avatar Library, MIT licence
- Furniture, plants, rocks and textures: Poly Haven, CC0
- Typeface: Hanken Grotesk, SIL Open Font License
