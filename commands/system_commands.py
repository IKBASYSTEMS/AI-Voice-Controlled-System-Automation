from __future__ import annotations

import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class CommandSpec:
    id: str
    argv: list[str]
    description: str


def list_files() -> CommandSpec:
    if sys.platform.startswith("win"):
        return CommandSpec(id="list_files", argv=["cmd", "/c", "dir"], description="List files")
    return CommandSpec(id="list_files", argv=["ls", "-la"], description="List files")


def current_dir() -> CommandSpec:
    if sys.platform.startswith("win"):
        return CommandSpec(id="current_dir", argv=["cmd", "/c", "cd"], description="Show current directory")
    return CommandSpec(id="current_dir", argv=["pwd"], description="Show current directory")


def system_memory() -> CommandSpec:
    if sys.platform == "darwin":
        return CommandSpec(id="system_memory", argv=["vm_stat"], description="Show memory stats")
    if sys.platform.startswith("linux"):
        return CommandSpec(id="system_memory", argv=["free", "-h"], description="Show memory stats")
    if sys.platform.startswith("win"):
        return CommandSpec(
            id="system_memory",
            argv=["cmd", "/c", "wmic", "OS", "get", "FreePhysicalMemory,TotalVisibleMemorySize", "/Value"],
            description="Show memory stats",
        )
    return CommandSpec(id="system_memory", argv=["python", "-c", "import os;print('Unsupported OS:', os.name)"], description="Show memory stats")

