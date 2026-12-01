#!/usr/bin/env python3
"""study_video: turn an editing tutorial video into something an agent can read.

For each video it writes, into studio-work/training/<video name>/:
  transcript.md    timestamped speech, from a local Whisper model
  frames/          stills where the screen changes (sliders, curves, masks being shown)
  sheet-NN.jpg     contact sheets of those stills, 12 per sheet, each labelled with its time
  NOTES.md         an empty notes file to fill with the techniques the video teaches

Then read transcript.md next to the sheets, and write the techniques into NOTES.md and
into references/editing-craft.md in the product-photo-creator skill (Learned from video).

Needs ffmpeg on PATH and: pip install faster-whisper pillow numpy
The first run downloads the Whisper model from huggingface.co.

  python3 study_video.py tutorial.mp4 [more.mp4 ...] [--model small.en] [--every 20]
  python3 study_video.py --selftest
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

KIT = Path(__file__).resolve().parent.parent
OUT_ROOT = KIT / "studio-work" / "training"


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "video"


def stamp(sec):
    sec = int(sec)
    return "%d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60) if sec >= 3600 else "%d:%02d" % (sec // 60, sec % 60)


def duration(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(video)],
                       capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def frames(video, out, every=20, scene=0.12):
    """Keep a still at each scene change and at least one every `every` seconds."""
    out.mkdir(parents=True, exist_ok=True)
    vf = "select='gt(scene,%s)+isnan(prev_selected_t)+gte(t-prev_selected_t,%d)',scale='min(1280,iw)':-2,showinfo" % (scene, every)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "info", "-i", str(video), "-vf", vf, "-vsync", "vfr",
                        "-q:v", "3", str(out / "f%05d.jpg")], capture_output=True, text=True)
    times = [float(t) for t in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    files = sorted(out.glob("f*.jpg"))
    named = []
    for f, t in zip(files, times + [0.0] * (len(files) - len(times))):
        nf = out / ("t%06d.jpg" % int(t))
        if nf.exists():
            f.unlink()
            continue
        f.rename(nf)
        named.append((t, nf))
    return named


def sheets(stills, out, per=12, cols=3, thumb=420):
    made = []
    for n in range(0, len(stills), per):
        group = stills[n:n + per]
        ims = []
        for t, p in group:
            im = Image.open(p).convert("RGB")
            im.thumbnail((thumb, thumb))
            ims.append((t, im))
        cell_h = max(im.height for _, im in ims) + 24
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (thumb + 8), rows * cell_h), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for i, (t, im) in enumerate(ims):
            x, y = (i % cols) * (thumb + 8), (i // cols) * cell_h
            sheet.paste(im, (x, y + 22))
            d.text((x + 4, y + 4), stamp(t), fill=(255, 220, 80))
        p = out / ("sheet-%02d.jpg" % (n // per + 1))
        sheet.save(p, quality=88)
        made.append(p)
    return made


def audio(video):
    """Decode the soundtrack with ffmpeg to 16 kHz mono float. Whisper's own decoder (PyAV)
    breaks when its version drifts from faster-whisper's, and phone recordings may have no audio."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
                        "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32) if r.returncode == 0 else np.zeros(0, np.float32)


def transcribe(video, model_name):
    samples = audio(video)
    if samples.size < 16000 or float(abs(samples).max()) < 1e-3:
        return [], "none (silent)"
    from faster_whisper import WhisperModel
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segs, info = model.transcribe(samples, vad_filter=True, beam_size=1)
    return [(s.start, s.text.strip()) for s in segs], info.language


def study(video, model_name="small.en", every=20):
    video = Path(video)
    out = OUT_ROOT / slug(video.stem)
    if out.exists():
        shutil.rmtree(out / "frames", ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    length = duration(video)
    stills = frames(video, out / "frames", every=every)
    made = sheets(stills, out)
    lines, lang = transcribe(video, model_name)
    # group speech into paragraphs of about thirty seconds so it reads like notes
    paras, cur, start = [], [], None
    for t, text in lines:
        if start is None:
            start = t
        cur.append(text)
        if t - start > 30:
            paras.append((start, " ".join(cur)))
            cur, start = [], None
    if cur:
        paras.append((start, " ".join(cur)))
    body = ["# Transcript: " + video.name, "",
            "Length %s. Language %s. %d stills on %d sheets." % (stamp(length), lang, len(stills), len(made)), ""]
    body += ["**%s** %s" % (stamp(t), text) for t, text in paras]
    (out / "transcript.md").write_text("\n\n".join(body) + "\n", encoding="utf-8")
    notes = out / "NOTES.md"
    if not notes.exists():
        notes.write_text("# What " + video.name + " teaches\n\nSource file: " + video.name +
                         "\n\n## Techniques\n\n## Settings worth copying\n\n## When to use it, and when not\n\n"
                         "## Applied in editkit as\n", encoding="utf-8")
    return {"video": video.name, "folder": str(out), "length": stamp(length), "stills": len(stills),
            "sheets": [p.name for p in made], "transcript_paragraphs": len(paras)}


def selftest():
    tmp = OUT_ROOT.parent / ".study-selftest"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        clip = tmp / "clip.mp4"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10:duration=6",
                        "-f", "lavfi", "-i", "color=c=red:size=320x240:rate=10:duration=6",
                        "-filter_complex", "[0][1]concat=n=2:v=1[v]", "-map", "[v]", str(clip)], check=True)
        stills = frames(clip, tmp / "frames", every=4)
        made = sheets(stills, tmp)
        checks = [("duration", abs(duration(clip) - 12) < 0.5), ("stills found", len(stills) >= 2),
                  ("scene cut caught", any(5 <= t <= 7 for t, _ in stills)), ("sheet written", bool(made)),
                  ("stamp", stamp(75) == "1:15" and stamp(3725) == "1:02:05"), ("slug", slug("My Video! v2") == "my-video-v2")]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(("  ok    " if ok else "  FAIL  ") + n)
    print("study_video selftest: " + ("PASS (%d checks)" % len(checks) if not bad else "FAIL: " + ", ".join(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--model", default="small.en", help="Whisper model. small.en is a good default; medium.en is slower and better")
    ap.add_argument("--every", type=int, default=20, help="keep at least one still every N seconds")
    a = ap.parse_args()
    for v in a.videos:
        print(json.dumps(study(v, a.model, a.every)), flush=True)
