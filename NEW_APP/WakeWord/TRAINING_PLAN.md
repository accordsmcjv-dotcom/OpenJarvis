# SHIVAM Wake Word — Model Training Gate

## Current input samples
Two user-provided recordings are present in the private ElevenLabs workspace; neither audio file is checked into this repository.
- Sample 1: 5.44 s. Speech-to-text result: “शिवम शिवम” (Hindi language tag; confidence 93.4%).
- Sample 2: 3.84 s. Speech-to-text result: “शिवम” (Hindi language tag; confidence 83.46%).
- These are ASR results only. They do not establish acoustic quality, exact wake-word boundaries, or detector performance.
- Audio inspection / segmentation has not yet been completed.

## Privacy and handling
- Keep the source recordings and derived training clips in a private local workspace; never commit them to Git, issues, CI logs, or public model hosting.
- Use the recordings only for the user's explicit SHIVAM wake-word training consent.
- Do not retain unrelated speech or use the clips for voice cloning / TTS.
- Remove silence and unrelated speech from labeled wake-word clips before training.

## Dataset needed
The two short clips contain three recognized positive utterances in total. They are seed examples, not a robust production dataset. Before claiming a trained model:
1. Review each clip and identify exact SHIVAM utterance boundaries.
2. Obtain additional consented positive utterances across natural pronunciation, volume, distance, and quiet/noisy conditions.
3. Prepare representative negative/background audio (ordinary Marathi conversation and environmental sounds) to measure false activations.
4. Split by recording session/speaker condition into train, validation, and held-out test sets; do not place near-identical augmented copies across splits.
5. Apply augmentation only to training data (gain, modest noise/reverb, speed perturbation); preserve validation/test integrity.

## Model and Android integration
- Implement a new, independently trained keyword detector and Android inference adapter; do not reuse the previous Sherpa/KWS model, keyword file, or old detector code.
- Input contract remains 16 kHz, mono, PCM. Model output must be calibrated against held-out positive and negative clips.
- Add model/runtime assets only after license, size, CPU/RAM use, and offline operation are verified.
- Do not set a detection threshold based only on the two positive clips. Select it from false-accept / false-reject measurements.
- Wake service must remain permission-gated and foreground-compliant; do not claim lock-screen operation until tested on the target Android device.

## Acceptance checklist
- [ ] Source audio inspected and clipped privately
- [ ] Dataset labels and split manifest reviewed
- [ ] Dataset expanded with sufficient positive and negative examples
- [ ] New model trained and exported
- [ ] Model adapter implemented and unit-tested
- [ ] False-trigger / missed-wake metrics recorded
- [ ] CPU, memory, battery, and latency measured on device
- [ ] Screen-off / keyguard test passed
- [ ] Silent waiting confirmed (no beep/tap)
- [ ] Listening resumes after assistant response
- [ ] APK build only after explicit user permission

**Status:** Transcription is complete for both seed recordings. Training is blocked pending audio inspection and a sufficient consented dataset. No model artifact is currently produced by this document.
