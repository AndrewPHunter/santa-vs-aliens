# What happens between dropping a gift and lighting a window

Try dropping a gift just as Rudolph passes a chimney, then try again from higher up. The higher you fly, the earlier you need to let go. The game updates positions 30 times a second. Each of those updates is one tick. Once a gift leaves the sleigh it keeps its horizontal position on the screen. The roof keeps moving. On Tinsel Lane it moves left one pixel per tick, while a gift falls 2.5 pixels. From 50 pixels above a roof, the gift takes about 20 ticks to reach it. During those ticks the chimney has moved 20 pixels left, so the time to release is while it is still to the right of the sleigh. The parcel’s width and the slope of the roof decide the exact contact. [Route data](../../src/levels.py) · [Simulation](../../src/game.py)

## Which surface did the gift reach first?

Imagine drawing a box around a fast shot and another around its target. In a small example, the shot begins over columns 2 and 3 on graph paper and ends over columns 10 and 11. The target fills columns 6 and 7. Compare just the two drawings and it looks like a miss. Slide the shot between them with your finger and it crosses the target. Move the target up a row so their heights never overlap, and the same shot really does miss. [Illustrated rectangle collision example](https://developer.mozilla.org/en-US/docs/Games/Techniques/2D_collision_detection#axis-aligned_bounding_box)

The game checks the whole trip between drawings. For a falling gift it first subtracts the roof’s movement from the gift’s, so it can do the calculation as if the roof stood still. The function named `sweep_aabb` finds the part of the tick when the boxes overlap horizontally and the part when they overlap vertically. A hit needs both overlaps at the same time. The start of that shared interval tells the game which surface the gift reached first.

Run that check against the short strips that follow the painted roof and the rectangle across the chimney mouth. Pick the earliest contact, giving the mouth priority on a tie. A fresh chimney pays 150 points in total. The game marks the house as served at that moment, so a second present can hit the same roof and leave the score alone. Those few rectangles are why a gift can clear a cottage eave and still catch the slope nearer the ridge. [House profiles](../../src/levels.py) · [Geometry tests](../../tests/integration/test_game_rules.py)

## Can Rudolph interrupt a shot?

The same sweep catches a fast laser that starts on one side of a saucer and finishes on the other. What happens next depends on update order. A firing saucer starts its warning when it is fully on screen ahead of the sleigh. The simulation resolves laser hits before advancing that warning timer. A hit on the last warning tick can interrupt the shot. If the bolt has already left the saucer, it keeps flying after the hit.

| Route | Warning | Volley | Bolt speed | Cooldown |
| --- | ---: | --- | ---: | ---: |
| Tinsel Lane | 18 ticks | One bolt | 2 px/tick | 60 ticks |
| Chimney Row | 12 ticks | One bolt from a weaving saucer | 3 px/tick | 45 ticks |
| Midnight Heights | 12 ticks | One shooter per pair, two bolts 8 ticks apart | 3 px/tick | 45 ticks |

## How the saucer comes apart

When a shot connects, the game awards the points and takes the saucer out of play. It leaves a small animation at the place the saucer was hit. That animation has three drawings, or *cels*, and a counter that starts at zero. You can follow the whole effect by counting ten ticks.

| Age in ticks | What appears |
| --- | --- |
| 0 and 1 | A bright flash marks the hit. |
| 2 through 4 | The second drawing shows the rim breaking. Two pieces start moving away from the center. |
| 5 through 9 | The last drawing lingers as the pieces travel farther apart. |
| 10 | The game removes the effect. |

For a burst centered at pixel (80, 40), the right-hand piece starts four pixels to the right, at (84, 40). Four ticks later it has moved five pixels farther right and four pixels up, to (89, 36). The game can draw that position from the age of the burst. Showing the same frame twice keeps the debris in place. For a visual example you can change yourself, try the frame delay in MakeCode’s walking animation. The drawings stay the same and the movement takes on a different pace. [MakeCode animation example](https://arcade.makecode.com/reference/animation/run-image-animation)

Santa’s crash uses four drawings and lasts 23 ticks. Gravity pulls the loose runner, ribbon and parcels down as they spread out. The route stays still until the last drawing finishes, then the remaining life count determines whether Santa returns.

## What if a student sets the gift speed to zero?

Ordinarily the last gift either reaches a house or falls out of view. Waiting for every gift to disappear makes sense until somebody gives a gift a fall speed of zero. Once the last deliverable surface leaves the screen, the simulation closes new gift and UFO spawns and allows up to 60 active flight ticks for the remaining gifts. It then evaluates the quota. A lethal hit still takes precedence that tick. A surviving Santa resumes the pending route, while a last-life crash plays through to game over. [Route-end and respawn tests](../../tests/integration/test_game_rules.py)
