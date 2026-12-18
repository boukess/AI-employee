# Editing craft: tone, masks, colour, detail and resolution

This file says **when** to use each tool and **why**. `scripts/editkit.py` says **how**; every function named here lives in it. Read this before finishing any real photograph, whether it is a product shot, a portrait, an event or a sports frame.

The goal of an edit is the photo the person *saw*, made a little better than reality, with nothing that makes a viewer notice the edit. When a choice is close, pick the more restrained one.

## 1. Order of operations

Work in this order. Each step changes what the next one sees, so going out of order makes you fight yourself.

1. **Load at full quality.** RAW when there is one (`load` develops it at 16 bits). Never edit a phone screenshot or a social re-download when an original exists.
2. **Read the photo** (section 2). Decide the look before touching anything.
3. **Crop and straighten.** Composition changes the histogram, so it comes before tone.
4. **Denoise** if the noise is visible (`denoise`). Noise gets amplified by every later step.
5. **White balance** (`white_balance`, `neutralize`).
6. **Global tone:** exposure, then black and white points, then shadows and highlights, then the curve.
7. **Presence:** clarity, texture and dehaze, used lightly.
8. **Global colour:** vibrance, HSL, then colour grading.
9. **Local work with masks:** subject, sky, dodge and burn, skin.
10. **Retouch:** blemishes, frequency separation only where it is needed.
11. **Final curve check** on the whole picture, now that local work is done.
12. **Resize for the destination, then output sharpen, then export** (section 9). Sharpen last, at final size, never on the master.

## 2. Read the photo first

Run `analyze(img)` and look at the image yourself. The numbers catch what eyes miss on a small preview; eyes catch what numbers miss about mood. Answer these before editing:

- **What is the subject, and where should the eye land?** Everything else is supporting cast. Most good edits are just "make the subject the brightest, sharpest, most saturated thing, gently."
- **What is the light?** Golden hour, overcast, midday sun, stadium lights, mixed indoor. The light decides the colour palette you are allowed. Do not grade golden hour cold or a gym night game warm and dreamy.
- **What is broken?** Clipping, cast, underexposure, noise, missed focus, tilt. Fix faults before adding style.
- **What is the destination?** Instagram feed, print, website, client gallery. It sets size, sharpening and how much contrast survives.

What `analyze` reports and how to read it:

| Reading | Meaning | Usual response |
|---|---|---|
| `clipped_white_pct` over 1 | Pure white areas, no detail | Pull highlights, or a `lights(img, 3)` mask with negative exposure. Sky or skin clipping cannot come back; say so |
| `clipped_black_pct` over 2 | Crushed shadows | Lift the black end of the curve. Fine to leave if it is deliberate deep black |
| `median` under 0.28 | Underexposed | Exposure up first, then recover highlights |
| `contrast_spread` under 0.45 | Flat, hazy | Set black and white points, then a gentle S-curve, maybe dehaze |
| `contrast_spread` over 0.85 | Harsh, midday | Shadows up, highlights down, local work instead of a global S |
| `cast_blue_yellow_b` beyond 6 | Warm or cool cast | Correct temperature unless the warmth is the point |
| `cast_green_magenta_a` beyond 4 | Green or magenta cast | Correct tint. Fluorescent and LED light often goes green |
| `noise_estimate` | Rough: fine grass and fabric read as noise too | Look at a 100 percent crop before denoising |
| `sharpness_laplacian_var` under 60 | Soft | Sharpening will not fix missed focus. Keep it modest and tell the person |

## 3. Tone

### The histogram and the points

- The **black point** is the darkest value that still matters; the **white point** the brightest. Setting them (`levels`, `auto_levels`) is the single biggest quality jump on a flat photo.
- Leave a sliver of true black and true white in most photos; it reads as "crisp". Exceptions: fog, high key, matte film looks, and anything soft and airy on purpose.
- Use **exposure** for overall brightness, not the curve. `exposure` works in linear light, so it brightens the way real light does and rolls highlights off softly. A curve pushed for brightness flattens the top end.

### Shadows and highlights

`shadows_highlights` is edge aware, so it moves whole regions without the grey halos of a plain blur. Use it for high contrast scenes: midday sun, backlit subjects, windows. Over about 0.5 either way the photo starts to look like HDR, so mask it instead.

### Curves, the main instrument

