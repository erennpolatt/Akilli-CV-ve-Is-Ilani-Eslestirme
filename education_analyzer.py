import re
from cv_sections import split_spaced_separators
import unicodedata


def clean_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("İ", "i").replace("I", "i")
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def detect_education(cv_text):
    education_patterns = {
        "Doktora": (
            r"(?<!\w)(?:doktora|doctorate|"
            r"ph\.?d\.?)(?!\w)"
        ),
        "Yüksek Lisans": (
            r"(?<!\w)(?:yüksek lisans|"
            r"master(?:['’]s)?(?: degree)?|"
            r"m\.?sc\.?|m\.?a\.?|mba)(?!\w)"
        ),
        "Ön Lisans": (
            r"(?<!\w)(?:ön lisans|önlisans|"
            r"associate(?:['’]s)? degree)(?!\w)"
        ),
        "Lisans": (
            r"(?<!\w)(?:lisans|"
            r"bachelor(?:['’]s)?(?: degree)?|"
            r"b\.?sc\.?|b\.?a\.?)(?!\w)"
        ),
        "Lise": (
            r"(?<!\w)(?:lise|high school"
            r"(?: diploma)?)(?!\w)"
        ),
    }

    exclusion_patterns = [
        r"\byapmayı\s+(?:düşünüyorum|planlıyorum|hedefliyorum)\b",
        r"\byapmadım\b",
        r"\bmezun\s+değilim\b",
        r"\bplan(?:ning)?\s+to\s+pursue\b",
        r"\bdo\s+not\s+have\b",
        r"\bdon['’]t\s+have\b",
        r"\bmaster\s+of\s+ceremonies\b",
        r"\blisans\s+yönetimi\b",
        r"\blisans\s+anahtarı\b",
        r"\bsoftware\s+licen[cs]e\b",
    ]

    detected = set()

    for raw_line in cv_text.splitlines():
        text = clean_text(raw_line)

        statements = re.split(
            r"[,;!?]+|"
            r"(?<=\.)\s+|"
            r"\b(?:ve|ancak|ama|fakat|and|but|however)\b",
            text,
        )

        for statement in statements:
            statement = statement.strip()

            if not statement:
                continue

            if any(
                re.search(pattern, statement)
                for pattern in exclusion_patterns
            ):
                continue

            for level, pattern in education_patterns.items():
                if re.search(pattern, statement):
                    detected.add(level)
                    statement = re.sub(
                        pattern, " ", statement
                    )

    return [
        level for level in education_patterns
        if level in detected
    ]

def detect_institutions(cv_text):
    institutions = []
    seen = set()

    institution_pattern = (
        r"\b(?:üniversite(?:si)?|university|"
        r"lise(?:si)?|high school|college|"
        r"enstitü(?:sü)?|institute|"
        r"akademi(?:si)?|academy|"
        r"yüksekokul(?:u)?|school|"
        r"fakülte(?:si)?|faculty)\b"
    )

    turkish_suffix_pattern = (
        r"\b(?:üniversitesi|üniversite|"
        r"lisesi|lise|enstitüsü|"
        r"akademisi|yüksekokulu|"
        r"fakültesi)\b"
    )

    english_boundary_pattern = (
        r"\s+(?:"
        r"bachelor(?:['’]s)?|"
        r"master(?:['’]s)?|"
        r"associate degree|"
        r"doctorate|ph\.?d\.?|mba|"
        r"b\.?sc\.?|m\.?sc\.?|"
        r"b\.?a\.?|m\.?a\.?"
        r")(?!\w)"
        r"|\s*\(?\b(?:19|20)\d{2}\b"
    )

    for raw_line in cv_text.splitlines():
        line = raw_line.strip()

        if not line:
            continue

        parts = split_spaced_separators(line, "|;")

        for part in parts:
            candidate = part.strip(" \t•*-")

            if not candidate:
                continue

            normalized = clean_text(candidate)

            if not re.search(
                institution_pattern,
                normalized,
            ):
                continue

            suffix_match = re.search(
                turkish_suffix_pattern,
                candidate,
                flags=re.IGNORECASE,
            )

            if suffix_match:
                candidate = candidate[:suffix_match.end()].strip()

            else:
                boundary_match = re.search(
                    english_boundary_pattern,
                    candidate,
                    flags=re.IGNORECASE,
                )

                if boundary_match:
                    candidate = candidate[:boundary_match.start()]

            candidate = candidate.strip(" \t,;:()-–—")
            normalized = clean_text(candidate)

            if normalized and normalized not in seen:
                seen.add(normalized)
                institutions.append(candidate)

    return institutions

