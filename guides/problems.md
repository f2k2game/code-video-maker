# Usual problems

| What happens | What to do |
|---|---|
| `uv` is not found right after installing | use its full path: `~/.local/bin/uv`, on Windows `%USERPROFILE%\.local\bin\uv.exe` |
| Setup stops while downloading | check the internet, run `vm setup` again: it goes on where it stopped |
| "no channel in …" | the user opened another folder. Ask them to open the folder in which they started the channel |
| /video or /wrap is unknown | they opened the channel folder itself instead of the folder around it, or this is still the session of the setup: a new session, or the user types `/reload-skills`. Still nothing: `vm commands`. Plain words ("what is next") work too |
| The player is black or shows no picture | run `vm shots <video>`, it says what is wrong in the page |
| The player is jerky | it already draws 3D less sharp on a slow computer. Still jerky: the final video is smooth, or give them `rough.mp4` |
| Company or school computer blocks it | they need a private computer, or permission from the owner |
| "using the slower software way" | normal without a strong graphics chip. 3D takes longer: use fewer objects or suggest 2D |
| The computer gets hot or slow | `vm final <video> --workers 1`, close other programs, plug in the charger |
| Claude has no ElevenLabs tools | connect it (`guides/voice.md`, way D), then start a **new** session. Still nothing: make the mp3 on the ElevenLabs website and add it to the chat |
| "this download link no longer works" | ask for a new link to the same generation, don't generate again |
| ElevenLabs says quota or credits | wait for the new month, a bigger plan, or use way A, B or C |
| The free voice says a name or number wrong | give that line a `say` (`guides/voice.md`, way B) and run `vm say` again |
| The free voice doesn't start or stops with an error | make sure it's the video's language (`guides/voice.md`, way B), run it once more, otherwise use way A or C |
| Fewer than 60 % of the words were heard | wrong file, wrong `language` in channel.json, or other words were spoken. Change script.json to the real words |
| "the word … is not in line …" | film.js uses a word that isn't in that script line: look it up in timing.json |
| "person: there is no …" | a pose, feeling or hat that doesn't exist: the message lists the ones there are |
| "a face is behind the caption" | move the person up, make them smaller, or move the caption with `caption: { y }` |
| "nothing moves" | add life to that moment: a slow camera move, wind, blinking, falling dust |
| Boxes instead of letters | the font misses that language: put a free font (for example Noto Sans, OFL) in `page/`, load it with FontFace in `setup`, use its name in `font` |
| Languages without spaces (Chinese, Japanese, Thai) | put spaces between the words in script.json, otherwise captions and word times don't work |
