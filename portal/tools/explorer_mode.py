#!/usr/bin/env python3
"""
Scarface File Explorer: the portal's Game files and Game scripts pages on their own.

    python portal/decomp_portal_server.py --explorer      (or EXPLORE_GAME_FILES.bat / explore_game_files.sh)

It is the same server and the same page as the portal, with everything about matching functions left out. This
module holds what is different:

  * which addresses it answers. The lists below are all there is: anything else gets 404, so a page or a route
    added to the portal later is not in the explorer until somebody adds it here;
  * its page: portal/website_kit/index.html without the parts marked portal-only, with the ones marked
    explorer-only, and with a few sentences worded for it (page());
  * the game folders and disc images the person points it to. They are read where they are and never written to
    (Places, kept in binaries/explorer_places.json on this computer).

It uses Python's own library only. portal/scripts/build_explorer.py makes the download from it.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import game_assets as GA  # noqa: E402
import game_files as GF  # noqa: E402
from safe_files import replace_file, temporary_for  # noqa: E402

NAME = "Scarface File Explorer"
PORT = 8086
VERSION_FILE = "VERSION.txt"            # in the download only: a short code for its exact files (build_explorer.py)
ERRORS_LOG = "extracted/explorer_errors.log"

# --------------------------------------------------------------------------- what it answers
GET_PATHS = frozenset({
    "/", "/index.html", "/favicon.ico", "/favicon.svg",
    "/api/health", "/api/explorer",
    "/api/scripts", "/api/script", "/api/script-search", "/download/scripts",
    "/api/game-files", "/api/game-files/areas", "/api/game-files/cutscenes", "/api/game-files/blender",
    "/api/game-files/textures", "/api/game-files/speed", "/api/game-files/list", "/api/game-files/blender-app",
    "/api/game-files/sound", "/api/game-files/pictures", "/api/game-files/picture", "/api/game-files/model",
    "/api/game-files/inspect", "/api/game-files/subtitles", "/api/game-files/movie", "/api/game-files/movie-status",
})
FONT = re.compile(r"/fonts/[a-z0-9-]+\.(?:css|woff2)")
POST_PATHS = frozenset({
    "/api/explorer/place", "/api/explorer/place-remove", "/api/client-error", "/api/upload-script",
    "/api/game-files/start", "/api/game-files/stop", "/api/game-files/open", "/api/game-files/speed",
    "/api/game-files/blender", "/api/game-files/blender-stop", "/api/game-files/open-in-blender",
    "/api/game-files/blender-path", "/api/game-files/movie", "/api/game-files/textures",
    "/api/game-files/textures-stop", "/api/game-files/ffmpeg-path", "/api/game-files/ffmpeg-install",
})


def answers(method: str, path: str) -> bool:
    if method == "GET":
        return path in GET_PATHS or FONT.fullmatch(path) is not None
    return method == "POST" and path in POST_PATHS


# --------------------------------------------------------------------------- the page
# In index.html:  <!-- portal-only --> ... <!-- /portal-only -->   and the same in /* */ in its script: left out here.
#                 <!--explorer-only ... -->   and   /*explorer-only ... */ : a comment in the portal, shown here.
PORTAL_ONLY = re.compile(r"[ \t]*(?:<!--|/\*) portal-only (?:-->|\*/).*?(?:<!--|/\*) /portal-only (?:-->|\*/)[ \t]*\n?", re.S)
EXPLORER_ONLY = re.compile(r"[ \t]*(?:<!--explorer-only[ \t]*\n(.*?)-->|/\*explorer-only[ \t]*\n(.*?)[ \t]*\*/)[ \t]*\n?", re.S)

# Sentences that say something else here than in the portal. Each must be in the page (test_explorer.py).
WORDING = (
    ("Is the START_PORTAL window still open?", "Is its window still open?"),
    ("Not found. Put the PC disc image (.iso) in binaries/: nothing needs installing.",
     "Not found. Type the folder of your installed game above, or put the disc image (.iso) in the binaries folder."),
    ("Not found in binaries/'", "Not found'"),
    ("No script files yet. Put the game (or its download: the .7z, .zip or .iso) in the binaries folder and start the "
     "portal again: it copies the scripts out by itself.",
     "No script files yet. Add your game on the Game files page: its scripts are then copied out by themselves."),
    ("Copies the report, to paste in #help on Discord", "Copies the report"),
    ("Report copied. Paste it in #help on Discord.", "Report copied."),
    (" Your work is not affected: matches are saved as you go.", ""),
    ("Copy the sounds, textures, models, videos and everything else out of your own copies of the game, into",
     "Your copy of the game is only read. What you choose here is copied out of it, into"),
)
NO_VERSIONS = ("None of those versions were found in binaries/.", "Add your copy of the game first, at the top of this page.")
_WORD = re.compile(r"\b([Pp])ortal\b(?![/\\])")


def say(text: str) -> str:
    """The portal's sentences, about the explorer. Paths such as portal/tools stay as they are."""
    return _WORD.sub(lambda m: ("E" if m.group(1) == "P" else "e") + "xplorer", text.replace(*NO_VERSIONS))


def page(html: str) -> str:
    html = PORTAL_ONLY.sub("", html.replace("\r\n", "\n"))
    html = EXPLORER_ONLY.sub(lambda m: m.group(1) if m.group(1) is not None else m.group(2), html)
    for old, new in WORDING:
        html = html.replace(old, new)
    return say(html)


SAID = ("error", "message", "notes", "blender_why", "ffmpeg_help")          # the fields that hold sentences