_SECTION_NAMES = {
    "eğitim", "eğitim bilgileri", "eğitim geçmişi", "öğrenim",
    "education", "education history", "academic background",
    "educational background", "akademik geçmiş",
}
_OTHER_SECTIONS = {
    "iş deneyimi", "iş deneyimleri", "deneyim", "mesleki deneyim",
    "work experience", "experience", "employment history",
    "professional experience", "beceriler", "skills", "technical skills",
    "sertifikalar", "certifications", "certificates", "referanslar",
    "references", "projeler", "projects", "staj", "internships",
    "yabancı diller", "languages", "hakkımda", "summary", "iletişim",
}
_EMPLOYMENT_PATTERN = re.compile(
    r"\b(?:çalıştım|çalışıyorum|çalışanı|görev yaptım|"
    r"muhasebe uzmanı|hemşire|araştırma görevlisi|öğretim görevlisi|"
    r"worked at|employed by|employee|accountant|nurse|lecturer|"
    r"research assistant|software engineer)\b", re.IGNORECASE
)
_DEGREE_PATTERN = re.compile(
    r"(?<!\w)(?:yüksek lisans|ön lisans|önlisans|lisans|doktora|"
    r"bachelor(?:['’]s)?(?: degree)?|master(?:['’]s)?(?: degree)?|"
    r"associate degree|doctorate|ph\.?d\.?|mba|b\.?sc\.?|"
    r"m\.?sc\.?|b\.?a\.?|m\.?a\.?)(?!\w)", re.IGNORECASE
)
_DATE_PATTERN = re.compile(r"\b(?:19|20)\d{2}\b.*$")


def education_evidence_lines(cv_text):
    result = []
    section = None

    for raw_line in cv_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        heading = clean_text(line).strip(" :#*-–—")
        if heading in _SECTION_NAMES:
            section = "education"
            continue
        if heading in _OTHER_SECTIONS:
            section = "other"
            continue
        if section == "other" or _EMPLOYMENT_PATTERN.search(line):
            continue
        if re.search(r"\b(?:yapmayı|planlıyorum|planning to|do not have)\b", line, re.IGNORECASE):
            continue
        result.append(line)

    return result


def detect_education_institutions(cv_text):
    return detect_institutions("\n".join(education_evidence_lines(cv_text)))


def detect_departments(cv_text):
    departments = []
    seen = set()

    for line in education_evidence_lines(cv_text):
        explicit = re.match(
            r"^(?:bölüm|program|department|major|field of study)\s*+:\s*+(.+)$",
            line, re.IGNORECASE,
        )
        institutions = detect_institutions(line)
        if explicit:
            candidate = explicit.group(1)
        elif institutions and line.casefold().startswith(institutions[0].casefold()):
            candidate = line[len(institutions[0]):]
            candidate = candidate.strip(" \t-–—|;,:()")
        elif _DEGREE_PATTERN.search(line):
            candidate = line
        else:
            continue

        candidate = _DATE_PATTERN.sub("", candidate)
        candidate = _DEGREE_PATTERN.sub("", candidate)
        candidate = re.sub(r"^\s*(?:in|of)\s+", "", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\b(?:mezunu|mezunuyum|öğrencisi|devam ediyor|graduated|present|ongoing)\b", "", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\s+", " ", candidate).strip(" \t-–—|;,:().")
        if not candidate or not any(char.isalpha() for char in candidate):
            continue
        if _EMPLOYMENT_PATTERN.search(candidate) or detect_institutions(candidate):
            continue
        if clean_text(candidate) not in seen:
            seen.add(clean_text(candidate))
            departments.append(candidate)

    return departments


