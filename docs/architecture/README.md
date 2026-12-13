# Project architecture

Santa vs Aliens runs the same 160 × 120 Python program on desktop and in Pyxel Code Maker. The playfield is small enough that a sleigh, a delivery target, and an approaching UFO must all read in a single glance. The [game spec](../game-spec.md) defines what the player sees. The design below is the implementation brief for Neon.

## Runtime boundaries

| Owner | Responsibility |
| --- | --- |
| `main.py` | The student-facing entry point in Code Maker. Keep the controls and tuning constants near the top. Initialize Pyxel at 30 updates per second, load `my_resource.pyxres` once, register the callbacks, and start the title screen. |
| Game rules | Plain Python owns route progress, the sleigh, houses, presents, shots, UFOs, and the score. One update takes the current controls and advances one tick. Small dataclasses suit entities with position and lifetime. Use lists for active objects and an ordinary function for each rule. |
| Drawing | Read the current state, turn route coordinates into screen pixels, and draw the sky, houses, actors, effects, then HUD. The same state can be drawn twice with the same result. |
| Sound | Consume one-time events from the update, such as a present leaving the sleigh or a chimney delivery. Start the flight loop on entering a level. Gate crash and ending cues on state entry so each plays once. |
| `my_resource.pyxres` | Image banks and editable Pyxel sounds/music. Pack selected recordings alongside this file under `audio/` when using PCM playback. |

