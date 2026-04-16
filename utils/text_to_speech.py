from __future__ import annotations


class TextToSpeech:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._engine = None

    def _get_engine(self):
        if self._engine is None:
            import pyttsx3  # type: ignore

            self._engine = pyttsx3.init()
        return self._engine

    def say(self, text: str) -> None:
        if not self.enabled:
            return
        if not text:
            return
        engine = self._get_engine()
        engine.say(text)
        engine.runAndWait()

