#!/usr/bin/env python3
"""Turn a level exported from the web game into an N64 world file.

Input: the JSON written by tools/export/export_world.js (the web game's static scene
as world-space triangles, grouped into terrain, scenery, textured scenery and
water). Output: a binary .world file the N64 game loads from ROM.

What it does:
- bakes the web game's lighting into vertex colours: the same hemisphere light
  (sky white, ground green, 0.8) and sun (warm white, 0.8, from 80,120,50) that
  three.js applies, so the N64 needs no lighting at run time;
- rebuilds the terrain grid (5 m spacing, as in the web game), then splits it
  into 50 m chunks, each in a near and a far version, simplified where the ground is flat, keeping
  detail on slopes and mesa edges; tile borders are kept so tiles still meet;
- sorts scenery triangles into the same tiles;
- stores a height grid for flying and landing, the lake, fog and sky colours.

Usage: world_build.py level.json out.world
"""
import gzip
import json
import struct
import sys

import numpy as np

try:
    import pyfqmr
except ImportError:
    sys.exit("world_build.py needs pyfqmr: pip install pyfqmr")

HEMI_SKY = np.array([1.0, 1.0, 1.0])
HEMI_GROUND = np.array([0x4d, 0x7a, 0x2a]) / 255.0
HEMI_K = 0.8
SUN = np.array([0xff, 0xf2, 0xd0]) / 255.0 * 0.8
SUN_DIR = np.array([80.0, 120.0, 50.0])
SUN_DIR /= np.linalg.norm(SUN_DIR)

TILE = 50.0           # chunk size in metres
UNITS = 16.0          # positions are stored as int16 sixteenths of a metre
TEX_REPEAT = 8.0      # the grass texture repeats every 8 m, as in the web game
TEX_BITS = 8          # texture coordinates are stored with 8 fractional bits


def light(albedo, normal):
    """three.js r128 Lambert lighting with the web game's lights (linear colour)."""
    up = normal[:, 1:2]
    hemi = (HEMI_GROUND + (HEMI_SKY - HEMI_GROUND) * (0.5 * up + 0.5)) * HEMI_K
    sun = np.clip(normal @ SUN_DIR, 0, None)[:, None] * SUN
    return np.clip(albedo * (hemi + sun), 0, 1)


def to_u8(c):
    return np.clip(np.round(c * 255), 0, 255).astype(np.uint8)


def build_terrain_grid(g):
    pos = np.array(g["pos"], dtype=np.float64).reshape(-1, 3)
    nrm = np.array(g["nrm"], dtype=np.float64).reshape(-1, 3)
    col = np.array(g["col"], dtype=np.float64).reshape(-1, 3)
    xs = np.unique(np.round(pos[:, 0], 2))
    zs = np.unique(np.round(pos[:, 2], 2))
    n = len(xs)
    assert n == len(zs), "terrain is not a square grid"
    x0, step = xs[0], xs[1] - xs[0]
    ix = np.round((pos[:, 0] - x0) / step).astype(int)
    iz = np.round((pos[:, 2] - x0) / step).astype(int)
    hgt = np.zeros((n, n))
    lit = np.zeros((n, n, 3))
    hgt[iz, ix] = pos[:, 1]
    lit[iz, ix] = light(col, nrm)
    return x0, step, hgt, lit


def bilinear(grid, x0, step, x, z):
    n = grid.shape[0]
    fx = np.clip((x - x0) / step, 0, n - 1.001)
    fz = np.clip((z - x0) / step, 0, n - 1.001)
    i, j = fx.astype(int), fz.astype(int)
    tx, tz = fx - i, fz - j
    if grid.ndim == 3:
        tx, tz = tx[:, None], tz[:, None]
    a = grid[j, i] * (1 - tx) + grid[j, i + 1] * tx
    b = grid[j + 1, i] * (1 - tx) + grid[j + 1, i + 1] * tx
    return a * (1 - tz) + b * tz