A curve maps input brightness (across) to output brightness (up). The straight diagonal changes nothing. Points above the line brighten that tone; below darken it. **Steeper means more contrast in that band, flatter means less.** That one rule explains every curve:

- **S-curve** (`s_curve(strength)`): darker shadows, brighter highlights, steeper midtones. Adds punch. Strength 0.02 to 0.05 is the usual range. Above 0.08 it gets crunchy.
- **Inverse S:** flattens, for a soft or vintage feel, or to tame harsh light.
- **Fade or matte** (`s_curve(..., fade=0.04 to 0.08)`): lifts the black point so the darkest tone is dark grey. Film and lifestyle look. Do not combine with heavy dehaze; they cancel.
- **Shifted pivot** (`pivot`): with a dark, moody photo move the pivot below 0.5 so the contrast lands where the tones live.
- **Mode matters.** `curve(mode="rgb")` applies the curve to each channel, as Lightroom and Photoshop do. An S-curve in RGB mode also **raises saturation**, which is lovely on landscapes and makes skin orange. `curve(mode="luma")` changes brightness only, like Photoshop's Luminosity blend. **Default to luma on portraits and anything with skin.**
- **Where to put points.** Quarter tones (0.25) hold shadow detail, midtones (0.5) hold skin and most subjects, three quarter tones (0.75) hold bright fabric and sky. Pin a point you do not want to move before bending another.

Curves cannot invent detail. A clipped area stays clipped; a curve only moves where the clipping shows.

### Channel curves for colour

`curve(img, r=..., g=..., b=...)` edits one channel. A point up adds that colour; down adds its opposite (red and cyan, green and magenta, blue and yellow).

| Move | Effect | Use |
|---|---|---|
| Blue up in shadows, down in highlights | Cool shadows, warm highlights | Teal and orange. Golden hour, cinematic. Keep it subtle |
| Red down a little in shadows | Cyan shadows | Moody street, night |
| Green down in midtones | Removes the green cast from fluorescent or LED light, adds magenta | Gyms, offices, indoor events |
| All three channels' black end raised to different heights | Tinted matte blacks | Film emulation |

Channel curves are powerful but hard to judge. For split toning prefer `color_grade`, which keeps brightness fixed and only moves colour.

## 4. Masking

A mask decides **where** an adjustment applies. Masks are how a good edit stops looking like a filter.

### Choosing a mask

| Want to change | Mask | Notes |
|---|---|---|
| A brightness range (bright sky, deep shadow) | `lights(img, n)`, `darks(img, n)`, `midtones(img, n)`, `zone(img, center, width)` | Luminosity masks. Self feathering, never halo |
| A colour (the blue tarp, green grass, orange skin) | `color_range(img, hue_deg, hue_width)` | Hue in degrees: red 0, orange 30, yellow 60, green 120, blue 210 to 230 |
| The person or product | `subject(img, rect)` | GrabCut from a box around it. Check the edges |
| Skin | `skin(img, within=subject_mask)` | **Always** pass `within`; colour alone catches grass, brick, wood and hair |
| Sky | `sky(img)` | Bright, smooth, blue or white, touching the top edge |
| A side or a direction of the frame | `linear_gradient(shape, start, end)` | Graduated filter. Darken a bright sky edge, or the foreground |
| A spot or a soft vignette | `radial(shape, center, radius, feather)` | Spotlight on a face. `invert` it for an edge burn |

### Luminosity masks in depth

These come from Tony Kuyper's method. `lights(img, 1)` selects every pixel in proportion to its brightness. Raising n narrows it: `lights(img, 2)` mostly the bright half, `lights(img, 4)` only the brightest tones. `darks` mirrors it. `midtones(img, n)` takes what both leave behind, and a higher n narrows it to the true middle.

Why they are the best masks for tone: they are made from the photo itself, so they follow every leaf and hair with no edge to see. Use them for:

- **Recovering a bright sky** without darkening the land: `dodge_burn(img, lights(img, 3), -0.4)`.
- **Opening shadows** without greying the blacks: `dodge_burn(img, intersect(darks(img, 2), invert(darks(img, 6))), 0.3)`, which lifts dark tones but not the very darkest.
- **Midtone contrast only:** blend an S-curve through `midtones(img, 2)`.
- **Zone work:** `zone(img, 0.35, 0.1)` picks one band, like a luminance range mask in Lightroom.

### Refining a mask

