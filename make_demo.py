"""Generate a deterministic synthetic example; contains no concert recording."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile


def demo_signal(fs=48000):
    t = np.arange(fs * 8) / fs
    music = 0.12 * np.sin(2 * np.pi * 220 * t) + 0.07 * np.sin(2 * np.pi * 440 * t)
    q = t - 2.82
    active = q >= 0
    impact = np.zeros_like(t)
    rng = np.random.default_rng(42)
    impact[active] = np.exp(-q[active] / 0.085) * (
        0.42 * np.sin(2 * np.pi * 90 * q[active]) + 0.07 * rng.standard_normal(active.sum())
    )
    stereo = np.column_stack((music + impact, 0.85 * music + 0.9 * impact))
    return np.rint(stereo * 32768).astype(np.int16)


if __name__ == '__main__':
    path = Path(__file__).resolve().parent / 'data' / 'demo.wav'
    if path.exists():
        raise SystemExit('data/demo.wav already exists; keep it and run repair.py --config demo.json.')
    path.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(path, 48000, demo_signal())
    print(f'Created: {path}')
