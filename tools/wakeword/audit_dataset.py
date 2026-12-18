#!/usr/bin/env python3
"""Audit local SHIVAM wake-word WAV samples without uploading audio anywhere.

This tool only reads local WAV files and writes a CSV/JSON manifest. It does
not train a model, download models, or transmit audio.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import wave
from pathlib import Path

TARGET_RATE = 16_000
MIN_DURATION_SECONDS = 0.5
RECOMMENDED_POSITIVE_SAMPLES = 20


def inspect_wav(path: Path) -> dict:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)

    with wave.open(str(path), "rb") as wav:
        channels = wav.getnchannels()
        sample_rate = wav.getframerate()
        sample_width = wav.getsampwidth()
        frames = wav.getnframes()
        compression = wav.getcomptype()
        duration = frames / sample_rate if sample_rate else 0.0
        raw = wav.readframes(frames)

    if compression != "NONE":
        raise ValueError(f"{path}: compressed WAV is not supported")
    if sample_width != 2:
        raise ValueError(f"{path}: expected 16-bit PCM WAV (2 bytes/sample)")
    if channels != 1:
        raise ValueError(f"{path}: expected mono audio, found {channels} channels")
    if sample_rate != TARGET_RATE:
        raise ValueError(f"{path}: expected {TARGET_RATE} Hz, found {sample_rate} Hz")
    if duration < MIN_DURATION_SECONDS:
        raise ValueError(f"{path}: audio is too short ({duration:.3f}s)")

    peak = 0
    clipped = 0
    sample_count = len(raw) // 2
    for offset in range(0, len(raw) - 1, 2):
        sample = int.from_bytes(raw[offset:offset + 2], "little", signed=True)
        magnitude = abs(sample)
        peak = max(peak, magnitude)
        if magnitude >= 32760:
            clipped += 1

    rms = math.sqrt(sum(
        (int.from_bytes(raw[i:i + 2], "little", signed=True) / 32768.0) ** 2
        for i in range(0, len(raw) - 1, 2)
    ) / sample_count) if sample_count else 0.0

    return {
        "file": path.name,
        "sha256": digest.hexdigest(),
        "sample_rate_hz": sample_rate,
        "channels": channels,
        "sample_width_bits": sample_width * 8,
        "duration_seconds": round(duration, 3),
        "peak_normalized": round(peak / 32768.0, 6),
        "rms_normalized": round(rms, 6),
        "near_full_scale_samples": clipped,
        "clipping_warning": clipped > 0,
    }


def audit_dataset(positive_dir: Path, negative_dir: Path) -> dict:
    entries = []
    seen: dict[str, str] = {}
    duplicate_files = []
    for label, folder in (("positive", positive_dir), ("negative", negative_dir)):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.wav")):
            record = inspect_wav(path)
            record["label"] = label
            previous = seen.get(record["sha256"])
            if previous:
                duplicate_files.append({"file": path.name, "duplicate_of": previous})
                record["duplicate_of"] = previous
            else:
                seen[record["sha256"]] = path.name
                record["duplicate_of"] = ""
            entries.append(record)

    positives = [item for item in entries if item["label"] == "positive" and not item["duplicate_of"]]
    negatives = [item for item in entries if item["label"] == "negative" and not item["duplicate_of"]]
    return {
        "samples": entries,
        "unique_positive_count": len(positives),
        "unique_negative_count": len(negatives),
        "duplicates": duplicate_files,
        "training_ready": (
            len(positives) >= RECOMMENDED_POSITIVE_SAMPLES and len(negatives) >= 20
        ),
        "recommendation": (
            "Dataset meets the minimum collection target; review labels and split by recording session before training."
            if len(positives) >= RECOMMENDED_POSITIVE_SAMPLES and len(negatives) >= 20
            else f"Not training-ready: collect at least {RECOMMENDED_POSITIVE_SAMPLES} unique positive recordings and 20 varied negative/background recordings."
        ),
        "model_trained": False,
    }


def write_report(report: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "dataset_audit.json"
    csv_path = output_dir / "dataset_manifest.csv"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    fields = [
        "file", "label", "sha256", "sample_rate_hz", "channels",
        "sample_width_bits", "duration_seconds", "peak_normalized",
        "rms_normalized", "near_full_scale_samples", "clipping_warning",
        "duplicate_of",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(report["samples"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--positive-dir", type=Path, required=True)
    parser.add_argument("--negative-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = audit_dataset(args.positive_dir, args.negative_dir)
    write_report(report, args.output_dir)
    print(json.dumps({k: v for k, v in report.items() if k != "samples"}, indent=2))
    return 0 if report["training_ready"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
