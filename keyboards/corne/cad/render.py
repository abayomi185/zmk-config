"""Blender renders of the case. Run after case.py:

  /Applications/Blender.app/Contents/MacOS/Blender -b -P render.py [-- shot ...]
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).parent
OUT = HERE / "renders"; OUT.mkdir(exist_ok=True)

ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

MATS = {  # colour, roughness
    "shell": ((0.72, 0.70, 0.65), 0.5),
    "floor": ((0.05, 0.055, 0.06), 0.5),
    "pcb": ((0.02, 0.16, 0.07), 0.45),
    "caps": ((0.045, 0.05, 0.06), 0.8),
    "magnets": ((0.75, 0.16, 0.03), 0.35),
    "stick": ((0.6, 0.01, 0.01), 0.6),
    "misc": ((0.08, 0.10, 0.16), 0.4),
    "glass": ((0.002, 0.002, 0.003), 0.08),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"; prefs.get_devices()
        for d in prefs.devices: d.use = True
        s.cycles.device = "GPU"
    except Exception:
        pass
    s.cycles.samples = 48; s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = 1600, 1000
    s.render.film_transparent = False
    s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 85
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.86, 0.87, 0.85, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    return s


def mat(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    col, rough = MATS[name]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    return m


def load(path, name, dz=0.0):
    bpy.ops.wm.stl_import(filepath=str(path))
    o = bpy.context.selected_objects[0]
    o.data.materials.append(mat(name)); o.location.z += dz
    bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    return o


def add_half(side, dx=0.0, explode=0.0, sec=False, lift=0.0):
    objs = []
    m, p = HERE / "models", HERE / ".preview"
    f = (lambda n: p / f"{side}_sec_{n}.stl") if sec else \
        (lambda n: (m if n in ("shell", "floor") else p) / f"{side}_{n}.stl")
    objs.append(load(f("shell"), "shell", explode * 2))
    objs.append(load(f("floor"), "floor"))
    objs.append(load(f("pcb"), "pcb", explode))
    objs.append(load(f("caps"), "caps", explode * 3))
    objs.append(load(f("misc"), "misc", explode))
    objs.append(load(f("magnets"), "magnets", explode * 2 + lift))
    if side == "right":
        objs.append(load(f("stick"), "stick", explode * 3))
    else:
        objs.append(load(f("glass"), "glass", explode))
    # centre on origin
    lo = Vector((min(o.bound_box[i][0] + o.location.x for o in objs[:1] for i in range(8)),
                 min(o.bound_box[i][1] + o.location.y for o in objs[:1] for i in range(8)), 0))
    hi = Vector((max(o.bound_box[i][0] + o.location.x for o in objs[:1] for i in range(8)),
                 max(o.bound_box[i][1] + o.location.y for o in objs[:1] for i in range(8)), 0))
    c = (lo + hi) / 2
    for o in objs:
        o.location.x += dx - c.x; o.location.y -= c.y
    return objs, c


def lights_and_floor(ground=True):
    for loc, e, size in (((-220, 160, 260), 2.4e6, 140), ((260, -120, 220), 0.5e6, 300), ((0, -320, 90), 0.25e6, 240)):
        l = bpy.data.lights.new("a", "AREA"); l.energy = e; l.size = size
        o = bpy.data.objects.new("a", l); o.location = loc
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(o)
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -11.15))
        g = bpy.context.object; g.is_shadow_catcher = True


def shoot(name, az, el, dist, lens=70, target=(0, 0, 0), ortho=None):
    if ONLY and name not in ONLY:
        return
    s = bpy.context.scene
    cd = bpy.data.cameras.new("c"); cd.lens = lens; cd.clip_end = 10000
    if ortho:
        cd.type = "ORTHO"; cd.ortho_scale = ortho
    cam = bpy.data.objects.new("c", cd); bpy.context.collection.objects.link(cam)
    a, e = math.radians(az), math.radians(el)
    t = Vector(target)
    cam.location = t + Vector((dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), dist * math.sin(e)))
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.camera = cam
    s.render.filepath = str(OUT / f"{name}.jpg")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)


stack = json.loads((HERE / ".preview" / "stack.json").read_text())
tx, ty = stack["tp"]


def stacked(gap, sec=False):
    reset()
    _, c = add_half("right", sec=sec)
    upper, _ = add_half("left", sec=sec)
    for o in upper:
        o.rotation_euler.y = math.pi
        o.location = (-c.x, -c.y, 2 * stack["m"] + gap)
    lights_and_floor(ground=False)
    return c


mx, my = stack["mag"]
reset()
for part in ("shell", "magnets"):
    load(HERE / ".preview" / f"mag_{part}.stl", part)
lights_and_floor(ground=False)
shoot("magnet_section", 90, 0, 80, target=(mx, -my, stack["m"] - 2), ortho=16)

reset(); _, c = add_half("left"); lights_and_floor()
shoot("usb", 160, 26, 100, target=(179 - c.x, -66 - c.y, 3), ortho=51)
shoot("thumb", 20, 50, 200, target=(148 - c.x, -126 - c.y, 4), ortho=105)

c = stacked(0, sec=True)
shoot("stack_section", 0, 0, 180, target=(-tx - c.x, -ty - c.y, stack["m"]), ortho=45)
stacked(32)
shoot("stack_exploded", -32, 13, 520, target=(0, 0, stack["m"] + 16))

# az: 0 = from the front (thumb side), 90 = from the right, 180 = from the back (USB side)
for side in ("left", "right"):
    inner_az = 90 if side == "left" else -90  # controller side
    reset(); add_half(side); lights_and_floor()
    shoot(f"{side}_hero", -30 if side == "left" else 30, 32, 420)
    shoot(f"{side}_back", 180 + (25 if side == "left" else -25), 22, 420)
    shoot(f"{side}_front", 0, 6, 420)
    shoot(f"{side}_top", 0, 90, 420, ortho=188)
    shoot(f"{side}_hump", inner_az + (-35 if side == "left" else 35), 35, 200, target=(50 if side == "left" else -50, 0, 6))
    reset(); add_half(side); lights_and_floor(ground=False)
    shoot(f"{side}_bottom", 20, -45, 420)
    reset(); add_half(side, explode=14); lights_and_floor()
    shoot(f"{side}_exploded", -30 if side == "left" else 30, 25, 520)
    # section through the OLED / TrackPoint (ky = KiCad y of its centre)
    reset(); objs, c = add_half(side, sec=True); lights_and_floor()
    hx = (1 if side == "left" else -1) * 58
    shoot(f"{side}_section", 15 if side == "left" else -15, 10, 170, target=(hx, -ty - c.y, 2))

reset(); add_half("left", dx=-85); add_half("right", dx=85); lights_and_floor()
shoot("pair", 0, 38, 710)

# the hidden discs, lifted out to show where they sit
reset(); add_half("left", dx=-76, lift=3); add_half("right", dx=76, lift=3); lights_and_floor()
shoot("magnets", 0, 90, 710, ortho=310)
