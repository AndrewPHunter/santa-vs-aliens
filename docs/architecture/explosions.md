# Explosion animation

At 160 × 120, the first frame tells the player *what was hit*. The following frames show what came apart. A saucer breaks into two spinning pieces of rim while play continues. Santa’s crash holds the route still long enough to see the runner, parcels, and snow fly apart.

## Technique and sources

*Space Invaders* removes a killed alien from play, draws an explosion sprite, and clears it when a timer expires. Its player death has a separate timer for changing blow-up sprites. *Asteroids* moves the broken pieces of the player ship with per-piece velocities. These two 8-bit games supply the precedents for separating a hit from its visible aftermath and giving fragments their own motion. [Space Invaders disassembly, routines at 151F and 0296](https://www.computerarcheology.com/Arcade/SpaceInvaders/Code.html) · [Asteroids disassembly, DoShipExplsn](https://6502disassembly.com/va-asteroids/Asteroids.html)

Fabien Sanglard describes Doom’s animation states as a sprite frame, a duration in engine ticks, an action, and a successor. The released Doom source gives the rocket explosion three successive holds of 8, 6, and 4 ticks, with its explosion action on entry to the first state. We use the table-driven timing idea. The 30 Hz schedules, palette choices, and fragment velocities below are specific to Santa vs Aliens. [Game Engine Black Book: DOOM, Artificial Intelligence](https://github.com/fabiensanglard/gebbdoom/blob/master/src/software_ia.tex#L20-L40) · [id Software’s explosion states](https://github.com/id-Software/DOOM/blob/master/linuxdoom-1.10/info.c#L263-L265)

## Sprite sequence

A confirmed hit in `update()` retires the actor’s live hitbox and emits one burst at its screen-space hull center at impact. Store the effect kind, center, and integer age. Age 0 is drawable on the collision tick. Increment existing effects once per subsequent update. The first exclusive end tick greater than the age selects the cell. On reaching the last end tick, expire the effect. Each saucer has its own clock. Santa’s burst age is also the dying-state clock.

| Burst | Ages and cells, in order | Bank 0 strip | Visual beat |
| --- | --- | --- | --- |
| Saucer | 0–1 → 0, 2–4 → 1, 5–9 → 2. Expire at 10. | (0, 32), 16 × 16 per cell | Ivory impact star, expanding teal ring with a broken rim, then a few dim central flecks. Flight continues. |
| Sleigh | 0–2 → 0, 3–7 → 1, 8–14 → 2, 15–22 → 3. Expire at 23. | (0, 56), 32 × 24 per cell | A bright sleigh silhouette, a cranberry-and-gold burst, a hollow cloud of snow, then a few falling flakes. |

In `draw()`, blit from `u = strip_x + cell * width`, at the strip’s fixed v. Subtract half the cell width and height from the center for the destination. Use color key 0. Keep the origin fixed on screen for the life of the effect. Draw the debris over the central cel and the HUD over both. During Santa’s death, advance the explosion clocks while the scrolling route, bolts, and live actors hold still. At age 23, the campaign selects respawn or game over. Crash audio and life loss belong to the original hit event.

## Fragment motion

Give each fragment a starting offset in **pixels** from the burst center and an initial velocity in **quarter-pixels per tick**. Positive y points down. Launch the UFO pieces at age 2 and Santa’s pieces at age 3. The central cel supplies the initial flash. For elapsed ticks `t = age - launch_age` at or above zero, compute each fragment’s position directly:

```text
x = center_x + offset_x + (t * vx) // 4
y = center_y + offset_y + (t * vy + gravity * t * (t - 1) // 2) // 4
```

Here `//` is Python floor division. This gives the same trajectory as moving by the current velocity and then adding gravity each tick. The renderer can reconstruct any frame from age alone.

| Burst | Pieces, in the form (offset x, offset y, vx, vy) | Gravity |
| --- | --- | ---: |
| Saucer | Left rim (−4, 0, −5, −3), right rim (+4, 0, +5, −4) | 0 |
| Sleigh | Red runner (−5, +2, −4, −5), gold parcel (−3, 0, −3, −9), ribbon (+2, −1, +4, −7), second parcel (+5, 0, +3, −5) | 1 |

Draw rim and runner pieces as three-pixel strokes. Cycle through horizontal, rising diagonal, vertical, and falling diagonal every two ticks, offsetting the phase by piece index. Draw parcels as 3 × 3 gold squares with a cranberry stripe, and the ribbon as a two-pixel pink stroke. Retire all pieces with their parent burst. Fragments are cosmetic, including parcels from Santa’s sleigh. Clip them at the playfield edge.

## Acceptance checks

- For a saucer hit centered at (80, 40), the right rim starts at (84, 40) on age 2 and reaches (89, 36) on age 6. Age 9 still draws cell 2. Age 10 draws neither cel nor fragments.
- Start a second saucer burst three ticks after the first. On that tick, the first shows cell 1 and the second shows cell 0. Two laser hits on the same live saucer create one burst, one cue, and one score award.
- On a last-life crash, age 22 still shows the dying sleigh’s final cel. The next tick enters game over. Repeated draws at any age yield the same pixels, remaining lives, and score. With sound muted, the separated teal rim and tumbling gift parcels distinguish the two bursts.
