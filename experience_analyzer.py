import re
from cv_sections import split_spaced_separators
import unicodedata
from datetime import date


def clean_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("İ", "i").replace("I", "ı")
    text = text.casefold().replace("ı", "i")

    return re.sub(r"\s+", " ", text).strip()


def detect_experience(cv_text):
    pattern = (
        r"(?<![\w.,])([0-9]+)\s*(yil|sene|ay|years?|months?)"
        r"\s+(?:[\w-]+\s+){0,5}?"
        r"(?:deneyim\w*|tecrübe\w*|experience)"
    )
    periods = []
    internship = False

    for statement in re.split(
        r"[;!?]+|(?<=\.)\s+|\b(?:ancak|ama|fakat|but|however)\b",
        clean_text(cv_text.replace("\n", ";")),
    ):
        if re.search(
            r"\b(?:yok|yoktur|şarti|şarttir|gereklidir|"
            r"istiyorum|planliyorum|hedefliyorum|yapmadim|"
            r"required|requirement|no|not|without|"
            r"seeking|planning|want)\b",
            statement,
        ):
            continue

        for match in re.finditer(pattern, statement):
            amount = int(match.group(1))
            unit = match.group(2)
            months = amount if unit in ("ay", "month", "months") else amount * 12
            record = {"ifade": match.group(0), "sure_ay": months}
            if record not in periods:
                periods.append(record)

        if re.search(r"\b(?:staj\w*|internship|intern)\b", statement):
            internship = True

    return {
        "deneyim_sureleri": periods,
        "staj_ifadesi_var": internship,
    }


