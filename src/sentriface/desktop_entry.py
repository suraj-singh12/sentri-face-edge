"""Compiled entry point of the experimental desktop build (#236 W3).

The experimental desktop build (-DesktopExperimental) compiles this file instead of ui.py.
The desktop host starts it with ``--desktop-service`` first. The only other
invocations served are the installer's ``--request-shutdown`` helper, the
packaged self-test and ``--version``. A desktop build never serves the browser
interface: started any other way, it explains how to open SentriFace and stops.
"""
from __future__ import annotations

import sys

# Browser-mode switches a desktop backend still honours. None of them serves the interface.
HELPER_SWITCHES = frozenset({"--request-shutdown", "--release-self-test", "--version"})
REFUSED_MESSAGE = "Open SentriFace from the Start menu. This program is started by the SentriFace desktop app."


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["--desktop-service"]:
        from sentriface.desktop_service import main as desktop

        return desktop(args)
    from sentriface import build_shell

    if build_shell.shell() == build_shell.DESKTOP and not HELPER_SWITCHES.intersection(args):
        from sentriface.api_server import _show_packaged_startup_error

        print(REFUSED_MESSAGE)
        _show_packaged_startup_error(REFUSED_MESSAGE)
        return 2
    from sentriface.api_server import main as browser

    return browser()


if __name__ == "__main__":
    raise SystemExit(main())
