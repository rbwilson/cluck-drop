"""
Chicken Copter: an N64-style low-poly chicken strapped under a quadcopter.

How to use: in Blender, open the Scripting workspace, open this file in the
Text Editor, choose a CHARACTER below, then press Run Script (Alt+P).

Each character builds into its own collection, standing side by side:
  "classic"  ChickenCopter          a white hen in a leather aviator cap
  "silkie"   ChickenCopter_Silkie   Midnight, a fluffy black silkie in a red scarf
Running the script again replaces only that character's collection and
touches nothing else in your scene.

Blender's front view looks along +Y, so the model faces -Y.
Works in Blender 4.x and 5.x.
"""
import bpy
import math

# Which character to build: "classic", "silkie" or "rooster".
CHARACTER = globals().get("CHARACTER_OVERRIDE", "silkie")
COL_NAME = {"classic": "ChickenCopter", "silkie": "ChickenCopter_Silkie",
            "rooster": "ChickenCopter_Rooster"}[CHARACTER]
# Where the character stands, so all three fit in one scene. The game ignores this.
SIDE_X = globals().get("SIDE_X_OVERRIDE", {"classic": 0.0, "silkie": 2.2, "rooster": 4.4}[CHARACTER])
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

FLUFF = pixel_image("N64_SilkieFluff", [
    "bbbbsbbbbbbbbsbb",
    "bbbsbbbbbbbbsbbb",
    "bbbbbbbhbbbbbbbb",
    "bbbbbbhbbbbbbbbb",
    "sbbbbbbbbbbsbbbb",
    "bbbbbbbbbbsbbbbh",
    "bbbhbbbbbbbbbbhb",
    "bbhbbbbsbbbbbbbb",
    "bbbbbbsbbbbbbbbb",
    "bbbbbbbbbbbhbbbb",
    "bsbbbbbbbbhbbbbb",
    "sbbbbbbbbbbbbbsb",
    "bbbbbhbbbbbbbsbb",
    "bbbbhbbbbsbbbbbb",
    "bbbbbbbbsbbbbbbb",
    "bbbbbbbbbbbbbbbb",
], {'b': rgb('#1e1f29'), 's': rgb('#2c3346'), 'h': rgb('#3e4a63')})

# Rusty the rooster: chestnut body feathers with darker scallops and gold flecks
RUSTY = pixel_image("N64_RoosterBody", [
    "bbbbbbbbbbbbbbbb",
    "bbbbdbbbbbbbdbbb",
    "bbbdgdbbbbbdgdbb",
    "bbdbbbdbbbdbbbdb",
    "bbbbbbbbbbbbbbbb",
    "dbbbbbbbdbbbbbbb",
    "gdbbbbbdgdbbbbbd",
    "bbdbbbdbbbdbbbdb",
    "bbbbbbbbbbbbbbbb",
    "bbbbdbbbbbbbdbbb",
    "bbbdgdbbbbbdgdbb",
    "bbdbbbdbbbdbbbdb",
    "bbbbbbbbbbbbbbbb",
    "dbbbbbbbdbbbbbbb",
    "gdbbbbbdgdbbbbbd",
    "bbdbbbdbbbdbbbdb",
], {'b': rgb('#8e4a1f'), 'd': rgb('#5e2c12'), 'g': rgb('#d9922e')})

# the hackles: long gold and orange neck feathers, drawn as streaks
HACKLE = pixel_image("N64_RoosterHackle", [
    "oyooyooyooyooyoo",
    "oyooyooyooyooyoo",
    "oyroyroyroyroyro",
    "oyroyroyroyroyro",
    "yyoyyoyyoyyoyyoy",
    "yyoyyoyyoyyoyyoy",
    "oyooyooyooyooyoo",
    "oyroyroyroyroyro",
    "oyroyroyroyroyro",
    "yyoyyoyyoyyoyyoy",
    "yyoyyoyyoyyoyyoy",
    "oyooyooyooyooyoo",
    "oyooyooyooyooyoo",
    "oyroyroyroyroyro",
    "yyoyyoyyoyyoyyoy",
    "yyoyyoyyoyyoyyoy",
], {'o': rgb('#e0802a'), 'y': rgb('#f3b640'), 'r': rgb('#b2521c')})

