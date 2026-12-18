import unittest

from backend.src.preprocessing.normalize import is_valid_hostname, normalize_domain


class DomainNormalizationTests(unittest.TestCase):
    def test_normalizes_url_and_hostname(self):
        self.assertEqual(normalize_domain("HTTPS://WWW.Example.COM./"), "example.com")
        self.assertEqual(normalize_domain("  Example.COM  "), "example.com")

    def test_rejects_invalid_hostname(self):
        self.assertFalse(
            is_valid_hostname(
                "8147968658683407756_a429da92addcb5b0a438da65d30a9c30d523fda2.blogspot.com"
            )
        )
        self.assertFalse(is_valid_hostname("localhost"))

    def test_accepts_valid_hostname(self):
        self.assertTrue(is_valid_hostname("example.com"))
        self.assertTrue(is_valid_hostname("sub-domain.example.co.uk"))


if __name__ == "__main__":
    unittest.main()
