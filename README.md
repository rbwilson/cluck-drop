# Cluck Drop

An N64-style 3D browser game. Fly a quadcopter with a chicken strapped underneath, and drop egg bombs on bullseye targets across a low-poly landscape of hills, mesas and a lake.

**Play it:** https://cluck-drop.vercel.app/

## How to play

| Key | Action |
| --- | --- |
| ↑ ↓ | Fly forward / back |
| ← → | Turn left / right |
| W S (or Q E) | Climb / descend |
| Space | Drop an egg (only while flying) |
| L | Land / take off |
| Esc or P | Pause (resume or quit to the main menu) |
| G | Retro low resolution on / off |

On the main menu, ← → pick your flyer:

- **Cluck**: a white hen in an aviator cap and goggles.
- **Midnight**: a fluffy black silkie with a pom-pom crest and a red scarf.
- **Rusty**: a brown rooster with a solid gold head and neck, a tall red comb, a sweeping green-black tail, spurs and aviator shades.

On a phone or tablet, use the on-screen stick and the climb, descend and EGG buttons, the LAND / FLY button, and the II button to pause. The game also pauses when you switch tabs.

- Hit the yellow centre of a bullseye for 100 points. Hits in a row build a combo of up to ×5.
- Clear all eight targets to start the next wave.
- Tractors tow bonus targets worth double points. Aim ahead of them.
- Some targets arrive in wooden crates: the first egg cracks the crate, the second scores. One crate in wave 1, rising to four.
- The farmer's blue pickup laps the dirt road round the farm. It's faster than the tractors and worth triple points.
- Wind pushes falling eggs and gets stronger each wave. The arrow under the radar shows which way it blows.
- Golden eggs score triple.

## Landing

Land and the copter packs away: the arms fold in, a canvas backpack's lid flips open, the copter drops inside and the lid shuts. Taking off runs it in reverse. Cluck, Midnight and Rusty all wear the pack, a small one lying flat on the back.

Pick a **Ride** on the menu: the quadcopter, or a **jet pack**, twin red rocket tanks strapped to the chicken's back with flames that grow as you speed up and a smoke trail. The jet pack is the fastest ride but slides wide in the turns, and it roars. Or take the **stunt plane**: a fat little red-and-cream prop plane with the chicken in its open cockpit. It's always cruising (up and down set the speed), turns tight, and its eggs drop nearly straight down, so it's as easy to aim as the copter. Or float off under a **bunch of balloons** in every colour, tied to the chicken's back: they bob and trail behind as you go but fly exactly like the copter, deflate with a squeak when you land, and puff back up for take-off. Link straight to a ride with `?drone=balloons`, `?drone=jet` or `?drone=plane`.

## Recording a video

