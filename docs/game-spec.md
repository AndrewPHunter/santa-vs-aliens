# Santa vs Aliens

Santa has one night, three lives and three neighborhoods to serve. The game combines timed rooftop deliveries with a side-scrolling shooter. Killing saucers helps Santa survive. Delivering enough presents in each neighborhood wins the campaign.

## Flight and delivery

The 160 × 120 view scrolls left automatically. The arrow keys steer Santa up, down, left and right inside the frame. Releasing them holds his screen position. **Z** drops a gift from the sleigh. **X** fires straight ahead from Rudolph’s nose. Steering, dropping and firing can happen on the same tick. **Enter** starts, continues or restarts a campaign. The title displays the current bindings so edited controls remain discoverable.

A dropped gift keeps its horizontal screen position while falling. A higher release gives the roof more time to pass underneath. Low flight makes chimney shots easier to time but brings Santa closer to solid terrain. A lit window marks a served house. The HUD shows the route, score, lives and delivery progress.

| Neighborhood | Houses | Deliveries required | Hazards |
| --- | ---: | ---: | --- |
| Tinsel Lane | 12 | 8 | Broad cottage roofs. A clear first delivery precedes crossing saucers with a long warning and one slow bolt. |
| Chimney Row | 15 | 10 | Stepped townhouse roofs. Weaving saucers give a shorter warning and fire a faster bolt. |
| Midnight Heights | 18 | 12 | Narrow tower roofs. Staggered saucer pairs cross at different heights. One member flashes and fires twice. |

Meeting quota early leaves the rest of the route available for points. Once the final roof leaves view, Santa can finish the gifts already airborne. The result appears when they clear, with a two-second limit for edits that make a gift fall very slowly or stop.

## Contacts and scoring

| Contact | Result | Default award |
| --- | --- | ---: |
| Gift lands on a fresh roof | Light the windows and count one delivery. | 100 |
| Gift reaches a fresh chimney opening | Light the windows, flash a gold spark and count one delivery and one chimney bonus. | 150 total |
| Gift misses or lands on a served house | Retire the parcel. | 0 |
| Nose laser hits a live UFO | Consume the shot and burst the saucer into harmless rim pieces. Cancel any pending shots from that UFO. | 25 |
| Sleigh hits a hostile bolt, saucer hull, solid roof or chimney | Lose one life. A rammed saucer clears without a kill award. | 0 |

Each house pays once. The chimney wins a simultaneous roof contact. Two shots hitting the same UFO produce one kill award. A roof, a chimney and two laser kills add up to **300 points** and **two deliveries**.

## Lives and endings

A crash freezes flight for a 23-tick sleigh explosion. If lives remain, Santa returns high on the left with two seconds of flashing protection. Hostile bolts clear. Score, deliveries, lit houses and route distance carry forward. A last-life crash finishes its animation before game over, including when the quota was already met.

Clearing either of the first two routes shows a summary. Enter starts the next neighborhood with fresh houses and keeps the campaign score and lives. Clearing Midnight Heights wins. Missing a quota shows the actual and required deliveries. Both endings report total score, deliveries, chimney bonuses and UFO kills. Enter restarts a fresh campaign in Tinsel Lane.

## Presentation and classroom editing

The flight loop combines recorded music and effects with synthesized warning, crash and result cues. Charging rims, lit windows, chimney sparks, saucer debris and Santa’s flashing respawn communicate the corresponding events with sound muted. [Art direction](art-direction.md) · [Asset credits](../src/CREDITS.txt)

The playable browser export and editable ZIP come from the same source. Students can rebind inputs, adjust movement and scoring, change quotas or redraw a sprite in Code Maker. The control, score and quota values above describe the default edition. [Share and remix](technical-writeups/share-and-remix.md) · [Architecture and test coverage](architecture/README.md)
