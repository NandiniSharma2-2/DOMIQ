"""Clean datasets and create reproducible, leakage-safe split indices."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
from sklearn.model_selection import train_test_split


RANDOM_SEED = 42
TRAIN_FRACTION = 0.70
VALIDATION_FRACTION = 0.15
TEST_FRACTION = 0.15


def normalize_domain(raw: object) -> str | None:
    if pd.isna(raw):
        return None

    value = str(raw).strip().lower()
    if not value:
        return None
    if "://" in value:
        value = urlsplit(value).hostname or ""

    value = value.rstrip(".")
    value = re.sub(r"^www\.", "", value)
    value = re.sub(r"\s+", "", value)
    return value or None


def is_valid_hostname(value: str | None) -> bool:
    if not value:
        return False

    try:
        ascii_value = value.encode("idna").decode("ascii")
    except UnicodeError:
        return False

    if len(ascii_value) > 253:
        return False
    if any(separator in ascii_value for separator in ("://", "/", "?", "#", "@", " ")):
        return False

    labels = ascii_value.split(".")
    if len(labels) < 2:
        return False
    return all(
        label
        and len(label) <= 63
        and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label) is not None
        for label in labels
    )


def distribution(labels: pd.Series) -> dict[str, object]:
    counts = labels.value_counts().to_dict()
    total = int(labels.size)
    return {
        "total": total,
        "legit": int(counts.get("legit", 0)),
        "dga": int(counts.get("dga", 0)),
        "legit_percent": round(counts.get("legit", 0) / total * 100, 3) if total else 0,
        "dga_percent": round(counts.get("dga", 0) / total * 100, 3) if total else 0,
    }


def write_exclusions(path: Path, rows: list[dict[str, object]]) -> None:
    fieldnames = ["source_index", "raw_domain", "normalized_domain", "label", "reason"]
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def clean_primary(path: Path) -> tuple[pd.DataFrame, list[dict[str, object]], dict[str, int]]:
    frame = pd.read_csv(path)
    frame = frame.rename(columns={"text": "raw_domain", "label": "label"})
    frame["source_index"] = frame.index
    frame["normalized_domain"] = frame["raw_domain"].map(normalize_domain)
    frame["label"] = frame["label"].astype("string").str.strip().str.lower()

    exclusions: list[dict[str, object]] = []
    reasons = {
        "missing_domain": 0,
        "invalid_hostname": 0,
        "normalized_duplicate": 0,
        "label_conflict": 0,
        "unexpected_label": 0,
    }
    keep_rows: list[bool] = []

    conflicting_domains = {
        domain
        for domain, labels in frame.dropna(subset=["normalized_domain"])
        .groupby("normalized_domain")["label"]
        .agg(lambda values: set(values.dropna()))
        .items()
        if len(labels) > 1
    }

    seen_domains: set[str] = set()
    for row in frame.itertuples(index=False):
        domain = row.normalized_domain
        reason: str | None = None

        if pd.isna(row.raw_domain) or not str(row.raw_domain).strip():
            reason = "missing_domain"
            reasons[reason] += 1
        elif domain is None:
            reason = "missing_domain"
            reasons[reason] += 1
        elif not is_valid_hostname(domain):
            reason = "invalid_hostname"
            reasons[reason] += 1
        elif row.label not in {"dga", "legit"}:
            reason = "unexpected_label"
            reasons[reason] += 1
        elif domain in conflicting_domains:
            reason = "label_conflict"
            reasons[reason] += 1
        elif domain in seen_domains:
            reason = "normalized_duplicate"
            reasons[reason] += 1
        else:
            seen_domains.add(domain)

        if reason:
            exclusions.append(
                {
                    "source_index": int(row.source_index),
                    "raw_domain": row.raw_domain,
                    "normalized_domain": domain,
                    "label": row.label,
                    "reason": reason,
                }
            )
            keep_rows.append(False)
        else:
            keep_rows.append(True)

    cleaned = frame.loc[keep_rows, ["source_index", "raw_domain", "normalized_domain", "label"]].copy()
    cleaned.reset_index(drop=True, inplace=True)
    return cleaned, exclusions, reasons


def clean_holdout(
    path: Path,
    primary_domains: set[str],
) -> tuple[pd.DataFrame, list[dict[str, object]], dict[str, int]]:
    frame = pd.read_csv(path)
    frame = frame.rename(columns={"Url": "raw_domain", "Label": "label"})
    frame["source_index"] = frame.index
    frame["normalized_domain"] = frame["raw_domain"].map(normalize_domain)
    frame["label"] = frame["label"].astype("string").str.strip().str.lower()

    exclusions: list[dict[str, object]] = []
    reasons = {
        "missing_domain": 0,
        "invalid_hostname": 0,
        "overlap_with_primary": 0,
        "normalized_duplicate": 0,
        "label_conflict": 0,
        "unexpected_label": 0,
    }

    conflicting_domains = {
        domain
        for domain, labels in frame.dropna(subset=["normalized_domain"])
        .groupby("normalized_domain")["label"]
        .agg(lambda values: set(values.dropna()))
        .items()
        if len(labels) > 1
    }

    seen_domains: set[str] = set()
    keep_rows: list[bool] = []
    for row in frame.itertuples(index=False):
        domain = row.normalized_domain
        reason: str | None = None

        if pd.isna(row.raw_domain) or not str(row.raw_domain).strip():
            reason = "missing_domain"
            reasons[reason] += 1
        elif domain is None:
            reason = "missing_domain"
            reasons[reason] += 1
        elif not is_valid_hostname(domain):
            reason = "invalid_hostname"
            reasons[reason] += 1
        elif row.label not in {"dga", "legit"}:
            reason = "unexpected_label"
            reasons[reason] += 1
        elif domain in conflicting_domains:
            reason = "label_conflict"
            reasons[reason] += 1
        elif domain in primary_domains:
            reason = "overlap_with_primary"
            reasons[reason] += 1
        elif domain in seen_domains:
            reason = "normalized_duplicate"
            reasons[reason] += 1
        else:
            seen_domains.add(domain)

        if reason:
            exclusions.append(
                {
                    "source_index": int(row.source_index),
                    "raw_domain": row.raw_domain,
                    "normalized_domain": domain,
                    "label": row.label,
                    "reason": reason,
                }
            )
            keep_rows.append(False)
        else:
            keep_rows.append(True)

    cleaned = frame.loc[keep_rows, ["source_index", "raw_domain", "normalized_domain", "label"]].copy()
    cleaned.reset_index(drop=True, inplace=True)
    return cleaned, exclusions, reasons


def main() -> None:
    workspace = Path(__file__).resolve().parents[3]
    datasets_dir = workspace / "datasets"
    processed_dir = workspace / "backend" / "data" / "processed"
    models_dir = workspace / "backend" / "models"
    processed_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    primary_path = datasets_dir / "sampled_dga_legit_domains_100k.csv"
    holdout_path = datasets_dir / "dga_legit_domains_10k.csv"

    primary, primary_exclusions, primary_exclusion_counts = clean_primary(primary_path)
    holdout, holdout_exclusions, holdout_exclusion_counts = clean_holdout(
        holdout_path,
        set(primary["normalized_domain"]),
    )

    train_frame, remaining_frame = train_test_split(
        primary,
        train_size=TRAIN_FRACTION,
        random_state=RANDOM_SEED,
        stratify=primary["label"],
    )
    validation_fraction_of_remaining = VALIDATION_FRACTION / (
        VALIDATION_FRACTION + TEST_FRACTION
    )
    validation_frame, test_frame = train_test_split(
        remaining_frame,
        train_size=validation_fraction_of_remaining,
        random_state=RANDOM_SEED,
        stratify=remaining_frame["label"],
    )

    train_frame = train_frame.sort_index()
    validation_frame = validation_frame.sort_index()
    test_frame = test_frame.sort_index()

    train_frame.to_csv(processed_dir / "train.csv", index=False)
    validation_frame.to_csv(processed_dir / "validation.csv", index=False)
    test_frame.to_csv(processed_dir / "test.csv", index=False)
    holdout.to_csv(processed_dir / "holdout.csv", index=False)

    write_exclusions(processed_dir / "primary_excluded.csv", primary_exclusions)
    write_exclusions(processed_dir / "holdout_excluded.csv", holdout_exclusions)

    split_indices = {
        "train": sorted(int(index) for index in train_frame.index),
        "validation": sorted(int(index) for index in validation_frame.index),
        "test": sorted(int(index) for index in test_frame.index),
    }
    split_indices_path = models_dir / "split_indices.json"
    with split_indices_path.open("w", encoding="utf-8") as target:
        json.dump(split_indices, target, indent=2)

    preprocessing_config = {
        "primary_dataset": primary_path.name,
        "holdout_dataset": holdout_path.name,
        "excluded_dataset": "sampled_dga_legit_domains_50k.csv",
        "normalized_domain_method": "strip lowercase; hostname extraction for URLs; strip trailing dot; remove www prefix; remove whitespace",
        "hostname_validation": "ASCII IDNA; 253-char maximum; labels 1-63 chars; DNS label regex; at least one dot",
        "duplicate_policy": "drop repeated normalized domains; keep first cleaned row",
        "conflict_policy": "exclude all normalized domains with multiple labels",
        "label_values": ["dga", "legit"],
        "split": {
            "train_fraction": TRAIN_FRACTION,
            "validation_fraction": VALIDATION_FRACTION,
            "test_fraction": TEST_FRACTION,
            "random_seed": RANDOM_SEED,
            "method": "stratified two-stage split",
        },
        "holdout": "remove normalized overlaps with cleaned primary",
        "indices_scope": "indices in cleaned primary dataframe",
    }
    config_path = models_dir / "preprocessing_config.json"
    with config_path.open("w", encoding="utf-8") as target:
        json.dump(preprocessing_config, target, indent=2)

    print("PRIMARY CLEANED DISTRIBUTION")
    print(json.dumps(distribution(primary["label"]), indent=2))
    print("\nPRIMARY EXCLUSIONS")
    print(json.dumps(primary_exclusion_counts, indent=2))
    print(f"excluded total: {len(primary_exclusions)}")

    print("\nPRIMARY SPLITS")
    for name, frame in (
        ("train", train_frame),
        ("validation", validation_frame),
        ("test", test_frame),
    ):
        print(name)
        print(json.dumps(distribution(frame["label"]), indent=2))

    print("\nHOLDOUT CLEANED DISTRIBUTION")
    print(json.dumps(distribution(holdout["label"]), indent=2))
    print("\nHOLDOUT EXCLUSIONS")
    print(json.dumps(holdout_exclusion_counts, indent=2))
    print(f"excluded total: {len(holdout_exclusions)}")

    print("\nLEAKAGE CHECK")
    overlap = set(primary["normalized_domain"]) & set(holdout["normalized_domain"])
    print(f"normalized overlap after cleaning: {len(overlap)}")

    print("\nSAVED ARTIFACTS")
    print(processed_dir)
    print(split_indices_path)
    print(config_path)


if __name__ == "__main__":
    main()