# the sickle tail feathers: near-black with a green sheen
SICKLE = pixel_image("N64_RoosterSickle", [
    "kkkkgkkkkkkkgkkk",
    "kkkgkkkkkkkgkkkk",
    "kkgkkkkskkgkkkks",
    "kgkkkkskkgkkkksk",
    "gkkkkskkgkkkkskk",
    "kkkkskkgkkkkskkk",
    "kkkskkgkkkkskkkg",
    "kksskgkkkksskkgk",
    "kkkkgkkkkkkkgkkk",
    "kkkgkkkkkkkgkkkk",
    "kkgkkkkskkgkkkks",
    "kgkkkkskkgkkkksk",
    "gkkkkskkgkkkkskk",
    "kkkkskkgkkkkskkk",
    "kkkskkgkkkkskkkg",
    "kksskgkkkksskkgk",
], {'k': rgb('#16211c'), 'g': rgb('#24493a'), 's': rgb('#3d7a5a')})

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
    'fluff': material("Silkie_Fluff", '#1e1f29', FLUFF),
    'crest': material("Silkie_Crest", '#2a2c3a', FLUFF),
    'mulberry': material("Silkie_Mulberry", '#7a1f3d'),
    'slate': material("Silkie_Slate", '#5a6a86', rough=0.6),
    'legs': material("Silkie_Legs", '#3a3f52'),
    'earlobe': material("Silkie_Earlobe", '#3fc7d6', rough=0.5),
    'blush': material("Silkie_Blush", '#e57ea0'),
    'shine': material("Silkie_EyeShine", '#ffffff', emit=2.0),
    'scarf': material("Silkie_Scarf", '#e8412c', rough=0.7),
    'rusty': material("Rooster_Body", '#8e4a1f', RUSTY),
    'breast': material("Rooster_Breast", '#3a2214'),
    'hackle': material("Rooster_Hackle", '#e0802a', HACKLE),
    'sickle': material("Rooster_Sickle", '#16211c', SICKLE, rough=0.4),
    'copper': material("Rooster_Copper", '#b8561e'),
    'comb': material("Rooster_Comb", '#e02a22'),
    'shades': material("Rooster_Shades", '#18202c', rough=0.15),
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
rig = empty(COL_NAME, (0, 0, 0))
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


def legs_and_wings(wing_mat, leg_mat, fluffy=False):
    """Flapping wings on shoulder hinges, and dangling legs with toes."""
    for s, side in ((1, "L"), (-1, "R")):
        pivot = empty(f"Wing_Pivot.{side}", (0.26 * s, -0.04, 0.2), chick)
        if fluffy:
            sphere(f"Chicken_Wing.{side}", (0.31 * s, 0.02, 0.1), 0.23, (0.32, 0.85, 0.6),
                   wing_mat, pivot, seg=7, rings=5, smooth=False, rot=(0.35, 0, 0))
            for k, (y, z) in enumerate(((-0.12, 0.2), (0.14, 0.02))):
                sphere(f"Chicken_WingPuff.{side}.{k}", (0.35 * s, y, z), 0.09,
                       (0.7, 1, 1), wing_mat, pivot, seg=6, rings=4, smooth=False)
        else:
            sphere(f"Chicken_Wing.{side}", (0.31 * s, 0.02, 0.1), 0.24, (0.28, 0.85, 0.55),
                   wing_mat, pivot, seg=8, rings=6, rot=(0.35, 0, 0))
        drive(pivot, "rotation_euler", 1, f"{s}*(0.15+0.35*sin(frame*0.6))")

        leg = cyl(f"Chicken_Leg.{side}", (0.11 * s, 0.03, -0.27), 0.022, 0.3, leg_mat,
                  chick, verts=6)
        for t, a in enumerate((-0.5, 0, 0.5)):
            box(f"Chicken_Toe.{side}.{t}",
                (0.11 * s + math.sin(a) * 0.05, 0.03 - math.cos(a) * 0.05, -0.42),
                (0.025, 0.11, 0.02), leg_mat, chick, rot=(0.6, 0, -a))
        if fluffy:  # silkies have feathered legs and feet
            sphere(f"Silkie_LegFluff.{side}", (0.11 * s, 0.03, -0.2), 0.075,
                   (1, 1, 1.3), M['fluff'], chick, seg=6, rings=4, smooth=False)
            sphere(f"Silkie_FootFluff.{side}", (0.15 * s, 0.07, -0.38), 0.05,
                   (1, 1.2, 0.8), M['fluff'], chick, seg=6, rings=4, smooth=False)
        drive(leg, "rotation_euler", 0, f"0.08*sin(frame*0.2+{s})")


