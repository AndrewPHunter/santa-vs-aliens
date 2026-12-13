# Share the game you just played

A student sends a classmate a link. The classmate plays Tinsel Lane and decides dropping a present would feel better on the space bar. I wanted that second person to have somewhere to go with that idea. The cover page offers the editable project beside the player, with the same starting values, artwork, recordings and credits.

## Change something you can see on the next run

1. Choose **Download the project ZIP** on the game page. Open Pyxel Code Maker, choose **Load → File** and select the ZIP. [Pyxel Code Maker](https://kitao.dev/pyxel/code-maker/)
2. Near the top of `main.py`, change `KEY_DROP` to `pyxel.KEY_SPACE` and press **Run**. The control hint on the title screen follows the binding. Fly over a house and tap Space to release a present. For a change you can measure, set `SCORE_ROOF` to 200 and land a gift on an unlit roof away from its chimney.
3. Try a visual edit in the resource editor. Change the color of a pixel on the sleigh in bank 0, then run the game again. Choose **Save → File**, reload the downloaded ZIP and look for the same pixel. That saved ZIP is the edition to pass on.

Code Maker shows one Python file in its text editor, but it preserves the helper modules and recordings in the project. That is why the next student can open the saved ZIP and keep working from the edit. Loading a copy and changing a key requires neither a GitHub account nor a Python installation.

## Give the remix its own playable link

For another Code Maker user, sending the saved ZIP is enough. For someone who just wants to play, a student or teacher can publish the remix from a separate project copy or fork. Extract the saved ZIP into a temporary directory and compare its contents with `src/`. Bring over the edited files, keep the credits with the recordings, and update the cover page’s control list if the drop key changed. Build and deploy that copy. [Hosting and running](hosting.md)

A class arcade could link to each student’s page. Each page would then pair a playable edition with the ZIP that produced it. Saving in Code Maker creates a local file. Publishing that file as a new build is what gives the next player a link to the changed game.
