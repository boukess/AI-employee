# Product Photography Employee: release history

## 1.2.0, 2026-12-01

- The employee can now finish real photographs, not only restage them. `references/editing-craft.md` in the product-photo-creator skill says when to use each tool: order of operations, reading a photo, black and white points, exposure, shadows and highlights, point and channel curves (luma versus RGB mode), luminosity masks, colour range, skin, sky and subject masks, mask refinement and checking, dodge and burn, frequency separation, white balance, HSL, vibrance, colour grading, clarity, texture, dehaze, noise, three stage sharpening, resizing, cropping and export targets, with starting recipes per kind of shot.
- `scripts/editkit.py` does the work in Python with numpy, Pillow and OpenCV, and reads JPEG, PNG, TIFF, HEIC and camera RAW. `analyze` measures a photo and gives first pass advice. It carries a self test (`python3 scripts/editkit.py --selftest`).
- `scripts/study_video.py` turns a tutorial video into a timestamped transcript (local Whisper model), stills at every screen change and contact sheets, so the member can train the employee with videos. What a video teaches is written under "Learned from video". Video files and stills are not committed.
- Lessons from trial edits on the member's own portraits are written into the reference: a colour only skin mask also selects grass and brick, GrabCut leaks onto ground of similar colour, and lifting shadows by multiplying RGB turns navy clothing electric blue. The toolkit now guards against the last one by default.
- First two tutorials studied (music only Instagram reels, read from their on screen text): cooling the blacks with the red channel of the tone curve, and sculpting a shaft of sunlight with gradient, subject and background masks. Both were tested on the member's photos and calibrated; notes are in `studio-work/training/` and under "Learned from video". `light_band` is new in `editkit.py`.
- Two more reels studied, both drawn as labelled masks: guide the eye by sinking the foreground and corners, making the light source glow with negative dehaze, and giving clarity and texture only to the subject. `dehaze` now accepts a negative amount and a mask.
- Two more reels from the same creator (a tree tunnel road and a night street) confirm the masking method, now written as a five step template with the colour grade as the last step and a recipe table row. Tested on member photos: the night grade has to be lighter and skip the subject.
- A fifth masking reel adds removing distractions and a grade that keeps the subject warm. `editkit.py` gains `remove`, which fills a masked object from its surroundings and heals texture from the best matching nearby patch; tested on fallen leaves on an asphalt path.
- `study_video.py` decodes audio with ffmpeg, because faster-whisper's bundled decoder failed on the member's phone recordings, and skips transcription for silent videos.
- The Python scripts are not run by `.github/scripts/selftests.mjs`, which runs `.mjs` scripts only. Run their self tests by hand.

## 1.1.0, 2026-11-07

- The kit now knows PhotoCraft, GIMP-ML, Compositor, SolidCraft, and PixPic. `INTEGRATIONS.md` is the source for when to use each one, how to run it, and whether Windows and Linux can run it.
- Skills under `.agents/skills/` point at the pinned submodules. They do not copy upstream source.
- Compositor is recorded as Mac only. PixPic is recorded as an iOS app. Neither is usable on the Windows desktop or on Linux.
- GIMP-ML stays optional. It needs the member's own provider key and does not store one.
- genoffice is named and left unwired.
- The host image tool remains the default for a quick studio restage.
- `scripts/integration-check.mjs` reports checkout state and does not install packages.

## 1.0.0, 2026-10-13

- Initial conversational kit. Host image tools restage an uploaded product photo. No scheduled routines.

The version this kit ships as lives in `VERSION`. This file is written by the people who publish the kit and **no routine ever writes it**.
