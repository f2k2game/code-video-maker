# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Code Video Maker: the helper behind the skill.

The tools live once per computer in the VideoMaker folder in the user's home. Each channel has its own folder in the
project: refs, scripts, videos, output, memory. Run this from the project folder.

  uv run vm.py status                          tools, channel, what was remembered, every video and its next step
  uv run vm.py channel "Name" --niche … --audience … --language en    make (or change) the channel and add /video and /wrap
  uv run vm.py setup                           download the tools (once per computer), test them
  uv run vm.py commands                        write /video, /wrap and the CLAUDE.md note again
  uv run vm.py refs                            one picture sheet for each new video in refs/
  uv run vm.py new "Title" [--wide]            a new video folder
  uv run vm.py script <video>                  the user said yes: check script.json, write the .md into scripts/
  uv run vm.py voice-file <video> <audio> …    use a recording, an mp3 / wav / m4a, or a download link (several = joined in this order)
  uv run vm.py say <video> --try [voice …]     the free voice (Kokoro, on this computer): a short sample of each voice
  uv run vm.py say <video> <voice> [--speed 1] the whole script in that voice (more speakers: Anna=af_heart Ben=am_michael)
  uv run vm.py style <video> <n> --2d | --3d   a small page to try style number n
  uv run vm.py styles <video> 1 2 3 [--at 4]   those styles side by side in one picture
  uv run vm.py page <video> --style n | --2d | --3d    the page of the film
  uv run vm.py ok <video> voice|style|video ["note"]   the user said yes: remember it
  uv run vm.py shots <video> [1.5 4 9 ...]     pictures of chosen seconds (default: three per line) on one sheet
  uv run vm.py check <video>                   text size, reading time, safe area, sound list
  uv run vm.py play <video>                    the whole film with sound in the browser, nothing rendered (keeps running)
  uv run vm.py notes <video> [--done]          what the user wrote in the player
  uv run vm.py rough <video>                   small mp4 with sound; also finds frozen moments
  uv run vm.py final <video>                   the full video, checked, into output/
