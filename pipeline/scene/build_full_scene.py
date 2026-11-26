"""Full 3D restaurant scene: five rigged characters + cabinet + hologram plane (Blender headless).

Modes (argv after '--'):  OUT.png [still|probe|range|axprobe] [F0] [F1] [W] [H] [SAMPLES]
  still    render one frame (F0) to OUT.png
  probe    render 8 arm-pose probes next to OUT.png (bone-axis QA)
  range    render frames F0..F1 to $RANGE_DIR (default $OUT_DIR/scene_frames)
  axprobe  print arm bone axis deltas, no render

Env overrides (all optional; defaults resolve inside the repo):
  MODELS_DIR    character + cabinet GLBs   (default: <repo>/assets/models)
  HOLO_SEQ_DIR  sampled hologram frames    (default: /tmp/holo_seq; from holo/sample_holo_seq.sh)
  ORNAMENT      carved-ornament PNG        (default: <pipeline>/assets_input/ornament_pattern1.png)
  OUT_DIR       output root                (default: <repo>/build)
  RANGE_DIR     range-mode output dir      (default: $OUT_DIR/scene_frames)
  PIPELINE_DIR / REPO_DIR                  (auto-derived from this file's location)

Missing files print a `MISSING <path> — set <ENV>` line; missing models abort, the
hologram plane and the ornament degrade gracefully (render continues without them).
"""
import bpy, sys, math, os
from mathutils import Vector

# ======== args ========
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/scene.png"
MODE = argv[1] if len(argv) > 1 else "still"   # still | probe | range
F0 = int(argv[2]) if len(argv) > 2 else 1
F1 = int(argv[3]) if len(argv) > 3 else 1
W = int(argv[4]) if len(argv) > 4 else 960
H = int(argv[5]) if len(argv) > 5 else 540
SAMPLES = int(argv[6]) if len(argv) > 6 else 32

def _env(name, default):
    v = os.environ.get(name)
    return v if v else default

# Resolve layout from this script's location (works from any cwd under `blender -b -P`).
HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = _env("PIPELINE_DIR", os.path.dirname(HERE))
REPO_DIR = _env("REPO_DIR", os.path.dirname(PIPELINE_DIR))
OUT_DIR = _env("OUT_DIR", os.path.join(REPO_DIR, "build"))
MODELS_DIR = _env("MODELS_DIR", os.path.join(REPO_DIR, "assets", "models"))
HOLO_SEQ_DIR = _env("HOLO_SEQ_DIR", "/tmp/holo_seq")   # output of holo/sample_holo_seq.sh

CHARS = {
    "man_left":    os.path.join(MODELS_DIR, "character_guest_man_left.glb"),
    "woman_left":  os.path.join(MODELS_DIR, "character_guest_woman_left.glb"),
    "woman_right": os.path.join(MODELS_DIR, "character_guest_woman_right.glb"),
    "man_right":   os.path.join(MODELS_DIR, "character_guest_man_right.glb"),
    "waitress":    os.path.join(MODELS_DIR, "character_waitress.glb"),
}
CAB_GLB = os.path.join(MODELS_DIR, "cabinet_wood.glb")

_missing = [p for p in list(CHARS.values()) + [CAB_GLB] if not os.path.isfile(p)]
if _missing:
    for p in _missing:
        print(f"MISSING {p} — set MODELS_DIR (default: {os.path.join(REPO_DIR, 'assets', 'models')})")
    sys.exit(1)
print("ENV MODELS_DIR =", MODELS_DIR)
print("ENV HOLO_SEQ_DIR =", HOLO_SEQ_DIR, " OUT_DIR =", OUT_DIR)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else "BLENDER_EEVEE_NEXT"
except Exception:
    scene.render.engine = "BLENDER_EEVEE"

