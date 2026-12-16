from functools import lru_cache
import re
from cv_sections import split_cv_sections
from skill_analyzer import normalize_skill, is_uncertain_skill, ALIAS_LOOKUP, skill_focus_phrases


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
    seen = set()
    for section in ("skills", "experience", "internships", "projects", "summary", "volunteering", "other", "education", "certificates", "qualifications"):
        for line in sections.get(section, []):
            for part in re.split(r"[;!?]+|(?<=\.)\s+|\b(?:ancak|fakat|ama|but|however)\b", line, flags=re.I):
                part = part.strip()
                normalized = normalize_skill(part)
                if not part or is_uncertain_skill(part) or re.search(r"\b(?:not|never|without|will|planning\s+to|seeking|required|requirements?|no|yok|yoktur|kullanmadim|yapmadim|bilmiyorum|bilmem|öğreneceğim|öğrenecegim|kullanacağim|planliyorum|istiyorum|değilim|şarti|aranan|aranmaktadir|gereklidir)\b", normalized):
                    continue
                if re.search(r"https?://|\S@\S", part):
                    continue
                if part not in seen:
                    seen.add(part)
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


DISTINCT_SKILL_PAIRS = {
    frozenset((canonical_skill(a), canonical_skill(b)))
    for a, b in (
        ("Hasta bakımı", "Hasta teşhisi"),
        ("Genel muhasebe", "Finansal denetim"),
        ("Grafik tasarım", "Web tasarımı"),
        ("Veri analizi", "Veri mühendisliği"),
        ("Müşteri hizmetleri", "Satış yönetimi"),
        ("İlk yardım", "Cerrahi müdahale"),
        ("HTML", "CSS"),
        ("Java", "JavaScript"),
        ("Excel", "Power BI"),
        ("AutoCAD", "Revit"),
    )
}


def semantic_skill_analysis(cv_text, requirements, threshold=0.75, *, lines=None):
    sentences = evidence_lines(cv_text) if lines is None else lines
    requirements = list(dict.fromkeys(skill.strip() for skill in requirements if skill.strip()))
    candidates = []
    for sentence in sentences:
        candidates.append((sentence, sentence))
        candidates.extend((phrase, sentence) for phrase in skill_focus_phrases(sentence))
    evidence = {}
    for text, sentence in candidates:
        evidence.setdefault(text, sentence)
    texts = list(evidence)
    canonical_texts = {text: canonical_skill(text) for text in texts}
    equivalent_index = {}
    for text, key in canonical_texts.items():
        equivalent_index.setdefault(key, text)
    results = []
    pending = []
    for skill in requirements:
        key = canonical_skill(skill)
        equivalent = equivalent_index.get(key)
        if equivalent is not None:
            results.append({"beceri": skill, "benzerlik": None, "ilgili_cv_metni": evidence[equivalent], "analiz_edilen_ifade": equivalent, "durum": "Olasi eslesme", "kanit_turu": "Es anlamli ifade", "inceleme_gerekli": True})
            continue
        eligible = [text for text in texts if frozenset((canonical_texts[text], key)) not in DISTINCT_SKILL_PAIRS]
        if eligible:
            pending.append((skill, eligible))
        else:
            results.append({"beceri": skill, "benzerlik": None, "ilgili_cv_metni": None, "analiz_edilen_ifade": None, "durum": "Yetersiz kanit", "kanit_turu": "Farkli beceri" if texts else "Kanit yok", "inceleme_gerekli": False})
    if pending:
        batch = list(dict.fromkeys([text for _, eligible in pending for text in eligible] + [skill for skill, _ in pending]))
        embeddings = get_model().encode(batch, normalize_embeddings=True)
        indices = {text: index for index, text in enumerate(batch)}
        for skill, eligible in pending:
            scores = embeddings[[indices[text] for text in eligible]] @ embeddings[indices[skill]]
            best_index = int(scores.argmax())
            score = float(scores[best_index])
            best = eligible[best_index]
            results.append({"beceri": skill, "benzerlik": round(score, 4), "ilgili_cv_metni": evidence[best], "analiz_edilen_ifade": best, "durum": "Olasi eslesme" if score >= threshold else "Yetersiz kanit", "kanit_turu": "Anlamsal benzerlik", "inceleme_gerekli": score >= threshold})
    return sorted(results, key=lambda item: item["benzerlik"] if item["benzerlik"] is not None else (1.0 if item["durum"] == "Olasi eslesme" else -2.0), reverse=True)