def terrain_tile(x0, step, hgt, lit, tx0, tz0, ratio):
    """One tile of terrain: a grid patch, simplified where flat."""
    n = hgt.shape[0]
    i0 = int(round((tx0 - x0) / step))
    j0 = int(round((tz0 - x0) / step))
    cells = int(round(TILE / step))
    i1, j1 = min(i0 + cells, n - 1), min(j0 + cells, n - 1)
    if i1 <= i0 or j1 <= j0:
        return None
    ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
    w = i1 - i0 + 1
    verts = np.stack([x0 + ii * step, hgt[jj, ii], x0 + jj * step], axis=-1).reshape(-1, 3)
    tris = []
    for j in range(j1 - j0):
        for i in range(i1 - i0):
            a, b, c, d = j * w + i, j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1
            tris += [(a, c, b), (b, c, d)]
    tris = np.array(tris)
    simp = pyfqmr.Simplify()
    simp.setMesh(verts, tris)
    simp.simplify_mesh(target_count=max(8, int(len(tris) * ratio)), aggressiveness=7,
                       preserve_border=True, verbose=False)
    v, t, _ = simp.getMesh()
    v = np.asarray(v, dtype=np.float64)
    t = np.asarray(t, dtype=np.int64)
    # Colours come from the full-detail grid, so simplifying keeps the look.
    c = bilinear(lit, x0, step, v[:, 0], v[:, 2])
    return v, t, c


def pack_terrain(v, t, c, tx0, tz0):
    out = bytearray()
    out += struct.pack(">HH", len(v), len(t) * 3)
    for p, col in zip(v, to_u8(c)):
        # One texture repeat every TEX_REPEAT metres, counted from the tile corner.
        s = (p[0] - tx0) / TEX_REPEAT * (1 << TEX_BITS)
        u = (p[2] - tz0) / TEX_REPEAT * (1 << TEX_BITS)
        out += struct.pack(">hhhhhhBBBB", int(round(p[0] * UNITS)), int(round(p[1] * UNITS)),
                           int(round(p[2] * UNITS)), 0, int(round(s)), int(round(u)),
                           col[0], col[1], col[2], 255)
    for tri in t:
        out += struct.pack(">HHH", *tri)
    return out


def simplify_scenery(pos, col, ratio):
    """Simplify a chunk's scenery (flat triangle soup) for the distant view:
    weld by position, simplify, then give each new triangle the colour of the
    nearest original triangle."""
    if ratio >= 1 or len(pos) < 3 * 24:
        return pos, col
    q = np.round(pos * UNITS).astype(np.int64)
    uniq, inv = np.unique(q, axis=0, return_inverse=True)
    verts = uniq.astype(np.float64) / UNITS
    tris = inv.reshape(-1, 3)
    simp = pyfqmr.Simplify()
    simp.setMesh(verts, tris)
    simp.simplify_mesh(target_count=max(8, int(len(tris) * ratio)), aggressiveness=7,
                       preserve_border=False, verbose=False)
    v, t, _ = simp.getMesh()
    v = np.asarray(v, dtype=np.float64)
    t = np.asarray(t, dtype=np.int64)
    if not len(t):
        return pos[:0], col[:0]
    newp = v[t]                                   # (k, 3, 3)
    oc = pos.reshape(-1, 3, 3).mean(1)
    occ = col.reshape(-1, 3, 3).mean(1)
    nc = newp.mean(1)
    near = np.empty(len(nc), dtype=np.int64)
    for a in range(0, len(nc), 512):              # nearest original triangle
        d = ((nc[a:a + 512, None, :] - oc[None, :, :]) ** 2).sum(-1)
        near[a:a + 512] = d.argmin(1)
    newc = np.repeat(occ[near][:, None, :], 3, axis=1)
    return newp.reshape(-1, 3), newc.reshape(-1, 3)


def pack_objects(blob, pos, col):
    """Append scenery: a vertex count, padding to a 4-byte boundary, the vertices."""
    out = blob
    out += struct.pack(">H", len(pos))
    while len(out) % 4:
        out.append(0)
    for p, c in zip(pos, to_u8(col)):
        out += struct.pack(">hhhhBBBB", int(round(p[0] * UNITS)), int(round(p[1] * UNITS)),
                           int(round(p[2] * UNITS)), 0, c[0], c[1], c[2], 255)
    return out


