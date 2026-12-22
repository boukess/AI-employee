# MK's Archive Film: cinematic copper and slate

Learned December 22, 2026 from six user-supplied cinematic still references. This is a style treatment of the user's own photographs, not a request to recreate the scenes or characters. The reference images are private inputs and must not be committed or republished. The following settings are reasoned starting points based on their visual appearance, not recovered original Lightroom settings or a claim to know the source camera/film stock.

## Visual signature

- Low-key, dramatic lighting: deep charcoal/brown blacks, substantial tonal separation, muted middle values and restrained, glowing highlights. The shadows are dense but subtly lifted; not a flat matte wash.
- Cool, gray-blue/slate and olive-gray environments paired with copper, rust, amber, and warm ivory highlights. In warm backlit scenes, the environment leans toward dusty sandstone/peach rather than blue. The complementary color relationship is the principle; do not impose teal/orange everywhere.
- Noticeably coarse, organic film grain even on smooth skies, plus aged-print mottling, sparse dust and occasional faint scratches. Edges of the subject are softer than digital HDR, while silhouette and bright edges remain legible. Distinguish this texture from sharpening or randomized colored digital noise.
- Framing is deliberate: substantial negative space and scale, strong silhouetted shapes, existing light as the focal point, darker corners on some shots. Most reference stills were portrait vertically composed. Do not crop an existing photo automatically or create new objects.
- Warm light should be brightest near its existing source, trailing into a subtle bloom; shadows retain dimensionality. Never invent flames, machinery, lights, action or visual content. In portraits, preserve real facial identity, skin tone and eye detail.

## Route
Read editing-craft.md. Inspect the target image and histogram; classify it as low-key portrait / night or industrial shot / warm backlit exterior / bright daylight. Pick variant after seeing the actual lighting. For real photos use editkit.py for exact tone, masks, color and output; if user specifically requests a generative restage, preserve product and subject identity as the parent skill requires. Don't alter source files. Preserve aspect ratio unless requested. Ask only if subject or target is ambiguous. Return before/after comparison plus the edited copy when asked to edit.

## Starting grade (Lightroom conventions)

These values are broad starting ranges, not a mandatory preset. The actual target determines exposure and mask amounts:

| Adjustment | Starting point |
|---|---|
| Exposure | -0.15 to -0.50 EV on bright/flat sources, near 0 on already dark photos; protect important face and subject detail |
| Contrast | +15 to +30, primarily through the curve |
| Highlights | -10 to -30 to retain texture; do not flatten existing practical lights |
| Shadows | -10 to -25 only if the source has room; locally lift the face when needed |
| Whites | 0 to +10; roll off high whites smoothly, allow small natural bright cores |
| Blacks | -10 to -25, with the black endpoint lifted a little in curves |
| Saturation | -10 to -20, protect skin/product color; use HSL for selective adjustments |
| Texture / clarity | global -5 to -10 or neutral; subject mask +5 to +15 where needed |
| Dehaze | global neutral; negative only on existing light or thin atmosphere |
| Vignette | subtle (-8 to -20), feathered, centered around the subject rather than blindly on the image |
| Grain | amount 35–55, size 25–40, roughness 45–65; tune at final output resolution |
| Aging texture | optional faint irregular low-frequency patina, sparse dust using an original/licensed texture only; not an opacity-heavy sepia filter |

### Tone curve
Use luminosity/master curve with gentle matte toe, darker lower midtones, slightly bright upper mids and a soft shoulder. Example normalized points (input, output):
(0, .027), (.10, .075), (.25, .185), (.50, .45), (.75, .79), (.92, .94), (1, .985). Check clipping and adjust based on the image. This preserves a dark look without a hard digital zero. Use luma mode for skin and important brand colors.

### Palette map
- Cool variant: slate/blue-gray shadows around hue 205–220 and low saturation, muted green-gray/olive (145–165) only if present in the location, warm copper/orange midtones (25–45) and ivory highlights (35–50).
- Warm exterior: muted sand/peach sky, dark neutral silhouettes, warm amber light; don't force blue into an already coherent sunset. Keep shadow coolness weaker.
- Portrait: keep warm complexion grounded in its original hue; exclude face from harsh saturation/teal adjustments. Reduce background saturation more than the face. Keep highlights neutral or warm. No heavy orange skin or green whites.

