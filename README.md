# Scarface File Explorer

Opens your own copy of *Scarface: The World Is Yours* (2006) in your browser. It plays the sounds, shows the textures,
models and map areas, saves them as `.png` and `.glb`, and turns the game's compiled scripts into text you can read and
search.

**[Download Scarface-File-Explorer.zip](https://github.com/scarface-decomp/scarface-file-explorer/releases/latest/download/Scarface-File-Explorer.zip)** (about 1 MB)

**[Discord](https://discord.gg/azvrtGBvau)** · **[Website](https://scarface-decomp.pages.dev/)**

1. **Unpack the whole .zip** into a folder of its own, not into the game's folder.
2. **Start it**: on Windows double-click **`EXPLORE_GAME_FILES.bat`**; on macOS or Linux run
   `sh explore_game_files.sh`. Your browser opens http://127.0.0.1:8086.
3. **Point it to your game**: type the folder the game is installed in, or the path of a disc image, and press
   **Use this copy**. Then press **Copy everything, PC first**, and look around. The page says how much space the
   copies need.

## Good to know

* **You need Python 3** (3.9 or newer, free from [python.org](https://www.python.org/downloads/); on Windows, tick
  *Add python.exe to PATH*) and **your own copy of the game**. No game files are in here, and we can't help you find any.
* **It reads** the installed PC game, and disc images of the PC, Xbox and PS2 versions and of the April 2006 Xbox
  prototype.
* **Nothing is uploaded.** It runs on your computer and only reads your game. The copies go into its own `extracted`
  folder. They are for your own use, so don't share them.
* **Blender** is only needed to open models, map areas and cutscenes there. **FFmpeg** is only needed to watch the videos.
* **Limits:** it has only been tried on Windows so far, with the installed PC game. Some file formats are only partly
  understood. It doesn't change the game or put files back into it.

## Help and mistakes

Ask on [Discord](https://discord.gg/azvrtGBvau), or open an [issue](https://github.com/scarface-decomp/scarface-file-explorer/issues).
Please don't attach files of the game.

## About

Made by RRutherrfordd and the contributors of the Scarface decomp project. The code is under the GPL-3.0, see
[LICENSE](LICENSE). The fonts in `docs/fonts` have their own licences next to them.

This is a free, unofficial fan project. It isn't affiliated with, endorsed by or sponsored by the game's developer,
publishers or rights holders. All names and trademarks belong to their owners. Rights holders can write to
[scarface.decomp@gmail.com](mailto:scarface.decomp@gmail.com).
