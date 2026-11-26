"""Full 3D restaurant scene (optional track) — Blender headless.

Copied verbatim from the pilot session's build_full_scene.py (2026-11-26, final
iteration). Builds the standing-bar restaurant world (5 rigged ActorCore guests +
waitress imported from repo assets, the Rodin cabinet the waitress carries to the
table, warm lights, lantern bokeh), animates the toast / box presentation / lean-in
beats on the ActorCore rig, and mounts the sampled hologram sequence
(holo/sample_holo_seq.sh -> /tmp/holo_seq/h%03d.png) as an emissive plane inside
the cabinet, revealed at frame 336 (t=14 s) and held to 864 (t=36 s).

This is the OPTIONAL full-3D track. The film that shipped
(assets/videos/full_scene_EN/JP.mp4) was assembled by ../assemble.sh from the
PixVerse reference shots + keyed hologram + carve finale instead. This script is
the prepared replacement that stages the same beat structure with the real 3D cast
(use it when the PixVerse i2v shots are regenerated or replaced by renders).

Usage (Blender headless):
  $BLENDER_BIN -b -P scene/build_full_scene.py -- <OUT.png> still <F> <F> <W> <H> <SAMPLES>
  $BLENDER_BIN -b -P scene/build_full_scene.py -- <unused> probe <F> <F> <W> <H> <SAMPLES>   # pose probe stills
  $BLENDER_BIN -b -P scene/build_full_scene.py -- <unused> range <F0> <F1> <W> <H> <SAMPLES> # frame range

Env overrides:
  MODELS_DIR    character/cabinet GLB dir (default: <repo>/assets/models)
  HOLO_SEQ_DIR  sampled holo frames dir  (default: /tmp/holo_seq)
  RENDER_DIR    output dir for 'range'   (default: $OUT_DIR/scene_frames)
  OUT_DIR / REPO_DIR / PIPELINE_DIR     as elsewhere in pipeline/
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

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = _env("PIPELINE_DIR", os.path.dirname(HERE))
REPO_DIR = _env("REPO_DIR", os.path.dirname(PIPELINE_DIR))
OUT_DIR = _env("OUT_DIR", os.path.join(REPO_DIR, "build"))
ROOT = _env("MODELS_DIR", os.path.join(REPO_DIR, "assets", "models"))
HOLO_SEQ_DIR = _env("HOLO_SEQ_DIR", "/tmp/holo_seq")
RENDER_DIR = _env("RENDER_DIR", os.path.join(OUT_DIR, "scene_frames"))

CHARS = {
    "man_left":   f"{ROOT}/character_guest_man_left.glb",
    "woman_left": f"{ROOT}/character_guest_woman_left.glb",
    "woman_right": f"{ROOT}/character_guest_woman_right.glb",
    "man_right":  f"{ROOT}/character_guest_man_right.glb",
    "waitress":   f"{ROOT}/character_waitress.glb",
}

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
WALL = mat("wall", (0.19, 0.13, 0.09), rough=0.9)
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
    "man_left":    (-0.95, -0.05, 0.0, 94),    # x, y, z, rot_z_deg — guests flank the table
    "woman_left":  (-0.50, -0.75, 0.0, 147),
    "woman_right": (0.50, -0.75, 0.0, 213),
    "man_right":   (0.95, -0.05, 0.0, 266),
    "waitress":    (1.35, 0.55, 0.0, 249),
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
cab_obs = import_glb(f"{ROOT}/cabinet_wood.glb")
cab_meshes = [o for o in cab_obs if o.type == 'MESH']
CAB_ROOT = bpy.data.objects.new("cabinet_root", None)
CAB_ROOT.rotation_mode = 'XYZ'
scene.collection.objects.link(CAB_ROOT)
for o in cab_obs:
    if o.parent is None:
        o.parent = CAB_ROOT
CAB_SCALE = 0.245
CAB_ROOT.scale = (CAB_SCALE, CAB_SCALE, CAB_SCALE)
CAB_START = (1.2, 0.35, 1.00)       # in the waitress's hands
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
holo_img = None
if n_seq:
    holo_img = bpy.data.images.load(f"{HOLO_SEQ_DIR}/h001.png")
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
mapr.inputs["From Min"].default_value = 0.05
mapr.inputs["From Max"].default_value = 0.75
mapr.inputs["To Min"].default_value = 0.0
mapr.inputs["To Max"].default_value = 1.0
mapr.clamp = True
nt.links.new(bw.outputs["Val"], mapr.inputs["Value"])
nt.links.new(mapr.outputs["Result"], mix.inputs["Fac"])
nt.links.new(transp.outputs[0], mix.inputs[1])
nt.links.new(em.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], outn.inputs["Surface"])
em.inputs["Color"].default_value = (0.15, 0.9, 1.0, 1)
em.inputs["Strength"].default_value = 2.5
hm.blend_method = 'BLEND' if hasattr(hm, "blend_method") else hm.blend_method

HOLO_W, HOLO_H = 0.30, 0.38
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
holo = bpy.context.object
holo.name = "HoloPlane"
holo.scale = (HOLO_W, HOLO_H, 1)
holo.rotation_euler = (0, 0, math.radians(-90))
holo.parent = CAB_ROOT
holo.location = (0, -0.02, 0.30)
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
holo_light.location = (0, 0.3, 0.45)
# ramp energy over holo beat
holo_light.data.energy = 0
hld = holo_light.data
hld.keyframe_insert(data_path="energy", frame=HOLO_START)
hld.energy = 6.0
hld.keyframe_insert(data_path="energy", frame=HOLO_START + 60)
hld.energy = 5.0
hld.keyframe_insert(data_path="energy", frame=HOLO_END)

# warm restaurant lights
light("pendant", (0, 0, 2.2), 60, (1.0, 0.72, 0.45), size=0.4)
light("key_far", (-1.8, -1.4, 1.6), 25, (1.0, 0.6, 0.35), size=0.6)
light("fill_cam", (0.8, 1.8, 1.2), 18, (0.9, 0.75, 0.6), size=1.0)
# lantern bokeh
for i, (lx, ly) in enumerate([(-2.2, -2.6), (2.4, -2.4), (-2.6, 1.2), (2.7, 1.6)]):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(lx, ly, 1.9))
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

# S1 wide: group toast from high front-left
cam_key(1, (-1.95, 1.95, 1.72), (-0.1, -0.35, 1.15), 33)
cam_key(119, (-1.75, 1.8, 1.65), (0.0, -0.3, 1.15), 33)
# S2 waitress places the cabinet: medium, following the box, heads in frame
cam_key(120, (2.45, 1.85, 1.62), (1.2, 0.35, 1.12), 38)
cam_key(176, (2.3, 1.7, 1.55), (0.3, 0.1, 1.12), 38)
cam_key(235, (2.2, 1.6, 1.5), (0.1, 0.05, 1.15), 38)
# S3 push-in toward the cabinet opening
cam_key(240, (1.5, 1.85, 1.5), (0.05, 0.05, 1.12), 42)
cam_key(335, (0.85, 1.6, 1.4), (0.02, 0.02, 1.1), 42)
# S4 hologram beat: slow drift closer, guests flank in profile
cam_key(336, (0.85, 1.6, 1.4), (0.0, 0.0, 1.1), 48)
cam_key(600, (0.5, 1.42, 1.32), (0.0, 0.0, 1.1), 48)
# S5 hold on the finished carving
cam_key(604, (0.5, 1.42, 1.32), (0.0, 0.0, 1.1), 48)
cam_key(864, (0.38, 1.32, 1.28), (0.0, 0.0, 1.12), 54)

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

# --- S1 toast: man_left raises RIGHT arm, woman_right raises LEFT arm ---
ml = CHAR_OBJS["man_left"]; wr = CHAR_OBJS["woman_right"]
kb(ml, "CC_Base_R_Upperarm", 0, [(28, 0), (52, 78), (74, 82), (100, 78), (112, 0)])
kb(ml, "CC_Base_R_Forearm", 0, [(28, 0), (52, 28), (74, 34), (100, 28), (112, 0)])
kb(ml, "CC_Base_Head", 1, [(20, 0), (40, 24), (80, 22), (100, 0)])     # turn to woman_right
kb(wr, "CC_Base_L_Upperarm", 0, [(32, 0), (56, 74), (78, 78), (104, 72), (116, 0)])
kb(wr, "CC_Base_L_Forearm", 0, [(32, 0), (56, 26), (78, 32), (104, 26), (116, 0)])
kb(wr, "CC_Base_Head", 1, [(24, 0), (44, -22), (84, -20), (104, 0)])   # turn to man_left
kb(CHAR_OBJS["woman_left"], "CC_Base_Head", 1, [(30, 0), (50, 14), (95, 12), (115, 0)])
kb(CHAR_OBJS["man_right"], "CC_Base_Head", 1, [(30, 0), (50, -14), (95, -12), (115, 0)])

# --- S2: waitress presents/places the cabinet ---
ws = CHAR_OBJS["waitress"]
kb(ws, "CC_Base_L_Upperarm", 0, [(120, 0), (138, 72), (198, 66), (214, 0)])
kb(ws, "CC_Base_L_Forearm", 0, [(120, 0), (138, 20), (198, 18), (214, 0)])
kb(ws, "CC_Base_R_Upperarm", 0, [(120, 0), (138, 72), (198, 66), (214, 0)])
kb(ws, "CC_Base_R_Forearm", 0, [(120, 0), (138, 20), (198, 18), (214, 0)])
kb(ws, "CC_Base_Spine01", 0, [(120, 0), (150, 7), (198, 6), (216, 0)])  # polite bow-forward
# guests watch the box travel
for nm, yaw in [("man_left", 18), ("woman_left", 10), ("woman_right", -12), ("man_right", -20)]:
    a = CHAR_OBJS[nm]
    kb(a, "CC_Base_Head", 1, [(150, 0), (175, yaw), (205, yaw * 0.7), (235, yaw * 0.4)])

# --- S3: lean in, quiet ---
for nm in ("man_left", "woman_left", "woman_right", "man_right"):
    a = CHAR_OBJS[nm]
    kb(a, "CC_Base_Spine01", 0, [(245, 0), (280, 5.5), (335, 6.5), (500, 5), (864, 4)])
    kb(a, "CC_Base_Head", 0, [(250, 0), (300, 8), (360, 10), (700, 9), (864, 8)])  # nod down to box

# --- S4/S5: waitress steps back slightly (weight shift), guests mesmerized ---
kb(ws, "CC_Base_Spine01", 0, [(220, 6), (240, 0), (864, 0)])

print("ANIM OK")

if MODE == "probe":
    arm = CHAR_OBJS["man_left"]
    tests = [("CC_Base_Head", (0, 60, 0)), ("CC_Base_Head", (60, 0, 0)),
             ("CC_Base_R_Upperarm", (90, 0, 0)), ("CC_Base_R_Upperarm", (-90, 0, 0))]
    for i, (bn, rot) in enumerate(tests):
        p = arm.pose.bones.get(bn)
        p.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.frame_set(100)
        scene.render.filepath = f"/tmp/pose_{i}.png"
        bpy.ops.render.render(write_still=True)
        p.rotation_euler = (0, 0, 0)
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

if MODE == "range":
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = f"{RENDER_DIR}/f_"
    os.makedirs(RENDER_DIR, exist_ok=True)
    for f in range(F0, F1 + 1):
        scene.frame_set(f)
        scene.render.filepath = f"{RENDER_DIR}/f_{f:04d}.png"
        bpy.ops.render.render(write_still=True)
        print("RENDERED", f)
else:
    scene.frame_set(F0)
    scene.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("WROTE", OUT)
print("DONE")
