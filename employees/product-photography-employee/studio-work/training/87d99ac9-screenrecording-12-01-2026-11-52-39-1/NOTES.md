# What the "tone curve tutorial" reel teaches

Source file: 87d99ac9-ScreenRecording_12-01-2026_11-52-39_1.mp4 (21 seconds). An Instagram reel by a portrait photographer, screen recorded by the member. No narration; the soundtrack is music. The method is in the caption and in the curve shown on screen.

## Techniques

Grading a portrait with nothing but the Tone Curve in Lightroom Mobile, in five moves:

1. Open the Tone Curve.
2. On the RGB curve, pin an anchor in the midtones so skin tones hold their place.
3. Pull the shadows down a touch for contrast and depth.
4. Switch to the Red channel.
5. Pin the midtones again, then drag red out of the shadows to cool the blacks.

The caption's reasoning: "Warm blacks read as a photo someone edited. Cool blacks read as a photo someone graded", and that shift is a big part of why editorial and high end portraits feel cinematic.

## Settings worth copying

Read off the curve on screen, roughly: RGB anchor at (0.50, 0.50), shadow point near (0.28, 0.22). Red anchor at (0.50, 0.50), red shadow point near (0.26, 0.23). The example photos are warm, dim interiors with dark wood and soft window light.

## When to use it, and when not

- Suits moody, dim, warm interiors and street portraits, where the shadows are a large part of the frame.
- Tested on a member photo in an alley at dusk: the strength read off the reel was too heavy on an already dark photo. It darkened everything and turned the shadows green and teal. At (0.25, 0.225) for RGB and (0.25, 0.215) for red it cooled the blacks subtly and kept the white jacket clean. "A touch" has to be scaled to the photo: the darker it already is, the smaller the move.
- Skip it on bright, airy or high key work, and on product photos where colour accuracy matters.

## Applied in editkit as

`curve(img, points=[(0,0),(0.25,0.225),(0.5,0.5),(1,1)], r=[(0,0),(0.25,0.215),(0.5,0.5),(1,1)])`. See "Learned from video" in editing-craft.md.
