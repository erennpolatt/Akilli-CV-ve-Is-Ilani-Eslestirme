import pytest
from cv_sections import split_cv_sections


@pytest.mark.parametrize('heading,section', [
    ('Is Deneyimi', 'experience'),
    ('IS DENEYIMI', 'experience'),
    ('İş Deneyimi', 'experience'),
    ('Experience', 'experience'),
    ('Egitim Gecmisi', 'education'),
    ('Yabanci Diller', 'languages'),
    ('Kisisel Bilgiler', 'contact'),
    ('Gonulluluk Calismalari', 'volunteering'),
    ('Basarilar ve Oduller', 'achievements'),
    ('Ogrenci Topluluklari', 'activities'),
    ('Akademik Yayinlar', 'publications'),
    ('Uzmanlik Alanlari', 'skills'),
])
def test_heading_variants(heading, section):
    content = 'Örnek içerik: Çağrı, çalışma, görüşme'
    assert split_cv_sections(f'{heading}\n{content}')[section] == [content]


def test_inline_heading_preserves_original_content():
    assert split_cv_sections('Is Deneyimi: Çağrı Merkezi Uzmanı')['experience'] == ['Çağrı Merkezi Uzmanı']


def test_contact_skill_not_misclassified():
    for word in ('İletişim', 'Iletisim'):
        sections = split_cv_sections(f'Beceriler\n{word}\nPython')
        assert sections['skills'] == [word, 'Python']
        assert not sections['contact']


def test_contact_heading_with_email():
    assert split_cv_sections('Iletisim\nEmail: test@example.com')['contact'] == ['Email: test@example.com']


def test_body_sentence_not_a_heading():
    text = 'Is Deneyimi alaninda calistim'
    assert split_cv_sections(f'Profil\n{text}')['summary'] == [text]


def test_contact_context_stops_at_ascii_heading():
    sections = split_cv_sections('Beceriler\nIletisim\nKisisel Bilgiler\nEmail: test@example.com')
    assert sections['skills'] == ['Iletisim']
    assert sections['contact'] == ['Email: test@example.com']