"""
from __future__ import annotations

import argparse, difflib, http.server, importlib.util, json, os, re, shutil, subprocess, sys, time, unicodedata, urllib.request, webbrowser, zipfile
from pathlib import Path

for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding="utf-8")
    except Exception: pass

HOME = Path(os.environ.get("VIDEOMAKER_HOME") or Path.home() / "VideoMaker")
ENGINE, BIN = HOME / "engine", HOME / "engine" / "bin"
SKILL = Path(__file__).resolve().parent.parent
REPOS = {  # fixed versions, so an update on GitHub can never break a video
    "lemo-opuscar": ("lemomo-ai/lemo-opuscar", "439b98af08b04400f8fd8a8dd19cd773c0c96532"),
    "explainer-video": ("doorlessai/explainer-video", "ed9397ac0e5b65c9c1f586845cf77d11e664e83c"),
}
LEMO = ENGINE / "lemo-opuscar"
SR = 48000
# Packages for the real work, about 300 MB. They are only fetched by the commands in HEAVY, so that looking at the channel or
# writing a script never starts a download the user has not agreed to. av 19 no longer works with faster-whisper 1.2.
PACKAGES = ["numpy<3", "scipy<2", "soundfile<1", "pillow<14", "imageio-ffmpeg>=0.6,<1", "nodejs-wheel>=22,<27", "faster-whisper>=1.1,<1.3", "av<19", "requests<3"]
HEAVY = {"setup", "refs", "voice-file", "say", "styles", "shots", "check", "play", "rough", "final"}
# The free voice: its own download, only for people who want it. Half-size model; the checksums are the ones GitHub shows.
KOKORO_PACKAGE = "kokoro-onnx>=0.6.1,<0.7"
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
KOKORO = {"kokoro-v1.0.fp16.onnx": "f3a290d384fbb27966d462905c71a46cef9e5fd00516b40df32a0b4afe77ac96", "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
SPEAKS = {"a": "en-us", "b": "en-gb", "e": "es", "f": "fr-fr", "h": "hi", "i": "it", "p": "pt-br"}   # first letter of the voice's name
TRY = {"en": ["af_heart", "am_michael", "bf_emma", "bm_george"], "es": ["ef_dora", "em_alex"], "fr": ["ff_siwis"], "hi": ["hf_alpha", "hm_omega"], "it": ["if_sara", "im_nicola"], "pt": ["pf_dora", "pm_alex"]}
CHOSEN: list = [None]   # --channel, when one project holds several channels
MEMORY = {"now.md": "Where we stopped", "style.md": "How this channel's videos look and sound", "lessons.md": "Lessons for every later video", "choices.md": "What was chosen for each video"}


def die(msg: str) -> None:
    print("PROBLEM: " + msg); sys.exit(1)


def load(p: Path, default=None):
    if not p.exists(): return default
    try: return json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e: die(f"{p} is not valid JSON: {e}")


def save(p: Path, x) -> None:
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")


def channel_dir(must=True) -> Path | None:
    """The channel folder: the one given with --channel, or the one in (or above) the folder we are in."""
    here = Path.cwd()
    if CHOSEN[0]:
        for p in (Path(CHOSEN[0]).expanduser(), here / CHOSEN[0]):
            if (p / "channel.json").exists(): return p.resolve()
        die(f"no channel folder '{CHOSEN[0]}' in {here}")
    for p in (here, *here.parents):
        if p == p.parent or (p == Path.home() and p != here): break
        if (p / "channel.json").exists() and p != HOME: return p
        hits = channels_in(p)
        if len(hits) == 1: return hits[0]
        if hits: die('several channels here: ' + ", ".join(h.name for h in hits) + '. Ask which one and add --channel "<name>" before the command')
    if must: die(f"no channel in {here}. Run this from the project folder; if there is no channel yet, make one with `channel`")
    return None


def channels_in(p: Path) -> list[Path]: return sorted(x.parent for x in p.glob("*/channel.json") if x.parent != HOME)


def channel(d: Path | None = None) -> dict:
    """What we know about the channel: the one this video folder d belongs to, or the one we are in."""
    c = d.parent.parent if d else channel_dir(False); return load(c / "channel.json", {}) if c else {}


def video_dir(name: str) -> Path:
    if (Path(name) / "video.json").exists(): return Path(name).resolve()
    V = channel_dir() / "videos"
    if (V / name / "video.json").exists(): return (V / name).resolve()
    hits = [p for p in V.glob("*") if name.lower() in p.name.lower() and (p / "video.json").exists()]
    if len(hits) == 1: return hits[0].resolve()
    die(f"no video folder called '{name}' in {V}" + (f" (several match: {', '.join(h.name for h in hits)})" if hits else ""))


def remember(d: Path, **kv) -> dict:
    """Change video.json; None takes a key away."""
    v = load(d / "video.json"); v.update(kv); v = {k: x for k, x in v.items() if x is not None or k == "music_file"}; save(d / "video.json", v); return v


def approve(d: Path, step: str, note="") -> None:
    v = load(d / "video.json"); remember(d, ok={**v.get("ok", {}), step: time.strftime("%Y-%m-%d")}); line = f"- {time.strftime('%Y-%m-%d')} · {v['title']} · {step}: {note or 'yes'}\n"
    f = d.parent.parent / "memory" / "choices.md"
    if not f.parent.parent.joinpath("channel.json").exists(): return
    f.parent.mkdir(exist_ok=True); old = f.read_text(encoding="utf-8") if f.exists() else f"# {MEMORY['choices.md']}\n\n"
    if line not in old: f.write_text(old.rstrip("\n") + "\n" + ("" if old.rstrip().splitlines()[-1].startswith("-") else "\n") + line, encoding="utf-8")


def disapprove(d: Path, *steps) -> None: v = load(d / "video.json"); remember(d, ok={k: x for k, x in v.get("ok", {}).items() if k not in steps}, **({"final": None} if "video" in steps else {}))   # a changed film needs a new final video


def next_step(d: Path) -> str:
    v = load(d / "video.json"); ok = v.get("ok", {}); T = load(d / "timing.json"); J = load(d / "script.json", {}).get("lines", []); todo = sum(not n.get("done") for n in load(d / "review.json", []))
    if "script" not in ok: return "step 1, script" + (": go on with draft.md" if (d / "draft.md").exists() else "")
    if not T: return "step 2, voice: ask how they want to make it"
    if [l["text"] for l in T["lines"]] != [l["text"] for l in J]: return "step 2, voice: the script was changed after the voice was made, so the voice must be made again (or voice-file run again, if it already says the new words)"
    if "voice" not in ok: return "step 2, voice: let them hear voice.wav and ask for the yes"
    if "style" not in ok: return "step 3, visuals: " + ("they still have to choose a style, see the styles folder" if (d / "styles").exists() else "show 3 styles")
    if todo: return f"step 3, visuals: {todo} open notes from the player, see `notes`"
    if "video" not in ok: return "step 3, visuals: " + ("review it with the user (play)" if (d / "check.json").exists() else "build the film")
    f = d.parent.parent / (v.get("final") or "-")
    if not f.is_file(): return "step 3, visuals: make the final video"
    if any(p.stat().st_mtime > f.stat().st_mtime for p in (d / "page").glob("*")): return "step 3, visuals: the film was changed after the final video was made. Show it, then make the final video again"
    return "FINISHED"


# ------------------------------------------------------------ tools

def ffmpeg() -> str:
    import imageio_ffmpeg
    src, dst = Path(imageio_ffmpeg.get_ffmpeg_exe()), BIN / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if not dst.exists() or dst.stat().st_size != src.stat().st_size:
        BIN.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dst); dst.chmod(0o755)
    return str(dst)


def node_exe() -> Path:
    spec = importlib.util.find_spec("nodejs_wheel"); base = Path(list(spec.submodule_search_locations)[0])
    for p in (base / "node.exe", base / "bin" / "node", base / "bin" / "node.exe"):
        if p.exists(): return p
    die("the Node program was not found; run setup again")


def env() -> dict:
    ffmpeg(); e = dict(os.environ); e["PATH"] = os.pathsep.join([str(BIN), str(node_exe().parent), e.get("PATH", "")]); e["PLAYWRIGHT_BROWSERS_PATH"] = str(ENGINE / "browser")
    if (ENGINE / "software3d").exists(): e["LEMO_ANGLE"] = "swiftshader"
    return e


def node(args: list, quiet=True, timeout=7200) -> str:
    r = subprocess.run([str(node_exe()), *map(str, args)], cwd=LEMO, env=env(), capture_output=quiet, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    msg = (r.stderr or "") + (r.stdout or "")
    if r.returncode and "LEMO_ANGLE=swiftshader" in msg and not (ENGINE / "software3d").exists():
        (ENGINE / "software3d").write_text("1"); print("this computer's graphics chip can't draw 3D here: using the slower software way from now on", flush=True); return node(args, quiet, timeout)
    if r.returncode: die("the page or the renderer stopped:\n" + msg[-1800:])
    return (r.stdout or "") if quiet else ""


def ff(*args) -> None:
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], capture_output=True, text=True, errors="replace")
    if r.returncode: die("ffmpeg: " + r.stderr[-800:])


def need_engine() -> None:
    if not (ENGINE / "ready.json").exists(): die("the tools are not installed yet. Ask the user if you may download them now (about 2 GB, once), then run `setup`")


# ------------------------------------------------------------ setup

def setup(a) -> None:
    import requests
    ENGINE.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(HOME).free / 1e9
    if free < 4: die(f"only {free:.1f} GB free on this disk; about 4 GB is needed")
    for name, (repo, sha) in REPOS.items():
        dst = ENGINE / name
        if (dst / ".version").exists() and (dst / ".version").read_text() == sha: print(f"{name}: already here"); continue
        print(f"{name}: downloading from github.com/{repo} …", flush=True); z = ENGINE / f"{name}.zip"
        with requests.get(f"https://codeload.github.com/{repo}/zip/{sha}", stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(z, "wb") as f:
                for c in r.iter_content(1 << 20): f.write(c)
        shutil.rmtree(dst, ignore_errors=True)
        with zipfile.ZipFile(z) as q:
            for m in q.infolist():
                rel = m.filename.split("/", 1)[1] if "/" in m.filename else ""
                if not rel or m.is_dir() or ".." in Path(rel).parts: continue
                out = dst / rel; out.parent.mkdir(parents=True, exist_ok=True)
                with q.open(m) as i, open(out, "wb") as o: shutil.copyfileobj(i, o)
        z.unlink(); (dst / ".version").write_text(sha)
    print("ffmpeg: ok" if ffmpeg() else "")
    if not (LEMO / "node_modules" / "playwright-core").exists():
        print("engine parts: installing …", flush=True); from nodejs_wheel import npm
        old = dict(os.environ); os.environ.update(env()); cwd = os.getcwd(); os.chdir(LEMO)
        try: code = npm(["ci", "--omit=optional", "--no-audit", "--no-fund"])
        finally: os.chdir(cwd); os.environ.clear(); os.environ.update(old)
        if code: die("npm could not install the engine parts (is the internet working?)")
    print("browser: installing …", flush=True); node([LEMO / "node_modules/playwright-core/cli.js", "install", "chromium-headless-shell"])
    langs = {load(c / "channel.json", {}).get("language") for c in ([channel_dir()] if CHOSEN[0] or (Path.cwd() / "channel.json").exists() else channels_in(Path.cwd()))} - {None, ""}
    print("listening model: getting it …" if langs else "listening model: comes with the first voice", flush=True)
    for lang in langs: whisper(lang)
    print("testing 2D and 3D …", flush=True); t = ENGINE / "test"
    for kind in ("2d", "3d"):
        shutil.rmtree(t, ignore_errors=True); demo = t / "page"; copy_page(demo, kind)
        w = [["This", .1, .5], ["is", .5, .7], ["a", .7, .8], ["test.", .8, 1.4]]
        save(demo / "timing.json", {"duration": 1.6, "width": 1080, "height": 1920, "lines": [{"id": "l01", "text": "This is a test.", "start": .1, "end": 1.4, "words": [{"w": x, "s": s, "e": e} for x, s, e in w]}]})
        node(["core/render/still.mjs", demo, "0.6", "--size", "1080x1920", "--out", t])
        from PIL import Image, ImageStat
        if max(ImageStat.Stat(Image.open(next(t.glob("*.jpg"))).convert("L")).stddev) < 4: die(f"the {kind} test picture is empty")
        print(f"  {kind}: ok")
    shutil.rmtree(t, ignore_errors=True); save(ENGINE / "ready.json", {"made": time.strftime("%Y-%m-%d"), "repos": REPOS}); print(f"READY. The tools are in {HOME}")


def status(a) -> None:
    print(f"tools: {'ready' if (ENGINE / 'ready.json').exists() else 'NOT installed (run setup)'} in {HOME}"); c = channel_dir(False)
    if not c:
        print("channel: NOT set up in this project yet"); old = load(HOME / "channel.json")
        if old: print(f"An older version of this skill saved a channel: {json.dumps(old, ensure_ascii=False)}. Offer to use these answers again; its videos stay in {HOME / 'videos'}")
        return
    print(f"channel folder: {c}\nchannel: {json.dumps(load(c / 'channel.json'), ensure_ascii=False)}")
    short = [(c.parent / ".claude/skills" / n / "SKILL.md") for n in ("video", "wrap")]; short = [f.read_text(encoding="utf-8") if f.exists() else "code-video-maker" for f in short]
    if any("code-video-maker" in x and f'"{SKILL.as_posix()}/scripts' not in x for x in short): print("NOTE: /video and /wrap are missing or point to an old place: run `commands`")
    fresh = [f.name for f in ref_files(c) if not ref_sheet(c, f).exists()]
    if fresh: print("NEW in refs, not looked at yet: " + ", ".join(fresh))
    print("\nvideos:"); V = sorted((c / "videos").glob("*/video.json"))
    for p in V: print(f"  {p.parent.name} · {load(p).get('title')} · {next_step(p.parent)}")
    if not V: print("  none yet")
    for p in V:
        m = md_file(p.parent)
        if m.exists() and (p.parent / "script.json").exists() and m.read_text(encoding="utf-8") != md_text(p.parent): print(f"NOTE: the user changed {m.name} in scripts/. Bring the change into script.json, then run `script`")
    for n in MEMORY:
        f = c / "memory" / n
        if not f.exists(): continue
        x = f.read_text(encoding="utf-8").strip(); print(f"\n--- memory/{n} (saved {time.strftime('%Y-%m-%d %H:%M', time.localtime(f.stat().st_mtime))})\n" + (x if len(x) < 6000 else "… (only the newest part; the file has more)\n" + x[-6000:]))


def make_channel(a) -> None:
    here = Path.cwd(); name = " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", a.name).split()).strip(" .")
    if not name: die("the channel needs a name that can be a folder name")
    if here.resolve() == Path.home().resolve(): die("this is the user's home folder. The channel needs its own project folder: let them make one (for example 'My videos'), open it in Claude and start again there")
    if a.language and not re.fullmatch(r"[a-zA-Z]{2}", a.language): die("--language is the two-letter code: en, es, de, hi …")
    c = here / name; old = load(c / "channel.json"); base = old or {"name": a.name, "handle": "", "niche": "", "audience": "", "language": "", "tone": "", "format": "tall", "length_seconds": 60, "never": [], "elevenlabs_voice": None, "free_voice": None}
    new_ = {"handle": a.handle, "niche": a.niche, "audience": a.audience, "language": a.language and a.language.lower(), "tone": a.tone, "format": a.format, "length_seconds": a.length, "never": a.never if a.never is None else list(dict.fromkeys((base["never"] if not a.replace_never else []) + a.never)), "elevenlabs_voice": a.voice, "free_voice": a.free_voice}
    base.update({k: v for k, v in new_.items() if v is not None})
    lack = [k for k in ("niche", "audience", "language") if not base[k]]
    if lack: die("ask the user first and add: " + ", ".join("--" + k for k in lack))
    for n in ("refs", "scripts", "videos", "output", "memory"): (c / n).mkdir(parents=True, exist_ok=True)
    save(c / "channel.json", base)
    for n, title in MEMORY.items():
        if not (c / "memory" / n).exists(): (c / "memory" / n).write_text(f"# {title}\n", encoding="utf-8")
    print(f"channel {'changed' if old else 'made'}: {c}"); commands(a, here)


def commands(a, root: Path | None = None) -> None:
    """The two short commands and the note Claude reads at the start of every session in this project."""
    root = root or channel_dir().parent; s = SKILL.as_posix(); rule = "/" + s if s.startswith("/") else "//" + s[0].lower() + s[2:]   # a permission rule writes a full path as //home/… or //c/Users/…
    for n in ("video", "wrap"):
        f = root / ".claude" / "skills" / n / "SKILL.md"; new_ = (SKILL / "commands" / f"{n}.md").read_text(encoding="utf-8").replace("{{SKILL}}", SKILL.as_posix()).replace("{{SKILL_RULE}}", rule)
        if f.exists() and "code-video-maker" not in f.read_text(encoding="utf-8"): print(f"NOTE: this project already has its own /{n}; it was left alone. The user can say it in words instead"); continue
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(new_, encoding="utf-8"); print(f"command ready: /{n}")
    A, B = "<!-- code-video-maker begin -->", "<!-- code-video-maker end -->"; f = root / "CLAUDE.md"; old = f.read_text(encoding="utf-8") if f.exists() else ""
    block = A + "\n" + (SKILL / "commands" / "project-note.md").read_text(encoding="utf-8").strip().replace("{{CHANNELS}}", ", ".join(f"`{h.name}/`" for h in channels_in(root))) + "\n" + B
    f.write_text(old[:old.index(A)] + block + old[old.index(B) + len(B):] if A in old and B in old else (old.rstrip() + "\n\n" if old.strip() else "") + block + "\n", encoding="utf-8"); print("note for later sessions: CLAUDE.md")


def new(a) -> None:
    V = channel_dir() / "videos"; wide = a.wide or (channel().get("format") == "wide" and not a.tall)
    slug = re.sub(r"[^\w]+", "-", unicodedata.normalize("NFKC", a.title).lower()).strip("-")[:40] or "video"; d = first = V / f"{time.strftime('%Y%m%d')}-{slug}"; n = 2
    while d.exists(): d = Path(f"{first}-{n}"); n += 1
    save(d / "video.json", {"title": a.title, "width": 1920 if wide else 1080, "height": 1080 if wide else 1920, "fps": 30, "music": "bento_warm", "music_file": None, "ok": {}}); print(d)


# ------------------------------------------------------------ reference videos

MOVIES, PICTURES = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}, {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def ref_files(c: Path) -> list[Path]: return sorted(f for f in (c / "refs").glob("*") if f.suffix.lower() in MOVIES | PICTURES)


def ref_sheet(c: Path, f: Path) -> Path: return c / "refs" / "looked-at" / f"{f.name}.jpg"


def sheet(items: list, out: Path, cols: int) -> None:
    """One picture with several small ones: items = [(picture file, label)]."""
    from PIL import Image, ImageDraw, ImageFont
    ims = [(Image.open(p).convert("RGB"), l) for p, l in items]; cw = 250 if ims[0][0].height > ims[0][0].width else 420; cw = cw if len(items) > 4 else round(cw * 1.8); big = 20 if len(items) > 4 else 44; h = max(round(cw * i.height / i.width) for i, _ in ims)
    im = Image.new("RGB", (min(cols, len(ims)) * (cw + 6), (h + big + 2) * -(-len(ims) // cols)), "white"); dr = ImageDraw.Draw(im)
    for n, (i, l) in enumerate(ims): x, y = n % cols * (cw + 6), n // cols * (h + big + 2); im.paste(i.resize((cw, round(cw * i.height / i.width))), (x, y + big)); dr.text((x + 3, y + 3), l, fill="black", font=ImageFont.load_default(size=big * .7))
    out.parent.mkdir(parents=True, exist_ok=True); im.save(out, quality=88); print(out)


def refs(a) -> None:
    c = channel_dir(); F = [f for f in ref_files(c) if a.again or not ref_sheet(c, f).exists()]
    if not ref_files(c): print(f"no videos or pictures in {c / 'refs'} yet"); return
    if not F: print("everything in refs was looked at before; what was learned is in memory/style.md (--again looks once more)")
    for f in F:
        if f.suffix.lower() in PICTURES: print(f"{f.name}: a picture"); sheet([(f, "")], ref_sheet(c, f), 1); continue
        info = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr; m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info); wh = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", info)
        if not m or not wh: print(f"{f.name}: this file can't be read as a video"); continue
        dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]); tmp = c / "refs" / "looked-at" / "tmp"; tmp.mkdir(parents=True, exist_ok=True); items = []
        for k in range(12):
            t = dur * (k + .5) / 12; p = tmp / f"{k}.jpg"; ff("-ss", f"{t:.2f}", "-i", f, "-frames:v", 1, "-vf", "scale=500:-2", p)
            if p.exists(): items.append((p, f"{t:.1f} s"))
        part = min(dur, 180)   # three minutes are enough to know how fast it is cut
        cuts = subprocess.run([ffmpeg(), "-hide_banner", "-t", str(part), "-i", str(f), "-an", "-vf", "scale=320:-2,select='gt(scene,0.3)',showinfo", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr.count("pts_time:")
        print(f"{f.name}: {dur:.0f} s, {wh[1]}x{wh[2]}, about {cuts} hard cuts in {part:.0f} s (a new picture every {part / (cuts + 1):.1f} s)"); sheet(items, ref_sheet(c, f), 6); shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------ voice

def script_of(d: Path) -> list[dict]:
    s = load(d / "script.json")
    if not s or not s.get("lines"): die(f"{d / 'script.json'} is missing: {{\"lines\": [{{\"id\": \"l01\", \"text\": \"...\"}}]}}")
    ids = [l.get("id") for l in s["lines"]]
    if len(set(ids)) != len(ids) or not all(ids) or not all((l.get("text") or "").strip() for l in s["lines"]): die("every script line needs its own id and a text")
    return s["lines"]


def md_file(d: Path) -> Path: return d.parent.parent / "scripts" / f"{d.name}.md"


def write_md(d: Path) -> Path: f = md_file(d); f.parent.mkdir(exist_ok=True); f.write_text(md_text(d), encoding="utf-8"); return f


def md_text(d: Path) -> str:
    L = script_of(d); s = load(d / "script.json"); v = load(d / "video.json"); cell = lambda x: str(x or "").replace("|", "/").replace("\n", " "); who = any(l.get("speaker") for l in L)
    out = [f"# {v['title']}", "", "| | " + ("Who | " if who else "") + "What we hear | What we see |", "|---|" + ("---|" if who else "") + "---|---|"] + [f"| {i} | " + (f"{cell(l.get('speaker'))} | " if who else "") + f"{cell(l['text'])} | {cell(l.get('see'))} |" for i, l in enumerate(L, 1)]
    out += ["", "## Only the spoken words", ""] + [(f"**{l['speaker']}:** " if l.get("speaker") else "") + l["text"] + "  " for l in L]
    if s.get("sources"): out += ["", "## Sources", ""] + [f"- {x}" for x in s["sources"]]
    return "\n".join(out) + "\n"


def script(a) -> None:
    d = video_dir(a.video); L = script_of(d); T = load(d / "timing.json"); words = sum(len(l["text"].split()) for l in L); f = write_md(d); approve(d, "script", f"{len(L)} lines, {words} words")
    print(f"script saved: {f}\n{len(L)} lines, {words} words, about {words / 2.5:.0f} s spoken in English, {sum(len(l['text']) for l in L)} characters")
    if T and [l["text"] for l in T["lines"]] != [l["text"] for l in L]: disapprove(d, "voice", "video"); print("NOTE: the words changed after the voice was made. The voice has to be made again, or voice-file run again if it already says these words")


def shift(l: dict, by: float) -> dict: return {"start": round(l["start"] + by, 3), "end": round(l["end"] + by, 3), "words": [{"w": w["w"], "s": round(w["s"] + by, 3), "e": round(w["e"] + by, 3)} for w in l["words"]]}


def read_audio(f: Path):
    import soundfile as sf; tmp = f.with_suffix(".tmp.wav"); ff("-i", f, "-vn", "-ac", 1, "-ar", SR, "-c:a", "pcm_s16le", tmp); y, _ = sf.read(str(tmp), dtype="float64"); tmp.unlink(); return y


norm = lambda w: "".join(c for c in unicodedata.normalize("NFKC", w).lower() if unicodedata.category(c)[0] in "LMN")


def whisper(lang: str):
    from faster_whisper import WhisperModel; size = "base.en" if lang == "en" else "small"
    return WhisperModel(size, device="cpu", compute_type="int8", download_root=str(ENGINE / "whisper"))


def listen(y, L: list[dict], d: Path, lang=None):
    """Hear the audio (Whisper, on this computer) and give every script word its time."""
    import numpy as np; from scipy.signal import resample_poly
    lang = (lang or channel(d).get("language") or "en").lower()[:2]
    print("listening (the first time it downloads the listening model) …", flush=True); m = whisper(lang)
    seg, _ = m.transcribe(resample_poly(y, 1, 3).astype("float32"), language=lang, word_timestamps=True, condition_on_previous_text=False, vad_filter=False)
    H = [(norm(w.word), w.start, w.end) for s in seg for w in s.words if norm(w.word)]
    if not H: die("no speech was heard in this audio file")
    S = [(li, w) for li, l in enumerate(L) for w in l["text"].split()]; n = [norm(w) for _, w in S]; T: list = [None] * len(S); same = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, n, [h[0] for h in H], autojunk=False).get_opcodes():
        if tag == "equal":
            same += i2 - i1
            for k in range(i2 - i1): T[i1 + k] = H[j1 + k][1:]
        elif tag == "insert" and j2 - j1 >= 3: print(f"EXTRA words heard at {H[j1][1]:.1f}-{H[j2 - 1][2]:.1f} s, not in the script: {' '.join(h[0] for h in H[j1:j2])[:160]}")
        elif tag == "replace":   # numbers, names, spelling: share the heard time by word length
            a, b = H[j1][1], H[j2 - 1][2]; ln = [max(1, len(x)) for x in n[i1:i2]]; q = a
            for k, x in enumerate(ln): e = q + (b - a) * x / sum(ln); T[i1 + k] = (q, e); q = e
    (d / "heard.txt").write_text(" ".join(h[0] for h in H), encoding="utf-8")
    end = len(y) / SR; i = 0; missing = [S[k][1] for k in range(len(S)) if T[k] is None and n[k]]
    while i < len(T):   # words that were not heard: spread over the gap
        if T[i]: i += 1; continue
        j = i
        while j < len(T) and not T[j]: j += 1
        a = T[i - 1][1] if i else H[0][1]; b = max(a + .02, T[j][0] if j < len(T) else min(end, a + .3 * (j - i)))
        for k in range(i, j): T[k] = (a + (b - a) * (k - i) / (j - i), a + (b - a) * (k - i + 1) / (j - i))
        i = j
    hop = SR // 100; lv = np.sqrt(np.array([np.mean(y[i:i + hop] ** 2) for i in range(0, max(hop, len(y) - hop), hop)])); loud = lv > max(lv.max() * .025, 1e-4)
    for k, (a, b) in enumerate(T):   # a word can't start in silence: move its start to where the sound begins
        i, j = int(a * 100), min(len(loud), int(b * 100))
        while i < j - 6 and not loud[i:i + 3].all(): i += 1
        T[k] = (max(a, i / 100), b)
    out = []
    for li, l in enumerate(L):
        W = [{"w": w, "s": round(float(T[k][0]), 3), "e": round(float(T[k][1]), 3)} for k, (q, w) in enumerate(S) if q == li]; out.append({**l, "start": W[0]["s"], "end": W[-1]["e"], "words": W})
    return out, same / max(1, len([x for x in n if x])), missing, [h[0] for h in H]


def fetch(link: str, dst: Path) -> Path:
    """Download a finished voice (for example the link the ElevenLabs connector gives)."""
    import requests
    try:
        with requests.get(link, stream=True, timeout=120) as r:
            if r.status_code in (401, 403, 404, 410): die("this download link no longer works (ElevenLabs links end after about two hours). Ask the connector for a new link to the SAME generation; don't generate again, that costs credits")
            r.raise_for_status(); kind = r.headers.get("content-type", ""); size = 0
            if "html" in kind or "json" in kind: die("this link is a web page, not an audio file. Use the direct download link")
            with open(dst, "wb") as f:
                for c in r.iter_content(1 << 20):
                    size += len(c); f.write(c)
                    if size > 300e6: die("this file is too large for a voice")
    except requests.RequestException as e: die(f"the voice could not be downloaded ({type(e).__name__}). Is the internet working?")
    return dst


def voice_file(a, known: list | None = None) -> None:
    """known = [(start, end)] of every line, when we made the voice ourselves: then it can't be the wrong recording."""
    import numpy as np
    d = video_dir(a.video); L = script_of(d); raw, kept = d / "voice_original", d / "voice_new"; files = []; tmp = d / "voice_copying"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    for i, x in enumerate(a.audio):
        if re.match(r"https?://", x): files.append(fetch(x, tmp / f"{i + 1:02}.mp3")); continue
        f = Path(x).expanduser()
        if not f.exists(): die(f"audio file not found: {f}")
        files.append(Path(shutil.copy2(f, tmp / f"{i + 1:02}{f.suffix.lower()}")))
    parts = []
    for f in files: parts += [read_audio(f), np.zeros(int(.25 * SR))]
    y = np.concatenate(parts[:-1]); shutil.rmtree(kept, ignore_errors=True); tmp.rename(kept); lines, score, missing, _ = listen(y, L, d, a.lang)
    print(f"{score * 100:.0f} % of the script words were heard exactly (numbers and names often look different, that is fine)")
    if missing: print("not heard at all: " + ", ".join(missing[:25]))
    if known:
        lines = [at_known(l, *k) for l, k in zip(lines, known)]
        if score < .6: print("FIX: few of the script's words were heard in the free voice. Listen to it: is something missing or wrong? (Unusual names and numbers alone are fine)")
    elif score < .6: die(f"this recording does not match the script. Change script.json to the words that were really said (or record again), then run this again. The new audio is kept in {kept}; the earlier voice was not touched")
    if raw.exists(): raw.rename(d / f"voice_original-old-{time.strftime('%H%M%S')}")   # a recording is never thrown away
    kept.rename(raw)
    finish_voice(d, y, lines); disapprove(d, "voice", "video"); write_md(d)


