"""Local, inspectable NLP fallback used when an external AI provider is absent."""

import re
from collections import Counter


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "of", "on", "or", "that", "the", "this", "to", "with", "will", "can", "into", "their", "they", "which", "also", "than", "these", "through",
}

ARABIC_STOP_WORDS = {
    "في", "من", "إلى", "على", "عن", "مع", "هذا", "هذه", "ذلك", "تلك", "التي", "الذي", "أن", "إن", "كان", "كانت", "يكون", "هي", "هو", "هم", "كما", "أو", "و", "ثم", "لذلك", "لأن", "بعد", "قبل", "بين",
}


def normalize(text):
    return re.sub(r"\s+", " ", (text or "")).strip()


def sentences(text):
    return [part.strip() for part in re.split(r"(?<=[.!?؟])\s+", normalize(text)) if part.strip()]


def words(text):
    return re.findall(r"[A-Za-z][A-Za-z'-]*|[\u0621-\u064A]{2,}", (text or "").lower())


def keywords(text, count=10):
    tokens = [token for token in words(text) if token not in STOP_WORDS and token not in ARABIC_STOP_WORDS and len(token) > 2]
    return [{"term": term, "count": amount} for term, amount in Counter(tokens).most_common(count)]


def summary(text, max_sentences=3):
    source = sentences(text)
    if not source:
        return ""
    ranking = {item["term"]: item["count"] for item in keywords(text, 20)}
    scored = [(sum(ranking.get(token, 0) for token in words(sentence)), index, sentence) for index, sentence in enumerate(source)]
    best = sorted(scored, reverse=True)[:max_sentences]
    return " ".join(item[2] for item in sorted(best, key=lambda item: item[1]))


def key_points(text, count=5):
    source = sentences(text)
    if not source:
        return []
    ranking = {item["term"]: item["count"] for item in keywords(text, 20)}
    scored = sorted(((sum(ranking.get(token, 0) for token in words(s)), index, s) for index, s in enumerate(source)), reverse=True)
    return [item[2] for item in sorted(scored[:count], key=lambda item: item[1])]


def statistics(text):
    token_list, sentence_list = words(text), sentences(text)
    unique = len(set(token_list))
    return {"words": len(token_list), "sentences": len(sentence_list), "lexical_diversity": round(unique / len(token_list), 2) if token_list else 0}


def analyze(text, level="intermediate"):
    clean = normalize(text)
    points = key_points(clean, 5)
    key_terms = keywords(clean, 10)
    return {
        "summary": summary(clean, 3),
        "key_points": points,
        "keywords": key_terms,
        "statistics": statistics(clean),
        "explanation": explain(clean, level),
        "study_questions": generate_questions(clean, key_terms),
    }


def explain(text, level):
    core = summary(text, 2) or "No readable text was supplied."
    points = key_points(text, 3)
    if level == "beginner":
        return f"In simple terms: {core} Focus first on these ideas: " + "; ".join(points)
    if level == "advanced":
        return f"At an advanced level, the central argument is: {core} Analyse the relationships among: " + "; ".join(points)
    return f"The main idea is: {core} To understand it, connect these key points: " + "; ".join(points)


def is_arabic(text):
    return len(re.findall(r"[\u0600-\u06ff]", text or "")) > len(re.findall(r"[A-Za-z]", text or ""))


def _question_context(text):
    source = [sentence for sentence in sentences(text) if len(words(sentence)) >= 4]
    terms = [item["term"] for item in keywords(text, 10)]
    return source or [normalize(text)], terms or ["the main idea"]


