# SHIVAM Wake Word — Model Training Gate

## Final transcript-based positive candidate set

The user explicitly requires the wake phrase to be **“शिवम”**, not “शिवा”. The following five private ElevenLabs recordings are the final *transcript-screened candidate set* for the SHIVAM keyword dataset:

| Candidate | Asset ID | ASR transcript | Screening note |
|---|---|---|---|
| 1 | `sRcxbs3PQ08nKubg9i9F` | “शिवम शिवम” | Exact requested name, repeated |
| 2 | `32EPyWDQGysntG7vI8Ns` | “शिवम” | Exact requested name |
| 3 | `8hlc7z0jToqePeVZz8dG` | “शिवम्” | Orthographic variant of requested name |
| 4 | `2j3JcLzDiFAtykBeCFsH` | “શિવમ. શિવમ” | Gujarati-script rendering of requested name, repeated |
| 5 | `kEo6HRnpl8lPAJXoFGgz` | “Shivam” | Exact requested name in Latin script |

All other reviewed recordings are excluded from this positive candidate set, including every clip transcribed as “Shiva”, empty output, unrelated speech, or an unrelated/misrecognized word. This is a transcript-only screening decision; it is not proof that each recording is acoustically clean or suitable for training.

## Negative/background samples received and screened

- Three additional audio recordings were supplied by the user on 7 Dec 2026 specifically as negative samples.
- All three were transcribed after the user asked to proceed. The ASR outputs were ordinary Marathi/Hindi speech and none contained the exact target phrase “शिवम”.
- They are designated as **preliminary negative/background candidates** only. ASR may omit or misrecognize words; direct listening and acoustic review are still required before final label approval.
- Keep these files and their full transcripts private and out of Git, issues, CI logs, and public model hosting.
- The three recordings are present as private ElevenLabs assets; their original bytes have not yet been imported into the local training workspace.

## Audio and transcription inventory

- The first two positive recordings are 5.44 s and 3.84 s. Their ASR outputs were “शिवम शिवम” (Hindi tag; 93.4%) and “शिवम” (Hindi tag; 83.46%).
- Fourteen additional recordings were transcribed. Of those, only candidates 3–5 above passed the user's exact-name transcript rule.
- Some ASR results were empty or unrelated/misrecognized. Clips transcribed as “Shiva” were explicitly rejected.
- ASR confidence and text do not establish acoustic quality, exact wake-word boundaries, or detector performance.
- Audio inspection, clipping, segmentation, and acoustic quality review have not yet been completed.

## Privacy and handling

- Keep source recordings and derived training clips in a private local workspace; never commit audio, derived clips, or private asset links to Git, issues, CI logs, or public model hosting.
- Use recordings only for the user's explicit SHIVAM wake-word training consent.
- Do not retain unrelated speech or use the clips for voice cloning / TTS.
- Remove silence and unrelated speech from labeled wake-word clips before training.
- Do not start additional paid transcription or other paid processing without asking the user first.

## Dataset needed

The five transcript-screened recordings are a starting candidate set, not a robust production dataset. The three newly supplied negative recordings are initial background candidates, pending review. Before claiming a trained model:
1. Review each positive candidate and negative recording; identify exact boundaries and confirm labels.
2. Reject clips with clipping, heavy noise, unclear pronunciation, or unintended target-word occurrences.
3. Obtain additional consented positive utterances across natural pronunciation, volume, distance, and quiet/noisy conditions.
4. Prepare representative negative/background audio (ordinary Marathi conversation and environmental sounds) to measure false activations.
5. Split by recording session/speaker condition into train, validation, and held-out test sets; do not place near-identical augmented copies across splits.
6. Apply augmentation only to training data (gain, modest noise/reverb, speed perturbation); preserve validation/test integrity.

## Model and Android integration

- Implement a new, independently trained keyword detector and Android inference adapter; do not reuse the previous Sherpa/KWS model, keyword file, or old detector code.
- Input contract remains 16 kHz, mono, PCM. Model output must be calibrated against held-out positive and negative clips.
- Add model/runtime assets only after license, size, CPU/RAM use, and offline operation are verified.
- Do not set a detection threshold based only on these five candidates. Select it from false-accept / false-reject measurements.
- Wake service must remain permission-gated and foreground-compliant; do not claim lock-screen operation until tested on the target Android device.

## Acceptance checklist

- [ ] Five transcript-screened positive candidates reviewed acoustically
- [ ] Three newly supplied negative candidates reviewed acoustically
- [ ] Exact wake-word boundaries clipped and labels checked privately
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

**Status:** Five positive candidates are finalized by transcript screening for “शिवम”. Three negative/background audio recordings have been received and designated for review. Audio quality review, segmentation, dataset validation/expansion, model training, Android integration, and device testing remain incomplete. No model artifact is produced by this document.
