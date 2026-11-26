"""Mix the bilingual narration + SFX beds into the final VO tracks (ffmpeg only).

Copied verbatim from ~/Documents/sapporo-installation/vo/mix_el.py (2026-11-25).
Only the directories and the ffmpeg binary are parameterised; the mix graph,
levels and fade choreography are unchanged.

Inputs  (offline, shipped with the pipeline):
  $CLIPS_DIR/{EN,JP}_<i>_<N|S>.mp3   14 narration clips per language
  $SFX_DIR/{brook,splash,vanish,shimmer,chisel,town}.mp3
Outputs (into $OUT_DIR):
  vo_el_EN.wav / vo_el_JP.wav        full-length mixed narration (EN 174.24 s / JP 167.4 s)
  vo_el_*_preview.mp3                mp3 previews
  timeline_el.json                   clip start times — the single source of truth
                                     that drives the carve choreography in build_carve.py

ffmpeg is used here ONLY as an audio mux/mixer — it never generates content.

Env overrides:
  CLIPS_DIR   narration clips dir   (default: $PIPELINE_DIR/assets_input/vo_clips_el)
  SFX_DIR     sfx beds dir          (default: $PIPELINE_DIR/assets_input/vo_sfx_el)
  OUT_DIR     output root           (default: <repo>/build; files land directly in OUT_DIR)
  FF_BIN      ffmpeg binary         (default: `ffmpeg` on PATH)
  FFPROBE_BIN ffprobe binary        (default: `ffprobe` on PATH)
"""
import subprocess, os, sys, json, shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_el import EN, JP  # (role, gap, text, tag) lists

def _env(name, default):
    v = os.environ.get(name)
    return v if v else default

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = _env("PIPELINE_DIR", os.path.dirname(HERE))
REPO_DIR = _env("REPO_DIR", os.path.dirname(PIPELINE_DIR))
CLIPS = _env("CLIPS_DIR", os.path.join(PIPELINE_DIR, "assets_input", "vo_clips_el"))
SFXD = _env("SFX_DIR", os.path.join(PIPELINE_DIR, "assets_input", "vo_sfx_el"))
OUT = _env("OUT_DIR", os.path.join(REPO_DIR, "build"))
FF = _env("FF_BIN", "ffmpeg")
FFPROBE = _env("FFPROBE_BIN", "ffprobe")
os.makedirs(OUT, exist_ok=True)

# fail fast with the env var to set, instead of a traceback deep in the mix
for tool, envname in ((FF, "FF_BIN"), (FFPROBE, "FFPROBE_BIN")):
    if not shutil.which(tool):
        print(f"MISSING {tool} — set {envname} to the binary path")
        sys.exit(1)
missing = [f"{CLIPS}/{lang}_{i:02d}_{role}.mp3"
           for lang, segs in (("EN", EN), ("JP", JP))
           for i, (role, gap, text, tag) in enumerate(segs)
           if not os.path.isfile(f"{CLIPS}/{lang}_{i:02d}_{role}.mp3")]
missing += [f"{SFXD}/{name}.mp3" for name in ("brook", "splash", "vanish", "shimmer", "chisel", "town")
            if not os.path.isfile(f"{SFXD}/{name}.mp3")]
if missing:
    for p in missing:
        print(f"MISSING {p} — set CLIPS_DIR / SFX_DIR (pilot clips ship in pipeline/assets_input/)")
    sys.exit(1)

