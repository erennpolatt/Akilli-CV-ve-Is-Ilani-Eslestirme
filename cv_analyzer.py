import re
import unicodedata

from experience_analyzer import (
    detect_experience,
    extract_experience_records,
    summarize_experience,
)
from semantic_analyzer import (semantic_skill_analysis, evidence_lines, exact_skill_evidence, canonical_skill)
from cv_sections import split_cv_sections
from cv_reader import read_cv
from education_analyzer import (
    detect_education,
    extract_education_records,
)
from skill_analyzer import enrich_skill_profile
from language_analyzer import detect_languages, extract_language_records
from certificate_analyzer import detect_certificates, extract_certificate_records

from activity_analyzer import extract_activity_records
from privacy_analyzer import mask_personal_data, safe_file_name

def clean_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("İ", "i").replace("I", "i")
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()

def detect_skills(cv_text, skills):
    lines = evidence_lines(cv_text)
    return list(dict.fromkeys(skill for skill in skills if exact_skill_evidence(lines, skill)))


def hybrid_skill_analysis(cv_text, required_skills, *, profile=None):
    lines = evidence_lines(cv_text)
    if profile is None:
        profile = enrich_skill_profile(cv_text)
    line_set = set(lines)
    alias_index = {}
    for record in profile:
        key = canonical_skill(record["beceri"])
        for line in record["kanitlar"]:
            if line in line_set:
                alias_index.setdefault(key, line)
                break
    results = []
    remaining = []
    seen = set()
    for skill in required_skills:
        key = clean_text(skill)
        if not key or key in seen:
            continue
        seen.add(key)
        evidence = exact_skill_evidence(lines, skill)
        if evidence:
            results.append({"beceri": skill, "durum": "Birebir eslesme", "yontem": "Kelime analizi", "benzerlik": None, "ilgili_cv_metni": evidence})
            continue
        alias_evidence = alias_index.get(canonical_skill(skill))
        if alias_evidence:
            results.append({"beceri": skill, "durum": "Olasi eslesme", "yontem": "Beceri profili", "benzerlik": None, "ilgili_cv_metni": alias_evidence})
        else:
            remaining.append(skill)
    for result in semantic_skill_analysis(cv_text, remaining, lines=lines):
        result["yontem"] = "Anlamsal analiz"
        results.append(result)
    return results


def analyze_cv(file_name, file_data, required_skills):
    cv_text = mask_personal_data(read_cv(file_name, file_data))

    if not cv_text.strip():
        raise ValueError("CV içerisinden okunabilir metin çıkarılamadı.")

    sections = split_cv_sections(cv_text)

    education = detect_education(cv_text)
    education_records = extract_education_records(cv_text)
    experience = detect_experience(cv_text)
    experience_records = extract_experience_records(cv_text)
    experience_summary = summarize_experience(experience_records)
    languages = detect_languages(cv_text)
    language_records = extract_language_records(cv_text)
    certificates = detect_certificates(cv_text)
    certificate_records = extract_certificate_records(cv_text)
    activity_records = extract_activity_records(cv_text)
    skill_profile = enrich_skill_profile(cv_text)

    skill_results = hybrid_skill_analysis(
        cv_text, required_skills, profile=skill_profile
    )

    exact_skills = [
        item["beceri"] for item in skill_results
        if item["durum"] == "Birebir eslesme"
    ]

    possible_skills = [
        item["beceri"] for item in skill_results
        if item["durum"] == "Olasi eslesme"
    ]

    missing_skills = [
        item["beceri"] for item in skill_results
        if item["durum"] == "Yetersiz kanit"
    ]

    return {
        "dosya_adi": safe_file_name(file_name),
        "cv_metni": cv_text,
        "bolumler": sections,
        "egitim": education,
        "egitim_detaylari": education_records,
        "deneyim": experience,
        "deneyim_detaylari": experience_records,
        "deneyim_ozeti": experience_summary,
        "yabanci_diller": languages,
        "yabanci_dil_detaylari": language_records,
        "sertifikalar": certificates,
        "sertifika_detaylari": certificate_records,
        "faaliyet_detaylari": activity_records,
        "beceri_profili": skill_profile,
        "toplam_profil_becerisi": len(skill_profile),
        "tespit_edilen_beceriler": exact_skills,
        "olasi_beceriler": possible_skills,
        "eksik_beceriler": missing_skills,
        "anlamsal_analiz": skill_results,
        "toplam_tespit_edilen_beceri": len(exact_skills)
    }
if __name__ == "__main__":
    cv_text = "Python, SQL, Excel, AutoCAD ve JavaScript biliyorum."

    skills = [
        "Python", "SQL", "Excel", "Power BI",
        "AutoCAD", "Revit", "Java", "JavaScript",
        "Muhasebe", "Photoshop"
    ]

    detected = detect_skills(cv_text, skills)

    print("Tespit edilen beceriler:", detected)
    print("Toplam beceri sayisi:", len(detected))

