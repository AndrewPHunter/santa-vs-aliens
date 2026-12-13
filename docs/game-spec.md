# Santa vs Aliens

Santa has one night and three neighborhoods to deliver to. Fly the sleigh, drop presents onto scrolling rooftops, and shoot down saucers with Rudolph’s nose. Winning requires completing all three delivery quotas in a single campaign.

## Flight and controls

The 160 × 120 view scrolls left as Santa flies right. Arrow keys steer in all four directions within the visible playfield. Releasing them holds Santa’s screen position. Z drops one present from the sleigh. X fires one laser straight forward from Rudolph’s nose. Steering, dropping, and firing work together. Enter starts the campaign, continues from a level summary, or starts a fresh campaign after victory or game over. Put the controls and delivery objective on the title screen.

A dropped gift keeps its release position horizontally on screen and takes time to fall. Flying higher means releasing earlier to meet the moving roof. A low approach is easier to aim and risks clipping a chimney. Keep score, remaining lives, level, and deliveries against quota readable during play.

## The Christmas Eve campaign

| Level | Houses / quota | What changes on screen and in play |
| --- | --- | --- |
| 1 • Tinsel Lane | 12 / 8 | Detached cottages with broad roofs. The first house gives Santa a clear drop. After the clear opening, saucers cross at fixed heights, flash their rims, and fire a single slow bolt to the left. |
| 2 • Chimney Row | 15 / 10 | Staggered taller townhouses and water towers in the distant skyline. Saucers weave vertically. Their shorter rim flash warns Santa of a faster leftward bolt. |
| 3 • Midnight Heights | 18 / 12 | Snowy tower blocks, narrow roofs, and a clock face above the skyline. Staggered pairs arrive at different heights. One saucer in each pair signals and fires a two-bolt volley. Stagger their approaches so an opening remains for the sleigh. |

Each route has its own authored placements. Hitting the quota early lets Santa play out the remaining houses for points. Once the final roof has left the screen, finish resolving airborne gifts, then show the level result. Meeting quota on levels 1 or 2 advances to the next neighborhood. Meeting the final quota wins the campaign. Missing any quota ends the campaign with a “deliveries short” result and the required and actual counts.

## Contacts, explosions, and score

| Contact | Visible result | Points |
| --- | --- | ---: |
| Gift lands on a fresh roof | Light the house window and count one delivery. | 100 |
| Gift enters the chimney opening | Light the window, show a gold spark, and count one delivery and one precision bonus. | 150 total |
| Gift misses or lands on a served house | Retire the present. A lit house stays lit. | 0 |
| Nose laser hits a live UFO | Consume the shot. The saucer bursts into an expanding flash and spinning pieces, then vanishes. Its wreckage is harmless. | 25 |
| Santa hits a UFO hull, hostile bolt, solid roof, or chimney | Lose one life. Controls cut out and the sleigh bursts into snow, ribbon, and parcels. Play a distinct crash cue. | 0 |

The opening of a chimney takes precedence over its surrounding roof for gift scoring. One gift can serve one house, and a house scores once per level. Two simultaneous hits on a saucer produce one explosion and one award. Ramming a saucer clears it without a kill award. All points earned before a crash carry forward. For example, a roof, a chimney, and two laser kills bring the score to **300**, with **two** houses served.

## Lives, respawn, and endings

Start with three lives for the whole campaign. Freeze route movement during a ¾-second sleigh explosion. Multiple contacts in that interval cost one life. If a life remains, resume at the same route distance, high on the left in open sky. Clear hostile bolts and give Santa two seconds of flashing protection. Keep the score, lit houses, and earned deliveries. A last-life crash plays the full explosion and ends the game even if Santa just made quota.

Level transitions carry score and lives, clear moving objects, and reset the neighborhood delivery counter. Victory celebrates delivery across all three neighborhoods. Both endings show the reason, final score, total deliveries, chimney bonuses, and UFOs destroyed. Enter starts back on Tinsel Lane with three lives and all counters at zero.

## Art and audio

Use the [sprite brief](art-direction.md) for the silhouettes, bank layout, and anchors. A player with sound muted must be able to distinguish a saucer charging from one exploding, Santa’s death from the protected respawn, and an ordinary delivery from a chimney bonus.

Provide winter-arcade music during flight and distinct cues for present release, roof, chimney, laser, UFO destruction, incoming fire, Santa’s death, level clear, victory, and game over. Short Pyxel phrases may supply transitions or warnings. Audition music and effects together. Record each adopted third-party recording or arrangement, its edition, creator, source, license URL, and changes. Use verified CC0 or CC BY releases and include credits in the project ZIP. [Audio research](research/README.md)

## Acceptance for the one-shot build

Deliver the complete campaign in one editable Code Maker ZIP. Play from the title through both level transitions to victory. On separate runs, demonstrate death and protected respawn, last-life game over, and a missed-quota ending. Restart from an ending and verify the opening state. Check the 300-point scoring example, a duplicate delivery, and overlapping lethal hits. The [architecture](architecture/README.md) describes how to reproduce these cases.
