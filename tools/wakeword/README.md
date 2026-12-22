# SHIVAM Offline Wake Word — Dataset Audit

This folder contains a local-only dataset audit utility. It is a preparation
step, **not a wake-word trainer or Android implementation**.

## Privacy

- Keep all personal recordings on the user's device/private working storage.
- Do not commit raw WAV/M4A/MP3 recordings or derived audio to GitHub.
- The script reads audio locally and writes only JSON/CSV metadata.
- No network requests, model downloads, or external uploads are performed.

## Input contract

Place positive examples (spoken keyword "SHIVAM") in one local folder and
negative/background examples (ordinary speech, silence, household noise, etc.)
in another. WAV files must be uncompressed 16-bit PCM, mono, 16 kHz, and at
least 0.5 seconds long. Only the folder label assigns positive/negative status;
confirm the spoken content manually before labelling.

## Run

```bash
python tools/wakeword/audit_dataset.py \
  --positive-dir /private/wakeword/positive \
  --negative-dir /private/wakeword/negative \
  --output-dir /private/wakeword/audit
```

Exit code 0 means the collection target is met; exit code 2 means the dataset
is not yet ready. The current collection target is 20 unique positive clips
and 20 varied negative/background clips. Duplicate files are detected by
SHA-256 and excluded from unique counts. The report also flags near-full-scale
samples; it does not attempt to reconstruct clipped audio.

## Training gate

Do not train from the current two unique positive candidate clips alone.
Before training, verify every positive label, collect varied pronunciations,
distances and environments, add negative/background recordings, and split
by recording session to prevent leakage. A real trained model, false-accept /
false-reject evaluation, memory/latency profiling, and Android foreground
microphone integration are separate later steps.