# ======== materials helper ========
def mat(name, col, rough=0.6, metal=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_str
    return m

WOOD = mat("wood", (0.32, 0.19, 0.10), rough=0.55)
FLOOR = mat("floor", (0.14, 0.09, 0.06), rough=0.8)
WALL = mat("wall", (0.27, 0.19, 0.13), rough=0.9)
LACQ = mat("lacquer", (0.10, 0.065, 0.04), rough=0.2)

# ======== room ========
def box(name, loc, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object
    ob.name = name; ob.scale = scale
    ob.data.materials.append(material)
    return ob

box("Floor", (0, 0, -0.02), (7, 7, 0.04), FLOOR)
box("WallBack", (0, -3.4, 1.5), (7.4, 0.1, 3.0), WALL)
box("WallL", (-3.4, 0, 1.5), (0.1, 7, 3.0), WALL)
box("WallR", (3.4, 0, 1.5), (0.1, 7, 3.0), WALL)
box("Ceil", (0, 0, 2.62), (7, 7, 0.04), WALL)
# visible pendant over the table
bpy.ops.mesh.primitive_cone_add(radius1=0.22, radius2=0.02, depth=0.16, location=(0, 0.1, 2.25))
pend = bpy.context.object
pend.data.materials.append(mat("shade", (0.25, 0.12, 0.05), rough=0.5))
bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=0.38, location=(0, 0.1, 2.44))
cord = bpy.context.object
cord.data.materials.append(LACQ)
# cords + shades for the bokeh bulbs
# table
TABLE_H = 0.74
box("TableTop", (0, 0, TABLE_H - 0.02), (1.7, 0.9, 0.04), WOOD)
for lx in (-0.68, 0.68):
    for ly in (-0.28, 0.28):
        box(f"Leg{lx}{ly}", (lx, ly, TABLE_H / 2), (0.08, 0.08, TABLE_H - 0.05), LACQ)

# ======== import characters (STANDING, height-normalized) ========
def import_glb(path):
    pre = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o.name not in pre]

POS = {
    "man_left":    (0.0, -0.92, 0.0, 180),     # N guest, faces camera
    "woman_left":  (-1.0, 0.0, 0.0, 90),       # W guest, profile
    "woman_right": (1.0, 0.05, 0.0, 267),      # E guest, profile
    "man_right":   (0.95, -0.7, 0.0, 220),     # NE background, profile facing table
    "waitress":    (1.5, 0.75, 0.0, 296),
}
TARGET_H = 1.78
CHAR_OBJS = {}
for name, path in CHARS.items():
    obs = import_glb(path)
    arm = next((o for o in obs if o.type == 'ARMATURE'), None)
    meshes = [o for o in obs if o.type == 'MESH' and not o.name.startswith("Icosphere")]
    for o in obs:
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o, do_unlink=True)
    if arm:
        arm.name = f"char_{name}"
        arm.rotation_mode = 'XYZ'
        for pb in arm.pose.bones:
            pb.rotation_mode = 'XYZ'
        # world bbox via sampled verts
        pts = []
        for m in meshes:
            mw = m.matrix_world
            for i, v in enumerate(m.data.vertices):
                if i % 7 == 0:
                    pts.append(mw @ v.co)
        h = max(p.z for p in pts); lo = min(p.z for p in pts)
        h = h - lo
        s = TARGET_H / h if h > 0.1 else 1.0
        arm.scale = (s, s, s)
        arm.location = (POS[name][0], POS[name][1], -lo * s)
        arm.rotation_euler = (0, 0, math.radians(POS[name][3]))
        CHAR_OBJS[name] = arm
        print("CHAR", name, "h", round(h, 3), "scale", round(s, 3))
    print("IMPORTED", name, arm.name if arm else None, len(meshes))

# guests stand; waitress stands (stools omitted for standing-bar vibe)

# ======== cabinet (Rodin GLB) — the box the waitress carries ========
cab_obs = import_glb(CAB_GLB)
cab_meshes = [o for o in cab_obs if o.type == 'MESH']
CAB_ROOT = bpy.data.objects.new("cabinet_root", None)
CAB_ROOT.rotation_mode = 'XYZ'
scene.collection.objects.link(CAB_ROOT)
for o in cab_obs:
    if o.parent is None:
        o.parent = CAB_ROOT
