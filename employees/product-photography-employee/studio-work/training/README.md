# Training: editing tutorials studied by this employee

Put tutorial video files (mp4, mov, mkv, webm) in this folder, or anywhere, and run:

```bash
python3 scripts/study_video.py studio-work/training/my-video.mp4
```

Each video gets its own folder here with `transcript.md` (timestamped speech), `frames/` (stills where the screen changes), `sheet-NN.jpg` (contact sheets of those stills) and `NOTES.md`.

Then the agent reads the transcript beside the sheets, writes the techniques into that video's `NOTES.md`, and adds a short entry under "Learned from video" in `.agents/skills/product-photo-creator/references/editing-craft.md`, naming the video, the technique, the settings, and where it lands in `scripts/editkit.py`. If a technique is new, it is added to `editkit.py` with a self test check.

The video files themselves are not committed to the repository. Only the notes are.
