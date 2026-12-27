# Code Video Maker

A skill for Claude that makes complete videos on your own computer: script, voice, captions, music, sound effects and the finished mp4. In 2D or 3D, for Shorts, Reels, TikTok or normal YouTube.

You don't need to know anything about code or video editing. You talk with Claude and decide: the idea, the script, the voice, the style. Claude does the rest. No AI video generator and no editing program is used.

## Install

Open **Claude Code** (the Claude desktop app, *Code* tab, local session; or Claude Code in a terminal) and paste this:

> Install this skill for me in my personal skills folder: https://github.com/f2k2game/code-video-maker

Then start a new session.

A normal claude.ai chat is not enough: the skill needs your own computer to make the videos.

<details>
<summary>Install it by hand</summary>

```bash
git clone https://github.com/f2k2game/code-video-maker ~/.claude/skills/code-video-maker
```
</details>

## Start

1. Make an empty folder for your videos and open it in Claude Code.
2. Write: **start the channel**
3. Answer the questions. Claude makes your channel folder and asks before it downloads anything.

After that:

| You write | What happens |
|---|---|
| `/video` | starts a new video or continues the last one |
| `/wrap` | saves everything before you clear the chat |
| "what is next" | Claude tells you where you stopped |

Always open the same folder, then Claude remembers your channel, your style and your choices.

## What you need

- A computer that can run Claude Code, and access to Claude Code
- About 2 GB of free space for the free tools, downloaded once, plus room for your videos
- For the voice, one of these: your own recording, a free voice made on your computer (about 200 MB more), an mp3 from a website, or your ElevenLabs account

**Tested on Linux only so far.** Windows and Mac are not tested yet. If something doesn't work there, please open an issue and say what happened.

## Update

Paste this into Claude Code:

> Update my code-video-maker skill from https://github.com/f2k2game/code-video-maker

Your channels and videos are kept in your own folders, not in the skill.

## Licence

The skill's own files are MIT, see [LICENSE.txt](LICENSE.txt). The projects it downloads keep their own licences, and so do the voices and music: see [guides/credits.md](guides/credits.md).