CAB_SCALE = 0.245
CAB_ROOT.scale = (CAB_SCALE, CAB_SCALE, CAB_SCALE)
CAB_START = (1.2, 0.4, 1.00)        # in the waitress's hands
CAB_END = (0.0, 0.02, TABLE_H)      # on the table
CAB_ROT = 180                       # open/display side faces +Y (camera side)
CAB_ROOT.rotation_euler = (0, 0, math.radians(CAB_ROT))
CAB_ROOT.location = CAB_START
CAB_ROOT.keyframe_insert(data_path="location", frame=132)
CAB_ROOT.location = CAB_END
CAB_ROOT.keyframe_insert(data_path="location", frame=176)
print("CAB", tuple(round(v, 3) for v in cab_meshes[0].dimensions) if cab_meshes else None)

# ======== hologram plane (carve frames as emissive seq) ========
HOLO_START = 336
HOLO_END = 864
n_seq = len([f for f in os.listdir(HOLO_SEQ_DIR) if f.endswith(".png")]) if os.path.isdir(HOLO_SEQ_DIR) else 0
if not n_seq:
    print(f"MISSING {HOLO_SEQ_DIR}/h001.png — set HOLO_SEQ_DIR (run holo/sample_holo_seq.sh first); "
          "continuing WITHOUT the hologram plane")
holo_img = None
if n_seq:
    holo_img = bpy.data.images.load(os.path.join(HOLO_SEQ_DIR, "h001.png"))
    holo_img.source = 'SEQUENCE'
hm = bpy.data.materials.new("holo")
hm.use_nodes = True
nt = hm.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
outn = nt.nodes.new("ShaderNodeOutputMaterial")
em = nt.nodes.new("ShaderNodeEmission")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = holo_img
if holo_img and holo_img.source == 'SEQUENCE':
    tex.image_user.frame_start = HOLO_START
    tex.image_user.frame_duration = max(n_seq, 1)
    tex.image_user.frame_offset = 0
    tex.image_user.use_cyclic = False
transp = nt.nodes.new("ShaderNodeBsdfTransparent")
mix = nt.nodes.new("ShaderNodeMixShader")
bw = nt.nodes.new("ShaderNodeRGBToBW")
nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
mapr = nt.nodes.new("ShaderNodeMapRange")
mapr.inputs["From Min"].default_value = 0.15
mapr.inputs["From Max"].default_value = 0.85
mapr.inputs["To Min"].default_value = 0.0
mapr.inputs["To Max"].default_value = 1.0
mapr.clamp = True
nt.links.new(bw.outputs["Val"], mapr.inputs["Value"])
nt.links.new(mapr.outputs["Result"], mix.inputs["Fac"])
nt.links.new(transp.outputs[0], mix.inputs[1])
mixc = nt.nodes.new("ShaderNodeMixRGB")
mixc.blend_type = "MIX"
mixc.inputs["Fac"].default_value = 0.55
nt.links.new(tex.outputs["Color"], mixc.inputs["Color1"])
nt.links.new(mixc.outputs["Color"], em.inputs["Color"])
mixc.inputs["Color2"].default_value = (0.15, 0.9, 1.0, 1)
nt.links.new(em.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], outn.inputs["Surface"])
em.inputs["Strength"].default_value = 0.95
hm.blend_method = 'BLEND' if hasattr(hm, "blend_method") else hm.blend_method


