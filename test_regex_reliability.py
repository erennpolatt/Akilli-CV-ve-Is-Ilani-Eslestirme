import pytest
from certificate_analyzer import extract_certificate_records
from language_analyzer import extract_language_records
from privacy_analyzer import mask_personal_data


@pytest.mark.parametrize('separator', [':', '=', '–', '-', ''])
def test_exam_separator_and_spacing(separator):
    record, = extract_language_records('TOEFL   iBT   ' + separator + '   95')
    assert record['sinavlar'][0]['puan'] == 95


def test_long_invalid_exam():
    assert extract_language_records('IELTS' + ' ' * 20000 + 'invalid') == []


def test_certificate_metadata_spacing():
    record, = extract_certificate_records('Certificates\nSafety Certificate\nIssuer   :   Example Institute')
    assert record['kurum'] == 'Example Institute'


@pytest.mark.parametrize('text, expected', [
    ('Ad Soyad:   Ornek Aday', 'Ad Soyad:   [GİZLİ]'),
    ('Name:   ', 'Name:  [GİZLİ]'),
    ('TC Kimlik No  :   12345678901', 'TC Kimlik No  :   [GİZLİ]'),
    ('national id 12345678901', 'national id [GİZLİ]'),
    ('aday@example.com', '[E-POSTA GİZLİ]'),
    ('a+b@sub.example.co.uk.', '[E-POSTA GİZLİ].'),
    ('a@b@c.com', 'a@[E-POSTA GİZLİ]'),
    ('a@b.com; c@d.org', '[E-POSTA GİZLİ]; [E-POSTA GİZLİ]'),
    ('a@b.c', 'a@b.c'),
    ('Python, SQL', 'Python, SQL'),
])
def test_privacy_masking(text, expected):
    assert mask_personal_data(text) == expected


def test_long_invalid_privacy_inputs():
    text = 'TC' + ' ' * 20000 + 'invalid\n' + 'a' * 20000 + '@' + 'b' * 20000
    assert mask_personal_data(text) == text
