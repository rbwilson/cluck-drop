# Cluck Drop for the Nintendo 64

A Nintendo 64 version of Cluck Drop, written in C with [libdragon](https://github.com/DragonMinded/libdragon). It builds a ROM, `cluckdrop.z64`, that runs on N64 hardware, on a flash cartridge or in an accurate emulator such as [ares](https://ares-emu.net/).

## Where it is

Milestone 2: the real Farm. It needs the **N64 Expansion Pak** (8 MB). Without one, it says so and stops.

- The world is the web game's own Farm, exported from the running game: the same terrain shape and colours, grass texture, trees, barn, cottage, windmill, fences and farmer, lit the way three.js lights them (baked into the vertices).
- Flight and the chase camera use the web game's numbers. The title screen orbits Cluck as the web menu does. Press **Start** to fly.
- The world is cut into 50 m chunks. Only chunks in view are drawn, and distant ones use a simplified version.
- Fog starts at 60 m and closes at 180 m. The web game uses 120 m to 420 m, but the N64 can't draw that much.
- It runs at about 10–12 frames a second in ares. libdragon's OpenGL draws about 60,000 triangles a second; the next step is a faster renderer (Tiny3D).

Not yet: dropping eggs, scoring, waves, sound, the other flyers and levels. The targets aren't placed yet: the export was taken on the menu, before the game places them.

## Controls

| Button | Action |
| --- | --- |
| Stick up / down | Fly forward / back |
| Stick left / right | Turn |
| C-up / C-down | Climb / descend |
| Start | Take over from the title screen; after that, start again |

## How the chicken gets onto the N64

The model is the same `chicken_copter.glb` the web game uses. `tools/bake_model.py` prepares it for libdragon's model converter, `mkmodel`:

- It bakes each part's colour into the vertices (mkmodel ignores material colours).
- It merges the parts into one mesh, keeping the four propellers separate so they can spin.
- With `--reduce 0.2` it welds each part's vertices and simplifies the larger parts, so the N64 can draw it quickly.

The Makefile runs the baker and then `mkmodel` automatically.

## How the world gets onto the N64

1. `tools/export/export_world.js` opens the web game in a headless browser (Playwright) and collects every mesh that stays still: terrain, scenery and their colours. It writes `data/farm.json.gz`, which is committed, so building doesn't need a browser. Rerun it when the web Farm changes:

   ```bash
   node tools/export/export_world.js farm | gzip -9n > data/farm.json.gz
   ```

2. `tools/world_build.py` bakes the lighting into vertex colours. It cuts the world into 50 m chunks, each in a near and a far version, simplified with pyfqmr. It writes `filesystem/farm.world`. The Makefile runs it.
3. `tools/make_grass.py` draws the grass texture.

## Building

You need:

- **The libdragon toolchain and the libdragon `preview` branch** (the 3D and model APIs are on it), installed with `N64_INST` pointing at the install folder. The toolchain builds from source with libdragon's `tools/build-toolchain.sh`.
- **Python 3 with numpy, Pillow and pyfqmr:** `pip install numpy pillow pyfqmr`.

```bash
export N64_INST=/opt/libdragon
```

```bash
git clone -b preview https://github.com/DragonMinded/libdragon.git
```

```bash
cd libdragon && ./tools/build-toolchain.sh && make install tools-install
```

Then, in this folder:

```bash
make
```

This writes `cluckdrop.z64`. `make clean` removes the build.

## Files

- `src/main.c`: the game.
- `tools/bake_model.py`: prepares web models for the N64.
- `tools/export/`: exports a level from the web game.
- `tools/world_build.py`: turns an export into an N64 world file.
- `tools/make_grass.py`: draws the grass texture.
- `data/farm.json.gz`: the exported Farm.
- `Makefile`: builds the ROM, baking and converting the model on the way.