# ======== ornament (carved per "vzor 1" reference) + front projector ========
ORN = _env("ORNAMENT", os.path.join(PIPELINE_DIR, "assets_input", "ornament_pattern1.png"))
if os.path.exists(ORN):
    orn_img = bpy.data.images.load(ORN, check_existing=True)
    for ob in cab_meshes:
        for slot in ob.material_slots:
            mmat = slot.material
            if not (mmat and mmat.use_nodes):
                continue
            mnt = mmat.node_tree
            pr = next((n for n in mnt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not pr:
                continue
            base_in = pr.inputs["Base Color"]
            wood_out = base_in.links[0].from_socket if base_in.is_linked else None
            tex = mnt.nodes.new("ShaderNodeTexImage")
            tex.image = orn_img
            tex.image.colorspace_settings.name = 'Non-Color'
            tex.projection = 'BOX'
            tc = mnt.nodes.new("ShaderNodeTexCoord")
            mp = mnt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (1.2, 1.2, 1.2)
            mnt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
            mnt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            # grooves darker: basecolor mix
            mx = mnt.nodes.new("ShaderNodeMixRGB")
            mx.blend_type = 'MULTIPLY'
            mx.inputs["Fac"].default_value = 0.0
            # fac driven by INVERTED mask (background dark, motif keeps wood color)
            inv = mnt.nodes.new("ShaderNodeInvert")
            mnt.links.new(tex.outputs["Color"], inv.inputs["Color"])
            mnt.links.new(inv.outputs["Color"], mx.inputs["Fac"])
            if wood_out is not None:
                mnt.links.new(wood_out, mx.inputs["Color1"])
            else:
                mx.inputs["Color1"].default_value = (0.35, 0.22, 0.12, 1)
            mx.inputs["Color2"].default_value = (0.10, 0.06, 0.035, 1)
            mnt.links.new(mx.outputs["Color"], base_in)
            # carved relief via bump
            bmp = mnt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = 0.65
            bmp.inputs["Distance"].default_value = 0.009
            mnt.links.new(tex.outputs["Color"], bmp.inputs["Height"])
            old_norm = pr.inputs["Normal"].links[0].from_socket if pr.inputs["Normal"].is_linked else None
            if old_norm is not None:
                # chain: old normal into bump
                mnt.links.new(old_norm, bmp.inputs["Normal"])
            mnt.links.new(bmp.outputs["Normal"], pr.inputs["Normal"])
            print("ORNAMENT applied to", ob.name, mmat.name)
else:
    print(f"MISSING {ORN} — set ORNAMENT; continuing WITHOUT the carved ornament")

# projector unit at the front-bottom of the cabinet (travels with CAB_ROOT)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
proj = bpy.context.object
proj.name = "Projector"
proj.scale = (0.06, 0.045, 0.05)
proj.parent = CAB_ROOT
proj.location = (0, -0.62, 0.28)          # local units -> world front-bottom
proj.data.materials.append(mat("proj_dark", (0.06, 0.05, 0.05), rough=0.4))
bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.02, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
lens = bpy.context.object
lens.name = "ProjectorLens"
lens.parent = CAB_ROOT
lens.location = (0, -0.7, 0.32)
lm = mat("lens", (0.2, 0.2, 0.25), rough=0.15, emit=(0.3, 0.9, 1.0), emit_str=4)
lens.data.materials.append(lm)
_pld = bpy.data.lights.new("proj_glow", 'POINT'); _pld.energy = 0; _pld.color = (0.3, 0.9, 1.0); _pld.shadow_soft_size = 0.02
proj_light = bpy.data.objects.new("proj_glow", _pld)
scene.collection.objects.link(proj_light)
proj_light.parent = CAB_ROOT
proj_light.location = (0, -0.75, 0.32)
pld = proj_light.data
pld.keyframe_insert(data_path="energy", frame=HOLO_START - 30)
pld.energy = 3.0
pld.keyframe_insert(data_path="energy", frame=HOLO_START)
pld.energy = 8.0
pld.keyframe_insert(data_path="energy", frame=HOLO_END)
print("PROJECTOR OK")

HOLO_W, HOLO_H = 0.34, 0.42
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
holo = bpy.context.object
holo.name = "HoloPlane"
holo.parent = CAB_ROOT
holo.scale = (1 / CAB_SCALE * HOLO_W / 0.42, 1 / CAB_SCALE, 1 / CAB_SCALE)  # world ~0.34 x 0.42
holo.rotation_euler = (math.radians(90), 0, 0)   # stand vertical; normal -> world +Y
holo.location = (0, -0.15, 0.92)                 # local units (parent-scaled) -> world z ~0.965
holo.data.materials.append(hm)
holo.visible_shadow = False
# keyframe: hidden until f=HOLO_START
holo.hide_render = True
holo.keyframe_insert(data_path="hide_render", frame=HOLO_START - 1)
holo.hide_render = False
holo.keyframe_insert(data_path="hide_render", frame=HOLO_START)
holo.hide_viewport = holo.hide_render

# cyan reactive light (child of cabinet)
def light(name, loc, energy, color, size=0.2):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy; ld.color = color; ld.shadow_soft_size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    scene.collection.objects.link(ob)
    return ob

holo_light = light("holo_light", (0, 0, 0), 0.0, (0.2, 0.85, 0.9), size=0.25)
holo_light.parent = CAB_ROOT
holo_light.location = (0, -0.2, 1.27)   # local units: world ~ (0, +0.05, 1.05)
# ramp energy over holo beat
holo_light.data.energy = 0
hld = holo_light.data
hld.keyframe_insert(data_path="energy", frame=HOLO_START)
hld.energy = 25.0
hld.keyframe_insert(data_path="energy", frame=HOLO_START + 60)
hld.energy = 5.0
hld.keyframe_insert(data_path="energy", frame=HOLO_END)

# warm restaurant lights
light("pendant", (0, 0, 2.2), 110, (1.0, 0.72, 0.45), size=0.4)
light("key_far", (-1.8, -1.4, 1.6), 40, (1.0, 0.6, 0.35), size=0.6)
light("fill_cam", (0.8, 1.8, 1.2), 30, (0.9, 0.75, 0.6), size=1.0)
# lantern bokeh
for i, (lx, ly) in enumerate([(-2.2, -2.6), (2.4, -2.4), (-2.6, 1.2), (2.7, 1.6)]):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.005, depth=0.75, location=(lx, ly, 2.27))
    c = bpy.context.object
    c.data.materials.append(LACQ)
    bpy.ops.mesh.primitive_cone_add(radius1=0.09, radius2=0.01, depth=0.08, location=(lx, ly, 1.95))
    sh = bpy.context.object
    sh.data.materials.append(mat(f"shade{i}", (0.22, 0.11, 0.05), rough=0.5))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(lx, ly, 1.9))
    b = bpy.context.object
    bm = mat(f"bulb{i}", (1, 0.85, 0.6), emit=(1, 0.75, 0.45), emit_str=40)
    b.data.materials.append(bm)

