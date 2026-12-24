# Lumora: website

The web side of Lumora: a public landing page, a private space
where people talk to the AI, and an admin area.

## Run it

Start the backend first (in `../vr_therapy_backend`):

    pip install -r requirements.txt
    python main.py

Then the dashboard:

    npm install
    npm run dev

Open http://localhost:3000. The backend address is `NEXT_PUBLIC_API_URL` in `.env.local`.

To get an admin sign-in, choose "I am an administrator", then "I need a sign-in", and
enter `ADMIN_ACCESS_CODE` from the backend's `.env`. Everyone else
only gives a name, and that browser remembers them for 90 days (`WEB_NAME_ENTRY` and
`VISITOR_DAYS` in the backend). Admins can also make sign-ins with a password under People.

## The shore (VR)

`/shore` is the immersive session: a beach before sunrise where people talk to Noor,
breathe with the sea, answer six questions and get a report. It runs in the browser
with WebXR, so there is nothing to install, and it also works without a headset.

Browsers only allow VR on `localhost` or HTTPS:

- **Headset linked to this computer** (Meta Quest Link, SteamVR): open
  http://localhost:3000 in Chrome or Edge on the computer, sign in, go to the shore and
  choose "Put on your headset".
- **Quest on its own**: turn on developer mode, connect it by USB and forward both ports,
  then open http://localhost:3000 in the headset's browser.

      adb reverse tcp:3000 tcp:3000
      adb reverse tcp:8000 tcp:8000

- **Deployed**: serve the dashboard and the backend over HTTPS.

Speaking needs Whisper on the backend (see its LOCAL_AI.md). Without it, people in a headset choose
from ready phrases, and people at a screen can type.

## Where things are

| Path | What it does |
| --- | --- |
| `components/scene/` | The animated thread and background (WebGL, no libraries) |
| `lib/scene.ts` | The shapes the thread can take, and how pages ask for them |
| `lib/brand.ts` | The product's name, the AI's name (Noor) and the emergency numbers |
| `app/page.tsx` | Landing page |
| `app/user/dashboard/` | The customer's session space |
| `app/shore/` | The immersive session, on a screen or in a headset |
| `components/shore/` | Its world, sound, in-headset panels and the steps of a visit |
| `app/admin/` | Overview, People, Sessions, Activity |
| `lib/api.ts` | Every call to the backend |
| `lib/voice.ts` | Microphone recording and spoken replies |

The thread shows the state of the session: tangled at rest, a line while listening, a
knot while thinking, a ring once the conversation settles, and dawn when a session is
finished. It stays still for people who ask their device for reduced motion.