def detect_work_dates(text, reference_date=None):
    reference_date = reference_date or date.today()
    text = normalize_work_dates(text)

    pattern = (
        r"(?<![\d./])"
        r"(?:(0?[1-9]|1[0-2])[./])?"
        r"((?:19|20)\d{2})"
        r"\s*[-–—]\s*"
        r"(?:"
        r"(?:(0?[1-9]|1[0-2])[./])?"
        r"((?:19|20)\d{2})"
        r"|(devam ediyor|present|current|ongoing|günümüz)"
        r")"
        r"(?![\d./])"
    )

    match = re.search(
        pattern,
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    start_month, start_year, end_month, end_year, ongoing = (
        match.groups()
    )

    start_year = int(start_year)
    start_month = int(start_month) if start_month else None
    end_year = int(end_year) if end_year else None
    end_month = int(end_month) if end_month else None

    effective_year = (
        reference_date.year if ongoing else end_year
    )

    effective_month = (
        reference_date.month if ongoing else end_month
    )

    if (effective_year, effective_month or 1) > (reference_date.year, reference_date.month):
        return None

    if (start_year, start_month or 1) > (reference_date.year, reference_date.month):
        return None

    if start_year > effective_year:
        return None

    if start_month is not None and effective_month is not None:
        duration = (
            (effective_year - start_year) * 12
            + effective_month - start_month
        )

        if duration < 0:
            return None

    else:
        duration = None

    return {
        "baslangic_yili": start_year,
        "baslangic_ayi": start_month,
        "bitis_yili": end_year,
        "bitis_ayi": end_month,
        "sure_ay": duration,
        "durum": "Devam ediyor" if ongoing else "Tamamlandı",
        "kanit": match.group(0),
    }

def detect_employment_identity(line):
    result = {
        "kurum": None,
        "pozisyon": None,
    }

    parts = split_spaced_separators(line, "|")

    for part in parts:
        part = part.strip()

        company = re.match(
            r"^(?:şirket|kurum|işveren|company|employer|organization)\s*+:\s*+(.+)$",
            part,
            re.IGNORECASE,
        )

        position = re.match(
            r"^(?:pozisyon|görev|unvan|position|role|job title)\s*+:\s*+(.+)$",
            part,
            re.IGNORECASE,
        )

        if company:
            result["kurum"] = company.group(1).strip()

        if position:
            result["pozisyon"] = position.group(1).strip()

    if result["kurum"] or result["pozisyon"]:
        return result

    company_pattern = (
        r"\b(?:bankası|banka|bank|holding|"
        r"üniversitesi|university|hastanesi|hospital|"
        r"şirketi|ltd|inc|corp|corporation)\b"
        r"|(?<!\w)a\.ş\.?(?!\w)"
    )

    if len(parts) == 2:
        first, second = [part.strip() for part in parts]

        first_company = re.search(
            company_pattern,
            first,
            re.IGNORECASE,
        )

        second_company = re.search(
            company_pattern,
            second,
            re.IGNORECASE,
        )

        if first_company and not second_company:
            result["kurum"] = first
            result["pozisyon"] = second

        elif second_company and not first_company:
            result["kurum"] = second
            result["pozisyon"] = first

    return result


def detect_experience_type(text, section=None):
    normalized = clean_text(text)

    if section == "volunteering":
        return "Gönüllülük"

    if section == "internships":
        return "Staj"

    if re.search(
        r"\b(?:staj\w*|internship|intern)\b",
        normalized,
    ):
        return "Staj"

    if re.search(
        r"\b(?:gönüllü\w*|volunteer\w*)\b",
        normalized,
    ):
        return "Gönüllülük"

    if section == "experience":
        return "Profesyonel deneyim"

    return "Belirtilmemiş"

def calculate_total_experience(periods, reference_date=None):
    reference_date = reference_date or date.today()
    intervals = []

    for period in periods:
        if not period:
            continue

        start_year = period.get("baslangic_yili")
        start_month = period.get("baslangic_ayi")

        if period.get("durum") == "Devam ediyor":
            end_year = reference_date.year
            end_month = reference_date.month
        else:
            end_year = period.get("bitis_yili")
            end_month = period.get("bitis_ayi")

        if None in (
            start_year, start_month,
            end_year, end_month
        ):
            continue

        if not (
            1 <= start_month <= 12
            and 1 <= end_month <= 12
        ):
            continue

        start = start_year * 12 + start_month
        end = end_year * 12 + end_month

        if end >= start:
            intervals.append((start, end))

    if not intervals:
        return None

    intervals.sort()
    merged = [intervals[0]]

    for start, end in intervals[1:]:
        last_start, last_end = merged[-1]

        if start <= last_end:
            merged[-1] = (
                last_start,
                max(last_end, end),
            )
        else:
            merged.append((start, end))

    return sum(
        end - start
        for start, end in merged
    )

def normalize_work_dates(text):
    months = {
        1: ("ocak", "oca", "january", "jan"),
        2: ("şubat", "şub", "february", "feb"),
        3: ("mart", "mar", "march"),
        4: ("nisan", "nis", "april", "apr"),
        5: ("mayıs", "mayis", "may"),
        6: ("haziran", "haz", "june", "jun"),
        7: ("temmuz", "tem", "july", "jul"),
        8: ("ağustos", "ağu", "august", "aug"),
        9: ("eylül", "eyl", "september", "sep", "sept"),
        10: ("ekim", "eki", "october", "oct"),
        11: ("kasım", "kasim", "kas", "november", "nov"),
        12: ("aralık", "aralik", "ara", "december", "dec"),
    }

    for number, names in months.items():
        pattern = (
            r"(?<!\w)(?:"
            + "|".join(re.escape(name) for name in names)
            + r")\.?\s+((?:19|20)\d{2})(?!\d)"
        )

        text = re.sub(
            pattern,
            lambda match: f"{number:02d}/{match.group(1)}",
            text,
            flags=re.IGNORECASE,
        )

    return text

def extract_experience_records(cv_text, reference_date=None):
    from cv_sections import split_cv_sections

    reference_date = reference_date or date.today()
    sections = split_cv_sections(cv_text)
    records = []

    for section in ("experience", "internships", "volunteering"):
        groups = []
        current = []

        for line in sections.get(section, []):
            identity = detect_employment_identity(line)

            previous = [detect_employment_identity(item) for item in current]

            if current and any(
                identity[key] and any(item[key] for item in previous)
                for key in ("kurum", "pozisyon")
            ):
                groups.append(current)
                current = []

            current.append(line)

        if current:
            groups.append(current)

        for group in groups:
            evidence = "\n".join(group)
            company = None
            position = None

            for line in group:
                identity = detect_employment_identity(line)

                if identity["kurum"]:
                    company = identity["kurum"]

                if identity["pozisyon"]:
                    position = identity["pozisyon"]

            dates = detect_work_dates(
                evidence,
                reference_date,
            )

            if not company and not position and not dates:
                continue

            record = {
                "kurum": company,
                "pozisyon": position,
                "deneyim_turu": detect_experience_type(
                    evidence,
                    section,
                ),
                "baslangic_yili": None,
                "baslangic_ayi": None,
                "bitis_yili": None,
                "bitis_ayi": None,
                "sure_ay": None,
                "durum": "Belirtilmemiş",
            }

            if dates:
                record.update(dates)

            record["kanit"] = evidence

            if record not in records:
                records.append(record)

    return records


def summarize_experience(records, reference_date=None):
    reference_date = reference_date or date.today()

    categories = {
        "Profesyonel deneyim": "profesyonel_deneyim_ay",
        "Staj": "staj_suresi_ay",
        "Gönüllülük": "gonulluluk_suresi_ay",
    }

    result = {
        "toplam_kayit": len(records),
        "devam_eden_kayit": sum(
            record.get("durum") == "Devam ediyor"
            for record in records
        ),
        "suresi_belirsiz_kayit": sum(
            record.get("sure_ay") is None
            for record in records
        ),
    }

    for category, key in categories.items():
        periods = [
            record for record in records
            if record.get("deneyim_turu") == category
        ]

        result[key] = calculate_total_experience(
            periods,
            reference_date,
        )

    return result