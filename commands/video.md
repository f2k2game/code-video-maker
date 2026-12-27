---
name: video
description: Starts a new video for this project's channel, or continues the unfinished one at the right step. Use for "/video", "new video", "make a video about …", "continue", "go on", "what is next", "where did we stop", and any question about this channel's videos, script, voice, style or preview.
argument-hint: "[topic, or nothing to continue]"
allowed-tools:
  - 'Read({{SKILL_RULE}}/**)'
  - 'Bash(uv run {{SKILL}}/scripts/vm.py *)'
  - 'Bash(uv run "{{SKILL}}/scripts/vm.py" *)'
---

Read `{{SKILL}}/SKILL.md` now and follow it. This is part of the code-video-maker skill. If that file isn't there, look for the code-video-maker skill in the list of skills, use it, and run its `commands` helper to repair this shortcut.

The user typed: "$ARGUMENTS"

1. Run `uv run "{{SKILL}}/scripts/vm.py" status` and read all of it, the memory too.
2. **They typed a topic:** start a new video with it at step 1. If another video is unfinished, say so in one sentence and ask which one they want.
3. **They typed nothing, or asked what is next:** tell them in two or three plain sentences which video they are on, what is done and what comes next, then ask the one question that moves it forward. No unfinished video: suggest 3 topics that fit the channel.