## Local mask sequence

1. Inspect source at full view and 100%. Normalize WB/exposure to the scene first. Check histogram and recognize intended dark areas vs lost detail.
2. Build subject mask; verify outline. Build background/sky mask and brightness-based light-source mask; intersect with manually selected existing light area. Inspect with show_mask. Never let color-only masks spill onto skin, uniforms, or similar backgrounds.
3. Burn overly bright corners and distracting foreground, keeping natural falloff. Dodge the subject or existing rim lights delicately; for low-key photos, leave meaningful shadows but open eyes/face slightly if they disappear. Do not manufacture new light.
4. Apply cool slate or olive-gray grade to the surroundings, preserving the subject's warm details. Warm existing practical lights with restrained highlight grading. Local clarity/texture selectively on the key subject when it has become too soft; don't sharpen the sky.
5. On light sources only, feather a small luminosity mask and reduce dehaze moderately for subtle optical bloom. Keep the bright core, no blown hard halo, no negative dehaze over the whole subject or sky.
6. Apply grain LAST at the intended output size. Use monochromatic or softly correlated grain with different levels in shadows/midtones/highlights, not RGB speckling. To emulate print wear, optionally add a distinct very-low-opacity organic, irregular mottled texture with sparse dust. Do not use a copied texture from the reference or overlay scratches across eyes, logos or important text. For clean product photography reduce grain and use no scratches unless asked; for a creative Archive Film print stronger texture is permitted.
7. Review full-frame and 100%; apply restrained final sharpening before grain or skip extra sharpening to avoid turning grain into harsh digital noise. Export the edited copy and a side-by-side preview, keeping original intact.

## editkit starting recipe

The functions below already exist in scripts/editkit.py. Adapt to each target; the numbers are estimated starting points, not measured source settings. `subject_mask`, `environment_mask` and `light_mask` are inspected, feathered masks matching image dimensions. For a warm sky leave the cool pass mild or skip it. For low-key photographs set the initial exposure closer to zero.

```python
import editkit as ek

e = ek.exposure(img, -0.20)
e = ek.curve(e, [(0,.027),(.10,.075),(.25,.185),(.50,.45),(.75,.79),(.92,.94),(1,.985)], mode="luma")
e = ek.saturation(e, -0.08)
background = ek.hsl(e, {"blue":{"s":-0.20}, "green":{"s":-0.22}, "yellow":{"s":-0.12}})
background = ek.color_grade(background, shadows=(208,0.12), midtones=(207,0.04), highlights=(38,0.08), blending=.55)
e = ek.blend(e, background, environment_mask, opacity=.8)
warm = ek.color_grade(e, midtones=(32,.10), highlights=(43,.08), blending=.6)
e = ek.blend(e, warm, subject_mask, opacity=.65)
e = ek.dodge_burn(e, subject_mask, .10)
e = ek.dehaze(e, -.12, mask=light_mask)
e = ek.vignette(e, amount=-.12)
# Resize to the agreed output dimensions; apply subtle output sharpening if necessary,
# then add organic grain and optional original/licensed aged-print patina at final size.
# The original editkit has no dedicated general-purpose film-grain/patina tool;
# do not claim one exists. Use a supported layer-based editor for this step.
```

For another original photo, first show the user a graded preview. If style needs adjustment, tune the density and grain rather than resetting the whole grade. Preserve the approved look as the starting point for the series while adapting each scene.

## Pass/fail checklist
- The subject is the same person/product, with real geometry and existing light direction intact.
- The look is dark and dimensional, not crushed or indiscriminately underexposed.
- The color contrast reads as slate/copper or warm dusk, not neon teal/orange.
- Existing highlights bloom gently and the texture looks organic at output scale.
- Skin, whites, text and essential details are not artificially recolored or obliterated.
- No added scene content, character likeness, branding, or watermarks, and source untouched.
- The style can be toggled or reduced for future edits; it is a new optional look, not the default for every job.
