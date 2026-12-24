# Motion graphics and modular editing

## Motion graphics

Source: [Thomas Woodcock :  After Effects Beginner to Pro guide](https://www.youtube.com/watch?v=FgIovTjK59o), 0-59:43. This covers four exercises explained in the spoken tutorial, not an inspected visual reproduction. The original examples' colors and dimensions are examples, not mandatory FRBOUKE templates.

- **Project and composition** (0-10): use separately named layers/projects/compositions; set canvas/output ratio and FPS deliberately, trim layer availability, use working-area loops for iterative QA. Example 1920×1080/23.976fps; use source/brief settings, not the example blindly. Anchor points define pivots: center for rotation, edge if hinge is intended. Keep layers ordered and align on a grid.
- **Pong-like motion exercise** (10-24): rectangles/ellipse, position keys across time, duplicated paddle keyframes offset spatially and by time; change travel distance/time for believable speed, set collision timing and direction consistently with the contact. Translate to existing Remotion interpolation/keyframes, SVG transforms or Resolve hand-keyframes for a bespoke graphic, not an original clip recreation.
- **Text with moving texture** (24-32): track matte/alpha clip the authorized texture to live editable text. Adjust brightness only if needed for legibility, group the matte and fill in a nested comp so they scale together. Example subtle scale 100→110% over five seconds. Use original graphics or user-authorized footage, never their sample texture.
- **Stylized rotation and lighting** (32-47): gradient solid, centered shape pivot, rotation ending at zero over five seconds, ease and adjust speed curve (slow-start/fast middle/slow finish). Opposing gradients separate figure from ground; optional specular light sweep, subdued texture blend/blur to prevent background stealing focus. The demo suggests CC Light Sweep width ~100/intensity ~20, brightness −50 for a background. Renderer units differ; preview and tune rather than treating these as a brand default.
- **Staggered typography** (47-54): center a whole text line first, duplicate it and mask each word to preserve alignment. Animate upward with a strong start and gradual settle, stagger the layers, then nest them behind a soft-edged reveal mask. Use minimal feather, enough dwell for readability. Translate via CSS/SVG clipping plus Remotion/FFmpeg composition, or native masks in an available editor. Never alter actual spoken words to fit visual rhythm.
- **Export** (56-59): render only the intended working area, choose a container that preserves transparency if the graphic is an overlay, inspect alpha/framing/edges and confirm project FPS. The tutorial's Media Encoder example 15Mbps 1080p is not a universal delivery target.

For a talking-head or gaming edit, motion is a layer in the existing timeline, not a reason to build the entire film in After Effects. Read the applicable pinned integration and check its real capability before running it.

## Digital retro explainer

Source: [How to Fully Automate Your Video Editing with Claude](https://www.youtube.com/watch?v=damQlMUf3Y8), 14:18-16:12, 40:42-55:14, 1:02:08-1:06:17.

Optional visual style for technology tutorials, software demos or client work; not the default for gaming or all BOUKE content.
- Cohesive blue accent, dark grid/glass-panel UI, alternate white full-screen graphic where the idea demands it; lightly textured/grainy edge treatment, subtle scanline or glow only when readability holds. Example from demonstration: small chromatic separation and controlled glow; no recreation of supplied third-party graphic or LUT. Adapt type and palette to Michael's chosen brief rather than impose blue on client branding.
- Use actual recorded screen/UI for claims about a product. Give each graphic one message, build/edit it independently, lay it in at the relevant speech timing. A separate timed caption layer avoids baked-in mismatches. Center or reframe caption position where it avoids speaker, demonstrations and platform overlays. Correct transcription and avoid overcrowding.
- Transparent-motion asset per event makes revisions cheaper. Verify alpha compatibility in the existing FFmpeg/Remotion or FCPXML workflow; keep editable source graphics and a fallback static callout. Do not install Hyperframes or purchase a preset merely because a video mentions it.
- Listening pass: align any approved accent cues to specific on-screen actions, keep speech first, vary their gain and remove unnecessary cues. Do not add audio contrary to member instruction.

## Modular editing workflow

Source: the Claude tutorial, 3:39-8:20, 9:21-13:36, 29:13-40:40, 55:19-1:12:24. Adapt the architecture, not the paid course project itself.

1. Preflight input permissions/paths, codecs, storage and tools. The creator's Premiere MCP/bridge failed during the demo and required repair; free Resolve external scripting is not a supported path in this kit. Use the existing FFmpeg/FCPXML/Remotion workflow when it applies.
2. Make a local job manifest, retain file hashes or equivalent identifiers, transcript with word alignment (WhisperX or another verified local tool if available), and decisions in source time. Cut duplicates/retakes and unnecessary pauses before effects; keep best complete semantic take. Audit for repeated starts, over-cut breaths or lingering accidental silence. The demo missed one repetition and a long gap: review rather than assuming automatic cut succeeded.
3. Adjust original voice only as needed (optional noise cleanup, level, limiter and comparison); avoid aggressive processing. The example uses −6 dB limiter and camera-specific autumn LUT with modified saturation/intensity, not BOUKE defaults. Match actual camera/lighting and color spaces.
4. Build separate picture, graphics/caption, audio and QC passes. Place one layer per distinct visual idea and keep placement/source metadata; replace just the affected overlay on review. Review transition and compositing at playback resolution.
5. Compare draft and reference with timecoded feedback. Keep revision history and user-approved style selection; do not retroactively alter other projects or apply personal brand palette to a client without approval.
6. Export once at appropriate delivery geometry/codec/frame rate and verify actual files. No repeated re-encode to chase cosmetic metadata differences. Return original sources untouched, master and optional editable timeline/captions. No publishing by default.

### Suggested job record outside Git

```yaml
job: <unique name>
source_files: [{path: <local>, duration: <probed>, streams: <probed>}]
brief: {style: <one named recipe>, audience: <stated/inferred>, aspect: <chosen>, runtime: <target>}
beats: [{source_start: <time>, source_end: <time>, role: <setup/attempt/payoff/reaction>, reason: <evidence>}]
cuts: [{source_id: <id>, in: <time>, out: <time>, output_start: <time>}]
graphics: [{at: <output time>, type: <callout/caption/etc>, content: <verified>, purpose: <reason>}]
audio: {original_stems: <verified>, added_assets: <only explicitly permitted>, notes: <actual changes>}
review: {version: <revision>, checks: <actual QC results>, feedback: <timestamped member notes>}
```

This is a proposed record shape, not a claim that the local desktop pack already reads this schema.
