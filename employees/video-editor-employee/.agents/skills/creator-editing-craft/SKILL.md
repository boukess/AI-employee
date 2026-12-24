---
name: creator-editing-craft
description: Choose and execute distinct creator video editing styles from Michael's nine-tutorial curriculum, including humorous gaming, montages, narrative challenges, longer YouTube edits, talking-head explainers, and motion-graphic inserts. Plan content and capture, review real footage, produce and validate a source-preserving edit, and learn from Michael's test and feedback.
---

# Creator editing craft :  BOUKE

This is an additive editorial skill, not a replacement for the existing editor, the Motus clarity workflow, or the creator-specific clipping presets. The nine public tutorial transcripts were studied on 2026-12-24; source-specific claims and their limitations are indexed in [curriculum.md](references/curriculum.md). The examples describe decisions, not assets to copy. No tutorial's original footage, transcripts, graphics, music, LUTs, templates or paid packs are bundled.

## Start with the brief and the actual footage

- Read the parent kit's AGENTS.md and INTEGRATIONS.md. Preserve source media; use the designated project or desktop pack jobs/exports. Obtain only user-supplied/authorized sources. Stay local to the approved source collection.
- Establish audience, platform, purpose, target runtime/aspect ratio, intended emotional effect, and whether the raw footage is a full story, individual clips, or a spoken explainer. Ask only about a missing decision that changes the edit. Otherwise make a reversible first cut and state assumptions.
- For a test with no specified style, scan the actual media before recommending one. Do not assume every gaming video should be a montage or every quiet moment should be cut. Keep Michael's latest explicit direction and creator-specific settings above general recipes.
- Pick **one primary style**; use motion graphics, captions, color, or audio as subordinate techniques. Do not merge all styles automatically.

| Choose when the material is... | Recipe |
|---|---|
| A long YouTube video, highlights, vlog or personality-driven conversation | [Long-form editorial](references/editing-styles.md#long-form-editorial) |
| A funny gameplay cut with quick reactions | [Comedic gaming](references/editing-styles.md#comedic-gaming) |
| A longer gameplay episode with a mix of skill, humor and context | [Curated gameplay](references/editing-styles.md#curated-gameplay) |
| A skill or action montage with discrete visual impacts | [Action montage](references/editing-styles.md#action-montage) |
| A challenge with a goal, obstacles and a resolution | [Narrative challenge](references/editing-styles.md#narrative-challenge) |
| A clear, spoken-to-camera explanation or product tutorial | [Talking-head clarity](references/editing-styles.md#talking-head-clarity) |
| An intentionally stylized digital/retro explainer | [Digital retro](references/motion-and-automation.md#digital-retro-explainer) |
| A title, callout, animated demonstration or transition within an edit | [Motion graphics](references/motion-and-automation.md#motion-graphics) |

For a vertical spoken explainer, consult the updated [Motus 0.5.1 reference](../motus-clarity/references/motus-0.5.1.md) for seven distinct style grammars and scene-level review. Its word-anchored animation ideas can inform graphics in a montage, but do not use its talking-head conform or silence trimming for gameplay.

For a horizontal spoken explainer, the [Longplay study](references/longplay-study.md) adds audio-based cut verification and presenter-preserving motion design; its Apple Silicon engine is not tested here and is not a generic gaming editor.

For content ideation, preproduction, recording/OBS, title/thumbnail and analytics, read [creator-workflow.md](references/creator-workflow.md). For structured production and revision, read [motion-and-automation.md](references/motion-and-automation.md#modular-editing-workflow).

## Actual edit workflow

1. **Inventory** and preserve originals. Probe streams, frames, durations, orientation, resolution, color metadata, audio channels and decode errors. Index takes and synchronize camera/game/mic/voice-chat using reliable time or waveform evidence. Use proxies for heavy material if needed; relink original source for export. Never assume a file name or source exists.
2. **Understand** the story before cutting. Transcribe spoken content if available, note actual visual changes and reaction/action peaks, and create a timestamped beat sheet; captions alone cannot prove on-screen actions. Work from the whole source or explicitly label sampled coverage. Keep context, reasons, action, payoff and reaction; mark uncertain segments.
3. **Rough cut** multiple passes: broad selects, remove repetition and dead material, refine timing. Protect meaningful pauses, laughter, silence, buildup, continuity and intended chronology; the Motus silence threshold is suitable only for its clarity mode. Score music-free gaming selects by context, energy, humor, novelty and visual payoff, not loudness alone.
4. **Picture lock** before expensive graphics. Place placeholders with meaningful reasons, then animate/reframe/grade. Match aspect ratio and frame rate to brief, maintain action and face safe zones. Reframe instead of letterboxing when it preserves content. Never fabricate a gameplay outcome or quote. Use subtle transitions, relevant supporting images, accurate captions and only approved optional effects.
5. **Audio**: keep dialogue/game/reaction stems separated if available; remove clicks, level and selectively clean existing sound, preserve original context. Use only existing authorized material for protected music; no fetching, recreating or playing protected music from external sources. Original music/nonmusical audio generation uses the Sound plugin when requested and available; otherwise leave requested added sound out and identify the limitation. Respect useful silence. Never add arbitrary memes or sounds against a brief.
6. **Review and export**: preview at delivery size, inspect cuts, beginning/middle/end and each effect, caption alignment and transcription accuracy. Check native playback, decoded frames, A/V sync, duration, output format, audio peaks and absence of unintended black/silent sections. Provide draft, notes, source map and retain an editable timeline when supported. No publishing, spending, installs or external sharing without applicable authorization.
7. **Learn** from actual feedback: record the timestamp, what was disliked/approved, which style, proposed adjustment, and prior revision. Only update a persistent style default when Michael explicitly confirms it should apply in future; retain other modes.

## Tools and boundaries

The existing free-Resolve desktop path writes FCPXML and uses FFmpeg/Remotion; do not assume external scripting works in the free edition. Use the kit's verified configuration and tool checks. Premiere/After Effects tutorials inform decisions, not a requirement to install Adobe, use paid assets, or switch editor. For advanced motion, prefer a compatible existing integration or independent transparent overlay with correct alpha. For heavier work on a disconnected machine, use only a permitted renderer with accessible source assets and disclose what cannot be tested.

Keep no transcripts, source footage or user-specific files in Git. Store job artifacts outside the kit. Test the first real edit with the member's supplied footage; never assert style fidelity or render completion from a transcript alone.
