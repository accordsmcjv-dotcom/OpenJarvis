# SHIVAM Wake Word — fresh implementation specification

## Absolute separation from legacy
The new app must not copy, import, port, or depend on the old wake-word implementation. Prohibited: old Sherpa ONNX runtime/KWS package, KeywordSpotter classes, old model/vocabulary assets, old Android service, old intent actions, old preference keys, old notification/channel identifiers, and legacy lifecycle/retry logic. Legacy code is reference-only and remains untouched.

## New design
- New package namespace: `com.shivam.assistant.wake`.
- Android-native AudioRecord capture with Android 14+ permission and foreground-service lifecycle handled from scratch.
- Integrate a newly selected and independently prepared SHIVAM keyword model/runtime. Do not reuse the legacy model or its assets.
- Mono 16 kHz PCM, with fresh framing, feature extraction, inference, and threshold/calibration pipeline.
- Explicit state machine: OFF → PERMISSION_REQUIRED / STARTING → LISTENING → COMMAND_CAPTURE → RESPONSE → LISTENING. Report failures in the app rather than crashing/restarting endlessly.
- Absolutely silent during idle: no beep, chime, spoken prompt, or repeated sound. Use a quiet persistent notification only where Android requires it.
- After real wake detection, acknowledge in Marathi, capture the command, prevent TTS/audio capture overlap, then return to local listening.
- Listening must be local/offline; cloud chat and remote voice may be unavailable offline, but keyword detection stays available.
- In-app diagnostics: permission, service, audio initialization, model load, inference state, last error/time, and memory use. No third-party Logcat app requirement.

## Completion gate
Build on GitHub Actions and test on Android 14 / POCO C55: permission grant/deny, cold launch, locked screen, long silent idle (no sound), repeated wake phrase, command capture, TTS then listening, offline detection, service restart, and resource usage. Compilation alone is not proof.

## Status
Specification only. Fresh implementation/model integration and real-device validation remain outstanding.