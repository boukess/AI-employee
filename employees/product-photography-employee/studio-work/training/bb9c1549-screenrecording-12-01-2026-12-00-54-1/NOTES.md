# What the "beauty of masking" beach reel teaches

Source file: bb9c1549-ScreenRecording_12-01-2026_12-00-54_1.mp4 (15 seconds). Same creator and format as the park reel: masks drawn on the photo with handwritten labels, no slider values, no speech.

The photo: a hazy sunset over the sea, a figure sitting on a bench at the waterline on the right, dark sand in front.

## Techniques

1. **Basic adjustments** first, globally.
2. **Foreground sand** (hatched along the bottom): -Exposure, -Highlights.
3. **Sky above the horizon** (hatched, with a straight edge along the horizon): +Exposure, -Dehaze. The sun and clouds turn soft and luminous; the result is a pale, dreamy, glowing sky.
4. **Mid beach and waterline on the left** (brushed): +Clarity, +Texture. Detail is put back where the eye travels toward the subject.

## When to use it, and when not

- Works when there is a visible light source (sun, a bright cloud break, a lit window) to glow, and a dark foreground to sink.
- Tested on a member photo of a field under a plain, pale evening sky. Adding haze to the whole sky flattened its warm gradient and looked washed out. Limiting it to the brightest part of the sky (`intersect(sky(img), lights(img, 6))`, heavily feathered) kept the gradient and gave a soft glow at the horizon. With no sun in frame the effect stays subtle; that is correct, not a failure.
- A horizon mask needs a straight, firm edge, as in the reel, or the haze bleeds into the water and land.
- Negative dehaze lowers contrast and lifts blacks inside its mask. Never apply it to the subject.

## Applied in editkit as

`dehaze(img, -0.4, mask=glow_zone)` plus `dodge_burn(img, glow_zone, 0.2)` for the sky, `dodge_burn(img, foreground, -0.8)` for the sand, `clarity` and `texture` through a brushed or subject mask. See "Learned from video" in editing-craft.md.
