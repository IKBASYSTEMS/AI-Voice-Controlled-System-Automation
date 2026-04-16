from __future__ import annotations

from pathlib import Path


class WhisperSpeechToText:
    def __init__(self, model_name: str = "base") -> None:
        self.model_name = model_name
        self._model = None

    def _get_model(self):
        if self._model is None:
            import whisper  # type: ignore

            self._model = whisper.load_model(self.model_name)
        return self._model

    def transcribe(self, audio_path: Path) -> str:
        model = self._get_model()
        result = model.transcribe(str(audio_path), fp16=False)
        text = (result.get("text") or "").strip()
        return " ".join(text.split())

