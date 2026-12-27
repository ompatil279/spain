from pathlib import Path
import tempfile
import unittest
import wave
import numpy as np
from sound.export import export


class AudioTests(unittest.TestCase):
    def test_source(self):
        with wave.open('sound/Pneumatic.wav','rb') as wav:
            self.assertEqual((wav.getnchannels(),wav.getsampwidth(),wav.getframerate()),(1,2,16000))
            samples = np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2')
            self.assertLess(max(abs(samples)),16000)
            self.assertGreater(samples.std(),200)
            self.assertEqual(samples[0],samples[-1])

    def test_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root/'test.pcm'
            samples = np.tile(np.array([50,-10,40],dtype='<i2'),(24*16000,1))
            samples.tofile(raw)
            export(raw,root)
            self.assertEqual(len(list(root.glob('*.wav'))),3)
            samples[11,2]=0
            samples.tofile(raw)
            with self.assertRaises(ValueError):
                export(raw,root)
