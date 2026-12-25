from openjarvis.core.config import SpeechConfig
from openjarvis.speech._tts_discovery import default_voice_for


def test_shivam_daily_briefing_defaults_to_swapnil_j_marathi():
    config = SpeechConfig()
    expected = "sY45IbgHsqwL3lqU9fLk"
    assert config.tts_backend == "elevenlabs"
    assert config.voice_id == expected
    assert default_voice_for("elevenlabs") == expected
