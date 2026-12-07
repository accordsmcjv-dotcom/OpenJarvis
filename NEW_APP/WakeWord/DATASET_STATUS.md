# SHIVAM Wake Word Dataset Status

Updated: 2026-12-07

## Target phrase and labels
- Positive class: exact spoken phrase **“शिवम”** only.
- Do not label **“शिवा”** as positive.
- Negative class: speech/noise that does not contain the exact target phrase.

## Current inventory (metadata only)
| Class | Count | Status |
|---|---:|---|
| Positive candidates | 5 | ASR-screened only; acoustic quality and exact boundaries not yet approved |
| Negative/background candidates | 3 | User supplied these in chat; audio bytes are not available in the project workspace for inspection |
| Additional held-out negatives | 0 verified | Needed before model acceptance |

The five positive candidates were selected from existing transcript metadata. Transcription is not proof that the audio is clean or that a wake-word model can detect it. The three negative samples are acknowledged as user-provided, but must not be treated as verified negatives until the recordings can be inspected and confirmed not to contain “शिवम”.

## Privacy
- Do not commit user audio, clips, transcriptions containing private speech, or expiring preview URLs to this repository.
- Keep raw recordings in private storage and reference them locally using a private manifest.
- Do not start paid transcription or generation without the user's explicit approval.

## Local manifest template
Create a private local manifest when the original recordings are available. Keep it outside Git:
```json
{
  "schema_version": 1,
  "sample_rate_hz": 16000,
  "channels": 1,
  "positive": [],
  "negative": [],
  "excluded": []
}
```

Each entry should contain a local file path, a stable local sample ID, source/session ID, verified label, phrase start/end times where applicable, and reviewer status. Do not put absolute personal paths or audio data in this public repository.

## Next gates
1. Obtain the original three negative audio files in a workspace where they can be read.
2. Listen/inspect all positive and negative recordings; reject clipped, noisy, or mislabeled samples.
3. Mark exact positive phrase boundaries and confirm negative samples contain no target phrase.
4. Collect more varied positive voices/conditions and realistic negatives; split by recording session before augmentation.
5. Train and evaluate a fresh model. Report false accepts per hour, recall, missed wakes, and latency on held-out audio.
6. Integrate only after feature-pipeline parity and device/resource checks.

**Current result:** no training set has been assembled and no model has been trained.
