import pytest
from datetime import date

from experience_analyzer import (
    detect_experience,
    detect_work_dates,
)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("2 yıl veri analizi deneyimi", 24),
        ("3 sene mesleki deneyim", 36),
        ("6 ay muhasebe deneyimi", 6),
        ("4 years of experience", 48),
        ("8 months of experience", 8),
    ],
)
def test_experience_duration(text, expected):
    result = detect_experience(text)

    assert result["deneyim_sureleri"][0]["sure_ay"] == expected


@pytest.mark.parametrize(
    "text",
    [
        "Stajyer mühendis",
        "Muhasebe stajı",
        "Marketing Internship",
    ],
)
def test_internship_detection(text):
    assert detect_experience(text)["staj_ifadesi_var"]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("01/2020 - 01/2024", 48),
        ("06.2022 - 12.2022", 6),
        ("03/2023 – 09/2023", 6),
        ("2020 - 2024", None),
    ],
)
def test_work_date_duration(text, expected):
    result = detect_work_dates(text)

    assert result["sure_ay"] == expected


def test_ongoing_employment():
    result = detect_work_dates(
        "01/2023 - Present",
        reference_date=date(2026, 1, 1),
    )

    assert result["sure_ay"] == 36
    assert result["durum"] == "Devam ediyor"
    assert result["bitis_yili"] is None


def test_invalid_date_range():
    assert detect_work_dates("2025 - 2020") is None


def test_invalid_month_range():
    assert detect_work_dates(
        "10/2024 - 02/2024"
    ) is None


def test_missing_dates():
    assert detect_work_dates("Finans uzmanı") is None

@pytest.mark.parametrize(
    "text, company, position",
    [
        (
            "QNB Bankası - Finans uzmanı",
            "QNB Bankası",
            "Finans uzmanı",
        ),
        (
            "Hemşire - Şehir Hastanesi",
            "Şehir Hastanesi",
            "Hemşire",
        ),
        (
            "ABC Holding | Veri analisti",
            "ABC Holding",
            "Veri analisti",
        ),
        (
            "Software Developer - Example Inc.",
            "Example Inc.",
            "Software Developer",
        ),
        (
            "Şirket: ABC | Pozisyon: Mimar",
            "ABC",
            "Mimar",
        ),
        (
            "Company: XYZ | Role: Accountant",
            "XYZ",
            "Accountant",
        ),
        (
            "Finansal analiz",
            None,
            None,
        ),
    ],
)
def test_employment_identity(text, company, position):
    from experience_analyzer import detect_employment_identity

    result = detect_employment_identity(text)

    assert result["kurum"] == company
    assert result["pozisyon"] == position


@pytest.mark.parametrize(
    "text, section, expected",
    [
        ("Muhasebe stajyeri", None, "Staj"),
        ("Marketing Intern", None, "Staj"),
        ("Gönüllü eğitmen", None, "Gönüllülük"),
        ("Volunteer Coordinator", None, "Gönüllülük"),
        ("Finans uzmanı", "experience", "Profesyonel deneyim"),
        ("Proje desteği", "internships", "Staj"),
        ("Etkinlik desteği", "volunteering", "Gönüllülük"),
        ("Teknik çizim", None, "Belirtilmemiş"),
    ],
)
def test_experience_type(text, section, expected):
    from experience_analyzer import detect_experience_type

    assert detect_experience_type(text, section) == expected

@pytest.mark.parametrize(
    "dates, expected",
    [
        (
            ["01/2020 - 01/2023",
             "01/2022 - 01/2024"],
            48,
        ),
        (
            ["01/2020 - 01/2021",
             "01/2022 - 01/2023"],
            24,
        ),
        (
            ["01/2020 - 01/2024",
             "01/2021 - 01/2022"],
            48,
        ),
        (
            ["01/2020 - 01/2022",
             "01/2020 - 01/2022"],
            24,
        ),
        (
            ["01/2020 - 01/2022",
             "01/2022 - 01/2024"],
            48,
        ),
        (
            ["01/2023 - Present"],
            36,
        ),
        (
            ["2020 - 2024"],
            None,
        ),
        (
            ["2025 - 2020"],
            None,
        ),
        (
            [],
            None,
        ),
    ],
)
def test_total_experience(dates, expected):
    from experience_analyzer import calculate_total_experience

    reference = date(2026, 1, 1)

    periods = [
        detect_work_dates(text, reference)
        for text in dates
    ]

    assert calculate_total_experience(
        periods, reference
    ) == expected

@pytest.mark.parametrize(
    "text, expected",
    [
        ("Ocak 2022 - Haziran 2024", 29),
        ("January 2020 - January 2023", 36),
        ("Eyl 2023 - Eyl 2024", 12),
        ("Jan 2022 - Jul 2022", 6),
        ("Şubat 2023 - Ağustos 2023", 6),
        ("Mar. 2021 - Sep. 2022", 18),
        ("Ocak 2023 - Devam ediyor", 36),
        ("January 2023 - Present", 36),
        ("Aralık 2024 - Ocak 2024", None),
    ],
)
def test_named_month_work_dates(text, expected):
    result = detect_work_dates(
        text,
        reference_date=date(2026, 1, 1),
    )

    if expected is None:
        assert result is None
    else:
        assert result["sure_ay"] == expected