These are responsibilities within a small game. Start with named functions in `main.py` so students can change a rule in the browser editor. If extracting a helper module becomes worthwhile, keep it next to `main.py` and exercise the packaged import. Code Maker’s text editor opens `main.py` and its ZIP preserves sibling files. [Code Maker loader and saver](https://github.com/kitao/pyxel/blob/v3.0.6/web/code-maker/index.html)

## One tick in flight

1. Read held directions with `pyxel.btn` and action presses with `pyxel.btnp`. Sample gift and laser independently so both can fire on the same tick.
2. Advance the route by its scroll speed, then move the sleigh within the visible flight area. Keep the entire sleigh team on screen. Store the player in screen coordinates and houses at fixed route coordinates. For a house, `screen_x = route_x - distance_travelled`.
3. Spawn a present at the sleigh’s release point or a shot at Rudolph’s nose. A dropped present keeps its release screen x as it falls. Moving Santa afterward has no effect on it. A high drop therefore needs more lead on an approaching roof. Shots travel right along the nose’s firing line.
4. Advance moving objects, retaining their previous positions. Convert terrain into screen coordinates for contacts. Sweep a projectile across its tick displacement against the target’s movement so a fast shot or a scrolling chimney cannot skip a hit. Choose the earliest contact on its path, giving the opening precedence when chimney and roof coincide. Use compact hull rectangles for Santa and the saucer. Check solid roof profiles and chimneys against Santa’s hull as well.
5. Apply gift deliveries and laser hits before testing Santa against the remaining hazards. Mark each consumed object immediately, then prune the lists after iteration. Only a live UFO awards kill points. Emit a single death event for the first lethal contact with an unprotected sleigh. Begin timed effects at the contact position. Animated debris has no hitbox.
6. Resolve death before testing the end of a level. At route end, close spawns and resolve outstanding presents before checking quota. Emit score and audio events once, during update. Drawing reads the outcome.

## Campaign state and level data

| Lifetime | Owned data |
| --- | --- |
| Campaign | Current level index, total score, remaining lives, cumulative deliveries, chimney bonuses and laser kills |
| Level | Fixed route definition, scroll distance, next spawn index, houses served, local delivery count, active entities and effects |
| Sleigh | Position, previous position, hull, invulnerability timer and reference to the active death effect |

Define the three routes as data with named house profiles, ordered world positions, saucer movement patterns, and firing schedules. Use the same update and collision routines for each neighborhood. A hostile bolt spawns after its saucer’s warning animation and continues on its own. Keep route placements repeatable for collision tests.

**State transitions.** Enter moves from title to flight. A lethal contact enters the dying state and decrements lives on entry. Animate the burst for 23 ticks at 30 Hz while the route and in-flight objects are frozen. With lives remaining, clear hostile bolts, choose a clear respawn position, and resume with 60 protected ticks. Otherwise enter game over. If the route ends after a surviving crash, resolve that level on resuming flight. A quota pass enters level clear or, on the third route, victory. A quota failure enters game over. Enter on level clear loads the next route and preserves campaign data. Enter on either ending initializes a fresh campaign.

## UFO firing

Keep a firing phase and remaining ticks on each firing saucer. At 30 Hz, use this table for the campaign. All bolts head left in screen coordinates and remain at the firing height. Bolt speeds are independent of scroll speed.

| Level | Eligible UFOs | Warning | Bolts per volley | Bolt speed | Cooldown after volley |
| --- | --- | ---: | --- | ---: | ---: |
| Tinsel Lane | Single crossing saucers after the first clear delivery opportunity | 18 ticks | 1 | 2 px/tick | 60 ticks |
| Chimney Row | Weaving saucers | 12 ticks | 1 | 3 px/tick | 45 ticks |
| Midnight Heights | One designated shooter in each staggered pair | 12 ticks | 2, separated by 8 ticks | 3 px/tick | 45 ticks |

After its hull is fully visible and ahead of Santa, a ready saucer starts its warning. Alternate the two charge cels every three ticks and sound the warning once. On expiry emit a bolt from the left rim at its current height. In a double volley keep the rim lit until the second release. Begin cooldown after the last shot. An exploding saucer loses pending releases. Already-fired bolts persist independently until they hit Santa or leave the view. Resolve player laser hits before committing same-tick enemy releases so destroying a charging saucer can interrupt the shot.

Advance each bolt with a swept test against Santa’s hull. A bolt that touches Santa during flashing protection is consumed. Reset all bolts between levels and at respawn. Author enough distance between spawns to see the warning and dodge each pattern. Test a complete warning, a cancelled shot, the eight-tick volley gap, and a lethal bolt crossing between frames.

## Explosion animation

Follow the [explosion algorithms](explosions.md) for the cel holds, fragment trajectories, palette, anchors, and cleanup. UFO destruction and sleigh death use distinct timing tables. The death effect owns the 23-tick transition to respawn or game over.

## Assets and audio

Read dimensions, source rectangles, and attachment points from a small named sprite table. Use the same nose and release anchors for both artwork and projectile origins. A house carries its roof profile and chimney opening along with its sprite. Keep decorative outlines outside the scored surface. See the [sprite layout and generation brief](../art-direction.md).

With the four default audio channels, reserve channels 0 and 1 for route music, 2 for weapon or explosion effects, and 3 for delivery cues. Give the sleigh crash priority on channel 2. Play results music or fanfares after stopping the flight loop. If two cues compete on one tick, play the hit over the shot and the delivery over the release. The chimney cue includes the success sound in its own phrase. For a recording, load a packaged WAV or OGG once with `pyxel.sounds[slot].pcm(path)` and use `pyxel.play`; a recorded music loop needs only channel 0. Convert a selected MP3 during asset preparation. For a tracker arrangement, place its phrases on channels 0 and 1 in the Music Editor. [Pyxel 3.0.6 audio API](https://github.com/kitao/pyxel/blob/v3.0.6/python/pyxel/__init__.pyi) · [Editor manual](https://github.com/kitao/pyxel/blob/v3.0.6/docs/editor-manual.md)

## Packaging and verification

`scripts/package.sh` runs `pyxel package` on `src/santa-vs-aliens/`. The ZIP has one project folder containing `main.py`, `my_resource.pyxres`, the startup marker, and any accompanying runtime files. Use relative asset paths. Put the selected audio credits inside this folder so they travel with a browser download. Research notes and cover art live under `docs/`.

| Check | What to demonstrate |
| --- | --- |
| Python rules | Use fixed placements and scripted input for a fast projectile crossing, chimney precedence, duplicate gifts, and simultaneous shots. Test all four lethal contacts, one life charged on overlap, immunity expiry, and score consistency. |
| Campaign rules | Run the actual level transitions with scripted outcomes at quota and one below. Check final-gift scoring, last-life precedence, both failure reasons, campaign victory, carried score/lives, and clean restart. |
| Packaged runtime | Exercise the extracted ZIP. Load every level and referenced sprite/audio resource, enter flight, and run the death and ending sequences. |
| Browser round trip | Play the packaged campaign through victory in Code Maker and exercise both game-over paths. Hear a music loop with overlapping effects. Change a tuning constant and one sprite pixel, save the ZIP, reload it, and verify both edits and accompanying files survive. |
