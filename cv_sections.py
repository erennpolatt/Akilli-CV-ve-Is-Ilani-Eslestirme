"""CV metnini meslekten bağımsız bilgi bölümlerine ayırır."""

import re
import unicodedata


SECTION_HEADERS = {
    "summary": (
        "hakkımda", "profil", "kariyer hedefi",
        "profesyonel özet", "kişisel profil",
        "summary", "about me", "profile",
    ),
    "education": (
        "eğitim", "eğitim bilgileri", "öğrenim",
        "akademik geçmiş", "öğrenim bilgileri",
        "education", "academic background",
    ),
    "experience": (
        "deneyim", "iş deneyimi", "iş deneyimleri",
        "mesleki deneyim", "çalışma geçmişi",
        "profesyonel deneyim", "iş tecrübesi",
        "experience", "work experience",
        "professional experience",
    ),
    "internships": (
        "staj", "stajlar", "staj deneyimi",
        "staj deneyimleri", "internships",
    ),
    "skills": (
        "beceriler", "yetkinlikler", "yetenekler",
        "teknik beceriler", "mesleki beceriler",
        "kişisel beceriler", "uzmanlık alanları",
        "bilgi ve beceriler", "skills",
        "technical skills", "competencies",
    ),
    "languages": (
        "yabancı dil", "yabancı diller", "diller",
        "dil becerileri", "languages",
        "language skills",
    ),
    "certificates": (
        "sertifikalar", "sertifikalarım", "kurslar",
        "eğitimler ve sertifikalar",
        "kurs ve sertifikalar",
        "sertifikalar ve belgeler",
        "sertifika ve eğitimler",
        "certificates", "certifications",
        "training",
    ),
    "qualifications": (
        "mesleki yeterlilikler",
        "mesleki yeterlilik belgeleri",
        "ruhsatlar", "lisanslar",
        "uzmanlıklar", "mesleki belgeler",
        "qualifications", "licenses",
    ),
    "projects": (
        "projeler", "akademik projeler",
        "kişisel projeler", "mesleki projeler",
        "projects", "personal projects",
    ),
    "volunteering": (
        "gönüllülük", "gönüllülük çalışmaları",
        "sosyal sorumluluk", "volunteering",
    ),
    "activities": (
        "öğrenci toplulukları", "kulüp faaliyetleri", "topluluk faaliyetleri",
        "extracurricular activities", "student clubs",
    ),
    "achievements": (
        "başarılar", "ödüller",
        "başarılar ve ödüller",
        "achievements", "awards",
    ),
    "publications": (
        "yayınlar", "araştırmalar",
        "akademik yayınlar", "publications",
        "research",
    ),
    "references": (
        "referanslar", "references",
    ),
    "contact": (
    "iletişim bilgileri",
    "kişisel bilgiler",
    "contact information",
),
    "interests": (
        "hobiler", "ilgi alanları",
        "interests", "hobbies",
    ),
    "other": (
        "diğer bilgiler", "ek bilgiler",
        "additional information", "other",
    ),
}


EXTRA_HEADERS = {
    "summary": ("career objective",),
    "education": ("eğitim geçmişi",),
    "experience": ("employment history", "professional background"),
    "internships": ("internship experience",),
    "skills": ("core competencies", "soft skills"),
    "languages": ("foreign languages",),
    "certificates": ("professional certifications",),
    "qualifications": ("professional licenses",),
    "projects": ("academic projects",),
    "volunteering": ("volunteer experience",),
    "achievements": ("honors and awards",),
    "publications": ("research publications",),
    "references": ("professional references",),
    "interests": ("personal interests",),
    "contact": ("iletişim", "contact"),
}

for section, headers in EXTRA_HEADERS.items():
    SECTION_HEADERS[section] += headers


