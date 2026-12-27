---
name: wrap
description: Saves everything important from this chat into the channel's memory folder, so the user can clear the chat and continue later without losing anything. Use for "/wrap", "save this", "wrap up", "I stop for today", or before the user clears the chat.
argument-hint: "[anything to remember]"
allowed-tools:
  - 'Read({{SKILL_RULE}}/**)'
  - 'Bash(uv run {{SKILL}}/scripts/vm.py *)'
  - 'Bash(uv run "{{SKILL}}/scripts/vm.py" *)'
---

Part of the code-video-maker skill. The next session sees nothing of this chat, only the files. Save what it would need to go on as if it had been here.

The user added: "$ARGUMENTS"

1. Run `uv run "{{SKILL}}/scripts/vm.py" status`. It shows the channel folder and what the memory files hold now.
2. Read `{{SKILL}}/guides/memory.md`: which fact goes in which file, and how to write it.
3. Update the files in the channel's `memory` folder. A script that is still being discussed goes in full into `draft.md` in that video's folder.
4. Read `now.md` once more as if you knew nothing about this chat. Could you go on without asking the user something they already answered? If not, add it.
5. Tell the user in 3 to 5 short lines what you saved. Then say: "Now type **/clear**. After that, type **/video** or ask *what is next*, and I go on from here." Only the user can type /clear. If something could not be saved, say that instead and don't tell them to clear.
