# SHIVAM Wake Word — Runtime and training implementation decision

## Target
Build a fresh, speaker-independent offline detector for the spoken phrase SHIVAM. Do not reuse the prior Sherpa/KWS model, its keyword grammar, its threshold, or its detector implementation.

## Current recording set
The user consented to use two uploaded samples for this wake-word task. Their audio duration metadata is 5.44 s and 3.84 s. The clips have not yet been listened to, segmented, or scored. Treat them as private local inputs; do not upload to public training sites or commit audio to Git.

## Candidate implementation
Use a small streaming keyword-spotting network (DS-CNN / comparable compact classifier) with a documented feature pipeline and a portable on-device inference format such as TensorFlow Lite. This is an engineering candidate, not a final model selection: verify dependency compatibility, feature parity, license, APK size, and device performance before integrating.

## Training recipe
- Generate broad positive coverage for the exact phrase using licensed Hindi/Marathi-capable synthetic speech; inspect pronunciations because SHIVAM is commonly spoken as a Hindi/Marathi name and transliteration alone can vary.
- Privately include the user's consented real recordings as real-speaker positives after manually checking exact phrase boundaries.
- Include near-miss words, ordinary Marathi/Hindi speech, household/device noise, and silence as negatives.
- Split validation/test by source/session before augmentation. Do not leak augmented versions of a sample across splits.
- Train, quantize, and export. Keep preprocessing, sample rate, normalization, frame/window size, quantization, output index, and model checksum in a versioned manifest.
- Evaluate false accepts per hour, wake recall, missed wakes, and latency using held-out audio. Two short positives alone are insufficient to certify robust always-on detection.

## Integration contract
- Audio source: 16 kHz mono PCM (current WakeAudioSource contract).
- Model adapter: load model + manifest from app-private asset/storage; expose isReady() and frame/window score.
- Streaming detector: temporal smoothing/consecutive-frame gate, calibrated threshold, and cooldown based on validation; no guessed values.
- Foreground service: microphone permission + Android foreground-service restrictions handled explicitly; preserve service rather than disabling as a workaround.
- No recording is persisted during idle inference; no audio network traffic.
- Do not report screen-off/keyguard support until verified on the target phone.

## Completion gates
1. Local audio inspection and phrase segmentation.
2. Dataset sufficiency check; request more samples if needed.
3. Training/export artifact and manifest.
4. Android adapter plus unit tests and build CI.
5. Held-out metrics and false-trigger review.
6. Target-device battery, RAM, thermal, latency, lock-screen, and silent-idle test.
7. APK only after explicit user permission.

Status: architecture decision recorded; model training and runtime implementation remain pending.