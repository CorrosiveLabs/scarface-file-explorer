# SPDX-License-Identifier: GPL-3.0-or-later
"""The PE reader of `portal/tools/exe_strings.py`, on a small executable made here (no game files)."""

import struct
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "portal" / "tools"
sys.path.insert(0, str(TOOLS))

from exe_strings import ExeError, ExeStrings  # noqa: E402

IMAGE_BASE = 0x400000
RDATA_VADDR = 0x1000
RDATA_RAW = 0x200


def a_pe(section: bytes, name: bytes = b".rdata") -> bytes:
    """A file with a DOS header, one PE section called `name` and `section` as its bytes."""
    data = bytearray(RDATA_RAW + len(section))
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HH", data, 0x84 + 2, 1, 0)          # NumberOfSections at pe+6
    struct.pack_into("<H", data, 0x84 + 16, 224)           # SizeOfOptionalHeader at pe+20
    optional = 0x84 + 20
    struct.pack_into("<I", data, optional + 28, IMAGE_BASE)  # ImageBase
    table = optional + 224
    data[table:table + 8] = name
    struct.pack_into("<IIII", data, table + 8, len(section), RDATA_VADDR, len(section), RDATA_RAW)
    data[RDATA_RAW:RDATA_RAW + len(section)] = section
    return bytes(data)


def with_file(data: bytes, use) -> None:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "Scarface.exe"
        path.write_bytes(data)
        use(path)


class StringsTest(unittest.TestCase):
    def test_strings_come_with_the_addresses_of_their_section(self):
        section = b"GiveInVehicleTaunt\0HasInVehicleTauntContext\0\x01\x02DisplayTutorial(\"TType_Cop_Escape\");\0"

        def check(path):
            exe = ExeStrings(path)
            found = exe.find("Taunt")
            self.assertEqual(
                [(at, text) for at, text in found],
                [
                    (IMAGE_BASE + RDATA_VADDR, "GiveInVehicleTaunt"),
                    (IMAGE_BASE + RDATA_VADDR + section.index(b"HasInVehicleTauntContext"), "HasInVehicleTauntContext"),
                ],
            )
            # The one string of the three that is a script statement.
            self.assertEqual(exe.calls(), [(IMAGE_BASE + RDATA_VADDR + section.index(b"DisplayTutorial"), 'DisplayTutorial("TType_Cop_Escape");')])
            # Its text is read back from the address, as the decompilation cites it.
            self.assertEqual(exe.text_at(IMAGE_BASE + RDATA_VADDR + section.index(b"HasInVehicleTauntContext")), "HasInVehicleTauntContext")

        with_file(a_pe(section), check)

    def test_another_section_is_not_read(self):
        def check(path):
            with self.assertRaises(ExeError):
                ExeStrings(path)

        with_file(a_pe(b"nothing here\0", name=b".data"), check)

    def test_a_file_that_is_no_executable(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "Scarface.exe"
            path.write_bytes(b"not an executable at all")
            with self.assertRaises(ExeError):
                ExeStrings(path)


if __name__ == "__main__":
    unittest.main()
