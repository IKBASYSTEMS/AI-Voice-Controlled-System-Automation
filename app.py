from __future__ import annotations

import json
import os
from pathlib import Path

import streamlit as st

from utils.audio_recorder import AudioRecorder
from utils.command_executor import CommandExecutor, CommandRegistry
from utils.intent_parser import OllamaIntentParser
from utils.logger import log_history, setup_logging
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


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    setup_logging(DATA_DIR / "assistant.log")

    st.set_page_config(page_title="Offline Voice Assistant", page_icon="🎙️", layout="centered")
    st.title("Offline Voice-Controlled Automation Assistant")
    st.caption("Local-only: Whisper (STT) → Ollama/Mistral (intent) → allowlisted command execution → pyttsx3 (TTS)")

    whisper_model = os.getenv("WHISPER_MODEL", "base")
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "mistral")
    voice_enabled = _env_bool("VOICE_ENABLED", True)
    record_seconds = float(os.getenv("RECORD_SECONDS", "4.0"))
    commands_config = Path(os.getenv("COMMANDS_CONFIG", str(DATA_DIR / "commands.json")))

    if "log_items" not in st.session_state:
        st.session_state.log_items = []

    with st.sidebar:
        st.header("Settings")
        record_seconds = st.slider("Record seconds", min_value=1.0, max_value=10.0, value=float(record_seconds), step=0.5)
        voice_enabled = st.checkbox("Voice feedback (pyttsx3)", value=voice_enabled)
        st.text_input("Whisper model", value=whisper_model, key="whisper_model")
        st.text_input("Ollama URL", value=ollama_url, key="ollama_url")
        st.text_input("Ollama model", value=ollama_model, key="ollama_model")

    stt = WhisperSpeechToText(model_name=st.session_state.whisper_model)
    intent_parser = OllamaIntentParser(base_url=st.session_state.ollama_url, model=st.session_state.ollama_model)
    tts = TextToSpeech(enabled=voice_enabled)
    registry = CommandRegistry.from_defaults(custom=_load_custom_commands(commands_config))
    executor = CommandExecutor()
    recorder = AudioRecorder()

    col1, col2 = st.columns([1, 1])
    with col1:
        start = st.button("Start Listening", type="primary", use_container_width=True)
    with col2:
        clear = st.button("Clear Logs", use_container_width=True)

    if clear:
        st.session_state.log_items = []

    if start:
        audio_path = DATA_DIR / "last_command.wav"
        with st.status("Recording → transcribing → parsing → executing", expanded=True) as status:
            try:
                recorder.record_to_wav(audio_path, seconds=record_seconds)
                st.write("Recorded audio.")

                transcript = stt.transcribe(audio_path)
                st.write("Transcript:", transcript or "(empty)")
                if not transcript:
                    status.update(label="No speech detected.", state="error")
                    return

                intent = intent_parser.parse(transcript)
                st.json(intent)

                resolved = registry.resolve(intent)
                if not resolved:
                    target = str(intent.get("target") or "").strip()
                    if target:
                        response = f"'{target}' is not in the allowlist yet."
                    else:
                        response = "That command is not in the allowlist yet."
                    st.write(response)
                    tts.say(response)
                    st.session_state.log_items.append(
                        {"transcript": transcript, "intent": intent, "command": None, "response": response}
                    )
                    log_history(DATA_DIR / "history.jsonl", transcript, intent, None, response)
                    status.update(label="Rejected (not allowlisted).", state="complete")
                    return

                st.code(" ".join(resolved.command.argv))
                result = executor.run(resolved.command)
                output = (result.stdout or "").strip() or (result.stderr or "").strip() or "(no output)"
                st.text_area("Command output", value=output, height=180)

                response = resolved.response_on_success if result.ok else (resolved.response_on_failure or "Command failed.")
                st.write("Response:", response)
                tts.say(response)

                st.session_state.log_items.append(
                    {
                        "transcript": transcript,
                        "intent": intent,
                        "command": {"id": resolved.command.id, "argv": resolved.command.argv},
                        "response": response,
                        "ok": result.ok,
                    }
                )
                log_history(
                    DATA_DIR / "history.jsonl",
                    transcript,
                    intent,
                    {"id": resolved.command.id, "argv": resolved.command.argv, "returncode": result.returncode},
                    response,
                )
                status.update(label="Done.", state="complete")
            except Exception as e:
                st.exception(e)
                status.update(label="Failed.", state="error")

    st.subheader("Logs")
    for item in reversed(st.session_state.log_items[-50:]):
        with st.chat_message("assistant" if item.get("ok", True) else "system"):
            st.markdown(f"**Transcript:** {item.get('transcript','')}")
            st.markdown("**Intent:**")
            st.code(json.dumps(item.get("intent", {}), indent=2, ensure_ascii=False))
            st.markdown("**Command:**")
            st.code(json.dumps(item.get("command", None), indent=2, ensure_ascii=False))
            st.markdown(f"**Response:** {item.get('response','')}")


if __name__ == "__main__":
    main()

