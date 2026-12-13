#!/usr/bin/env python3
"""Turn a model baked by bake_model.py into a Tiny3D-ready .mesh file.

Each part (Body, then the propellers Prop0..Prop3) becomes a packed mesh (see
n64mesh.py) with vertex colours and packed normals, so the N64 can light it.

File (big-endian): "CDM1", u32 part count, then per part: char name[8],
f32 origin[3], f32 scale (model units per stored unit), the packed mesh.

Usage: model_build.py baked.glb out.mesh
"""
import struct
import sys

import numpy as np

import n64mesh
from bake_model import accessor, read_glb


def main(src, dst):
    gltf, binary = read_glb(src)
    parts = []
    for node in gltf["nodes"]:
        if "mesh" not in node:
            continue
        prim = gltf["meshes"][node["mesh"]]["primitives"][0]
        a = prim["attributes"]
        pos = accessor(gltf, binary, a["POSITION"]).astype(np.float64)
        nrm = accessor(gltf, binary, a["NORMAL"]).astype(np.float64)
        col = accessor(gltf, binary, a["COLOR_0"]).astype(np.float64)
        idx = accessor(gltf, binary, prim["indices"]).reshape(-1, 3).astype(np.int64)
        parts.append((node["name"], node.get("translation", [0, 0, 0]), pos, nrm, col, idx))

    # One fixed-point scale for every part. Finer than 1/128 would leave the
    # drawing matrix's scale too small for Tiny3D's 16.16 fixed point.
    biggest = max(np.abs(p[2]).max() for p in parts)
    units = min(128, 2 ** int(np.floor(np.log2(30000 / biggest))))
    out = bytearray(b"CDM1" + struct.pack(">I", len(parts)))
    for name, origin, pos, nrm, col, idx in parts:
        q = np.round(pos * units).astype(np.int64)
        c = np.clip(np.round(col[:, :4] * 255), 0, 255).astype(np.int64)
        if c.shape[1] == 3:
            c = np.concatenate([c, np.full((len(c), 1), 255)], 1)
        mesh = n64mesh.pack(q, c, idx, nrm=n64mesh.pack_normal(nrm))
        out += name.encode()[:8].ljust(8, b"\0") + struct.pack(">4f", *origin, 1.0 / units)
        out += mesh
        nb = struct.unpack(">I", mesh[:4])[0]
        print(f"  {name}: {len(idx)} triangles in {nb} batches")
    open(dst, "wb").write(out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
