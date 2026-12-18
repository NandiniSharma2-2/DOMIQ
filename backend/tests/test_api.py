import unittest

from fastapi.testclient import TestClient

from backend.src.api.app import create_app
from backend.src.api.predictor import ModelLoadError, TransformerPredictor
from backend.src.embeddings.char_tokenizer import (
    CharacterDomainTokenizer,
    DomainTokenizerError,
)


class MockPredictor:
    loaded = True
    model_identifier = "Mock DOMIQ Transformer"
    threshold = 0.626

    def load(self):
        return None

    def analyze(self, submitted_domain):
        if not submitted_domain.strip():
            raise DomainTokenizerError("Domain input is empty")
        normalized = CharacterDomainTokenizer().normalize_hostname(submitted_domain)
        score = 0.731
        classification = "DGA_LIKE" if score >= self.threshold else "LEGITIMATE_LIKE"
        length = len(normalized)
        return {
            "submitted_domain": submitted_domain,
            "normalized_domain": normalized,
            "classification": classification,
            "dga_model_score": score,
            "operating_threshold": self.threshold,
            "explanation": "The character Transformer assigned this domain a DGA-like model score at or above the operating threshold.",
            "characteristics": {
                "hostname_length": length,
                "alphabetic_characters": sum(c.isalpha() for c in normalized),
                "numeric_characters": sum(c.isdigit() for c in normalized),
                "hyphen_count": normalized.count("-"),
                "digit_ratio": sum(c.isdigit() for c in normalized) / length,
                "character_diversity": len(set(normalized)),
                "tld": normalized.rsplit(".", 1)[1],
            },
            "model_identifier": self.model_identifier,
        }


class APIHealthAndAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.predictor = MockPredictor()
        self.app = create_app(self.predictor)
        self.client = TestClient(self.app)

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["api_status"], "ok")
        self.assertEqual(payload["model_loading_status"], "loaded")
        self.assertEqual(payload["model_name"], "DOMIQ Character Transformer")

    def test_valid_domain_analysis(self):
        response = self.client.post("/analyze", json={"domain": "ABC123.net"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["submitted_domain"], "ABC123.net")
        self.assertEqual(payload["normalized_domain"], "abc123.net")
        self.assertIn(payload["classification"], {"LEGITIMATE_LIKE", "DGA_LIKE"})
        self.assertEqual(payload["operating_threshold"], 0.626)
        self.assertIn("dga_model_score", payload)
        self.assertIn("characteristics", payload)

    def test_url_is_normalized_to_hostname(self):
        response = self.client.post(
            "/analyze",
            json={"domain": "HTTPS://WWW.Example.COM.:8443/a/path"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["normalized_domain"], "example.com")

    def test_empty_input(self):
        response = self.client.post("/analyze", json={"domain": ""})
        self.assertEqual(response.status_code, 422)

    def test_whitespace_input(self):
        response = self.client.post("/analyze", json={"domain": "   "})
        self.assertEqual(response.status_code, 422)

    def test_invalid_hostname(self):
        response = self.client.post("/analyze", json={"domain": "bad..example"})
        self.assertEqual(response.status_code, 422)

    def test_excessively_long_input(self):
        response = self.client.post("/analyze", json={"domain": "a" * 2049})
        self.assertEqual(response.status_code, 422)

    def test_threshold_classification(self):
        result = self.predictor.analyze("example.com")
        self.assertEqual(result["classification"], "DGA_LIKE")

    def test_response_schema_has_required_fields(self):
        payload = self.client.post(
            "/analyze",
            json={"domain": "login-example.org"},
        ).json()
        required = {
            "submitted_domain",
            "normalized_domain",
            "classification",
            "dga_model_score",
            "operating_threshold",
            "explanation",
            "characteristics",
            "model_identifier",
        }
        self.assertTrue(required.issubset(payload))


class ModelLoadingTests(unittest.TestCase):
    def test_real_checkpoint_loads_once(self):
        predictor = TransformerPredictor()
        predictor.load()
        self.assertTrue(predictor.loaded)

    def test_load_failure_is_reported_clearly(self):
        class FailedPredictor(MockPredictor):
            loaded = False
            model_identifier = "not_available"

            def load(self):
                raise ModelLoadError("missing checkpoint")

        app = create_app(FailedPredictor())
        with TestClient(app) as client:
            health = client.get("/health")
            analysis = client.post("/analyze", json={"domain": "example.com"})
        self.assertEqual(health.status_code, 200)
        self.assertEqual(
            health.json()["model_loading_status"],
            "load_failed",
        )
        self.assertEqual(analysis.status_code, 503)


class RealInferenceSmokeTest(unittest.TestCase):
    def test_one_real_model_inference(self):
        predictor = TransformerPredictor()
        predictor.load()
        result = predictor.analyze("google.com")
        self.assertEqual(result["normalized_domain"], "google.com")
        self.assertIn(
            result["classification"],
            {"LEGITIMATE_LIKE", "DGA_LIKE"},
        )
        self.assertGreaterEqual(result["dga_model_score"], 0.0)
        self.assertLessEqual(result["dga_model_score"], 1.0)


if __name__ == "__main__":
    unittest.main()
