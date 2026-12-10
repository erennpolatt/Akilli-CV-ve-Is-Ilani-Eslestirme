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

def clean_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("İ", "i").replace("I", "i")
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()

def detect_skills(cv_text, skills):
    lines = evidence_lines(cv_text)
    return list(dict.fromkeys(skill for skill in skills if exact_skill_evidence(lines, skill)))


def detect_languages(cv_text):
    languages = [
        "İngilizce", "Almanca", "Fransızca",
        "İspanyolca", "İtalyanca", "Rusça",
        "Arapça", "Çince", "Japonca",
        "Korece", "Portekizce", "Felemenkçe",
        "Türkçe", "Farsça", "Yunanca"
    ]

    level_pattern = (
        r"\b(a1|a2|b1|b2|c1|c2|"
        r"başlangıç|temel|orta|ileri|"
        r"akıcı|ana dil|anadil)\b"
    )

    results = []

    for line in cv_text.splitlines():
        text = clean_text(line)

        for language in languages:
            pattern = (
                r"(?<!\w)"
                + re.escape(clean_text(language))
                + r"(?!\w)"
            )

            if re.search(pattern, text):
                level = re.search(level_pattern, text)

                result = {
                    "dil": language,
                    "seviye": (
                        level.group(1).upper()
                        if level
                        else "Belirtilmemiş"
                    )
                }

                if result not in results:
                    results.append(result)

    return results

def detect_certificates(cv_text):
    certificates = []
    in_section = False

    headers = [
        "sertifikalar", "sertifikalarım",
        "kurslar", "eğitimler ve sertifikalar",
        "sertifika ve eğitimler",
        "mesleki yeterlilik belgeleri",
        "sertifikalar ve belgeler",
        "kurs ve sertifikalar",
        "mesleki eğitimler", "belgeler"
    ]

    stop_headers = [
        "eğitim", "eğitim bilgileri",
        "iş deneyimi", "iş deneyimleri",
        "deneyim", "beceriler",
        "teknik beceriler", "yetkinlikler",
        "yabancı diller", "yabancı dil",
        "projeler", "referanslar",
        "hakkımda", "iletişim",
        "kişisel bilgiler", "hobiler",
        "ilgi alanları", "ek bilgiler",
        "açıklamalar", "notlar"
    ]

    keywords = [
        "sertifika", "katılım belgesi",
        "mesleki yeterlilik",
        "başarı belgesi", "eğitim belgesi"
    ]

    ignored_phrases = [
        "temsili cv",
        "örnek cv",
        "test için",
        "test amacıyla",
        "özgeçmiş örneği",
        "tüm hakları saklıdır"
    ]

    for line in cv_text.splitlines():
        line = line.strip()

        if not line:
            continue

        normalized = clean_text(line).rstrip(":").strip()

        if normalized in headers:
            in_section = True
            continue

        if normalized in stop_headers:
            in_section = False
            continue

        if any(
            phrase in normalized
            for phrase in ignored_phrases
        ):
            continue

        if in_section or any(
            keyword in normalized
            for keyword in keywords
        ):
            if line not in certificates:
                certificates.append(line)

    return certificates

def hybrid_skill_analysis(cv_text, required_skills):
    lines = evidence_lines(cv_text)
    profile = enrich_skill_profile(cv_text)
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
        alias_evidence = next((line for record in profile if canonical_skill(record["beceri"]) == canonical_skill(skill) for line in record["kanitlar"] if line in lines), None)
        if alias_evidence:
            results.append({"beceri": skill, "durum": "Olasi eslesme", "yontem": "Beceri profili", "benzerlik": None, "ilgili_cv_metni": alias_evidence})
        else:
            remaining.append(skill)
    for result in semantic_skill_analysis(cv_text, remaining, lines=lines):
        result["yontem"] = "Anlamsal analiz"
        results.append(result)
    return results


def analyze_cv(file_name, file_data, required_skills):
    cv_text = read_cv(file_name, file_data)

    if not cv_text.strip():
        raise ValueError("CV içerisinden okunabilir metin çıkarılamadı.")

    sections = split_cv_sections(cv_text)

    education = detect_education(cv_text)
    education_records = extract_education_records(cv_text)
    experience = detect_experience(cv_text)
    experience_records = extract_experience_records(cv_text)
    experience_summary = summarize_experience(experience_records)
    languages = detect_languages(cv_text)
    certificates = detect_certificates(cv_text)
    skill_profile = enrich_skill_profile(cv_text)

    skill_results = hybrid_skill_analysis(
        cv_text, required_skills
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
        "dosya_adi": file_name,
        "cv_metni": cv_text,
        "bolumler": sections,
        "egitim": education,
        "egitim_detaylari": education_records,
        "deneyim": experience,
        "deneyim_detaylari": experience_records,
        "deneyim_ozeti": experience_summary,
        "yabanci_diller": languages,
        "sertifikalar": certificates,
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

