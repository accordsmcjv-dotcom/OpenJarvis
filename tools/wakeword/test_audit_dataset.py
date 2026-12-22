import tempfile
import unittest
import wave
from pathlib import Path

from audit_dataset import audit_dataset, inspect_wav


def make_wav(path: Path, rate: int = 16000, channels: int = 1, frames: int = 16000, value: int = 1000) -> None:
    payload = value.to_bytes(2, "little", signed=True) * frames * channels
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(payload)


class WakeWordDatasetAuditTests(unittest.TestCase):
    def test_accepts_16khz_mono_pcm(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "positive.wav"
            make_wav(path)
            result = inspect_wav(path)
            self.assertEqual(result["sample_rate_hz"], 16000)
            self.assertEqual(result["channels"], 1)
            self.assertEqual(result["duration_seconds"], 1.0)

    def test_rejects_wrong_sample_rate(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "wrong-rate.wav"
            make_wav(path, rate=48000)
            with self.assertRaisesRegex(ValueError, "expected 16000 Hz"):
                inspect_wav(path)

    def test_rejects_stereo(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "stereo.wav"
            make_wav(path, channels=2)
            with self.assertRaisesRegex(ValueError, "expected mono"):
                inspect_wav(path)

    def test_flags_duplicate_audio_across_labels(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            positive = root / "positive"
            negative = root / "negative"
            positive.mkdir()
            negative.mkdir()
            make_wav(positive / "a.wav")
            make_wav(negative / "copy.wav")
            report = audit_dataset(positive, negative)
            self.assertEqual(len(report["duplicates"]), 1)
            self.assertFalse(report["training_ready"])
            self.assertFalse(report["model_trained"])

    def test_flags_near_full_scale_samples(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "hot.wav"
            make_wav(path, value=32767)
            result = inspect_wav(path)
            self.assertTrue(result["clipping_warning"])
            self.assertEqual(result["near_full_scale_samples"], 16000)


if __name__ == "__main__":
    unittest.main()
