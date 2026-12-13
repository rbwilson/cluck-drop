"""Pack meshes for Tiny3D.

Tiny3D transforms vertices into a 70-entry cache on the RSP and draws
triangles that index into it. This module welds a mesh, orders its triangles
so neighbours stay together, cuts it into batches that each fit the cache,
and writes each batch as Tiny3D's own packed vertex format, so the game can
hand the bytes straight to t3d_vert_load.

A packed mesh (big-endian, 8-byte aligned throughout):
    u32 batch count, u32 triangle count
    per batch:
        u16 vertex count, u16 triangle count, u32 0
        T3DVertPacked x ceil(vertices / 2)     (32 bytes per pair)
        u8 x 3 per triangle (local indices), padded to 8 bytes
"""
import struct

import numpy as np

CACHE = 70


def pack_normal(n):
    """Tiny3D's 5,6,5 normal (t3d_vert_pack_normal)."""
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    x = np.clip(np.round(n[:, 0] * 15.5), -16, 15).astype(np.int64) & 0x1F
    y = np.clip(np.round(n[:, 1] * 31.5), -32, 31).astype(np.int64) & 0x3F
    z = np.clip(np.round(n[:, 2] * 15.5), -16, 15).astype(np.int64) & 0x1F
    return (x << 11) | (y << 5) | z


def _morton(c):
    """Interleave the bits of two 10-bit grid coordinates."""
    out = np.zeros(len(c), dtype=np.int64)
    for b in range(10):
        out |= ((c[:, 0] >> b) & 1) << (2 * b)
        out |= ((c[:, 1] >> b) & 1) << (2 * b + 1)
    return out


def weld(pos, col, uv=None, nrm=None):
    """Turn a triangle soup (3 rows per triangle) into indexed form, merging
    vertices whose stored values are identical."""
    keys = [pos, col]
    if uv is not None:
        keys.append(uv)
    if nrm is not None:
        keys.append(nrm[:, None])
    k = np.concatenate([a.astype(np.int64) for a in keys], axis=1)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    sel = lambda a: None if a is None else a[first]
    return sel(pos), sel(col), sel(uv), sel(nrm), inv.reshape(-1, 3)


def pack(pos, col, tris, uv=None, nrm=None, cell=None):
    """pos: int16 (N,3) in model units; col: uint8 (N,4); tris: (M,3);
    uv: int16 (N,2) in 10.5 texels; nrm: uint16 (N,) packed normals.
    cell: grid size (model units) used to order triangles for locality."""
    tris = np.asarray(tris, dtype=np.int64).reshape(-1, 3)
    out = bytearray(struct.pack(">II", 0, len(tris)))
    if not len(tris):
        return bytes(out)
    # Order triangles along a Z-curve so each batch covers a compact patch.
    cent = pos[tris].mean(axis=1)
    if cell is None:
        span = np.ptp(cent[:, [0, 2]], axis=0).max()
        cell = max(span / 64.0, 1e-6)
    g = np.floor((cent[:, [0, 2]] - cent[:, [0, 2]].min(axis=0)) / cell).astype(np.int64)
    order = np.lexsort((cent[:, 1], _morton(np.clip(g, 0, 1023))))
    tris = tris[order]

    batches = []
    cur, local = [], {}
    for t in tris:
        new = [v for v in dict.fromkeys(t.tolist()) if v not in local]
        if len(local) + len(new) > CACHE:
            batches.append((list(local), cur))
            cur, local = [], {}
            new = list(dict.fromkeys(t.tolist()))
        for v in new:
            local[v] = len(local)
        cur.append([local[v] for v in t.tolist()])
    if cur:
        batches.append((list(local), cur))

    zero2 = np.zeros(2, dtype=np.int64)
    for verts, btris in batches:
        out += struct.pack(">HHI", len(verts), len(btris), 0)
        vs = verts + ([verts[-1]] if len(verts) % 2 else [])
        for a, b in zip(vs[0::2], vs[1::2]):
            na = int(nrm[a]) if nrm is not None else 0
            nb = int(nrm[b]) if nrm is not None else 0
            sa = uv[a] if uv is not None else zero2
            sb = uv[b] if uv is not None else zero2
            out += struct.pack(">hhhH", *(int(x) for x in pos[a]), na)
            out += struct.pack(">hhhH", *(int(x) for x in pos[b]), nb)
            out += bytes(int(x) for x in col[a]) + bytes(int(x) for x in col[b])
            out += struct.pack(">hhhh", int(sa[0]), int(sa[1]), int(sb[0]), int(sb[1]))
        for t in btris:
            out += bytes(t)
        while len(out) % 8:
            out.append(0)
    struct.pack_into(">I", out, 0, len(batches))
    return bytes(out)
