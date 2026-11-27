import re
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from chakma_ai.app import app
from chakma_ai.engine import ChakmaEngine, OLLAMA_STOP_TOKENS

ROOT = Path(__file__).resolve().parents[1]


class TestSanitizeReply(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = ChakmaEngine()

    def test_strips_leaked_template_tokens_and_role_prefixes(self) -> None:
        raw = "model\n<start_of_turn>model\nমুই খুব গম। তুই খি?<end_of_turn><eos>\ufffd"
        self.assertEqual(self.engine._sanitize_reply(raw), "মুই খুব গম। তুই খি?")

        raw_chatml = "assistant: Hello! I can help you.<|im_end|><|eot_id|>"
        self.assertEqual(self.engine._sanitize_reply(raw_chatml), "Hello! I can help you.")

    def test_decodes_byte_fallback_tokens_to_chakma_unicode(self) -> None:
        raw = (
            "<0xF0><0x91><0x84><0x96><0xF0><0x91><0x84><0xAA>"
            "<0xF0><0x91><0x84><0x83><0xF0><0x91><0x84><0xA8>?"
        )
        self.assertEqual(self.engine._sanitize_reply(raw), "𑄖𑄪𑄃𑄨?")

    def test_extracts_clean_text_from_multiscript_label_blocks(self) -> None:
        raw = (
            "Chakma: 𑄟𑄪𑄃𑄨 𑄈𑄪𑄎𑄨।\n"
            "Bangla script: মুই খুজি।\n"
            "Romanized: mui khuji."
        )
        self.assertEqual(self.engine._sanitize_reply(raw, "auto"), "𑄟𑄪𑄃𑄨 𑄈𑄪𑄎𑄨।")
        self.assertEqual(self.engine._sanitize_reply(raw, "bangla"), "মুই খুজি।")
        self.assertEqual(self.engine._sanitize_reply(raw, "roman"), "mui khuji.")

    def test_strips_trailing_script_echo_but_keeps_genuine_multiline_replies(self) -> None:
        echo_reply = "𑄖𑄧 𑄚𑄟𑄴 𑄃𑄚𑄴 𑄈𑄨?\n(ত নাম আন খি?)"
        self.assertEqual(self.engine._sanitize_reply(echo_reply), "𑄖𑄧 𑄚𑄟𑄴 𑄃𑄚𑄴 𑄈𑄨?")

        multiline_english = "Line one of explanation.\n\nLine two with details (important note)."
        self.assertEqual(self.engine._sanitize_reply(multiline_english), multiline_english)


class TestEngineAndApi(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    @patch("chakma_ai.engine.requests.post")
    def test_engine_chat_passes_stop_options_and_sanitizes_response(self, mock_post: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "message": {
                "content": (
                    "model\n"
                    "<0xF0><0x91><0x84><0x8E><0xF0><0x91><0x84><0xAA><0xF0><0x91><0x84><0x8E><0xF0><0x91><0x84><0xAA>!\n"
                    "(জুজু! | Jujju!)<end_of_turn>"
                )
            }
        }
        mock_post.return_value = mock_resp

        engine = ChakmaEngine()
        res = engine.chat("Jujju!", mode="ollama", ollama_model="chakma-ai")

        self.assertNotIn("error", res)
        self.assertEqual(res["reply"]["primary"], "𑄎𑄪𑄎𑄪!")
        _, kwargs = mock_post.call_args
        self.assertEqual(kwargs["json"]["options"]["stop"], OLLAMA_STOP_TOKENS)

    def test_home_react_ui_and_assets_are_clean_and_served(self) -> None:
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.text

        self.assertIn("<title>Chakma AI</title>", html)
        self.assertIn('<div id="root"></div>', html)

        # Verify built Vite JS and CSS bundles serve with HTTP 200
        asset_paths = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
        self.assertTrue(asset_paths, "Expected built /assets/* references in index.html")
        for asset in asset_paths:
            ares = self.client.get(asset)
            self.assertEqual(ares.status_code, 200, f"Asset failed to load: {asset}")

        # Verify source uses lucide-react and removed bottom-left garbage text / Phase 1 clutter
        src_text = "\n".join(
            p.read_text(encoding="utf-8") for p in (ROOT / "frontend" / "src").rglob("*.js*")
        )
        self.assertIn("lucide-react", src_text)
        for forbidden in ("corpus rows", "amlan107 corpus ready", "Phase 1"):
            self.assertNotIn(forbidden, src_text)

    @patch("chakma_ai.app.requests.get")
    def test_ollama_status_endpoint(self, mock_get: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"models": [{"name": "chakma-ai:latest"}]}
        mock_get.return_value = mock_resp

        resp = self.client.get("/api/ollama-status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["running"])
        self.assertTrue(data["has_chakma_model"])
        self.assertIn("chakma-ai:latest", data["models"])

    def test_transliterate_endpoint(self) -> None:
        resp = self.client.post("/api/transliterate", json={"text": "mui khuji."})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["detected_script"], "latin")
        self.assertEqual(data["roman"], "mui khuji.")
        self.assertTrue(data["bangla"])
        self.assertTrue(data["chakma"])

    def test_dataset_endpoint_and_negative_limit_clamp(self) -> None:
        resp = self.client.get("/api/dataset?q=flower&limit=5")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreater(data["total"], 0)
        self.assertLessEqual(len(data["rows"]), 5)
        self.assertIn("ccp", data["rows"][0])

        clamped = self.client.get("/api/dataset?limit=-5")
        self.assertEqual(clamped.status_code, 200)
        self.assertEqual(len(clamped.json()["rows"]), 1)

    @patch("chakma_ai.engine.requests.post")
    def test_chat_endpoint_returns_clean_reply(self, mock_post: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "message": {"content": "মুই খুব গম। তুই খি?<end_of_turn>"}
        }
        mock_post.return_value = mock_resp

        resp = self.client.post(
            "/api/chat",
            json={"message": "Hello, how are you?", "mode": "ollama", "ollama_model": "chakma-ai"},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertNotIn("error", data)
        self.assertEqual(data["reply"]["primary"], "মুই খুব গম। তুই খি?")


if __name__ == "__main__":
    unittest.main()
