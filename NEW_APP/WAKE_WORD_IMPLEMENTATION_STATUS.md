# SHIVAM Wake Word — implementation checkpoint

This is a fresh Java package under `com.shivam.assistant.wake`; it does not import the legacy app's service, KWS engine, model files, intents, preferences, or notification IDs.

Added in this checkpoint:
- New independent state vocabulary.
- Private diagnostics that store only status/error metadata (no audio or spoken commands).
- A strict PCM model interface for a separately trained/calibrated keyword model.
- A silent 16 kHz mono PCM source with explicit microphone permission checks and cleanup.
- A model-agnostic streaming coordinator with a required calibrated threshold and detection cooldown; it refuses to start when the model is not ready.

Not yet complete, and therefore not advertised as working:
- Train/package a new SHIVAM keyword model and implement its runtime adapter.
- Implement the foreground microphone service against that adapter, with Android 14+ permission handling.
- Wire wake → command capture → speech response → silent resume.
- Exhaustively audit the legacy feature routes and reproduce each in the new app.
- Run GitHub Actions, install on POCO C55, and pass real-device tests.

A runnable APK from the current shell is only a prototype; it is not the finished assistant and must not be sent as the final app.