- `feather(m, px)` softens. Adjustments need soft edges; selections for cut outs need firmer ones.
- `grow(m, px)` expands, negative contracts. Contract a subject mask by a few pixels before brightening it, or a light rim appears.
- `guided_filter(img, m)` snaps a rough mask to the real edges in the photo. Use it after drawing anything by hand or by box.
- Combine with `add`, `subtract`, `intersect`, `invert`. Real masks are usually two or three combined: "skin, inside the subject, not in the brightest highlights".

### Always check the mask

Run `show_mask(img, m, path)` and look at the red overlay before applying anything. Typical failures:

- **Skin mask on the background.** Dry grass, brick, wood, tan walls and red clothing share skin's colour. Fix with `within=subject(...)`.
- **Halo** of brightness or darkness at an edge. The mask edge is too soft or offset. Contract it, then guided filter it.
- **Holes** in a subject mask through hair or fingers. Expand slightly, or accept it and keep the adjustment gentle.
- **Sky mask stops at trees.** Fine. A luminosity mask (`lights`) catches sky between leaves better than any object mask.
- **Subject mask leaks onto the ground** where feet or legs meet rock, sand or a floor of similar colour. GrabCut cannot tell them apart. Fix: fade the full body mask out above the leak with `linear_gradient`, then `add` a second `subject()` run on a tight box around just the legs, contracted a few pixels. Seen on a backlit coastal portrait, where the first mask lit a metre of rock.
- **A box that is too tight cuts the subject off.** GrabCut never selects outside its box. Leave a margin and remove the leaks instead.

## 5. Local adjustments

- **Subject separation, the most valuable local move.** Lift the subject by 0.1 to 0.25 ev and pull the background by the same amount. Small numbers on both beat a large number on one. A backlit subject (sun behind them) needs more: 0.3 to 0.4 ev on the subject plus shadows +0.25.
- **Lifting shadows makes dark colours loud.** Brightening navy denim, a dark red jersey or deep skin by multiplying RGB also multiplies the colour, and navy turns electric blue. `dodge_burn` keeps colour by default and `shadows_highlights` only lets colour grow with the square root of the lift. If a lifted area still looks too colourful, pull its saturation back with `hsl` or `saturation(mask=...)`. Check dark clothing after every shadow move.
- **Dodge and burn** (`dodge_burn`): brighten where light should fall, darken where it should fall away. On faces, dodge the forehead centre, the nose bridge, the cheekbone tops and the chin; burn the temples, under the cheekbones and the jaw edge. Keep each pass under 0.3 ev and use big soft masks. Layered small moves look natural; one big move looks painted.
- **Eyes:** a little dodge on the iris and the catchlight, a little texture, never whiten the sclera to pure white.
- **Sky:** darken with a luminosity mask, add a touch of saturation to blue only, avoid strong dehaze in the sky, which goes grey and noisy.
- **Vignette** (`vignette`): pull the edges about 0.1 to 0.2 ev to hold the eye in. On a white product background, never.

## 6. Retouching

- **Fix, do not reshape.** Remove temporary things: spots, stray hairs, lint, a sign in the background if asked. Never change a face's shape, a body's shape or skin colour unless the person explicitly asks, and say what was done.
- **Frequency separation** splits the photo into a low layer (colour and tone) and a high layer (texture, pores). `smooth_skin(img, mask, strength)` evens blotchy tone on the low layer only, so texture survives. Use it for uneven redness or blotches, not as a default on every portrait. Strength above about 0.6 starts to look plastic. **Never blur the high layer.**
- **Dodge and burn beats smoothing** for most skin: lighten the small dark patches and darken the small bright ones and the skin evens out with all its texture.
- Keep pores, freckles, beard texture, fabric weave and product grain. A viewer trusts what has texture.

## 7. Colour

- **White balance first.** Find something that should be neutral (a white shirt, grey concrete, a white product background) and `neutralize` at it, then decide how much warmth to put back for mood.
- **Vibrance before saturation.** `vibrance` raises the dull colours most and protects skin; `saturation` raises everything equally and turns skin orange first.
- **Skin tones** of every complexion sit around hue 15 to 35 degrees (orange). If skin looks red, nudge orange and red hue slightly towards yellow and drop red saturation a little. If it looks yellow or green, the opposite, plus check tint. Never push skin saturation up to "pop" a photo.
- **HSL** (`hsl`): the precise tool for one loud colour. Typical moves: tame a neon tarp or jersey (drop its saturation), deepen a sky (blue luminance down, saturation slightly up), make grass less acid (green hue towards yellow, saturation down), stop orange skin (orange saturation down).
- **Colour grading** (`color_grade`): sets the mood after correction. Keep each strength under about 0.2. Common palettes: teal shadows and warm highlights (200 and 35) for cinematic and golden hour; warm everything for nostalgia; cool shadows and neutral highlights for night and urban. Grade to the light that was there.

