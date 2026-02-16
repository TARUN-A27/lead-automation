import re
from difflib import get_close_matches

from config import SCORING_RULES, SCORE_THRESHOLDS, NORMALIZATION_MAP
from utils.logger import logger

# -----------------------------
# WORD → NUMBER MAP
# -----------------------------
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30
}

# -----------------------------
# INTERNAL UTILS
# -----------------------------


def _clean_text(text: str) -> str:
    if not text:
        return ""
    return (
        text.strip()
        .lower()
        .replace("–", "-")
        .replace("—", "-")
        .replace("�", "-")
    )


def extract_number_from_words(text: str):
    for word, number in NUMBER_WORDS.items():
        if word in text:
            return number
    return None


# -----------------------------
# URGENCY NORMALIZATION (RAW + BUCKET)
# -----------------------------
def normalize_urgency(raw_value: str):
    cleaned = _clean_text(raw_value)

    # -----------------------------
    # SEMANTIC PHRASES
    # -----------------------------
    month_phrases = [
        "1 month", "one month", "within a month",
        "within 1 month", "next month"
    ]

    for phrase in month_phrases:
        if phrase in cleaned:
            logger.info(
                "Urgency inferred (phrase) | raw=%s | bucket=Within 1 month",
                raw_value
            )
            return raw_value, "Within 1 month"

    urgent_words = [
        "urgent", "asap", "immediate", "immediately",
        "right now", "unrgent", "quick", "fast"
    ]

    for word in urgent_words:
        if get_close_matches(cleaned, [word], cutoff=0.75):
            logger.info(
                "Urgency inferred (semantic) | raw=%s | bucket=Immediately",
                raw_value
            )
            return raw_value, "Immediately"

    low_urgency_words = [
        "later", "not urgent", "no rush",
        "just exploring", "someday"
    ]

    for word in low_urgency_words:
        if word in cleaned:
            logger.info(
                "Urgency inferred (semantic) | raw=%s | bucket=Just exploring",
                raw_value
            )
            return raw_value, "Just exploring"

    # -----------------------------
    # NUMERIC EXTRACTION
    # -----------------------------
    days = None

    match = re.search(r"(\d+)", cleaned)
    if match:
        days = int(match.group(1))

    if days is None:
        days = extract_number_from_words(cleaned)

    if days:
        if "week" in cleaned:
            days *= 7
        if "month" in cleaned:
            days *= 30

        raw_preserved = f"{days} days"

        if days <= 7:
            return raw_preserved, "Immediately"

        if days <= 30:
            return raw_preserved, "Within 1 month"

        return raw_preserved, "Just exploring"

    # -----------------------------
    # SAFE FALLBACK
    # -----------------------------
    logger.info(
        "Urgency fallback | raw=%s | bucket=Just exploring",
        raw_value
    )
    return raw_value, "Just exploring"

# -----------------------------
# GENERIC NORMALIZATION
# -----------------------------


def normalize_answer(key: str, raw_value: str):
    cleaned = _clean_text(raw_value)

    # -----------------------------
    # DIRECT MAP
    # -----------------------------
    direct_map = NORMALIZATION_MAP.get(key, {})
    if cleaned in direct_map:
        return raw_value, direct_map[cleaned]

    # -----------------------------
    # URGENCY HANDLING
    # -----------------------------
    if key == "urgency":
        # semantic fast words
        urgent_words = [
            "urgent", "asap", "immediate", "immediately",
            "right now", "unrgent", "quick", "fast"
        ]

        for word in urgent_words:
            if get_close_matches(cleaned, [word], cutoff=0.75):
                return raw_value, "Immediately"

        # numeric extraction
        days = None

        match = re.search(r"(\d+)", cleaned)
        if match:
            days = int(match.group(1))

        if days is None:
            days = extract_number_from_words(cleaned)

        if days:
            if "week" in cleaned:
                days *= 7
            if "month" in cleaned:
                days *= 30

            if days <= 7:
                return raw_value, "Immediately"

            if days <= 30:
                return raw_value, "Within 1 month"

            return raw_value, "Just exploring"

        return raw_value, "Just exploring"

    # -----------------------------
    # FUZZY MATCH
    # -----------------------------
    canonical_values = list(SCORING_RULES.get(key, {}).keys())
    canonical_cleaned = {_clean_text(v): v for v in canonical_values}

    matches = get_close_matches(
        cleaned, canonical_cleaned.keys(), n=1, cutoff=0.75)
    if matches:
        return raw_value, canonical_cleaned[matches[0]]

    return raw_value, raw_value

# -----------------------------
# SCORING ENGINE
# -----------------------------


def calculate_lead_score(answers):
    score = 0
    reason_parts = []

    logger.info("Starting lead score calculation")

    for ans in answers:
        key = ans.get("question_key")
        raw_value = ans.get("answer")

        if not key or not raw_value:
            logger.warning("Skipping invalid answer: %s", ans)
            continue

        if key not in SCORING_RULES:
            logger.warning("Unknown scoring key: %s", key)
            continue

        # ✅ NEW: get both raw + scoring bucket
        raw_value, scoring_value = normalize_answer(key, raw_value)

        weight = SCORING_RULES[key].get(scoring_value, 0)
        score += weight

        logger.info(
            "Answer processed | field=%s | raw=%s | scoring=%s | weight=%s",
            key, raw_value, scoring_value, weight
        )

        # -----------------------------
        # HUMAN-READABLE REASONS
        # -----------------------------
        if key == "business_sector" and weight >= 2:
            reason_parts.append(f"{scoring_value} business")

        elif key == "company_size" and weight >= 2:
            reason_parts.append(f"{scoring_value} employees")

        elif key == "urgency":
            if scoring_value == "Immediately":
                reason_parts.append("immediate requirement")
            elif scoring_value == "Within 1 month":
                reason_parts.append("near-term requirement")

    # -----------------------------
    # STATUS DECISION
    # -----------------------------
    if score >= SCORE_THRESHOLDS["HOT"]:
        status = "HOT"
    elif score >= SCORE_THRESHOLDS["WARM"]:
        status = "WARM"
    else:
        status = "COLD"

    reason = ", ".join(
        reason_parts) if reason_parts else "Low engagement signals"

    logger.info(
        "Lead scoring completed | score=%s | status=%s | reason=%s",
        score, status, reason
    )

    return status, score, reason
