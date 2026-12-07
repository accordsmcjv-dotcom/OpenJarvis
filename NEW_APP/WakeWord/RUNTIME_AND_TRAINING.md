# SHIVAM Wake Word — Runtime and training implementation decision

## Target
Build a fresh, speaker-independent offline detector for the exact spoken phrase **“शिवम”**. Do not reuse the previous Sherpa/KWS model, keyword grammar, threshold, or detector implementation. The user explicitly rejects “शिवा” as a positive label.

## Current private recording inventory
- Five positive candidates have passed transcript-only screening for “शिवम”: asset IDs `sRcxbs3PQ08nKubg9i9F` (“शिवम शिवम”), `32EPyWDQGysntG7vI8Ns` (“शिवम”), `8hlc7z0jToqePeVZz8dG` (“शिवम्”), `2j3JcLzDiFAtykBeCFsH` (“શિવમ. શિવમ”), and `kEo6HRnpl8lPAJXoFGgz` (“Shivam”). This is only ASR screening, not acoustic approval.
- The user also supplied three recordings specifically as negative/background samples on 7 Dec 2026. Their ASR screening completed after the user's approval; the three transcripts contained ordinary Marathi/Hindi speech and no exact “शिवम” phrase.
- Treat them as preliminary negative candidates only: ASR can miss words, so direct listening and acoustic review must confirm labels before training.
- The assets remain in the private ElevenLabs workspace and have not yet been imported into the local training workspace.
- Keep all recordings and full transcripts private. Do not commit audio, derived clips, private preview URLs, or private speech transcripts to GitHub.

## Candidate implementation
Use a small streaming keyword-spotting network (DS-CNN or a comparable compact classifier) with a documented feature pipeline and a portable on-device inference format such as TensorFlow Lite. This remains an engineering candidate, not a final model selection: verify dependency compatibility, feature parity, license, APK size, and device performance before integrating.

## Training recipe
- Use the user's consented real recordings as positives only after manually checking exact phrase boundaries and acoustic quality.
- Include the three user-supplied negative/background candidates only after confirming they do not contain the target phrase; also add near-miss words, ordinary Marathi/Hindi speech, household/device noise, and silence as negatives.
- Generate broader positive coverage only from sources with appropriate usage rights and inspect pronunciations carefully.
- Split validation/test by source/session before augmentation. Do not leak augmented versions of a sample across splits.
- Train, quantize, and export. Keep preprocessing, sample rate, normalization, frame/window size, quantization, output index, and model checksum in a versioned manifest.
- Evaluate false accepts per hour, wake recall, missed wakes, and latency using held-out audio. Five transcript-screened positives and three unverified negative candidates are not enough to certify robust always-on detection.

## Integration contract
- Audio source: 16 kHz mono PCM (current WakeAudioSource contract).
- Model adapter: load model + manifest from app-private assets/storage; expose isReady() and frame/window score.
- Streaming detector: temporal smoothing/consecutive-frame gate, calibrated threshold, and cooldown based on validation; do not guess values.
- Foreground service: microphone permission and Android foreground-service restrictions handled explicitly; preserve service rather than disabling it as a workaround.
- No recording is persisted during idle inference; no audio network traffic.
- Do not report screen-off/keyguard support until verified on the target phone.

## Completion gates
1. Inspect all available positive and negative recordings and confirm exact phrase boundaries.
2. Verify the three negative samples do not contain “शिवम”.
3. Check dataset sufficiency; request more consented samples if required.
4. Train/export a new model and manifest.
5. Implement the Android adapter plus unit tests and build CI.
6. Record held-out false-trigger / missed-wake metrics.
7. Measure target-device battery, RAM, thermal load, latency, lock-screen behavior, and silent idle.
8. Build an APK only after the user's explicit permission.

**Status:** the five positive candidates are transcript-screened and three negative recordings are recorded as received. Audio inspection, negative-label verification, segmentation, dataset validation/expansion, model training, Android model integration, and device testing remain incomplete. No model artifact has been produced.
