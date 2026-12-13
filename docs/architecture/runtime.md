# Runtime and module boundaries

A student who opens the ZIP in Code Maker sees one Python entry point and a resource editor. The interpreter can also import sibling modules. Use that distinction to keep the controls a student wants to change near the top of `main.py`, and give the simulation, rendering and audio separate owners. Keep all six modules directly under `src/` so the imports work on desktop and inside the extracted project.

| Module | What belongs here |
| --- | --- |
| [main.py](../../src/main.py) | Declare the student-facing controls, speeds, starting lives, scores and quotas. Construct the active `Settings` and `GameState`. Initialize Pyxel, load resources and connect the callbacks. |
| [settings.py](../../src/settings.py) | Define the settings type, fixed display and timing constants, and the functions that turn the active bindings into on-screen hints. |
| [levels.py](../../src/levels.py) | Define house geometry, route placements and UFO schedules. Build level definitions using the configured quotas. |
| [game.py](../../src/game.py) | Own `Controls`, mutable game state, collisions, scoring and campaign transitions. Return the events produced by one update. |
| [render.py](../../src/render.py) | Read the current state and draw the scene, effects, hints and HUD. |
| [audio.py](../../src/audio.py) | Load PCM recordings, map events to sounds, and resolve competition for playback channels. |

## The callback boundary

Initialize the 160 × 120 screen at 30 Hz and load the resource bank and recordings once before entering `pyxel.run(update, draw)`. On update, `main.py` reads held directions and newly pressed actions into a `Controls` value. Pass that value to `step_game(state, controls)`. It advances one tick and returns a list of sound events. Pass those events to `dispatch_audio` on that update. On draw, give `draw_game` the current state. A second draw of the same tick must preserve score, positions and effect ages.

```mermaid
flowchart LR
    Input["Held keys and button presses"] -->|read_controls| Controls
    Controls --> Step["step_game"]
    Step -->|mutates| State["GameState"]
    State -->|draw callback| Render["draw_game"]
    Step -->|events for this tick| Audio["dispatch_audio"]
```

Keep the dependencies pointed toward the data they use. The simulation can read settings and level definitions. The renderer can read simulation state and geometry. The simulation must be callable with a constructed input value, without opening a window, polling keys, drawing pixels or starting audio. That boundary lets a test put a laser one tick away from a charging saucer and ask exactly which one fires. [Rule tests](../../tests/integration/test_game_rules.py)

## Where a change starts

For a new student-editable binding, expose it in `main.py`, carry it through the settings object, then use that object for input and the on-screen hint. A hard-coded key in either consumer would make the hint disagree with the game after a remix. For a change to what a present scores, read the configured award at the point of contact in the simulation. Drawing the lit window and playing the delivery sound are consequences of that decision.