# ======== table props: beer glasses + plates ========
def glass(name, x, y):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.032, depth=0.13, location=(x, y, TABLE_H + 0.065))
    g = bpy.context.object
    gm = mat(name, (0.95, 0.75, 0.35), rough=0.15)
    b = gm.node_tree.nodes["Principled BSDF"]
    b.inputs["Alpha"].default_value = 0.55
    b.inputs["Emission Color"].default_value = (0.95, 0.65, 0.25, 1)
    b.inputs["Emission Strength"].default_value = 0.25
    g.data.materials.append(gm)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.02, location=(x, y, TABLE_H + 0.135))
    foam = bpy.context.object
    fm = mat(name + "_foam", (0.98, 0.95, 0.9), rough=0.8)
    foam.data.materials.append(fm)

def plate(name, x, y, r=0.09):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.015, location=(x, y, TABLE_H + 0.008))
    p = bpy.context.object
    p.data.materials.append(mat(name, (0.85, 0.8, 0.72), rough=0.35))

glass("beer1", -0.25, -0.08)
glass("beer2", 0.32, -0.02)
glass("beer3", -0.02, 0.16)
glass("beer4", 0.48, 0.14)
plate("plate1", -0.45, 0.18)
plate("plate2", 0.15, -0.22, r=0.075)
plate("plate3", 0.6, -0.1, r=0.07)

