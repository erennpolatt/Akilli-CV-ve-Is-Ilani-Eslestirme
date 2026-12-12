import pytest
from io import BytesIO
from docx import Document
from cv_analyzer import (
    clean_text,
    detect_skills,
    detect_education,
    detect_experience,
    detect_languages,
    detect_certificates,
    read_cv
)


def test_clean_text():
    assert clean_text("  PYTHON   SQL  ") == "python sql"


def test_detect_skills():
    result = detect_skills(
        "Python, SQL ve JavaScript",
        ["Python", "SQL", "Java", "JavaScript"]
    )
    assert result == ["Python", "SQL", "JavaScript"]


def test_education():
    assert detect_education("Lisans mezunu") == ["Lisans"]


def test_experience():
    result = detect_experience("2 yıl veri analizi deneyimi")
    assert result["deneyim_sureleri"][0]["sure_ay"] == 24


def test_languages():
    result = detect_languages("İngilizce B2")
    assert result == [{"dil": "İngilizce", "seviye": "B2"}]


def test_certificates():
    text = "Sertifikalar\nİleri Excel Eğitimi\nGoogle Veri Analizi Sertifikası"
    assert len(detect_certificates(text)) == 2


def test_word_reading():
    document = Document()
    document.add_paragraph("Python ve SQL")
    buffer = BytesIO()
    document.save(buffer)

    assert "Python ve SQL" in read_cv(
        "cv.docx", buffer.getvalue()
    )


def test_empty_file():
    with pytest.raises(ValueError):
        read_cv("cv.pdf", b"")


def test_invalid_format():
    with pytest.raises(ValueError):
        read_cv("cv.txt", b"test")

def test_cv_section_integration():
    from cv_analyzer import analyze_cv

    document = Document()

    document.add_paragraph("EĞİTİM")
    document.add_paragraph("Hemşirelik Lisans")

    document.add_paragraph("İŞ DENEYİMİ")
    document.add_paragraph("Yoğun bakım hemşiresi")

    document.add_paragraph("BECERİLER")
    document.add_paragraph("Hasta bakımı")
    document.add_paragraph("Triyaj")

    buffer = BytesIO()
    document.save(buffer)

    result = analyze_cv(
        "test_cv.docx",
        buffer.getvalue(),
        ["Hasta bakımı", "Triyaj"]
    )

    assert result["bolumler"]["education"] == [
        "Hemşirelik Lisans"
    ]

    assert result["bolumler"]["experience"] == [
        "Yoğun bakım hemşiresi"
    ]

    assert result["bolumler"]["skills"] == [
        "Hasta bakımı",
        "Triyaj"
    ]

    assert result["toplam_tespit_edilen_beceri"] == 2

@pytest.mark.parametrize(
    "text, expected",
    [
        ("Lise mezunu", ["Lise"]),
        ("Ön lisans mezunu", ["Ön Lisans"]),
        ("Lisans mezunu", ["Lisans"]),
        ("Yüksek lisans mezunu", ["Yüksek Lisans"]),
        ("Doktora mezunu", ["Doktora"]),
    ],
)
def test_education_level_accuracy(text, expected):
    assert detect_education(text) == expected

@pytest.mark.parametrize(
    "text, expected",
    [
        ("Associate Degree", ["Ön Lisans"]),
        ("Bachelor's Degree", ["Lisans"]),
        ("B.Sc. in Architecture", ["Lisans"]),
        ("B.A. in Psychology", ["Lisans"]),
        ("Master's Degree", ["Yüksek Lisans"]),
        ("M.Sc. in Finance", ["Yüksek Lisans"]),
        ("M.A. in History", ["Yüksek Lisans"]),
        ("MBA", ["Yüksek Lisans"]),
        ("Ph.D. in Chemistry", ["Doktora"]),
        ("Doctorate", ["Doktora"]),
        ("High School Diploma", ["Lise"]),
    ],
)
def test_international_education_levels(text, expected):
    assert detect_education(text) == expected

@pytest.mark.parametrize(
    "text",
    [
        "Yüksek lisans yapmayı düşünüyorum",
        "Doktora yapmadım",
        "Yazılım lisans yönetimi",
        "Master of ceremonies",
        "MBA yapmayı planlıyorum",
        "Planning to pursue a Master's Degree",
        "I do not have a Bachelor's Degree",
    ],
)
def test_false_education_detection(text):
    assert detect_education(text) == []

@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Lisans mezunuyum ve yüksek lisans yapmayı planlıyorum",
            ["Lisans"],
        ),
        (
            "Yüksek lisans mezunuyum ancak doktora yapmadım",
            ["Yüksek Lisans"],
        ),
        (
            "I have a Bachelor's Degree and I do not have a Master's Degree",
            ["Lisans"],
        ),
        (
            "Ön lisans mezunuyum, lisans yapmayı düşünüyorum",
            ["Ön Lisans"],
        ),
    ],
)
def test_mixed_education_statements(text, expected):
    assert detect_education(text) == expected


def test_dynamic_skill_profile_integration():
    from cv_analyzer import analyze_cv

    document = Document()
    document.add_paragraph("BECERİLER")
    document.add_paragraph("Python, SQL, Seramik restorasyonu")

    buffer = BytesIO()
    document.save(buffer)

    result = analyze_cv(
        "test_cv.docx",
        buffer.getvalue(),
        []
    )

    skills = {
        item["beceri"]
        for item in result["beceri_profili"]
    }

    assert skills == {
        "Python",
        "SQL",
        "Seramik restorasyonu"
    }

    assert result["toplam_profil_becerisi"] == 3
    assert result["tespit_edilen_beceriler"] == []


def test_language_analysis_integration():
    from cv_analyzer import analyze_cv

    document = Document()
    document.add_paragraph("YABANCI DİLLER")
    document.add_paragraph("İngilizce B2, Almanca A1")
    document.add_paragraph("IELTS 6.5")

    buffer = BytesIO()
    document.save(buffer)
    result = analyze_cv("test_cv.docx", buffer.getvalue(), [])
    records = {item["dil"]: item for item in result["yabanci_dil_detaylari"]}

    assert records["İngilizce"]["seviye"] == "B2"
    assert records["Almanca"]["seviye"] == "A1"
    assert records["İngilizce"]["sinavlar"][0]["puan"] == 6.5


def test_certificate_analysis_integration():
    from cv_analyzer import analyze_cv

    document = Document()
    document.add_paragraph("SERTİFİKALAR")
    document.add_paragraph("İlk Yardım Sertifikası | Kurum: ABC")
    buffer = BytesIO()
    document.save(buffer)
    result = analyze_cv("test_cv.docx", buffer.getvalue(), [])
    assert result["sertifikalar"] == ["İlk Yardım Sertifikası"]
    assert result["sertifika_detaylari"][0]["kurum"] == "ABC"


def test_activity_analysis_integration():
    from cv_analyzer import analyze_cv
    document = Document()
    document.add_paragraph('PROJELER')
    document.add_paragraph('CV sistemi | Rol: Geliştirici | Teknolojiler: Python, SQL')
    buffer = BytesIO()
    document.save(buffer)
    result = analyze_cv('test_cv.docx', buffer.getvalue(), [])
    assert result['faaliyet_detaylari'][0]['gorev'] == 'Geliştirici'
    assert result['deneyim_ozeti']['profesyonel_deneyim_ay'] is None
