"""
Chicken Copter: an N64-style low-poly chicken strapped under a quadcopter.

How to use: in Blender, open the Scripting workspace, click New, paste this
whole file, then press Run Script (Alt+P). It builds everything in a
collection called "ChickenCopter"; running it again replaces that collection
and touches nothing else in your scene.

Blender's front view looks along +Y, so the model faces -Y.
Works in Blender 4.x and 5.x.
"""
import bpy
import math

COL_NAME = "ChickenCopter"
# N64 colours were bright and flat. Blender's default view transform (AgX or
# Filmic) washes them out, so switch the scene to Standard. Set to False to
# leave your colour settings alone.
PUNCHY_COLORS = True
# Zoom every 3D view to the model, switch to Material Preview and press Play.
SHOW_IT = True

# ---------------------------------------------------------------- setup
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

old = bpy.data.collections.get(COL_NAME)
if old:
    for ob in list(old.all_objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(old)

col = bpy.data.collections.new(COL_NAME)
bpy.context.scene.collection.children.link(col)
vl = bpy.context.view_layer
vl.active_layer_collection = vl.layer_collection.children[COL_NAME]


# ---------------------------------------------------------------- textures
def pixel_image(name, rows, palette):
    """Build a tiny image from text rows; each character is a palette key."""
    h, w = len(rows), len(rows[0])
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=False)
    if img.size[0] != w or img.size[1] != h:
        img.scale(w, h)
    px = []
    for row in reversed(rows):  # Blender images start at the bottom row
        for ch in row:
            px.extend(palette[ch])
    img.pixels[:] = px
    img.pack()
    return img


def rgb(h, a=1.0):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [a]


FEATHERS = pixel_image("N64_Feathers", [
    "wwwwwwwwwwwwwwww",
    "wwwwgwwwwwwwgwww",
    "wwwgwgwwwwwgwgww",
    "wwgwwwgwwwgwwwgw",
    "wwwwwwwwwwwwwwww",
    "gwwwwwwwgwwwwwww",
    "wgwwwwwgwgwwwwwg",
    "wwgwwwgwwwgwwwgw",
    "wwwwwwwwwwwwwwww",
    "wwwwgwwwwwwwgwww",
    "wwwgwgwwwwwgwgww",
    "wwgwwwgwwwgwwwgw",
    "wwwwwwwwwwwwwwww",
    "gwwwwwwwgwwwwwww",
    "wgwwwwwgwgwwwwwg",
    "wwgwwwgwwwgwwwgw",
], {'w': rgb('#fbf7ec'), 'g': rgb('#d9d0bd')})

PANEL = pixel_image("N64_Panel", [
    "dddddddddddddddd",
    "drllllllllllllrd",
    "dlllllllllllllld",
    "dllyyyyyyyyyylld",
    "dllyykkyykkyylld",
    "dllyykkyykkyylld",
    "dllyyyyyyyyyylld",
    "dlllllllllllllld",
    "dlllllllllllllld",
    "dllkkkkkkkkkklld",
    "dllkllllllllklld",
    "dllkkkkkkkkkklld",
    "dlllllllllllllld",
    "dlllllllllllllld",
    "drllllllllllllrd",
    "dddddddddddddddd",
], {'d': rgb('#22262e'), 'l': rgb('#3b414d'), 'r': rgb('#9aa3b2'),
    'y': rgb('#f2c230'), 'k': rgb('#14161b')})


