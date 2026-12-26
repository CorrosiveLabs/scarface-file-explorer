@echo off
rem Scarface File Explorer: double-click to look through your own copy of the game. It needs Python and nothing else,
rem installs nothing and only reads your game.
title Scarface File Explorer
cd /d "%~dp0"

if not exist "portal\decomp_portal_server.py" (
  echo.
  echo  The explorer's other files are not here. If you opened this inside the .zip, unpack the whole .zip
  echo  into a folder first ^(right-click it, Extract All^), then double-click EXPLORE_GAME_FILES.bat there.
  echo.
  pause
  exit /b 1
)

rem "python" can be Windows' own shortcut to its store, so each one found is tried, not only looked up.
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo.
  echo  Python 3.9 or newer is not installed.
  echo  Get it from https://www.python.org/downloads/ and, on the installer's first screen,
  echo  tick "Add python.exe to PATH". Then double-click EXPLORE_GAME_FILES.bat again.
  echo.
  pause
  exit /b 1
)

set "PYTHONDONTWRITEBYTECODE=1"
if not defined SCARFACE_PORT set "SCARFACE_PORT=8086"
echo  Starting. Your browser will open http://127.0.0.1:%SCARFACE_PORT%
echo  Keep this window open while you look around; close it to stop.
echo.
%PY% portal\decomp_portal_server.py --explorer
pause
