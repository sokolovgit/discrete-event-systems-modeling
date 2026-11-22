"""Перевірка перед синтетичним вводом: на передньому плані має бути AnyLogic або вікно моделі."""

import subprocess
import sys

ALLOWED = {"AnyLogic", "Chromium", "AnyLogic Model"}


def frontmost() -> str:
    script = 'tell application "System Events" to get name of first process whose frontmost is true'
    return subprocess.run(
        ["osascript", "-e", script], capture_output=True, text=True
    ).stdout.strip()


def require() -> None:
    app = frontmost()
    if app not in ALLOWED:
        sys.exit(f"скасовано: на передньому плані {app!r}, а не AnyLogic")