# ---------------------------------------------------------------- materials
def material(name, color, image=None, rough=0.9, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = rgb(color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.0
    if emit and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgb(color)
        bsdf.inputs["Emission Strength"].default_value = emit
    if image:
        tex = nt.nodes.get("Pixels") or nt.nodes.new("ShaderNodeTexImage")
        tex.name = "Pixels"
        tex.image = image
        tex.interpolation = 'Closest'  # crunchy N64-era texels
        tex.location = (-350, 250)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    m.diffuse_color = rgb(color)  # solid-view colour
    return m


M = {
    'feather': material("Chicken_Feathers", '#fbf7ec', FEATHERS),
    'red': material("Chicken_Comb", '#d92b25'),
    'beak': material("Chicken_Beak", '#f6a21a'),
    'eye': material("Chicken_EyeWhite", '#ffffff'),
    'pupil': material("Chicken_Pupil", '#111111', rough=0.3),
    'leather': material("Harness_Leather", '#6b3f1f'),
    'brass': material("Harness_Brass", '#e0b030', rough=0.4),
    'cap': material("Aviator_Cap", '#8a5a2b', rough=0.8),
    'fleece': material("Aviator_Fleece", '#f3ead6'),
    'glass': material("Goggle_Glass", '#7fd4ff', rough=0.2, emit=0.3),
    'panel': material("Copter_Panel", '#3b414d', PANEL),
    'frame': material("Copter_Frame", '#2a2e36'),
    'shell': material("Copter_Shell", '#e8412c', rough=0.5),
    'guard': material("Copter_Guard", '#f2c230', rough=0.6),
    'blade': material("Copter_Blade", '#1a1c20', rough=0.5),
    'led_g': material("LED_Green", '#3dff6a', emit=4.0),
    'led_r': material("LED_Red", '#ff3030', emit=4.0),
}


# ---------------------------------------------------------------- helpers
def attach(ob, parent):
    """Parent without moving: every location in this script is world space."""
    if parent:
        vl.update()
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()


def finish(ob, name, mat, parent, smooth):
    ob.name = name
    ob.data.name = name
    ob.data.materials.append(mat)
    attach(ob, parent)
    if smooth:
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.object.shade_flat()
    return ob


def sphere(name, loc, radius, scale=(1, 1, 1), mat=None, parent=None,
           seg=10, rings=7, smooth=True, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings,
                                         radius=radius, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = scale
    return finish(ob, name, mat, parent, smooth)


def box(name, loc, size, mat, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = size
    return finish(ob, name, mat, parent, False)


def cyl(name, loc, radius, depth, mat, parent=None, verts=8, rot=(0, 0, 0),
        smooth=False, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius,
                                            depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=r2,
                                        depth=depth, location=loc, rotation=rot)
    return finish(bpy.context.active_object, name, mat, parent, smooth)


def cone(name, loc, radius, depth, mat, parent=None, verts=4, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=0,
                                    depth=depth, location=loc, rotation=rot)
    return finish(bpy.context.active_object, name, mat, parent, False)


def torus(name, loc, major, minor, mat, parent=None, rot=(0, 0, 0),
          scale=(1, 1, 1), seg=12, mseg=4, smooth=False):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=seg, minor_segments=mseg,
                                     location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = scale
    return finish(ob, name, mat, parent, smooth)


def cut_below(ob, z):
    """Delete a mesh's vertices below local height z (makes a dome)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < z], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()


def empty(name, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.15
    ob.location = loc
    col.objects.link(ob)
    attach(ob, parent)
    return ob


def drive(ob, path, index, expr):
    fc = ob.driver_add(path, index)
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = expr


R90 = math.pi / 2

# ---------------------------------------------------------------- copter
rig = empty("ChickenCopter", (0, 0, 0))
copter = empty("Copter", (0, 0, 0.52), rig)

box("Copter_Plate", (0, 0, 0.52), (0.46, 0.58, 0.1), M['panel'], copter)
shell = sphere("Copter_Shell", (0, 0.02, 0.57), 0.26, (1, 1.25, 0.55),
               M['shell'], copter, seg=8, rings=5, smooth=False)
sphere("Copter_Camera", (0, -0.3, 0.5), 0.06, mat=M['pupil'], parent=copter,
       seg=8, rings=5)
sphere("Copter_Lens", (0, -0.345, 0.5), 0.035, mat=M['glass'], parent=copter,
       seg=6, rings=4)

MOTORS = [(0.56, -0.56), (-0.56, -0.56), (0.56, 0.56), (-0.56, 0.56)]
for i, (x, y) in enumerate(MOTORS):
    ang = math.atan2(y, x)
    length = math.hypot(x, y) - 0.12
    mid = (x * 0.5 + 0.06 * math.cos(ang), y * 0.5 + 0.06 * math.sin(ang), 0.52)
    box(f"Copter_Arm.{i}", mid, (length, 0.07, 0.05), M['frame'], copter,
        rot=(0, 0, ang))
    cyl(f"Copter_Motor.{i}", (x, y, 0.56), 0.065, 0.12, M['frame'], copter)
    torus(f"Copter_Guard.{i}", (x, y, 0.6), 0.29, 0.022, M['guard'], copter)
    # little struts holding each guard
    for k in range(3):
        a = k * 2 * math.pi / 3 + ang
        box(f"Copter_GuardStrut.{i}.{k}",
            (x + math.cos(a) * 0.17, y + math.sin(a) * 0.17, 0.58),
            (0.26, 0.025, 0.02), M['frame'], copter, rot=(0, 0, a))
    hub = empty(f"Prop.{i}", (x, y, 0.64), copter)
    box(f"Prop_Blade.{i}", (x, y, 0.64), (0.5, 0.055, 0.012), M['blade'], hub,
        rot=(0.12, 0, 0))
    cyl(f"Prop_Cap.{i}", (x, y, 0.655), 0.03, 0.03, M['guard'], hub, verts=6)
    # opposite corners spin opposite ways, like a real quad
    spin = 1.1 if i in (0, 3) else -1.1
    drive(hub, "rotation_euler", 2, f"frame*{spin}")
    led = M['led_g'] if y < 0 else M['led_r']
    sphere(f"Copter_LED.{i}", (x, y, 0.49), 0.03, mat=led, parent=copter,
           seg=6, rings=4)

# ---------------------------------------------------------------- chicken
chick = empty("Chicken", (0, 0, 0.12), rig)

sphere("Chicken_Body", (0, 0, 0.12), 0.32, (0.9, 1.15, 0.92), M['feather'], chick)
sphere("Chicken_Chest", (0, -0.24, 0.07), 0.2, (1, 0.9, 1.05), M['feather'], chick,
       seg=8, rings=6)
sphere("Chicken_Head", (0, -0.36, 0.34), 0.17, (1, 1, 1.08), M['feather'], chick)

# comb: three bumps, N64 chunky
for k, (y, z, r) in enumerate([(-0.3, 0.55, 0.055), (-0.37, 0.58, 0.065),
                               (-0.44, 0.55, 0.055)]):
    sphere(f"Chicken_Comb.{k}", (0, y, z), r, (0.6, 1, 1.1), M['red'], chick,
           seg=6, rings=4)
cone("Chicken_Beak", (0, -0.55, 0.32), 0.06, 0.15, M['beak'], chick,
     rot=(R90, 0, 0))
sphere("Chicken_Wattle", (0, -0.5, 0.23), 0.045, (0.7, 0.8, 1.4), M['red'], chick,
       seg=6, rings=4)

for s, side in ((1, "L"), (-1, "R")):
    sphere(f"Chicken_Eye.{side}", (0.11 * s, -0.48, 0.38), 0.045, mat=M['eye'],
           parent=chick, seg=8, rings=5)
    sphere(f"Chicken_Pupil.{side}", (0.12 * s, -0.515, 0.385), 0.022,
           mat=M['pupil'], parent=chick, seg=6, rings=4)
    # wings hinge at the shoulder so they can flap
    pivot = empty(f"Wing_Pivot.{side}", (0.26 * s, -0.04, 0.2), chick)
    sphere(f"Chicken_Wing.{side}", (0.31 * s, 0.02, 0.1), 0.24, (0.28, 0.85, 0.55),
           M['feather'], pivot, seg=8, rings=6, rot=(0.35, 0, 0))
    drive(pivot, "rotation_euler", 1, f"{s}*(0.15+0.35*sin(frame*0.6))")

    # dangling legs and feet
    cyl(f"Chicken_Leg.{side}", (0.11 * s, 0.03, -0.27), 0.022, 0.3, M['beak'],
        chick, verts=6)
    for t, a in enumerate((-0.5, 0, 0.5)):
        box(f"Chicken_Toe.{side}.{t}",
            (0.11 * s + math.sin(a) * 0.05, 0.03 - math.cos(a) * 0.05, -0.42),
            (0.025, 0.11, 0.02), M['beak'], chick, rot=(0.6, 0, -a))
    drive(bpy.data.objects[f"Chicken_Leg.{side}"], "rotation_euler", 0,
          f"0.08*sin(frame*0.2+{s})")

# leather aviator cap, tipped back so it clears the eyes
CAP_C, CAP_TILT = (0, -0.36, 0.36), -0.35
cap = sphere("Aviator_Cap", CAP_C, 0.195, (1, 1, 1), M['cap'], chick,
             seg=12, rings=8, rot=(CAP_TILT, 0, 0))
cut_below(cap, -0.01)
torus("Aviator_Trim", CAP_C, 0.193, 0.028, M['fleece'], chick,
      rot=(CAP_TILT, 0, 0), seg=14, mseg=5, smooth=True)
torus("Goggle_Band", (0, -0.36, 0.41), 0.19, 0.014, M['leather'], chick,
      rot=(CAP_TILT - 0.3, 0, 0), seg=14)
for s, side in ((1, "L"), (-1, "R")):
    sphere(f"Aviator_EarFlap.{side}", (0.17 * s, -0.34, 0.29), 0.1,
           (0.32, 0.75, 1.1), M['cap'], chick, seg=8, rings=6)
    sphere(f"Aviator_FlapTrim.{side}", (0.175 * s, -0.34, 0.2), 0.05,
           (0.5, 1.2, 0.6), M['fleece'], chick, seg=8, rings=5)
    torus(f"Goggle_Rim.{side}", (0.075 * s, -0.515, 0.47), 0.06, 0.018,
          M['brass'], chick, rot=(0.96, 0, 0.3 * s), seg=10)
    cyl(f"Goggle_Glass.{side}", (0.075 * s, -0.515, 0.47), 0.052, 0.014,
        M['glass'], chick, verts=10, rot=(0.96, 0, 0.3 * s))
box("Goggle_Bridge", (0, -0.535, 0.47), (0.05, 0.02, 0.02), M['brass'], chick,
    rot=(0.96, 0, 0))

# tail feathers
for k, (x, ry) in enumerate([(-0.07, -0.25), (0, 0), (0.07, 0.25)]):
    cone(f"Chicken_Tail.{k}", (x, 0.38, 0.36), 0.09, 0.32, M['feather'], chick,
         verts=4, rot=(-0.55, ry, 0))

# harness: two leather belly straps up to the plate, brass buckles
for k, y in enumerate((-0.12, 0.16)):
    torus(f"Harness_Strap.{k}", (0, y, 0.15), 0.33, 0.028, M['leather'], chick,
          rot=(R90, 0, 0), scale=(0.92, 1.0, 1.0), seg=14)
    box(f"Harness_Buckle.{k}", (0.3, y, 0.1), (0.03, 0.09, 0.08), M['brass'], chick)
    for s in (1, -1):
        box(f"Harness_Riser.{k}.{s}", (0.14 * s, y, 0.43), (0.05, 0.06, 0.12),
            M['leather'], chick, rot=(0, -0.45 * s, 0))
box("Harness_Spine", (0, 0.02, 0.44), (0.07, 0.42, 0.03), M['leather'], chick)

# chicken bob, as if hanging in the airflow
drive(chick, "location", 2, "0.12+0.015*sin(frame*0.15)")
drive(chick, "rotation_euler", 0, "0.05*sin(frame*0.15+1)")

# ---------------------------------------------------------------- finish
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
vl.objects.active = rig

scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 120
if PUNCHY_COLORS:
    scene.view_settings.view_transform = 'Standard'

if SHOW_IT:
    from mathutils import Euler
    for ob in col.all_objects:
        ob.select_set(True)
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            region = next(r for r in area.regions if r.type == 'WINDOW')
            space = area.spaces.active
            space.shading.type = 'MATERIAL'
            # three-quarter view from the front left, a little above
            space.region_3d.view_perspective = 'PERSP'
            space.region_3d.view_rotation = Euler((1.15, 0, -0.6)).to_quaternion()
            try:
                with bpy.context.temp_override(window=win, area=area, region=region):
                    bpy.ops.view3d.view_selected()
            except Exception as e:
                print("Could not frame the view:", e)
        try:
            with bpy.context.temp_override(window=win, screen=win.screen):
                if not bpy.context.screen.is_animation_playing:
                    bpy.ops.screen.animation_play()
        except Exception as e:
            print("Could not start playback:", e)
        break

print("Chicken Copter built: %d objects in '%s'" % (len(col.all_objects), COL_NAME))
