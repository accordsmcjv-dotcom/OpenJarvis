# SHIVAM Wake Word — Recording Collection Guide

This guide is for collecting additional consented samples for the new detector. It does not train a model by itself.

## Capture positives
- Record in a quiet room first, then in normal household background noise.
- Say only “शिवम” once per clip, leave about 1–2 seconds of silence before and after.
- Make separate clips at normal, soft, and louder speaking volume; vary distance naturally (near and across the room).
- Use the same phone microphone where possible, without music or TV playing.
- Keep each clip short (about 2–4 seconds), WAV or M4A, and do not combine multiple takes into one long file.
- Do not deliberately shout or strain your voice.

## Capture negatives
- Record short clips of ordinary conversation that does not say “शिवम”.
- Include common Marathi/Hindi words that sound somewhat similar, plus quiet room tone and everyday environmental sounds.
- Avoid capturing private conversations or other people's voices without their consent.

## Privacy
- Keep recordings private. Do not commit audio to GitHub or upload it to public datasets.
- Label each clip locally with a neutral ID (for example, pos_001 or neg_001), not a person's name.
- Share only the samples explicitly intended for this project.

## Minimum review before training
- Listen to every clip and trim exact phrase boundaries.
- Confirm sample rate/channel format and check clipping/noise.
- Keep recording sessions separated across train/validation/test splits.
- Do not use augmented copies of a clip in more than one split.
- Record false-trigger and missed-wake results on held-out audio before choosing a threshold.

**Current status:** two seed recordings have ASR transcripts, but audio inspection and dataset sufficiency review remain pending. This guide does not imply training has started or completed.
