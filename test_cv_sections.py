import pytest

from cv_sections import split_cv_sections


def test_education_and_experience():
    cv_text = (
        "EĞİTİM\n"
        "Hemşirelik Lisans\n"
        "İŞ DENEYİMİ\n"
        "Yoğun bakım hemşiresi"
    )

    sections = split_cv_sections(cv_text)

    assert sections["education"] == ["Hemşirelik Lisans"]
    assert sections["experience"] == ["Yoğun bakım hemşiresi"]


@pytest.mark.parametrize(
    "skill",
    [
        "Hasta bakımı",
        "Finansal analiz",
        "Teknik çizim",
        "Psikolojik değerlendirme",
        "Kaynak işlemleri",
        "Arkeolojik kazı",
        "Python",
    ],
)
def test_profession_independent_skills(skill):
    sections = split_cv_sections(f"BECERİLER\n{skill}")

    assert sections["skills"] == [skill]


def test_unclassified_information():
    cv_text = "Mesleki geçmiş hakkında ek bilgiler"

    sections = split_cv_sections(cv_text)

    assert sections["other"] == [cv_text]


def test_empty_cv():
    sections = split_cv_sections("")

    assert all(not content for content in sections.values())


def test_inline_heading():
    sections = split_cv_sections("Beceriler: Hasta bakımı")

    assert sections["skills"] == ["Hasta bakımı"]


def test_repeated_sections():
    cv_text = (
        "BECERİLER\n"
        "İletişim\n"
        "EĞİTİM\n"
        "Lisans\n"
        "BECERİLER\n"
        "Takım çalışması"
    )

    sections = split_cv_sections(cv_text)

    assert sections["skills"] == [
        "İletişim",
        "Takım çalışması",
    ]

def test_bulleted_skill_is_not_heading():
    cv_text = (
        "BECERİLER\n"
        "• İşe alım\n"
        "• Eğitim\n"
        "• Personel yönetimi"
    )

    sections = split_cv_sections(cv_text)

    assert sections["skills"] == [
        "• İşe alım",
        "• Eğitim",
        "• Personel yönetimi",
    ]

    assert sections["education"] == []

def test_numbered_section_headings():
    cv_text = (
        "1. Eğitim\n"
        "Mimarlık Lisans\n"
        "2) İş Deneyimi\n"
        "Proje mimarı\n"
        "3. Beceriler\n"
        "Teknik çizim\n"
        "4) Yabancı Diller\n"
        "İngilizce B2"
    )

    sections = split_cv_sections(cv_text)

    assert sections["education"] == ["Mimarlık Lisans"]
    assert sections["experience"] == ["Proje mimarı"]
    assert sections["skills"] == ["Teknik çizim"]
    assert sections["languages"] == ["İngilizce B2"]

@pytest.mark.parametrize(
    "heading, section",
    [
        ("E Ğ İ T İ M", "education"),
        ("İŞ DENEYİMİ ——", "experience"),
        ("**BECERİLER**", "skills"),
        ("YABANCI DİLLER |", "languages"),
        ("[SERTİFİKALAR]", "certificates"),
    ],
)
def test_formatted_section_headings(heading, section):
    sections = split_cv_sections(
        f"{heading}\nÖrnek içerik"
    )

    assert sections[section] == ["Örnek içerik"]

@pytest.mark.parametrize(
    "heading",
    ["İletişim", "İLETİŞİM", "Contact"],
)
def test_contact_heading_with_context(heading):
    cv_text = (
        f"{heading}\n"
        "E-posta: aday@example.com\n"
        "Telefon: 0500 000 00 00\n"
        "BECERİLER\n"
        "Takım çalışması\n"
        "İletişim"
    )

    sections = split_cv_sections(cv_text)

    assert sections["contact"] == [
        "E-posta: aday@example.com",
        "Telefon: 0500 000 00 00",
    ]

    assert sections["skills"] == [
        "Takım çalışması",
        "İletişim",
    ]

def test_contact_information_without_heading():
    cv_text = (
        "Deniz Kaya\n"
        "E-posta: deniz@example.com\n"
        "Telefon: 0500 000 00 00\n"
        "EĞİTİM\n"
        "İşletme Lisans\n"
        "BECERİLER\n"
        "Finansal analiz"
    )

    sections = split_cv_sections(cv_text)

    assert sections["contact"] == [
        "E-posta: deniz@example.com",
        "Telefon: 0500 000 00 00",
    ]

    assert sections["education"] == ["İşletme Lisans"]
    assert sections["skills"] == ["Finansal analiz"]
    assert sections["other"] == ["Deniz Kaya"]

