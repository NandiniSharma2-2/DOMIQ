from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import torch

from backend.src.embeddings.char_tokenizer import (
    CharacterDomainTokenizer,
    DomainTokenizerError,
)
from backend.src.embeddings.char_transformer import CharacterDomainTransformer
from backend.src.evaluation.evaluate_transformer import load_model
from backend.src.preprocessing.normalize import normalize_domain


OPERATING_THRESHOLD = 0.626
MODEL_NAME = "DOMIQ Character Transformer"


class ModelLoadError(RuntimeError):
    pass


class TransformerPredictor:
    def __init__(
        self,
        model_dir: Path | None = None,
        threshold: float = OPERATING_THRESHOLD,
    ) -> None:
        workspace = Path(__file__).resolve().parents[3]
        self.model_dir = model_dir or workspace / "backend" / "models" / "transformer"
        self.threshold = threshold
        self.tokenizer: CharacterDomainTokenizer
        self.model: CharacterDomainTransformer
        self.model_identifier: str
        self.loaded = False
        self.load_error: str | None = None

    def load(self) -> None:
        if self.loaded:
            return
        try:
            torch.set_num_threads(4)
            self.model, self.tokenizer = load_model(self.model_dir)
            self.model.eval()
            payload = json.loads(
                (self.model_dir / "model_config.json").read_text(encoding="utf-8")
            )
            checkpoint = torch.load(
                self.model_dir / "best_model.pt",
                map_location="cpu",
                weights_only=True,
            )
            epoch = checkpoint.get("best_epoch")
            model_id = f"{MODEL_NAME} epoch={epoch}; checkpoint=best_model.pt"
            if payload.get("seed") != 42:
                model_id += "; seed=42"
            self.model_identifier = model_id
            self.loaded = True
            self.load_error = None
        except Exception as exc:
            self.loaded = False
            self.load_error = f"{type(exc).__name__}: {exc}"
            raise ModelLoadError(self.load_error) from exc

    def analyze(self, submitted_domain: str) -> dict[str, Any]:
        if not self.loaded:
            raise ModelLoadError(
                self.load_error or "Transformer model is not loaded"
            )

        if not isinstance(submitted_domain, str):
            raise DomainTokenizerError("Domain input must be a string")
        if not submitted_domain.strip():
            raise DomainTokenizerError("Domain input is empty")
        if len(submitted_domain) > 2048:
            raise DomainTokenizerError(
                "Submitted input exceeds the 2048-character request limit"
            )

        normalized = self.tokenizer.normalize_hostname(submitted_domain)
        encoded = self.tokenizer.encode_batch([normalized])
        input_ids = torch.tensor(encoded["input_ids"], dtype=torch.long)
        attention_mask = torch.tensor(
            encoded["attention_mask"], dtype=torch.long
        )
        character_mask = torch.tensor(
            encoded["character_mask"], dtype=torch.long
        )

        with torch.inference_mode():
            logits = self.model(input_ids, attention_mask, character_mask)
            score = float(torch.softmax(logits, dim=1)[0, 1].item())

        classification = (
            "DGA_LIKE" if score >= self.threshold else "LEGITIMATE_LIKE"
        )
        characteristics = self._characteristics(normalized)
        explanation = (
            "The character Transformer assigned this domain a DGA-like model "
            "score at or above the operating threshold."
            if classification == "DGA_LIKE"
            else "The character Transformer assigned this domain a "
            "legitimate-like model score below the operating threshold."
        )
        return {
            "submitted_domain": submitted_domain,
            "normalized_domain": normalized,
            "classification": classification,
            "dga_model_score": score,
            "operating_threshold": self.threshold,
            "explanation": explanation,
            "characteristics": characteristics,
            "model_identifier": self.model_identifier,
        }

    @staticmethod
    def _characteristics(normalized: str) -> dict[str, Any]:
        alphabetic = sum(character.isalpha() for character in normalized)
        numeric = sum(character.isdigit() for character in normalized)
        hyphens = normalized.count("-")
        tld = normalized.rsplit(".", 1)[1] if "." in normalized else ""
        return {
            "hostname_length": len(normalized),
            "alphabetic_characters": alphabetic,
            "numeric_characters": numeric,
            "hyphen_count": hyphens,
            "digit_ratio": numeric / len(normalized) if normalized else 0.0,
            "character_diversity": len(set(normalized)),
            "tld": tld,
        }
