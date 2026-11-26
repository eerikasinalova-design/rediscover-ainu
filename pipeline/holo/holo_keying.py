#!/usr/bin/env python3
"""Pepper's-ghost hologram element keying — the final pilot recipe (variant 'G').

Reconstructed 1:1 from the pilot session code that produced the film's hologram
shot (scratch/holoG -> posG_frames -> posG.mp4 -> holoG_test.mp4, 2026-11-26 00:17).
Earlier variants (holoA..holoF, holo8) explored the same keying; G is the one the
delivered film used.

The recipe (all image math, no 3D, no ffmpeg content generation):
  1. sample the CLEAN carve render (vo/ frames): frames[1440:3913:16] -> ~155 frames
  2. per frame: crop the relief panel, 4 deg tilt, luminance edge key
     |a - GaussianBlur(6)| / 0.11 (the "key_element" edge key), soft-edge mask
     (raised-cosine border x vertical falloff), glow bloom (GaussianBlur 5 * 0.25)
  3. map intensity onto a cyan ghost ramp: deep teal (10,20,30) -> bright cyan (80,225,255)
  4. composite on a 1920x1080 black canvas at the cabinet's screen position,
     rising 40 px over the shot
  5. ffmpeg: 24 fps, 1.2 s fade-in, fade-out 7.6 s + 1.0 s, film-grain noise -> posG.mp4
  6. ffmpeg: screen-blend over the PixVerse VFX plate (still) + light-spill PNG
     -> holoG_test.mp4 (this file is the <holo_source.mp4> argument of assemble.sh)

spill3.png is a procedural cyan light-spill gradient; if it is missing this script
regenerates it bit-identically with the pilot's numpy math (centre 990,690 on the plate).

Env overrides:
  SRC_FRAMES    clean carve frames dir     (default: $OUT_DIR/carve_frames/vo)
  OUT_DIR       output root                (default: <repo>/build)
  PLATE         1920x1080 base plate still (default: $PIPELINE_DIR/assets_input/pixverse/plate_natural.png)
  SPILL         light-spill overlay PNG    (default: $PIPELINE_DIR/assets_input/pixverse/spill3.png)
  FF_BIN        ffmpeg binary              (default: ffmpeg on PATH)
  START/END/EVERY  frame sampling window   (defaults: 1440 / 3913 / 16)
  Keying constants (EDGE_THRESH, BLUR_RADIUS, TILT_DEG, ...) are env-overridable; defaults = pilot values.
"""
import os
from PIL import Image, ImageFilter
import numpy as np

def _env(name, default):
    v = os.environ.get(name)
    return v if v else default

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = _env("PIPELINE_DIR", os.path.dirname(HERE))
REPO_DIR = _env("REPO_DIR", os.path.dirname(PIPELINE_DIR))
OUT_DIR = _env("OUT_DIR", os.path.join(REPO_DIR, "build"))
SRC = _env("SRC_FRAMES", os.path.join(OUT_DIR, "carve_frames", "vo"))
H = _env("H_SCRATCH", os.path.join(OUT_DIR, "holo"))          # working/output root
ELEMENT_DIR = os.path.join(H, "holoG")
POS_DIR = os.path.join(H, "posG_frames")
POS_MP4 = _env("POS_MP4", os.path.join(H, "posG.mp4"))
COMP_MP4 = _env("COMP_MP4", os.path.join(H, "holoG_test.mp4"))
PLATE = _env("PLATE", os.path.join(PIPELINE_DIR, "assets_input", "pixverse", "plate_natural.png"))
SPILL = _env("SPILL", os.path.join(PIPELINE_DIR, "assets_input", "pixverse", "spill3.png"))
FF = _env("FF_BIN", "ffmpeg")

# ---- sampling window over the carve render (pilot: t=60 s .. t=163 s, every 16th frame)
START = int(_env("START", "1440"))
END = int(_env("END", "3913"))
EVERY = int(_env("EVERY", "16"))

