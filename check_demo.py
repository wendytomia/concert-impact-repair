"""Run an isolated round-trip and nontrivial processing check."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import numpy as np
from scipy.io import wavfile
from make_demo import demo_signal


def main():
    root = Path(__file__).resolve().parent
    cfg = json.loads((root / 'demo.json').read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        original = demo_signal()
        wavfile.write(temp / 'source.wav', 48000, original)
        cfg['input'] = 'source.wav'
        (temp / 'config.json').write_text(json.dumps(cfg), encoding='utf-8')
        for strength, name in [(0, 'unchanged'), (1, 'processed')]:
            subprocess.run([sys.executable, str(root / 'repair.py'), '--config',
                            str(temp / 'config.json'), '--strength', str(strength),
                            '--out', str(temp / (name + '.wav'))], check=True, capture_output=True)
        fs, unchanged = wavfile.read(temp / 'unchanged.wav')
        fs2, processed = wavfile.read(temp / 'processed.wav')
        assert fs == fs2 == 48000
        assert np.array_equal(original, unchanged), 'Strength zero must preserve PCM samples.'
        assert processed.shape == original.shape
        assert not np.array_equal(processed, original), 'Processing must modify the target.'
        assert np.abs(processed.astype(np.int32)).max() < 32767
        # Away from STFT window edges, unaffected samples should agree to quantization precision.
        assert np.max(np.abs(processed[:2*fs].astype(int) - original[:2*fs].astype(int))) <= 1
        assert np.array_equal(wavfile.read(temp / 'source.wav')[1], original), 'Source was modified.'
        attempt = subprocess.run([sys.executable, str(root / 'repair.py'), '--config',
                                  str(temp / 'config.json'), '--out', str(temp / 'processed.wav')],
                                 capture_output=True)
        assert attempt.returncode != 0, 'Existing output should not be overwritten.'
    print('PASS: sample identity at strength=0, target change, duration/channels, headroom, source preservation, overwrite refusal.')


if __name__ == '__main__':
    main()
