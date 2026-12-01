# What the "flat to cinematic in a few steps" reel teaches

Source file: 6b11fbb4-ScreenRecording_12-01-2026_11-52-13_1.mp4 (8 seconds). An Instagram reel by a Lightroom creator, screen recorded by the member. No narration; the soundtrack is music. Everything below was read from the on-screen text.

## Techniques

Sculpting a shaft of sunlight onto a flat, overcast, top-down shot of a runner on asphalt, with three masks:

1. **Mask 1, linear gradients** (two, one on each side of a diagonal band through the subject): exposure -0.6, contrast +15, temperature +25. The frame outside the band falls into shade.
2. **Mask 2, the model** (subject select): exposure -0.3, contrast +20, highlights -20, temperature +6. The runner is pulled down to sit in the light instead of glowing.
3. **Mask 3, background** (everything except the model): exposure +0.3, contrast +10, highlights -5, shadows -20, whites -19, blacks -5, temperature -8.
4. **Rim light**: a brushed mask along the subject's edges that face the light (cap, shoulders, arms). Its settings are not shown.

The reel says the global settings are in its comments, so they are not known. The drama in the "after" comes partly from those.

## Settings worth copying

The mask values above, as starting points in Lightroom.

## When to use it, and when not

- Works on **overhead or steep high angle shots where flat ground fills the frame** (asphalt, sand, a court, a floor) and on overcast light, where any direction of sun is believable.
- Tested on a member photo taken at eye level across a field with a backlit sky: the shaft did not read as light. It mostly fell on the people, who were excluded, and the shade only darkened the ground. Do not use it on eye level landscapes or when the real light direction is obvious.
- The shaft must never cross the sky. Restrict every mask to the ground.
- Mask exposure numbers alone (-0.6) only lower on-screen brightness by about a sixth. To see a shaft without the reel's unknown global settings, the shade needs about -1.0 to -1.2 stops plus a little contrast.

## Applied in editkit as

`light_band(shape, center, angle_deg, width, softness)` makes the shaft mask. Shade is `invert(band)` intersected with a ground mask and `invert(subject)`; then `dodge_burn` and `white_balance` through those masks. See "Learned from video" in editing-craft.md.