def dur(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(r.stdout.strip())

def build(lang, segs):
    events = []
    t = 0.0
    for i, (role, gap, text, tag) in enumerate(segs):
        path = f"{CLIPS}/{lang}_{i:02d}_{role}.mp3"
        d = dur(path)
        t += gap
        events.append((t, d, role, i, path))
        t += d
    total = t + 3.0
    print(lang, "speech ends", round(t, 1), "total", round(total, 1))

    def start(idx):  # start time of clip idx
        return next(e[0] for e in events if e[3] == idx)

    def end(idx):
        e = next(e for e in events if e[3] == idx)
        return e[0] + e[1]

    ev_fishing = 3
    ev_son = 7
    ev_carving = 12

    inputs, filt = [], []
    for e in events:
        inputs += ["-i", e[4]]
    for name in ("brook", "splash", "vanish", "shimmer", "chisel", "town"):
        inputs += ["-i", f"{SFXD}/{name}.mp3"]
    B, SP, VN, SH, CH, TN = 14, 15, 16, 17, 18, 19  # input indices

    s_fish = start(3)          # "One day a young man..." — town must be gone here
    s_listen = start(1)        # "Listen..." — town still faintly audible
    # brook bed: starts faint under the town hum, rises as the town fades, loops to cover full length
    ramp = max(4.0, s_fish * 0.9)
    filt.append(f"[{B}:a]aloop=loop=-1:size=2000000,atrim=0:{total:.2f},"
                f"volume='0.10+0.12*min(t/{ramp:.1f},1)':eval=frame,"
                f"afade=t=in:d=1.5,afade=t=out:st={total-3:.2f}:d=3[brook]")
    # town ambience: audible from the start, fades out between "Listen..." and the fishing paragraph
    t_end = s_fish + 1.0
    t_fade = max(8.0, s_fish - s_listen)
    filt.append(f"[{TN}:a]aloop=loop=-1:size=2000000,atrim=0:{t_end:.2f},"
                f"volume=0.50,afade=t=out:st={s_listen:.2f}:d={t_fade:.2f}[town]")
    # splash at the fishing paragraph
    ms = int((start(ev_fishing) + 1.8) * 1000)
    filt.append(f"[{SP}:a]volume=0.55,adelay={ms}|{ms}[splash]")
    # vanish swirl right before the young man disappears
    ms = int((end(ev_fishing) - 2.6) * 1000)
    filt.append(f"[{VN}:a]volume=0.75,adelay={ms}|{ms}[vanish]")
    # shimmer just before the son speaks (the dream)
    ms = int((start(ev_son) - 2.2) * 1000)
    filt.append(f"[{SH}:a]volume=0.35,adelay={ms}|{ms}[shimmer]")
    # chisel under the carving paragraph (loop if needed)
    car_len = end(ev_carving) - start(ev_carving)
    loops = max(1, int(car_len / 14) + 1)
    filt.append(f"[{CH}:a]aloop=loop={loops}:size=10000000,atrim=0:{car_len+2:.2f},"
                f"volume=0.32,adelay={int(start(ev_carving)*1000)}|{int(start(ev_carving)*1000)}[chisel]")

    mix_ins = "[brook][splash][vanish][shimmer][chisel][town]"
    for j in range(len(events)):
        ms = int(events[j][0] * 1000)
        filt.append(f"[{j}:a]adelay={ms}|{ms}[c{j}]")
        mix_ins += f"[c{j}]"
    filt.append(f"{mix_ins}amix=inputs={len(events)+6}:normalize=0,"
                f"alimiter=limit=0.9[out]")

    wav = f"{OUT}/vo_el_{lang}.wav"
    cmd = [FF, "-y", "-t", f"{total:.2f}"] + inputs + [
        "-filter_complex", ";".join(filt),
        "-map", "[out]", "-ar", "44100", "-ac", "2", wav]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FFMPEG_FAIL", r.stderr[-600:])
        return None
    subprocess.run([FF, "-y", "-i", wav, "-codec:a", "libmp3lame", "-b:a", "160k",
                    f"{OUT}/vo_el_{lang}_preview.mp3"], capture_output=True)
    print(lang, "->", wav, f"({dur(wav):.1f}s)")
    return {"total": total, "starts": {e[3]: round(e[0], 2) for e in events}}

if __name__ == "__main__":
    out = {}
    for lang, segs in (("EN", EN), ("JP", JP)):
        out[lang] = build(lang, segs)
    with open(f"{OUT}/timeline_el.json", "w") as f:
        json.dump(out, f, indent=1)
    print("MIX_DONE")
