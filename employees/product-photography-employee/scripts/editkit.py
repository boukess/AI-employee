#!/usr/bin/env python3
"""editkit: the Product Photography Employee's photo finishing toolkit.

Read references/editing-craft.md in the product-photo-creator skill before using this.
That file says WHEN to use each tool. This file only says HOW.

Everything works on float32 RGB arrays in 0..1, display referred sRGB, shape (H, W, 3).
Every mask is float32 in 0..1, shape (H, W). 1 means the adjustment applies fully.

Needs: numpy, pillow, opencv-python-headless. Optional: pillow-heif (HEIC), rawpy (RAW).

  python3 editkit.py --selftest
  python3 editkit.py analyze photo.jpg
  python3 editkit.py sheet before.jpg after.jpg out.jpg
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import cv2
from PIL import Image, ImageOps

LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)  # Rec. 709 weights

# ----------------------------------------------------------------- load and save

RAW_EXT = {".cr2", ".cr3", ".nef", ".arw", ".dng", ".raf", ".orf", ".rw2", ".pef", ".srw"}


def load(path):
    """Return (img, meta). meta keeps the ICC profile and EXIF so export can carry them."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext in RAW_EXT:
        import rawpy
        with rawpy.imread(str(path)) as raw:
            rgb = raw.postprocess(use_camera_wb=True, output_bps=16, no_auto_bright=True)
        return rgb.astype(np.float32) / 65535.0, {"icc": None, "exif": None, "source": str(path), "raw": True}
    if ext in {".heic", ".heif"}:
        import pillow_heif
        pillow_heif.register_heif_opener()
    im = Image.open(path)
    icc = im.info.get("icc_profile")
    exif = im.getexif()
    im = ImageOps.exif_transpose(im)
    if exif is not None:
        exif[274] = 1  # orientation is now baked in
    mode16 = im.mode in ("I;16", "I;16B", "I")
    im = im.convert("RGB") if not mode16 else im
    arr = np.asarray(im).astype(np.float32)
    arr = arr / (65535.0 if mode16 else 255.0)
    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, axis=2)
    return arr, {"icc": icc, "exif": exif, "source": str(path), "raw": False}


def resize(img, size=None, long_edge=None, scale=None):
    """Lanczos resample. size is (w, h). Downsizing pre-blurs slightly to avoid moire."""
    h, w = img.shape[:2]
    if size is None:
        if long_edge is not None:
            scale = long_edge / max(w, h)
        size = (max(1, round(w * scale)), max(1, round(h * scale)))
    tw, th = size
    if tw < w and th < h:
        f = w / tw
        if f > 2:
            img = cv2.GaussianBlur(img, (0, 0), 0.25 * f)
    return np.clip(cv2.resize(img, (tw, th), interpolation=cv2.INTER_LANCZOS4), 0, 1)


def crop_to_ratio(img, ratio_w, ratio_h, center=(0.5, 0.5)):
    """Crop to an aspect ratio around a focus point given as fractions of width and height."""
    h, w = img.shape[:2]
    target = ratio_w / ratio_h
    if w / h > target:
        nw, nh = round(h * target), h
    else:
        nw, nh = w, round(w / target)
    x = int(np.clip(center[0] * w - nw / 2, 0, w - nw))
    y = int(np.clip(center[1] * h - nh / 2, 0, h - nh))
    return img[y:y + nh, x:x + nw]


# Pixel targets for export. Print sizes are inches at 300 ppi.
TARGETS = {
    "ig_portrait": (1080, 1350),
    "ig_square": (1080, 1080),
    "ig_story": (1080, 1920),
    "web": 2048,
    "web_small": 1600,
    "print_4x6": (1800, 1200),
    "print_8x10": (3000, 2400),
}


def output_sharpen(img, medium="screen"):
    """Sharpen at FINAL size only. Luminance only, so colour edges do not halo."""
    amount, radius = {"screen": (0.35, 0.6), "print": (0.7, 1.0), "none": (0.0, 1.0)}[medium]
    return unsharp(img, amount=amount, radius=radius, threshold=0.01)


