# Simulation and campaign state

Give the simulation sole ownership of gameplay changes. `GameState` holds the active settings and level definitions alongside the mutable campaign. Keep the authored placements intact. When loading a route, create fresh house instances that can record which addresses Santa has served. [Game state and transition functions](../../src/game.py)

| Lifetime | Data and reset point |
| --- | --- |
| Campaign | Score, remaining lives and total deliveries, chimney hits and UFO kills carry across neighborhoods. Reset them when starting a new campaign. |
| Neighborhood | Distance, next spawn, served houses, local counters, route-end timer and active objects start fresh in `load_level`. |
| Respawn | Keep the current neighborhood, score and served houses. Clear hostile bolts, reset the sleigh’s current and previous position, and grant 60 protected flight ticks. |

## Advance one flight tick

1. Age existing effects, advance route distance and check whether the last deliverable edge has left the screen. Release scheduled UFOs by distance while spawning is open.
2. Move and clamp the sleigh. A gift and a laser can both launch on this tick. Use the updated sleigh position for both anchors.
3. Preserve previous positions and advance the moving objects. Use the previous and current route distances for moving terrain. Sweep the projectile and target rectangles over this interval so speed changes cannot carry a shot through a target between frames.
4. Resolve gifts, then lasers. Select the earliest contact on each path. Break gift ties in favor of the chimney. Consume the gift even at an already served address. Retire a hit UFO before advancing its firing timer, so shooting a saucer during its warning can cancel the bolt.
5. Advance surviving shooters and test hostile bolts, hulls and solid terrain against Santa. Combine simultaneous lethal contacts into one life loss. Prune spent objects. A lethal hit enters the dying state before the quota decision.
6. Decrement active protection and evaluate the route end on surviving ticks. Once the final roof passes, close new gift and UFO spawns. Finish when the gift list empties, or clear remaining gifts on the 60th settlement tick. A student can set the fall speed to zero and still finish the route.

## Decide the next state

| Current state and condition | Transition |
| --- | --- |
| Title, victory or game over, with Start pressed | Start a fresh campaign on Tinsel Lane using the active settings. |
| Flight, lethal contact | Deduct one life and enter dying. Freeze route and actors while effect ages advance. |
| Dying, sleigh burst reaches age 23 | Respawn into flight if a life remains. Otherwise end the campaign with the out-of-lives reason. |
| Flight, route settled | Compare deliveries to this route’s quota. A miss records actual and required counts for game over. A pass opens level clear, or victory on the final route. |
| Level clear, with Start pressed | Load the next route and carry campaign totals forward. |

Preserve the ordering when extending the rules. On the last roof, a delivery and a crash can occur together. The points stand. A surviving Santa gets the route result after returning to flight, and a last-life crash plays its full animation before game over. [Regression cases](../../tests/integration/test_game_rules.py) · [Explosion timing](explosions.md)
