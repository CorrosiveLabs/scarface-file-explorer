Scarface File Explorer
======================

Looks through the files of your own copy of Scarface: The World Is Yours, on your own computer:

  - copies the sounds, textures, models, videos and everything else out of the game's archives
  - plays the sounds, and shows textures, models and map areas in your browser
  - saves textures as .png, and models, map areas and cutscenes as .glb for Blender
  - shows the game's compiled scripts as readable text, and searches in them

What you need
  - your own copy of the game: the installed PC game, or a disc image of the PC, Xbox or PS2 version (or the
    April 2006 Xbox prototype). No game files are in this download, and we can't help you find any.
  - Python 3.9 or newer, from https://www.python.org/downloads/ (on Windows, tick "Add python.exe to PATH").
    Nothing else is installed.
  - free space for what you copy out. The page says how much.
  - only for some things: Blender to open models there, and FFmpeg to watch the videos.

How to start
  1. Unpack the whole .zip into a folder of its own, not into the game's folder.
  2. Windows: double-click EXPLORE_GAME_FILES.bat. macOS or Linux: sh explore_game_files.sh
  3. Your browser opens http://127.0.0.1:8086. Type the folder of your game there, or put a disc image in the
     binaries folder.
  Close the window it runs in to stop. If something else uses port 8086, set SCARFACE_PORT to another number first.

Where things go
  - extracted/           what you copy out: game_files, textures, blender
  - binaries/            your disc images if you put them here, the scripts, and the settings
  Delete this folder and everything it made is gone. Your game is only read, never changed.

Privacy
  Nothing is uploaded, and it checks for nothing on the internet. It answers only on this computer. Only the button
  that installs FFmpeg downloads something, and only when you press it. If something breaks you can choose to report
  it on GitHub; nothing is sent unless you do.

Limits
  - The files belong to the game's owners. They are for your own use: don't share them.
  - Not every file can be shown. Some formats are only partly understood, and the page says so where that is.
  - It doesn't change the game or put files back into it.

The code and new versions: https://github.com/scarface-decomp/scarface-file-explorer (GPL-3.0, see LICENSE).