def generate_questions(text, key_terms=None):
    """Create varied, document-grounded practice prompts for the local fallback.

    The external provider may enrich this set, but this implementation deliberately
    avoids the old repeated "Explain the role" template when no provider is active.
    """
    source, terms = _question_context(text)
    if key_terms:
        terms = [item["term"] for item in key_terms] or terms
    language_is_arabic = is_arabic(text)
    contexts = (source + [source[-1]] * 5)[:5]
    concepts = (terms + [terms[-1]] * 5)[:5]
    if language_is_arabic:
        prompts = [
            (f"عرّف مفهوم «{concepts[0]}» كما يرد في المادة.", concepts[0], "سؤال تعريف ومصطلح: ينبغي أن يشرح الجواب المفهوم وفق سياق المادة."),
            (f"كيف ترتبط الفكرة الآتية بالموضوع الرئيس للنص: «{contexts[1]}»؟", concepts[1], "سؤال فهم مفاهيمي: اربط الفكرة بالدليل أو المفهوم الرئيس في المادة."),
            (f"حلّل أثر أو نتيجة الفكرة الواردة في: «{contexts[2]}».", concepts[2], "سؤال تحليلي: وضّح العلاقة بين الفكرة ونتيجتها بالاستناد إلى النص."),
            (f"ما الدليل من المادة الذي يدعم أهمية «{concepts[3]}»، ولماذا يعد مقنعًا؟", concepts[3], "سؤال تفكير نقدي: اذكر دليلًا من النص وفسّر صلته بالمفهوم."),
            (f"طبّق مفهوم «{concepts[4]}» على موقف جديد مشابه لما يناقشه النص.", concepts[4], "سؤال تطبيقي/موقفي: استخدم المفهوم بدقة في مثال مناسب."),
        ]
    else:
        prompts = [
            (f"Define '{concepts[0]}' as it is used in this material.", concepts[0], "Definition and terminology: explain the term using the document context."),
            (f"How does this idea support the document's main topic: “{contexts[1]}”?", concepts[1], "Conceptual understanding: connect the idea to the main concept using the text."),
            (f"Analyse the effect or consequence described in this statement: “{contexts[2]}”.", concepts[2], "Analytical thinking: explain the relationship between the stated idea and its outcome."),
            (f"What evidence in the material supports the importance of '{concepts[3]}', and why is it convincing?", concepts[3], "Critical thinking: identify evidence from the source and justify its relevance."),
            (f"Apply '{concepts[4]}' to a new scenario similar to the one discussed in the material.", concepts[4], "Application/scenario: use the concept accurately in an appropriate example."),
        ]
    return [{
        "question": question,
        "question_type": "short_answer",
        "options": [],
        "correct_answer": answer,
        "explanation": explanation,
    } for question, answer, explanation in prompts]


def paraphrase(text, style="academic", complexity="intermediate"):
    replacements = {
        "simple": {"utilize": "use", "demonstrate": "show", "therefore": "so", "approximately": "about"},
        "academic": {"show": "demonstrate", "use": "apply", "help": "facilitate", "important": "significant"},
        "formal": {"get": "obtain", "help": "assist", "show": "indicate"},
        "concise": {"in order to": "to", "due to the fact that": "because"},
    }
    output = normalize(text)
    for original, replacement in replacements.get(style, replacements["academic"]).items():
        output = re.sub(rf"\b{original}\b", replacement, output, flags=re.I)
    if complexity == "beginner":
        output = re.sub(r"\b(furthermore|consequently|nevertheless)\b", "also", output, flags=re.I)
    return output


def ai_detection(text):
    clean = normalize(text)
    token_list, sentence_list = words(clean), sentences(clean)
    if not clean:
        return {"ai_probability": 0, "human_probability": 0, "confidence": 0, "label": "no_text", "explanation": "Provide text to receive an estimate."}
    generic = sum(clean.lower().count(phrase) for phrase in ("in conclusion", "it is important", "moreover", "furthermore", "overall"))
    lengths = [len(words(item)) for item in sentence_list] or [0]
    uniformity = 1 - min(1, (max(lengths) - min(lengths)) / max(8, sum(lengths) / len(lengths)))
    repetition = 1 - min(1, len(set(token_list)) / max(1, len(token_list)))
    probability = round(min(94, 20 + generic * 9 + uniformity * 25 + repetition * 22))
    return {
        "ai_probability": probability,
        "human_probability": 100 - probability,
        "confidence": min(91, round(35 + min(len(token_list), 350) / 7)),
        "label": "likely_ai" if probability >= 67 else "mixed_or_uncertain" if probability >= 40 else "likely_human",
        "explanation": "This is a local heuristic estimate based on writing patterns. It is not proof of authorship or academic misconduct.",
    }


def similarity(left, right):
    left_terms, right_terms = set(words(left)) - STOP_WORDS, set(words(right)) - STOP_WORDS
    if not left_terms and not right_terms:
        return 0
    return round(100 * len(left_terms & right_terms) / len(left_terms | right_terms))