def at_known(l: dict, a: float, b: float) -> dict:
    """Keep the heard word times if they lie inside the line, otherwise share the line's time by word length."""
    W = l["words"]
    if W[0]["s"] > a - .25 and W[-1]["e"] < b + .35 and W[0]["s"] < a + .5 and W[-1]["e"] > b - .35: return l
    n = [len(w["w"]) + 1 for w in W]; q = a; out = []
    for w, k in zip(W, n): e = q + (b - a) * k / sum(n); out.append({"w": w["w"], "s": round(q, 3), "e": round(e, 3)}); q = e
    return {**l, "start": round(a, 3), "end": round(b, 3), "words": out}


# ------------------------------------------------------------ the free voice

def need_kokoro() -> None:
    if any(not (ENGINE / "kokoro" / n).exists() for n in KOKORO): die("the free voice is not on this computer yet. Ask the user if you may download it now (about 200 MB, once), then run the same command with --download")


def get_kokoro() -> None:
    import hashlib, requests
    if any(not (ENGINE / "kokoro" / n).exists() for n in KOKORO) and shutil.disk_usage(HOME).free < 5e8: die("this disk is almost full: the free voice needs about 0.5 GB")
    for n, want in KOKORO.items():
        f = ENGINE / "kokoro" / n; part = f.with_name(n + ".part"); f.parent.mkdir(parents=True, exist_ok=True)
        if f.exists(): continue
        print(f"free voice: downloading {n} …", flush=True)
        try:
            have = part.stat().st_size if part.exists() else 0   # goes on where it stopped
            with requests.get(KOKORO_URL + n, stream=True, timeout=60, headers={"Range": f"bytes={have}-"} if have else {}) as q:
                if q.status_code != 416:
                    q.raise_for_status()
                    with open(part, "ab" if q.status_code == 206 else "wb") as o:
                        for c in q.iter_content(1 << 20): o.write(c)
        except requests.RequestException as e: die(f"the download stopped ({type(e).__name__}). Is the internet working? The same command goes on where it stopped")
        h = hashlib.sha256()
        with open(part, "rb") as i:
            for c in iter(lambda: i.read(1 << 20), b""): h.update(c)
        if h.hexdigest() != want: part.unlink(); die("the downloaded voice file is damaged. Run the same command once more")
        part.rename(f)


