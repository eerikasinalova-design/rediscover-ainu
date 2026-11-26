"""Invisible-tool carve simulation — Blender headless build.

Copied verbatim from the pilot run (~/Documents/sapporo-installation/blender/build_carve.py,
Sapporo 'Rediscover Ainu' build, 2026-11-25). The only changes are environment-variable
parameterisation of the paths; every constant (timings, seeds, thresholds) is unchanged.

Stages (argv[0] after '--'):
  build   -> imports the Rodin relief GLB, flattens it onto a wood board, precomputes
             carve fields (sketch grooves, baseline opening, serpentine toolpaths) into
             carve_fields.npz, saves carve_scene.blend with locked camera/lights.
  smoke   -> render a few named frames to sanity-check the sim:  -- smoke 1,1200,3900
  render  -> render a frame range + emit the per-frame tool-tip JSON used by the
             debris compositor:  -- render 1 4181 vo

Runtime: build ~2 min. Full render 1..4181 @1080x1440 EEVEE ~2 h (~35 frames/min).

Env overrides:
  BLENDER_BIN   blender executable (informational; invoke via $BLENDER_BIN -b -P this file)
  OUT_DIR       output root              (default: <repo>/build)
  PIPELINE_DIR  this pipeline directory  (default: parent of this script's dir)
  RODIN_GLB     the Rodin relief GLB     (default: $PIPELINE_DIR/assets_input/rodin/base_basic_pbr.glb)

Blender-only note: ffmpeg is NOT used anywhere in the simulation; this script renders
PNG frames with Blender's EEVEE engine and writes carve_fields.npz via numpy.
"""
import bpy, sys, math, json, random, os
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if not argv or argv[0] not in ("build", "smoke", "render"):
    print("usage: blender -b -P carve/build_carve.py -- build")
    print("       blender -b -P carve/build_carve.py -- smoke 1,1200,3900")
    print("       blender -b -P carve/build_carve.py -- render 1 4181 vo")
    sys.exit(2)
MODE = argv[0]  # build | smoke | render

def _env(name, default):
    v = os.environ.get(name)
    return v if v else default

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = _env("PIPELINE_DIR", os.path.dirname(HERE))
REPO_DIR = _env("REPO_DIR", os.path.dirname(PIPELINE_DIR))
OUT_DIR = _env("OUT_DIR", os.path.join(REPO_DIR, "build"))
GLB = _env("RODIN_GLB", os.path.join(PIPELINE_DIR, "assets_input", "rodin", "base_basic_pbr.glb"))
RENDER_ROOT = os.path.join(OUT_DIR, "carve")
BLEND_OUT = os.path.join(RENDER_ROOT, "carve_scene.blend")
NPZ = os.path.join(RENDER_ROOT, "carve_fields.npz")
# Frames land in $OUT_DIR/carve_frames/<tag> — the location every downstream stage
# (debris/overlay_debris.py, holo/*, finish_render.sh, mux_carve_final.sh) expects.
FRAMES_DIR = os.path.join(OUT_DIR, "carve_frames")
os.makedirs(RENDER_ROOT, exist_ok=True)

if not os.path.isfile(GLB):
    print(f"MISSING {GLB} — set RODIN_GLB (default: {os.path.join(PIPELINE_DIR, 'assets_input', 'rodin', 'base_basic_pbr.glb')})")
    sys.exit(1)

FPS = 24
TOTAL = 174.24                     # EN voiceover length (vo_el_EN.wav)
N_FRAMES = int(TOTAL * FPS)        # 4181 frames
# story-beat choreography (vo/timeline_el.json, EN)
SK0, SK1 = 12.0, 56.0              # sketch: incised contour lines
BS0, BS1 = 56.0, 84.0              # baseline opening
DP0, DP1 = 84.0, 162.0             # tool-driven deepening (invisible chisel)
RISE = 6.0                         # depth ramp after tool passes a vertex
REG_W = 6.5                        # tool window per region
TOOL_SPEED = 0.25                  # m/s carve-front spread speed
N_REG = 30
G_DUR = 6.0                        # groove formation duration
B_DUR = 18.0
G_DEPTH = 0.22

def import_model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    obj = max(meshes, key=lambda o: len(o.data.vertices))
    # remove baked normal maps — they fake the relief on a flat board;
    # shading must come from real geometry for the carve progression to read
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        for n in list(nt.nodes):
            if n.type == 'NORMAL_MAP':
                nt.nodes.remove(n)
            elif n.type == 'BUMP':
                nt.nodes.remove(n)
        for n in nt.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                for l in list(nt.links):
                    if l.to_node == n and l.to_socket.name == 'Normal':
                        nt.links.remove(l)
    obj.name = "model"
    return obj

