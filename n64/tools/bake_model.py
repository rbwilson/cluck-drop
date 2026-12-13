#!/usr/bin/env python3
"""Bake a Cluck Drop glTF model into a simpler glTF for libdragon's mkmodel.

mkmodel keeps vertex colours but ignores a material's base colour, so a model
made of flat-coloured parts would come out white on the N64. This script:

- bakes each part's material colour into a COLOR_0 vertex attribute (for a
  textured part, the texture's average colour times the base colour);
- merges every part into a single mesh, with node transforms applied;
- keeps each propeller (the nodes named Prop.0 to Prop.3 and their children)
  as its own node, centred on its hub, so the game can spin it.

With --reduce RATIO (0 to 1), each part's vertices are welded (smooth
normals, far fewer vertices) and parts of more than 24 triangles are
simplified to about RATIO of their triangles. The N64 draws a few thousand
vertices a frame at most, so the web models need this.

Usage: bake_model.py [--reduce RATIO] input.glb output.glb
"""
import io
import json
import re
import struct
import sys

import numpy as np
from PIL import Image

try:
    import pyfqmr
except ImportError:  # only needed for --reduce below 1
    pyfqmr = None

COMPONENT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16,
             5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
PROP = re.compile(r"^Prop\.(\d+)$")


def read_glb(path):
    data = open(path, "rb").read()
    jlen = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20:20 + jlen])
    off = 20 + jlen
    blen = struct.unpack("<I", data[off:off + 4])[0]
    return gltf, data[off + 8:off + 8 + blen]


