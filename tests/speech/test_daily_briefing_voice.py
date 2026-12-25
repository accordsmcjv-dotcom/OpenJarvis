from openjarvis.core.config import SpeechConfig
from openjarvis.speech._tts_discovery import default_voice_for


def test_shivam_daily_briefing_defaults_to_swapnil_j_marathi():
    config = SpeechConfig()
    expected = "sY45IbgHsqwL3lqU9fLk"
    assert config.tts_backend == "elevenlabs"
    assert config.voice_id == expected
    assert default_voice_for("elevenlabs") == expected


def test_morning_digest_uses_shivam_india_timezone_and_swapnil_defaults():
    from openjarvis.agents.morning_digest import MorningDigestAgent
    from openjarvis.core.config import DigestConfig

    expected = "sY45IbgHsqwL3lqU9fLk"
    digest = DigestConfig()
    assert digest.enabled is True
    assert digest.schedule == "0 9 * * *"
    assert digest.timezone == "Asia/Kolkata"
    assert digest.tts_backend == "elevenlabs"
    assert digest.voice_id == expected

    agent = MorningDigestAgent.__new__(MorningDigestAgent)
    agent.__init_subclass__ if False else None