def say(a) -> None:
    import hashlib, numpy as np, soundfile as sf; from scipy.signal import resample_poly
    d = video_dir(a.video); L = script_of(d); c = channel(d); lang = (c.get("language") or "en")[:2]
    if lang not in TRY: die(f"the free voice does not speak '{lang}' (only {', '.join(TRY)}). Use their own voice, a website or ElevenLabs")
    if "script" not in load(d / "video.json").get("ok", {}): die("the user has not said yes to the script yet: run `script` first")
    for l in L:
        if l.get("say") and len(l["say"].split()) < .6 * len(l["text"].split()): die(f"line {l['id']}: \"say\" must hold the WHOLE line, only with the hard word spelled as it sounds. Now only \"{l['say']}\" would be spoken")
    get_kokoro(); import onnxruntime; onnxruntime.set_default_logger_severity(3); from kokoro_onnx import Kokoro   # otherwise hundreds of harmless warnings
    K = Kokoro(str(ENGINE / "kokoro" / list(KOKORO)[0]), str(ENGINE / "kokoro" / list(KOKORO)[1])); mine = [v for v in K.voices.files if v[0] in SPEAKS and SPEAKS[v[0]][:2] == lang]
    def speak(text: str, voice: str):
        if voice not in mine: die(f"there is no free voice '{voice}' for this channel's language. There are: {', '.join(mine)}")
        f = d / "voice_parts" / (hashlib.sha256(f"{text}|{voice}|{a.speed}".encode()).hexdigest()[:20] + ".wav")   # after a change only the changed lines are spoken again
        if not f.exists():
            try: y, sr = K.create(text, voice=voice, speed=a.speed, lang=SPEAKS[voice[0]])
            except ValueError as e: die(f"the free voice can't say this line: {text[:80]} ({e})")
            y = resample_poly(np.asarray(y, dtype="float64"), SR, sr); hop = SR // 100; lv = np.sqrt(np.array([np.mean(y[i:i + hop] ** 2) for i in range(0, max(1, len(y) - hop), hop)])); on = np.flatnonzero(lv > lv.max() * .02)   # no silence at the ends, and every voice equally loud
            y = y[max(0, on[0] - 3) * hop:(on[-1] + 6) * hop]; y = y / (np.sqrt(np.mean(lv[lv > lv.max() * .1] ** 2)) + 1e-9) * .09; y = y / max(1.0, np.abs(y).max() / .95)
            f.parent.mkdir(exist_ok=True); tmp = f.with_suffix(".tmp"); sf.write(str(tmp), y, SR, subtype="PCM_16", format="WAV"); tmp.replace(f)   # never half a file, if this is stopped
        return sf.read(str(f), dtype="float64")[0]
    spoken = lambda l: l.get("say") or l["text"]   # "say" = how a hard name sounds, only for the voice
    if a.try_ is not None:
        text = " ".join(spoken(l) for l in L[:3])[:260]; out = d / "voice-samples"; out.mkdir(exist_ok=True)
        for v in a.try_ or a.voice or TRY[lang]:
            tmp = out / "tmp.wav"; sf.write(str(tmp), speak(text, v), SR); ff("-i", tmp, "-b:a", "160k", out / f"{v}.mp3"); tmp.unlink(); print(f"sample: {out / f'{v}.mp3'}")
        return
    names = a.voice or load(d / "video.json").get("free_voice") or ([c["free_voice"]] if c.get("free_voice") else None)
    if not names: die("which voice? Let the user hear some with --try first")
    cast = dict(n.split("=", 1) for n in names if "=" in n); one = next((n for n in names if "=" not in n), None); lost = sorted({l.get("speaker") or "the narrator" for l in L if not (cast.get(l.get("speaker")) or one)})
    who = sorted({l["speaker"] for l in L if l.get("speaker")}); odd = [n for n in cast if n not in who]
    if odd: die(f"no line in the script is spoken by {', '.join(odd)}. Speakers in script.json: {', '.join(who) or 'none'}")
    if lost: die(f"no voice chosen for {', '.join(lost)}: add for example \"{lost[0]}=af_heart\", or one more voice for everyone else")
    print("speaking …", flush=True); parts, known, t = [], [], .15; parts.append(np.zeros(int(t * SR))); t0 = time.time()
    for i, l in enumerate(L):
        y = speak(spoken(l), cast.get(l.get("speaker")) or one); parts.append(y); known.append((t, t + len(y) / SR)); gap = .7 if l["text"].rstrip().endswith(("…", "...")) else .4 if re.search(r"[.!?।]\W*$", l["text"]) else .15; parts.append(np.zeros(int(gap * SR))); t += (len(y) + len(parts[-1])) / SR
    print(f"spoken in {time.time() - t0:.0f} s"); f = d / "voice_free.wav"; sf.write(str(f), np.concatenate(parts), SR, subtype="PCM_16"); a.audio, a.lang = [str(f)], None
    voice_file(a, known); f.unlink(); remember(d, free_voice=names)