def said(answer):
    """An answer of the server with its sentences about the explorer (nothing else in it is touched)."""
    if not isinstance(answer, dict):
        return answer
    out = dict(answer)
    for k in SAID:
        v = out.get(k)
        if isinstance(v, str):
            out[k] = say(v)
        elif isinstance(v, list):
            out[k] = [say(x) if isinstance(x, str) else x for x in v]
    if isinstance(out.get("status"), dict):
        out["status"] = said(out["status"])
    return out


def version(base: Path) -> str:
    try:
        return (Path(base) / VERSION_FILE).read_text(encoding="utf-8").strip()[:20]
    except OSError:
        return ""


# --------------------------------------------------------------------------- the person's own game folders
WHAT_TO_GIVE = ("Give the folder the game is installed in (it has Scarface.exe and cement.rcf in it), or a disc image "
                "(.iso, or the .zip or .7z it is in).")


def _inside(p: Path, folder: Path) -> bool:
    if p == folder or folder in p.parents:
        return True
    for q in (p, *p.parents):                     # the same folder under another name (a network share, say)
        try:
            if os.path.samefile(q, folder):
                return True
        except OSError:
            pass
    return False


def look_at(text: str, base: Path) -> Tuple[Optional[Path], Optional[GA.Source], str]:
    """(the place to read, the game in it, "") for a path the person typed, or (None, None, why not). Only looks."""
    text = str(text or "").strip().strip('"\u201c\u201d').strip()       # Windows' "Copy as path" adds quotes
    if not text:
        return None, None, WHAT_TO_GIVE
    if len(text) > 1000 or "\0" in text:
        return None, None, "That is not a path on this computer."
    try:
        p = Path(os.path.expanduser(text))
        if not p.is_absolute():
            return None, None, "Give the whole path, from the drive on, for example C:\\Games\\Scarface." if os.name == "nt" \
                else "Give the whole path, from / on."
        p = Path(os.path.normpath(p))
        if not p.exists():
            return None, None, "There is nothing at that path on this computer. Check it, or copy it from your file manager."
        if p.is_file() and not p.name.lower().endswith(GF.ARCHIVES + GF.DISC_IMAGES):
            if p.suffix.lower() not in (".exe", ".rcf"):
                return None, None, "That file is not a disc image. " + WHAT_TO_GIVE
            p = p.parent                                                  # Scarface.exe or cement.rcf itself
        real, base = p.resolve(), Path(base).resolve()
        if _inside(base, real):
            return None, None, ("The explorer itself is in that folder, and it would write its copies there. Move the "
                                "explorer's folder somewhere else, then try again.")
        if _inside(real, base / GA.EXTRACTED):
            return None, None, "That folder holds the explorer's own copies. " + WHAT_TO_GIVE
        if p.is_dir():
            src = GA.folder_source(p)
            if src is None:                                               # the game may be one folder down
                below = [q for q in sorted(p.iterdir()) if q.is_dir() and GA._folder_holds(q)]
                if len(below) == 1:
                    return look_at(str(below[0]), base)
                return None, None, "No copy of the game is in that folder. " + WHAT_TO_GIVE
            return p, src, ""
        found, notes = GA.find_sources(base / "nowhere", installed_pc=False, places=[p])
        src = next(iter(found.values()), None)
        if src is None:
            why = next((n for n in notes if not n.startswith("PC: not found")), "")
            return None, None, "Could not use that file. " + (why or WHAT_TO_GIVE)
        if src.kind == "disc" and src.fs == "xdvdfs" and not src.member and not GF._is_xbox_image(p):
            return None, None, "That file is not a disc image of the game that can be read here. " + WHAT_TO_GIVE
        return p, src, ""
    except OSError as e:
        return None, None, f"Could not look there: {e.strerror or e}"


class Places:
    """The folders and disc images the person added, kept in a small file in binaries/."""
    MOST = 12

    def __init__(self, base: Path):
        self.base = Path(base)
        self.file = self.base / "binaries" / "explorer_places.json"

    def all(self) -> List[Path]:
        try:
            rows = json.loads(self.file.read_text(encoding="utf-8"))["places"]
            return [Path(r) for r in rows if isinstance(r, str) and r]
        except (OSError, ValueError, KeyError, TypeError):
            return []

    def _write(self, places: List[Path]) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        tmp = temporary_for(self.file)
        tmp.write_text(json.dumps({"places": [str(p) for p in places]}, indent=1), encoding="utf-8")
        replace_file(tmp, self.file)

    def add(self, text: str) -> Tuple[Optional[GA.Source], str]:
        p, src, why = look_at(text, self.base)
        if src is None or p is None:
            return None, why
        others = [q for q in self.all() if q != p]
        if len(others) >= self.MOST:
            return None, "That is a lot of places. Remove one you don't need first."
        try:
            self._write([p] + others)             # the one just added is the one used, if two hold the same version
        except OSError as e:
            return None, (f"The explorer can't write in its own folder ({e.strerror or e}). Move the explorer's folder to "
                          "a place of your own, for example Documents, and start it there.")
        return src, ""

    def remove(self, text: str) -> None:
        self._write([p for p in self.all() if str(p) != text])

    def shown(self, sources: Dict[str, GA.Source]) -> List[dict]:
        """Each place for the page: what was found there, or that it can't be used now."""
        out = []
        for p in self.all():
            used = next((s for s in sources.values() if s.path == p), None)
            if used is not None:
                text = f"{used.label} version, {GA._fmt_bytes(used.size)}"
            elif not p.exists():
                text = "Not there now. Is its drive connected?"
            else:
                text = "Not used: another place on this list has the same version, or no game is in it any more."
            out.append({"path": str(p), "ok": used is not None, "text": text})
        return out


def program_folders(sources: Dict[str, GA.Source]) -> List[Path]:
    """Folders of installed games: their program gives hashed names in the scripts back (torque_script.ALSO_IN)."""
    return [s.path for s in sources.values() if s.kind == "folder"]