def harness():
    """Two leather belly straps up to the plate, with brass buckles."""
    for k, y in enumerate((-0.12, 0.16)):
        torus(f"Harness_Strap.{k}", (0, y, 0.15), 0.33, 0.028, M['leather'], chick,
              rot=(R90, 0, 0), scale=(0.92, 1.0, 1.0), seg=14)
        box(f"Harness_Buckle.{k}", (0.3, y, 0.1), (0.03, 0.09, 0.08), M['brass'], chick)
        for s in (1, -1):
            box(f"Harness_Riser.{k}.{s}", (0.14 * s, y, 0.43), (0.05, 0.06, 0.12),
                M['leather'], chick, rot=(0, -0.45 * s, 0))
    box("Harness_Spine", (0, 0.02, 0.44), (0.07, 0.42, 0.03), M['leather'], chick)


def build_classic():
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
    legs_and_wings(M['feather'], M['beak'])

    # leather aviator cap, tipped back so it clears the eyes
    cap_c, cap_tilt = (0, -0.36, 0.36), -0.35
    cap = sphere("Aviator_Cap", cap_c, 0.195, (1, 1, 1), M['cap'], chick,
                 seg=12, rings=8, rot=(cap_tilt, 0, 0))
    cut_below(cap, -0.01)
    torus("Aviator_Trim", cap_c, 0.193, 0.028, M['fleece'], chick,
          rot=(cap_tilt, 0, 0), seg=14, mseg=5, smooth=True)
    torus("Goggle_Band", (0, -0.36, 0.41), 0.19, 0.014, M['leather'], chick,
          rot=(cap_tilt - 0.3, 0, 0), seg=14)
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

    for k, (x, ry) in enumerate([(-0.07, -0.25), (0, 0), (0.07, 0.25)]):
        cone(f"Chicken_Tail.{k}", (x, 0.38, 0.36), 0.09, 0.32, M['feather'], chick,
             verts=4, rot=(-0.55, ry, 0))
    harness()