def test_reference_contact_information():
    cv_text = (
        "Deniz Kaya\n"
        "E-posta: deniz@example.com\n"
        "Telefon: 0500 000 00 00\n"
        "İŞ DENEYİMİ\n"
        "Finans uzmanı\n"
        "REFERANSLAR\n"
        "Ahmet Yılmaz\n"
        "E-posta: ahmet@example.com\n"
        "Telefon: 0500 111 11 11"
    )

    sections = split_cv_sections(cv_text)

    assert sections["contact"] == [
        "E-posta: deniz@example.com",
        "Telefon: 0500 000 00 00",
    ]

    assert sections["references"] == [
        "Ahmet Yılmaz",
        "E-posta: ahmet@example.com",
        "Telefon: 0500 111 11 11",
    ]

    assert sections["experience"] == [
        "Finans uzmanı"
    ]

@pytest.mark.parametrize(
    "heading, section",
    [
        ("Eğitim Geçmişi", "education"),
        ("Employment History", "experience"),
        ("Professional Background", "experience"),
        ("Internship Experience", "internships"),
        ("Core Competencies", "skills"),
        ("Soft Skills", "skills"),
        ("Foreign Languages", "languages"),
        ("Professional Certifications", "certificates"),
        ("Professional Licenses", "qualifications"),
        ("Academic Projects", "projects"),
        ("Volunteer Experience", "volunteering"),
        ("Honors and Awards", "achievements"),
        ("Research Publications", "publications"),
        ("Professional References", "references"),
        ("Personal Interests", "interests"),
        ("Career Objective", "summary"),
    ],
)
def test_extended_section_headings(heading, section):
    sections = split_cv_sections(
        f"{heading}\nÖrnek içerik"
    )

    assert sections[section] == ["Örnek içerik"]

@pytest.mark.parametrize(
    "education",
    [
        "İstanbul Üniversitesi - İşletme Lisans (2020-2024)",
        "Ankara Üniversitesi - Hemşirelik Lisans",
        "University of Oxford - Bachelor's Degree",
        "İstanbul Teknik Üniversitesi - Mimarlık Yüksek Lisans",
    ],
)
def test_education_without_heading(education):
    cv_text = (
        "Deniz Kaya\n"
        "deniz@example.com\n"
        f"{education}\n"
        "BECERİLER\n"
        "Takım çalışması"
    )

    sections = split_cv_sections(cv_text)

    assert sections["education"] == [education]
    assert sections["other"] == ["Deniz Kaya"]
    assert sections["skills"] == ["Takım çalışması"]

@pytest.mark.parametrize(
    "information",
    [
        "Ankara Üniversitesi - Muhasebe Uzmanı",
        "University Hospital - Nurse",
        "Lisans yönetimi",
        "Yüksek lisans yapmayı hedefliyorum",
        "Üniversite öğrencilerine eğitim verdim",
        "Master of ceremonies",
    ],
)
def test_ambiguous_education_information(information):
    sections = split_cv_sections(information)

    assert sections["education"] == []
    assert sections["other"] == [information]

@pytest.mark.parametrize(
    "degree, experience, skill, certificate",
    [
        (
            "Hemşirelik Lisans",
            "Yoğun bakım hemşiresi",
            "Hasta bakımı",
            "Temel yaşam desteği",
        ),
        (
            "İşletme Lisans",
            "Finans uzmanı",
            "Finansal analiz",
            "Genel muhasebe",
        ),
        (
            "Mimarlık Lisans",
            "Proje mimarı",
            "Teknik çizim",
            "BIM eğitimi",
        ),
        (
            "Psikoloji Lisans",
            "Klinik psikolog",
            "Psikolojik değerlendirme",
            "Aile danışmanlığı",
        ),
        (
            "Bilgisayar Mühendisliği",
            "Yazılım geliştirici",
            "Python",
            "Bulut bilişim",
        ),
    ],
)
def test_complete_professional_cv(
    degree, experience, skill, certificate
):
    cv_text = (
        f"EĞİTİM\n{degree}\n"
        f"İŞ DENEYİMİ\n{experience}\n"
        f"BECERİLER\n{skill}\n"
        f"SERTİFİKALAR\n{certificate}\n"
        "YABANCI DİLLER\nİngilizce B2"
    )

    sections = split_cv_sections(cv_text)

    assert sections["education"] == [degree]
    assert sections["experience"] == [experience]
    assert sections["skills"] == [skill]
    assert sections["certificates"] == [certificate]
    assert sections["languages"] == ["İngilizce B2"]