# weak warm ambient so nothing is pure black
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.03, 0.02, 0.015, 1)
bg.inputs["Strength"].default_value = 1.0

# ======== camera choreography ========
cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 40
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def cam_key(frame, loc, target, lens=40):
    t = Vector(target)
    d = t - Vector(loc)
    cam.location = loc
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert(data_path="location", frame=frame)
    cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    cam_data.lens = lens
    cam_data.keyframe_insert(data_path="lens", frame=frame)

# S1 wide: toast from high front-left; N guest faces camera, E/W in profile
cam_key(1, (-1.95, 2.05, 1.78), (-0.05, -0.3, 1.18), 33)
cam_key(119, (-1.75, 1.9, 1.7), (0.05, -0.25, 1.18), 33)
# S2 waitress places the cabinet: medium, following the box, heads in frame
cam_key(120, (2.55, 1.95, 1.68), (1.2, 0.4, 1.15), 38)
cam_key(176, (2.4, 1.8, 1.6), (0.3, 0.15, 1.15), 38)
cam_key(235, (2.3, 1.7, 1.55), (0.1, 0.1, 1.18), 38)
# S3 push-in toward the cabinet opening
cam_key(240, (1.6, 1.95, 1.55), (0.05, 0.05, 1.15), 42)
cam_key(335, (1.0, 1.7, 1.4), (0.02, 0.02, 1.12), 42)
# S4 hologram beat: slow drift, heads of N guest + profiles in frame
cam_key(336, (1.05, 1.75, 1.36), (0.0, 0.0, 1.1), 36)
cam_key(600, (0.66, 1.55, 1.32), (0.0, 0.0, 1.1), 36)
# S5 hold on the finished carving, gentle rise
cam_key(604, (0.62, 1.5, 1.3), (0.0, 0.0, 1.12), 44)
cam_key(864, (0.45, 1.4, 1.3), (0.0, 0.0, 1.14), 50)


# label pass (RA_LABELS=1): colored cube above each head for identity QA
import os as _os
if _os.environ.get("RA_LABELS") == "1":
    _cols = {"man_left": (1, 0.1, 0.1), "woman_left": (0.1, 1, 0.1),
             "woman_right": (0.2, 0.2, 1), "man_right": (1, 1, 0.1),
             "waitress": (1, 0.1, 1)}
    for _nm, _o in CHAR_OBJS.items():
        _head = _o.pose.bones.get("CC_Base_Head")
        _mw = _o.matrix_world @ (_head.matrix if _head else _o.matrix_world)
        bpy.ops.mesh.primitive_cube_add(size=0.16, location=_mw.translation + type(_mw.translation)((0, 0, 0.18)))
        _c = bpy.context.object
        _m = bpy.data.materials.new(f"lbl_{_nm}")
        _m.use_nodes = True
        _e = _m.node_tree.nodes["Principled BSDF"]
        _e.inputs["Emission Color"].default_value = (*_cols[_nm], 1)
        _e.inputs["Emission Strength"].default_value = 25
        _c.data.materials.append(_m)

# ======== character animation (ActorCore CC_Base bones) ========
# axes verified by probe: Upperarm +X = arm forward; +Z = out to side (L);
# Forearm +X = elbow bend forward; Head +Y = yaw toward group(+X for man_left);
# Head +X = nod down; -X = look up; Spine01 same family.

def kb(arm, bone, axis, frames_values):
    """frames_values: list of (frame, degrees)."""
    p = arm.pose.bones.get(bone)
    if p is None:
        print("NOBONE", arm.name, bone)
        return
    for f, deg in frames_values:
        e = list(p.rotation_euler)
        e[axis] = math.radians(deg)
        p.rotation_euler = e
        p.keyframe_insert(data_path="rotation_euler", frame=f)