def finish_voice(d: Path, y, lines: list[dict]) -> None:
    import numpy as np, soundfile as sf
    # cut dead air at both ends, keep the times right
    a, b = max(0.0, lines[0]["start"] - .12), min(len(y) / SR, lines[-1]["end"] + .3); y = y[int(a * SR):int(b * SR)]; lines = [{**l, **shift(l, -a)} for l in lines]
    y = y / (np.abs(y).max() + 1e-9) * .89; v = load(d / "video.json"); dur = round(max(len(y) / SR, lines[-1]["end"]) + 1.2, 2); sf.write(str(d / "voice.wav"), y, SR, subtype="PCM_16")
    save(d / "timing.json", {"duration": dur, "width": v["width"], "height": v["height"], "lines": lines})
    if (d / "page").exists(): shutil.copy2(d / "timing.json", d / "page" / "timing.json")
    for p in (d / "styles").glob("*/film.js"): shutil.copy2(d / "timing.json", p.parent / "timing.json")
    ws = [w for l in lines for w in l["words"]]; gaps = [(p["e"], n["s"] - p["e"]) for p, n in zip(ws, ws[1:]) if n["s"] - p["e"] > 1.2]
    print(f"voice ready: {dur:.1f} s, {len(lines)} lines" + (f"; long pauses at {', '.join(f'{t:.1f} s ({g:.1f} s)' for t, g in gaps[:6])}" if gaps else ""))