# ---- keying constants (pilot values)
W2, H2 = int(_env("W2", "360")), int(_env("H2", "470"))        # element size (px)
CROP = tuple(float(x) for x in _env("CROP", "0.28,0.16,0.72,0.55").split(","))
TILT_DEG = float(_env("TILT_DEG", "4"))
BLUR_RADIUS = float(_env("BLUR_RADIUS", "6"))                  # edge-key blur
EDGE_THRESH = float(_env("EDGE_THRESH", "0.11"))               # edge key divisor
EDGE_GAMMA = float(_env("EDGE_GAMMA", "0.95"))
MASK_SOFT_X = float(_env("MASK_SOFT_X", "28"))
MASK_SOFT_Y = float(_env("MASK_SOFT_Y", "24"))
MASK_POWER = float(_env("MASK_POWER", "1.25"))
GLOW_RADIUS = float(_env("GLOW_RADIUS", "5"))
GLOW_GAIN = float(_env("GLOW_GAIN", "0.25"))
CYAN_DARK = tuple(int(x) for x in _env("CYAN_DARK", "10,20,30").split(","))
CYAN_BRIGHT = tuple(int(x) for x in _env("CYAN_BRIGHT", "80,225,255").split(","))
FINAL_BLUR = float(_env("FINAL_BLUR", "0.35"))
# ---- positioning on the 1920x1080 plate (pilot values)
CANVAS_W, CANVAS_H = 1920, 1080
POS_X = int(_env("POS_X", "810"))
POS_BASE_Y = int(_env("POS_BASE_Y", "640"))                   # bottom of the element at frame 0
POS_RISE = int(_env("POS_RISE", "40"))                        # total rise over the shot
# ---- ffmpeg finishing (pilot values)
SHOT_DUR = _env("SHOT_DUR", "8.6")
FADE_IN = _env("FADE_IN", "1.2")
FADE_OUT_ST = _env("FADE_OUT_ST", "7.6")
FADE_OUT_D = _env("FADE_OUT_D", "1.0")
GRAIN = _env("GRAIN", "alls=3:allf=t")
SPILL_OPACITY = _env("SPILL_OPACITY", "0.3")
HOLO_OPACITY = _env("HOLO_OPACITY", "0.85")


def make_spill():
    """The pilot's spill3.png, regenerated bit-identically when the PNG is absent."""
    W, Hh = CANVAS_W, CANVAS_H
    yy, xx = np.mgrid[0:Hh, 0:W]
    d = np.sqrt(((xx - 990) / 1.3) ** 2 + ((yy - 690) / 1.0) ** 2)
    fall = np.clip(1 - d / 400.0, 0, 1) ** 2.0
    d2 = np.sqrt(((xx - 990) / 2.4) ** 2 + ((yy - 580) / 1.5) ** 2)
    cone = np.clip(1 - d2 / 380.0, 0, 1) ** 2.5 * 0.45
    tot = np.clip(fall + cone, 0, 1)
    Image.fromarray(np.stack([22 * tot, 62 * tot, 78 * tot], -1).astype(np.uint8)).save(SPILL)
    print("regenerated", SPILL)


