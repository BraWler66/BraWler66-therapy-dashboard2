# Marketing

- `cover.jpg`: the cover image
- `linkedin-post.md`: the launch post
- `video/`: how the 56-second launch video is made

## The video

1. `Lumora.exe -film FOLDER -lips video/lips-room.txt` films the room and the three places inside the game,
   30 pictures a second (`-tall` for an upright film). `film.html` expects them in `../shots`, `film-tall.html` in `../tall`.
2. `voice.py` records Noor's lines, `words.py` times each word, and `music.py` writes the score and mixes the sound.
   The visitor's lines (`user0.wav` to `user3.wav`) are computer speech and are not included.
3. `render.py DISPLAY_FONT BODY_FONT film OUTPUT.mp4` draws every frame and joins it with the sound. Set `TALL=1` for the upright film.

`session.json` is the real test session whose results the video shows. The scripts expect the voice models in `D:/TherapyModels`.
