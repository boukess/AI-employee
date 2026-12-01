# What the autumn leaves reel teaches

Source file: 1902218b-ScreenRecording_12-01-2026_12-01-26_1.mp4 (13 seconds). Same "beauty of masking" creator: labelled masks drawn on the photo, no slider values, no speech.

The photo: yellow maple leaves on grey paving stones, shot from above, flat daylight.

## Techniques

1. **Bottom strip of paving** (hatched): -Exposure, -Shadows.
2. **Top left corner** (hatched): -Exposure, -Highlights.
3. **Left side, where the light comes from** (hatched curve): +Exposure, -Dehaze.
4. **Stray leaves on the left** (brushed): **-REMOVE**, Lightroom's Remove tool. Distractions away from the main cluster are erased so the subject stands alone.
5. **+Color Grading** last. The result: cold, dark, desaturated blue grey stone and warm amber leaves. The subject keeps its warmth; everything around it is cooled.

## When to use it, and when not

- Removal is for small, separate distractions on an even background: a stray leaf, litter, a cable, a spot. Never for anything on a person.
- Tested on a member photo (fallen leaves on an asphalt path): a colour based automatic mask caught only parts of each leaf and some gravel, and the fill left half erased leaves. Masks for removal must cover the whole object, generously, including thin parts; stems left outside the mask stayed behind. A smooth fill plus random grain looked like a blurred patch on gravel; borrowing real texture from the best matching nearby patch looked like road.

## Applied in editkit as

`remove(img, mask)`: fills from the surroundings and heals texture from a nearby patch. The rest is the "guide the eye" template in editing-craft.md, with a grade that keeps the subject warm and cools the rest.
