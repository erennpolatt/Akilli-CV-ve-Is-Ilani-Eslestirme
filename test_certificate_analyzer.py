import pytest
from datetime import date
from certificate_analyzer import detect_certificates, extract_certificate_records


@pytest.mark.parametrize('text, name, kind', [
    ('SERTİFİKALAR\nİlk Yardım Sertifikası', 'İlk Yardım Sertifikası', 'Sertifika/Belge'),
    ('CERTIFICATIONS\nAWS Certified Developer', 'AWS Certified Developer', 'Belirtilmemiş'),
    ('KURSLAR\nİleri Excel Eğitimi', 'İleri Excel Eğitimi', 'Eğitim/Kurs'),
    ('MESLEKİ YETERLİLİK BELGELERİ\nKaynakçı Seviye 3', 'Kaynakçı Seviye 3', 'Mesleki yeterlilik'),
    ('LICENSES\nProfessional License', 'Professional License', 'Lisans/Ruhsat'),
    ('Hakkımda\nİlk Yardım Sertifikası', 'İlk Yardım Sertifikası', 'Sertifika/Belge'),
    ('Certificates: Food Safety Certificate', 'Food Safety Certificate', 'Sertifika/Belge'),
])
def test_types(text, name, kind):
    record, = extract_certificate_records(text)
    assert record['ad'] == name
    assert record['tur'] == kind


@pytest.mark.parametrize('text', [
    'Sertifikalar\nİlk yardım sertifikası almak istiyorum',
    'Sertifikalar\nSertifikam yok',
    'Certificates\nPlanning to obtain a certificate',
    'Certificates\nFood safety certificate required',
    'Referanslar\nİlk yardım sertifikası',
    'İLETİŞİM BİLGİLERİ\nCertificate',
    'Eğitim\nLisans mezunu',
    'Sertifikalar\nÖrnek CV',
])
def test_exclusions(text):
    assert extract_certificate_records(text) == []


def test_metadata():
    record, = extract_certificate_records('Certificates\nSafety Certificate | Issuer: ABC | Issue date: 2024-01-01\nExpiry: 2027-01-01', date(2026, 1, 1))
    assert record['kurum'] == 'ABC'
    assert record['verilis_tarihi'] == '2024-01-01'
    assert record['gecerlilik_tarihi'] == '2027-01-01'
    assert len(record['kanitlar']) == 2


def test_expired():
    text = 'Certificates\nSafety Certificate | Expiry: 2024-01-01'
    assert extract_certificate_records(text, date(2026, 1, 1))[0]['durum'] == 'Geçersiz/Süresi dolmuş'


def test_ongoing():
    text = 'Certificates\nSafety course (in progress)'
    assert extract_certificate_records(text)[0]['durum'] == 'Devam ediyor/Tamamlanmamış'
    assert detect_certificates(text) == []


def test_duplicate():
    assert len(extract_certificate_records('Sertifikalar\nİlk Yardım Sertifikası\nİLK YARDIM SERTİFİKASI')) == 1


def test_separate_issuers():
    records = extract_certificate_records('Certificates\nSafety Certificate | Issuer: ABC\nSafety Certificate | Issuer: XYZ')
    assert [r['kurum'] for r in records] == ['ABC', 'XYZ']


def test_conflicting_metadata():
    record, = extract_certificate_records('Certificates\nSafety Certificate | Issuer: ABC\nIssuer: XYZ')
    assert record['celiskili_bilgi']


def test_missing_metadata():
    record, = extract_certificate_records('Certificates\nSafety Certificate')
    assert record['kurum'] is None and record['gecerlilik_tarihi'] is None


def test_legacy():
    assert detect_certificates('Sertifikalar\nİleri Excel Eğitimi\nGoogle Veri Analizi Sertifikası') == ['İleri Excel Eğitimi', 'Google Veri Analizi Sertifikası']
