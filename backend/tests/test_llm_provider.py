import json
import socket
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

from app import create_app
from app.services.llm_provider import ParaphraseProviderError, paraphrase_with_ollama


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class ProviderConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret-that-is-long-enough-for-sha256"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    AUTO_CREATE_SCHEMA = True
    UPLOAD_FOLDER = "."
    CORS_ORIGINS = ["http://localhost:5173"]
    CORS_RESOURCES = {r"/api/.*": {"origins": CORS_ORIGINS}}
    CORS_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS = ["Content-Type", "Authorization"]
    CORS_SUPPORTS_CREDENTIALS = True
    ADMIN_NAME = ""
    ADMIN_EMAIL = ""
    ADMIN_PASSWORD = ""
    AI_PROVIDER = "ollama"
    OLLAMA_BASE_URL = "http://127.0.0.1:11434"
    OLLAMA_MODEL = "qwen3.5:4b"
    OLLAMA_TIMEOUT_SECONDS = 5


class OllamaParaphraseTests(unittest.TestCase):
    def setUp(self):
        self.upload_directory = tempfile.TemporaryDirectory()
        test_config = type("IsolatedProviderConfig", (ProviderConfig,), {"UPLOAD_FOLDER": self.upload_directory.name})
        self.app = create_app(test_config)

    def tearDown(self):
        with self.app.app_context():
            from app.extensions import db
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        self.upload_directory.cleanup()

    def test_provider_uses_native_generate_api_and_returns_only_response(self):
        payload = {"response": "The findings were assessed with a robust methodology.", "thinking": "hidden"}
        with self.app.app_context(), patch("app.services.llm_provider.urllib.request.urlopen", return_value=FakeResponse(payload)) as open_url:
            result = paraphrase_with_ollama("The team used a reliable method to assess the findings.", "academic", "en")
        self.assertEqual(result, payload["response"])
        request = open_url.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/generate")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], "qwen3.5:4b")
        self.assertFalse(body["stream"])
        self.assertFalse(body["think"])
        self.assertIn("bilingual paraphrasing", body["prompt"])

    def test_provider_rejects_invalid_or_unchanged_output(self):
        source = "This text must be genuinely rewritten."
        for payload in ({}, {"response": source}):
            with self.app.app_context(), patch("app.services.llm_provider.urllib.request.urlopen", return_value=FakeResponse(payload)):
                with self.assertRaises(ParaphraseProviderError) as error:
                    paraphrase_with_ollama(source, "natural", "en")
            self.assertEqual(error.exception.status, 502)

    def test_provider_rejects_nonlocal_url(self):
        self.app.config["OLLAMA_BASE_URL"] = "http://ollama.example.com:11434"
        with self.app.app_context(), self.assertRaises(ParaphraseProviderError) as error:
            paraphrase_with_ollama("نص عربي للاختبار.", "formal", "ar")
        self.assertEqual(error.exception.status, 503)

    def test_provider_reports_missing_model_and_connection_timeout(self):
        missing = urllib.error.HTTPError("http://127.0.0.1:11434/api/generate", 404, "Not Found", None, None)
        with self.app.app_context(), patch("app.services.llm_provider.urllib.request.urlopen", side_effect=missing):
            with self.assertRaises(ParaphraseProviderError) as error:
                paraphrase_with_ollama("A valid source sentence.", "formal", "en")
        self.assertEqual(error.exception.status, 503)
        self.assertIn("model is missing", str(error.exception))

        with self.app.app_context(), patch("app.services.llm_provider.urllib.request.urlopen", side_effect=socket.timeout()):
            with self.assertRaises(ParaphraseProviderError) as error:
                paraphrase_with_ollama("A valid source sentence.", "formal", "en")
        self.assertEqual(error.exception.status, 503)
        self.assertIn("timed out", str(error.exception))


if __name__ == "__main__":
    unittest.main()