def normalize_heading(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("İ", "i").casefold().replace("ı", "i")
    text = re.sub(r"^\s*\d+[.)]\s*", "", text)
    text = re.sub(r"\s+", " ", text).strip(" \t:–—-#•*[]|_")
    if len(text.split()) > 1 and all(len(word) == 1 for word in text.split()):
        text = text.replace(" ", "")
    return text


def heading_key(text):
    normalized = normalize_heading(text)
    return "".join(char for char in unicodedata.normalize("NFD", normalized) if not unicodedata.combining(char))


HEADER_LOOKUP = {
    key: section
    for section, headers in SECTION_HEADERS.items()
    for header in headers
    for key in (normalize_heading(header), heading_key(header))
}


def is_email_address(value):
    if any(char.isspace() for char in value) or value.count("@") != 1:
        return False
    local, domain = value.split("@", 1)
    before_dot, dot, suffix = domain.rpartition(".")
    return bool(local and before_dot and dot and suffix)


def is_contact_information(line):
    prefix = re.match(r"^(?:e[- ]?posta|email|e-mail)\s*+:\s*+", line, re.I)
    if is_email_address(line) or (prefix and is_email_address(line[prefix.end():])):
        return True
    phone = re.fullmatch(r"(?:telefon|phone|tel|mobile|cep)\s*+:\s*+([+\d ()-]+)", line, re.I)
    return bool(phone and 10 <= len(re.sub(r"\D", "", phone.group(1))) <= 15)


def has_contact_context(lines, index):
    for line in lines[index + 1:index + 4]:
        if is_contact_information(line):
            return True
        if heading_key(line) in HEADER_LOOKUP:
            break
    return False


def is_education_information(line):
    text = normalize_heading(line)
    institution = re.search(r"\b(?:üniversitesi|university|college|enstitüsü|lisesi)\b", text)
    degree = re.search(r"\b(?:lisans|doktora|bachelor(?:['’]s)? degree|master(?:['’]s)? degree|ph\.d\.|associate degree)\b", text)
    uncertain = re.search(r"\b(?:hedefliyorum|planliyorum|düşünüyorum|yapmadim|yönetimi|planning)\b", text)
    return bool(institution and degree and not uncertain)


def split_cv_sections(cv_text: str) -> dict[str, list[str]]:
    if not isinstance(cv_text, str):
        raise TypeError("CV metni string türünde olmalıdır.")
    sections = {section: [] for section in SECTION_HEADERS}
    current_section = "other"
    lines = [line.strip() for line in cv_text.splitlines() if line.strip()]
    activity_sections = {"projects", "volunteering", "activities", "achievements", "publications"}
    for index, line in enumerate(lines):
        if re.match(r"^[•●▪◦‣∙*-]\s+", line):
            sections[current_section].append(line)
            continue
        normalized = heading_key(line)
        target = HEADER_LOOKUP.get(normalized)
        if target and not (normalized in {"iletisim", "contact"} and not has_contact_context(lines, index)):
            current_section = target
            continue
        if ":" in line:
            heading, content = line.split(":", 1)
            key = heading_key(heading)
            target = HEADER_LOOKUP.get(key)
            if current_section in activity_sections and key in {"beceriler", "skills"}:
                target = None
            if target and (key not in {"iletisim", "contact"} or is_contact_information(content.strip()) or has_contact_context(lines, index)):
                current_section = target
                if content.strip():
                    sections[current_section].append(content.strip())
                continue
        if current_section == "other" and is_contact_information(line):
            sections["contact"].append(line)
        elif current_section == "other" and is_education_information(line):
            sections["education"].append(line)
        else:
            sections[current_section].append(line)
    return sections


def split_spaced_separators(text, separators):
    parts = []
    start = 0
    index = 0
    while index < len(text):
        char = text[index]
        if char in separators:
            parts.append(text[start:index])
            start = index + 1
        elif char in '-–—' and index > start and index + 1 < len(text) and text[index - 1].isspace() and text[index + 1].isspace():
            left = index - 1
            while left > start and text[left - 1].isspace():
                left -= 1
            right = index + 1
            while right < len(text) and text[right].isspace():
                right += 1
            parts.append(text[start:left])
            start = right
            index = right
            continue
        index += 1
    parts.append(text[start:])
    return parts
