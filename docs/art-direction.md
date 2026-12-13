# Art direction • Santa vs Aliens

![Painted box art showing Santa dropping a ribboned parcel toward a chimney as Rudolph’s nose beam catches an alien saucer](assets/santa-vs-aliens-cover.png)

Santa is concentrating on getting one present into one chimney. Behind him a saucer pilot in earmuffs is having the worst night of its career. Play that contrast straight. The illustration is the repository cover. The in-game translation keeps three details a player can recognize across the room: the hooked red sleigh runner, the bright point on Rudolph’s nose, and the saucer’s low dome. [Full cover prompt](assets/cover-prompt.txt)

## The view from the sleigh

Use a right-facing side view for flight. Stack Santa’s white beard and red cap above a single curved red sleigh body. Set Rudolph ahead of him with a clear gap under the reins and the nose at the leading edge. Put the alien’s eyes just above a broad saucer rim; let the earmuffs appear as two side knobs. The gift is a gold square crossed by a ribbon, readable against the snow. A roof needs a continuous snow edge, an open chimney mouth, and one window large enough to light up.

Keep the sky darkest and the distant houses subdued. Use the lightest values for nearby snow, the gift ribbon highlight, and the laser core. Background stars and distant windows can stay dim where gifts fall. A chimney bonus throws a brief upward spark, while an ordinary delivery lights the window. They read as different shapes even on a muted Chromebook.

## Palette and packing

Use the 16 default colors in Pyxel 3.0.6. The table uses hexadecimal bank indices. Reserve index 0 as the transparent color for sprite blits. Use deep navy for dark outlines that must stay visible. [Versioned engine palette](https://github.com/kitao/pyxel/blob/v3.0.6/crates/pyxel-core/src/settings.rs)

| Role | Palette indices and color values |
| --- | --- |
| Empty sprite pixels, sky, distant houses | 0 black `#000000`, 1 navy `#2B335F`, 5 blue `#395C98` |
| Snow, ice, glass | 6 pale blue `#A9C1FF`, 7 ivory `#EEEEEE`, C periwinkle `#7696DE` |
| Santa, gift, laser | 8 cranberry `#D4186C`, E pink `#FF9798`, A gold `#E9C35B`, 7 ivory |
| Reindeer, harness, brick | 4 chestnut `#8B4852`, 9 ochre `#D38441`, F peach `#EDC7B0` |
| Saucer and alien | 3 teal `#19959C`, B mint `#70C6A9`, D silver `#A3A3A3`, 2 plum `#7E2072` |

Campaign sprite layout for Neon. Coordinates are top-left pixel positions in 256 × 256 image banks. Successive frames run horizontally in equal cells. The origins in the notes are local to one frame.

| Sprite | Bank | First x, y | Cell | Frames | Direction for the artist |
| --- | --- | --- | --- | --- | --- |
| Santa, sleigh, Rudolph | 0 | 0, 0 | 32 × 16 | 2 | Alternate hoof poses. Hold nose at (31, 6) and gift release at (7, 14) in both poses. |
| Saucer | 0 | 0, 16 | 16 × 8 | 2 | Alternate rim lights. Keep the hull and dome aligned between frames. |
| Gift | 0 | 0, 24 | 8 × 8 | 2 | Center a 5 × 5 parcel. Tilt the bow between frames. |
| UFO explosion | 0 | 0, 32 | 16 × 16 | 3 | Paint a white flash, a broken teal ring, then central flecks. The renderer adds the two spinning rim fragments. |
| Chimney spark | 0 | 0, 48 | 8 × 8 | 3 | A gold glint rises and vanishes. Give each frame a different silhouette. |
| Sleigh death | 0 | 0, 56 | 32 × 24 | 4 | Paint the bright sleigh silhouette, expanding burst, hollow snow cloud, and falling flakes. The renderer adds the runner, ribbon, and loose parcels. See the [explosion algorithms](architecture/explosions.md). |
| Hostile bolt | 0 | 0, 80 | 8 × 8 | 2 | A compact mint chevron points left. Alternate its bright center. |
| Charging saucer | 0 | 0, 88 | 16 × 8 | 2 | Match the existing hull. Brighten both rim lights before a bolt appears. |
| Neighborhood houses | 1 | 0, 0 | 32 × 32 | 3 variants | Vary eaves and brickwork. Give each a distinct chimney and an unlit window. Record roof surface, chimney opening and window positions per variant for gameplay. |

Give the three house variants distinct profiles: a broad cottage, tall row house, and narrow tower block. Compose each neighborhood from its matching roofline and skyline. A player should recognize a level change from the scenery even with the HUD covered.

Draw the laser as a short horizontal stroke starting at the nose anchor. Keep its bright center thin enough that the next saucer and the roof below remain visible. Compare the entire team and a house side by side at 160 × 120 before adding face details.

## Sprite generation brief for Neon

Use the cover as a character and color reference. Generate one sprite family at a time with this request, substituting the subject, frame size, count, and anchors from the table.

> Make a flat side-view pixel sprite strip of [subject] for a snowy arcade delivery game. Face right. Use [frame count] equally spaced cells of [width × height], ordered left to right. Keep [anchors] fixed across frames. Draw with hard-edged clusters, flat palette colors, and a solid black transparency key. Keep each silhouette inside its cell. Show only the sprite strip; omit captions, dividers, shadows on the ground, and perspective.

Generated previews may have uneven cells, blended colors, or inconsistent poses. Inspect each pose at native size, align the anchors, snap the colors to the table, and pack the final cells at the specified coordinates. Scale previews by integer multiples with nearest-neighbor sampling. On desktop, import the prepared sheet into its designated image bank with `Image.load(x, y, filename, include_colors=False)`, preserve the other banks, and save the resource. Open it in Code Maker’s resource editor to verify the black key around the antlers, the visible chimney mouth, and both animation frames. [Pyxel image API](https://github.com/kitao/pyxel/blob/v3.0.6/python/pyxel/__init__.pyi) · [Pyxel Image Editor](https://github.com/kitao/pyxel/blob/v3.0.6/docs/editor-manual.md#image-editor)
