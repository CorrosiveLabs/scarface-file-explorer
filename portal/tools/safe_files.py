"""Writing a file so nobody ever sees half of it: into a temporary file first, then swapped into place. Used for
the generated files (registry_outputs.py) and for what the portal and the file explorer keep between starts."""
import os
import time
from pathlib import Path


def replace_file(tmp: Path, path: Path, tries: int = 20, wait: float = 0.25) -> None:
    """Put a finished temporary file in place of `path`. On Windows this is refused for as long as another
    program has `path` open (git while it adds the file, a virus scanner, an editor), so it is tried again
    for a few seconds before giving up."""
    for left in range(tries - 1, -1, -1):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if not left:
                raise
            time.sleep(wait)


def temporary_for(path: Path) -> Path:
    """Where to write `path`'s new text before it replaces the old. The name carries this program's process
    number: the portal and a `registry_outputs.py` run next to it write the same files, and with one shared
    name each could move the other's half-written file into place."""
    return path.with_name(f"{path.name}.{os.getpid()}.tmp")