Turn on **Clean screen** to record gameplay without the HUD: open the pause menu and tap **Clean screen**, press **H** on a keyboard, or open the game with `?rec` on the end of the link (https://cluck-drop.vercel.app/?rec). It hides the score, wave counter, radar, wind, height and hints. On a phone the touch controls turn invisible but still work where they always are. The pause button stays as a faint ghost so you can turn clean screen off again. On iPhone, start the screen recording from Control Centre, then tap the game to play.

## The lake

On the Farm the lake is see-through, with fish swimming in little schools under the surface. You can land on it ("Splashdown!"): the copter packs away and the chicken floats, bobbing on the water and paddling a bit slower than it walks, with ripples spreading behind it. Fish dart away when you paddle near them, and every few seconds one leaps out of the water with a splash. Drop an egg in the lake and the fish nearest the splash leap out in fright. Paddle to the shore and you wade out onto the sand, or press L to take off from the water. (On Snowy Peaks the lake is frozen solid.)

## Camera

Press C (or tap the camera button under pause) to switch between three views: behind the chicken, in front looking back at its face, and from the side. It works flying and walking; indoor rooms keep their fixed cameras.

## Indoors

Walk into the coop or the barn (or, on Snowy Peaks, the igloo or the ice cave) and the screen fades into a room of its own with a fixed camera, hand-painted textures and furniture. The coop has the nest boxes, a roosting ladder, a cushion bed, a window onto the hills and a portrait of a proud hen; the barn has a hayloft, a cow in her stall and tools on the wall. The chicken is drawn smaller indoors so it fits the furniture. Walk back to the glowing doorway to go outside.

## Levels

- **Farm**: green hills, mesas, a lake, tractors and the farmer's pickup.
- **Snowy Peaks**: open to everyone. Pick it on the menu under "Level".
- **Aloha Island**: a tropical island in an open ocean. A volcano with lava and smoke, palm-fringed beaches, tiki statues and outrigger canoes paddling round the island with bullseyes on deck (double points). The sea is clear and turquoise: schools of fish, sharks with their fins out and pods of leaping dolphins. Egg the water and they scatter or jump. Wade in the shallows; out of your depth the chicken floats and paddles, and a cocky shark comes for it: it circles, jeers, then lunges. If it gets you it is game over (and it burps). A big, goofy humpback whale (knobbly head, long white flippers, broad flukes) swims laps out past the canoes: land on its back and it gives the chicken a ride, chatting, humming and waving a flipper or its tail. Its spout sometimes launches a surprised fish, and when nobody is aboard it breaches. The volcano crater holds a pool of lava: land in it and the chicken is roasted. Home is a thatched bamboo beach hut with a deck, tiki torches, surfboards and a beach umbrella; the window inside looks out to sea. Link straight to it with `?level=isle`.
  - Targets sit on mountain summits as well as down in the valleys, so drop heights vary a lot.
  - A gondola rides a cable up the mountain with a bullseye on its roof, worth triple points.
  - Home is an igloo and the ice cave is dug into the cliff of the mountain behind the yard; a snowmobile laps the trail round the yard, and crates become ice blocks. No tractors up here.
  - Walk into the igloo or the cave and the screen fades into a room of its own with a fixed camera: a snug igloo with nest boxes, a bed, a rug and a painting of the farm, and an ice cavern with a frozen waterfall, glowing crystals and a golden-egg nest. The glowing exit takes you back outside.
  - A yeti, four times the chicken's height, is locked in a cell of iron bars at the back of the ice cave. He roars when you come close. Step on the big red DO NOT PRESS button and the gate lifts: he lumbers after you, and if he catches you he throws you out of the cave. He's back in his cell the next time you go in.
  - The wind is stronger and gusty, and snow squalls blow in now and then and cut down how far you can see.
  - Snowmen, a colony of penguins on the frozen lake, two polar bears and skiers. An egg knocks a snowman's hat off, sends a penguin belly-sliding away and makes a polar bear rear up and roar. None of them score.
- Your best wave on each level is saved on the device.
- Add `?level=snow` to the end of the address to link straight to Snowy Peaks (`?level=farm` goes back).

## Life around the map

Non-player characters live in the world. They don't change your score; they just react.

- **Scarecrows** stand in the fields and turn to watch you when you fly low. Egg one and it spins and loses its hat.
- **Foxes** roam the far fields, sniffing the grass. Egg one and it yips and bolts.
- **People** wander the fields and the farm and wave when you fly by. Egg one and they shout "Hey!", shake a fist and wear the egg for a while. Walk past them on foot and they say hello.

## Home: the farm

Your chicken lives on a farm, marked with a house on the radar. You start the game above it.

- Press **L** to land anywhere that isn't water or a roof. The chicken touches down and folds the quadcopter into a backpack.
- Walk with the arrow keys. Visit the coop (home: a bed, nest boxes, a perch) and the big red barn (hay bales, stalls, a water trough). Roofs hide when you go inside.
- Walk past the nest boxes in the coop to load a golden egg for your next drop.
- Press **L** again outside to unfold the copter and take off.

## Files

- `index.html`: the whole game (Three.js, loaded from a CDN).
- `chicken_copter.js`, `chicken_silkie.js`, `chicken_rooster.js`: the three player models (Cluck, Midnight and Rusty), binary glTF encoded as base64 so the game also works when `index.html` is opened straight from disk.
- `chicken_copter.glb`, `chicken_silkie.glb`, `chicken_rooster.glb`: the same models as plain glTF files.
- `chicken_copter.py`: the Blender script that builds the models. Run it in Blender's Scripting tab. Set `CHARACTER` at the top to `"classic"`, `"silkie"` or `"rooster"`.
- `farmer.py`, `farmer.glb`, `farmer.js`: the farmer who wanders the yard (straw hat, grey beard, plaid shirt, suspenders and work boots). `farmer.py` builds him in Blender and exports the `.glb` itself when run from a shell.
- `yeti.py`, `yeti.glb`, `yeti.js`: the yeti in the ice cave (shaggy white fur, blue-grey face, hands and feet, fangs and a jaw that drops open to roar). Built and exported the same way as the farmer.

## Run it locally

Open `index.html` in a browser, or serve the folder:

```bash
python3 -m http.server 8000
```

Then visit http://localhost:8000. An internet connection is needed for the 3D library and fonts.

## Updating the model

1. Change `chicken_copter.py` and run it in Blender, or edit the model by hand.
2. Export as glTF Binary (`.glb`) to `chicken_copter.glb` (or `chicken_silkie.glb` or `chicken_rooster.glb`). The script places Midnight 2.2 m and Rusty 4.4 m to the side so all three fit in one scene; set `SIDE_X_OVERRIDE = 0.0` before running it for the export.
3. Rebuild the JavaScript wrapper (for Midnight, swap in `chicken_silkie` and `SILKIE_GLB`; for Rusty, `chicken_rooster` and `ROOSTER_GLB`):

```bash
python3 -c "import base64; d=open('chicken_copter.glb','rb').read(); open('chicken_copter.js','w').write('// Chicken Copter model (binary glTF exported from Blender), base64-encoded\nwindow.CHICKEN_GLB=\"'+base64.b64encode(d).decode()+'\";\n')"
```

### The farmer

```bash
blender -b -P farmer.py -- farmer.glb
```

```bash
python3 -c "import base64; d=open('farmer.glb','rb').read(); open('farmer.js','w').write('// Farmer model (binary glTF exported from Blender by farmer.py), base64-encoded\nwindow.FARMER_GLB=\"'+base64.b64encode(d).decode()+'\";\n')"
```

His arms, legs and head hang from pivots named `Farmer_ArmL`, `Farmer_ArmR`, `Farmer_LegL`, `Farmer_LegR` and `Farmer_Head`, which the game swings to make him walk and wave. Keep those names and joint positions if you change him.

### The yeti

```bash
blender -b -P yeti.py -- yeti.glb
```

```bash
python3 -c "import base64; d=open('yeti.glb','rb').read(); open('yeti.js','w').write('// Yeti model (binary glTF exported from Blender by yeti.py), base64-encoded\nwindow.YETI_GLB=\"'+base64.b64encode(d).decode()+'\";\n')"
```

The game moves him by pivots named `Yeti_ArmL`, `Yeti_ArmR`, `Yeti_LegL`, `Yeti_LegR`, `Yeti_Head` and `Yeti_Jaw`, and scales him to four times the chicken's height.

## Brand

`brand/` holds the logo (`logo.png`, transparent), the square avatar (`avatar.png`), app icons (`icon-32/180/512.png`) and the link-preview card (`share.png`). `brand/render.html?k=logo` or `?k=avatar` renders the logo and avatar from the real chicken model, for screenshotting at 1600×720 or 1024×1024.

## License

All rights reserved. See [LICENSE](LICENSE). Privacy policy: https://cluck-drop.vercel.app/privacy.html
