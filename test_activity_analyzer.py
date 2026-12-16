import pytest
from activity_analyzer import extract_activity_records


@pytest.mark.parametrize('heading,category', [('PROJELER','Proje'), ('GÖNÜLLÜLÜK','Gönüllülük'), ('BAŞARILAR','Başarı'), ('YAYINLAR','Yayın'), ('ÖĞRENCİ TOPLULUKLARI','Topluluk faaliyeti'), ('PROJECTS','Proje'), ('AWARDS','Başarı'), ('STUDENT CLUBS','Topluluk faaliyeti')])
def test_categories(heading, category):
    assert extract_activity_records(heading+'\nÖrnek çalışma')[0]['tur'] == category


def test_fields():
    line = 'CV sistemi | Rol: Geliştirici | Kurum: Üniversite | Tarih: 2025 | Teknolojiler: Python, SQL | Açıklama: Veri işleme'
    r = extract_activity_records('PROJELER\n'+line)[0]
    assert (r['ad'], r['gorev'], r['kurum'], r['tarih'], r['beceriler'], r['aciklama']) == ('CV sistemi','Geliştirici','Üniversite','2025',['Python','SQL'],'Veri işleme')
    assert r['kanitlar'] == [line]


def test_multiline():
    r = extract_activity_records('PROJELER\nÖrnek proje\nRol: Tasarımcı\nTarih: 2024')[0]
    assert r['gorev'] == 'Tasarımcı' and r['tarih'] == '2024'


@pytest.mark.parametrize('text', ['PROJELER\nProje yapmayı planlıyorum','REFERANSLAR\nÖrnek proje','EĞİTİM\nÖrnek proje',''])
def test_exclusions(text):
    assert extract_activity_records(text) == []


def test_multiple():
    records = extract_activity_records('PROJELER\nBirinci proje\nRol: Analist\nİkinci proje\nRol: Tasarımcı')
    assert [r['gorev'] for r in records] == ['Analist','Tasarımcı']


def test_duplicate():
    assert len(extract_activity_records('PROJELER\nÖrnek proje\nÖrnek proje')) == 1


def test_missing():
    r = extract_activity_records('PROJELER\nÖrnek proje')[0]
    assert r['gorev'] is None and r['tarih'] is None and r['beceriler'] == []
