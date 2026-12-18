
import os
import subprocess
import sys
import threading
import time
import wave

import numpy as np

from . import config

RATE = 22050
_busy_until = 0.0


def _save_wav(path, samples):
    data = (np.clip(samples, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())


def _tone(freq, seconds, volume):
    t = np.linspace(0, seconds, int(RATE * seconds), endpoint=False)
    return volume * np.sin(2 * np.pi * freq * t)


def make_sounds():
    os.makedirs(config.SOUND_DIR, exist_ok=True)
    soft = os.path.join(config.SOUND_DIR, "soft.wav")
    loud = os.path.join(config.SOUND_DIR, "loud.wav")
    if not os.path.exists(soft):
        _save_wav(soft, _tone(800, 0.4, 0.5))
    if not os.path.exists(loud):
        parts = []
        for _ in range(3):
            parts.append(_tone(1000, 0.25, 1.0))
            parts.append(_tone(1500, 0.25, 1.0))
        _save_wav(loud, np.concatenate(parts))


def _worker(kind, path):
    try:
        if sys.platform.startswith("win"):
            import winsound
            try:
                winsound.PlaySound(path, winsound.SND_FILENAME)
            except Exception:
                pattern = [(1000, 250), (1500, 250)] * (3 if kind == "loud" else 1)
                for freq, ms in pattern:
                    winsound.Beep(freq, ms)
        elif sys.platform == "darwin":
            subprocess.run(["afplay", path])
        else:
            subprocess.run(["aplay", "-q", path])
    except Exception:
        print("\a")


def play(kind):
    """Play the "soft" or "loud" alarm on a background thread so video is never blocked."""
    global _busy_until
    make_sounds()
    now = time.time()
    if now < _busy_until:
        return
    _busy_until = now + (1.6 if kind == "loud" else 0.5)
    path = os.path.abspath(os.path.join(config.SOUND_DIR, kind + ".wav"))
    threading.Thread(target=_worker, args=(kind, path), daemon=True).start()
