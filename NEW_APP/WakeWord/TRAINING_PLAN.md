# SHIVAM Wake Word — Model Training Gate

## Strict target distinction

The only positive trigger is the exact spoken **“शिवम” / “SHIVAM”**. The shorter word **“शिव” / “Shiva” is a hard negative** and must not activate the detector. Similar or ambiguous pronunciations must be held for acoustic review, not silently relabelled.

## Final transcript-based positive candidate set

The user explicitly requires the wake phrase to be **“शिवम”**, not “शिव” / “शिव” / “Shiva”. Four unique positive candidates remain after excluding a likely duplicate upload:

| Candidate | Asset ID | ASR transcript | Screening note |
|---|---|---|---|
| 1 | `sRcxbs3PQ08nKubg9i9F` | “शिवम शिवम” | Exact requested name, repeated |
| 2 | `32EPyWDQGysntG7vI8Ns` | “शिवम” | Exact requested name |
| 3 | `8hlc7z0jToqePeVZz8dG` | “शिवम्” | Orthographic variant of requested name |
| 4 | `kEo6HRnpl8lPAJXoFGgz` | “Shivam” | Exact requested name in Latin script |

Asset `2j3JcLzDiFAtykBeCFsH` has the same recording name and byte size as candidate 1 (175,865 bytes) and is excluded as a likely duplicate until a local hash or direct audio comparison confirms it. Candidate selection is based on transcript metadata only, not acoustic approval.

All other reviewed recordings are excluded from this positive candidate set, including clips transcribed as “शिव” / “Shiva”, empty output, unrelated speech, or an unrelated/misrecognized word.

## Negative/background samples received and screened

- Three additional audio recordings were supplied by the user on 7 Dec 2026 specifically as negative samples.
- All three were transcribed after the user asked to proceed. The ASR outputs were ordinary Marathi/Hindi speech and none contained the exact target phrase “शिवम”.
- They are **preliminary negative/background candidates** only. ASR may omit or misrecognize words; direct listening and acoustic review are still required before final label approval.
- The three recordings are present as private ElevenLabs assets; their original bytes have not yet been imported into the local training workspace.

## Privacy and handling

- Keep source recordings and derived training clips in a private local workspace; never commit audio, derived clips, or private asset links to Git, issues, CI logs, or public model hosting.
- Use recordings only for the user's explicit SHIVAM wake-word training consent.
- Do not retain unrelated speech or use the clips for voice cloning / TTS.
- Remove silence and unrelated speech from labeled wake-word clips before training.
- Do not start additional paid transcription or other paid processing without asking the user first.

## Dataset needed

The four unique transcript-screened positive candidates are only a starting point, not a robust production dataset. The three negative recordings are preliminary background candidates, pending acoustic review. Before claiming a trained model:
1. Retrieve the original recordings into a private local workspace and inspect each candidate.
2. Confirm exact positive phrase boundaries and verify negative labels by listening.
3. Reject clips with clipping, heavy noise, unclear pronunciation, or unintended target-word occurrences.
4. Obtain additional consented positive utterances across natural pronunciation, volume, distance, and quiet/noisy conditions.
5. Prepare representative negative/background audio (ordinary Marathi conversation and environmental sounds) to measure false activations.
6. Split by recording session/speaker condition into train, validation, and held-out test sets; do not place near-identical augmented copies across splits.
7. Apply augmentation only to training data (gain, modest noise/reverb, speed perturbation); preserve validation/test integrity.

## Model and Android integration

- Implement a new, independently trained keyword detector and Android inference adapter; do not reuse the previous Sherpa/KWS model, keyword file, or old detector code.
- Input contract remains 16 kHz, mono, PCM. Model output must be calibrated against held-out positive and negative clips.
- Add model/runtime assets only after license, size, CPU/RAM use, and offline operation are verified.
- Do not set a detection threshold based only on these candidates. Select it from false-accept / false-reject measurements.
- Wake service must remain permission-gated and foreground-compliant; do not claim lock-screen operation until tested on the target Android device.

## Acceptance checklist

- [ ] Original audio bytes retrieved privately
- [ ] Four unique positive candidates reviewed acoustically
- [ ] Three negative candidates reviewed acoustically
- [ ] Exact wake-word boundaries clipped and labels checked privately
- [ ] Dataset expanded with sufficient positive and negative examples
- [ ] Dataset labels and split manifest reviewed
- [ ] New model trained and exported
- [ ] Model adapter implemented and unit-tested
- [ ] False-trigger / missed-wake metrics recorded
- [ ] CPU, memory, battery, and latency measured on device
- [ ] Screen-off / keyguard test passed
- [ ] Silent waiting confirmed (no beep/tap)
- [ ] Listening resumes after assistant response
- [ ] APK build only after explicit user permission

**Status:** Four unique positive candidates are transcript-screened; one likely duplicate is excluded. Three negative/background candidates are transcript-screened only. Original audio retrieval, acoustic review, segmentation, dataset validation/expansion, model training, Android integration, and device testing remain incomplete. No model artifact is produced by this document.
