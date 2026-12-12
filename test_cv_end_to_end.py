from io import BytesIO
import json

import pymupdf
import pytest
from docx import Document

from cv_analyzer import analyze_cv
import semantic_analyzer


def word_bytes(text):
    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


@pytest.mark.parametrize('text,skills,degree', [
    ('EĞİTİM\nİşletme Lisans\nBECERİLER\nFinansal analiz, Muhasebe', ['Finansal analiz', 'Muhasebe'], 'Lisans'),
    ('EĞİTİM\nHemşirelik Lisans\nBECERİLER\nHasta bakımı, Triyaj', ['Hasta bakımı', 'Triyaj'], 'Lisans'),
    ('EĞİTİM\nMimarlık Yüksek Lisans\nBECERİLER\nAutoCAD, Teknik çizim', ['AutoCAD', 'Teknik çizim'], 'Yüksek Lisans'),
    ('EDUCATION\nBachelor\'s Degree\nSKILLS\nPython, SQL, C++', ['Python', 'SQL', 'C++'], 'Lisans'),
    ('EĞİTİM\nLise mezunu\nBECERİLER\nKaynak işlemleri, Kalite kontrol', ['Kaynak işlemleri', 'Kalite kontrol'], 'Lise'),
    ('EĞİTİM\nArkeoloji Lisans\nBECERİLER\nArkeolojik kazı, Seramik restorasyonu', ['Arkeolojik kazı', 'Seramik restorasyonu'], 'Lisans'),
])
def test_professional_documents(text, skills, degree, monkeypatch):
    def unexpected_model():
        pytest.fail('Birebir eşleşmeler için model yüklenmemeli.')
    monkeypatch.setattr(semantic_analyzer, 'get_model', unexpected_model)
    result = analyze_cv('synthetic.docx', word_bytes(text), skills)
    assert degree in result['egitim']
    assert set(result['tespit_edilen_beceriler']) == set(skills)
    assert result['eksik_beceriler'] == []
    assert result['olasi_beceriler'] == []
    assert all(item['ilgili_cv_metni'] for item in result['anlamsal_analiz'])


def test_bank_experience_and_internship():
    text = 'İŞ DENEYİMİ\nABC Bankası - Finans uzmanı\n01/2020 - 01/2023\nSTAJLAR\nXYZ Bankası - Muhasebe stajyeri\n01/2019 - 07/2019\nBECERİLER\nExcel'
    result = analyze_cv('synthetic.docx', word_bytes(text), ['Excel'])
    assert result['deneyim_ozeti']['profesyonel_deneyim_ay'] == 36
    assert result['deneyim_ozeti']['staj_suresi_ay'] == 6


def test_student_activities_not_professional_experience():
    text = 'EĞİTİM\nİşletme Lisans\nPROJELER\nVeri sistemi | Rol: Analist | Teknolojiler: SQL\nÖĞRENCİ TOPLULUKLARI\nBilim kulübü | Rol: Başkan'
    result = analyze_cv('synthetic.docx', word_bytes(text), [])
    assert result['deneyim_ozeti']['profesyonel_deneyim_ay'] is None
    assert {r['tur'] for r in result['faaliyet_detaylari']} == {'Proje', 'Topluluk faaliyeti'}


def test_missing_information_not_invented():
    result = analyze_cv('synthetic.docx', word_bytes('BECERİLER\nSeramik restorasyonu'), [])
    for field in ('egitim_detaylari', 'deneyim_detaylari', 'yabanci_dil_detaylari', 'sertifika_detaylari', 'faaliyet_detaylari'):
        assert result[field] == []
    assert result['deneyim_ozeti']['profesyonel_deneyim_ay'] is None
    assert result['toplam_profil_becerisi'] == 1


def test_language_and_certificate_together():
    text = 'YABANCI DİLLER\nİngilizce B2, Almanca A1\nIELTS 6.5\nSERTİFİKALAR\nİlk Yardım Sertifikası | Kurum: ABC'
    result = analyze_cv('synthetic.docx', word_bytes(text), [])
    assert {r['dil']: r['seviye'] for r in result['yabanci_diller']} == {'İngilizce': 'B2', 'Almanca': 'A1'}
    assert result['sertifika_detaylari'][0]['kurum'] == 'ABC'


def test_private_data_not_in_returned_payload():
    text = 'Ad Soyad: Temsili Aday\nE-posta: synthetic@example.com\nTelefon: 0500 123 45 67\nBECERİLER\nSQL'
    result = analyze_cv('synthetic.docx', word_bytes(text), ['SQL'])
    serialized = json.dumps(result, ensure_ascii=False)
    for private in ('Temsili Aday', 'synthetic@example.com', '0500 123 45 67'):
        assert private not in serialized
    assert result['tespit_edilen_beceriler'] == ['SQL']


@pytest.mark.parametrize('text', ['SQL bilmiyorum', 'SQL öğrenmek istiyorum', 'REFERANSLAR\nSQL'])
def test_negative_or_third_party_evidence(text, monkeypatch):
    def unexpected_model():
        pytest.fail('Geçerli kanıt yokken model yüklenmemeli.')
    monkeypatch.setattr(semantic_analyzer, 'get_model', unexpected_model)
    result = analyze_cv('synthetic.docx', word_bytes(text), ['SQL'])
    assert result['tespit_edilen_beceriler'] == []
    assert result['olasi_beceriler'] == []
    assert result['eksik_beceriler'] == ['SQL']


def test_pdf_and_word_equivalent():
    text = 'EDUCATION\nBachelor\'s Degree\nSKILLS\nPython, SQL'
    with pymupdf.open() as document:
        page = document.new_page()
        for i, line in enumerate(text.splitlines()):
            page.insert_text((50, 50 + i * 30), line)
        pdf = document.tobytes()
    word = analyze_cv('synthetic.docx', word_bytes(text), ['Python', 'SQL'])
    result = analyze_cv('synthetic.pdf', pdf, ['Python', 'SQL'])
    for field in ('egitim', 'tespit_edilen_beceriler', 'beceri_profili'):
        assert result[field] == word[field]
