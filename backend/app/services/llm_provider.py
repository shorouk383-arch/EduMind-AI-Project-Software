"""Optional OpenAI enrichment and local Ollama-only paraphrasing."""

import ipaddress
import json
import urllib.error
import urllib.request
from urllib.parse import urlparse

from flask import current_app


class ParaphraseProviderError(Exception):
    """A client-safe failure raised when genuine AI paraphrasing is unavailable."""

    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def _enabled():
    return current_app.config.get("AI_PROVIDER", "local").lower() == "openai" and bool(current_app.config.get("OPENAI_API_KEY"))


def _json_completion(instructions, payload):
    """Return a JSON object from OpenAI or None; callers always retain a local result."""
    if not _enabled():
        return None
    body = json.dumps({
        "model": current_app.config.get("OPENAI_MODEL", "gpt-4o-mini"), "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": json.dumps(payload)}], "temperature": 0.25,
    }).encode("utf-8")
    request = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=body, headers={"Authorization": f"Bearer {current_app.config['OPENAI_API_KEY']}", "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            content = json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]
        return json.loads(content)
    except (urllib.error.URLError, urllib.error.HTTPError, KeyError, IndexError, json.JSONDecodeError, TimeoutError):
        current_app.logger.warning("OpenAI enrichment unavailable; using local AI engine.")
        return None


def enrich_analysis(text, level, local_report):
    result = _json_completion(
        "You are an academic learning assistant. Return only JSON with summary (string), key_points (array of 3-5 strings), keywords (array of {term,count}), explanation (string), and study_questions (array with question, question_type, options, correct_answer, explanation). Use only supplied material and write in the source language. Create 5 genuinely distinct, professionally written questions. Cover as many as the source supports: definition/terminology, conceptual understanding, analysis, critical evaluation, comparison, cause-and-effect, application, and scenario-based reasoning. Never repeat one question stem or merely substitute a keyword. Use short_answer unless a multiple_choice or true_false item can be unambiguous. Multiple-choice questions require exactly four options with one exact correct_answer; true_false questions require options [True, False] or [صح, خطأ] and an exact matching correct_answer. Each explanation must identify the source concept without inventing facts.",
        {"text": text[:15000], "level": level},
    )
    if not result:
        return local_report
    for field in ("summary", "key_points", "keywords", "explanation", "study_questions"):
        if result.get(field):
            local_report[field] = result[field]
    return local_report


def _paraphrase_instructions(style, language):
    style_guidance = {
        "academic": "Use precise university-level academic language and coherent scholarly sentence structure.",
        "professional": "Use clear, polished professional language appropriate for a formal workplace or report.",
        "simple": "Use easier vocabulary and shorter, clear sentences without removing important detail.",
        "natural": "Use fluent, natural human wording while remaining clear and accurate.",
        "formal": "Use polished, respectful formal language with an appropriately formal tone.",
    }[style]
    language_guidance = (
        "Write in natural Modern Standard Arabic. Preserve Arabic grammar, proper names, quotations, and technical terms."
        if language == "ar" else
        "Write in fluent, grammatical English. Preserve proper names, quotations, and technical terms."
    )
    return (
        "You are a careful bilingual paraphrasing editor. Produce only the rewritten text, with no heading, "
        "preface, analysis, bullet about changes, or quotation marks around the answer. Keep every fact, number, "
        "citation, proper name, technical term, and qualification from the source. Do not add, omit, speculate, "
        "or translate the text. Genuinely rewrite sentence structures and expressions rather than merely swapping words. "
        f"{style_guidance} {language_guidance}"
    )


def _is_local_ollama_url(base_url):
    """Allow only loopback HTTP endpoints so Ollama cannot be exposed remotely."""
    parsed = urlparse(base_url)
    if parsed.scheme != "http" or not parsed.hostname:
        return False
    try:
        return ipaddress.ip_address(parsed.hostname).is_loopback
    except ValueError:
        return parsed.hostname.lower() == "localhost"


def paraphrase_with_ollama(text, style, language):
    """Generate one genuine rewrite from the local Ollama native API."""
    if current_app.config.get("AI_PROVIDER", "").lower() != "ollama":
        raise ParaphraseProviderError("AI paraphrasing is not configured. Set AI_PROVIDER=ollama on the server.", 503)
    base_url = current_app.config.get("OLLAMA_BASE_URL", "").rstrip("/")
    if not _is_local_ollama_url(base_url):
        raise ParaphraseProviderError("AI paraphrasing must use a local Ollama loopback URL.", 503)

    body = json.dumps({
        "model": current_app.config.get("OLLAMA_MODEL", "qwen3.5:4b"),
        "prompt": f"{_paraphrase_instructions(style, language)}\n\nSource text:\n{text}",
        "stream": False,
        "think": False,
        "options": {"temperature": 0.55},
    }).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url}/api/generate", data=body,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=current_app.config.get("OLLAMA_TIMEOUT_SECONDS", 60)) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ParaphraseProviderError("The configured Ollama model is missing. Run `ollama pull qwen3.5:4b` and try again.", 503) from error
        raise ParaphraseProviderError("The local Ollama service returned an error. Please verify the configured model and try again.", 502) from error
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
        raise ParaphraseProviderError("Local Ollama is unavailable or timed out. Start Ollama and verify it is listening on 127.0.0.1:11434.", 503) from error

    rewritten = payload.get("response", "").strip() if isinstance(payload, dict) and isinstance(payload.get("response"), str) else ""
    if not rewritten:
        raise ParaphraseProviderError("Local Ollama returned an invalid paraphrasing response. Please try again.", 502)
    if " ".join(rewritten.split()) == " ".join(text.split()):
        raise ParaphraseProviderError("Local Ollama did not produce a rewritten result. Please try again.", 502)
    return rewritten
