import sys
import tempfile
import wave
from pathlib import Path
import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from harness.agent_loop import ask_agent, log_event

SAMPLE_RATE = 16000
DURATION_SEC = 5
WHISPER_SIZE = "base"

def record_wav(out_path: Path, seconds: int = DURATION_SEC):
    print(f"Bolna shuru karein ({seconds}s)...")
    audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
    sd.wait()
    pcm = np.clip(audio[:, 0], -1.0, 1.0)
    pcm_i16 = (pcm * 32767).astype(np.int16)

    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm_i16.tobytes())

def transcribe(wav_path: Path) -> str:
    model = WhisperModel(WHISPER_SIZE, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(wav_path), beam_size=3)
    return " ".join(seg.text.strip() for seg in segments).strip()

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "cmd.wav"
        record_wav(wav)
        text = transcribe(wav)
        print(f"[TRANSCRIPT] {text}")
        log_event({"event": "voice_transcript", "text": text})
        if text:
            print(ask_agent(text))
