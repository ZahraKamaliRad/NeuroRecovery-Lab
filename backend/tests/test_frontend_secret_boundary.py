"""Prevent accidental introduction of server-only credential handling in browser assets."""

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"


class TestFrontendSecretBoundary(unittest.TestCase):
    def test_offline_fallback_does_not_ship_fabricated_research_evidence(self):
        source = (FRONTEND / "js" / "mockData.js").read_text(encoding="utf-8")
        self.assertNotIn("AUTHORIZED_RESEARCH_CHUNKS", source)
        self.assertNotIn("MOCK_GENERIC_RAG_RESPONSE", source)

    def test_browser_assets_do_not_read_private_environment_variables(self):
        forbidden = ("DATABASE_URL", "POSTGRES_PASSWORD", "AVALAI_API_KEY", "DEEPSEEK_API_KEY", "GAPGPT_API_KEY", "LLM_API_KEY", "GOOGLE_CLIENT_SECRET", "GMAIL_TOKEN_ENCRYPTION_KEY")
        for asset in FRONTEND.rglob("*"):
            if asset.is_file() and asset.suffix.lower() in {".js", ".html", ".css", ".conf", ".md"}:
                source = asset.read_text(encoding="utf-8")
                for name in forbidden:
                    with self.subTest(asset=asset.name, name=name):
                        self.assertNotIn(name, source)


if __name__ == "__main__":
    unittest.main()
