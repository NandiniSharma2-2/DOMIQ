import json
import unittest
from pathlib import Path


EXTENSION = Path(__file__).resolve().parents[1]


class ExtensionManifestTests(unittest.TestCase):
    def test_manifest_is_mv3_and_minimal(self):
        manifest = json.loads(
            (EXTENSION / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["manifest_version"], 3)
        self.assertEqual(
            manifest["permissions"],
            ["contextMenus"],
        )
        self.assertEqual(
            manifest["host_permissions"],
            ["http://127.0.0.1:8000/*"],
        )
        self.assertEqual(
            manifest["background"]["service_worker"],
            "background.js",
        )

    def test_popup_and_result_pages_exist(self):
        self.assertTrue((EXTENSION / "popup" / "popup.html").is_file())
        self.assertTrue((EXTENSION / "popup" / "popup.js").is_file())
        self.assertTrue((EXTENSION / "result" / "result.html").is_file())
        self.assertTrue((EXTENSION / "result" / "result.js").is_file())


class ExtensionSourceTests(unittest.TestCase):
    def test_background_uses_context_menu_and_analyze_endpoint(self):
        source = (EXTENSION / "background.js").read_text(encoding="utf-8")
        self.assertIn("Investigate with DOMIQ", source)
        self.assertIn("chrome.contextMenus", source)
        self.assertIn("http://127.0.0.1:8000", source)
        self.assertIn("/analyze", source)
        self.assertIn("chrome.runtime.onMessage", source)

    def test_popup_sends_manual_domain_to_background(self):
        source = (EXTENSION / "popup" / "popup.js").read_text(encoding="utf-8")
        self.assertIn("DOMIQ_ANALYZE", source)
        self.assertIn("chrome.runtime.sendMessage", source)
        self.assertIn("DGA-like does not prove", source)

    def test_result_window_has_disclaimer_and_response_fields(self):
        source = (EXTENSION / "result" / "result.js").read_text(encoding="utf-8")
        for field in (
            "dga_model_score",
            "operating_threshold",
            "normalized_domain",
            "classification",
            "characteristics",
            "explanation",
        ):
            self.assertIn(field, source)
        self.assertIn("DGA-like does not prove", source)


if __name__ == "__main__":
    unittest.main()
