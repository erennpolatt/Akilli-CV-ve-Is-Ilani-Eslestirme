import pytest

from education_analyzer import detect_education


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Lisans mezunu", ["Lisans"]),
        ("Yüksek lisans mezunu", ["Yüksek Lisans"]),
        ("Ön lisans mezunu", ["Ön Lisans"]),
        ("Bachelor's Degree", ["Lisans"]),
        ("Ph.D.", ["Doktora"]),
    ],
)
def test_independent_education_module(text, expected):
    assert detect_education(text) == expected

@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "İskenderun Teknik Üniversitesi - Yönetim Bilişim Sistemleri",
            ["İskenderun Teknik Üniversitesi"],
        ),
        (
            "Ankara Üniversitesi - Hemşirelik",
            ["Ankara Üniversitesi"],
        ),
        (
            "University of Oxford - Economics",
            ["University of Oxford"],
        ),
        (
            "Atatürk Anadolu Lisesi - 2018-2022",
            ["Atatürk Anadolu Lisesi"],
        ),
        (
            "Massachusetts Institute of Technology - Computer Science",
            ["Massachusetts Institute of Technology"],
        ),
        (
            "Finansal analiz ve raporlama",
            [],
        ),
    ],
)
def test_education_institutions(text, expected):
    from education_analyzer import detect_institutions

    assert detect_institutions(text) == expected

def test_multiple_education_institutions():
    from education_analyzer import detect_institutions

    cv_text = (
        "Ankara Üniversitesi - İşletme Lisans\n"
        "Ankara Üniversitesi - Finans Yüksek Lisans\n"
        "University of Oxford - Doctorate\n"
        "ANKARA ÜNİVERSİTESİ - İşletme"
    )

    assert detect_institutions(cv_text) == [
        "Ankara Üniversitesi",
        "University of Oxford",
    ]

@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Ankara Üniversitesi İşletme Lisans",
            ["Ankara Üniversitesi"],
        ),
        (
            "İstanbul Üniversitesi Hukuk 2020-2024",
            ["İstanbul Üniversitesi"],
        ),
        (
            "Atatürk Anadolu Lisesi 2018-2022",
            ["Atatürk Anadolu Lisesi"],
        ),
        (
            "İzmir Ekonomi Üniversitesi (2022-2026)",
            ["İzmir Ekonomi Üniversitesi"],
        ),
    ],
)
def test_institution_without_separator(text, expected):
    from education_analyzer import detect_institutions

    assert detect_institutions(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "University of Oxford Bachelor's Degree",
            ["University of Oxford"],
        ),
        (
            "Harvard University 2020-2024",
            ["Harvard University"],
        ),
        (
            "Stanford University (2018-2022)",
            ["Stanford University"],
        ),
        (
            "Massachusetts Institute of Technology Master's Degree",
            ["Massachusetts Institute of Technology"],
        ),
        (
            "London Business School MBA",
            ["London Business School"],
        ),
    ],
)
def test_english_institution_boundaries(text, expected):
    from education_analyzer import detect_institutions

    assert detect_institutions(text) == expected

@pytest.mark.parametrize("text, expected", [
    ("Ankara Üniversitesi - Muhasebe Uzmanı", []),
    ("University of Oxford - Research Assistant", []),
    ("İŞ DENEYİMİ\nAnkara Üniversitesi\nEĞİTİM\nİzmir Ekonomi Üniversitesi - İşletme Lisans", ["İzmir Ekonomi Üniversitesi"]),
    ("EĞİTİM\nHarvard University 2020-2024\nREFERANSLAR\nUniversity of Oxford", ["Harvard University"]),
    ("Ankara Üniversitesi - İşletme Lisans", ["Ankara Üniversitesi"]),
])
def test_education_institution_context(text, expected):
    from education_analyzer import detect_education_institutions
    assert detect_education_institutions(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Ankara Üniversitesi - Hemşirelik Lisans", ["Hemşirelik"]),
    ("Ankara Üniversitesi İşletme Lisans", ["İşletme"]),
    ("University of Oxford - Economics", ["Economics"]),
    ("B.Sc. in Architecture", ["Architecture"]),
    ("Bölüm: Yönetim Bilişim Sistemleri", ["Yönetim Bilişim Sistemleri"]),
    ("Atatürk Anadolu Lisesi - 2018-2022", []),
    ("Lisans mezunu", []),
    ("İŞ DENEYİMİ\nAnkara Üniversitesi - Muhasebe Uzmanı", []),
    ("EĞİTİM\nAnkara Üniversitesi - İşletme Lisans\nBECERİLER\nFinansal analiz", ["İşletme"]),
    ("EĞİTİM\nAnkara Üniversitesi - İşletme Lisans\nAnkara Üniversitesi - Finans Yüksek Lisans", ["İşletme", "Finans"]),
])
def test_department_detection(text, expected):
    from education_analyzer import detect_departments
    assert detect_departments(text) == expected


