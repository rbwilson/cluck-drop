# Cluck Drop for the Nintendo 64

A Nintendo 64 version of Cluck Drop, written in C with [libdragon](https://github.com/DragonMinded/libdragon). It builds a ROM, `cluckdrop.z64`, that runs on N64 hardware, on a flash cartridge or in an accurate emulator such as [ares](https://ares-emu.net/).

## Where it is

This is the first milestone:

- The title screen shows "Cluck Drop: egg bombs away", with Cluck flying herself in circles over the field. Press **Start** to take over.
- Cluck flies on the quadcopter with spinning propellers. She tilts forward when she flies and banks into turns.
- The field is a checkered landscape of rolling hills with eight bullseye targets on wooden stumps. Distance fog fades it into the sky.
- A shadow under the copter shows where you are over the ground.
- It runs at about 21–24 frames a second in ares, which emulates the console's real speed.

Not yet: dropping eggs, scoring, waves, sound, the other flyers and levels.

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
- With `--reduce 0.4` it welds each part's vertices and simplifies the larger parts. That takes the model from 4,350 vertices to about 900, which the N64 can draw quickly.

The Makefile runs the baker and then `mkmodel` automatically.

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
- `Makefile`: builds the ROM, baking and converting the model on the way.
