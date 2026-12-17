import pytest
from job_analyzer import analyze_job, parse_skills


@pytest.mark.parametrize('value,expected', [
    ('Python, SQL, Git', ['Python', 'SQL', 'Git']),
    (' C++, C#, .NET, CI/CD ', ['C++', 'C#', '.NET', 'CI/CD']),
    ('Python, python, PYTHON', ['Python']),
    ('İletişim; iletişim\nHasta bakımı', ['İletişim', 'Hasta bakımı']),
    (None, []),
    (' , ; ', []),
    (['Teknik çizim', 'AutoCAD'], ['Teknik çizim', 'AutoCAD']),
])
def test_parse_skills(value, expected):
    assert parse_skills(value) == expected


@pytest.mark.parametrize('title,skills', [
    ('Hemşire', 'Hasta bakımı, Triyaj'),
    ('Mimar', 'Teknik çizim, AutoCAD'),
    ('Muhasebeci', 'Genel muhasebe, Excel'),
    ('Arkeolog', 'Arkeolojik kazı, Seramik restorasyonu'),
    ('Junior Python Backend Geliştirici', 'Python, SQL, Git, REST API, FastAPI'),
])
def test_profession_independent(title, skills):
    result = analyze_job({'baslik': title, 'gereken_yetenekler': skills})
    assert result['baslik'] == title
    assert result['gereken_yetenekler'] == skills.split(', ')


def test_required_preferred_overlap():
    result = analyze_job({'baslik': 'Analist', 'gereken_yetenekler': 'SQL, Excel', 'tercih_edilen_yetenekler': 'sql, Power BI'})
    assert result['tercih_edilen_yetenekler'] == ['Power BI']


@pytest.mark.parametrize('years,months', [(0, 0), (1, 12), (3, 36), (0.5, 6), (None, None)])
def test_experience(years, months):
    assert analyze_job({'baslik': 'Analist', 'min_deneyim_yil': years})['min_deneyim_ay'] == months


@pytest.mark.parametrize('value', [-1, 'invalid', float('nan'), float('inf'), True])
def test_invalid_experience(value):
    with pytest.raises(ValueError):
        analyze_job({'baslik': 'Analist', 'min_deneyim_yil': value})


def test_missing_requirements():
    result = analyze_job({'baslik': 'Stajyer'})
    assert result['egitim_seviyesi'] is None
    assert result['min_deneyim_ay'] is None
    assert result['gereken_yetenekler'] == []
    assert result['tercih_edilen_yetenekler'] == []


def test_inactive_job():
    assert analyze_job({'baslik': 'Analist', 'aktif_mi': 0})['aktif_mi'] is False


def test_invalid_title():
    with pytest.raises(ValueError):
        analyze_job({'baslik': ' '})


def test_invalid_skill_type():
    with pytest.raises(ValueError):
        parse_skills(['Python', 123])


def test_invalid_active():
    with pytest.raises(ValueError):
        analyze_job({'baslik': 'Analist', 'aktif_mi': 2})


def test_preserve_metadata_and_input():
    job = {'id': 4, 'baslik': 'Analist', 'sirket': 'Örnek', 'departman': 'Finans', 'lokasyon': 'Adana', 'calisma_sekli': 'Hibrit', 'deneyim_seviyesi': 'Junior', 'egitim_seviyesi': 'Lisans', 'min_deneyim_yil': 1, 'gereken_yetenekler': 'SQL, Excel', 'tercih_edilen_yetenekler': None, 'aciklama': 'Rapor hazırlama', 'maas_araligi': 'Belirtilmedi', 'aktif_mi': 1, 'olusturulma_tarihi': '2026-12-12'}
    original = job.copy()
    result = analyze_job(job)
    assert job == original
    for key in ('id', 'baslik', 'sirket', 'departman', 'lokasyon', 'calisma_sekli', 'deneyim_seviyesi', 'egitim_seviyesi', 'aciklama', 'maas_araligi', 'olusturulma_tarihi'):
        assert result[key] == original[key]