def build_silkie():
    """Midnight: a round, fluffy black silkie with a pom-pom crest."""
    body_c = (0, 0, 0.12)
    sphere("Chicken_Body", body_c, 0.31, (0.92, 1.12, 0.92), M['fluff'], chick)
    # fluff: low-poly puffs scattered over the body on a golden spiral
    n = 26
    for k in range(n):
        z = 1 - 2 * (k + 0.5) / n
        r = math.sqrt(1 - z * z)
        a = k * 2.39996
        dx, dy, dz = math.cos(a) * r, math.sin(a) * r, z
        if dy < -0.55 and dz > 0.25:
            continue  # leave room for the head
        sphere(f"Silkie_Puff.{k}",
               (body_c[0] + dx * 0.27, body_c[1] + dy * 0.33, body_c[2] + dz * 0.27),
               0.1 + 0.03 * ((k * 7) % 3) / 2, (1, 1, 1), M['fluff'], chick,
               seg=6, rings=4, smooth=False)

    head_c = (0, -0.36, 0.36)
    sphere("Chicken_Head", head_c, 0.2, (1, 1, 1), M['fluff'], chick)
    # the famous silkie pom-pom crest
    sphere("Silkie_Crest", (0, -0.34, 0.57), 0.18, (1.15, 1.05, 0.85), M['crest'], chick,
           seg=8, rings=6, smooth=False)
    for k in range(8):
        a = k * 2 * math.pi / 8
        sphere(f"Silkie_CrestPuff.{k}",
               (math.cos(a) * 0.17, -0.34 + math.sin(a) * 0.15, 0.55 + 0.04 * (k % 2)),
               0.095, (1, 1, 1), M['crest'], chick, seg=6, rings=4, smooth=False)
    sphere("Silkie_CrestTop", (0, -0.33, 0.7), 0.1, (1, 1, 0.9), M['crest'], chick,
           seg=6, rings=4, smooth=False)
    sphere("Silkie_Fringe", (0, -0.5, 0.49), 0.09, (1.5, 0.8, 0.75), M['crest'], chick,
           seg=6, rings=4, smooth=False)

    # face: big sparkly eyes peeking out under the crest
    for s, side in ((1, "L"), (-1, "R")):
        sphere(f"Chicken_Eye.{side}", (0.1 * s, -0.52, 0.38), 0.055, mat=M['eye'],
               parent=chick, seg=10, rings=6)
        sphere(f"Chicken_Pupil.{side}", (0.105 * s, -0.565, 0.385), 0.033,
               mat=M['pupil'], parent=chick, seg=8, rings=5)
        sphere(f"Silkie_EyeShine.{side}", (0.09 * s, -0.598, 0.405), 0.019,
               mat=M['shine'], parent=chick, seg=6, rings=4)
        sphere(f"Silkie_Blush.{side}", (0.15 * s, -0.5, 0.3), 0.05, (0.55, 0.4, 0.35),
               M['blush'], chick, seg=8, rings=5)
        sphere(f"Silkie_Earlobe.{side}", (0.19 * s, -0.38, 0.32), 0.035,
               (0.5, 1, 1.2), M['earlobe'], chick, seg=6, rings=4)
    sphere("Silkie_Comb", (0, -0.585, 0.45), 0.04, (1, 0.8, 0.7), M['mulberry'], chick,
           seg=6, rings=4, smooth=False)
    cone("Chicken_Beak", (0, -0.6, 0.34), 0.05, 0.12, M['slate'], chick,
         rot=(R90, 0, 0))
    sphere("Chicken_Wattle", (0, -0.57, 0.27), 0.028, (0.8, 0.8, 1.2), M['mulberry'],
           chick, seg=6, rings=4)

    # red pilot's scarf, its ends fluttering in the prop wash
    torus("Silkie_Scarf", (0, -0.28, 0.23), 0.17, 0.045, M['scarf'], chick,
          rot=(0.35, 0, 0), seg=12, mseg=5, smooth=True)
    for k, (x, y, z, sy) in enumerate(((0.12, -0.08, 0.27, 0.2), (0.16, 0.1, 0.3, 0.17))):
        end = box(f"Silkie_ScarfEnd.{k}", (x, y, z), (0.08, sy, 0.02), M['scarf'], chick,
                  rot=(0.25, 0.3, -0.25))
        drive(end, "rotation_euler", 0, f"0.25+0.2*sin(frame*0.9+{k * 1.7})")

    # pom-pom tail
    for k, (x, y, z, r) in enumerate(((0, 0.38, 0.34, 0.13), (0.09, 0.34, 0.27, 0.1),
                                      (-0.09, 0.34, 0.27, 0.1))):
        sphere(f"Chicken_Tail.{k}", (x, y, z), r, (1, 1, 1), M['fluff'], chick,
               seg=7, rings=5, smooth=False)

    legs_and_wings(M['fluff'], M['legs'], fluffy=True)
    harness()


