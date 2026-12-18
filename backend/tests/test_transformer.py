import unittest

import torch
from torch import nn

from backend.src.embeddings.char_tokenizer import CharacterDomainTokenizer
from backend.src.embeddings.char_transformer import (
    CharTransformerConfig,
    CharacterDomainTransformer,
)


def make_small_model():
    tokenizer = CharacterDomainTokenizer(max_length=32)
    config = CharTransformerConfig(
        vocab_size=len(tokenizer.id_to_token),
        pad_id=tokenizer.pad_id,
        cls_id=tokenizer.cls_id,
        sep_id=tokenizer.sep_id,
        max_length=32,
        embedding_dim=16,
        num_layers=1,
        num_heads=4,
        feedforward_dim=32,
        dropout=0.0,
    )
    return tokenizer, CharacterDomainTransformer(config)


class CaptureEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.padding_mask = None

    def forward(self, hidden_states, src_key_padding_mask=None):
        self.padding_mask = src_key_padding_mask
        return hidden_states


class CharacterDomainTransformerTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(7)
        self.tokenizer, self.model = make_small_model()

    def encode_tensor(self, domain):
        batch = self.tokenizer.encode_batch([domain])
        return (
            torch.tensor(batch["input_ids"], dtype=torch.long),
            torch.tensor(batch["attention_mask"], dtype=torch.long),
            torch.tensor(batch["character_mask"], dtype=torch.long),
        )

    def test_model_initialization(self):
        self.assertIsInstance(self.model.character_embedding, nn.Embedding)
        self.assertIsInstance(self.model.positional_embedding, nn.Embedding)
        self.assertEqual(len(self.model.encoder.layers), 1)

    def test_forward_returns_two_class_logits(self):
        input_ids, attention_mask, character_mask = self.encode_tensor("example.com")
        logits = self.model(input_ids, attention_mask, character_mask)
        self.assertEqual(tuple(logits.shape), (1, 2))
        self.assertTrue(torch.isfinite(logits).all())

    def test_embedding_output_dimension(self):
        input_ids, attention_mask, character_mask = self.encode_tensor("example.com")
        embeddings = self.model.extract_domain_embeddings(
            input_ids,
            attention_mask,
            character_mask,
        )
        self.assertEqual(tuple(embeddings.shape), (1, 16))

    def test_attention_mask_marks_padding_as_ignored(self):
        input_ids, attention_mask, character_mask = self.encode_tensor("a.co")
        input_ids = torch.cat(
            [input_ids, torch.full((1, 2), self.tokenizer.pad_id, dtype=torch.long)],
            dim=1,
        )
        attention_mask = torch.cat([attention_mask, torch.zeros((1, 2), dtype=torch.long)], dim=1)
        character_mask = torch.cat([character_mask, torch.zeros((1, 2), dtype=torch.long)], dim=1)
        encoder = CaptureEncoder()
        self.model.encoder = encoder
        self.model.extract_domain_embeddings(input_ids, attention_mask, character_mask)
        self.assertTrue(torch.equal(encoder.padding_mask, attention_mask.eq(0)))

    def test_masked_pool_excludes_special_and_padding_positions(self):
        hidden_states = torch.tensor(
            [[[100.0], [2.0], [4.0], [200.0], [999.0]]]
        )
        character_mask = torch.tensor([[0, 1, 1, 0, 0]])
        pooled = self.model.masked_mean_pool(hidden_states, character_mask)
        self.assertTrue(torch.equal(pooled, torch.tensor([[3.0]])))

    def test_default_embedding_mask_excludes_cls_sep_and_padding(self):
        self.model.eval()
        batch = self.tokenizer.encode_batch(["a.co", "example.com"])
        input_ids = torch.tensor(batch["input_ids"], dtype=torch.long)
        attention_mask = torch.tensor(batch["attention_mask"], dtype=torch.long)
        with torch.inference_mode():
            hidden_states, effective_attention = self.model._encode_hidden_states(
                input_ids,
                attention_mask,
            )
            expected_character_mask = (
                effective_attention
                & input_ids.ne(self.tokenizer.pad_id)
                & input_ids.ne(self.tokenizer.cls_id)
                & input_ids.ne(self.tokenizer.sep_id)
            )
            expected = self.model.masked_mean_pool(
                hidden_states,
                expected_character_mask,
            )
            actual = self.model.extract_domain_embeddings(
                input_ids,
                attention_mask,
            )
        self.assertTrue(torch.allclose(actual, expected))

    def test_padded_positions_do_not_change_domain_embedding(self):
        self.model.eval()
        input_ids, attention_mask, character_mask = self.encode_tensor("example.com")
        with torch.inference_mode():
            original = self.model.extract_domain_embeddings(
                input_ids,
                attention_mask,
                character_mask,
            )
            padded_ids = torch.cat(
                [
                    input_ids,
                    torch.full(
                        (1, 4),
                        self.tokenizer.pad_id,
                        dtype=torch.long,
                    ),
                ],
                dim=1,
            )
            padded_attention = torch.cat(
                [attention_mask, torch.zeros((1, 4), dtype=torch.long)],
                dim=1,
            )
            padded_characters = torch.cat(
                [character_mask, torch.zeros((1, 4), dtype=torch.long)],
                dim=1,
            )
            padded = self.model.extract_domain_embeddings(
                padded_ids,
                padded_attention,
                padded_characters,
            )
        self.assertTrue(torch.allclose(original, padded, atol=1e-6, rtol=1e-6))

    def test_eval_inference_is_deterministic(self):
        self.model.eval()
        input_ids, attention_mask, character_mask = self.encode_tensor("abc123.net")
        with torch.inference_mode():
            first = self.model(input_ids, attention_mask, character_mask)
            second = self.model(input_ids, attention_mask, character_mask)
        self.assertTrue(torch.equal(first, second))
        self.assertFalse(first.requires_grad)

    def test_padding_character_mask_is_rejected(self):
        input_ids, attention_mask, character_mask = self.encode_tensor("a.co")
        character_mask[0, -1] = 1
        with self.assertRaises(ValueError):
            self.model.extract_domain_embeddings(
                input_ids,
                attention_mask,
                character_mask,
            )

    def test_configuration_requires_two_classes(self):
        config = CharTransformerConfig(
            vocab_size=10,
            num_classes=3,
        )
        with self.assertRaises(ValueError):
            CharacterDomainTransformer(config)


if __name__ == "__main__":
    unittest.main()
