# Reading about collisions and animation

## Detecting a hit

Imagine sliding a paper rectangle toward a second rectangle on graph paper. The two cover some of the same paper only while their widths overlap **and** their heights overlap. That’s the collision test in MDN’s illustrated introduction. Start with the section called *Axis-aligned bounding box*. “Axis-aligned” just means that the edges stay horizontal and vertical. The pictures make sense even if you skip the JavaScript. [MDN’s rectangle example](https://developer.mozilla.org/en-US/docs/Games/Techniques/2D_collision_detection#axis-aligned_bounding_box)

A fast shot adds one question. If you only looked at the paper before and after sliding the rectangle, could you miss the moment it crossed the target? The game writeup works through that case with pixel positions and then shows how the same idea decides whether a present touched the roof or chimney first. [Worked game example](../technical-writeups/algorithms.md)

## Making a few pictures move

A walking animation can be a short loop of drawings. In the MakeCode Arcade example, look at the poses, run the example, then change the time between pictures. The character walks faster or slower even though the pictures stayed the same. A game can also show the sequence once and hold each drawing for a different amount of time. That’s how this demo makes an explosion start with a flash and end with debris hanging in the air. [MakeCode’s walking animation example](https://arcade.makecode.com/reference/animation/run-image-animation)

<details>
<summary>Historical and implementation sources for deeper study</summary>

Christer Ericson treats moving box against moving box in §5.5.8 of *Real-Time Collision Detection*. The book gives the formal treatment behind the overlap-in-time question above. [Author’s table of contents](https://realtimecollisiondetection.net/books/rtcd/toc/)

The annotated *Space Invaders* routines around 151F and 0296 document explosion timers. The *Asteroids* routine named `DoShipExplsn` documents how the pieces of a destroyed ship move separately. These disassemblies preserve the original arcade implementations. The demo draws on those two ideas when it retires a saucer on impact and gives its rim pieces their own velocities. [Space Invaders disassembly](https://www.computerarcheology.com/Arcade/SpaceInvaders/Code.html) · [Asteroids disassembly](https://6502disassembly.com/va-asteroids/Asteroids.html)

Fabien Sanglard’s *Game Engine Black Book: DOOM* describes combining a frame, a duration, an action and a successor into an animation state. The released Doom source gives the rocket explosion three states lasting 8, 6 and 4 ticks. Santa vs Aliens uses unequal holds too. Its own frame counts and debris velocities are recorded in the architecture. [Sanglard’s chapter](https://github.com/fabiensanglard/gebbdoom/blob/master/src/software_ia.tex) · [Doom explosion states](https://github.com/id-Software/DOOM/blob/master/linuxdoom-1.10/info.c#L263-L265) · [Demo timing and equations](../architecture/explosions.md)

</details>
