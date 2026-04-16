from __future__ import annotations

from pathlib import Path

import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write as wav_write


class AudioRecorder:
    def __init__(self, sample_rate: int = 16000, channels: int = 1) -> None:
        self.sample_rate = int(sample_rate)
        self.channels = int(channels)

    def record_to_wav(self, output_path: Path, seconds: float = 4.0) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        frames = int(self.sample_rate * float(seconds))
        audio = sd.rec(frames, samplerate=self.sample_rate, channels=self.channels, dtype="float32")
        sd.wait()
        audio_int16 = np.clip(audio, -1.0, 1.0)
        audio_int16 = (audio_int16 * 32767).astype(np.int16)
        wav_write(str(output_path), self.sample_rate, audio_int16)
        return output_path

