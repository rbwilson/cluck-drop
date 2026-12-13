#!/usr/bin/env python3
"""Draws the N64 grass texture: the web game's grass, an 8x8 checker of
near-whites with darker flecks (64 px there, 32 px here). The terrain's vertex
colours tint it green. Usage: make_grass.py output.png"""
import random
import sys
from PIL import Image

random.seed(7)
im = Image.new('RGB', (32, 32))
px = im.load()
for i in range(8):
    for j in range(8):
        v = (236 if (i + j) % 2 else 255) - random.random() * 14
        for x in range(4):
            for y in range(4):
                px[i * 4 + x, j * 4 + y] = (int(v),) * 3
for k in range(80):
    x, y = random.randrange(32), random.randrange(31)
    for yy in (y, y + 1):
        c = px[x, yy][0]
        d = int(c * (1 - random.random() * .12))
        px[x, yy] = (d, d, d)
im.save(sys.argv[1])
