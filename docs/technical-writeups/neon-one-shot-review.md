# Neon’s one-shot campaign

**Verdict.** Neon built a playable three-level campaign in one pass. Its implementation follows the specified scoring, enemy firing patterns, explosion timing, life cycle, and packaging closely. The main gap is the decision the game asks the player to make. One flight lane and a steady gift rhythm can satisfy every house while bypassing combat.

The review compared the [game spec](../game-spec.md) at scaffold commit `c0c08bd92854` with the delivered baseline `d111bafeadfa`. The exact ZIP played in desktop Chrome had SHA-256 `d9f94bd1a1dcc620c05e5db6b004afbbb5cc75cd7808f7ac56300a242051d8a7`. All nine source and asset files in that archive matched the baseline checkout.

## Findings

| Finding | How to reproduce it on the baseline | Player impact |
| --- | --- | --- |
| A fixed lane bypasses the campaign | Start each neighborhood at the default horizontal position. Descend to sleigh y = 64, release the arrows, and tap Z about every half-second. Stop dropping after the last house. In Code Maker, keyboard inputs alone produced 45/45 deliveries, 4,750 points, three lives remaining, and zero shots fired. The particular score depends on drop timing. | A player can reach victory without aiming at individual roofs, dodging saucers, or engaging with their volleys. |
| New drops postpone route completion | Continue tapping Z after the last house scrolls off the left edge. The game accepts more gifts while waiting for the airborne gift list to empty. Stop tapping and the route ends when those gifts expire. | A player who already met quota can keep flying over empty scenery indefinitely. |
| Roof scoring extends into open sky | On the cottage sprite, examine a five-pixel-wide gift centered at local x = 4. The first visible roof pixel under its footprint is at y = 15, while the scoring rectangle begins at y = 11. A swept gift contact in that gap scored 100 in a rules probe. | The window can light before the parcel reaches the painted eave. That gives misleading feedback when learning the drop timing. |

For the baseline code, use `git show d111bafeadfa:src/santa-vs-aliens/main.py`. The authored routes are in `_build_levels`, new drops in `step_game`, route finalization in `_check_route_completion`, and the delivery geometry in `HOUSE_PROFILES` and `_resolve_gifts`.

## Verification

- All 17 repository tests passed in an isolated copy, including checks for duplicate scoring, swept hits, overlapping lethal contacts, the UFO volley gap, independent explosion clocks, respawn, and campaign transitions.
- The shipped ZIP ran in the hosted Code Maker editor in desktop Chrome. Separate keyboard-driven runs reached campaign victory, missed-quota game over (0/8 with three lives), and out-of-lives game over. Restart returned to level one with three lives and zero points.
- In a disposable browser copy, changing the roof award and a sprite pixel, saving a new ZIP, and reloading preserved both edits. All six audio files and the credits survived the round trip. These checks cover desktop Chrome; managed Chromebook performance and the subjective sound mix were outside this review.

## The classroom editing tradeoff

The original brief put the student-facing entry point and tuning in `main.py`. Neon put all 1,663 lines of runtime Python there, including authored levels, collision rules, drawing, audio, and input. Named functions and a deterministic step make the logic testable, but the movement settings begin near line 20 and the corresponding key bindings appear near line 1,632.

Code Maker shows `main.py` in its text editor and restores sibling files into the running project. In a disposable ZIP, moving the roof award to a sibling Python module and importing it from `main.py` worked in the browser runtime. Students can therefore keep the controls and tuning they change most in the visible entry point while maintainers organize the underlying game into modules. [Original architecture guidance](../architecture/README.md) · [Pyxel’s Code Maker runtime loader](https://github.com/kitao/pyxel/blob/v3.0.6/web/code-maker/pyxel-screen.html)

The [follow-up brief](../neon-follow-up.md) turns these observations into acceptance checks for the next build.
