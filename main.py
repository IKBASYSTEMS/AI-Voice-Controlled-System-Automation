from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from utils.audio_recorder import AudioRecorder
from utils.command_executor import CommandExecutor, CommandRegistry, ResolvedCommand
from utils.intent_parser import OllamaIntentParser
from utils.logger import get_logger, log_history, setup_logging
from utils.speech_to_text import WhisperSpeechToText
from utils.text_to_speech import TextToSpeech


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"


def _env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "yes", "y", "on"}


def _load_custom_commands(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def _print_block(title: str, value: str) -> None:
    print(f"\n== {title} ==")
    print(value)


def run_cli() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    setup_logging(DATA_DIR / "assistant.log")
    log = get_logger(__name__)

    whisper_model = os.getenv("WHISPER_MODEL", "base")
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "mistral")
    voice_enabled = _env_bool("VOICE_ENABLED", True)
    record_seconds = float(os.getenv("RECORD_SECONDS", "4.0"))
    commands_config = Path(os.getenv("COMMANDS_CONFIG", str(DATA_DIR / "commands.json")))

    stt = WhisperSpeechToText(model_name=whisper_model)
    intent_parser = OllamaIntentParser(base_url=ollama_url, model=ollama_model)
    tts = TextToSpeech(enabled=voice_enabled)

    registry = CommandRegistry.from_defaults(custom=_load_custom_commands(commands_config))
    executor = CommandExecutor()
    recorder = AudioRecorder()

    print("Offline Voice Automation Assistant (local-only)")
    print("Press Enter to record. Type 'q' then Enter to quit.\n")

    while True:
        user_in = input("> ").strip().lower()
        if user_in in {"q", "quit", "exit"}:
            break

        audio_path = DATA_DIR / "last_command.wav"
        try:
            recorder.record_to_wav(audio_path, seconds=record_seconds)
        except Exception as e:
            msg = f"Audio recording failed: {e}"
            log.exception(msg)
            print(msg)
            continue

        try:
            transcript = stt.transcribe(audio_path)
        except Exception as e:
            msg = f"Transcription failed: {e}"
            log.exception(msg)
            print(msg)
            continue

        _print_block("Transcript", transcript or "(empty)")
        if not transcript:
            continue

        try:
            intent = intent_parser.parse(transcript)
        except Exception as e:
            msg = f"Intent parsing failed: {e}"
            log.exception(msg)
            print(msg)
            continue

        _print_block("Parsed intent (JSON)", json.dumps(intent, indent=2, ensure_ascii=False))

        resolved: ResolvedCommand | None = registry.resolve(intent)
        if not resolved:
            target = str(intent.get("target") or "").strip()
            if target:
                response = f"'{target}' is not in the allowlist yet."
            else:
                response = "That command is not in the allowlist yet."
            _print_block("Response", response)
            tts.say(response)
            log_history(DATA_DIR / "history.jsonl", transcript, intent, None, response)
            continue

        _print_block("Command", " ".join(resolved.command.argv))
        result = executor.run(resolved.command)

        response = resolved.response_on_success if result.ok else (resolved.response_on_failure or "Command failed.")
        _print_block("Result", (result.stdout or "").strip() or (result.stderr or "").strip() or "(no output)")
        _print_block("Response", response)

        tts.say(response)
        log_history(
            DATA_DIR / "history.jsonl",
            transcript,
            intent,
            {
                "id": resolved.command.id,
                "argv": resolved.command.argv,
                "returncode": result.returncode,
            },
            response,
        )

    print("Bye.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli())

