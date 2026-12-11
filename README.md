# Cluck Drop

An N64-style 3D browser game. Fly a quadcopter with a chicken in an aviator cap strapped underneath, and drop egg bombs on bullseye targets across a low-poly landscape of hills, mesas and a lake.

**Play it:** https://rbwilson.github.io/cluck-drop/

## How to play

| Key | Action |
| --- | --- |
| ↑ ↓ | Fly forward / back |
| ← → | Turn left / right |
| W S (or Q E) | Climb / descend |
| Space | Drop an egg |
| G | Retro low resolution on / off |

On a phone or tablet, use the on-screen stick and the climb, descend and EGG buttons.

- Hit the yellow centre of a bullseye for 100 points. Hits in a row build a combo of up to ×5.
- Clear all eight targets to start the next wave.
- Tractors tow bonus targets worth double points. Aim ahead of them.
- Wind pushes falling eggs and gets stronger each wave. The arrow under the radar shows which way it blows.
- Golden eggs score triple.

## Files

- `index.html`: the whole game (Three.js, loaded from a CDN).
- `chicken_copter.js`: the player model, a binary glTF encoded as base64 so the game also works when `index.html` is opened straight from disk.
- `chicken_copter.glb`: the same model as a plain glTF file.
- `chicken_copter.py`: the Blender script that builds the model. Run it in Blender's Scripting tab.

## Run it locally

Open `index.html` in a browser, or serve the folder:

```bash
python3 -m http.server 8000
```

Then visit http://localhost:8000. An internet connection is needed for the 3D library and fonts.

## Updating the model

1. Change `chicken_copter.py` and run it in Blender, or edit the model by hand.
2. Export as glTF Binary (`.glb`) to `chicken_copter.glb`.
3. Rebuild the JavaScript wrapper:

```bash
python3 -c "import base64; d=open('chicken_copter.glb','rb').read(); open('chicken_copter.js','w').write('// Chicken Copter model (binary glTF exported from Blender), base64-encoded\nwindow.CHICKEN_GLB=\"'+base64.b64encode(d).decode()+'\";\n')"
```