# ------------------------------------------------------------ page and checks

def copy_page(dst: Path, kind: str) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for f in ("index.html", "stage.js", *(["person.js"] if kind == "2d" else [])): shutil.copy2(SKILL / "starter" / f, dst / f)
    shutil.copy2(SKILL / "starter" / f"film-{kind}.js", dst / "film.js")


def need_voice(d: Path) -> None:
    if not (d / "timing.json").exists(): die("make the voice first: the pictures follow the spoken words")


def style(a) -> None:
    d = video_dir(a.video); need_voice(d); p = d / "styles" / a.n
    if (p / "film.js").exists(): die(f"style {a.n} is already there; take the next number, so the user can still go back to it")
    copy_page(p, "3d" if a.three else "2d"); shutil.copy2(d / "timing.json", p / "timing.json"); print(f"try the style in {p / 'film.js'} (one scene called '*' is enough)")


def styles(a) -> None:
    need_engine(); d = video_dir(a.video); T = load(d / "timing.json"); w, h = size(d); t = a.at if a.at is not None else round(T["duration"] * .3, 2); items = []
    for n in a.n:
        p = d / "styles" / n
        if not (p / "film.js").exists(): die(f"there is no style {n}: make it with `style` first")
        node(["core/render/still.mjs", p, f"{t:.2f}", "--size", f"{w}x{h}", "--out", p / "picture"]); items.append((p / "picture" / f"t_{t:.2f}.jpg", f"  {n}"))
    sheet(items, d / "styles" / f"choose-{'-'.join(a.n)}.jpg", 3 if h > w else 1)


def page(a) -> None:
    d = video_dir(a.video); need_voice(d); src = d / "styles" / str(a.style)
    if (d / "page" / "film.js").exists() and not a.replace: die("this video already has a page (add --replace to start again; the old one is kept)")
    if a.style and not (src / "film.js").exists(): die(f"there is no style {a.style}")
    if (d / "page").exists(): (d / "page").rename(d / f"page-old-{time.strftime('%H%M%S')}"); (d / "check.json").unlink(missing_ok=True); disapprove(d, "video")
    if a.style: shutil.copytree(src, d / "page", ignore=shutil.ignore_patterns("picture"))
    else: copy_page(d / "page", "3d" if a.three else "2d")
    shutil.copy2(d / "timing.json", d / "page" / "timing.json"); print(f"page ready: write the film in {d / 'page' / 'film.js'}")


def ok(a) -> None:
    d = video_dir(a.video)
    if a.step == "voice": need_voice(d)
    if a.step == "style" and not a.note: die('say which one, for example: ok <video> style "2, cut paper; not 1 (too dark), not 3"')
    approve(d, a.step, a.note); print(f"remembered. Next: {next_step(d)}")


def size(d: Path) -> tuple[int, int]: v = load(d / "video.json"); return v["width"], v["height"]


def shots(a) -> None:
    need_engine(); d = video_dir(a.video); T = load(d / "timing.json"); w, h = size(d); L = T["lines"]; ts = a.times
    if not ts:
        for i, l in enumerate(L):
            if a.lines and l["id"] not in a.lines.split(","): continue
            s, e = (l["start"] if i else 0), (L[i + 1]["start"] if i + 1 < len(L) else T["duration"]); ts += [round(s + (e - s) * k, 2) for k in (.1, .5, .9)]
    out = d / "shots"; shutil.rmtree(out, ignore_errors=True); node(["core/render/still.mjs", d / "page", *[f"{t:.2f}" for t in ts], "--size", f"{w}x{h}", "--out", out])
    cols = 6 if h > w else 4; per = cols * (3 if h > w else 5)
    for q in range(0, len(ts), per): sheet([(out / f"t_{t:.2f}.jpg", f"{t:.2f} s") for t in ts[q:q + per]], out / f"sheet{q // per + 1}.jpg", cols)


