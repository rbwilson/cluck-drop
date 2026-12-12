"""
Farmer: the N64-style low-poly farmer who wanders the yard in Cluck Drop.

He has a straw hat with an upturned brim, a full grey beard and moustache,
a plaid work shirt with rolled sleeves, leather suspenders with brass clips,
jeans and laced work boots, and a stalk of straw in his mouth.

How to use: in Blender, open the Scripting workspace, open this file in the
Text Editor and press Run Script (Alt+P). Or from a shell:
    blender -b -P farmer.py -- out.glb
Running it again replaces only the "Farmer" collection.

The game swings his limbs from pivots named Farmer_LegL/R, Farmer_ArmL/R and
Farmer_Head, so each limb's origin sits at its joint. Units are game units:
he stands about 4.6 tall with his feet at z = 0. Blender's front view looks
along +Y, so he faces -Y. Works in Blender 4.x and 5.x.
"""
import bpy
import math
import sys

COL_NAME = "Farmer"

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


def plaid(x, y):
    # red flannel: dark bands each way, a thin cream line, darker where bands cross
    base, dark, line = hexrgb(0xc8382c), hexrgb(0x5a1a1a), hexrgb(0xf0dcb0)
    bx, by = (x % 16) < 5, (y % 16) < 5
    if x % 16 == 10 or y % 16 == 10:
        return line
    if bx and by:
        return tuple(int(c * .6) for c in dark)
    if bx or by:
        return dark
    return base