## 8. Detail: clarity, texture, dehaze, noise, sharpening

- **Clarity** (`clarity`, large radius) adds punch to midtone shapes. Good on architecture, landscapes, gritty sports, men's portraits in hard light. Bad on women's and children's skin, soft light and anything dreamy. Under 0.3; mask it off skin.
- **Texture** (`texture`, small radius) brings out fine detail: fabric, hair, product surfaces. Negative texture softens skin more gently than any blur.
- **Dehaze** (`dehaze`) is for real haze and flat distant landscapes. It darkens and saturates hard; 0.1 to 0.3, and never on a whole portrait. **Negative dehaze** adds haze and glow: use it masked to a light source (sun, bright sky, a window) at -0.3 to -0.5, never globally and never on skin.
- **Noise.** Denoise before any sharpening. Chroma noise (colour speckles) always goes; luminance noise can stay a little, because grain looks like film and smeared detail looks like plastic.
- **Sharpening has three stages.** Capture sharpening (light, fixes the softness every sensor has), creative sharpening (masked to the eyes or the product label), and output sharpening at final size (`save` does it for the medium). Keep `threshold` above zero so sky and skin are skipped.

## 9. Resolution, cropping and export

- **Never upscale to look sharper.** Lanczos (`resize`) is clean up to about 1.5 times; beyond that it only gets bigger and softer. No AI upscaler is installed; say so rather than faking detail.
- **Downsize in one step with Lanczos**, then sharpen. `resize` pre blurs a large reduction a little to avoid moire on fabric patterns, mesh jerseys and screens.
- **Crop with a reason:** remove distractions, put the subject on a third, give a moving subject space to move into. Keep eyes in the top third of a portrait. Crop to the target ratio with `crop_to_ratio(img, w, h, center=subject_point)` so the subject is not cut.
- **Targets** (`TARGETS`): Instagram portrait 1080x1350 (4:5, the best feed size), square 1080x1080, story or reel 1080x1920, web 2048 on the long edge, print at 300 ppi for the physical size. For screens, ppi metadata means nothing; pixels do.
- **Export:** sRGB for anything on a screen; JPEG quality 90 to 95 with full colour (`save` writes 4:4:4 chroma), which keeps red and blue edges clean. TIFF or PNG for anything going to further editing or print labs that ask for it. Keep the ICC profile and EXIF.
- **Never overwrite the original.** Write new files, name them clearly (`_edit`, `_ig`, `_print`).

## 10. Starting recipes

These are starting points. Read the photo first and back off anything it does not need.

| Shot | Start with |
|---|---|
| Golden hour portrait, sun on the face | Luma S-curve 0.03, highlights -0.3, subject lift 0.15 ev, background -0.1 ev, vibrance 0.15, grade 200 at 0.08 and 38 at 0.12, vignette -0.12 |
| Golden hour portrait, backlit | As above, plus shadows +0.25 and subject lift 0.3 ev. Tested on a coastal portrait: recovered the sky and lifted the face without greying it |
| Overcast portrait | Exposure +0.2, black point set, luma S 0.04, warm temp +0.1, texture 0.1 off skin |
| Midday harsh sun | Shadows +0.4, highlights -0.4, darks lift with a luminosity mask, no clarity on skin |
| Indoor gym or night game | Neutralize on a white line or jersey, green tint correction, denoise 0.5, clarity 0.15 masked to players, crop tight |
| Event at night | Neutralize, denoise, lift faces with dodge, keep the ambient light colour |
| Street | Clarity 0.2, RGB S 0.05, lower saturation 0.1 to 0.2, cool shadows |
| Moody scene with a light source (park, beach, forest road, night street) | The four reel "guide the eye" template in Learned from video: sink the foreground and corners, +exposure and -dehaze on the light, clarity and texture where the eye ends, grade last |
| Product on white | Neutralize on the background, white point so the background reaches pure white without clipping the product, texture 0.15 on the product, no vignette, no grade |

## 11. Review and delivery