def check(a, quiet=False) -> dict:
    need_engine(); d = video_dir(a.video); w, h = size(d); r = json.loads(node([SKILL / "scripts" / "check.mjs", LEMO, d / "page", w, h]).strip().splitlines()[-1]); save(d / "check.json", r)
    for x in r["problems"]: print("FIX: " + x)
    print(f"texts {r['texts']}, sounds {len(r['events'])}, problems {len(r['problems'])}"); return r


# ------------------------------------------------------------ sound

def synth():
    spec = importlib.util.spec_from_file_location("ev_audio", ENGINE / "explainer-video/core/audio/synth_audio.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def mix(d: Path, events: list, dur: float) -> Path:
    import numpy as np, soundfile as sf; from scipy.signal import resample_poly
    M = synth(); n = int(dur * SR); v, _ = sf.read(str(d / "voice.wav"), dtype="float64"); vox = np.zeros(n); vox[:min(n, len(v))] = v[:n]; rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)
    env_ = np.convolve(np.abs(vox), np.ones(SR // 10) / (SR // 10), "same"); on = env_ > env_.max() * .04; vr = rms(vox[on]); cfg = load(d / "video.json"); fit = lambda x: x if getattr(M, "SR", SR) == SR else resample_poly(x, SR, M.SR)
    f = cfg.get("music_file")
    if f:
        y = read_audio(Path(f) if Path(f).is_absolute() else d / f); bed = np.tile(y, -(-n // len(y)))[:n]; bed = np.stack([bed, bed], 1)
    elif (cfg.get("music") or "none") != "none":
        if cfg["music"] not in M.CHORD_PROGRESSIONS: die(f"music must be one of {', '.join(M.CHORD_PROGRESSIONS)}, or \"none\"")
        bed = fit(M.synth_bgm(cfg["music"], dur)); bed = np.pad(bed, ((0, max(0, n - len(bed))), (0, 0)))[:n]
    else: bed = np.zeros((n, 2))
    talk = np.convolve(on.astype(float), np.ones(SR // 2) / (SR // 2), "same").clip(0, 1); gain = 10 ** (-(9 + 8 * np.minimum(1, talk * 1.6)) / 20)   # music: 17 dB under the voice, 9 in the pauses
    bed = bed / rms(bed) * vr * gain[:, None] if np.abs(bed).max() > 0 else bed; fx = np.zeros((n, 2))
    for i, e in enumerate(events):
        t = float(e["t"]); a = int(t * SR)
        if e.get("sound") == "silence":
            b = int((t + float(e.get("dur", .6))) * SR); bed[a:b] = 0; continue
        s = fit(M.synth_sfx(e["sound"], seed=50 + i, pan=float(e.get("pan", 0)))); s = s / (np.abs(s).max() + 1e-9) * vr * 1.1 * float(e.get("gain", 1))
        if 0 <= a < n: s = s[:n - a]; fx[a:a + len(s)] += s
    fade = np.ones(n); k = int(.8 * SR); fade[-k:] = np.linspace(1, 0, k); out = np.stack([vox, vox], 1) + bed * fade[:, None] + fx; out = out / (np.abs(out).max() + 1e-9) * .89; p = d / "sound.wav"; sf.write(str(p), out, SR, subtype="PCM_16"); return p


def still_moments(f: Path, fps=4) -> list[float]:
    import numpy as np
    raw = subprocess.run([ffmpeg(), "-loglevel", "error", "-i", str(f), "-vf", f"fps={fps},scale=90:160", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True).stdout; x = np.frombuffer(raw, np.uint8).reshape(-1, 160, 90).astype(float); m = np.abs(np.diff(x, axis=0)).mean((1, 2)); k = int(1.5 * fps)
    out: list = []
    for i in range(len(m) - k + 1):
        if m[i:i + k].max() < .35 and (not out or i / fps - out[-1] > 1.5): out.append(i / fps)
    return out


# ------------------------------------------------------------ the player: the film live in the browser, nothing rendered

def notes_of(d: Path) -> list: return load(d / "review.json", [])


def merge_notes(old: list, sent: list) -> list:
    """The player sends its whole list, but it may not know yet what was read or done here meanwhile."""
    known = {n["id"]: n for n in old}; return [{"id": str(q["id"])[:60], "t": round(float(q["t"]), 2), "text": str(q["text"])[:2000], "read": known.get(q["id"], {}).get("read", False), "done": known.get(q["id"], {}).get("done", False)} for q in sent]


def play(a) -> None:
    d = video_dir(a.video); r = check(a); mix(d, r["events"], load(d / "timing.json")["duration"]); info = d / "player.json"; old = load(info)
    if old:   # the player is still open from before: it sees the new version by itself
        try:
            with urllib.request.urlopen(old["url"] + "state", timeout=2) as q:
                if json.load(q)["video"] == d.name: print(f"the player is still running and offers the new version: {old['url']} (give the user this address in case they closed the window)"); return
        except Exception: pass
    v = load(d / "video.json"); roots = {"page": d / "page", "node_modules": LEMO / "node_modules"}
    types = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".json": "application/json", ".wav": "audio/wav", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".ttf": "font/ttf", ".otf": "font/otf"}

    class Web(http.server.BaseHTTPRequestHandler):
        def log_message(self, *x): pass

        def send(self, body: bytes, kind="application/json", code=200):
            self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.end_headers()
            try: self.wfile.write(body)
            except ConnectionError: pass

        def own(self) -> bool:   # only this computer's own player page may talk to us, no other website
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            path = urllib.request.unquote(self.path.split("?")[0]).strip("/")
            if not self.own(): return self.send(b"{}", code=403)
            if path == "": return self.send((SKILL / "starter" / "player.html").read_bytes(), types[".html"])
            if path == "state":
                stamp = max([f.stat().st_mtime for f in (d / "page").glob("*") if f.is_file()] + [(d / "sound.wav").stat().st_mtime])
                return self.send(json.dumps({"video": d.name, "title": v["title"], "width": v["width"], "height": v["height"], "duration": load(d / "timing.json")["duration"], "stamp": stamp, "notes": notes_of(d), "words": {**load(SKILL / "starter" / "player-words.json"), **load(d.parent.parent / "memory" / "player-words.json", {})}}).encode())
            if path == "sound.wav": return self.send((d / "sound.wav").read_bytes(), types[".wav"])
            top, _, rest = path.partition("/"); root = roots.get(top)
            if root:
                f = (root / rest).resolve()
                if f.is_file() and f.is_relative_to(root.resolve()): return self.send(f.read_bytes(), types.get(f.suffix.lower(), "application/octet-stream"))
            self.send(b"not found", "text/plain", 404)

        def do_POST(self):
            if not self.own() or self.path != "/notes" or self.headers.get("Content-Type") != "application/json": return self.send(b"{}", code=403)
            n = int(self.headers.get("Content-Length") or 0)
            if n > 1_000_000: return self.send(b"{}", code=413)
            try: x = merge_notes(notes_of(d), json.loads(self.rfile.read(n)))
            except (ValueError, KeyError, TypeError): return self.send(b"{}", code=400)
            save(d / "review.json", x); self.send(b'{"saved": true}')

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Web); url = f"http://127.0.0.1:{s.server_port}/"; save(info, {"url": url}); print(f"PLAYER: {url}\n(this keeps running until it is stopped)", flush=True)
    if not a.no_open: webbrowser.open(url)
    try: s.serve_forever()
    except KeyboardInterrupt: pass
    finally: info.unlink(missing_ok=True)


def notes(a) -> None:
    d = video_dir(a.video); N = notes_of(d); todo = [n for n in N if not n["done"]]
    if a.done:
        save(d / "review.json", [{**n, "done": n["done"] or n["read"]} for n in N]); new_ = [n for n in todo if not n["read"]]; print(f"{len(todo) - len(new_)} notes marked as done" + (f". {len(new_)} NEW notes came in meanwhile: run `notes` again" if new_ else "")); return
    for n in sorted(todo, key=lambda n: n["t"]): print(f"at {n['t']:.1f} s: {n['text']}")
    if N: save(d / "review.json", [{**n, "read": True} for n in N])
    print(f"{len(todo)} open, {len(N) - len(todo)} done" if N else "the user wrote no notes in the player")


def render(d: Path, fps: int, out: Path, workers: int) -> None:
    w, h = size(d); t0 = time.time(); node(["core/render/video.mjs", d / "page", "--fps", fps, "--workers", workers, "--size", f"{w}x{h}", "--out", out]); print(f"pictures drawn in {time.time() - t0:.0f} s")


def rough(a) -> None:
    d = video_dir(a.video); r = check(a); dur = load(d / "timing.json")["duration"]; tmp = d / "rough_silent.mp4"; render(d, 5, tmp, a.workers); s = mix(d, r["events"], dur)
    ff("-i", tmp, "-i", s, "-vf", "scale=-2:960" if size(d)[1] > size(d)[0] else "scale=960:-2", "-c:v", "libx264", "-crf", 26, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", d / "rough.mp4"); st = still_moments(tmp); tmp.unlink()
    for t in st: print(f"FIX: nothing moves for 1.5 s from {t:.1f} s")
    print(f"rough version: {d / 'rough.mp4'}")


def final(a) -> None:
    d = video_dir(a.video)
    if "video" not in load(d / "video.json").get("ok", {}): die("the user has not said yes to this version yet. Show it with `play`, then `ok <video> video`")
    r = check(a)
    if r["problems"] and not a.anyway: die("fix the points above first (or --anyway if the user has seen them and agrees)")
    T = load(d / "timing.json"); v = load(d / "video.json"); tmp = d / "final_silent.mp4"; render(d, v.get("fps", 30), tmp, a.workers); s = mix(d, r["events"], T["duration"]); O = d.parent.parent / "output" / d.name; O.mkdir(parents=True, exist_ok=True); out = O / f"{d.name}.mp4"; n = 2
    while out.exists(): out = O / f"{d.name}-v{n}.mp4"; n += 1   # an older finished version is never overwritten
    ff("-i", tmp, "-i", s, "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-preset", "slow", "-crf", 18, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", SR, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out); tmp.unlink()
    info = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(out), "-af", "volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr; m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info); dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]); vol = re.search(r"mean_volume: ([-\d.]+)", info); bad = []
    if abs(dur - T["duration"]) > .5: bad.append(f"length is {dur:.1f} s, expected {T['duration']:.1f} s")
    if not vol or float(vol[1]) < -35: bad.append("the sound is missing or far too quiet")
    if f"{v['width']}x{v['height']}" not in info: bad.append("wrong picture size")
    st = still_moments(out); print(*[f"NOTE: nothing moves for 1.5 s from {t:.1f} s" for t in st], sep="\n") if st else None
    srt(O, T); ff("-ss", min(.4, dur / 2), "-i", out, "-frames:v", 1, O / "cover.jpg")
    if bad: die("; ".join(bad))
    remember(d, final=str(out.relative_to(d.parent.parent).as_posix())); print(f"FINISHED: {out} ({dur:.1f} s, {out.stat().st_size / 1e6:.0f} MB)\nalso: captions.srt, cover.jpg")


def srt(O: Path, T: dict) -> None:
    f = lambda t: f"{int(t // 3600):02}:{int(t % 3600 // 60):02}:{int(t % 60):02},{int(t % 1 * 1000):03}"; (O / "captions.srt").write_text("\n".join(f"{i}\n{f(l['start'])} --> {f(l['end'] + .15)}\n{l['text']}\n" for i, l in enumerate(T["lines"], 1)), encoding="utf-8")


def with_packages(*more) -> None:
    """Start this same command again, with the packages."""
    cmd = [os.environ.get("UV") or shutil.which("uv") or die("uv was not found: run this with `uv run`"), "run", "--no-project", "--python", ">=3.11,<3.14"]
    for x in [*PACKAGES, *more]: cmd += ["--with", x]
    cmd += ["python", str(Path(__file__).resolve()), *sys.argv[1:]]; e = {**os.environ, "VM_PACKAGES": "1"}; sys.stdout.flush()
    if os.name == "nt": sys.exit(subprocess.call(cmd, env=e))
    os.execve(cmd[0], cmd, e)   # takes the place of this process, so stopping it also stops the player


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("--channel", dest="which", help="the channel folder, when a project has several"); s = p.add_subparsers(dest="cmd", required=True)
    def add(n, f, video=True):
        q = s.add_parser(n); q.set_defaults(f=f)
        if video: q.add_argument("video")
        return q
    kind = lambda q: (g := q.add_mutually_exclusive_group(required=True), g.add_argument("--2d", dest="two", action="store_true"), g.add_argument("--3d", dest="three", action="store_true"))[0]
    add("setup", setup, False); add("status", status, False); add("commands", commands, False); q = add("refs", refs, False); q.add_argument("--again", action="store_true")
    q = add("channel", make_channel, False); q.add_argument("name"); q.add_argument("--format", choices=["tall", "wide"]); q.add_argument("--length", type=int); q.add_argument("--never", nargs="*", help="added to the list"); q.add_argument("--replace-never", action="store_true", help="the list becomes only what --never says")
    q.add_argument("--free-voice", help="for example af_heart")
    for n in ("handle", "niche", "audience", "language", "tone", "voice"): q.add_argument("--" + n)
    q = add("new", new, False); q.add_argument("title"); q.add_argument("--wide", action="store_true"); q.add_argument("--tall", action="store_true")
    add("script", script); q = add("voice-file", voice_file); q.add_argument("audio", nargs="+"); q.add_argument("--lang")
    q = add("say", say); q.add_argument("voice", nargs="*"); q.add_argument("--try", dest="try_", nargs="*", metavar="VOICE"); q.add_argument("--speed", type=float, default=1.0); q.add_argument("--download", action="store_true", help="the user agreed to the download")
    q = add("style", style); q.add_argument("n"); kind(q); q = add("styles", styles); q.add_argument("n", nargs="+"); q.add_argument("--at", type=float)
    q = add("page", page); kind(q).add_argument("--style"); q.add_argument("--replace", action="store_true")
    q = add("ok", ok); q.add_argument("step", choices=["voice", "style", "video"]); q.add_argument("note", nargs="?", default="")
    q = add("shots", shots); q.add_argument("times", nargs="*", type=float); q.add_argument("--lines"); add("check", check)
    q = add("play", play); q.add_argument("--no-open", action="store_true"); q = add("notes", notes); q.add_argument("--done", action="store_true")
    for n, f in (("rough", rough), ("final", final)): q = add(n, f); q.add_argument("--workers", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)))
    q.add_argument("--anyway", action="store_true"); a = p.parse_args(); CHOSEN[0] = a.which
    if a.cmd in HEAVY and not os.environ.get("VM_PACKAGES"):
        if a.cmd != "setup": need_engine()   # otherwise the packages would be downloaded before the user agreed
        if a.cmd == "say" and not a.download: need_kokoro()
        with_packages(*([KOKORO_PACKAGE] if a.cmd == "say" else []))
    a.f(a)


if __name__ == "__main__": main()