def straw(x, y):
    # a woven straw weave: alternating light and dark stitches
    light, mid, dark = hexrgb(0xf4d886), hexrgb(0xe6c468), hexrgb(0xc9a24c)
    cell = ((x // 2) + (y // 2)) % 2
    edge = (x % 8 == 0) or (y % 8 == 0)
    return dark if edge else (light if cell else mid)


def denim(x, y):
    a, b = hexrgb(0x4262ae), hexrgb(0x3a589e)
    return b if (x + y) % 4 == 0 else a


def beard(x, y):
    # wavy strands of grey
    a, b, c = hexrgb(0xe4ded4), hexrgb(0xbfb7aa), hexrgb(0x9c9488)
    k = (x + (y // 3) * 2) % 5
    return c if k == 0 else (b if k in (1, 4) else a)


TEX = {"plaid": image("FarmerPlaid", 32, plaid), "straw": image("FarmerStraw", 32, straw),
       "denim": image("FarmerDenim", 8, denim), "beard": image("FarmerBeard", 32, beard)}


# ---------------------------------------------------------------- materials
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
    "skin": material("FarmerSkin", 0xf0b98a), "cheek": material("FarmerCheek", 0xe8907a),
    "shirt": material("FarmerShirt", tex="plaid"), "cuff": material("FarmerCuff", 0xf0dcb0),
    "jeans": material("FarmerJeans", tex="denim"), "leather": material("FarmerLeather", 0xd09a52),
    "brass": material("FarmerBrass", 0xe0b440), "boot": material("FarmerBoot", 0x7a4a26),
    "sole": material("FarmerSole", 0x2a1c14), "lace": material("FarmerLace", 0xe8d8b0),
    "hat": material("FarmerHat", tex="straw"), "band": material("FarmerBand", 0x3a2418),
    "beard": material("FarmerBeard", tex="beard"), "hair": material("FarmerHair", 0xcfc8bc),
    "eye": material("FarmerEye", 0x1d1d1d), "white": material("FarmerWhite", 0xfafafa),
    "mouth": material("FarmerMouth", 0x6a2a22), "stalk": material("FarmerStalk", 0xf0d060),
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


# world positions below; every part is parented to the pivot it moves with
root = pivot("Farmer", (0, 0, 0))

# ---------------------------------------------------------------- torso
cyl("Farmer_Hips", "jeans", root, (0, 0, 1.62), .58, .58, .42, sy=.64)
cyl("Farmer_Belt", "leather", root, (0, 0, 1.86), .6, .6, .12, sy=.66)
box("Farmer_Buckle", "brass", root, (0, -.39, 1.86), (.2, .04, .14))
cyl("Farmer_Shirt", "shirt", root, (0, 0, 2.42), .57, .68, 1.1, sy=.6)
cyl("Farmer_Yoke", "shirt", root, (0, 0, 3.03), .68, .4, .16, sy=.6)
for s, side in ((1, "L"), (-1, "R")):
    ball("Farmer_Shoulder" + side, "shirt", root, (s * .64, 0, 2.86), (.26, .25, .24))
    # collar points
    box("Farmer_Collar" + side, "cuff", root, (s * .14, -.26, 3.06), (.2, .05, .12), rot=(0, s * .5, 0))
    # suspenders: a strap up the front, over the shoulder and down the back
    box("Farmer_StrapFront" + side, "leather", root, (s * .27, -.385, 2.48), (.12, .05, 1.16), rot=(-.035, 0, 0))
    box("Farmer_StrapTop" + side, "leather", root, (s * .3, 0, 3.075), (.12, .78, .05))
    box("Farmer_StrapBack" + side, "leather", root, (s * .16, .385, 2.48), (.12, .05, 1.2), rot=(.035, s * .2, 0))
    box("Farmer_Clip" + side, "brass", root, (s * .27, -.42, 1.98), (.16, .04, .12))
    box("Farmer_Button" + side, "brass", root, (s * .27, -.41, 2.82), (.08, .03, .08))
cyl("Farmer_Neck", "skin", root, (0, 0, 3.16), .19, .17, .22, n=6)
# shirt placket and buttons down the front
for i, z in enumerate((2.15, 2.4, 2.65, 2.9)):
    box("Farmer_ShirtButton.%d" % i, "cuff", root, (0, -.385, z), (.06, .03, .06))
box("Farmer_Pocket", "shirt", root, (-.24, -.4, 2.72), (.2, .03, .22))
box("Farmer_PocketFlap", "leather", root, (-.24, -.415, 2.83), (.22, .03, .05))

# ---------------------------------------------------------------- legs and boots
for s, side in ((1, "L"), (-1, "R")):
    leg = pivot("Farmer_Leg" + side, (s * .3, 0, 1.6), root)
    cyl("Farmer_Thigh" + side, "jeans", leg, (s * .3, 0, 1.18), .25, .27, .8)
    cyl("Farmer_Shin" + side, "jeans", leg, (s * .3, 0, .62), .22, .25, .5)
    cyl("Farmer_Cuffs" + side, "jeans", leg, (s * .3, 0, .4), .27, .27, .1)
    # a work boot: a tall shaft, a rounded toe cap, a thick sole and a heel
    cyl("Farmer_BootShaft" + side, "boot", leg, (s * .3, -.02, .22), .24, .25, .34)
    box("Farmer_BootFoot" + side, "boot", leg, (s * .3, -.17, .12), (.42, .52, .22))
    ball("Farmer_BootToe" + side, "boot", leg, (s * .3, -.4, .12), (.21, .16, .13))
    box("Farmer_Sole" + side, "sole", leg, (s * .3, -.17, .02), (.46, .74, .07))
    box("Farmer_Heel" + side, "sole", leg, (s * .3, .1, .06), (.42, .18, .12))
    box("Farmer_Tongue" + side, "boot", leg, (s * .3, -.23, .34), (.2, .06, .2), rot=(-.35, 0, 0))
    for i, z in enumerate((.18, .27, .36)):
        box("Farmer_Lace%s.%d" % (side, i), "lace", leg, (s * .3, -.27 - (.36 - z) * .5, z), (.2, .03, .025))

# ---------------------------------------------------------------- arms
for s, side in ((1, "L"), (-1, "R")):
    arm = pivot("Farmer_Arm" + side, (s * .82, 0, 2.9), root)
    cyl("Farmer_Sleeve" + side, "shirt", arm, (s * .82, 0, 2.52), .2, .23, .72)
    cyl("Farmer_RolledCuff" + side, "cuff", arm, (s * .82, 0, 2.12), .21, .21, .14)
    cyl("Farmer_Forearm" + side, "skin", arm, (s * .82, 0, 1.86), .14, .17, .42, n=6)
    # a mitten-shaped hand with a thumb toward the front
    box("Farmer_Hand" + side, "skin", arm, (s * .82, 0, 1.55), (.2, .26, .3))
    box("Farmer_Thumb" + side, "skin", arm, (s * .82 - s * .04, -.16, 1.6), (.1, .1, .16), rot=(0, 0, s * .3))
    box("Farmer_Fingers" + side, "skin", arm, (s * .82, .02, 1.38), (.18, .22, .1))

# ---------------------------------------------------------------- head
head = pivot("Farmer_Head", (0, 0, 3.45), root)
ball("Farmer_Skull", "skin", head, (0, 0, 3.47), (.48, .48, .52), sub=2, smooth=True)
for s, side in ((1, "L"), (-1, "R")):
    ball("Farmer_Ear" + side, "skin", head, (s * .48, .02, 3.47), (.08, .13, .15))
    ball("Farmer_Cheek" + side, "cheek", head, (s * .26, -.38, 3.38), (.1, .05, .07), smooth=True)
    # eyes: a white with a dark pupil, and a bushy grey brow
    box("Farmer_EyeWhite" + side, "white", head, (s * .17, -.445, 3.55), (.13, .03, .13))
    box("Farmer_Eye" + side, "eye", head, (s * .17, -.46, 3.54), (.08, .03, .1))
    box("Farmer_Brow" + side, "hair", head, (s * .18, -.45, 3.68), (.2, .06, .07), rot=(0, s * -.15, 0))
    # sideburns run down into the beard
    box("Farmer_Sideburn" + side, "beard", head, (s * .43, -.12, 3.35), (.1, .24, .32))
ball("Farmer_Nose", "skin", head, (0, -.5, 3.44), (.11, .12, .11), smooth=True)
# the beard: a full round grey beard from ear to ear, coming to a soft point
for i, (x, y, z, sx, sy, sz) in enumerate((
        (0, -.36, 3.18, .36, .2, .28), (.24, -.3, 3.2, .2, .2, .24), (-.24, -.3, 3.2, .2, .2, .24),
        (.36, -.18, 3.28, .14, .18, .22), (-.36, -.18, 3.28, .14, .18, .22),
        (0, -.34, 2.98, .24, .16, .2), (0, -.28, 2.84, .13, .1, .12))):
    ball("Farmer_Beard.%d" % i, "beard", head, (x, y, z), (sx, sy, sz), smooth=True)
# moustache: two drooping wings under the nose
for s, side in ((1, "L"), (-1, "R")):
    ball("Farmer_Moustache" + side, "hair", head, (s * .13, -.5, 3.33), (.15, .06, .06), rot=(0, s * .35, 0), smooth=True)
box("Farmer_Mouth", "mouth", head, (0, -.555, 3.23), (.14, .03, .05))
# a stalk of straw in the corner of his mouth
box("Farmer_Stalk", "stalk", head, (-.22, -.62, 3.2), (.03, .03, .42), rot=(1.25, 0, .55))
# grey hair under the hat at the back
ball("Farmer_Hair", "hair", head, (0, .14, 3.56), (.46, .38, .3), smooth=True)

# straw hat: a domed crown with a dent, a red band, and a wide brim that turns up at the sides
cyl("Farmer_HatCrown", "hat", head, (0, 0, 3.98), .44, .36, .4, n=10)
box("Farmer_HatDent", "band", head, (0, 0, 4.185), (.3, .5, .02))
cyl("Farmer_HatBand", "band", head, (0, 0, 3.84), .455, .44, .12, n=10)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.0, depth=.06, location=(0, 0, 3.78))
brim = bpy.context.object
for v in brim.data.vertices:
    a = abs(v.co.x)
    v.co.z += .28 * a ** 3 - .04 * max(0, -v.co.y) ** 2   # sides roll up, the front dips a touch
finish(brim, "Farmer_HatBrim", "hat", head)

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
