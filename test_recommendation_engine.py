import pytest
from recommendation_engine import development_report, analyze_gaps


def base():
    return {'zorunlu_beceriler': {'olasi': [], 'yetersiz_kanit': []}, 'tercih_edilen_beceriler': {'olasi': [], 'yetersiz_kanit': []}, 'egitim_uyumu': {'durum': 'Aranmıyor'}, 'deneyim_uyumu': {'durum': 'Aranmıyor'}, 'dil_uyumu': {'detaylar': []}, 'sertifika_uyumu': {'detaylar': []}}


@pytest.mark.parametrize('skill', ['POS cihazı', 'Hasta bakımı', 'Endodonti', 'Seramik restorasyonu', 'Sınıf yönetimi', 'Python', 'Kaynak', 'Gıda hijyeni', 'Genel muhasebe', 'Teknik çizim'])
def test_arbitrary_skill(skill):
    match = base()
    match['zorunlu_beceriler']['yetersiz_kanit'] = [skill]
    report = development_report(match)
    assert report['eksik_yetkinlikler'][0]['gereksinim'] == skill
    assert skill in report['gelisim_onerileri'][0]['oneri']
    assert 'varsa' in report['gelisim_onerileri'][0]['oneri']


def test_no_gaps():
    assert development_report(base()) == {'eksik_yetkinlikler': [], 'gelisim_onerileri': []}


def test_priority():
    match = base()
    match['zorunlu_beceriler']['olasi'] = ['A']
    match['tercih_edilen_beceriler']['yetersiz_kanit'] = ['B']
    match['egitim_uyumu'] = {'durum': 'Belirsiz', 'gereken_seviye': 'Lisans'}
    assert [g['gereksinim'] for g in analyze_gaps(match)] == ['A', 'Lisans', 'B']


def test_possible():
    match = base()
    match['zorunlu_beceriler']['olasi'] = ['Takım çalışması']
    assert 'somut örnek' in development_report(match)['gelisim_onerileri'][0]['oneri']


@pytest.mark.parametrize('months', [0, 12, None])
def test_experience(months):
    match = base()
    match['deneyim_uyumu'] = {'durum': 'Kısmi kanıt', 'eksik_ay': months}
    report = development_report(match)
    assert report['eksik_yetkinlikler'][0]['eksik_ay'] == months
    if months is not None:
        assert f'{months} ay' in report['gelisim_onerileri'][0]['oneri']


def test_language():
    match = base()
    match['dil_uyumu']['detaylar'] = [{'dil': 'İngilizce', 'seviye': 'B2', 'durum': 'Kanıt yok'}]
    assert 'B2' in development_report(match)['gelisim_onerileri'][0]['oneri']


def test_satisfied_language():
    match = base()
    match['dil_uyumu']['detaylar'] = [{'dil': 'İngilizce', 'durum': 'Karşılanıyor', 'inceleme_gerekli': False}]
    assert not analyze_gaps(match)


def test_certificate_review():
    match = base()
    match['sertifika_uyumu']['detaylar'] = [{'ad': 'İlk yardım', 'durum': 'Beyan eşleşiyor', 'inceleme_gerekli': True, 'uyum_yuzdesi': 100}]
    assert 'gerçekliğini' in development_report(match)['gelisim_onerileri'][0]['oneri']


def test_invalid_input():
    with pytest.raises(ValueError):
        analyze_gaps(None)