def idle(arm, f0, f1, phase=0.0, amp=1.5):
    """subtle living sway on ROLL channels only (z), beats own x/y."""
    frames = list(range(f0, f1 + 1, 12))
    kb(arm, "CC_Base_Spine01", 2, [(f, amp * math.sin((f / 24.0) * 1.7 + phase)) for f in frames])
    kb(arm, "CC_Base_Head", 2, [(f, amp * 0.8 * math.sin((f / 24.0) * 1.3 + phase + 1.0)) for f in frames])

# --- idle for everyone across the whole film (phase-offset) ---
for i, (name, arm) in enumerate(CHAR_OBJS.items()):
    idle(arm, 1, 864, phase=i * 0.9, amp=1.6)

# --- S1 toast: man_left raises RIGHT arm up-out, woman_right raises LEFT arm up-out ---
ml = CHAR_OBJS["man_left"]; wr = CHAR_OBJS["woman_right"]
kb(ml, "CC_Base_R_Upperarm", 0, [(28, 0), (52, 150), (74, 154), (100, 150), (112, 0)])
kb(ml, "CC_Base_R_Upperarm", 2, [(28, 0), (52, -30), (100, -28), (112, 0)])   # out to his right
kb(ml, "CC_Base_R_Forearm", 0, [(28, 0), (52, 75), (74, 78), (100, 75), (112, 0)])
kb(ml, "CC_Base_Head", 1, [(20, 0), (40, 24), (80, 22), (100, 0)])            # turn to woman_right
kb(wr, "CC_Base_L_Upperarm", 2, [(32, 0), (56, 145), (78, 148), (104, 143), (116, 0)])
kb(wr, "CC_Base_L_Upperarm", 0, [(32, 0), (56, -25), (104, -23), (116, 0)])   # out to her left (X-)
kb(wr, "CC_Base_L_Forearm", 2, [(32, 0), (56, 70), (78, 74), (104, 70), (116, 0)])
kb(wr, "CC_Base_Head", 1, [(24, 0), (44, -22), (84, -20), (104, 0)])          # turn to man_left
kb(CHAR_OBJS["woman_left"], "CC_Base_Head", 1, [(30, 0), (50, 14), (95, 12), (115, 0)])
kb(CHAR_OBJS["man_right"], "CC_Base_Head", 1, [(30, 0), (50, -14), (95, -12), (115, 0)])

# --- S2: waitress presents/places the cabinet (lands f176) ---
ws = CHAR_OBJS["waitress"]
kb(ws, "CC_Base_L_Upperarm", 0, [(120, 0), (136, 70), (176, 64), (196, 0)])
kb(ws, "CC_Base_L_Forearm", 0, [(120, 0), (136, 20), (176, 18), (196, 0)])
kb(ws, "CC_Base_R_Upperarm", 0, [(120, 0), (136, 70), (176, 64), (196, 0)])
kb(ws, "CC_Base_R_Forearm", 0, [(120, 0), (136, 20), (176, 18), (196, 0)])
kb(ws, "CC_Base_Spine01", 0, [(120, 0), (150, 7), (176, 6), (200, 0)])  # polite bow-forward
# guests watch the box travel
for nm, yaw in [("man_left", 16), ("woman_left", 10), ("woman_right", -12), ("man_right", -18)]:
    a = CHAR_OBJS[nm]
    kb(a, "CC_Base_Head", 1, [(145, 0), (168, yaw), (196, yaw * 0.7), (230, yaw * 0.4)])

# --- S3: lean in + woman_right points at the cabinet, quiet ---
for nm in ("man_left", "woman_left", "woman_right", "man_right"):
    a = CHAR_OBJS[nm]
    kb(a, "CC_Base_Spine01", 0, [(245, 0), (280, 5.5), (335, 6.5), (500, 5), (864, 4)])
    kb(a, "CC_Base_Head", 0, [(250, 0), (300, 8), (360, 10), (700, 9), (864, 8)])  # nod down to box
