# Level data, graphics and sound

Keep neighborhood differences in level definitions. Each definition supplies the route speed, quota, house placements, UFO spawn distances and firing parameters. Use the same flight update for all three towns. A weaving UFO adds a vertical oscillation to its crossing path. A second shot in a volley changes the firing schedule. Neither needs a separate game loop. [Level definitions](../../src/levels.py) · [Firing schedules](../technical-writeups/algorithms.md)

## A house has a picture and two kinds of contact

Store houses at fixed route coordinates. Convert a house to screen x by subtracting distance traveled. A released gift keeps its screen x and falls while the roof moves underneath. Apply that same coordinate conversion to rendering and collision or the player will see a parcel score in open sky.

For each bank 1 house cell, keep the painted roof strips, chimney opening, solid rectangles, windows and spark anchor together in its `HouseProfile`. Gifts test the scored surfaces. Santa tests the solids. Drawing a new chimney mouth changes where a delivery should count. Update the profile with the artwork and check both the open sky beside it and the first painted pixel beneath a falling gift. [House profiles](../../src/levels.py) · [Geometry tests](../../tests/integration/test_game_rules.py)

## Actors and effects

Keep the sleigh, saucers, parcels, bolts and effect cels in bank 0. Preserve a sprite’s anchors across animation frames. The nose laser launches at (31, 6) within the sleigh cell, and the gift at (7, 14). If the antlers or hooves move between poses, Rudolph’s nose still needs to meet the laser. Put collision dimensions in the game rules and sprite rectangle selection in the renderer. An effect carries a kind, center and age. Its debris has no collision role. [Bank layout and anchors](../art-direction.md) · [Explosion design](explosions.md)

## Audio events and channels

Emit an event when the simulation commits the corresponding action or transition. The audio dispatcher decides what the player hears if several events arrive together. Reserve channel 0 for the recorded flight loop and channel 1 for the UFO warning. On channel 2, crash takes priority over explosion, then laser. Channel 3 gives chimney, roof and gift release decreasing priority. An ending or level-clear event stops the route audio and plays its own fanfare.

Keep the six recordings under `src/audio/` and their paths and slot assignments in the audio module. The warning, crash and result phrases live in the editable resource bank. Record the release, creator, license and edits for any replacement recording in the credits that travel with the game. [Audio dispatcher](../../src/audio.py) · [Shipped credits](../../src/CREDITS.txt)
