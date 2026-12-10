from functools import lru_cache
import re
from cv_sections import split_cv_sections
from skill_analyzer import normalize_skill, is_uncertain_skill, ALIAS_LOOKUP


@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")


def calculate_similarity(text1, text2):
    embeddings = get_model().encode([text1, text2], normalize_embeddings=True)
    return round(float(embeddings[0] @ embeddings[1]), 4)


def evidence_lines(cv_text):
    sections = split_cv_sections(cv_text)
    lines = []
    for section in ("skills", "experience", "internships", "projects", "summary", "volunteering", "other", "education", "certificates", "qualifications"):
        for line in sections.get(section, []):
            for part in re.split(r"[;!?]+|(?<=\.)\s+|\b(?:ancak|fakat|ama|but|however)\b", line, flags=re.I):
                part = part.strip()
                normalized = normalize_skill(part)
                if not part or is_uncertain_skill(part) or re.search(r"\b(?:not|never|without|will|planning|seeking|required|requirements?|no|yok|yoktur|kullanmadim|yapmadim|bilmiyorum|bilmem|öğreneceğim|öğrenecegim|kullanacağim|planliyorum|istiyorum|değilim|şarti|aranan|aranmaktadir|gereklidir)\b", normalized):
                    continue
                if re.search(r"https?://|\S+@\S+", part):
                    continue
                if part not in lines:
                    lines.append(part)
    return lines


def exact_skill_evidence(lines, skill):
    key = normalize_skill(skill)
    if not key:
        return None
    pattern = r"(?<![\w+#])" + re.escape(key) + r"(?![\w+#])"
    return next((line for line in lines if re.search(pattern, normalize_skill(line))), None)


def canonical_skill(skill):
    key = normalize_skill(skill)
    return normalize_skill(ALIAS_LOOKUP.get(key, skill))


def semantic_skill_analysis(cv_text, requirements, threshold=0.75, *, lines=None):
    sentences = evidence_lines(cv_text) if lines is None else lines
    requirements = list(dict.fromkeys(skill.strip() for skill in requirements if skill.strip()))
    if not requirements:
        return []
    if not sentences:
        return [{"beceri": skill, "benzerlik": None, "ilgili_cv_metni": None, "durum": "Yetersiz kanit"} for skill in requirements]
    model = get_model()
    cv_embeddings = model.encode(sentences, normalize_embeddings=True)
    skill_embeddings = model.encode(requirements, normalize_embeddings=True)
    similarities = skill_embeddings @ cv_embeddings.T
    results = []
    for index, skill in enumerate(requirements):
        best_index = int(similarities[index].argmax())
        score = float(similarities[index][best_index])
        results.append({"beceri": skill, "benzerlik": round(score, 4), "ilgili_cv_metni": sentences[best_index], "durum": "Olasi eslesme" if score >= threshold else "Yetersiz kanit"})
    return sorted(results, key=lambda item: item["benzerlik"], reverse=True)
