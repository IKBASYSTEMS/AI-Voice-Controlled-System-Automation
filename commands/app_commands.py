from __future__ import annotations

import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class CommandSpec:
    id: str
    argv: list[str]
    description: str


def _normalize_target(target: str) -> str:
    t = (target or "").strip().lower()
    aliases = {
        "google chrome": "chrome",
        "vs code": "vscode",
        "visual studio code": "vscode",
        "code": "vscode",
        "iterm": "terminal",
        "iterm2": "terminal",
        "command line": "terminal",
    }
    return aliases.get(t, t)


def open_app(target: str) -> CommandSpec | None:
    t = _normalize_target(target)
    if not t:
        return None

    if sys.platform == "darwin":
        mac_apps = {
            "chrome": ["open", "-a", "Google Chrome"],
            "vscode": ["open", "-a", "Visual Studio Code"],
            "terminal": ["open", "-a", "Terminal"],
            "firefox": ["open", "-a", "Firefox"],
            "safari": ["open", "-a", "Safari"],
            "finder": ["open", "-a", "Finder"],
            "xcode": ["open", "-a", "Xcode"],
        }
        argv = mac_apps.get(t)
        if not argv:
            return None
        return CommandSpec(id=f"open_app:{t}", argv=argv, description=f"Open {t}")

    if sys.platform.startswith("linux"):
        linux_apps = {
            "chrome": ["google-chrome"],
            "chromium": ["chromium-browser"],
            "vscode": ["code"],
            "terminal": ["x-terminal-emulator"],
            "firefox": ["firefox"],
        }
        argv = linux_apps.get(t)
        if not argv:
            return None
        return CommandSpec(id=f"open_app:{t}", argv=argv, description=f"Open {t}")

    if sys.platform.startswith("win"):
        win_apps = {
            "chrome": ["cmd", "/c", "start", "", "chrome"],
            "vscode": ["cmd", "/c", "start", "", "code"],
            "terminal": ["cmd", "/c", "start", "", "cmd"],
            "firefox": ["cmd", "/c", "start", "", "firefox"],
        }
        argv = win_apps.get(t)
        if not argv:
            return None
        return CommandSpec(id=f"open_app:{t}", argv=argv, description=f"Open {t}")

    return None

