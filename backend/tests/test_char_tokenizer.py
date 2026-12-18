import tempfile
import unittest
from pathlib import Path

from backend.src.embeddings.char_tokenizer import (
    CHARACTERS,
    CharacterDomainTokenizer,
    DomainTokenizerError,
)


class CharacterDomainTokenizerTests(unittest.TestCase):
    def setUp(self):
        self.tokenizer = CharacterDomainTokenizer()

    def decoded_characters(self, token_ids):
        return "".join(
            self.tokenizer.id_to_character[token_id]
            for token_id in token_ids[1:-1]
        )

    def test_encodes_ordinary_domain(self):
        token_ids = self.tokenizer.encode_domain("google.com")
        self.assertEqual(token_ids[0], self.tokenizer.cls_id)
        self.assertEqual(token_ids[-1], self.tokenizer.sep_id)
        self.assertEqual(self.decoded_characters(token_ids), "google.com")

    def test_preserves_digits_hyphens_dots_and_subdomains(self):
        for domain in (
            "abc123.net",
            "login-example.org",
            "sub.domain.co.in",
        ):
            with self.subTest(domain=domain):
                self.assertEqual(
                    self.decoded_characters(self.tokenizer.encode_domain(domain)),
                    domain,
                )

    def test_normalizes_case_www_trailing_dot_and_url(self):
        self.assertEqual(
            self.decoded_characters(
                self.tokenizer.encode_domain(
                    " HTTPS://WWW.Example.COM.:8443/a/path "
                )
            ),
            "example.com",
        )

    def test_rejects_invalid_hostnames_and_internal_whitespace(self):
        for domain in (
            "",
            "localhost",
            "-bad.example",
            "bad..example",
            "example!.com",
            "exa mple.com",
            "http://exa mple.com/path",
            "http://exa\tmple.com/path",
        ):
            with self.subTest(domain=domain):
                with self.assertRaises(DomainTokenizerError):
                    self.tokenizer.encode_domain(domain)

    def test_unknown_character_has_explicit_unk_mapping(self):
        self.assertEqual(self.tokenizer.encode_character("!"), self.tokenizer.unk_id)
        with self.assertRaises(DomainTokenizerError):
            self.tokenizer.encode_domain("example!.com")
        self.assertTrue(set(CHARACTERS).issubset(self.tokenizer.character_to_id))

    def test_idna_hostname_is_canonicalized_to_ascii(self):
        encoded_unicode = self.tokenizer.encode_domain("bücher.de")
        encoded_ascii = self.tokenizer.encode_domain("xn--bcher-kva.de")
        self.assertEqual(encoded_unicode, encoded_ascii)
        self.assertEqual(self.decoded_characters(encoded_unicode), "xn--bcher-kva.de")

    def test_encoded_maximum_length_is_enforced(self):
        hostname = ".".join(("a" * 63, "b" * 63, "c" * 63, "d" * 61))
        self.assertEqual(len(hostname), 253)
        self.assertEqual(len(self.tokenizer.encode_domain(hostname)), 255)
        short_limit = CharacterDomainTokenizer(max_length=254)
        with self.assertRaises(DomainTokenizerError):
            short_limit.encode_domain(hostname)

    def test_maximum_configured_length_is_validated(self):
        with self.assertRaises(ValueError):
            CharacterDomainTokenizer(max_length=257)
        with self.assertRaises(ValueError):
            CharacterDomainTokenizer(max_length=2)

    def test_encoding_is_deterministic(self):
        first = self.tokenizer.encode_domain("sub.domain.co.in")
        second = self.tokenizer.encode_domain("sub.domain.co.in")
        self.assertEqual(first, second)

    def test_dynamic_padding_and_masks(self):
        batch = self.tokenizer.encode_batch(["a.co", "sub.domain.co.in"])
        width = len(batch["input_ids"][0])
        self.assertEqual(width, len(batch["input_ids"][1]))
        self.assertLess(batch["input_ids"][0].count(self.tokenizer.pad_id), width)
        self.assertEqual(
            batch["attention_mask"][0].count(0),
            batch["input_ids"][0].count(self.tokenizer.pad_id),
        )
        self.assertEqual(
            batch["attention_mask"][0].count(1),
            len(self.tokenizer.encode_domain("a.co")),
        )
        self.assertEqual(
            batch["character_mask"][0].count(1),
            len("a.co"),
        )
        self.assertEqual(batch["character_mask"][0][0], 0)
        self.assertEqual(batch["character_mask"][0][-1], 0)
        self.assertTrue(
            all(
                char_mask == 0
                for char_mask, token_id in zip(
                    batch["character_mask"][0],
                    batch["input_ids"][0],
                )
                if token_id == self.tokenizer.pad_id
            )
        )

    def test_empty_batch_is_rejected(self):
        with self.assertRaises(ValueError):
            self.tokenizer.encode_batch([])

    def test_vocabulary_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "vocab.json"
            self.tokenizer.save(path)
            loaded = CharacterDomainTokenizer.from_file(path)
        self.assertEqual(
            loaded.encode_domain("login-example.org"),
            self.tokenizer.encode_domain("login-example.org"),
        )


if __name__ == "__main__":
    unittest.main()