def accessor(gltf, binary, idx):
    acc = gltf["accessors"][idx]
    view = gltf["bufferViews"][acc["bufferView"]]
    dtype = np.dtype(COMPONENT[acc["componentType"]])
    width = WIDTH[acc["type"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride", dtype.itemsize * width)
    count = acc["count"]
    out = np.empty((count, width), dtype=dtype)
    for i in range(count):
        s = start + i * stride
        out[i] = np.frombuffer(binary, dtype=dtype, count=width, offset=s)
    return out


def local_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
    t = np.array(node.get("translation", [0, 0, 0]), dtype=np.float64)
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    s = np.array(node.get("scale", [1, 1, 1]), dtype=np.float64)
    r = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    m = np.eye(4)
    m[:3, :3] = r * s
    m[:3, 3] = t
    return m


def texture_average(gltf, binary, tex_index):
    image = gltf["images"][gltf["textures"][tex_index]["source"]]
    view = gltf["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    png = binary[start:start + view["byteLength"]]
    img = Image.open(io.BytesIO(png)).convert("RGBA")
    px = np.asarray(img, dtype=np.float64) / 255.0
    # Average in linear light so the result matches the texture's look.
    lin = np.where(px[..., :3] <= 0.04045, px[..., :3] / 12.92,
                   ((px[..., :3] + 0.055) / 1.055) ** 2.4)
    return np.append(lin.reshape(-1, 3).mean(axis=0), 1.0)


def material_colour(gltf, binary, mat_index, cache):
    if mat_index is None:
        return np.array([0.8, 0.8, 0.8, 1.0])
    if mat_index not in cache:
        pbr = gltf["materials"][mat_index].get("pbrMetallicRoughness", {})
        colour = np.array(pbr.get("baseColorFactor", [1, 1, 1, 1]), dtype=np.float64)
        tex = pbr.get("baseColorTexture")
        if tex is not None:
            colour = colour * texture_average(gltf, binary, tex["index"])
        cache[mat_index] = colour
    return cache[mat_index]


def weld_and_reduce(pos, idx, ratio):
    """Merge duplicate vertices, optionally simplify, return smooth normals."""
    key = np.round(pos / 1e-4).astype(np.int64)
    _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    pos = pos[first]
    tri = inverse.reshape(-1)[idx].reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    if ratio < 1.0 and len(tri) > 24:
        if pyfqmr is None:
            sys.exit("--reduce needs pyfqmr: pip install pyfqmr")
        simp = pyfqmr.Simplify()
        simp.setMesh(pos, tri)
        simp.simplify_mesh(target_count=max(12, int(len(tri) * ratio)), aggressiveness=5,
                           preserve_border=True, verbose=False)
        pos, tri, _ = simp.getMesh()
        pos = np.asarray(pos, dtype=np.float64)
        tri = np.asarray(tri, dtype=np.int64)
    nrm = np.zeros_like(pos)
    face = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    for k in range(3):
        np.add.at(nrm, tri[:, k], face)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    return pos, nrm, tri.reshape(-1)


def bake(src, dst, reduce=None):
    gltf, binary = read_glb(src)
    nodes = gltf["nodes"]
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i

    world = {}

    def world_of(i):
        if i not in world:
            m = local_matrix(nodes[i])
            world[i] = world_of(parent[i]) @ m if i in parent else m
        return world[i]

    def prop_of(i):
        while True:
            m = PROP.match(nodes[i].get("name", ""))
            if m:
                return int(m.group(1)), i
            if i not in parent:
                return None, None
            i = parent[i]

    groups = {}  # group name -> {"pos": [], "nrm": [], "col": [], "idx": [], "origin": vec3}
    colours = {}
    for i, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        prop, prop_node = prop_of(i)
        name = "Body" if prop is None else f"Prop{prop}"
        origin = np.zeros(3) if prop is None else world_of(prop_node)[:3, 3]
        g = groups.setdefault(name, {"pos": [], "nrm": [], "col": [], "idx": [], "n": 0, "origin": origin})
        m = world_of(i)
        nm = np.linalg.inv(m[:3, :3]).T
        for prim in gltf["meshes"][n["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                continue
            pos = accessor(gltf, binary, prim["attributes"]["POSITION"]).astype(np.float64)
            nrm = accessor(gltf, binary, prim["attributes"]["NORMAL"]).astype(np.float64)
            pos = (m[:3, :3] @ pos.T).T + m[:3, 3] - origin
            nrm = (nm @ nrm.T).T
            nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
            if "indices" in prim:
                idx = accessor(gltf, binary, prim["indices"]).reshape(-1).astype(np.int64)
            else:
                idx = np.arange(len(pos))
            if np.linalg.det(m[:3, :3]) < 0:  # mirrored part: keep triangles facing out
                idx = idx.reshape(-1, 3)[:, ::-1].reshape(-1)
            if reduce is not None:
                pos, nrm, idx = weld_and_reduce(pos, idx, reduce)
            col = np.tile(material_colour(gltf, binary, prim.get("material"), colours), (len(pos), 1))
            g["pos"].append(pos)
            g["nrm"].append(nrm)
            g["col"].append(col)
            g["idx"].append(idx + g["n"])
            g["n"] += len(pos)

    # Write the output glTF: one mesh per group, nodes under a "Copter" root.
    blob = bytearray()
    views, accessors, meshes, out_nodes = [], [], [], []

    def add(array, ctype, atype, target, minmax=False):
        raw = array.tobytes()
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw), "target": target})
        blob.extend(raw)
        acc = {"bufferView": len(views) - 1, "componentType": ctype, "count": len(array), "type": atype}
        if minmax:
            acc["min"] = array.min(axis=0).tolist()
            acc["max"] = array.max(axis=0).tolist()
        accessors.append(acc)
        return len(accessors) - 1

    order = ["Body"] + sorted(k for k in groups if k != "Body")
    for name in order:
        g = groups[name]
        pos = np.concatenate(g["pos"]).astype(np.float32)
        nrm = np.concatenate(g["nrm"]).astype(np.float32)
        col = np.concatenate(g["col"]).astype(np.float32)
        idx = np.concatenate(g["idx"])
        if len(pos) > 65535:
            sys.exit(f"{name}: too many vertices ({len(pos)})")
        attrs = {
            "POSITION": add(pos, 5126, "VEC3", 34962, minmax=True),
            "NORMAL": add(nrm, 5126, "VEC3", 34962),
            "COLOR_0": add(col, 5126, "VEC4", 34962),
        }
        ind = add(idx.astype(np.uint16), 5123, "SCALAR", 34963)
        meshes.append({"name": name, "primitives": [{"attributes": attrs, "indices": ind, "mode": 4}]})
        out_nodes.append({"name": name, "mesh": len(meshes) - 1,
                          "translation": [float(v) for v in g["origin"]]})
        print(f"  {name}: {len(pos)} vertices, {len(idx) // 3} triangles")

    out_nodes.append({"name": "Copter", "children": list(range(len(out_nodes)))})
    out = {
        "asset": {"version": "2.0", "generator": "cluck-drop bake_model.py"},
        "scene": 0,
        "scenes": [{"nodes": [len(out_nodes) - 1]}],
        "nodes": out_nodes,
        "meshes": meshes,
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
    }
    js = json.dumps(out, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    while len(blob) % 4:
        blob.append(0)
    with open(dst, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))


if __name__ == "__main__":
    args = sys.argv[1:]
    ratio = None
    if len(args) == 4 and args[0] == "--reduce":
        ratio = float(args[1])
        args = args[2:]
    if len(args) != 2:
        sys.exit(__doc__)
    bake(args[0], args[1], ratio)
