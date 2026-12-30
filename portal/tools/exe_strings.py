# SPDX-License-Identifier: GPL-3.0-or-later
"""The strings of the PC game's own executable, with the addresses the decompilation uses.

The retail US PC 1.00.2 ``Scarface.exe`` is wrapped by SecuROM, which packs the code sections only: ``.rdata`` is
plain in the file. The decompilation refers to script function names, script lines and property names by the address
of their text in that section (``DAT_0x0073C5A8`` and so on), so the names the engine calls can be read back:

    from tools.exe_strings import ExeStrings

    exe = ExeStrings(Path(".../Scarface.exe"))
    exe.find("Taunt")       # [(0x0073C5A8, "GiveInVehicleTaunt"), (0x0073C5BC, "HasInVehicleTauntContext"), ...]
    exe.calls()              # the strings that are script statements, such as "DisplayTutorial(..." or "...;"

Nothing is copied out of the game: the addresses and the texts are shown, as everywhere else in the explorer.

Source: the retail PC 1.00.2 ``Scarface.exe`` — the DOS and PE headers, the section table and ``.rdata``.
"""

from __future__ import annotations

import re
import struct
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

#: The section whose text the decompilation cites by address. The code is packed; this one is not.
RDATA = ".rdata"

#: The shortest run of printable characters that counts as a string.
SHORTEST = 4

#: Characters that may stand in a string of the program (the C locale, as `strings` takes it).
_PRINTABLE = bytes(range(0x20, 0x7F)) + b"\t"

#: What a script statement of the engine looks like: a name, an argument list and maybe a semicolon.
_STATEMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\(.*\)\s*;?$")


class ExeError(Exception):
    pass


def _sections(data: bytes) -> List[Tuple[str, int, int, int, int]]:
    """(name, virtual address, virtual size, raw offset, raw size) of each section."""
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise ExeError("not a DOS executable")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ExeError("no PE header")
    count = struct.unpack_from("<H", data, pe + 6)[0]
    optional_size = struct.unpack_from("<H", data, pe + 20)[0]
    optional = pe + 24
    if optional_size < 64:
        raise ExeError("no PE optional header")
    base = struct.unpack_from("<I", data, optional + 28)[0]
    table = optional + optional_size
    out = []
    for i in range(count):
        at = table + 40 * i
        name = data[at:at + 8].rstrip(b"\0").decode("latin-1")
        vsize, vaddr, rsize, raddr = struct.unpack_from("<IIII", data, at + 8)
        out.append((name, base + vaddr, vsize, raddr, rsize))
    return out


class ExeStrings:
    """The strings of ``Scarface.exe``'s ``.rdata``, with their virtual addresses."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.sections = _sections(self.data)
        find = [s for s in self.sections if s[0].lower() == RDATA]
        if not find:
            raise ExeError(f"no {RDATA} section in {self.path.name}")
        (_name, self.address, _vsize, self.offset, self.size) = find[0]

    def read(self, address: int, size: int = 256) -> bytes:
        """The bytes at a virtual address of the section, as far as the section goes."""
        if not self.address <= address < self.address + self.size:
            return b""
        start = self.offset + (address - self.address)
        return self.data[start:start + size]

    def text_at(self, address: int) -> str:
        """The NUL-terminated string at a virtual address; empty when there is none."""
        raw = self.read(address, 512)
        end = raw.find(b"\0")
        if end < 0:
            end = len(raw)
        return raw[:end].decode("latin-1")

    def strings(self, shortest: int = SHORTEST) -> Iterator[Tuple[int, str]]:
        """Every run of printable characters in the section, with where it starts."""
        section = self.data[self.offset:self.offset + self.size]
        start = None
        for i, byte in enumerate(section):
            if byte in _PRINTABLE:
                if start is None:
                    start = i
            elif start is not None:
                if i - start >= shortest:
                    yield self.address + start, section[start:i].decode("latin-1")
                start = None
        if start is not None and len(section) - start >= shortest:
            yield self.address + start, section[start:].decode("latin-1")

    def find(self, needle: str, ignore_case: bool = True) -> List[Tuple[int, str]]:
        """The strings that contain `needle`."""
        want = needle.lower() if ignore_case else needle
        out = []
        for address, text in self.strings():
            have = text.lower() if ignore_case else text
            if want in have:
                out.append((address, text))
        return out

    def calls(self) -> List[Tuple[int, str]]:
        """The strings that are script statements the engine itself calls: a name with an argument list, or a line
        that ends in a semicolon (``DisplayTutorial("TType_Visibility_Max")``, ``MM_GetMissionNameState('S05');``)."""
        out = []
        for address, text in self.strings():
            body = text.strip()
            if _STATEMENT.match(body):
                out.append((address, body))
        return out


def show(address: int, text: str) -> str:
    """One string, as the decompilation writes it: its address in the program and its text."""
    return f"0x{address:08X}  {text}"


if __name__ == "__main__":  # pragma: no cover - a look by hand
    import sys

    exe = ExeStrings(Path(sys.argv[1]))
    for one in exe.calls():
        print(show(*one))