def save(img, path, meta=None, quality=92, medium="screen"):
    """Write JPEG/PNG/TIFF. Sharpen for the medium, keep ICC and EXIF, 4:4:4 chroma for JPEG."""
    path = Path(path)
    out = output_sharpen(img, medium) if medium != "none" else img
    out8 = (np.clip(out, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    im = Image.fromarray(out8, "RGB")
    opts = {}
    if meta and meta.get("icc"):
        opts["icc_profile"] = meta["icc"]
    if path.suffix.lower() in (".jpg", ".jpeg"):
        opts.update(quality=quality, subsampling=0, optimize=True, progressive=True)
        if meta and meta.get("exif") is not None:
            opts["exif"] = meta["exif"].tobytes()
    im.save(path, **opts)
    return path


# ----------------------------------------------------------------- measuring

def luminance(img):
    return img @ LUMA


def analyze(img):
    """Measure the photo so the edit decision rests on numbers, not on a guess."""
    small = resize(img, long_edge=1024) if max(img.shape[:2]) > 1024 else img
    L = luminance(small)
    hist = np.histogram(L, bins=10, range=(0, 1))[0] / L.size
    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    sat = hsv[..., 1]
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB)
    mid = (L > 0.25) & (L < 0.8)
    a = float(np.mean(lab[..., 1][mid])) if mid.any() else 0.0
    b = float(np.mean(lab[..., 2][mid])) if mid.any() else 0.0
    gray = (L * 255).astype(np.uint8)
    sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    noise = float(np.median(np.abs(L - cv2.GaussianBlur(L, (0, 0), 1.0)))) * 255
    p = np.percentile(L, [0.5, 5, 50, 95, 99.5])
    stats = {
        "size": [int(img.shape[1]), int(img.shape[0])],
        "megapixels": round(img.shape[0] * img.shape[1] / 1e6, 2),
        "mean_luma": round(float(L.mean()), 3),
        "p0_5": round(float(p[0]), 3), "p5": round(float(p[1]), 3), "median": round(float(p[2]), 3),
        "p95": round(float(p[3]), 3), "p99_5": round(float(p[4]), 3),
        "clipped_black_pct": round(float((L <= 0.004).mean() * 100), 2),
        "clipped_white_pct": round(float((small.max(axis=2) >= 0.996).mean() * 100), 2),
        "histogram_tenths": [round(float(x), 3) for x in hist],
        "contrast_spread": round(float(p[3] - p[1]), 3),
        "mean_saturation": round(float(sat.mean()), 3),
        "cast_green_magenta_a": round(a, 2),
        "cast_blue_yellow_b": round(b, 2),
        "sharpness_laplacian_var": round(sharp, 1),
        "noise_estimate": round(noise, 2),
    }
    stats["advice"] = advise(stats)
    return stats


def advise(s):
    """First pass reading of the numbers. The edit-craft reference explains each rule."""
    out = []
    if s["clipped_white_pct"] > 1.0:
        out.append("Highlights clipped on %.1f%% of pixels. Pull highlights or use a lights mask; clipped detail cannot come back." % s["clipped_white_pct"])
    if s["clipped_black_pct"] > 2.0:
        out.append("Blacks crushed on %.1f%%. Lift the black point or the shadow end of the curve." % s["clipped_black_pct"])
    if s["median"] < 0.28:
        out.append("Underexposed overall (median luma %.2f). Raise exposure first, then recover highlights." % s["median"])
    elif s["median"] > 0.68:
        out.append("Bright overall (median luma %.2f). Check this is intentional high key before pulling exposure." % s["median"])
    if s["contrast_spread"] < 0.45:
        out.append("Flat: tones span only %.2f between the 5th and 95th percentile. A gentle S-curve or setting the black and white points will help." % s["contrast_spread"])
    elif s["contrast_spread"] > 0.85:
        out.append("Very contrasty. Protect shadows and highlights; prefer local work over a global S-curve.")
    if abs(s["cast_blue_yellow_b"]) > 6:
        out.append("Colour cast on the blue to yellow axis (b %.1f, positive is warm). Correct white balance temperature unless the warmth is the mood." % s["cast_blue_yellow_b"])
    if abs(s["cast_green_magenta_a"]) > 4:
        out.append("Colour cast on the green to magenta axis (a %.1f, positive is magenta). Correct with tint." % s["cast_green_magenta_a"])
    if s["mean_saturation"] < 0.15:
        out.append("Muted colour. Use vibrance before saturation so skin does not go orange.")
    elif s["mean_saturation"] > 0.5:
        out.append("Already saturated. Do not add saturation; consider pulling the loudest hue in HSL.")
    if s["noise_estimate"] > 2.5:
        out.append("Visible noise (%.1f). Denoise before sharpening and keep output sharpening light." % s["noise_estimate"])
    if s["sharpness_laplacian_var"] < 60:
        out.append("Soft image. Sharpening cannot recover missed focus or motion blur; keep it modest and say so.")
    if not out:
        out.append("Technically sound. Edit for mood and the subject, not to fix faults.")
    return out


# ----------------------------------------------------------------- masks

def guided_filter(guide, src, radius=8, eps=1e-3):
    """Edge aware smoothing of a mask that follows edges in the photo (He et al.)."""
    g = luminance(guide) if guide.ndim == 3 else guide
    k = (2 * radius + 1, 2 * radius + 1)
    mean = lambda x: cv2.boxFilter(x, -1, k)
    mg, ms = mean(g), mean(src)
    cov = mean(g * src) - mg * ms
    var = mean(g * g) - mg * mg
    a = cov / (var + eps)
    b = ms - a * mg
    return np.clip(mean(a) * g + mean(b), 0, 1).astype(np.float32)


def lights(img, n=1):
    """Kuyper style lights mask. Higher n selects only brighter tones."""
    return np.clip(luminance(img), 0, 1) ** n


def darks(img, n=1):
    return (1 - np.clip(luminance(img), 0, 1)) ** n


def midtones(img, n=1):
    L = np.clip(luminance(img), 0, 1)
    return np.clip(4 * L * (1 - L), 0, 1) ** n


def zone(img, center, width=0.15, softness=0.5):
    """Select a luminance band, like Lightroom's luminance range. center and width in 0..1."""
    L = luminance(img)
    d = np.abs(L - center) / max(width, 1e-4)
    return np.clip(1 - np.clip((d - (1 - softness)) / max(softness, 1e-4), 0, 1), 0, 1).astype(np.float32)


def color_range(img, hue_deg, hue_width=25, sat_min=0.12, val_min=0.05, softness=0.5):
    """Select a hue, like a colour range mask. hue_deg 0 red, 30 orange, 60 yellow, 120 green, 210 blue."""
    hsv = cv2.cvtColor(img.astype(np.float32), cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    d = np.abs(((h - hue_deg) + 180) % 360 - 180) / hue_width
    m = 1 - np.clip((d - (1 - softness)) / softness, 0, 1)
    m *= np.clip((s - sat_min) / 0.1 + 0.5, 0, 1) * np.clip((v - val_min) / 0.05, 0, 1)
    return m.astype(np.float32)


def skin(img, within=None):
    """Skin across complexions: skin chroma AND smooth texture AND skin saturation.

    Colour alone also catches dry grass, wood, hair and red clothes, so a colour rule is
    never enough. Pass within= a subject() or radial() mask to keep it on the person,
    and always check it with show_mask() before using it.
    """
    ycc = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_RGB2YCrCb).astype(np.float32)
    cr, cb = ycc[..., 1], ycc[..., 2]
    hsv = cv2.cvtColor(img.astype(np.float32), cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    chroma = (cr > 135) & (cr < 175) & (cb > 85) & (cb < 128) & (cr - cb > 15)
    hue_ok = (h < 50) | (h > 340)
    sat_ok = (s > 0.12) & (s < 0.65) & (v > 0.12)
    L = luminance(img)
    sigma = max(1.5, max(img.shape[:2]) / 1500)
    tex = cv2.GaussianBlur(np.abs(L - cv2.GaussianBlur(L, (0, 0), sigma)), (0, 0), 3 * sigma)
    smooth = tex < np.percentile(tex, 45)
    m = (chroma & hue_ok & sat_ok & smooth).astype(np.float32)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    if within is not None:
        m = m * (within > 0.5)
    return guided_filter(img, cv2.GaussianBlur(m, (0, 0), 2), radius=6)


def sky(img):
    """Bright, low texture, blue or white regions connected to the top edge."""
    hsv = cv2.cvtColor(img.astype(np.float32), cv2.COLOR_RGB2HSV)
    L = luminance(img)
    tex = np.abs(L - cv2.GaussianBlur(L, (0, 0), 2))
    cand = ((L > 0.45) & (tex < 0.03) & (((hsv[..., 0] > 180) & (hsv[..., 0] < 260)) | (hsv[..., 1] < 0.15))).astype(np.uint8)
    n, lab = cv2.connectedComponents(cand)
    keep = set(np.unique(lab[: max(2, img.shape[0] // 50)])) - {0}
    m = np.isin(lab, list(keep)).astype(np.float32)
    return guided_filter(img, cv2.GaussianBlur(m, (0, 0), 3), radius=12)


def subject(img, rect, iterations=5):
    """Cut a subject out with GrabCut from a box (x0, y0, x1, y1 as fractions). Refined on edges."""
    h, w = img.shape[:2]
    s = 1024 / max(h, w) if max(h, w) > 1024 else 1.0
    small = resize(img, scale=s) if s < 1 else img
    sh, sw = small.shape[:2]
    r = (int(rect[0] * sw), int(rect[1] * sh), int((rect[2] - rect[0]) * sw), int((rect[3] - rect[1]) * sh))
    mask = np.zeros((sh, sw), np.uint8)
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut((small * 255).astype(np.uint8)[..., ::-1].copy(), mask, r, bg, fg, iterations, cv2.GC_INIT_WITH_RECT)
    m = np.where((mask == 1) | (mask == 3), 1.0, 0.0).astype(np.float32)
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
    return guided_filter(img, m, radius=max(4, int(6 / s)), eps=1e-4)


def linear_gradient(shape, start, end):
    """1 at start, 0 at end. Points are (x, y) fractions. Graduated filter."""
    h, w = shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    sx, sy, ex, ey = start[0] * w, start[1] * h, end[0] * w, end[1] * h
    dx, dy = ex - sx, ey - sy
    t = ((x - sx) * dx + (y - sy) * dy) / (dx * dx + dy * dy + 1e-6)
    return (1 - np.clip(t, 0, 1)).astype(np.float32)


def radial(shape, center, radius, feather=0.5, aspect=1.0):
    """1 inside an ellipse, fading out. Use inverted for a vignette or as a spotlight."""
    h, w = shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = radius * max(h, w)
    d = np.sqrt(((x - center[0] * w) / aspect) ** 2 + (y - center[1] * h) ** 2) / r
    inner = 1 - feather
    return (1 - np.clip((d - inner) / max(feather, 1e-4), 0, 1)).astype(np.float32)


def light_band(shape, center, angle_deg, width=0.3, softness=0.15):
    """A soft diagonal stripe: 1 inside, 0 outside. Sculpts a beam of light across flat ground.

    center is (x, y) fractions, angle_deg is the direction the beam runs (0 is horizontal,
    45 runs top-left to bottom-right), width and softness are fractions of the long edge.
    Learned from a reel that built a sun shaft on an overcast street shot with two gradients.
    """
    h, w = shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle_deg)
    nx, ny = -math.sin(a), math.cos(a)  # normal to the beam
    d = np.abs((x - center[0] * w) * nx + (y - center[1] * h) * ny) / max(h, w)
    half, soft = width / 2, max(softness, 1e-4)
    return np.clip(1 - (d - half) / soft, 0, 1).astype(np.float32)


def feather(m, px):
    return cv2.GaussianBlur(m, (0, 0), px) if px > 0 else m


def grow(m, px):
    """Positive px expands the mask, negative contracts it."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * abs(px) + 1, 2 * abs(px) + 1))
    return (cv2.dilate if px > 0 else cv2.erode)(m, k)


def add(a, b):
    return np.maximum(a, b)


def subtract(a, b):
    return np.clip(a * (1 - b), 0, 1)


def intersect(a, b):
    return a * b


def invert(m):
    return 1 - m


def show_mask(img, m, path):
    """Write a red overlay so a person (or you) can check what a mask really covers."""
    over = img * (1 - 0.55 * m[..., None]) + np.array([1, 0, 0], np.float32) * 0.55 * m[..., None]
    save(over, path, medium="none")


# ----------------------------------------------------------------- tone

def _pchip(xs, ys, x):
    """Monotone cubic interpolation: a smooth curve that never overshoots, like a curves panel."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros_like(xs)
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    t = (x - xs[i]) / h[i]
    h00, h10 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t
    h01, h11 = -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


def curve_lut(points, n=4096):
    pts = sorted(points)
    if pts[0][0] > 0:
        pts = [(0.0, pts[0][1])] + pts
    if pts[-1][0] < 1:
        pts = pts + [(1.0, pts[-1][1])]
    xs, ys = zip(*pts)
    x = np.linspace(0, 1, n)
    return np.clip(_pchip(xs, ys, x), 0, 1).astype(np.float32)


def _apply_lut(ch, lut):
    idx = np.clip(ch, 0, 1) * (len(lut) - 1)
    lo = np.floor(idx).astype(np.int32)
    hi = np.minimum(lo + 1, len(lut) - 1)
    f = idx - lo
    return lut[lo] * (1 - f) + lut[hi] * f


def curve(img, points=None, r=None, g=None, b=None, mode="rgb"):
    """Point curve. points are (input, output) pairs in 0..1.

    mode "rgb" applies the master curve to each channel, as Lightroom and Photoshop do:
    an S-curve then also raises saturation. mode "luma" changes brightness only and keeps
    colour (Photoshop's Luminosity blend), which is safer on skin. r, g, b are channel curves.
    """
    out = img.copy()
    if points:
        lut = curve_lut(points)
        if mode == "luma":
            L = luminance(img)
            L2 = _apply_lut(L, lut)
            out = img + (L2 - L)[..., None]
        else:
            out = np.stack([_apply_lut(img[..., c], lut) for c in range(3)], axis=2)
    for c, pts in enumerate((r, g, b)):
        if pts:
            out[..., c] = _apply_lut(out[..., c], curve_lut(pts))
    return np.clip(out, 0, 1).astype(np.float32)


def s_curve(strength=0.06, pivot=0.5, black=0.0, white=1.0, fade=0.0):
    """Points for a contrast S-curve. fade lifts the black end for a matte film look."""
    q1, q3 = pivot / 2, pivot + (1 - pivot) / 2
    return [(0.0, black + fade), (q1, q1 - strength), (pivot, pivot), (q3, q3 + strength), (1.0, white)]


def levels(img, black=0.0, white=1.0, gamma=1.0):
    """Set black and white points, then a midtone gamma (above 1 brightens)."""
    x = np.clip((img - black) / max(white - black, 1e-4), 0, 1)
    return (x ** (1 / gamma)).astype(np.float32)


def auto_levels(img, low_pct=0.1, high_pct=99.9):
    L = luminance(img)
    lo, hi = np.percentile(L, [low_pct, high_pct])
    return levels(img, lo, hi)


def exposure(img, ev):
    """Exposure in stops, done in linear light with a soft shoulder so highlights roll off."""
    lin = srgb_to_linear(img) * (2.0 ** ev)
    if ev > 0:
        lin = lin / (1 + np.maximum(lin - 0.8, 0) / 0.6)
    return linear_to_srgb(np.clip(lin, 0, 1))


def srgb_to_linear(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def linear_to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055).astype(np.float32)


def _base_detail(img, radius):
    """Split luminance into a smooth base and the detail on top, keeping edges (no halos)."""
    L = luminance(img)
    base = guided_filter(L, L, radius=radius, eps=0.01)
    return L, base


def shadows_highlights(img, shadows=0.0, highlights=0.0, radius=None):
    """Like Lightroom's Shadows and Highlights sliders, -1..1. Edge aware, so no halos."""
    radius = radius or max(8, int(max(img.shape[:2]) / 80))
    L, base = _base_detail(img, radius)
    # weights come from the smooth base, so a whole region moves together and edges keep their contrast
    ws, wh = (1 - base) ** 2, base ** 2
    L2 = L + shadows * 0.6 * ws * (1 - L if shadows > 0 else L)
    L2 = L2 + highlights * 0.6 * wh * (L2 if highlights < 0 else 1 - L2)
    L2 = np.clip(L2, 0, 1)
    # Colour grows only with the square root of the brightness change. Scaling RGB by the full
    # ratio turns lifted navy, shadowed reds and dark skin loud and fake.
    ratio = (L2 + 1e-4) / (L + 1e-4)
    chroma = np.clip(np.sqrt(ratio), 0.6, 1.6)[..., None]
    return np.clip(L2[..., None] + (img - L[..., None]) * chroma, 0, 1).astype(np.float32)


def local_contrast(img, amount=0.2, radius_frac=0.02, mask=None):
    """Clarity (large radius) or texture (small radius). Works on luminance with an edge aware base."""
    radius = max(2, int(max(img.shape[:2]) * radius_frac))
    L, base = _base_detail(img, radius)
    L2 = np.clip(base + (L - base) * (1 + amount), 0, 1)
    out = np.clip(img + (L2 - L)[..., None], 0, 1)
    return blend(img, out, mask) if mask is not None else out


def clarity(img, amount=0.2, mask=None):
    return local_contrast(img, amount, 0.02, mask)


def texture(img, amount=0.2, mask=None):
    return local_contrast(img, amount, 0.004, mask)


def dehaze(img, amount=0.3, mask=None):
    """Haze lifts the darkest values and lowers contrast. Pull it back down where the scene is hazy.

    Negative amount ADDS haze: the area drifts towards the colour of the brightest light and
    glows softly, like Lightroom's negative Dehaze. Used through a sky or light source mask
    with a little +exposure, it makes the sun and sky feel luminous (see Learned from video).
    """
    if amount < 0:
        a = min(-amount, 1.0)
        L = luminance(img)
        air = img[L >= np.percentile(L, 99.5)].reshape(-1, 3).mean(axis=0)
        glow = cv2.GaussianBlur(img, (0, 0), max(img.shape[:2]) / 150)
        out = img * (1 - 0.55 * a) + air * 0.4 * a + glow * 0.15 * a
        out = np.clip(out, 0, 1).astype(np.float32)
        return blend(img, out, mask) if mask is not None else out
    dark = cv2.erode(img.min(axis=2), np.ones((15, 15), np.uint8))
    air = np.percentile(dark, 99.5)
    t = np.clip(1 - amount * dark / max(air, 1e-3), 0.25, 1)
    t = guided_filter(img, t, radius=20, eps=1e-3)[..., None]
    out = np.clip((img - air * amount * (1 - t)) / t, 0, 1).astype(np.float32)
    return blend(img, out, mask) if mask is not None else out


# ----------------------------------------------------------------- colour

def white_balance(img, temp=0.0, tint=0.0):
    """temp above 0 warms, tint above 0 adds magenta. Roughly -1..1. Applied in linear light."""
    lin = srgb_to_linear(img)
    gains = np.array([1 + 0.25 * temp + 0.05 * tint, 1 - 0.2 * tint, 1 - 0.25 * temp + 0.05 * tint], np.float32)
    lin = lin * gains / gains[1] * 1.0
    return linear_to_srgb(lin)


def neutralize(img, x, y, size=0.01):
    """White balance from a spot that should be neutral grey (x, y as fractions)."""
    h, w = img.shape[:2]
    r = max(2, int(size * max(h, w)))
    px, py = int(x * w), int(y * h)
    patch = srgb_to_linear(img[max(0, py - r):py + r, max(0, px - r):px + r]).reshape(-1, 3).mean(axis=0)
    gains = patch.mean() / np.maximum(patch, 1e-4)
    return linear_to_srgb(srgb_to_linear(img) * gains)


def saturation(img, amount=0.0, mask=None):
    L = luminance(img)[..., None]
    out = np.clip(L + (img - L) * (1 + amount), 0, 1)
    return blend(img, out, mask) if mask is not None else out


def vibrance(img, amount=0.2, protect_skin=True):
    """Raise saturation most where it is low, and less on skin tones."""
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    s = hsv[..., 1]
    weight = (1 - s) ** 2
    if protect_skin:
        weight = weight * (1 - 0.7 * color_range(img, 25, hue_width=25, sat_min=0.08))
    L = luminance(img)[..., None]
    return np.clip(L + (img - L) * (1 + amount * weight[..., None]), 0, 1).astype(np.float32)


HUES = {"red": 0, "orange": 30, "yellow": 60, "green": 120, "aqua": 180, "blue": 220, "purple": 270, "magenta": 310}


def hsl(img, adjust):
    """Per colour band tweaks, like Lightroom's HSL panel.

    adjust = {"orange": {"h": -5, "s": -0.1, "l": 0.05}, "blue": {"s": -0.2}}
    h shifts hue in degrees, s and l are -1..1.
    """
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    H, S, V = hsv[..., 0].copy(), hsv[..., 1].copy(), hsv[..., 2].copy()
    for name, a in adjust.items():
        m = color_range(img, HUES[name], hue_width=30, sat_min=0.05, softness=0.7)
        H = (H + m * a.get("h", 0)) % 360
        S = np.clip(S * (1 + m * a.get("s", 0)), 0, 1)
        V = np.clip(V * (1 + m * a.get("l", 0) * 0.6), 0, 1)
    return np.clip(cv2.cvtColor(np.stack([H, S, V], axis=2).astype(np.float32), cv2.COLOR_HSV2RGB), 0, 1)


def _tint(hue_deg, sat):
    rgb = cv2.cvtColor(np.array([[[hue_deg, 1.0, 1.0]]], np.float32), cv2.COLOR_HSV2RGB)[0, 0]
    return (rgb - rgb.mean()) * sat


def color_grade(img, shadows=(0, 0), midtones=(0, 0), highlights=(0, 0), balance=0.0, blending=0.5):
    """Split toning in three ranges. Each is (hue_deg, strength 0..1). Teal shadows: (200, 0.15)."""
    L = luminance(img)
    piv = 0.5 + balance * 0.25
    w = max(blending, 0.05)
    sh = np.clip((piv - L) / w, 0, 1)
    hi = np.clip((L - piv) / w, 0, 1)
    md = np.clip(1 - sh - hi, 0, 1)
    out = img.copy()
    for wgt, (h, s) in ((sh, shadows), (md, midtones), (hi, highlights)):
        if s:
            out = out + wgt[..., None] * _tint(h, s * 0.35)
    # keep the original brightness so grading changes colour, not tone
    out = out + (L - luminance(out))[..., None]
    return np.clip(out, 0, 1).astype(np.float32)


# ----------------------------------------------------------------- local work and retouching

def blend(base, adjusted, mask, opacity=1.0):
    m = (np.clip(mask, 0, 1) * opacity)[..., None]
    return (base * (1 - m) + adjusted * m).astype(np.float32)


def dodge_burn(img, mask, ev, keep_color=True):
    """Positive ev dodges (brightens), negative burns. Paint with soft, feathered masks.

    keep_color moves brightness only. Plain exposure on a dark saturated colour (navy jeans,
    a red jersey in shadow) makes the colour louder as well as brighter, which looks fake.
    """
    lit = exposure(img, ev)
    if keep_color:
        lit = np.clip(img + (luminance(lit) - luminance(img))[..., None], 0, 1)
    return blend(img, lit, mask)


def remove(img, mask, grain=True):
    """Erase a small distraction (a stray leaf, litter, a sensor spot) by filling it from around it.

    Works on even surroundings: pavement, sand, grass, sky, a wall. It is not generative fill:
    it cannot rebuild a face, a pattern or a straight edge running through the hole, so keep
    masks small and check the result at 100 percent. Grain from the surroundings is added back
    so the patch does not look smooth. Never remove anything from a person's face or body.
    """
    m8 = (np.clip(mask, 0, 1) > 0.5).astype(np.uint8)
    if not m8.any():
        return img
    m8 = cv2.dilate(m8, np.ones((5, 5), np.uint8))
    radius = max(3, int(max(img.shape[:2]) / 300))
    src = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    filled = cv2.inpaint(src, m8, radius, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    if grain:
        # Heal: keep the smooth fill's tone and colour, borrow real texture from the best
        # matching nearby patch. Random noise looks like noise; borrowed gravel looks like gravel.
        sig = 2.0
        detail = img - cv2.GaussianBlur(img, (0, 0), sig)
        base = cv2.GaussianBlur(filled, (0, 0), sig)
        H, W = m8.shape
        n, lab, stats, _ = cv2.connectedComponentsWithStats(m8)
        for i in range(1, n):
            x, y, bw, bh, _ = stats[i]
            pad = max(8, int(0.3 * max(bw, bh)))
            x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(W, x + bw + pad), min(H, y + bh + pad)
            hole = (lab[y0:y1, x0:x1] == i)
            ring = cv2.dilate(hole.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & ~hole
            best, best_cost = None, None
            # search sideways first (texture on the ground runs in rows), then a little up and down
            for dy in (0, -bh // 2, bh // 2, -bh, bh):
                for dx in range(-3 * bw, 3 * bw + 1, max(2, bw // 4)):
                    if dx == 0 and dy == 0:
                        continue
                    sx0, sy0 = x0 + dx, y0 + dy
                    if sx0 < 0 or sy0 < 0 or sx0 + (x1 - x0) > W or sy0 + (y1 - y0) > H:
                        continue
                    if m8[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)][hole].any():
                        continue
                    donor = img[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
                    cost = float(((donor[ring] - img[y0:y1, x0:x1][ring]) ** 2).mean()) if ring.any() else 0.0
                    if best_cost is None or cost < best_cost:
                        best, best_cost = (sx0, sy0), cost
            if best is not None:
                sx0, sy0 = best
                d = detail[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
                patch = filled[y0:y1, x0:x1]
                patch[hole] = np.clip(base[y0:y1, x0:x1] + d, 0, 1)[hole]
    soft = cv2.GaussianBlur(m8.astype(np.float32), (0, 0), 1.5)
    return blend(img, filled, soft)


def unsharp(img, amount=0.5, radius=1.0, threshold=0.0, mask=None):
    """Luminance unsharp mask. threshold skips smooth areas such as skin and sky."""
    L = luminance(img)
    detail = L - cv2.GaussianBlur(L, (0, 0), radius)
    if threshold > 0:
        detail = detail * np.clip((np.abs(detail) - threshold) / threshold + 1, 0, 1)
    out = np.clip(img + (amount * detail)[..., None], 0, 1)
    return blend(img, out, mask) if mask is not None else out.astype(np.float32)


def frequency_split(img, radius=None):
    """Return (low, high): low holds colour and tone, high holds texture. img == low + high - 0.5."""
    radius = radius or max(2, max(img.shape[:2]) / 600)
    low = cv2.GaussianBlur(img, (0, 0), radius)
    return low, img - low + 0.5


def frequency_merge(low, high):
    return np.clip(low + high - 0.5, 0, 1).astype(np.float32)


def smooth_skin(img, mask, strength=0.5, radius=None):
    """Even out blotchy tone on the LOW layer only, so pores and texture stay. Never blur the high layer."""
    radius = radius or max(2, max(img.shape[:2]) / 600)
    low, high = frequency_split(img, radius)
    smoothed = cv2.GaussianBlur(low, (0, 0), radius * 3)
    low2 = blend(low, smoothed, mask, strength)
    return frequency_merge(low2, high)


def denoise(img, strength=0.5):
    """Chroma noise first, light luminance noise after. Do this before any sharpening."""
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
    k = max(1, int(3 * strength))
    lab[..., 1] = cv2.bilateralFilter(lab[..., 1], 2 * k + 3, 8 * strength + 1, 5)
    lab[..., 2] = cv2.bilateralFilter(lab[..., 2], 2 * k + 3, 8 * strength + 1, 5)
    lab[..., 0] = cv2.bilateralFilter(lab[..., 0], 5, 2 * strength + 0.5, 3)
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB), 0, 1)


def vignette(img, amount=-0.2, center=(0.5, 0.5), radius=0.75, feather_amt=0.6):
    """Negative darkens the edges. Done as exposure so colours stay true."""
    m = 1 - radial(img.shape, center, radius, feather_amt, aspect=img.shape[1] / img.shape[0])
    return dodge_burn(img, m, amount * 2)


# ----------------------------------------------------------------- review

def sheet(before, after, path, label=""):
    """Side by side before and after, for the person to approve."""
    h = 900
    a = resize(before, scale=h / before.shape[0])
    b = resize(after, scale=h / after.shape[0])
    gap = np.full((h, 16, 3), 0.1, np.float32)
    save(np.concatenate([a, gap, b], axis=1), path, medium="none")
    return path


# ----------------------------------------------------------------- self test

def selftest():
    rng = np.random.default_rng(7)
    h, w = 300, 400
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.stack([x / w, y / h, np.full((h, w), 0.4, np.float32)], axis=2)
    img = np.clip(img + rng.normal(0, 0.01, img.shape).astype(np.float32), 0, 1)
    checks = []
    ident = curve(img, [(0, 0), (1, 1)])
    checks.append(("identity curve", float(np.abs(ident - img).max()) < 2e-3))
    lut = curve_lut(s_curve(0.08))
    checks.append(("s-curve monotone", bool(np.all(np.diff(lut) >= -1e-6))))
    checks.append(("s-curve adds contrast", float(curve(img, s_curve(0.08)).std()) > float(img.std())))
    lum = curve(img, s_curve(0.08), mode="luma")
    hs0 = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)[..., 0]
    hs1 = cv2.cvtColor(lum, cv2.COLOR_RGB2HSV)[..., 0]
    checks.append(("luma curve keeps hue", float(np.median(np.abs(((hs1 - hs0) + 180) % 360 - 180))) < 3))
    m = add(lights(img, 2), darks(img, 2))
    checks.append(("masks in range", float(m.min()) >= 0 and float(m.max()) <= 1))
    checks.append(("lights brighter than darks select", float((lights(img) * luminance(img)).sum() / lights(img).sum()) > float(luminance(img).mean())))
    checks.append(("exposure +1 brightens", float(exposure(img, 1).mean()) > float(img.mean())))
    checks.append(("exposure 0 is identity", float(np.abs(exposure(img, 0) - img).max()) < 2e-3))
    low, high = frequency_split(img)
    checks.append(("frequency split rebuilds", float(np.abs(frequency_merge(low, high) - img).max()) < 1e-4))
    r = resize(img, size=(108, 135))
    checks.append(("resize size", r.shape[:2] == (135, 108)))
    checks.append(("crop 4:5", abs(crop_to_ratio(img, 4, 5).shape[1] / crop_to_ratio(img, 4, 5).shape[0] - 0.8) < 0.01))
    g = color_grade(img, shadows=(200, 0.3), highlights=(35, 0.3))
    checks.append(("grade keeps luminance", float(np.abs(luminance(g) - luminance(img)).mean()) < 0.02))
    checks.append(("white balance warms", float(white_balance(img, 0.5)[..., 0].mean()) > float(img[..., 0].mean())))
    sub = subject(np.where((np.abs(x - 200) < 60) & (np.abs(y - 150) < 60), 0.9, 0.1)[..., None].repeat(3, 2).astype(np.float32), (0.25, 0.2, 0.75, 0.8))
    checks.append(("grabcut finds subject", float(sub[150, 200]) > 0.5 and float(sub[10, 10]) < 0.5))
    spot = img.copy(); spot[140:160, 190:210] = 1.0
    gone = remove(spot, (np.abs(x - 200) < 12) & (np.abs(y - 150) < 12))
    checks.append(("remove erases a spot", float(np.abs(gone[150, 200] - img[150, 200]).max()) < 0.15))
    hazy = dehaze(img, -0.5)
    checks.append(("negative dehaze softens contrast", float(hazy.std()) < float(img.std())))
    band = light_band((100, 200), (0.5, 0.5), 0, width=0.2, softness=0.05)
    checks.append(("light band is a stripe", float(band[50, 100]) == 1.0 and float(band[0, 100]) == 0.0))
    stats = analyze(img)
    checks.append(("analyze returns advice", bool(stats["advice"])))
    tmp = Path(__file__).with_name(".editkit-selftest.jpg")
    try:
        save(img, tmp)
        back, _ = load(tmp)
        checks.append(("save and load", back.shape == img.shape and float(np.abs(back - img).mean()) < 0.03))
    finally:
        tmp.unlink(missing_ok=True)
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(("  ok    " if ok else "  FAIL  ") + n)
    print("editkit selftest: " + ("PASS (%d checks)" % len(checks) if not bad else "FAIL: " + ", ".join(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] == "--selftest":
        sys.exit(selftest())
    if args[0] == "analyze":
        for p in args[1:]:
            im, _ = load(p)
            print(json.dumps({"file": p, **analyze(im)}, indent=2))
    elif args[0] == "sheet":
        a, _ = load(args[1])
        b, _ = load(args[2])
        sheet(a, b, args[3])
    else:
        print(__doc__)