def make_wood_material(obj):
    mat = bpy.data.materials.new("CarveWood")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (0.43, 0.28, 0.14, 1)
    bsdf.inputs["Roughness"].default_value = 0.62
    # wood grain: stretched noise along Z (vertical grain like the reference)
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 9.0
    tex.inputs["Detail"].default_value = 8.0
    tex.inputs["Distortion"].default_value = 1.6
    map_ = nt.nodes.new("ShaderNodeMapping")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    map_.inputs["Scale"].default_value = (14.0, 14.0, 1.0)   # stretch vertically
    nt.links.new(coord.outputs["Object"], map_.inputs["Vector"])
    nt.links.new(map_.outputs["Vector"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.30, 0.185, 0.085, 1)
    ramp.color_ramp.elements[1].color = (0.55, 0.395, 0.22, 1)
    try:
        e = ramp.color_ramp.elements.new(0.5)
        e.color = (0.44, 0.30, 0.155, 1)
    except Exception:
        pass
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    # subtle bump from the same grain
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    obj.data.materials.clear()
    obj.data.materials.append(mat)

def build():
    obj = import_model()
    make_wood_material(obj)
    me = obj.data
    V = len(me.vertices)
    co = np.empty(V*3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(V, 3)
    # manual vertex normals (foreach_get doesn't expose normals)
    L = len(me.loops); P = len(me.polygons)
    lv = np.empty(L, dtype=np.int32); me.loops.foreach_get("vertex_index", lv)
    lt = np.empty(P, dtype=np.int32); me.polygons.foreach_get("loop_total", lt)
    ls = np.empty(P, dtype=np.int32); me.polygons.foreach_get("loop_start", ls)
    fn = np.zeros((P, 3), dtype=np.float32)
    tri = lt == 3
    # triangles vectorized; ngons via per-face loop (few)
    a = co[lv[ls[tri]]]; b = co[lv[ls[tri]+1]]; c3 = co[lv[ls[tri]+2]]
    fn[tri] = np.cross(b - a, c3 - a)
    for pi in np.nonzero(~tri)[0]:
        vs = lv[ls[pi]:ls[pi]+lt[pi]]
        vv = co[vs]
        n = np.zeros(3, np.float32)
        for k in range(len(vs)):
            n += np.cross(vv[k] - vv[k-1], vv[(k+1) % len(vs)] - vv[k-1])
        fn[pi] = n
    fn_norm = np.linalg.norm(fn, axis=1, keepdims=True); fn_norm[fn_norm==0]=1
    fn /= fn_norm
    vn = np.zeros((V, 3), np.float32)
    fi = np.repeat(np.arange(P, dtype=np.int32), lt)
    for k in range(3):
        vn[:, k] = np.bincount(lv, weights=fn[fi, k], minlength=V)
    vn_norm = np.linalg.norm(vn, axis=1, keepdims=True); vn_norm[vn_norm==0]=1
    vn /= vn_norm
    ny = vn[:, 1]

    y0 = -0.1335                      # front plane (frame front)
    Y_CAP = 0.07                      # ignore verts beyond relief zone (back/sides)
    # displace ALL front-side verts (including groove walls), not just front-facing:
    # otherwise unselected steep walls stay protruding and the "flat" start
    # still reads as a shallow relief
    sel = (co[:,1] > y0 + 0.003) & (co[:,1] < Y_CAP)
    idx = np.nonzero(sel)[0]
    print("selected verts:", len(idx))

    yf = co[idx, 1]
    c = yf - y0                       # carve depth per vertex

    # ---- regions via random seeds on (x,z) ----
    rng = random.Random(20261125)
    xs, zs = co[idx,0], co[idx,2]
    seeds = [(rng.uniform(xs.min(), xs.max()), rng.uniform(zs.min(), zs.max())) for _ in range(N_REG)]
    d2 = np.zeros((len(idx), N_REG), dtype=np.float32)
    for r,(sx,sz) in enumerate(seeds):
        d2[:,r] = (xs-sx)**2 + (zs-sz)**2
    region = d2.argmin(axis=1)

    ord1 = list(range(N_REG)); rng.shuffle(ord1)
    ord2 = list(range(N_REG)); rng.shuffle(ord2)
    ord1_arr = np.array(ord1, dtype=np.float32)[region]
    ord2_arr = np.array(ord2, dtype=np.float32)[region]

    # large-scale smooth noise field B (0..1) = organic carve wavefront
    gx0, gx1 = xs.min()-0.02, xs.max()+0.02
    gz0, gz1 = zs.min()-0.02, zs.max()+0.02
    NX, NZ = 90, 122
    noise = np.random.RandomState(7).rand(NZ, NX).astype(np.float32)
    for _ in range(8):
        p = np.pad(noise, 1, mode="edge")
        noise = (p[:-2,:-2]+p[:-2,1:-1]+p[:-2,2:]+p[1:-1,:-2]+p[1:-1,1:-1]+p[1:-1,2:]+p[2:,:-2]+p[2:,1:-1]+p[2:,2:])/9.0
    noise = (noise - noise.min()) / max(1e-6, noise.max() - noise.min())
    ix = np.clip(((xs-gx0)/(gx1-gx0)*(NX-1)).astype(int), 0, NX-1)
    iz = np.clip(((zs-gz0)/(gz1-gz0)*(NZ-1)).astype(int), 0, NZ-1)
    B = noise[iz, ix]

    tn = (np.random.RandomState(9).rand(len(idx)).astype(np.float32) - 0.5)

    # margin (frame border) mask: the frame is NOT carved until a final trim pass
    margin = ((xs < gx0 + 0.115) | (xs > gx1 - 0.115) |
              (zs < gz0 + 0.145) | (zs > gz1 - 0.145))
    print("margin verts:", int(margin.sum()))

    # grooves: shallow incised contour lines first, organic wavefront;
    # outer contours (low level) carve first, detail lines later — slow sketch
    span = SK1 - SK0
    t0g = SK0 + B * span * 0.50 + (ord1_arr / N_REG) * span * 0.12 + tn * 1.0
    # baseline opening pass: EVERY area gets shallowly opened early (no flat plates)
    t0b = BS0 + B * 16.0 + tn * 1.0
    cap_b = 0.12 + B * 0.22          # spatially varied opening depth (no uniform melt)
    # groove incision depth: fraction of local depth, but never below a visible minimum
    cap_g = np.clip(np.maximum(G_DEPTH, 0.007 / np.maximum(c, 1e-4)), 0.0, 0.45)

    # ---- groove field: contour level-sets of the smoothed depth map ----
    # thin coherent lines tracing every shape boundary (like an incised sketch)
    nx = int(np.ceil((gx1-gx0)/0.010)); nz = int(np.ceil((gz1-gz0)/0.010))
    csum = np.zeros((nz,nx), np.float32); cnum = np.zeros((nz,nx), np.float32)
    cx = np.clip(((xs-gx0)/(gx1-gx0)*(nx-1)).astype(int), 0, nx-1)
    cz = np.clip(((zs-gz0)/(gz1-gz0)*(nz-1)).astype(int), 0, nz-1)
    np.add.at(csum, (cz,cx), c); np.add.at(cnum, (cz,cx), 1.0)
    filled = np.where(cnum > 0, csum/np.maximum(cnum,1), np.nan)
    bad = np.isnan(filled)
    if bad.any():
        p2 = np.pad(np.where(bad, 0.0, filled), 1, mode="edge")
        wp = np.pad((~bad).astype(np.float32), 1, mode="edge")
        s = np.zeros_like(filled); n2 = np.zeros_like(filled)
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                s += p2[1+dy:1+dy+nz, 1+dx:1+dx+nx]
                n2 += wp[1+dy:1+dy+nz, 1+dx:1+dx+nx]
        filled[bad] = (s/np.maximum(n2,1))[bad]
    # smooth depth field (3 blur passes) then per-vertex sample
    cs = filled
    for _ in range(3):
        p3 = np.pad(cs, 1, mode="edge")
        cs = (p3[:-2,:-2]+p3[:-2,1:-1]+p3[:-2,2:]+p3[1:-1,:-2]+p3[1:-1,1:-1]+p3[1:-1,2:]+p3[2:,:-2]+p3[2:,1:-1]+p3[2:,2:])/9.0
    c_s = cs[cz, cx]
    groove_flag = np.zeros(len(idx), dtype=bool)
    level_idx = np.full(len(idx), 6, dtype=np.float32)
    for li, L in enumerate((0.02, 0.045, 0.07, 0.095, 0.12, 0.145, 0.17)):
        m = np.abs(c_s - L) < 0.0045
        groove_flag |= m
        level_idx[m] = li
    # outer contour lines carve first
    t0g = t0g + level_idx * span * 0.05
    print("groove verts:", int(groove_flag.sum()), "of", len(idx), f"({groove_flag.mean():.1%})")

    # ---- invisible tool: per-region serpentine carve paths ----
    # t_pass(v) = earliest time the tool's carve front reaches vertex v
    NSAMP = 160
    ord2_idx = np.array(ord2)                      # region -> carve rank
    t0r = DP0 + (ord2_idx / (N_REG - 1)) * max(0.0, (DP1 - DP0) - REG_W - RISE)
    paths = np.zeros((N_REG, NSAMP, 2), dtype=np.float32)
    t_pass = np.full(len(idx), 1e9, dtype=np.float32)
    for r in range(N_REG):
        vm = np.nonzero(region == r)[0]
        if len(vm) == 0:
            continue
        rx0, rx1 = xs[vm].min(), xs[vm].max()
        rz0, rz1 = zs[vm].min(), zs[vm].max()
        rows = 5
        wps = []
        for i in range(rows):
            z = rz0 + (i + 0.5) / rows * (rz1 - rz0)
            if i % 2 == 0:
                wps += [(rx0, z), (rx1, z)]
            else:
                wps += [(rx1, z), (rx0, z)]
        wps = np.array(wps, dtype=np.float32)
        # Catmull-Rom through waypoints, NSAMP samples
        wpn = len(wps)
        s = np.linspace(0, wpn - 1, NSAMP)
        i0 = np.clip(s.astype(int), 0, wpn - 1)
        frac = s - i0
        pA = wps[np.clip(i0 - 1, 0, wpn - 1)]; pB = wps[np.clip(i0, 0, wpn - 1)]
        pC = wps[np.clip(i0 + 1, 0, wpn - 1)]; pD = wps[np.clip(i0 + 2, 0, wpn - 1)]
        samp = 0.5 * ((2 * pB) + (-pA + pC) * frac[:, None]
                      + (2 * pA - 5 * pB + 4 * pC - pD) * frac[:, None] ** 2
                      + (-pA + 3 * pB - 3 * pC + pD) * frac[:, None] ** 3)
        paths[r] = samp
        stimes = t0r[r] + (np.arange(NSAMP, dtype=np.float32) / NSAMP) * REG_W
        dx = xs[vm][:, None] - samp[None, :, 0]
        dz = zs[vm][:, None] - samp[None, :, 1]
        dtime = np.min(np.sqrt(dx * dx + dz * dz) / TOOL_SPEED + stimes[None, :], axis=1)
        t_pass[vm] = dtime

    # grooves outside band: give late shallow timing so flat areas get light texture cuts too
    t0g_final = np.where(margin, 1e9, np.where(groove_flag, t0g, t0g + span))
    t0b_eff = np.where(margin, 1e9, t0b)
    # margin trim pass near the end (150-160 s): crisp frame cut, monotone
    tn_m = np.random.RandomState(11).rand(len(idx)).astype(np.float32)
    t_pass = np.where(margin, 150.0 + tn_m * 4.0, t_pass).astype(np.float32)
    np.savez(NPZ, idx=idx.astype(np.int32), y0=np.float32(y0),
             yf=yf, t0g=t0g_final.astype(np.float32),
             t0b=t0b_eff.astype(np.float32), cap_b=cap_b.astype(np.float32),
             cap_g=cap_g.astype(np.float32), t_pass=t_pass,
             sxy=np.stack([xs, zs], axis=1).astype(np.float32),
             t0r=t0r.astype(np.float32), regw=np.float32(REG_W), paths=paths)

    # ---- scene: camera, lights, world ----
    scene = bpy.context.scene
    cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
    scene.collection.objects.link(cam)
    cam.location = (0.0, -2.95, 0.0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.lens = 50
    scene.camera = cam

    key = bpy.data.objects.new("KEY", bpy.data.lights.new("KEY", 'AREA'))
    key.data.energy = 1400; key.data.size = 2.6
    key.location = (-1.4, -2.3, 2.0)
    key.rotation_euler = (math.radians(52), 0, math.radians(-28))
    scene.collection.objects.link(key)
    fill = bpy.data.objects.new("FILL", bpy.data.lights.new("FILL", 'AREA'))
    fill.data.energy = 450; fill.data.size = 3.5
    fill.location = (1.8, -2.2, 0.4)
    fill.rotation_euler = (math.radians(78), 0, math.radians(46))
    scene.collection.objects.link(fill)

    world = bpy.data.worlds.new("W"); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.055, 0.057, 0.062, 1)
    bg.inputs[1].default_value = 1.0

    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
        scene.eevee.taa_render_samples = 48
    except Exception:
        pass
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1440
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = N_FRAMES
    view = scene.view_settings
    try:
        view.view_transform = 'AgX'
        view.look = 'AgX - Base Contrast'
        view.exposure = 0.35
    except Exception:
        pass

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("BUILD_OK sel", len(idx))

def prog_arrays(t, t0g, cap_g, t0b, cap_b, t_pass):
    g = np.clip((t - t0g) / G_DUR, 0.0, 1.0); g = g*g*(3.0-2.0*g); g *= cap_g
    b = np.clip((t - t0b) / B_DUR, 0.0, 1.0); b = b*b*(3.0-2.0*b); b *= cap_b
    d = np.clip((t - t_pass) / RISE, 0.0, 1.0); d = d*d*(3.0-2.0*d)
    return np.maximum(np.maximum(g, b), d)

def tool_tips(fields, t, xs=None, zs=None):
    """positions (world x,z) where the invisible tool is cutting at time t"""
    tips = []
    # deepening: active regions follow their serpentine paths
    t0r = fields["t0r"]; regw = float(fields["regw"]); paths = fields["paths"]
    act = (t >= t0r) & (t <= t0r + regw)
    for r in np.nonzero(act)[0]:
        s = int(np.clip((t - t0r[r]) / regw * (len(paths[r]) - 1), 0, len(paths[r]) - 1))
        tips.append((float(paths[r][s][0]), float(paths[r][s][1]), 1.0))
    # sketch: vertex whose contour line is being drawn right now
    t0g = fields["t0g"]
    m = (t0g > t - 2.0) & (t0g <= t + 0.5) & (t0g < 1e8)
    if m.any():
        i = int(np.argmin(np.abs(t0g[m] - t)))
        tips.append((float(xs[i]), float(zs[i]), 0.45))
    return tips

def apply_frame(obj, fields, t):
    me = obj.data
    V = len(me.vertices)
    co = np.empty(V*3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(V, 3)
    idx = fields["idx"]; y0 = float(fields["y0"]); yf = fields["yf"]
    p = prog_arrays(t, fields["t0g"], fields["cap_g"], fields["t0b"], fields["cap_b"], fields["t_pass"])
    co[idx, 1] = y0 + (yf - y0) * p
    me.vertices.foreach_set("co", co.reshape(-1))
    me.update()
    return p

def load_scene():
    bpy.ops.wm.open_mainfile(filepath=BLEND_OUT)
    obj = bpy.data.objects["model"]
    fields = dict(np.load(NPZ))
    return obj, fields

def render_range(a, b, tag):
    obj, fields = load_scene()
    scene = bpy.context.scene
    cam = scene.camera
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    sxy = fields["sxy"]
    pathlib_frame = f"{FRAMES_DIR}/{tag}"
    os.makedirs(pathlib_frame, exist_ok=True)
    tips_out = []
    for f in range(a, b+1):
        t = (f-1) / FPS
        p = apply_frame(obj, fields, t)
        scene.frame_set(f)
        # carve activity fraction for debris spawning
        act = float((p > 0.02).mean())
        tips = tool_tips(fields, t, xs=sxy[:,0], zs=sxy[:,1])
        tips_px = []
        for (x, z, w) in tips:
            v = world_to_camera_view(scene, cam, Vector((x, float(fields["y0"]), z)))
            tips_px.append([round(v.x, 4), round(v.y, 4), w])
        tips_out.append({"f": f, "t": round(t, 3), "act": round(act, 4), "tips": tips_px})
        scene.render.filepath = f"{pathlib_frame}/c{f:04d}.png"
        bpy.ops.render.render(write_still=True)
        if f % 40 == 0 or f == b:
            print(f"FRAME {f}/{b} t={t:.2f}")
    with open(f"{FRAMES_DIR}/tips_{tag}.json", "w") as fh:
        json.dump(tips_out, fh)
    print("TIPS_SAVED", len(tips_out))

if MODE == "build":
    build()
elif MODE == "smoke":
    frames = [int(x) for x in argv[1].split(",")]
    obj, fields = load_scene()
    scene = bpy.context.scene
    os.makedirs(f"{RENDER_ROOT}/carve_smoke", exist_ok=True)
    for f in frames:
        t = (f-1) / FPS
        p = apply_frame(obj, fields, t)
        scene.frame_set(f)
        scene.render.filepath = f"{RENDER_ROOT}/carve_smoke/s{f:04d}.png"
        bpy.ops.render.render(write_still=True)
        print(f"SMOKE {f} t={t:.2f} carve_mean={p.mean():.3f} max={p.max():.3f}")
elif MODE == "render":
    a, b, tag = int(argv[1]), int(argv[2]), argv[3]
    render_range(a, b, tag)
