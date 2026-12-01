# What the "beauty of masking" park reel teaches

Source file: 7cf36591-ScreenRecording_12-01-2026_11-58-47_1.mp4 (13 seconds). An Instagram reel from a photography creator, screen recorded by the member. No speech. Each mask is drawn on the photo as a hatched or circled area with a handwritten label. No slider values are given, only directions.

The photo: a lone figure from behind in a park by a river, an overhanging tree top left, a bright overcast sky.

## Techniques

1. **Foreground ground** (hatched across the bottom): -Exposure, -Shadows. Darkens the base of the frame so the eye does not rest there.
2. **Tree canopy, top left corner** (hatched): -Exposure, -Highlights. Pulls the bright leaves and sky gaps down, framing the scene.
3. **Bright sky on the right** (hatched curve): +Exposure, -Dehaze. The light source side gets brighter and softly hazy, so it glows.
4. **The person** (an oval around them): +Exposure, +Clarity, +Texture. The subject becomes the crispest, brightest thing in the frame.

## The principle

Darken the edges and foreground, make the light source glow, and give detail only to the subject. Every mask either pushes the eye away from a corner or pulls it to the subject.

## When to use it, and when not

See the beach reel notes: the same method, tested on a member photo.

## Applied in editkit as

`dodge_burn` through gradient and corner masks, `dehaze(img, negative, mask=...)` on the brightest sky, and `dodge_burn`, `clarity`, `texture` through `subject()`. See "Learned from video" in editing-craft.md.