def build_element_frames():
    if not os.path.isdir(SRC) or not any(f.endswith(".png") for f in os.listdir(SRC)):
        print(f"MISSING {SRC}/c*.png — set SRC_FRAMES to the clean carve render "
              "(carve/build_carve.py -- render, default $OUT_DIR/carve_frames/vo)")
        raise SystemExit(1)
    os.makedirs(ELEMENT_DIR, exist_ok=True)
    frames = sorted(f for f in os.listdir(SRC) if f.endswith(".png"))
    sel = frames[START:END:EVERY]
    yy, xx = np.mgrid[0:H2, 0:W2]
    mx = np.clip(np.minimum(xx, W2 - 1 - xx) / MASK_SOFT_X, 0, 1)
    my = np.clip(np.minimum(yy, H2 - 1 - yy) / MASK_SOFT_Y, 0, 1)
    mask = (mx * my) ** MASK_POWER
    vfall = 0.45 + 0.55 * (1 - yy / H2)
    mask = mask * vfall
    for i, f in enumerate(sel):
        im = Image.open(f"{SRC}/{f}").convert("L")
        w, h = im.size
        im = im.crop((int(CROP[0] * w), int(CROP[1] * h), int(CROP[2] * w), int(CROP[3] * h)))
        im = im.resize((W2, H2), Image.LANCZOS).rotate(TILT_DEG, resample=Image.BILINEAR, fillcolor=0)
        a = np.asarray(im).astype(np.float32) / 255.0
        b1 = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(BLUR_RADIUS))).astype(np.float32) / 255.0
        edge = np.abs(a - b1)
        inten = np.clip(edge / EDGE_THRESH, 0, 1) ** EDGE_GAMMA
        inten = inten * mask
        glow = np.asarray(Image.fromarray(np.clip(inten * 255, 0, 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(GLOW_RADIUS))).astype(np.float32) / 255.0
        comb = np.clip(inten * 1.0 + glow * GLOW_GAIN, 0, 1)
        px = np.stack([CYAN_DARK[0] + (CYAN_BRIGHT[0] - CYAN_DARK[0]) * comb,
                       CYAN_DARK[1] + (CYAN_BRIGHT[1] - CYAN_DARK[1]) * comb,
                       CYAN_DARK[2] + (CYAN_BRIGHT[2] - CYAN_DARK[2]) * comb], -1)
        Image.fromarray(np.clip(px, 0, 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(FINAL_BLUR)).save(f"{ELEMENT_DIR}/h{i:04d}.png")
    print("element frames:", len(sel), "->", ELEMENT_DIR)
    return len(sel)


def build_positioned(n):
    os.makedirs(POS_DIR, exist_ok=True)
    for i in range(n):
        holo = Image.open(f"{ELEMENT_DIR}/h{i:04d}.png")
        shift = int(POS_RISE * i / n)
        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), (0, 0, 0))
        canvas.paste(holo, (POS_X, POS_BASE_Y - H2 - shift))
        canvas.save(f"{POS_DIR}/p{i:04d}.png")
    print("positioned frames ->", POS_DIR)


def encode_pos():
    vf = (f"framerate=24,fade=t=in:st=0:d={FADE_IN},"
          f"fade=t=out:st={FADE_OUT_ST}:d={FADE_OUT_D},noise={GRAIN}")
    _run([FF, "-y", "-loglevel", "error", "-framerate", "24", "-i", f"{POS_DIR}/p%04d.png",
          "-vf", vf, "-t", SHOT_DUR, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
          POS_MP4])


def encode_comp():
    if not os.path.exists(SPILL):
        make_spill()
    if not os.path.isfile(PLATE):
        print(f"MISSING {PLATE} — set PLATE (pilot plate ships in pipeline/assets_input/pixverse/)")
        raise SystemExit(1)
    _run([FF, "-y", "-loglevel", "error", "-i", PLATE,
          "-loop", "1", "-i", SPILL, "-i", POS_MP4, "-filter_complex",
          "[0:v]scale=1920:1080,setsar=1,fps=24,loop=loop=-1:size=1,format=gbrp[base];"
          "[1:v]fps=24,loop=loop=-1:size=1,format=gbrp[spill];"
          f"[2:v]format=gbrp[holo];"
          f"[base][spill]blend=all_mode='screen':all_opacity={SPILL_OPACITY}:shortest=1[p1];"
          f"[p1][holo]blend=all_mode='screen':all_opacity={HOLO_OPACITY}:shortest=1,format=yuv420p[out]",
          "-map", "[out]", "-t", SHOT_DUR, "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
          "-crf", "19", COMP_MP4])


def _run(cmd):
    import subprocess
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        raise SystemExit(f"MISSING {cmd[0]} — set FF_BIN to an ffmpeg binary")
    if r.returncode != 0:
        raise SystemExit("FFMPEG FAIL:\n" + r.stderr[-1500:])


if __name__ == "__main__":
    n = build_element_frames()
    build_positioned(n)
    encode_pos()
    encode_comp()
    print("WROTE", POS_MP4)
    print("WROTE", COMP_MP4, "(this is the holo_source.mp4 input for ../assemble.sh)")
