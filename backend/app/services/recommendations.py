"""Transparent weighted matching between learning weaknesses and teacher content."""

from app.models import TeacherExplanation


DEFAULT_WEIGHTS = {"subject": 30, "topic": 25, "difficulty": 20, "student_level": 10, "rating": 10, "engagement": 5}


def recommended_level(weakness_score):
    if weakness_score >= 60:
        return "beginner"
    if weakness_score >= 35:
        return "intermediate"
    return "advanced"


def score_explanation(explanation, profile, student_level, weights=None):
    weights = weights or DEFAULT_WEIGHTS
    desired_level = recommended_level(profile.weakness_score)
    score = 0.0
    score += weights["subject"] if explanation.subject_id == profile.subject_id else 0
    score += weights["topic"] if explanation.topic_id == profile.topic_id else 0
    score += weights["difficulty"] if explanation.difficulty_level == desired_level else 0
    score += weights["student_level"] if explanation.target_student_level == student_level else weights["student_level"] * 0.4
    score += weights["rating"] * min(1, explanation.rating / 5)
    score += weights["engagement"] * min(1, explanation.completion_rate / 100)
    return round(score, 1), desired_level


def build_recommendations(profile, student_level, limit=3):
    candidates = TeacherExplanation.query.filter_by(is_published=True, subject_id=profile.subject_id).all()
    ranked = []
    for explanation in candidates:
        score, desired_level = score_explanation(explanation, profile, student_level)
        if score:
            why = (
                f"You currently have a {profile.performance_score:.0f}% performance score in {profile.topic.name}. "
                f"This {explanation.difficulty_level}-level explanation covers {explanation.topic.name if explanation.topic else profile.topic.name} "
                f"and is matched to your {desired_level} support level."
            )
            ranked.append({"score": score, "reason": why, "explanation": explanation})
    return sorted(ranked, key=lambda item: item["score"], reverse=True)[:limit]