def detect_education_dates(text):
    value = clean_text(text).replace('ı', 'i')
    year = r'(?<!\d)((?:19|20)\d{2})(?!\d)'
    ongoing = bool(re.search(r'\b(?:devam ediyor|halen|present|ongoing|current|currently studying|öğrencisi)\b', value))
    expected = bool(re.search(r'\b(?:tahmini|beklenen|expected|anticipated)\b', value))
    completed = bool(re.search(r'\b(?:mezun(?:u|uyum|iyet)?|graduated|completed)\b', value))
    unfinished = bool(re.search(r'\b(?:mezun değilim|tamamlamadim|did not graduate|not completed|dropped out|terk)\b', value))
    result = {"baslangic_yili": None, "bitis_yili": None, "tahmini_mezuniyet_yili": None, "durum": "Belirtilmemiş"}
    period = re.search(year + r'\s*(?:[-–—]|\bto\b|\bile\b)\s*' + year, value)
    open_period = re.search(year + r'\s*(?:[-–—]|\bto\b)\s*(?:devam ediyor|halen|present|ongoing|current)\b', value)
    if period:
        start, end = map(int, period.groups())
        if start > end:
            return result
        result['baslangic_yili'] = start
        if expected or ongoing:
            result['tahmini_mezuniyet_yili'] = end
        else:
            result['bitis_yili'] = end
    elif open_period:
        result['baslangic_yili'] = int(open_period.group(1))
    else:
        start = re.search(r'(?:başlangiç|started|start year|admission)\s*:?\s*' + year, value)
        if start:
            result['baslangic_yili'] = int(start.group(1))
        finish = re.search(r'(?:mezuniyet(?: yili)?|graduation(?: year)?|graduated(?: in)?)\s*:?\s*' + year, value)
        if not finish:
            finish = re.search(year + r'\s*(?:mezuniyet|mezun|graduated)\b', value)
        if finish:
            key = 'tahmini_mezuniyet_yili' if expected or ongoing else 'bitis_yili'
            result[key] = int(finish.group(1))
    if unfinished:
        result['durum'] = 'Tamamlanmamış'
    elif ongoing or expected:
        result['durum'] = 'Devam ediyor' if ongoing else 'Belirtilmemiş'
    elif completed:
        result['durum'] = 'Tamamlandı'
    return result

def extract_education_records(cv_text):
    groups = []
    current = []

    for line in education_evidence_lines(cv_text):
        institutions = detect_institutions(line)
        levels = detect_education(line)
        dates = detect_education_dates(line)

        explicit_department = re.match(
            r"^(?:bölüm|program|department|major|field of study)\s*:",
            line,
            re.IGNORECASE,
        )

        has_dates = any(
            value is not None
            for key, value in dates.items()
            if key != "durum"
        )

        if institutions or levels:
            if current and (
                institutions or (
                    levels and detect_education(
                        "\n".join(current)
                    )
                )
            ):
                groups.append(current)
                current = []

            current.append(line)

        elif current and (
            explicit_department
            or has_dates
            or dates["durum"] != "Belirtilmemiş"
        ):
            current.append(line)

    if current:
        groups.append(current)

    records = []

    for group in groups:
        evidence = "\n".join(group)
        institutions = detect_institutions(evidence)
        levels = detect_education(evidence)

        department_lines = [
            line for line in group
            if detect_institutions(line)
            or detect_education(line)
            or re.match(
                r"^(?:bölüm|program|department|major|field of study)\s*:",
                line,
                re.IGNORECASE,
            )
        ]

        departments = detect_departments(
            "\n".join(department_lines)
        )

        dates = detect_education_dates(" ".join(group))

        record = {
            "kurum": institutions[0] if len(institutions) == 1 else None,
            "bolum": departments[0] if len(departments) == 1 else None,
            "seviye": levels[0] if len(levels) == 1 else None,
            **dates,
            "kanit": evidence,
        }

        if record not in records:
            records.append(record)

    return records