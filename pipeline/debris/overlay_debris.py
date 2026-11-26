#!/usr/bin/env python3
"""Composite wood-debris sprites at the invisible tool's cut positions.

Copied verbatim from the pilot run
(~/Documents/sapporo-installation/assets/wood_debris/overlay_debris.py, 2026-11-25).
Only paths are parameterised via env vars; the simulation, constants and the
deterministic seed are unchanged.

Reads   $SRC_FRAMES/c%04d.png   +   $TIPS_JSON   (from carve/build_carve.py render)
Writes  $DST_FRAMES/c%04d.png   (alpha-composited debris)
Deterministic (seed 42). Debris = the 11 user-approved sprite assets in $DEBRIS_DIR.

Env overrides:
  SRC_FRAMES   rendered carve frames          (default: $OUT_DIR/carve_frames/vo)
  DST_FRAMES   debris-composited output dir   (default: $OUT_DIR/carve_frames/vo_debris)
  TIPS_JSON    tool-tip JSON from the render  (default: $OUT_DIR/carve_frames/tips_vo.json)
  DEBRIS_DIR   directory of the 11 sprites    (default: $PIPELINE_DIR/assets_input/wood_debris)
  OUT_DIR / PIPELINE_DIR / REPO_DIR   as in carve/build_carve.py
  PX_PER_M / SEED / END_DEBRIS / FPS  constants (defaults = pilot values)

Pure Python (PIL + numpy) — no Blender, no ffmpeg.
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image

def _env(name, default):
    v = os.environ.get(name)
    return v if v else default

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = _env("PIPELINE_DIR", os.path.dirname(HERE))
REPO_DIR = _env("REPO_DIR", os.path.dirname(PIPELINE_DIR))
OUT_DIR = _env("OUT_DIR", os.path.join(REPO_DIR, "build"))
SRC = _env("SRC_FRAMES", os.path.join(OUT_DIR, "carve_frames", "vo"))
DST = _env("DST_FRAMES", os.path.join(OUT_DIR, "carve_frames", "vo_debris"))
TIPS = _env("TIPS_JSON", os.path.join(OUT_DIR, "carve_frames", "tips_vo.json"))
DEBRIS_DIR = _env("DEBRIS_DIR", os.path.join(PIPELINE_DIR, "assets_input", "wood_debris"))

W, H = int(_env("W", "1080")), int(_env("H", "1440"))
PX_PER_M = float(_env("PX_PER_M", "560.0"))   # panel scale in render pixels
FPS = float(_env("FPS", "24"))
SEED = int(_env("SEED", "42"))
END_DEBRIS = float(_env("END_DEBRIS", "163.0"))  # no debris after this (final hold stays clean)

APPROVED = (2, 4, 5, 6, 7, 8, 9, 10, 11, 17, 19)   # the 11 approved debris assets
ASSETS = [os.path.join(DEBRIS_DIR, f"kappa_wood_debris_{n:02d}.png") for n in APPROVED]

missing = [p for p in ASSETS if not os.path.isfile(p)]
if missing:
    for p in missing:
        print(f"MISSING {p} — set DEBRIS_DIR (pilot sprites ship in pipeline/assets_input/wood_debris/)")
    sys.exit(1)
if not os.path.isfile(TIPS):
    print(f"MISSING {TIPS} — set TIPS_JSON (written by carve/build_carve.py -- render)")
    sys.exit(1)

os.makedirs(DST, exist_ok=True)
rng = random.Random(SEED)
WOOD_TARGET = np.array([238.0, 224.0, 198.0])   # pale carving wood tone
sprites = []
for p in ASSETS:
    im = Image.open(p).convert("RGBA")
    # crop to content bbox (keep transparent margin small)
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    # recolor to pale carving wood: lift luma toward WOOD_TARGET (hue stays the
    # target tone; dark sprite pixels are pulled up so chips read as pale cream,
    # not gray), plus a small warm contribution from the original texture
    arr = np.asarray(im).astype(np.float32)
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])[..., None] / 255.0
    lum = 0.80 + 0.20 * lum ** 0.5
    rgb = lum * WOOD_TARGET[None, None, :] + arr[..., :3] * 0.04
    out = np.concatenate([np.clip(rgb, 0, 255), arr[..., 3:]], axis=2).astype(np.uint8)
    sprites.append(Image.fromarray(out, "RGBA"))

tips_data = json.load(open(TIPS))
_f0 = tips_data[0]["f"]
if not os.path.isfile(os.path.join(SRC, f"c{_f0:04d}.png")):
    print(f"MISSING {SRC}/c{_f0:04d}.png — set SRC_FRAMES to the carve render dir "
          "(default $OUT_DIR/carve_frames/vo)")
    sys.exit(1)

class Particle:
    __slots__ = ("img", "x", "y", "vx", "vy", "rot", "spin", "size", "life", "age", "alpha")

def spawn(px, py, w, t):
    pt = Particle()
    pt.img = sprites[rng.randrange(len(sprites))]
    base_w, base_h = pt.img.size
    if w >= 1.0:                      # deepening chip
        if rng.random() < 0.16:       # occasional hero curl
            phys = 0.055 + rng.random() * 0.040
        else:
            phys = 0.018 + rng.random() * 0.052
    else:                             # sketch flake
        phys = 0.010 + rng.random() * 0.022
    scale = phys * PX_PER_M / max(base_w, base_h)
    pt.size = scale
    pt.x = px + rng.uniform(-0.022, 0.022) * PX_PER_M
    pt.y = py - rng.uniform(0.0, 0.028) * PX_PER_M
    pt.vx = rng.uniform(-55, 55)
    pt.vy = rng.uniform(-30, 8)
    pt.rot = rng.uniform(0, 360)
    pt.spin = rng.uniform(-130, 130)
    pt.life = rng.uniform(0.55, 1.05)
    pt.age = 0.0
    pt.alpha = 1.0
    return pt

def draw(frame_img, parts):
    for pt in parts:
        age_n = pt.age / pt.life
        if age_n > 0.72:
            pt.alpha = max(0.0, 1.0 - (age_n - 0.72) / 0.28)
        else:
            pt.alpha = min(1.0, pt.age / 0.10)
        sp = pt.img
        tw = max(2, int(sp.width * pt.size))
        th = max(2, int(sp.height * pt.size))
        sp = sp.resize((tw, th), Image.LANCZOS)
        if abs(pt.rot) > 0.5:
            sp = sp.rotate(pt.rot, expand=True, resample=Image.BICUBIC)
        if pt.alpha < 0.999:
            a = sp.getchannel("A").point(lambda v: int(v * pt.alpha))
            sp.putalpha(a)
        ix, iy = int(pt.x - sp.width / 2), int(pt.y - sp.height / 2)
        frame_img.alpha_composite(sp, (ix, iy))

# simulate sequentially: particles list persists frame to frame
parts = []
k = 0
for entry in tips_data:
    f = entry["f"]; t = entry["t"]
    # age existing particles
    for pt in parts:
        pt.age += 1.0 / FPS
        pt.x += pt.vx / FPS
        pt.y += pt.vy / FPS
        pt.vy += 150.0 / FPS            # gravity
        pt.rot += pt.spin / FPS
    parts = [pt for pt in parts if pt.age < pt.life and pt.y < H - 4]
    # spawn at tips (skip idle/lifted-tool frames: act below threshold)
    if t < END_DEBRIS and entry.get("act", 1.0) >= 0.03:
        for (vx, vy, w) in entry["tips"]:
            px, py = vx * W, (1.0 - vy) * H
            rate = 0.38 if w >= 1.0 else 0.14
            if rng.random() < rate:
                parts.append(spawn(px, py, w, t))
    # composite
    src = Image.open(f"{SRC}/c{f:04d}.png").convert("RGBA")
    if parts:
        draw(src, parts)
    src.convert("RGB").save(f"{DST}/c{f:04d}.png")
    k += 1
    if k % 400 == 0:
        print("composited", k, "particles", len(parts))
print("DONE", k, "frames")
