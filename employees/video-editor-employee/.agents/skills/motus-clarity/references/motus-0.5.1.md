# Motus 0.5.1: learned engine and style contract

Reviewed 2026-12-24. Upstream: [kyleherbel/motus](https://github.com/kyleherbel/motus/tree/6e417158c768fbf6beebd5296bbba338f1256267), commit `6e417158c768fbf6beebd5296bbba338f1256267` (0.5.1). MIT code, separately licensed fonts. This is an original study note, not a copy of the engine, media, music or assets. Reviewed README, AGENTS, architecture, edit and new-style skills, plan contract, changelog, license and all seven style manifests. No local engine, effects, audio, install or render tested.

## Select the right job

Motus specifically targets a single speaking presenter, vertical Reels/Shorts/TikTok. A raw take may be cut; a locked edit keeps all frames and gets graphics. It is not a multitrack gaming-montage or long-form assembly engine. The existing IBP_Desktop free Resolve/FFmpeg/FCPXML/Remotion workflow is the default. Use the Motus planning method with the existing renderer, or explicitly select the separate Motus engine for a compatible job after preflight.

Requirements upstream: Node 22+, FFmpeg/ffprobe, Chrome/Chromium/Edge, Python 3.9+ with faster-whisper. Upstream reports successful macOS and Windows 10/11 tests; Apple Vision face tracking/person matte is macOS-only, so Windows uses no-matte/center-framing fallbacks. Linux is not established as an end-to-end tested platform here. Claude Code plugin supported upstream; Codex plugin experimental. Do not claim a member-machine installation or a successful render from these docs.

## Seven measured styles (all beta)

Pick one primary style, based on the speaker's topic and capture, not all seven together.

| ID (version) | Use | Visual decisions |
|---|---|---|
| ribbon-depth (0.2.0) | Premium personal brand, product or training reels | Darkened room and bright presenter; optional 3D glass ribbon; frosted cards and meaningful diagrams; capsule and italic emphasis; controlled blur/shakes and layout changes. Orange, violet or light lime; motion and ribbon controls. Prefer clean fallback without a matte. |
| editorial-proof (0.2.0) | Product claims, comparisons, factual explainers | Claim followed by real evidence; white grid, bottom speaker panel and dark focus/full presenter options. Animated question/answer, steps, comparison, before/after and word-level emphasis. Emerald or violet. |
| ember-brief (0.2.0) | Short tool or feature briefing | Dotted/dark graphic field above presenter with action-linked cards. Composite hub, task progression, toggle clicks, capture callouts; two-word caption treatment. About three seconds between graphics is reported style behavior, not a blanket target. |
| night-class (0.1.0) | Teaching, frameworks, lists and how-to | Dark dotted field, small presenter panel, cobalt accents; steps, tables, quotes and charts. Full presenter periodically restores connection. Wide source preferred. |
| open-canvas (0.1.0) | Software/repo walkthroughs, screen-based daily explainers | Drafting grid, selection handles, cursor motions on relevant words, black/white default and four other palettes; voice-only, hard cuts. Measured from one reference clip, so provisional. |
| prop-room (0.1.0) | Teach a tool, skill or workflow through objects | Pale panel and code-drawn illustrative props with moving parts, counters, checklist, picker, file-drop and before/after. Frequent purposeful hard cuts; dark caption plate. |
| seamline (0.1.1) | News and release coverage with permitted source visuals | Real permitted product footage above speaker, two-word pixel text at seam, full-face opinion beats, hard cuts and headline motion. 0.1.1 keeps source colour as recorded. Wide shot preferred; never acquire a clip merely because a product is named. |

The style manifests define the real supported layouts, slots, parameters, tags and beats; check them rather than guessing. Read the matching STYLE.md before executing. For Ribbon Depth also read upstream skills/ribbon-reel/SKILL.md.

## What transfers to Michael's commissioned gaming montage

Keep action selection, gameplay and original conversation rhythm, laughs, escalation and payoff as the primary story. Do not import the presenter panel, 9:16 crop, CTA, or silence rules into gaming unless requested. Transfer the *method*: animate a meaningful count when an event actually occurs, anchor captions and graphics to speech/action, hold a continuing element across cuts, use a simple zoom or illustrated reaction when it serves the moment, and review the actual source before selecting a clip. Keep a source timestamp ledger and exact event definitions. For the pending brief, count the spoken word Geeked (including separate repetitions) and distinct Spanish-speaking turns only as verified in the actual supplied footage; do not fabricate totals, count visual text, or assume ambiguous ASR. Distinguish total source counts from selected edit counts and keep timeline mapping. Confirm the brief's target runtime/aspect on intake if unknown. Preserve genuine non-English speech and verify captions with context; unclear cases stay flagged for review. No mandatory music or imported meme pack.

## Local workflow if the engine is selected

From an inspected, separately installed/pinned Motus checkout (not the AI-employee root), run `node engine/bin/motus.mjs doctor`, confirm the exact available styles via `styles --json`, and use the engine CLI. Do not install or download models just because learning was requested.

1. `init "<video>" --style <id> --mode raw|locked`; ask which mode/style only if missing and material to the edit. Keep original media read only. Choose a horizontal source for a style requiring wide framing when available.
2. `ingest <project>` creates word-timed transcript, audio, candidate silences/retakes, contact sheets and framing. Inspect all of them and maintain the source transcript separately; a candidate retake is not a decision. Confirm uncertain words and stretched ASR words with original audio.
3. Write understanding notes (topic, audience, promise, evidence, outline, editor observations). In raw mode create nonoverlapping kept source ranges in plan/cuts.json. In locked mode keep each frame. On a concise talking-head edit, verify proposed joins in audio troughs, not only subtitle gaps. Leave deliberate pauses, repeated emphasis and other speakers when they matter. No claim of automatic gaming/language counting.
4. `conform <project>` produces the output timeline, frame rate as rational, mapping from source time, retimed words, voice track and proxy. If the cuts change, reconform and revalidate all references. For gaming, implement analogous mapping in the existing editor rather than forcing this engine.
5. Author plan/edit.json against the exact chosen manifest: inclusive consecutive output word ranges, supported layouts and slots, 2-4 genuinely distinct options per scene (plain is a valid treatment), recommended pick, corrected captions, evidence sourced from permitted files. Keep stable element keys within consecutive scenes for continuity. Beats anchor to verified words or bounded scene-relative time; not unsupported fields. Use deterministic seekable motion, with preview and export agreeing.
6. `validate <project>` and fix errors, inspect warnings; `stills <project> --posters --sheet`; inspect every scene. Check visual safe zones, readability, caption spelling and spoken timing, no redundant or invented graphics, verify all joins and source/audio permissions.
7. `studio <project> --open` opens local review; the member can choose between ideas, note changes and lock scenes. Use `wait` and `ack` after revised options when requested. Do not edit review/state.json directly or expose the local Studio publicly. If the member wants the export here, render approved picks without requiring browser interaction.
8. `render <project>`; check ffprobe and decoded playback, duration, 1080x1920 for a vertical short, aspect, output A/V sync, peaks/loudness and no unrequested sound. Upstream aims for -14 LUFS; measure the actual render rather than assume. Keep export, source map, plan and optional editable timeline outside Git. Deliver the draft or final, do not publish by default.

## Media and audio guard

Upstream includes downloaded evidence and bundled sound instructions, which are not authorization. Do not download protected music or use copyrighted music from tutorial/online sources. Do not synthesize music with code or the bundled audio-build scripts. Use an explicitly authorized existing soundtrack only from an uploaded/local/connected file, or the Sound plugin for requested original audio. Disable default beds and sound hooks before preview/render: set `audio.bed: "none"`, `audio.music: null`, `audio.sfx: false`; Night Class also has `look.bed: "off"`, Seamline's `look.opening: "none"`. Verify the effective resolved plan and decoded output; if the renderer cannot guarantee the silence/additions requested, do not use its audio layer. Existing recorded dialogue/game audio from the member's authorized footage may remain. Source visual evidence must be authorized to reuse in the commission and legitimately obtained. No external fetches without authorization, no copied assets or tutorial clips in this kit. Preserve silence when no soundtrack is requested.

## Learn a new style, not a fixed preset

Use only authorized examples, privately. Inventory and measure layout, typography, hook, graphics, motion, structure, colour, audio and presenter. Record sample sizes, uncertainty, timing and evidence; verify any style-defining values independently. Learn what the visual device explains, not just how fast it appears. For new Motus packs, use the style contract and deterministic time-based seek, supported element schemas, validation and side-by-side review of actual renders. Keep original reference files and derived media local; store only abstract rules in the skill. Never imply protected songs, reference videos or paid assets come with a style.

## Primary source reading

- [README](https://github.com/kyleherbel/motus/blob/6e417158c768fbf6beebd5296bbba338f1256267/README.md)
- [Architecture](https://github.com/kyleherbel/motus/blob/6e417158c768fbf6beebd5296bbba338f1256267/docs/ARCHITECTURE.md)
- [Editing skill](https://github.com/kyleherbel/motus/blob/6e417158c768fbf6beebd5296bbba338f1256267/skills/edit/SKILL.md)
- [Edit plan format](https://github.com/kyleherbel/motus/blob/6e417158c768fbf6beebd5296bbba338f1256267/skills/edit/references/edit-plan.md)
- [Style measurement](https://github.com/kyleherbel/motus/blob/6e417158c768fbf6beebd5296bbba338f1256267/docs/ADDING_A_STYLE.md)
- [Change history](https://github.com/kyleherbel/motus/blob/6e417158c768fbf6beebd5296bbba338f1256267/CHANGELOG.md)
- [Style packs](https://github.com/kyleherbel/motus/tree/6e417158c768fbf6beebd5296bbba338f1256267/styles)
