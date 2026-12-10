import pytest

from skill_analyzer import extract_skills


@pytest.mark.parametrize("text, expected", [
    ("BECERİLER\nHasta bakımı, Triyaj", ["Hasta bakımı", "Triyaj"]),
    ("BECERİLER\nFinansal analiz; Risk modelleme", ["Finansal analiz", "Risk modelleme"]),
    ("Skills\nC++, C#, .NET, Node.js", ["C++", "C#", ".NET", "Node.js"]),
    ("Skills\nResearch and development | Technical drawing", ["Research and development", "Technical drawing"]),
    ("BECERİLER\n• Seramik restorasyonu\n• Toprak analizi", ["Seramik restorasyonu", "Toprak analizi"]),
    ("BECERİLER\nTakım çalışması\nTAKIM ÇALIŞMASI", ["Takım çalışması"]),
    ("BECERİLER\nPython bilmiyorum; SQL", ["SQL"]),
    ("Skills\nLearning Python; Excel", ["Excel"]),
    ("BECERİLER\nAutoCAD öğrenmek istiyorum", []),
    ("Skills\nNo experience with Java", []),
    ("EĞİTİM\nMimarlık\nREFERANSLAR\nPython", []),
    ("", []),
    ("BECERİLER\n123; aday@example.com; https://example.com", []),
    ("BECERİLER\nKlinik değerlendirme ve raporlama", ["Klinik değerlendirme ve raporlama"]),
])
def test_explicit_skills(text, expected):
    assert [r["beceri"] for r in extract_skills(text)] == expected


def test_skill_evidence():
    result, = extract_skills("BECERİLER\nExcel\nEXCEL")
    assert result == {
        "beceri": "Excel",
        "kaynak": "skills",
        "durum": "Açıkça belirtilmiş",
        "kanitlar": ["Excel", "EXCEL"],
    }


@pytest.mark.parametrize("text, expected", [
    ("PROJELER\nPython kullanarak uygulama geliştirdim.", ["Python"]),
    ("İŞ DENEYİMİ\nExcel kullanarak finansal raporlar hazırladım.", ["Excel"]),
    ("İŞ DENEYİMİ\nHasta takibi konusunda deneyim sahibiyim.", ["Hasta takibi"]),
    ("Work Experience\nExperienced in risk management.", ["risk management"]),
    ("Projects\nSkilled in ceramic restoration.", ["ceramic restoration"]),
    ("PROJELER\nPython kullanarak uygulama geliştirmedim.", []),
    ("Projects\nNot experienced in Python.", []),
    ("PROJELER\nExcel kullanarak rapor hazırlamayı planlıyorum.", []),
    ("REFERANSLAR\nSkilled in Python.", []),
    ("EĞİTİM\nPython kullanarak uygulama geliştirdim.", []),
])
def test_contextual_skills(text, expected):
    from skill_analyzer import extract_contextual_skills
    assert [r["beceri"] for r in extract_contextual_skills(text)] == expected


def test_combined_skill_profile():
    from skill_analyzer import build_skill_profile
    records = build_skill_profile(
        "BECERİLER\nExcel\nPROJELER\nEXCEL kullanarak rapor hazırladım.\n"
        "Python kullanarak uygulama geliştirdim."
    )
    assert len(records) == 2
    assert records[0]["durum"] == "Açıkça belirtilmiş"
    assert len(records[0]["kanitlar"]) == 2
    assert records[1]["durum"] == "Bağlamsal aday"


@pytest.mark.parametrize("text, name, category", [
    ("Teamwork", "Takım çalışması", "Kişisel"),
    ("Problem-solving", "Problem çözme", "Kişisel"),
    ("Patient care", "Hasta bakımı", "Teknik"),
    ("Microsoft Excel", "Excel", "Teknik"),
    ("SQL", "SQL", "Teknik"),
    ("Seramik restorasyonu", "Seramik restorasyonu", "Belirtilmemiş"),
])
def test_enriched_skill_category(text, name, category):
    from skill_analyzer import enrich_skill_profile
    record, = enrich_skill_profile(f"Skills\n{text}")
    assert record["beceri"] == name
    assert record["kategori"] == category
    assert record["orijinal_ifadeler"] == [text]


def test_alias_merge_preserves_evidence():
    from skill_analyzer import enrich_skill_profile
    record, = enrich_skill_profile("Skills\nTeamwork\nTakım çalışması\nEkip çalışması")
    assert len(record["kanitlar"]) == 3
    assert len(record["orijinal_ifadeler"]) == 3
    assert record["kanit_duzeyi"] == "Doğrudan beyan"


def test_contextual_evidence_level():
    from skill_analyzer import enrich_skill_profile
    record, = enrich_skill_profile("Projects\nSkilled in patient care.")
    assert record["beceri"] == "Hasta bakımı"
    assert record["kanit_duzeyi"] == "Bağlamsal aday"


def test_alias_does_not_promote_context():
    from skill_analyzer import enrich_skill_profile
    record, = enrich_skill_profile("Skills\nHasta bakımı\nProjects\nSkilled in patient care.")
    assert record["kanit_duzeyi"] == "Doğrudan beyan"
    assert len(record["kanitlar"]) == 2


def test_unknown_skill_retained():
    from skill_analyzer import enrich_skill_profile
    records = enrich_skill_profile("BECERİLER\nArkeolojik kazı; Seramik restorasyonu")
    assert [r["beceri"] for r in records] == ["Arkeolojik kazı", "Seramik restorasyonu"]
