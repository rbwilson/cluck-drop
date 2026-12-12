"""
Yeti: the shaggy ice beast who lives in the ice cave on Snowy Peaks.

An original design: a hunched, broad-shouldered beast about four times the
chicken's height, covered in white shaggy fur with a pale blue-grey face, hands
and feet, a heavy brow, small dark eyes, a wide jaw with two short fangs, long
arms that hang to the knees and big flat three-toed feet.

How to use: in Blender, open the Scripting workspace, open this file in the
Text Editor and press Run Script (Alt+P). Or from a shell:
    blender -b -P yeti.py -- out.glb
Running it again replaces only the "Yeti" collection.

The game moves him by pivots named Yeti_ArmL/R, Yeti_LegL/R, Yeti_Head and
Yeti_Jaw, so each one's origin sits at its joint. He stands about 5.3 tall in
game units with his feet at z = 0 and faces -Y (Blender's front view looks
along +Y). Works in Blender 4.x and 5.x.
"""
import bpy
import math
import random
import sys

COL_NAME = "Yeti"
rnd = random.Random(7)

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
old = bpy.data.collections.get(COL_NAME)
if old:
    for ob in list(old.all_objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(old)
col = bpy.data.collections.new(COL_NAME)
bpy.context.scene.collection.children.link(col)


# ---------------------------------------------------------------- textures
def image(name, size, painter):
    """A small pixel-art texture, sampled without smoothing like an N64 cart."""
    old_img = bpy.data.images.get(name)
    if old_img:
        bpy.data.images.remove(old_img)
    img = bpy.data.images.new(name, size, size)
    px = []
    for y in range(size):
        for x in range(size):
            r, g, b = painter(x, y)
            px += [r / 255, g / 255, b / 255, 1]
    img.pixels = px
    img.pack()
    return img


def hexrgb(h):
    return ((h >> 16) & 255, (h >> 8) & 255, h & 255)


def fur(x, y):
    # long white strands with cool blue-grey shadows between them
    a, b, c = hexrgb(0xf6f8fb), hexrgb(0xdde5ee), hexrgb(0xaab8c8)
    k = (x * 3 + (y // 5) * 2 + (y % 5 == 0)) % 7
    return c if k == 0 else (b if k in (1, 6) else a)


def hide(x, y):
    # the bare blue-grey skin of the face, hands and feet, faintly mottled
    a, b = hexrgb(0x8a9cb4), hexrgb(0x7a8ca6)
    return b if ((x * 7 + y * 3) % 11) < 2 else a


TEX = {"fur": image("YetiFur", 32, fur), "hide": image("YetiHide", 16, hide)}


def material(name, color=None, tex=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    for n in [n for n in nt.nodes if n.type == 'TEX_IMAGE']:
        nt.nodes.remove(n)
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = TEX[tex]
        t.interpolation = 'Closest'
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        r, g, b = hexrgb(color)
        # Blender colours are linear; convert from sRGB so the game shows the hex value
        lin = [((c / 255 + .055) / 1.055) ** 2.4 if c / 255 > .04045 else c / 255 / 12.92 for c in (r, g, b)]
        bsdf.inputs["Base Color"].default_value = (*lin, 1)
    return m


M = {
    "fur": material("YetiFurMat", tex="fur"), "shag": material("YetiShag", 0xe6edf4),
    "hide": material("YetiHideMat", tex="hide"), "dark": material("YetiDark", 0x4a5870),
    "eye": material("YetiEye", 0x0d1220), "glint": material("YetiGlint", 0xffffff),
    "mouth": material("YetiMouth", 0x5a1a2a), "tongue": material("YetiTongue", 0xc04a5a),
    "tooth": material("YetiTooth", 0xfffbe8), "claw": material("YetiClaw", 0x2a3040),
}


# ---------------------------------------------------------------- building blocks
def link(ob, parent):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def pivot(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = .2
    e.location = loc
    link(e, parent)
    bpy.context.view_layer.update()
    return e


def finish(ob, name, mat, parent, smooth=False):
    ob.name = name
    ob.data.name = name
    ob.data.materials.append(M[mat])
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for p in ob.data.polygons:
        p.use_smooth = smooth
    link(ob, parent)
    # primitives are placed in parent space: the parents never rotate or scale at rest
    if parent:
        ob.location = ob.location - parent.matrix_world.translation
    return ob


def box(name, mat, parent, loc, size, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.scale = size
    return finish(ob, name, mat, parent)


def cyl(name, mat, parent, loc, r1, r2, depth, n=8, rot=(0, 0, 0), sy=1.0, turn=True, smooth=False):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.scale = (1, sy, 1)
    if turn:   # put a flat face toward the front instead of a corner
        ob.rotation_euler[2] += math.pi / n
    return finish(ob, name, mat, parent, smooth)


def ball(name, mat, parent, loc, size, sub=1, rot=(0, 0, 0), smooth=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.scale = size
    return finish(ob, name, mat, parent, smooth)




def tufts(name, mat, parent, c, r, n, length, below=-1.0, above=1.0, front=None):
    """Shaggy fur: a ring of short spikes on an ellipsoid, pointing outward, joined into one mesh."""
    obs = []
    for i in range(n):
        u = rnd.uniform(below, above)
        a = rnd.uniform(0, math.tau)
        s = math.sqrt(max(0, 1 - u * u))
        nx, ny, nz = math.cos(a) * s, math.sin(a) * s, u
        if front is not None and ny < front:
            continue
        L = length * rnd.uniform(.7, 1.25)
        loc = (c[0] + nx * r[0], c[1] + ny * r[1], c[2] + nz * r[2])
        # point the cone along the surface normal, drooping down a little like hanging hair
        dx, dy, dz = nx, ny, nz - .7
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        dx, dy, dz = dx / d, dy / d, dz / d
        rx = math.atan2(math.sqrt(dx * dx + dy * dy), dz)
        rz = math.atan2(dy, dx) + math.pi / 2
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=L * .45, radius2=0, depth=L,
                                        location=(loc[0] + dx * L * .3, loc[1] + dy * L * .3, loc[2] + dz * L * .3),
                                        rotation=(rx, 0, rz))
        obs.append(finish(bpy.context.object, "%s.%d" % (name, i), mat, parent))
    if not obs:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = name
    obs[0].data.name = name
    return obs[0]


# world positions below; every part is parented to the pivot it moves with
root = pivot("Yeti", (0, 0, 0))

# ---------------------------------------------------------------- body: a big hunched barrel of fur
ball("Yeti_Body", "fur", root, (0, .1, 2.75), (1.35, 1.05, 1.45), sub=2)
ball("Yeti_Hump", "fur", root, (0, .45, 3.6), (1.15, .8, .7), sub=1)
ball("Yeti_Belly", "fur", root, (0, -.62, 2.45), (.85, .5, .95), sub=1)
tufts("Yeti_BodyFur", "fur", root, (0, .1, 2.75), (1.35, 1.05, 1.45), 70, .5, below=-.75, above=.85)
tufts("Yeti_HumpFur", "fur", root, (0, .45, 3.6), (1.15, .8, .7), 26, .42, below=0, above=1)
ball("Yeti_Hips", "fur", root, (0, .1, 1.55), (1.0, .8, .5), sub=1)
tufts("Yeti_Skirt", "fur", root, (0, .1, 1.45), (1.05, .85, .5), 30, .55, below=-.6, above=.2)

# ---------------------------------------------------------------- legs: short, thick, with big flat feet
for s, side in ((1, "L"), (-1, "R")):
    leg = pivot("Yeti_Leg" + side, (s * .62, 0, 1.45), root)
    cyl("Yeti_Thigh" + side, "fur", leg, (s * .64, 0, .95), .42, .5, 1.0)
    tufts("Yeti_ShinFur" + side, "fur", leg, (s * .64, 0, .55), (.48, .48, .3), 14, .32, below=-.8, above=.4)
    box("Yeti_Foot" + side, "hide", leg, (s * .66, -.22, .14), (.72, 1.0, .28))
    for t, tx in enumerate((-.22, 0, .22)):
        ball("Yeti_Toe%s.%d" % (side, t), "hide", leg, (s * .66 + tx, -.74, .13), (.13, .16, .12))
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.06, radius2=0, depth=.16,
                                        location=(s * .66 + tx, -.9, .12), rotation=(math.pi / 2, 0, 0))
        finish(bpy.context.object, "Yeti_ToeClaw%s.%d" % (side, t), "claw", leg)

# ---------------------------------------------------------------- arms: long and heavy, knuckles near the knees
for s, side in ((1, "L"), (-1, "R")):
    arm = pivot("Yeti_Arm" + side, (s * 1.3, -.05, 3.65), root)
    ball("Yeti_Shoulder" + side, "fur", arm, (s * 1.32, -.05, 3.55), (.55, .55, .5))
    cyl("Yeti_UpperArm" + side, "fur", arm, (s * 1.38, -.05, 2.95), .36, .46, 1.1)
    cyl("Yeti_Forearm" + side, "fur", arm, (s * 1.42, -.08, 1.95), .42, .36, 1.0)
    tufts("Yeti_ArmFur" + side, "fur", arm, (s * 1.4, -.06, 2.5), (.44, .44, 1.0), 26, .38, below=-.9, above=.9)
    # a big blue-grey hand: palm, three thick fingers and a thumb, all with dark claws
    box("Yeti_Palm" + side, "hide", arm, (s * 1.44, -.08, 1.25), (.5, .42, .5))
    for f, fy in enumerate((-.14, 0, .14)):
        box("Yeti_Finger%s.%d" % (side, f), "hide", arm, (s * 1.44, -.08 + fy * 1.3, .86), (.36, .13, .34))
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.06, radius2=0, depth=.18,
                                        location=(s * 1.44, -.08 + fy * 1.3, .62), rotation=(math.pi, 0, 0))
        finish(bpy.context.object, "Yeti_Claw%s.%d" % (side, f), "claw", arm)
    box("Yeti_Thumb" + side, "hide", arm, (s * 1.3, -.34, 1.12), (.16, .16, .3), rot=(.4, 0, 0))

# ---------------------------------------------------------------- head: low between the shoulders
head = pivot("Yeti_Head", (0, -.35, 4.05), root)
ball("Yeti_Skull", "fur", head, (0, -.35, 4.3), (.82, .78, .74), sub=2)
tufts("Yeti_Mane", "fur", head, (0, -.25, 4.35), (.85, .8, .76), 40, .42, below=-.3, above=1)
# the face: a broad flat muzzle of bare hide under a heavy furry brow
ball("Yeti_Face", "hide", head, (0, -.92, 4.12), (.62, .3, .5), sub=1, smooth=True)
box("Yeti_Brow", "fur", head, (0, -1.06, 4.5), (1.0, .32, .2), rot=(-.25, 0, 0))
tufts("Yeti_BrowFur", "fur", head, (0, -1.05, 4.52), (.5, .16, .1), 10, .22, below=-.2, above=.6)
for s, side in ((1, "L"), (-1, "R")):
    box("Yeti_EyeSocket" + side, "dark", head, (s * .25, -1.18, 4.3), (.22, .05, .15))
    box("Yeti_Eye" + side, "eye", head, (s * .25, -1.2, 4.3), (.15, .05, .11))
    box("Yeti_Glint" + side, "glint", head, (s * .22, -1.23, 4.33), (.05, .02, .04))
    ball("Yeti_Ear" + side, "hide", head, (s * .8, -.3, 4.35), (.1, .16, .2))
ball("Yeti_Nose", "dark", head, (0, -1.22, 4.13), (.2, .12, .11), smooth=True)
for s in (1, -1):
    box("Yeti_Nostril%s" % ("L" if s > 0 else "R"), "eye", head, (s * .08, -1.32, 4.1), (.06, .02, .04))
# the upper lip and the mouth behind it, seen when he roars
box("Yeti_MouthInside", "mouth", head, (0, -.95, 3.85), (.75, .4, .3))
box("Yeti_UpperLip", "hide", head, (0, -1.14, 3.95), (.8, .2, .12))
for s in (1, -1):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.06, radius2=0, depth=.2,
                                    location=(s * .22, -1.17, 3.83), rotation=(math.pi, 0, 0))
    finish(bpy.context.object, "Yeti_TopFang%s" % ("L" if s > 0 else "R"), "tooth", head)
# the jaw hinges at the back of the mouth and drops open to roar
jaw = pivot("Yeti_Jaw", (0, -.7, 3.92), head)
box("Yeti_JawBone", "hide", jaw, (0, -.98, 3.74), (.78, .44, .2))
box("Yeti_Tongue", "tongue", jaw, (0, -.95, 3.86), (.5, .32, .06))
tufts("Yeti_ChinFur", "fur", jaw, (0, -.92, 3.66), (.42, .25, .1), 10, .25, below=-1, above=-.1)
for s in (1, -1):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.07, radius2=0, depth=.26,
                                    location=(s * .26, -1.12, 3.95), rotation=(0, 0, 0))
    finish(bpy.context.object, "Yeti_Fang%s" % ("L" if s > 0 else "R"), "tooth", jaw)

# ---------------------------------------------------------------- export
out = None
if "--" in sys.argv:
    args = sys.argv[sys.argv.index("--") + 1:]
    out = args[0] if args else None
if out:
    bpy.ops.object.select_all(action='DESELECT')
    for ob in col.all_objects:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True, export_animations=False)
    print("exported", out)
