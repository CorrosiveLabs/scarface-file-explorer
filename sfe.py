#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Scarface File Explorer from a shell: the same readers as the browser pages, without a browser.

    python3 sfe.py list      --game /path/to/game            the entries of the PC archives
    python3 sfe.py extract   --game DIR --find Taunt --out DIR   write the entries that match
    python3 sfe.py scripts   --game DIR --find maincharacter     the scripts whose name matches: path, lines, size
    python3 sfe.py decompile --game DIR scriptc/characters/maincharacter.cso     one script as Torque text
    python3 sfe.py search    --game DIR --for SGS_AutoSave   search the decompiled PC scripts
    python3 sfe.py exe-strings --game DIR --for Taunt        the strings of Scarface.exe's .rdata, by address
    python3 sfe.py exe-strings --game DIR --calls            the script statements the engine itself calls

`--game` takes the folder the game is installed in (it has `cement.rcf` and `Scarface.exe`), a single `.rcf`
or a disc image. The folder may also come from `SCARFACE_DIR`. `patch*.rcf` files in the folder are read as an
overlay over `cement.rcf`, as the game does: their entries win.

Names in a script are hashed by the game (`stx...`); `reports/hash_names.json` resolves them, and `--no-names`
prints the hashes as they stand in the file.

It needs Python 3.9 or newer and nothing else, and it only reads your own copy of the game.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for part in (ROOT / "portal", ROOT / "portal" / "tools"):
    if str(part) not in sys.path:
        sys.path.insert(0, str(part))

from tools import rcf  # noqa: E402
from torque_script import ScriptError, decompile  # noqa: E402

NAMES_FILE = ROOT / "reports" / "hash_names.json"


def load_names(use: bool = True) -> dict:
    """The key -> name table of the game's hashed names; empty with `--no-names` or without the report."""
    if not use or not NAMES_FILE.is_file():
        return {}
    doc = json.loads(NAMES_FILE.read_text(encoding="utf-8"))
    out = {}
    for key, info in doc.get("keys", {}).items():
        try:
            at = int(key, 16) if isinstance(key, str) else int(key)
        except (TypeError, ValueError):
            continue
        best = None
        for name in info.get("names", []):
            if name.get("text") and not name.get("ambiguous") and (best is None or name.get("certain")):
                best = name["text"]
        if best:
            out[at & 0xFFFFFFFF] = best
    return out


class Game:
    """The archives of one copy of the game, `cement.rcf` with the patches over it."""

    def __init__(self, folder: str):
        self.folder = Path(folder).expanduser()
        if self.folder.is_file():
            files = [self.folder]
        else:
            files = sorted(
                p for p in self.folder.iterdir()
                if p.is_file() and p.suffix.lower() == ".rcf"
            )
            # The base archive first, the patches after it, so a patch wins.
            files.sort(key=lambda p: (p.name.lower().startswith("patch"), p.name.lower()))
        if not files:
            raise SystemExit(f"no .rcf archive in {self.folder} (give the folder the game is installed in)")
        self.archives = []
        self.entries = {}
        for path in files:
            archive = rcf.open_rcf(path)
            self.archives.append(archive)
            for entry in archive.find([""]):
                self.entries[entry.name.lower()] = (archive, entry)

    def close(self) -> None:
        for archive in self.archives:
            archive.close()

    def all(self):
        return self.entries.values()

    def find(self, pattern: str, regex: bool = False):
        """Entries whose path matches `pattern`: a regular expression when asked, otherwise a substring."""
        if regex:
            want = re.compile(pattern, re.I)
            return [(a, e) for a, e in self.all() if want.search(e.name)]
        low = pattern.lower()
        return [(a, e) for a, e in self.all() if low in e.name.lower()]

    def script(self, name: str):
        """An entry by its path, with either slash and any letter case."""
        return self.entries.get(name.replace("/", "\\").lower())

    def read(self, found) -> bytes:
        archive, entry = found
        return archive.read(entry)


def command_list(game: Game, args) -> int:
    found = game.find(args.find, args.regex) if args.find else list(game.all())
    for _archive, entry in sorted(found, key=lambda pair: pair[1].name.lower()):
        print(f"{entry.size:>12}  {entry.name}")
    print(f"{len(found)} entries", file=sys.stderr)
    return 0


def command_scripts(game: Game, args) -> int:
    found = game.find(args.find, args.regex) if args.find else game.find("", True)
    scripts = [(a, e) for a, e in found if e.name.lower().endswith((".cso", ".dso"))]
    for _archive, entry in sorted(scripts, key=lambda pair: pair[1].name.lower()):
        print(f"{entry.size:>9}  {entry.name}")
    print(f"{len(scripts)} scripts", file=sys.stderr)
    return 0


def command_extract(game: Game, args) -> int:
    found = game.find(args.find, args.regex)
    out = Path(args.out).expanduser()
    written = 0
    for archive, entry in found:
        target = rcf.safe_output_path(out, entry.name)
        if target is None:
            print(f"skipped, unsafe name: {entry.name}", file=sys.stderr)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(archive.read(entry))
        written += 1
    print(f"{written} files in {out}", file=sys.stderr)
    return 0