- Make a `sheet(before, after, path)` and look at it at small size **and** zoomed in. An edit that only looks good zoomed in is overdone.
- Check skin at 100 percent for halos, plastic smoothing and orange cast; check edges of every mask.
- Step away from the edit and come back to it: compare against the original once more and back the strongest move off by a quarter. Fresh eyes almost always want less.
- Tell the person plainly what was changed and anything that could not be fixed (missed focus, clipped sky).

## 12. Learned from video

Techniques distilled from tutorials the member supplied, studied with `scripts/study_video.py`. Each entry names the video, the technique, the settings and where it lands in `editkit`. Full notes per video live in `studio-work/training/<video>/NOTES.md`.

### Cool the blacks with the red channel (tone curve reel, 2026-12-01)

A portrait photographer's five move grade using only the Tone Curve: pin the RGB midtone at (0.5, 0.5) so skin holds, pull an RGB shadow point down a touch, then on the Red channel pin the midtone again and pull red out of the shadows. Warm blacks read as "edited", cool blacks read as "graded", which is much of why editorial portraits feel cinematic.

```python
e = curve(img, [(0, 0), (0.25, 0.225), (0.5, 0.5), (1, 1)], r=[(0, 0), (0.25, 0.215), (0.5, 0.5), (1, 1)])
```

The reel's curve sat nearer (0.28, 0.22). On an already dark alley portrait that was too heavy and turned the shadows teal green; the gentler points above cooled the blacks and left the white jacket clean. Scale the move to the photo: the darker it is, the smaller the pull. Use on moody interiors and street portraits; skip on high key and product work.

### Sculpt a shaft of sunlight with masks (flat to cinematic reel, 2026-12-01)

A Lightroom creator turned a flat, overcast, top-down shot of a runner on asphalt into one lit by a diagonal shaft of sun. Mask 1 (two linear gradients, the sides of the band): exposure -0.6, contrast +15, temperature +25. Mask 2 (the model): exposure -0.3, contrast +20, highlights -20, temperature +6. Mask 3 (background): exposure +0.3, contrast +10, highlights -5, shadows -20, whites -19, blacks -5, temperature -8. Then a brushed rim light on the edges facing the light. Its global settings were not shown.

```python
ground = intersect(invert(sky(img)), linear_gradient(img.shape, (0.5, horizon + 0.05), (0.5, horizon)))
band = light_band(img.shape, center, angle_deg, width=0.16, softness=0.08)
person = subject(img, box)
shade = intersect(intersect(invert(band), invert(person)), ground)
sun = intersect(intersect(band, invert(person)), ground)
e = dodge_burn(img, shade, -1.2)
e = blend(e, white_balance(e, -0.12), shade)
e = dodge_burn(e, sun, 0.3)
e = blend(e, white_balance(e, 0.25), sun)
e = dodge_burn(e, intersect(person, invert(band)), -0.5)
```

When it works: overhead or steep high angle shots where flat ground fills the frame, in overcast light, so a sun direction is believable. When it does not: tested on an eye level field shot with a backlit sky, the shaft did not read as light and only darkened the ground. Never let the shaft cross the sky. Without the reel's global settings, the shade needs about -1.0 to -1.2 stops to show; -0.6 alone lowers on-screen brightness by only about a sixth. A ground mask made with a long soft gradient halves the effect in the middle distance; give it a firm edge at the horizon.

### Guide the eye: sink the edges, make the light glow, sharpen the subject (two masking reels, 2026-12-01)

Two reels from one creator, drawn as labelled masks with no slider values. A park scene: foreground -Exposure -Shadows, tree canopy corner -Exposure -Highlights, bright sky +Exposure -Dehaze, an oval on the person +Exposure +Clarity +Texture. A beach sunset: basic adjustments, foreground sand -Exposure -Highlights, sky above a firm horizon line +Exposure -Dehaze, brushed waterline +Clarity +Texture. Every mask either pushes the eye out of a corner or pulls it to the subject.

```python
glow = feather(intersect(sky(img), lights(img, 6)), 25)        # only the brightest sky, near the light
fore = subtract(linear_gradient(img.shape, (0.5, 1.0), (0.5, 0.55)), person)
e = dodge_burn(img, fore, -0.8)                               # sink the foreground
e = dodge_burn(e, glow, 0.2)                                  # brighten the light source
e = dehaze(e, -0.4, mask=glow)                                # and let it glow
e = dodge_burn(e, feather(person, 3), 0.2)
e = clarity(e, 0.25, mask=person)
e = texture(e, 0.25, mask=person)
```