def build_rooster():
    """Rusty: a brown rooster with a tall red comb, a gold hackle cape, a big arching
    green-black tail, spurs, and a pair of gold-rimmed aviator shades."""
    sphere("Chicken_Body", (0, 0, 0.12), 0.32, (0.9, 1.15, 0.95), M['rusty'], chick)
    sphere("Chicken_Chest", (0, -0.25, 0.06), 0.2, (1, 0.9, 1.08), M['breast'], chick,
           seg=8, rings=6)
    sphere("Chicken_Head", (0, -0.37, 0.36), 0.16, (1, 1, 1.08), M['hackle'], chick)
    # the hackle cape: a shawl of long gold feathers over the neck and shoulders, ending in points
    sphere("Rooster_Cape", (0, -0.27, 0.26), 0.22, (1.12, 0.95, 1.0), M['hackle'], chick,
           seg=10, rings=7, smooth=False)
    for k in range(9):
        a = math.pi * (0.1 + 0.8 * k / 8)          # a fan round the back and sides
        x, y = math.cos(a) * 0.22, -0.2 + math.sin(a) * 0.17
        cone(f"Rooster_Hackle.{k}", (x, y, 0.12), 0.06, 0.2, M['hackle'], chick,
             rot=(math.pi + 0.35 * math.sin(a), 0.35 * math.cos(a), 0))
    # a big single comb: five points of different heights, and a red face with long wattles
    box("Rooster_CombBase", (0, -0.39, 0.52), (0.05, 0.24, 0.06), M['comb'], chick)
    for k, (y, h) in enumerate(((-0.29, 0.12), (-0.34, 0.17), (-0.39, 0.2),
                                (-0.44, 0.16), (-0.49, 0.1))):
        cone(f"Rooster_Comb.{k}", (0, y, 0.55 + h / 2), 0.055, h, M['comb'], chick,
             rot=(0.25 * (k - 2) * -0.4, 0, 0))
    cone("Chicken_Beak", (0, -0.55, 0.33), 0.06, 0.16, M['beak'], chick,
         rot=(R90 + 0.2, 0, 0))
    for s, side in ((1, "L"), (-1, "R")):
        sphere(f"Rooster_Wattle.{side}", (0.035 * s, -0.5, 0.2), 0.055, (0.55, 0.75, 1.6),
               M['comb'], chick, seg=6, rings=5)
        sphere(f"Rooster_Face.{side}", (0.1 * s, -0.46, 0.34), 0.07, (0.5, 0.8, 0.9),
               M['comb'], chick, seg=6, rings=4)
        sphere(f"Rooster_Earlobe.{side}", (0.15 * s, -0.38, 0.3), 0.035, (0.5, 1, 1.2),
               M['comb'], chick, seg=6, rings=4)
        sphere(f"Chicken_Eye.{side}", (0.11 * s, -0.49, 0.39), 0.042, mat=M['eye'],
               parent=chick, seg=8, rings=5)
        sphere(f"Chicken_Pupil.{side}", (0.12 * s, -0.52, 0.395), 0.02,
               mat=M['pupil'], parent=chick, seg=6, rings=4)
        # aviator shades: dark teardrop lenses in thin gold rims, arms back to the cape
        cyl(f"Rooster_Lens.{side}", (0.08 * s, -0.535, 0.4), 0.062, 0.014, M['shades'],
            chick, verts=10, rot=(R90 - 0.15, 0, 0.25 * s))
        torus(f"Rooster_ShadesRim.{side}", (0.08 * s, -0.535, 0.4), 0.064, 0.012,
              M['brass'], chick, rot=(R90 - 0.15, 0, 0.25 * s), seg=10)
        box(f"Rooster_ShadesArm.{side}", (0.15 * s, -0.43, 0.42), (0.015, 0.2, 0.015),
            M['brass'], chick, rot=(0, 0, -0.35 * s))
    box("Rooster_ShadesBridge", (0, -0.545, 0.43), (0.06, 0.015, 0.015), M['brass'], chick)

    # the tail: copper coverts at the rump and three tall sickle feathers arching up and over
    for k, (x, ry) in enumerate([(-0.07, -0.3), (0, 0), (0.07, 0.3)]):
        cone(f"Rooster_Covert.{k}", (x, 0.36, 0.3), 0.09, 0.3, M['copper'], chick,
             verts=4, rot=(-0.75, ry, 0))
    for k, (x, r, splay) in enumerate([(-0.06, 0.3, -0.12), (0, 0.36, 0), (0.06, 0.27, 0.12)]):
        cy, cz, n = 0.26 + r, 0.24, 7    # low and long, so the arch sweeps back under the rotors
        pts = []
        for i in range(n + 1):
            a = math.radians(180 - 230 * i / n)     # from the rump, up over the top, and drooping down
            pts.append((x + splay * i / n * 0.5, cy + r * math.cos(a), cz + r * math.sin(a) * 0.6))
        for i in range(n):
            (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
            L = math.dist(pts[i], pts[i + 1])
            w = 0.085 * (1 - 0.6 * i / n)
            box(f"Rooster_Sickle.{k}.{i}", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                (w, L * 1.15, 0.025), M['sickle'], chick,
                rot=(math.atan2(z1 - z0, y1 - y0), 0, 0))

    legs_and_wings(M['rusty'], M['beak'])
    for s, side in ((1, "L"), (-1, "R")):   # spurs on the backs of the legs (named so the game swings them with the leg)
        cone(f"Chicken_Leg.{side}.Spur", (0.11 * s, 0.08, -0.33), 0.02, 0.09, M['beak'], chick,
             rot=(-R90 + 0.3, 0, 0))
    harness()


{"classic": build_classic, "silkie": build_silkie, "rooster": build_rooster}[CHARACTER]()

# chicken bob, as if hanging in the airflow
drive(chick, "location", 2, "0.12+0.015*sin(frame*0.15)")
drive(chick, "rotation_euler", 0, "0.05*sin(frame*0.15+1)")

# ---------------------------------------------------------------- finish
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
vl.objects.active = rig

rig.location.x = SIDE_X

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

print("Chicken Copter built (%s): %d objects in '%s'" % (CHARACTER, len(col.all_objects), COL_NAME))
