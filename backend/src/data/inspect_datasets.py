"""Read-only dataset inspection for the DOMIQ Phase 1 workflow."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path
from urllib.parse import urlsplit


SCHEMA_BY_FILENAME = {
    "dga_legit_domains_10k.csv": ("Url", "Label"),
    "sampled_dga_legit_domains_50k.csv": ("text", "label"),
    "sampled_dga_legit_domains_100k.csv": ("text", "label"),
}


def normalize_domain(raw: str | None) -> str | None:
    if raw is None:
        return None

    value = raw.strip().lower()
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


def inspect_csv(path: Path) -> dict[str, object]:
    domain_column, label_column = SCHEMA_BY_FILENAME[path.name]
    rows: list[dict[str, str]] = []

    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: missing CSV header")
        if reader.fieldnames != [domain_column, label_column]:
            raise ValueError(
                f"{path}: expected {[domain_column, label_column]}, "
                f"found {reader.fieldnames}"
            )

        for row in reader:
            rows.append(row)

    raw_domains = [row[domain_column] for row in rows]
    labels = [row[label_column].strip().lower() for row in rows]
    normalized = [normalize_domain(raw) for raw in raw_domains]

    label_counts: dict[str, int] = {}
    for label in labels:
        label_counts[label] = label_counts.get(label, 0) + 1

    exact_pairs = {
        (raw_domain.strip(), label)
        for raw_domain, label in zip(raw_domains, labels)
    }

    normalized_conflicts: dict[str, set[str]] = {}
    for domain, label in zip(normalized, labels):
        if domain is not None:
            normalized_conflicts.setdefault(domain, set()).add(label)

    return {
        "path": path,
        "rows": rows,
        "domain_column": domain_column,
        "label_column": label_column,
        "raw_domains": raw_domains,
        "normalized": normalized,
        "labels": labels,
        "label_counts": label_counts,
        "unique_normalized": {domain for domain in normalized if domain is not None},
        "exact_pairs": exact_pairs,
        "invalid_hosts": [
            (raw_domain, label)
            for raw_domain, domain, label in zip(raw_domains, normalized, labels)
            if not is_valid_hostname(domain)
        ],
        "missing_domains": sum(raw is None or not raw.strip() for raw in raw_domains),
        "normalized_conflicts": {
            domain: sorted(values)
            for domain, values in normalized_conflicts.items()
            if len(values) > 1
        },
    }


def print_profile(dataset: dict[str, object]) -> None:
    path = dataset["path"]
    invalid_hosts = dataset["invalid_hosts"]

    print(f"\nFILE: {path.name}")
    print(f"  rows: {len(dataset['rows'])}")
    print(
        "  columns: "
        f"{dataset['domain_column']} (domain), "
        f"{dataset['label_column']} (label)"
    )
    print(f"  label distribution: {dataset['label_counts']}")
    print(f"  missing/blank domains: {dataset['missing_domains']}")
    print(f"  malformed/invalid hostnames: {len(invalid_hosts)}")
    print(f"  unique normalized domains: {len(dataset['unique_normalized'])}")
    print(
        "  normalized-label conflicts: "
        f"{len(dataset['normalized_conflicts'])}"
    )
    for raw_domain, label in invalid_hosts[:10]:
        print(f"    {raw_domain!r} [{label}]")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--datasets",
        type=Path,
        default=Path(__file__).resolve().parents[3] / "datasets",
    )
    args = parser.parse_args()

    datasets: dict[str, dict[str, object]] = {}
    for filename in SCHEMA_BY_FILENAME:
        path = args.datasets / filename
        if not path.is_file():
            raise FileNotFoundError(path)
        datasets[filename] = inspect_csv(path)

    print("DATASET PROFILE")
    for dataset in datasets.values():
        print_profile(dataset)

    names = list(datasets)
    print("\nCROSS DATASET OVERLAP")
    for index, left_name in enumerate(names):
        left = datasets[left_name]
        for right_name in names[index + 1 :]:
            right = datasets[right_name]
            print(
                f"{left_name} vs {right_name}: "
                f"exact_raw={len(left['exact_pairs'] & right['exact_pairs'])}, "
                f"normalized="
                f"{len(left['unique_normalized'] & right['unique_normalized'])}"
            )

    all_conflicts: dict[str, set[str]] = {}
    for dataset in datasets.values():
        for domain, label in zip(dataset["normalized"], dataset["labels"]):
            if domain is not None:
                all_conflicts.setdefault(domain, set()).add(label)

    conflicts = {
        domain: sorted(labels)
        for domain, labels in all_conflicts.items()
        if len(labels) > 1
    }
    print(f"\nCROSS DATASET LABEL CONFLICTS: {len(conflicts)}")


if __name__ == "__main__":
    main()
