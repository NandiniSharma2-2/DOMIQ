"""Compact character-level Transformer encoder for DGA classification."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import torch
from torch import nn


@dataclass(frozen=True)
class CharTransformerConfig:
    vocab_size: int
    pad_id: int = 0
    cls_id: int = 2
    sep_id: int = 3
    max_length: int = 256
    embedding_dim: int = 128
    num_layers: int = 4
    num_heads: int = 4
    feedforward_dim: int = 512
    dropout: float = 0.1
    num_classes: int = 2

    def validate(self) -> None:
        if self.vocab_size < 4:
            raise ValueError("vocab_size must include the four special tokens")
        if not 3 <= self.max_length <= 256:
            raise ValueError("max_length must be between 3 and 256")
        if self.embedding_dim < 1 or self.num_layers < 1:
            raise ValueError("embedding_dim and num_layers must be positive")
        if self.num_heads < 1 or self.embedding_dim % self.num_heads != 0:
            raise ValueError("embedding_dim must be divisible by num_heads")
        if self.feedforward_dim < 1:
            raise ValueError("feedforward_dim must be positive")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")
        if self.num_classes != 2:
            raise ValueError("DOMIQ requires exactly two output classes")


class CharacterDomainTransformer(nn.Module):
    """Encode `[CLS] + characters + [SEP]` into logits or pooled embeddings.

    Input token IDs, attention masks, and character masks all have shape
    `(batch_size, sequence_length)`. The encoder hidden states have shape
    `(batch_size, sequence_length, embedding_dim)`, pooled embeddings have
    shape `(batch_size, embedding_dim)`, and logits have shape `(batch_size, 2)`.
    """

    def __init__(self, config: CharTransformerConfig) -> None:
        super().__init__()
        config.validate()
        self.config = config
        self.character_embedding = nn.Embedding(
            config.vocab_size,
            config.embedding_dim,
            padding_idx=config.pad_id,
        )
        self.positional_embedding = nn.Embedding(
            config.max_length,
            config.embedding_dim,
        )
        self.input_dropout = nn.Dropout(config.dropout)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=config.embedding_dim,
            nhead=config.num_heads,
            dim_feedforward=config.feedforward_dim,
            dropout=config.dropout,
            activation="gelu",
            batch_first=True,
        )
        self.encoder = nn.TransformerEncoder(
            encoder_layer,
            num_layers=config.num_layers,
            enable_nested_tensor=False,
        )
        self.classifier = nn.Sequential(
            nn.Dropout(config.dropout),
            nn.Linear(config.embedding_dim, config.num_classes),
        )

    def _encode_hidden_states(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor | None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        if input_ids.ndim != 2:
            raise ValueError("input_ids must have shape (batch_size, sequence_length)")
        batch_size, sequence_length = input_ids.shape
        if sequence_length > self.config.max_length:
            raise ValueError("Input sequence exceeds configured max_length")

        if attention_mask is None:
            attention_mask = input_ids.ne(self.config.pad_id)
        if attention_mask.shape != input_ids.shape:
            raise ValueError("attention_mask must match input_ids shape")

        attention_mask = attention_mask.to(device=input_ids.device, dtype=torch.bool)
        if torch.any(attention_mask.sum(dim=1) < 3):
            raise ValueError("Each sequence must include CLS, a hostname, and SEP")

        positions = torch.arange(sequence_length, device=input_ids.device)
        positions = positions.unsqueeze(0).expand(batch_size, sequence_length)
        hidden_states = self.character_embedding(input_ids)
        hidden_states = hidden_states + self.positional_embedding(positions)
        hidden_states = self.input_dropout(hidden_states)
        hidden_states = self.encoder(
            hidden_states,
            src_key_padding_mask=~attention_mask,
        )
        return hidden_states, attention_mask

    @staticmethod
    def masked_mean_pool(
        hidden_states: torch.Tensor,
        character_mask: torch.Tensor,
    ) -> torch.Tensor:
        """Pool only actual hostname character positions, excluding specials/pad."""
        if hidden_states.ndim != 3:
            raise ValueError(
                "hidden_states must have shape (batch_size, sequence_length, hidden_size)"
            )
        if character_mask.shape != hidden_states.shape[:2]:
            raise ValueError("character_mask must match hidden state batch/sequence shape")

        weights = character_mask.to(
            device=hidden_states.device,
            dtype=hidden_states.dtype,
        ).unsqueeze(-1)
        counts = weights.sum(dim=1)
        if torch.any(counts == 0):
            raise ValueError("Each sequence must contain at least one hostname character")
        return (hidden_states * weights).sum(dim=1) / counts

    def extract_domain_embeddings(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor | None = None,
        character_mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Return masked mean embeddings with shape `(batch_size, embedding_dim)`."""
        hidden_states, effective_attention_mask = self._encode_hidden_states(
            input_ids,
            attention_mask,
        )
        if character_mask is None:
            character_mask = (
                effective_attention_mask
                & input_ids.ne(self.config.pad_id)
                & input_ids.ne(self.config.cls_id)
                & input_ids.ne(self.config.sep_id)
            )
        else:
            if character_mask.shape != input_ids.shape:
                raise ValueError("character_mask must match input_ids shape")
            character_mask = character_mask.to(
                device=input_ids.device,
                dtype=torch.bool,
            )
            if torch.any(character_mask & ~effective_attention_mask):
                raise ValueError("character_mask cannot include padding positions")
            special_positions = input_ids.eq(self.config.cls_id) | input_ids.eq(
                self.config.sep_id
            )
            if torch.any(character_mask & special_positions):
                raise ValueError("character_mask cannot include CLS or SEP")

        return self.masked_mean_pool(hidden_states, character_mask)

    def forward(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor | None = None,
        character_mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Return logits ordered as `legit=0`, `dga=1`."""
        embeddings = self.extract_domain_embeddings(
            input_ids,
            attention_mask,
            character_mask,
        )
        return self.classifier(embeddings)

    def config_dict(self) -> dict[str, int | float]:
        return asdict(self.config)
