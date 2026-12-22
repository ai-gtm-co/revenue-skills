"""Allow a normal relative sibling path while retaining the existing link checks."""
from argparse import ArgumentTypeError
import os
from pathlib import Path


def local_path(value):
    raw = Path(value)
    absolute = Path(os.path.abspath(raw))
    try:
        if absolute != raw.resolve() or absolute != absolute.resolve():
            raise ValueError
    except (OSError, ValueError, RuntimeError):
        raise ArgumentTypeError("Use a regular local path without links.") from None
    return absolute
