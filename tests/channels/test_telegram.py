"""Tests for the TelegramChannel adapter."""


def test_sender_allowlist_is_forwarded_from_toml_to_channel(tmp_path):
    """Main's config/builder path must preserve the exact Telegram sender allowlist."""
    from openjarvis.core.config import load_config
    from openjarvis.system._channel_kwargs import build_channel_kwargs

    config_path = tmp_path / "telegram-allowlist.toml"
    config_path.write_text(
        "[channel.telegram]\n"
        'bot_token = "test-token"\n'
        'allowed_chat_ids = "42"\n'
        'allowed_user_ids = "9001, 9002"\n'
    )
    config = load_config(config_path)
    kwargs = build_channel_kwargs(config.channel, "telegram")

    assert kwargs["allowed_chat_ids"] == "42"
    assert kwargs["allowed_user_ids"] == "9001, 9002"
    channel = TelegramChannel(**kwargs)
    assert channel._is_allowed_sender("9001")
    assert channel._is_allowed_sender("9002")
    assert not channel._is_allowed_sender("9003")
