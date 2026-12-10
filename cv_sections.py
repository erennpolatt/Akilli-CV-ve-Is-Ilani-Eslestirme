"""CV metnini meslekten bağımsız bilgi bölümlerine ayırır."""

import re
import unicodedata


SECTION_HEADERS = {
    "summary": (
        "hakkımda", "profil", "kariyer hedefi",
        "profesyonel özet", "kişisel profil",
        "mesleki profil", "kariyer özeti",
        "summary", "about me", "profile",
        "career objective", "professional summary",
        "personal profile", "career summary",
    ),
    "education": (
        "eğitim", "eğitim bilgileri", "öğrenim",
        "akademik geçmiş", "öğrenim bilgileri",
        "eğitim geçmişi", "akademik eğitim",
        "education", "academic background",
        "educational background", "education history",
    ),
    "experience": (
        "deneyim", "iş deneyimi", "iş deneyimleri",
        "mesleki deneyim", "çalışma geçmişi",
        "profesyonel deneyim", "iş tecrübesi",
        "mesleki geçmiş", "kariyer geçmişi",
        "experience", "work experience",
        "professional experience", "employment history",
        "professional background", "work history",
    ),
    "internships": (
        "staj", "stajlar", "staj deneyimi",
        "staj deneyimleri", "staj bilgileri",
        "internships", "internship experience",
        "internship history",
    ),
    "skills": (
        "beceriler", "yetkinlikler", "yetenekler",
        "teknik beceriler", "mesleki beceriler",
        "kişisel beceriler", "uzmanlık alanları",
        "bilgi ve beceriler", "temel yetkinlikler",
        "sosyal beceriler", "teknik yetkinlikler",
        "skills", "technical skills", "competencies",
        "core competencies", "soft skills",
        "hard skills", "professional skills",
    ),
    "languages": (
        "yabancı dil", "yabancı diller", "diller",
        "dil becerileri", "dil bilgisi",
        "dil yeterlilikleri", "languages",
        "language skills", "foreign languages",
        "language proficiency",
    ),
    "certificates": (
        "sertifikalar", "sertifikalarım", "kurslar",
        "eğitimler ve sertifikalar",
        "kurs ve sertifikalar",
        "sertifikalar ve belgeler",
        "sertifika ve eğitimler",
        "mesleki sertifikalar", "alınan eğitimler",
        "certificates", "certifications",
        "training", "professional certifications",
        "courses and certificates",
    ),
    "qualifications": (
        "mesleki yeterlilikler",
        "mesleki yeterlilik belgeleri",
        "ruhsatlar", "lisanslar",
        "uzmanlıklar", "mesleki belgeler",
        "mesleki lisanslar",
        "qualifications", "licenses",
        "professional licenses",
        "professional qualifications",
    ),
    "projects": (
        "projeler", "akademik projeler",
        "kişisel projeler", "mesleki projeler",
        "tamamlanan projeler",
        "projects", "personal projects",
        "academic projects", "professional projects",
    ),
    "volunteering": (
        "gönüllülük", "gönüllülük çalışmaları",
        "sosyal sorumluluk", "gönüllü faaliyetler",
        "volunteering", "volunteer experience",
        "volunteer work", "community service",
    ),
    "achievements": (
        "başarılar", "ödüller",
        "başarılar ve ödüller",
        "akademik başarılar", "mesleki başarılar",
        "achievements", "awards",
        "honors and awards",
    ),
    "publications": (
        "yayınlar", "araştırmalar",
        "akademik yayınlar", "bilimsel yayınlar",
        "publications", "research",
        "research publications",
        "academic publications",
    ),
    "references": (
        "referanslar", "mesleki referanslar",
        "akademik referanslar", "references",
        "professional references",
        "academic references",
    ),
    "contact": (
        "iletişim bilgileri", "kişisel bilgiler",
        "contact information", "contact details",
        "personal information", "personal details",
    ),
    "interests": (
        "hobiler", "ilgi alanları",
        "kişisel ilgi alanları",
        "interests", "hobbies",
        "personal interests", "hobbies and interests",
    ),
    "other": (
        "diğer bilgiler", "ek bilgiler",
        "additional information", "other",
        "other information",
    ),
}

def normalize_heading(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("İ", "i").replace("I", "ı")
    text = text.casefold().replace("ı", "i")
    text = re.sub(r"\s+", " ", text)

    text = text.strip(" \t:–—-#•*|[]()_")
    text = re.sub(r"^\d{1,2}[.)]\s+", "", text)
    text = text.strip(" \t:–—-#•*|[]()_")

    words = text.split()

    if len(words) >= 3 and all(
        len(word) == 1 and word.isalpha()
        for word in words
    ):
        text = "".join(words)

    return text

HEADER_LOOKUP = {
    normalize_heading(header): section
    for section, headers in SECTION_HEADERS.items()
    for header in headers
}


def is_contact_information(line: str) -> bool:
    normalized = normalize_heading(line)

    if re.fullmatch(
        r"(?:(?:e-posta|eposta|email|e-mail)\s*:\s*)?"
        r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
        normalized,
    ):
        return True

    if re.match(
        r"^(telefon|phone|mobile|cep telefonu|tel)\s*:",
        normalized,
    ):
        digits = re.sub(r"\D", "", line)

        if 10 <= len(digits) <= 15:
            return True

    return False


def has_contact_context(lines: list[str]) -> bool:
    for line in lines[:3]:
        normalized = normalize_heading(line)

        if normalized in HEADER_LOOKUP:
            break

        if is_contact_information(line):
            return True

    return False


def is_education_information(line: str) -> bool:
    normalized = normalize_heading(line)

    institution = re.search(
        r"\b(?:üniversite(?:si)?|university|college|"
        r"fakülte(?:si)?|faculty|yüksekokul(?:u)?)\b",
        normalized,
    )

    degree = re.search(
        r"\b(?:ön lisans|lisans|yüksek lisans|doktora|"
        r"bachelor(?:'s)?|master(?:'s)?|phd|"
        r"associate degree|doctorate)\b",
        normalized,
    )

    return bool(institution and degree)


def split_cv_sections(cv_text: str) -> dict[str, list[str]]:
    if not isinstance(cv_text, str):
        raise TypeError("CV metni string türünde olmalıdır.")

    sections = {
        section: []
        for section in SECTION_HEADERS
    }

    current_section = "other"

    lines = [
        line.strip()
        for line in cv_text.splitlines()
        if line.strip()
    ]

    for index, line in enumerate(lines):
        if re.match(r"^(?:[•●▪◦‣∙]|[-–—*]\s+)", line):
            sections[current_section].append(line)
            continue

        normalized_line = normalize_heading(line)

        if normalized_line in ("iletişim", "iletisim", "contact"):
            if has_contact_context(lines[index + 1:index + 4]):
                current_section = "contact"
                continue

        if normalized_line in HEADER_LOOKUP:
            current_section = HEADER_LOOKUP[normalized_line]
            continue

        if current_section == "other":
            if is_contact_information(line):
                sections["contact"].append(line)
                continue

            if is_education_information(line):
                sections["education"].append(line)
                continue

        if ":" in line:
            heading, content = line.split(":", 1)
            normalized_heading = normalize_heading(heading)

            if normalized_heading in HEADER_LOOKUP:
                current_section = HEADER_LOOKUP[normalized_heading]

                if content.strip():
                    sections[current_section].append(
                        content.strip()
                    )

                continue

        sections[current_section].append(line)

    return sections