import math
import re
from collections import Counter


def normalize_text(text):
    text = text or ""
    text = text.replace("\u2022", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def sentence_chunks(text):
    return [chunk.strip() for chunk in re.split(r"[.!?\n]", text or "") if chunk.strip()]


def tokenize(text):
    normalized = normalize_text(text).lower()
    return re.findall(r"[a-z0-9.+#-]+", normalized)


def unique_tokens(text):
    return set(tokenize(text))


def safe_ratio(numerator, denominator):
    if not denominator:
        return 0.0
    return numerator / denominator


def clamp(value, lower=0, upper=100):
    return max(lower, min(upper, value))


def count_action_verbs(text):
    verbs = {
        "built",
        "developed",
        "designed",
        "implemented",
        "optimized",
        "led",
        "launched",
        "delivered",
        "improved",
        "created",
        "engineered",
        "automated",
        "integrated",
        "collaborated",
        "analyzed",
    }
    counts = Counter(tokenize(text))
    return sum(counts[verb] for verb in verbs)


def estimate_readability(text):
    words = tokenize(text)
    sentences = max(1, len(sentence_chunks(text)))
    average = len(words) / sentences
    score = 100 - abs(18 - average) * 3
    return clamp(score)


def cosine_keyword_overlap(resume_tokens, jd_tokens):
    all_tokens = list(resume_tokens | jd_tokens)
    if not all_tokens:
        return 0.0
    resume_vector = [1 if token in resume_tokens else 0 for token in all_tokens]
    jd_vector = [1 if token in jd_tokens else 0 for token in all_tokens]
    dot_product = sum(a * b for a, b in zip(resume_vector, jd_vector))
    resume_mag = math.sqrt(sum(value * value for value in resume_vector))
    jd_mag = math.sqrt(sum(value * value for value in jd_vector))
    if not resume_mag or not jd_mag:
        return 0.0
    return dot_product / (resume_mag * jd_mag)