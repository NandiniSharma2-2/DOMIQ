"""Deterministic character tokenization for normalized domain hostnames."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit

from backend.src.preprocessing.normalize import is_valid_hostname, normalize_domain


CHARACTERS = "abcdefghijklmnopqrstuvwxyz0123456789.-"
PAD_TOKEN = "[PAD]"
UNK_TOKEN = "[UNK]"
CLS_TOKEN = "[CLS]"
SEP_TOKEN = "[SEP]"
SPECIAL_TOKENS = (PAD_TOKEN, UNK_TOKEN, CLS_TOKEN, SEP_TOKEN)
NORMALIZATION_POLICY = (
    "Reuse normalize_domain: trim and lowercase; extract hostname from URLs; "
    "strip trailing dots; remove leading www.; remove whitespace. Reject "
    "internal whitespace at the tokenizer boundary. Convert the resulting "
    "hostname to lowercase ASCII with Python's built-in IDNA codec, then "
    "validate with is_valid_hostname."
)


class DomainTokenizerError(ValueError):
    """Raised when an input cannot be represented as a valid hostname."""


class CharacterDomainTokenizer:
    """Encode valid hostnames as CLS, one token per character, and SEP.

    Padding is added only by :meth:`encode_batch`. `attention_mask` includes
    the CLS/SEP tokens but excludes PAD; `character_mask` includes only
    hostname character positions.
    """

    def __init__(self, max_length: int = 256) -> None:
        if not 3 <= max_length <= 256:
            raise ValueError("max_length must be between 3 and 256")

        self.max_length = max_length
        self.id_to_token = list(SPECIAL_TOKENS) + list(CHARACTERS)
        self.token_to_id = {
            token: token_id for token_id, token in enumerate(self.id_to_token)
        }
        self.pad_id = self.token_to_id[PAD_TOKEN]
        self.unk_id = self.token_to_id[UNK_TOKEN]
        self.cls_id = self.token_to_id[CLS_TOKEN]
        self.sep_id = self.token_to_id[SEP_TOKEN]
        self.id_to_character = dict(enumerate(self.id_to_token))
        self.character_to_id = {
            character: self.token_to_id[character] for character in CHARACTERS
        }

    def normalize_hostname(self, raw_domain: str) -> str:
        if not isinstance(raw_domain, str):
            raise DomainTokenizerError("Domain input must be a string")

        candidate = raw_domain.strip()
        if not candidate:
            raise DomainTokenizerError("Domain input is empty")

        # Preserve the existing dataset normalization while refusing inputs
        # where removing internal whitespace would change the hostname.
        try:
            if "://" in candidate:
                authority = candidate.split("://", 1)[1]
                authority = authority.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
                if any(character.isspace() for character in authority):
                    raise DomainTokenizerError(
                        "URL authority must not contain whitespace"
                    )
                parsed_hostname = urlsplit(candidate).hostname
                if parsed_hostname and any(
                    character.isspace() for character in parsed_hostname
                ):
                    raise DomainTokenizerError(
                        "URL hostname must not contain whitespace"
                    )
            elif any(character.isspace() for character in candidate):
                raise DomainTokenizerError("Hostname must not contain whitespace")
        except ValueError as exc:
            raise DomainTokenizerError(f"Unable to parse URL: {exc}") from exc

        try:
            normalized = normalize_domain(candidate)
        except ValueError as exc:
            raise DomainTokenizerError(f"Unable to extract hostname: {exc}") from exc

        if not normalized:
            raise DomainTokenizerError("Unable to extract a hostname")

        try:
            ascii_hostname = normalized.encode("idna").decode("ascii").lower()
        except UnicodeError as exc:
            raise DomainTokenizerError("Hostname cannot be converted to IDNA ASCII") from exc

        if not is_valid_hostname(ascii_hostname):
            raise DomainTokenizerError("Input is not a valid hostname")

        unsupported = sorted(set(ascii_hostname) - set(CHARACTERS))
        if unsupported:
            raise DomainTokenizerError(
                f"Hostname contains unsupported characters: {unsupported!r}"
            )

        return ascii_hostname

    def encode_character(self, character: str) -> int:
        """Return the character ID, or the explicit UNK ID for unknown input."""
        if len(character) != 1:
            raise ValueError("encode_character expects exactly one character")
        return self.character_to_id.get(character, self.unk_id)

    def encode_domain(self, raw_domain: str) -> list[int]:
        hostname = self.normalize_hostname(raw_domain)
        token_ids = [self.cls_id]
        token_ids.extend(self.encode_character(character) for character in hostname)
        token_ids.append(self.sep_id)

        if len(token_ids) > self.max_length:
            raise DomainTokenizerError(
                f"Encoded hostname length {len(token_ids)} exceeds "
                f"maximum {self.max_length}"
            )
        if self.unk_id in token_ids:
            raise DomainTokenizerError(
                "Validated hostname unexpectedly contains an unknown character"
            )
        return token_ids

    def encode_batch(self, raw_domains: list[str]) -> dict[str, list[list[int]]]:
        if not raw_domains:
            raise ValueError("Cannot encode an empty batch")

        encoded: list[list[int]] = []
        character_lengths: list[int] = []
        for index, raw_domain in enumerate(raw_domains):
            try:
                token_ids = self.encode_domain(raw_domain)
            except DomainTokenizerError as exc:
                raise DomainTokenizerError(
                    f"Invalid domain at batch index {index}: {exc}"
                ) from exc
            encoded.append(token_ids)
            character_lengths.append(len(token_ids) - 2)

        padded_length = max(len(row) for row in encoded)
        input_ids: list[list[int]] = []
        attention_masks: list[list[int]] = []
        character_masks: list[list[int]] = []

        for token_ids, character_length in zip(encoded, character_lengths):
            padding_length = padded_length - len(token_ids)
            input_ids.append(token_ids + [self.pad_id] * padding_length)
            attention_masks.append([1] * len(token_ids) + [0] * padding_length)
            character_masks.append(
                [0] + [1] * character_length + [0] * (1 + padding_length)
            )

        return {
            "input_ids": input_ids,
            "attention_mask": attention_masks,
            "character_mask": character_masks,
        }

    def save(self, path: Path) -> None:
        payload = {
            "format_version": 1,
            "max_length": self.max_length,
            "normalization_policy": NORMALIZATION_POLICY,
            "id_to_token": self.id_to_token,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def from_file(cls, path: Path) -> "CharacterDomainTokenizer":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("format_version") != 1:
            raise ValueError("Unsupported tokenizer vocabulary format")

        tokenizer = cls(max_length=int(payload["max_length"]))
        if payload.get("id_to_token") != tokenizer.id_to_token:
            raise ValueError("Saved vocabulary does not match the canonical vocabulary")
        return tokenizer
