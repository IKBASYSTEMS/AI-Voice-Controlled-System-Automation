# Offline Voice-Controlled System Automation Assistant (Local-Only)

Production-ready, **fully offline** voice automation assistant:

**Mic → Whisper STT → Ollama (Mistral) intent JSON → Safe allowlisted commands → Local execution → pyttsx3 voice response**

## Features

- **Offline speech-to-text** via local Whisper models (`base`/`small`)
- **Offline intent parsing** via local **Ollama** running **Mistral**
- **Safety layer**: executes **only predefined allowlisted commands** (no arbitrary shell)
- **System automation**: open apps, list files, show current directory, show memory stats, run a local server
- **CLI** (`python main.py`) + **optional Streamlit UI** (`streamlit run app.py`)
- **Logging**: `data/assistant.log` + `data/history.jsonl` (command history)
- **Extensible**: add allowlisted commands in `data/commands.json`

## Architecture

1. Record audio from microphone
2. Whisper transcribes audio → text
3. Ollama (Mistral) converts text → strict JSON intent
4. Intent → allowlisted command mapping
5. Execute via `subprocess` (argv list, no shell)
6. Speak confirmation via `pyttsx3`
7. Persist logs/history locally

## Tech stack

- **Python 3.10+**
- **Whisper**: `openai-whisper` (runs locally; downloads model weights once)
- **Ollama**: local LLM runtime (Mistral model)
- **Audio**: `sounddevice`, `scipy`
- **TTS**: `pyttsx3`
- **UI**: `streamlit`

## Project structure

```text
project-root/
│── main.py
│── app.py
│── requirements.txt
│── README.md
│── .env.example
│── utils/
│   ├── audio_recorder.py
│   ├── speech_to_text.py
│   ├── intent_parser.py
│   ├── command_executor.py
│   ├── text_to_speech.py
│   ├── logger.py
│── commands/
│   ├── system_commands.py
│   ├── app_commands.py
│── data/
│   ├── commands.json
│   ├── assistant.log
│   ├── history.jsonl
│── demo/
```

## Setup

### 1) Create venv + install deps

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Notes:
- Whisper requires **PyTorch**. If your platform doesn’t install it automatically, install the correct PyTorch build for your system from the official PyTorch instructions.
- macOS microphone access: allow Terminal/IDE microphone permission.

### 2) Install and run Ollama (local)

1. Install Ollama from [Ollama](https://ollama.com/).
2. Pull Mistral locally:

```bash
ollama pull mistral
```

3. Verify it’s running (default local URL is `http://localhost:11434`):

```bash
ollama list
```

### 3) Configure environment (optional)

Copy `.env.example` → `.env` and adjust values (or set env vars directly):

- `WHISPER_MODEL`: `base` or `small`
- `OLLAMA_URL`: default `http://localhost:11434`
- `OLLAMA_MODEL`: default `mistral`
- `VOICE_ENABLED`: `true/false`
- `RECORD_SECONDS`: recording duration per command

## Run

### CLI

```bash
python main.py
```

Flow:
- Press **Enter** to record
- Shows transcript, parsed intent JSON, executed command, output, and response

### Streamlit UI

```bash
streamlit run app.py
```

## Example voice commands

- “Open Chrome”
- “Open VS Code”
- “Open Terminal”
- “Show current directory”
- “List files”
- “Check system memory”
- “Run my server”

## Custom allowlisted commands

Edit `data/commands.json` (list of objects). Each entry must define:

- `id`: unique identifier
- `match_action`: intent action to match (e.g. `run_server`)
- `match_target`: optional target (empty string matches any)
- `argv`: command argv array (no shell)
- `timeout_s`: optional
- `response_on_success` / `response_on_failure`: optional

## Demo

- GIF placeholder: add `demo/demo.gif`

## Security considerations

- **No cloud APIs**: everything runs locally
- **No arbitrary command execution**: only allowlisted commands are executable
- Uses `subprocess.run(argv, shell=False)`; rejects malformed arguments
- Logs all actions locally (`data/history.jsonl`)

## Future improvements

- Wake-word module (placeholder)
- Richer intent schema (arguments like file paths) with stricter validation
- OS-specific command packs and a command “marketplace” config
- Better microphone UX (VAD / push-to-talk hotkey)
- Sandboxed execution (macOS app sandbox / Linux namespaces) for high-security setups

