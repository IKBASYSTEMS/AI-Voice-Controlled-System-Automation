from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import Any

from commands import app_commands, system_commands


@dataclass(frozen=True)
class Command:
    id: str
    argv: list[str]
    description: str
    timeout_s: float = 60.0


@dataclass(frozen=True)
class CommandResult:
    ok: bool
    returncode: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class ResolvedCommand:
    command: Command
    response_on_success: str
    response_on_failure: str | None = None
    match_action: str | None = None
    match_target: str | None = None


class CommandExecutor:
    def run(self, command: Command) -> CommandResult:
        if not command.argv or not isinstance(command.argv, list):
            return CommandResult(ok=False, returncode=127, stdout="", stderr="Empty command.")
        if any(("\n" in a) or ("\r" in a) or ("\x00" in a) for a in command.argv if isinstance(a, str)):
            return CommandResult(ok=False, returncode=126, stdout="", stderr="Invalid argument.")

        try:
            p = subprocess.run(
                command.argv,
                capture_output=True,
                text=True,
                check=False,
                timeout=command.timeout_s,
            )
            return CommandResult(ok=p.returncode == 0, returncode=p.returncode, stdout=p.stdout or "", stderr=p.stderr or "")
        except subprocess.TimeoutExpired:
            return CommandResult(ok=False, returncode=124, stdout="", stderr="Command timed out.")
        except FileNotFoundError:
            return CommandResult(ok=False, returncode=127, stdout="", stderr="Program not found.")
        except Exception as e:
            return CommandResult(ok=False, returncode=1, stdout="", stderr=str(e))


class CommandRegistry:
    def __init__(self, commands: list[ResolvedCommand]) -> None:
        self._commands = commands
        self._by_id = {c.command.id: c for c in commands}
        self._allowed_programs = {c.command.argv[0] for c in commands if c.command.argv}

    @classmethod
    def from_defaults(cls, custom: list[dict] | None = None) -> "CommandRegistry":
        base: list[ResolvedCommand] = [
            ResolvedCommand(
                command=_convert(system_commands.list_files()),
                response_on_success="Listed files.",
            ),
            ResolvedCommand(
                command=_convert(system_commands.current_dir()),
                response_on_success="Here’s your current directory.",
            ),
            ResolvedCommand(
                command=_convert(system_commands.system_memory()),
                response_on_success="Here are the memory stats.",
            ),
            ResolvedCommand(
                command=Command(
                    id="run_server",
                    argv=["python", "-m", "http.server", "8000"],
                    description="Run a local HTTP server on port 8000",
                    timeout_s=5.0,
                ),
                response_on_success="Started server (python -m http.server 8000).",
                response_on_failure="Couldn't start the server.",
            ),
        ]

        for item in (custom or []):
            rc = _resolved_from_custom(item)
            if rc:
                base.append(rc)
        return cls(base)

    def resolve(self, intent: dict[str, Any]) -> ResolvedCommand | None:
        action = str(intent.get("action") or "unknown").strip()
        target = str(intent.get("target") or "").strip().lower()

        if action == "open_app":
            spec = app_commands.open_app(target)
            if not spec:
                return None
            cmd = Command(id=spec.id, argv=spec.argv, description=spec.description, timeout_s=10.0)
            if cmd.argv[0] not in self._allowed_programs and not _is_safe_new_program(cmd.argv[0]):
                return None
            return ResolvedCommand(command=cmd, response_on_success=f"Opening {target}.", response_on_failure=f"Couldn't open {target}.")

        for rc in self._commands:
            if rc.match_action and rc.match_action == action:
                if rc.match_target is None or rc.match_target == "" or rc.match_target == target:
                    return rc

        if action in {"list_files", "current_dir", "system_memory", "run_server"}:
            rc = self._by_id.get(action)
            if not rc:
                return None
            return rc

        return None


def _convert(spec: system_commands.CommandSpec) -> Command:
    return Command(id=spec.id, argv=list(spec.argv), description=spec.description, timeout_s=20.0)


def _resolved_from_custom(item: dict[str, Any]) -> ResolvedCommand | None:
    try:
        cid = str(item.get("id") or "").strip()
        match_action = str(item.get("match_action") or "").strip()
        match_target = str(item.get("match_target") or "").strip().lower()
        argv = item.get("argv")
        desc = str(item.get("description") or cid).strip() or cid
        ok_resp = str(item.get("response_on_success") or "Done.").strip()
        fail_resp = str(item.get("response_on_failure") or "Command failed.").strip()
        timeout_s = float(item.get("timeout_s") or 60.0)
        if not cid or not isinstance(argv, list) or not argv or not all(isinstance(x, str) and x for x in argv):
            return None
        if item.get("shell") is True:
            return None
        if not match_action:
            return None
        cmd = Command(id=cid, argv=argv, description=desc, timeout_s=timeout_s)
        return ResolvedCommand(
            command=cmd,
            response_on_success=ok_resp,
            response_on_failure=fail_resp,
            match_action=match_action,
            match_target=match_target,
        )
    except Exception:
        return None


def _is_safe_new_program(prog: str) -> bool:
    return prog in {"open", "cmd", "python", "ls", "pwd", "vm_stat", "free", "google-chrome", "chromium-browser", "code", "x-terminal-emulator"}