def main(src, dst, ratio=0.35, scenery_ratio=0.7):
    level = json.load(gzip.open(src, "rt") if src.endswith(".gz") else open(src))
    groups = level["groups"]
    x0, step, hgt, lit = build_terrain_grid(groups["terrain"])
    n = hgt.shape[0]
    extent = x0 + (n - 1) * step

    # Scenery: everything else that isn't water, lit per vertex.
    pos, col = [], []
    for name in ("static", "textured"):
        if name in groups:
            g = groups[name]
            p = np.array(g["pos"], dtype=np.float64).reshape(-1, 3)
            nn = np.array(g["nrm"], dtype=np.float64).reshape(-1, 3)
            c = np.array(g["col"], dtype=np.float64).reshape(-1, 3)
            pos.append(p)
            col.append(light(c, nn))
    pos = np.concatenate(pos)
    col = np.concatenate(col)
    centre = pos.reshape(-1, 3, 3).mean(axis=1)
    # Drop scenery outside the terrain (the far ring of distant props, if any).
    keep = (np.abs(centre[:, 0]) < extent) & (np.abs(centre[:, 2]) < extent)
    # Drop triangles with no area once snapped to the N64's grid (cone tips and
    # the like): they draw nothing, and clipping them can hang the RSP.
    q = np.round(pos * UNITS).reshape(-1, 3, 3)
    area = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1)
    flat = area < 1.0
    print(f"  dropped {int((flat & keep).sum())} zero-area scenery triangles")
    keep &= ~flat

    tiles_x = int(np.ceil((extent - x0) / TILE))
    tiles = []
    totals = np.zeros(4, dtype=int)
    for tz in range(tiles_x):
        for tx in range(tiles_x):
            tx0, tz0 = x0 + tx * TILE, x0 + tz * TILE
            inside = keep & (centre[:, 0] >= tx0) & (centre[:, 0] < tx0 + TILE) \
                & (centre[:, 2] >= tz0) & (centre[:, 2] < tz0 + TILE)
            idx = np.repeat(np.nonzero(inside)[0] * 3, 3) + np.tile([0, 1, 2], int(inside.sum()))
            sp, sc = pos[idx], col[idx]
            ter_y = None
            blob = bytearray()
            # Two levels of detail: near, and distant (simpler terrain and scenery).
            for lod, (tr, sr) in enumerate(((ratio, scenery_ratio), (ratio * 0.3, scenery_ratio * 0.25))):
                ter = terrain_tile(x0, step, hgt, lit, tx0, tz0, tr)
                if ter is None:
                    blob += struct.pack(">HH", 0, 0)
                else:
                    v, t, c = ter
                    ter_y = (v[:, 1].min(), v[:, 1].max())
                    totals[lod * 2] += len(t)
                    blob += pack_terrain(v, t, c, tx0, tz0)
                lp, lc = simplify_scenery(sp, sc, sr)
                totals[lod * 2 + 1] += len(lp) // 3
                pack_objects(blob, lp, lc)
                while len(blob) % 8:
                    blob.append(0)
            # Bounds for culling: the chunk's footprint and height range.
            y0 = min([ter_y[0]] + ([sp[:, 1].min()] if len(sp) else [])) if ter_y else 0.0
            y1 = max([ter_y[1]] + ([sp[:, 1].max()] if len(sp) else [])) if ter_y else 0.0
            head = struct.pack(">ffff", tx0 + TILE / 2, tz0 + TILE / 2, y0, y1)
            tiles.append(head + bytes(blob))

    lake = level.get("lake", [-70.0, 45.0, 54.0, -3.0])
    horizon = level["horizon"]
    fog = level["fog"]
    head = bytearray(b"CDW2")
    head += struct.pack(">ffffI", x0, step, extent, TILE, n)
    head += struct.pack(">ffff", *lake)
    head += struct.pack(">fff", *horizon)
    head += struct.pack(">ff", *fog)
    head += struct.pack(">I", tiles_x)
    head += struct.pack(">%dh" % (n * n), *np.round(hgt.reshape(-1) * UNITS).astype(int))
    targets = level.get("targets", [])
    head += struct.pack(">I", len(targets))
    for t in targets:
        head += struct.pack(">fff", *t)
    while len(head) % 8:
        head.append(0)
    offsets, at = [], len(head) + 4 * len(tiles)
    while at % 8:
        at += 1
    pad = at - (len(head) + 4 * len(tiles))
    for t in tiles:
        offsets.append(at)
        at += len(t)
    with open(dst, "wb") as f:
        f.write(head)
        f.write(struct.pack(">%dI" % len(offsets), *offsets))
        f.write(b"\0" * pad)
        for t in tiles:
            f.write(t)
    print(f"  {tiles_x}x{tiles_x} chunks of {TILE:.0f} m; near: terrain {totals[0]}, scenery {totals[1]} "
          f"triangles; far: terrain {totals[2]}, scenery {totals[3]}; {at // 1024} KB")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