def command_decompile(game: Game, args) -> int:
    found = game.script(args.name)
    if found is None:
        raise SystemExit(f"no entry named {args.name}")
    _archive, entry = found
    try:
        print(decompile(game.read(found), load_names(not args.no_names)), end="")
    except ScriptError as error:
        raise SystemExit(f"{entry.name}: {error}")
    return 0


def command_search(game: Game, args) -> int:
    names = load_names(not args.no_names)
    try:
        want = re.compile(args.for_, re.I)
    except re.error as error:
        raise SystemExit(f"bad pattern for --for: {error}")
    scripts = [(a, e) for a, e in game.all() if e.name.lower().endswith((".cso", ".dso"))]
    read = 0
    hits = 0
    for archive, entry in sorted(scripts, key=lambda pair: pair[1].name.lower()):
        try:
            text = decompile(archive.read(entry), names)
        except ScriptError:
            continue
        read += 1
        for number, line in enumerate(text.splitlines(), 1):
            if want.search(line):
                print(f"{entry.name}:{number}: {line.strip()}")
                hits += 1
                if args.max and hits >= args.max:
                    return 0
    print(f"{hits} lines in {read} scripts", file=sys.stderr)
    return 0


def command_exe_strings(game, args) -> int:
    from tools.exe_strings import ExeError, ExeStrings, show

    folder = Path(args.game).expanduser()
    folder = folder if folder.is_dir() else folder.parent
    exe = folder / args.exe if args.exe else folder / "Scarface.exe"
    if not exe.is_file():
        raise SystemExit(f"no {exe}")
    try:
        reader = ExeStrings(exe)
    except ExeError as error:
        raise SystemExit(f"{exe}: {error}")
    rows = reader.calls() if args.calls else list(reader.strings())
    if args.for_:
        want = args.for_.lower()
        rows = [(at, text) for at, text in rows if want in text.lower()]
    for at, text in rows:
        print(show(at, text))
    print(f"{len(rows)} strings", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="sfe.py",
        description="Look through the files of your own copy of Scarface: The World Is Yours (2006), from a shell.",
    )
    parser.add_argument("--game", default=os.environ.get("SCARFACE_DIR", ""),
                        help="the folder the game is installed in, an .rcf or a disc image (default: $SCARFACE_DIR)")
    sub = parser.add_subparsers(dest="command", required=True)

    def with_find(one):
        one.add_argument("--game", dest="game_after", default=None, help=argparse.SUPPRESS)
        one.add_argument("--find", default="", help="only entries whose path contains this")
        one.add_argument("--regex", action="store_true", help="`--find` is a regular expression")
        return one

    with_find(sub.add_parser("list", help="the entries of the archives"))
    scripts = with_find(sub.add_parser("scripts", help="the scripts among the entries"))
    scripts.set_defaults(find="")

    extract = with_find(sub.add_parser("extract", help="write the entries that match to a folder"))
    extract.add_argument("--out", required=True, help="folder to write them in")

    one = sub.add_parser("decompile", help="one script as Torque text")
    one.add_argument("--game", dest="game_after", default=None, help=argparse.SUPPRESS)
    one.add_argument("name", help="the path inside the archive, as `list` prints it")
    one.add_argument("--no-names", action="store_true", help="keep the hashed names (stx...) as they are")

    search = sub.add_parser("search", help="search the decompiled scripts")
    search.add_argument("--game", dest="game_after", default=None, help=argparse.SUPPRESS)
    search.add_argument("--for", dest="for_", required=True, help="a regular expression")
    search.add_argument("--max", type=int, default=0, help="stop after this many lines (0: no limit)")
    search.add_argument("--no-names", action="store_true", help="do not resolve hashed names")

    exe = sub.add_parser("exe-strings", help="the strings of Scarface.exe's .rdata, with their addresses")
    exe.add_argument("--game", dest="game_after", default=None, help=argparse.SUPPRESS)
    exe.add_argument("--for", dest="for_", default="", help="only strings that contain this")
    exe.add_argument("--calls", action="store_true", help="only script statements the engine itself calls")
    exe.add_argument("--exe", default="", help="another Scarface.exe (default: the one in the game folder)")

    args = parser.parse_args(argv)
    args.game = getattr(args, "game_after", None) or args.game
    if not args.game:
        parser.error("give --game or set SCARFACE_DIR to the folder the game is installed in")
    run = {
        "list": command_list,
        "scripts": command_scripts,
        "extract": command_extract,
        "decompile": command_decompile,
        "search": command_search,
        "exe-strings": command_exe_strings,
    }[args.command]
    if args.command == "exe-strings":
        return run(None, args)
    game = Game(args.game)
    try:
        return run(game, args)
    finally:
        game.close()


if __name__ == "__main__":
    sys.exit(main())
