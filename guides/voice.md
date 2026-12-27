# Voice: what to tell the user

**A. Own voice**
- A quiet room with soft things in it (curtains, bed, clothes). Phone 15-20 cm from the mouth, not straight in front of it.
- Read the whole script in one go. A mistake? Pause two seconds and say the full sentence again, then tell Claude: it must be cut before the video is made.
- Any phone format works: m4a, mp3, wav.

**B. Free voice on this computer (Kokoro)**
- Good when they don't want to record, pay or make an account. Free also for videos that earn money. It sounds natural in English, but it can't act: for big feelings their own voice or ElevenLabs is better. Say this honestly.
- The first time it needs its own download, about 200 MB, besides the tools: ask, then add `--download` to the command.
- `vm say <video> --try` makes samples from the first lines of their script in `voice-samples/`. Let them hear these, then ask. More voices: `vm say <video> --try af_bella am_puck`.

| Voice | Sounds |
|---|---|
| `af_heart` · `af_bella` · `af_nicole` | American woman: warm, the best one · lively · very soft, like whispering |
| `am_michael` · `am_fenrir` · `am_puck` | American man: calm · another one · playful |
| `bf_emma` · `bm_george` · `bm_fable` | British: woman, clear · man, serious · man, storyteller |
| `ef_dora` `em_alex` · `ff_siwis` · `if_sara` `im_nicola` · `pf_dora` `pm_alex` · `hf_alpha` `hf_beta` `hm_omega` `hm_psi` | Spanish · French · Italian · Portuguese (Brazil) · Hindi (f = woman, m = man) |

These descriptions come from others and tastes differ: let the user hear them.
- The language comes from the channel. Hindi: write Hindi words in Hindi letters, otherwise they get an English accent.
- Several speakers: `vm say <video> Anna=af_heart Ben=am_michael`. Slower or faster: `--speed .9` or `1.1`.
- A name sounds wrong: add `say` to that line in script.json: the **whole line** again, with the name spelled as it sounds (`"text": "Doctor Nguyen knows why.", "say": "Doctor Win knows why."`), and run it again. Only changed lines are spoken again. The captions keep the right spelling.
- They want this voice for every video: `vm channel "<channel name>" --free-voice af_heart`, then `vm say <video>` is enough.

**C. Made on a website, then uploaded**
- Google AI Studio: https://aistudio.google.com/generate-speech . Sign in, choose one speaker, paste the script, choose a voice, run it, then download the audio.
- ElevenLabs website: Text to Speech → paste the script → choose a voice → generate → download.
- Paste only the spoken words, without line numbers. Prepare that clean text for them to copy.
- More than one voice: make the whole conversation in one file.

**D. ElevenLabs connected to Claude (sign in, no key)**

*Connect, once.* Tell the user:
1. In Claude: **Settings → Connectors → Add custom connector**.
2. Name: `ElevenLabs`. Address: `https://api.elevenlabs.io/v1/mcp` . Press **Add**.
3. Press **Connect**, sign in to ElevenLabs, choose the workspace, press **Authorize**.
4. Start a new session, so that Claude sees it: /wrap, then a new session, then /video. (Shortcut for steps 1-2: the "Add to Claude" button on https://elevenlabs.io/mcp)

In a terminal there is no Settings window: after their OK run `claude mcp add --transport http elevenlabs https://api.elevenlabs.io/v1/mcp`, then they type `/mcp`, choose elevenlabs and sign in.

*Make the voice.*
1. Look for the ElevenLabs tools in this session. They are not there → the connection isn't done or the session is old: go through the steps above again, or use way A, B or C. Read each tool's own description for its exact name and fields.
2. No voice chosen yet: list or search the voices, suggest 3 that fit the channel, let the user choose. Save it: `vm channel "<channel name>" --voice "<name>, <id>"`. Free accounts can use the ready-made voices, but may be refused the ones from the Voice Library.
3. Say how many characters the script has (about 1 credit each) and ask: "Shall I make it?"
4. Generate the **whole script in one go**, only the spoken words, one line under the other. It may give two takes: let the user hear both and choose.
5. **Take the download link at once** (it ends after about two hours): `vm voice-file <video> "<link>"`. The helper saves the audio on the computer and finds the time of every word.
6. Generation seems slow? Wait and check it. Starting again costs credits again. Link ended? Ask for a new link to the same generation.

*Several speakers:* one generation for each block of lines of the same person, then all links in the order of the script: `vm voice-file <video> "<link 1>" "<link 2>" …`

**Earning money with the videos? Ask this before a voice is made.** ElevenLabs' rules, looked up in December 2026 (https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform):
- Free plan: not for videos that earn money, and "elevenlabs.io" must be in the video's title.
- From the Starter plan up: allowed, no mention needed.
- Upgrading later doesn't cover voices made on the free plan. They would have to be made again.
- Its music and sound effects have their own rules. This skill brings its own music and sounds, so they aren't needed.

Rules change: ask the user to read the current ones, for Google AI Studio and other services too. Their own voice is always free to use, and so is the free voice (Kokoro, Apache 2.0 licence).

**Mistakes in a recording:** `vm voice-file` says where it heard extra words (a sentence said twice, a cough with words). Cut that part out with ffmpeg from `VideoMaker/engine/bin`, save it under a new name, and run `vm voice-file` on the new file. Keep the original. Everything it heard is in `heard.txt` in the video folder.