Two more reels from the same creator (a tree tunnel road and a wet street at night) repeat the method exactly, so it is now the most confirmed pattern in this file. Four reels, one template:

| Step | Area | Moves |
|---|---|---|
| 1 | Foreground (bottom gradient) | -Exposure, -Shadows (or -Highlights if it is bright sand or flash lit grass) |
| 2 | A bright corner or the top of the frame | -Exposure, -Highlights |
| 3 | The light source (sun, sky break, gap in the trees, lamps) | +Exposure, -Dehaze |
| 4 | Where the eye should end (the subject, or the vanishing point) | +Exposure, +Clarity, +Texture |
| 4b | Stray distractions away from the subject | Remove |
| 5 | Last, whole frame | Colour grade: subject keeps its warmth, surroundings cooled |

The colour grade closes every one of them. Tree tunnel: greens to olive and gold (`hsl({"green": {"h": -25, "s": -0.3}})`), warm highlights (40 at 0.18), a little teal in the shadows (195 at 0.1). Night street: amber lamp light over teal shadows. Two lessons from testing the grade on member photos: a night photo is mostly shadow, so a shadow grade of 0.18 tints the whole frame and turned a white shirt green; use about 0.08 and blend it through `invert(subject)`. And grade to the real light: amber suits sodium street lamps, not magenta stage lights or flash.

A fifth reel (autumn leaves on paving) adds two things to the template. **Remove distractions** between steps 3 and 4: stray objects away from the subject are erased so it stands alone (`remove(img, mask)`). And the grade **keeps the subject warm and cools everything around it**: amber leaves on cold blue grey stone.

**Removing things** (`remove`): for small, separate distractions on an even background (a stray leaf, litter, a cable, a sensor spot), never on a person. Brush the mask over the whole object, generously, stems and shadows included; anything left outside the mask stays, and an automatic colour mask catches only parts of an object and leaves half erased blotches. `remove` fills from the surroundings and then borrows real texture from the best matching nearby patch, because a smooth fill with random grain reads as a blurred patch. Check at 100 percent; it cannot rebuild a straight edge, a pattern or a face running through the hole.

**How hard to push.** When the member asks for this look, go extreme; the gentle numbers above are a floor, not the target. A first, restrained edit of a member portrait (subject lift 0.15 ev, foreground -0.4) was judged too safe. What the member wanted, on a daylight portrait on rock under a tree:

```python
e = dodge_burn(img, scene, -0.5)          # everything except subject, a halo round them, and the light
e = dodge_burn(e, foreground, -1.3)       # plus shadows -0.5 inside the same mask
e = dodge_burn(e, dark_side, -0.9)        # plus highlights -0.6 inside the same mask
e = dodge_burn(e, bright_rock, -0.6)      # whatever bright area competes with the subject
e = dodge_burn(e, light, 0.3); e = dehaze(e, -0.5, mask=light)
e = dodge_burn(e, subject, 0.35); e = clarity(e, 0.35, mask=subject); e = texture(e, 0.3, mask=subject)
e = curve(e, [(0, 0), (0.22, 0.15), (0.5, 0.5), (0.85, 0.9), (1, 1)], r=[(0, 0), (0.25, 0.21), (0.5, 0.5), (1, 1)])
# greens to olive, grade the scene (200 at 0.14, 36 at 0.22) through invert(subject), vignette -0.35
```

A median luma near 0.28 afterwards is the intended mood, not underexposure. Keep the subject ungraded so skin and clothing stay true.

**Negative dehaze** (`dehaze` with a negative amount) is new from these reels: it drifts an area towards the colour of the brightest light, lowers its contrast and adds a soft glow. Keep it inside a light source mask. On a member photo with a plain pale sky, hazing the whole sky flattened its warm gradient; limiting it to the brightest part kept the gradient and glowed only at the horizon. With no sun in frame the effect should stay subtle. Never put negative dehaze on the subject or on skin.

### Studying short reels

Most tutorials the member saves are short, music only reels whose teaching is on screen text and the caption. Run `study_video.py` with `--every 2`, then read full resolution frames of the text, not the contact sheets, which are too small for slider numbers. Record exactly what is shown, and say what is not shown (global settings "in the comments", a rim light's values) instead of guessing it.
