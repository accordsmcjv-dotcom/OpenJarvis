# SHIVAM Wake Word Dataset Status

Updated: 2026-12-07

## Target phrase and labels
- Positive class: exact spoken phrase **“शिवम”** only.
- Do not label **“शिव” / “शिव” / “Shiva”** as positive.
- Negative class: speech/noise that does not contain the exact target phrase.

## Strict target distinction

- Positive: exact spoken **“शिवम” / “SHIVAM”** only.
- Hard negative: **“शिव” / “Shiva”**; this must never activate the detector.
- Similar-sounding or uncertain samples remain unlabelled until direct acoustic review. Empty ASR output is not proof of a negative label.

## Current inventory
| Class | Count | Status |
|---|---:|---|
| Positive unique candidates | 4 | Transcript-screened only; acoustic quality and exact boundaries not approved |
| Duplicate positive upload | 1 | Same byte size and same recording name as candidate 1; excluded pending hash/audio confirmation |
| Negative candidates | 3 | Earlier private samples; ASR screening completed; no transcript contained the exact target phrase |
| Additional negative candidates | 4 | Newly supplied private M4A files; duration/level reviewed locally; exact speech labels not yet acoustically verified |
| Additional held-out negatives | 0 verified | Needed before model acceptance |

Five positive asset entries were transcript-screened, but two have the same filename and byte size (175,865 bytes), suggesting the second is a duplicate upload. It is excluded from the unique count until a local hash or direct audio comparison confirms otherwise. The remaining four are only transcript-screened candidates; ASR is not acoustic approval.

The three negative candidates were transcribed successfully. Their ASR outputs were ordinary Marathi/Hindi speech and did not include “शिवम”. This is only a preliminary transcript-based screen: ASR can miss words, so the recordings still require direct listening/acoustic inspection before their negative labels are approved. The private recordings and full transcripts are intentionally not copied into this public repository.

## Additional private audio review (7 Dec 2026)

Four more recordings supplied as negative/background candidates were inspected locally without uploading them to GitHub or a third-party service. Durations were approximately 1.32 s, 6.40 s, 8.49 s and 3.39 s. Three had usable overall levels for review; the 3.39 s clip was notably quiet (about 0.015 RMS) and should be re-recorded or excluded unless listening confirms it is still useful. These are signal-quality observations only: no transcript or target-word absence is claimed for these four clips yet.

The four files remain in private local working storage. Only aggregate metadata is recorded here; no audio, full transcript, or personal file path is committed. The current negative pool is therefore seven preliminary candidates (three transcript-screened earlier plus four newly supplied, not yet transcript/acoustically verified). This is still insufficient by itself to certify a low-false-trigger wake model.

## Private local preparation (7 Dec 2026)

- Converted three user-supplied positive candidates and two usable-level negative candidates to 16 kHz, mono, PCM WAV in a private local workspace.
- Staged one additional low-level negative candidate separately for review; it is not yet approved for training.
- Reclassified the short 1.32 s recording as a positive candidate after matching it to the previously transcript-screened “शिवम्” sample record; exact phrase boundaries still need listening review.
- Created a local manifest with neutral sample IDs, duration, format, SHA-256, and pending phrase-boundary/listening-review status.
- The six WAV files and manifest remain outside GitHub, CI, and public storage. No training or model export has been performed.

## Eleven-sample transcription screening batch (7 Dec 2026)

A separate batch of 11 existing workspace recordings was transcribed. Results are screening hints only and are not yet merged into the approved training manifest:

- 3 transcripts recognized **“Shiva”**: classify as hard-negative candidates for the exact “शिवम” trigger; confirm by listening.
- 1 transcript recognized Gujarati-script **“શિવમ”**: likely positive candidate for “शिवम”, pending direct acoustic confirmation and phrase-boundary review.
- 2 transcripts contained unrelated speech/words (Marathi “चांगले आहे” and Chinese “希望”): exclude from positive examples; review before using as background negatives.
- 5 transcripts were empty: unlabelled/held out until direct listening; an empty transcript is not a negative label.

These 11 results are a separate screening batch and must not be added to the earlier four-positive/three-negative inventory counts without matching the original asset IDs and checking for duplicates. No additional transcription should be started without the user's approval.

## Privacy
- Do not commit user audio, clips, full transcripts containing private speech, or expiring preview URLs to this repository.
- Keep raw recordings in private storage and reference them locally using a private manifest.
- Do not start additional paid transcription or generation without the user's explicit approval.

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

Each entry should contain a local file path, stable local sample ID, source/session ID, verified label, phrase start/end times where applicable, and reviewer status. Do not put absolute personal paths or audio data in this public repository.

## Next gates
1. Retrieve the private recordings as original files into a local training workspace without publishing them.
2. Listen/inspect all positive and negative recordings; reject clipped, noisy, or mislabeled samples.
3. Mark exact positive phrase boundaries and confirm negative samples contain no target phrase.
4. Collect more varied positive voices/conditions and realistic negatives; split by recording session before augmentation.
5. Train and evaluate a fresh model. Report false accepts per hour, recall, missed wakes, and latency on held-out audio.
6. Integrate only after feature-pipeline parity and device/resource checks.

**Current result:** target distinction is locked to exact “शिवम” only; “शिव” / “Shiva” is a hard negative. Four unique positive candidates and three preliminary negative candidates are identified by metadata/transcript screening only. Original audio bytes are not in the local training workspace. No training set has been assembled and no model has been trained.


## Remaining seven workspace recordings transcription screen (7 Dec 2026)

The seven remaining audio assets in the private workspace were transcribed in the existing private ElevenLabs flow. All seven transcription jobs completed. Results are recorded here only as aggregate screening metadata; no full speech transcript, audio bytes, preview URL, or asset identifier is copied into this repository.

- Four recordings returned a transcription matching the requested target spelling “शिवम/SHIVAM” (one clip repeats the word; two entries appear to be the same 8.38 am recording uploaded twice).
- Three recordings returned unrelated ordinary Marathi/Hindi speech and did not return the target phrase.
- The repeated 8.38 am upload is treated as a likely duplicate, not a separate positive sample.
- These are ASR-only screening outcomes. They are not direct listening, acoustic boundary verification, or approved training labels. The unrelated-speech recordings remain provisional negatives until the original audio is listened to and checked for missed target words.
- This batch does not increase the approved-positive count. The existing four unique positive candidates remain transcript-screened only; no training-ready dataset is certified.

## Current gate after all 18 asset entries were screened

- 18 asset entries are present in the private workspace; one is a likely duplicate upload.
- All 18 now have transcription screening results across the earlier 11-sample and latest 7-sample batches.
- Transcript screening found additional exact-target candidates and ordinary speech, but no acoustic approval has been performed.
- No new wake-word model has been trained or exported. No audio or transcript has been copied to GitHub.
- The next valid step is direct listening and phrase-boundary review of the private originals, followed by a training manifest prepared only from approved unique clips.
