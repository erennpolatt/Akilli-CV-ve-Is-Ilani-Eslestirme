import re
import unicodedata

from cv_sections import split_cv_sections


def normalize_skill(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("İ", "i").replace("I", "ı")
    return re.sub(r"\s+", " ", text.casefold().replace("ı", "i")).strip()


def is_uncertain_skill(text):
    return bool(re.search(
        r"\b(?:bilmiyorum|bilgim yok|deneyimim yok|öğreniyorum|"
        r"öğrenmek istiyorum|öğrenmeyi planliyorum|henüz|"
        r"not familiar|no experience|no knowledge|"
        r"learning|want to learn|plan to learn|"
        r"do not know|don['’]t know|required)\b",
        normalize_skill(text),
    ))


def extract_skills(cv_text, *, sections=None):
    if sections is None:
        sections = split_cv_sections(cv_text)
    records = {}

    for line in sections.get("skills", []):
        evidence = line.strip()
        text = evidence.strip(" \t•●▪◦‣∙–—-*")
        text = re.sub(
            r"^(?:teknik beceriler|kişisel beceriler|araçlar|"
            r"technical skills|soft skills|tools)\s*:\s*",
            "", text, flags=re.IGNORECASE,
        )

        for item in re.split(r"[,;|•●▪◦‣∙]+", text):
            skill = item.strip(" \t–—-*")
            key = normalize_skill(skill)

            if not key or not any(c.isalpha() for c in skill):
                continue

            if is_uncertain_skill(skill) or re.search(r"https?://|@", skill):
                continue

            if key not in records:
                records[key] = {
                    "beceri": skill,
                    "kaynak": "skills",
                    "durum": "Açıkça belirtilmiş",
                    "kanitlar": [],
                }

            if evidence not in records[key]["kanitlar"]:
                records[key]["kanitlar"].append(evidence)

    return list(records.values())


def extract_contextual_skills(cv_text, *, sections=None):
    if sections is None:
        sections = split_cv_sections(cv_text)
    records = {}
    patterns = (
        r"^(.+?)\s+kullanarak\s+.+$",
        r"^(.+?)\s+konusunda\s+deneyim\s+sahibiyim[.!]?$",
        r"^(?:experienced|skilled|proficient)\s+in\s+(.+?)[.!]?$",
    )

    for section in ("experience", "internships", "projects", "summary", "volunteering"):
        for line in sections.get(section, []):
            evidence = line.strip()
            text = evidence.strip(" \t•●▪◦‣∙–—-*")

            if is_uncertain_skill(text) or re.search(
                r"\b(?:kullanmadım|yapmadım|geliştirmedim|hazırlamadım|"
                r"kullanacağım|planlıyorum|istiyorum|değilim|"
                r"not|never|without|will|planning|required)\b",
                text, re.IGNORECASE,
            ):
                continue

            for pattern in patterns:
                match = re.fullmatch(pattern, text, re.IGNORECASE)
                if not match:
                    continue

                skill = match.group(1).strip()
                key = normalize_skill(skill)

                if (not key or len(skill.split()) > 8
                        or not any(c.isalpha() for c in skill)
                        or re.search(r"https?://|@|\d{4}|[,;|]", skill)):
                    break

                if key not in records:
                    records[key] = {
                        "beceri": skill,
                        "kaynak": section,
                        "durum": "Bağlamsal aday",
                        "kanitlar": [],
                    }

                if evidence not in records[key]["kanitlar"]:
                    records[key]["kanitlar"].append(evidence)
                break

    return list(records.values())


def build_skill_profile(cv_text):
    sections = split_cv_sections(cv_text)
    records = {
        normalize_skill(record["beceri"]): record
        for record in extract_skills(cv_text, sections=sections)
    }

    for record in extract_contextual_skills(cv_text, sections=sections):
        key = normalize_skill(record["beceri"])
        if key not in records:
            records[key] = record
        else:
            for evidence in record["kanitlar"]:
                if evidence not in records[key]["kanitlar"]:
                    records[key]["kanitlar"].append(evidence)

    return list(records.values())


SKILL_ALIASES = {
    "Takım çalışması": ("teamwork", "team work", "ekip çalışması"),
    "İletişim": ("communication", "communication skills", "iletişim becerileri"),
    "Problem çözme": ("problem solving", "problem-solving"),
    "Zaman yönetimi": ("time management",),
    "Finansal analiz": ("financial analysis",),
    "Hasta bakımı": ("patient care",),
    "Teknik çizim": ("technical drawing",),
    "Veri analizi": ("data analysis",),
    "Excel": ("Microsoft Excel", "MS Excel"),
    "Stok yönetimi": ("inventory management", "stock management"),
    "Kalite kontrol": ("quality control",),
    "Hasta teşhisi": ("patient diagnosis",),
    "Finansal denetim": ("financial auditing", "financial audit"),
    "Veri mühendisliği": ("data engineering",),
    "Grafik tasarım": ("graphic design",),
    "Web tasarımı": ("web design",),
    "İlk yardım": ("first aid",),
    "Cerrahi müdahale": ("surgical intervention",),
    "Müşteri hizmetleri": ("customer service",),
    "Satış yönetimi": ("sales management",),
}

SOFT_SKILLS = {"Takım çalışması", "İletişim", "Problem çözme", "Zaman yönetimi"}
TECHNICAL_SKILLS = {"Finansal analiz", "Hasta bakımı", "Teknik çizim", "Veri analizi", "Excel", "Python", "SQL", "C++", "C#", ".NET"}

ALIAS_LOOKUP = {
    normalize_skill(alias): canonical
    for canonical, aliases in SKILL_ALIASES.items()
    for alias in (canonical, *aliases)
}


def enrich_skill_profile(cv_text):
    result = {}
    soft_keys = {normalize_skill(s) for s in SOFT_SKILLS}
    technical_keys = {normalize_skill(s) for s in TECHNICAL_SKILLS}
    for record in build_skill_profile(cv_text):
        original = record["beceri"]
        canonical = ALIAS_LOOKUP.get(normalize_skill(original), original)
        key = normalize_skill(canonical)
        if key not in result:
            category = "Belirtilmemiş"
            if key in soft_keys:
                category = "Kişisel"
            elif key in technical_keys:
                category = "Teknik"
            result[key] = {
                **record,
                "beceri": canonical,
                "kategori": category,
                "orijinal_ifadeler": [],
                "kanitlar": [],
                "kanit_duzeyi": "Doğrudan beyan" if record["durum"] == "Açıkça belirtilmiş" else "Bağlamsal aday",
            }
        item = result[key]
        if original not in item["orijinal_ifadeler"]:
            item["orijinal_ifadeler"].append(original)
        for evidence in record["kanitlar"]:
            if evidence not in item["kanitlar"]:
                item["kanitlar"].append(evidence)
        if record["durum"] == "Açıkça belirtilmiş":
            item["durum"] = record["durum"]
            item["kaynak"] = record["kaynak"]
            item["kanit_duzeyi"] = "Doğrudan beyan"
    return list(result.values())


def skill_focus_phrases(text):
    if is_uncertain_skill(text):
        return []
    text = text.strip(" \t•●▪◦‣∙–—-* .!?")
    patterns = (
        r"^(.+?)\s+(?:kullanarak|ile)\s+.+$",
        r"^(.+?)\s+(?:gerçekleştirdim|yürüttüm|yönettim|uyguladım|hazırladım|geliştirdim|gerçekleştirdik|yürüttük|yönettik)$",
        r"^(.+?)\s+(?:ettim|yaptım|ettik|yaptık)$",
        r"^(?:used|managed|performed|conducted|developed|prepared|implemented)\s+(.+?)(?:\s+to\s+.+)?$",
        r"^(?:worked|collaborated)\s++(?:effectively\s++)?with\s++(.+)$",
        r"^(?:experienced|skilled|proficient)\s+in\s+(.+)$",
    )
    result = []
    for pattern in patterns:
        match = re.fullmatch(pattern, text, flags=re.IGNORECASE)
        if not match:
            continue
        phrase = match.group(1).strip()
        if 1 <= len(phrase.split()) <= 12 and any(c.isalpha() for c in phrase):
            if normalize_skill(phrase) != normalize_skill(text) and phrase not in result:
                result.append(phrase)
    tokens = list(re.finditer(r"\S+", text))
    for token in tokens[1:7]:
        if token.end() == len(text):
            break
        gerund = re.fullmatch(r"([\w]+?)(yerek|yarak)", token.group(), re.IGNORECASE)
        if gerund:
            stem, suffix = gerund.groups()
            if stem.casefold().endswith(("a", "e")):
                obj = text[:token.start()].rstrip()
                phrase = f"{obj} {stem}{'mek' if suffix.casefold() == 'yerek' else 'mak'}"
                if phrase not in result:
                    result.append(phrase)
            break
    collaboration = re.fullmatch(r"(worked|collaborated)\s++(?:effectively\s++)?with\s++(.+)", text, re.IGNORECASE)
    if collaboration:
        verb, obj = collaboration.groups()
        if len(obj.split()) <= 8:
            phrase = f"{'Working' if verb.casefold() == 'worked' else 'Collaborating'} with {obj}"
            if phrase not in result:
                result.append(phrase)
    return result