@pytest.mark.parametrize('text, expected', [
    ('2020–2024', (2020, 2024, None, 'Belirtilmemiş')),
    ('2023 - Devam ediyor', (2023, None, None, 'Devam ediyor')),
    ('2022 - Present', (2022, None, None, 'Devam ediyor')),
    ('2023-2027 (Expected graduation)', (2023, None, 2027, 'Belirtilmemiş')),
    ('2022-2026 devam ediyor', (2022, None, 2026, 'Devam ediyor')),
    ('2020-2024 mezun', (2020, 2024, None, 'Tamamlandı')),
    ('Graduated in 2024', (None, 2024, None, 'Tamamlandı')),
    ('Tahmini mezuniyet: 2027', (None, None, 2027, 'Belirtilmemiş')),
    ('Başlangıç: 2023', (2023, None, None, 'Belirtilmemiş')),
    ('2024', (None, None, None, 'Belirtilmemiş')),
    ('2025-2020', (None, None, None, 'Belirtilmemiş')),
    ('2020-2022 mezun değilim', (2020, 2022, None, 'Tamamlanmamış')),
    ('Lisans', (None, None, None, 'Belirtilmemiş')),
    ('2020 to 2024 completed', (2020, 2024, None, 'Tamamlandı')),
])
def test_education_dates(text, expected):
    from education_analyzer import detect_education_dates
    result = detect_education_dates(text)
    assert tuple(result.values()) == expected

def test_multiple_education_records():
    from education_analyzer import extract_education_records

    records = extract_education_records(
        "EĞİTİM\n"
        "Ankara Üniversitesi - İşletme Lisans\n"
        "2020-2024 mezun\n"
        "University of Oxford - Economics - Master\n"
        "2025 - Present\n"
        "İŞ DENEYİMİ\n"
        "Harvard University - Accountant"
    )

    assert len(records) == 2
    assert records[0]["kurum"] == "Ankara Üniversitesi"
    assert records[0]["bolum"] == "İşletme"
    assert records[0]["seviye"] == "Lisans"
    assert records[0]["bitis_yili"] == 2024
    assert records[0]["durum"] == "Tamamlandı"

    assert records[1]["kurum"] == "University of Oxford"
    assert records[1]["bolum"] == "Economics"
    assert records[1]["seviye"] == "Yüksek Lisans"
    assert records[1]["baslangic_yili"] == 2025
    assert records[1]["bitis_yili"] is None
    assert records[1]["durum"] == "Devam ediyor"


def test_same_institution_separate_degrees():
    from education_analyzer import extract_education_records

    records = extract_education_records(
        "Ankara Üniversitesi - İşletme Lisans\n"
        "Ankara Üniversitesi - Finans Yüksek Lisans"
    )

    assert len(records) == 2
    assert [r["bolum"] for r in records] == [
        "İşletme", "Finans"
    ]


def test_missing_education_fields():
    from education_analyzer import extract_education_records

    record, = extract_education_records("Lisans mezunu")

    assert record["kurum"] is None
    assert record["bolum"] is None
    assert record["baslangic_yili"] is None
    assert record["bitis_yili"] is None
    assert record["seviye"] == "Lisans"
    assert record["kanit"] == "Lisans mezunu"


def test_multiline_education_record():
    from education_analyzer import extract_education_records

    record, = extract_education_records(
        "EĞİTİM\n"
        "Ankara Üniversitesi\n"
        "Bölüm: İşletme\n"
        "Lisans\n"
        "2023 - Devam ediyor"
    )

    assert record["kurum"] == "Ankara Üniversitesi"
    assert record["bolum"] == "İşletme"
    assert record["seviye"] == "Lisans"
    assert record["baslangic_yili"] == 2023
    assert record["durum"] == "Devam ediyor"


def test_no_education_records_from_work():
    from education_analyzer import extract_education_records

    assert extract_education_records(
        "İŞ DENEYİMİ\n"
        "Ankara Üniversitesi - Muhasebe Uzmanı"
    ) == []