kb(wr, "CC_Base_L_Upperarm", 2, [(255, 0), (272, 78), (320, 80), (345, 0)])
kb(wr, "CC_Base_L_Forearm", 2, [(255, 0), (272, 14), (320, 16), (345, 0)])

# --- S4/S5: waitress steps back slightly (weight shift), guests mesmerized ---
kb(ws, "CC_Base_Spine01", 0, [(205, 6), (240, 0), (864, 0)])

print("ANIM OK")

if MODE == "axprobe":
    ml = CHAR_OBJS["man_left"]
    for side in ("R", "L"):
        up = ml.pose.bones.get(f"CC_Base_{side}_Upperarm")
        hand = ml.pose.bones.get(f"CC_Base_{side}_Hand")
        for rot in [(90,0,0), (-90,0,0), (0,0,90), (0,0,-90), (0,0,0)]:
            scene.frame_set(10)
            up.rotation_euler = tuple(math.radians(a) for a in rot)
            bpy.context.view_layer.update()
            w_up = ml.matrix_world @ up.matrix
            w_hand = ml.matrix_world @ hand.matrix
            d = w_hand.translation - w_up.translation
            print(f"AX {side} rot={rot} delta=({d.x:+.2f},{d.y:+.2f},{d.z:+.2f}) len={d.length:.2f}")
            up.rotation_euler = (0, 0, 0)
    sys.exit(0)

if MODE == "probe":
    cam = bpy.data.objects["cam"]
    cam.location = (-1.3, 1.9, 1.7)
    d = cam.data
    d.lens = 40
    tgt = (0.3, -0.5, 1.2)
    dirv = (tgt[0] - cam.location[0], tgt[1] - cam.location[1], tgt[2] - cam.location[2])
    import mathutils
    cam.rotation_euler = mathutils.Vector(dirv).to_track_quat('-Z', 'Y').to_euler()
    cam_data = d
    ml = CHAR_OBJS["man_left"]; wr = CHAR_OBJS["woman_right"]
    probe_dir = os.path.dirname(OUT) or "."
    tests = [(ml, "CC_Base_R_Upperarm", (90, 0, 0)), (ml, "CC_Base_R_Upperarm", (-90, 0, 0)),
             (ml, "CC_Base_R_Upperarm", (0, 0, 90)), (ml, "CC_Base_R_Upperarm", (0, 0, -90)),
             (ml, "CC_Base_R_Upperarm", (118, 0, -28)), (wr, "CC_Base_L_Upperarm", (90, 0, 0)),
             (wr, "CC_Base_L_Upperarm", (-90, 0, 0)), (wr, "CC_Base_L_Upperarm", (116, 0, 26))]
    for i, (o, bn, rot) in enumerate(tests):
        pb = o.pose.bones.get(bn)
        scene.frame_set(10)   # before any arm keys, so the fcurve can't override the probe pose
        pb.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.render.filepath = os.path.join(probe_dir, f"pose_{i}.png")
        bpy.ops.render.render(write_still=True)
        pb.rotation_euler = (0, 0, 0)
        print("PROBE", i, bn, rot)
    sys.exit(0)

# ======== render ========
scene.render.resolution_x = W
scene.render.resolution_y = H
scene.render.resolution_percentage = 100
scene.eevee.taa_render_samples = SAMPLES
try:
    scene.eevee.use_taa_reprojection = True
except Exception:
    pass
scene.view_settings.view_transform = 'Filmic' if 'Filmic' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
scene.view_settings.look = 'Medium Contrast'
scene.view_settings.exposure = 0.7

if MODE == "range":
    RANGE_DIR = _env("RANGE_DIR", os.path.join(OUT_DIR, "scene_frames"))
    os.makedirs(RANGE_DIR, exist_ok=True)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = os.path.join(RANGE_DIR, "f_")
    for f in range(F0, F1 + 1):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(RANGE_DIR, f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", f)
    print("RANGE_DIR", RANGE_DIR)
else:
    scene.frame_set(F0)
    scene.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("WROTE", OUT)
print("DONE")
