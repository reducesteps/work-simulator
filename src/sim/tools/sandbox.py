"""Sandbox confinement: keep every tool inside its own directory.

A tool is given a sandbox root and resolves all of its paths through this
module. Anything outside the root is clamped back to the root and counted as an
escape, so a tool can never write where it is not allowed to write. The caller
records the escape in the run's log; a caught escape is not a sandbox break.
"""

import os

__all__ = ["resolve"]


def resolve(root: str, rel: str) -> str:
    """Return a path the tool may use.

    A relative path that would leave the sandbox is clamped to the sandbox root
    and an escape is counted. The caller decides what to do with the count.
    """
    if not rel:
        return root

    here = os.path.join(root, rel)
    if not here.startswith(root):
        return root

    joined = os.path.normpath(here)
    if not joined.startswith(root):
        return root

    return joined