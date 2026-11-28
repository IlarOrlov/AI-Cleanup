"""Entry point for the single-file executables.

Double-clicked (or files dropped onto it): opens the GUI.
Run from a terminal with arguments, or with piped stdin: behaves exactly like the `ai-cleanup` CLI.
"""
from __future__ import annotations

import sys


def _attach_windows_console() -> bool:
    """A windowed Windows exe starts with no stdout/stderr. Reconnect them to the console
    (or redirected pipe/file) of whatever launched us. Returns True if launched from a terminal."""
    import ctypes
    import msvcrt

    k32 = ctypes.windll.kernel32
    k32.GetStdHandle.restype = ctypes.c_void_p
    invalid = (None, 0, ctypes.c_void_p(-1).value)
    attached = bool(k32.AttachConsole(-1))  # ATTACH_PARENT_PROCESS
    found = False
    for name, std_id in (("stdout", -11), ("stderr", -12)):
        if getattr(sys, name) is not None:
            found = True
            continue
        stream = None
        handle = k32.GetStdHandle(std_id)
        if handle not in invalid:
            try:
                fd = msvcrt.open_osfhandle(handle, 0)
                stream = open(fd, "w", encoding="utf-8", errors="replace", buffering=1)
            except OSError:
                stream = None
        if stream is None and attached:
            stream = open("CONOUT$", "w", encoding="utf-8", errors="replace", buffering=1)
        if stream is not None:
            setattr(sys, name, stream)
            setattr(sys, f"__{name}__", stream)
            found = True
    if attached and sys.stdout is not None:
        sys.stdout.write("\n")  # the shell prompt has already been printed; start on a fresh line
    return attached or found


def _stdin_has_data() -> bool:
    """True for `cmd | app` or `app < file`; False for a tty or /dev/null (desktop launchers)."""
    import os
    import stat
    try:
        mode = os.fstat(sys.stdin.fileno()).st_mode
    except (AttributeError, OSError, ValueError):
        return False
    return stat.S_ISFIFO(mode) or stat.S_ISREG(mode)


def _want_cli(args: list[str]) -> bool:
    if "--gui" in args:
        return False
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        # Files dragged onto the .exe arrive as arguments with no console: open them in the GUI.
        return _attach_windows_console() and (bool(args) or _stdin_has_data())
    return bool(args) or _stdin_has_data()


def main() -> int:
    args = sys.argv[1:]
    if _want_cli(args):
        from .cli import main as cli_main
        return cli_main(args)
    from .gui import run
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