def test_structured_experience_records():
    from experience_analyzer import extract_experience_records

    records = extract_experience_records(
        "İŞ DENEYİMİ\n"
        "ABC Bankası - Finans uzmanı\n"
        "Ocak 2020 - Ocak 2023\n"
        "XYZ Holding - Veri analisti\n"
        "Ocak 2023 - Ocak 2024"
    )

    assert len(records) == 2
    assert records[0]["kurum"] == "ABC Bankası"
    assert records[0]["pozisyon"] == "Finans uzmanı"
    assert records[0]["sure_ay"] == 36
    assert records[1]["sure_ay"] == 12


def test_separate_experience_categories():
    from experience_analyzer import (
        extract_experience_records,
        summarize_experience,
    )

    records = extract_experience_records(
        "İŞ DENEYİMİ\n"
        "ABC Holding - Muhasebe uzmanı\n"
        "01/2020 - 01/2022\n"
        "STAJLAR\n"
        "XYZ Bankası - Muhasebe stajyeri\n"
        "01/2019 - 07/2019\n"
        "GÖNÜLLÜLÜK\n"
        "Kurum: ABC Derneği | Pozisyon: Eğitmen\n"
        "01/2018 - 04/2018"
    )

    result = summarize_experience(records)

    assert len(records) == 3
    assert result["profesyonel_deneyim_ay"] == 24
    assert result["staj_suresi_ay"] == 6
    assert result["gonulluluk_suresi_ay"] == 3


def test_overlapping_structured_experience():
    from experience_analyzer import (
        extract_experience_records,
        summarize_experience,
    )

    records = extract_experience_records(
        "İŞ DENEYİMİ\n"
        "ABC Holding - Finans uzmanı\n"
        "01/2020 - 01/2023\n"
        "XYZ Bankası - Veri analisti\n"
        "01/2022 - 01/2024"
    )

    result = summarize_experience(records)

    assert result["profesyonel_deneyim_ay"] == 48


def test_unknown_experience_dates():
    from experience_analyzer import (
        extract_experience_records,
        summarize_experience,
    )

    records = extract_experience_records(
        "İŞ DENEYİMİ\n"
        "ABC Holding - Mimar"
    )

    assert records[0]["sure_ay"] is None
    assert summarize_experience(
        records
    )["suresi_belirsiz_kayit"] == 1


def test_education_is_not_work_experience():
    from experience_analyzer import extract_experience_records

    records = extract_experience_records(
        "EĞİTİM\n"
        "Ankara Üniversitesi - İşletme Lisans\n"
        "01/2020 - 01/2024"
    )

    assert records == []


def test_ongoing_structured_experience():
    from experience_analyzer import (
        extract_experience_records,
        summarize_experience,
    )

    reference = date(2026, 1, 1)

    records = extract_experience_records(
        "İŞ DENEYİMİ\n"
        "ABC Holding - Finans uzmanı\n"
        "Ocak 2023 - Present",
        reference,
    )

    result = summarize_experience(records, reference)

    assert result["devam_eden_kayit"] == 1
    assert result["profesyonel_deneyim_ay"] == 36
    assert "Ocak 2023" in records[0]["kanit"]

@pytest.mark.parametrize(
    "text",
    [
        "2 yıl deneyim şartı",
        "5 yıl deneyimim yok",
        "3 years of experience required",
        "I have no 2 years of experience",
    ],
)
def test_unconfirmed_experience(text):
    assert detect_experience(text)["deneyim_sureleri"] == []


def test_planned_internship():
    assert not detect_experience("Staj yapmak istiyorum")["staj_ifadesi_var"]


@pytest.mark.parametrize(
    "text",
    [
        "01/2027 - 01/2028",
        "01/2024 - 06/2027",
        "02/2026 - Present",
        "13/2020 - 01/2024",
    ],
)
def test_future_or_invalid_work_dates(text):
    assert detect_work_dates(text, date(2026, 1, 1)) is None


def test_separate_employer_and_position_lines():
    from experience_analyzer import extract_experience_records

    records = extract_experience_records(
        "İŞ DENEYİMİ\n"
        "Şirket: ABC\n"
        "Pozisyon: Mimar\n"
        "01/2020 - 01/2022\n"
        "Şirket: XYZ\n"
        "Pozisyon: Tasarımcı\n"
        "01/2022 - 01/2024",
        date(2026, 1, 1),
    )

    assert [(r["kurum"], r["pozisyon"], r["sure_ay"]) for r in records] == [
        ("ABC", "Mimar", 24),
        ("XYZ", "Tasarımcı", 24),
    ]
