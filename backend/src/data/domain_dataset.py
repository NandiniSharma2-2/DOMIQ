"""Memory-conscious CSV dataset and collation for domain Transformer tasks."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import torch
from torch.utils.data import Dataset

from backend.src.embeddings.char_tokenizer import CharacterDomainTokenizer


LABEL_TO_ID = {"legit": 0, "dga": 1}
ID_TO_LABEL = ("legit", "dga")


class DomainCsvDataset(Dataset[tuple[str, int]]):
    """Index CSV byte offsets and read each domain on demand.

    The prepared DOMIQ split files contain one hostname record per physical
    line. Only row offsets are retained; domain text is not copied into memory.
    """

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._offsets: list[int] = []
        self._handle: Any = None

        with self.path.open("rb") as source:
            header_bytes = source.readline()
            if not header_bytes:
                raise ValueError(f"{self.path} is empty")
            header = next(
                csv.reader([header_bytes.decode("utf-8-sig").rstrip("\r\n")])
            )
            try:
                self._domain_column = header.index("normalized_domain")
                self._label_column = header.index("label")
            except ValueError as exc:
                raise ValueError(
                    f"{self.path} must contain normalized_domain and label columns"
                ) from exc
            self._column_count = len(header)

            line_number = 1
            while True:
                offset = source.tell()
                line = source.readline()
                if not line:
                    break
                line_number += 1
                fields = self._parse_line(line, line_number)
                if len(fields) != self._column_count:
                    raise ValueError(
                        f"{self.path}:{line_number} has {len(fields)} fields; "
                        f"expected {self._column_count}"
                    )
                if not fields[self._domain_column].strip():
                    raise ValueError(f"{self.path}:{line_number} has an empty domain")
                label = fields[self._label_column].strip().lower()
                if label not in LABEL_TO_ID:
                    raise ValueError(f"{self.path}:{line_number} has unknown label {label!r}")
                self._offsets.append(offset)

        if not self._offsets:
            raise ValueError(f"{self.path} contains no data rows")

    @staticmethod
    def _parse_line(line: bytes, line_number: int) -> list[str]:
        try:
            text = line.decode("utf-8").rstrip("\r\n")
            return next(csv.reader([text]))
        except (UnicodeDecodeError, csv.Error, StopIteration) as exc:
            raise ValueError(f"Malformed CSV row at line {line_number}") from exc

    def __len__(self) -> int:
        return len(self._offsets)

    def __getitem__(self, index: int) -> tuple[str, int]:
        if not 0 <= index < len(self._offsets):
            raise IndexError(index)
        if self._handle is None or self._handle.closed:
            self._handle = self.path.open("rb")

        self._handle.seek(self._offsets[index])
        fields = self._parse_line(self._handle.readline(), index + 2)
        domain = fields[self._domain_column].strip()
        label = fields[self._label_column].strip().lower()
        if label not in LABEL_TO_ID:
            raise ValueError(f"{self.path} row {index} has unknown label {label!r}")
        return domain, LABEL_TO_ID[label]

    def close(self) -> None:
        if self._handle is not None and not self._handle.closed:
            self._handle.close()


def make_domain_collate(tokenizer: CharacterDomainTokenizer):
    """Build a collator that dynamically pads and returns CPU tensors."""

    def collate(rows: list[tuple[str, int]]) -> dict[str, torch.Tensor]:
        domains, labels = zip(*rows)
        encoded = tokenizer.encode_batch(list(domains))
        return {
            "input_ids": torch.tensor(encoded["input_ids"], dtype=torch.long),
            "attention_mask": torch.tensor(
                encoded["attention_mask"],
                dtype=torch.long,
            ),
            "character_mask": torch.tensor(
                encoded["character_mask"],
                dtype=torch.long,
            ),
            "labels": torch.tensor(labels, dtype=torch.long),
        }

    return collate
