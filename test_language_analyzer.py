import pytest
from language_analyzer import detect_languages, extract_language_records


@pytest.mark.parametrize('text, expected', [
    ('İngilizce B2', [('İngilizce','B2')]),
    ('English – Advanced', [('İngilizce','İleri')]),
    ('German – Beginner', [('Almanca','Başlangıç')]),
    ('Turkish – Native', [('Türkçe','Ana dil')]),
    ('İngilizce B2, Almanca A1', [('İngilizce','B2'),('Almanca','A1')]),
    ('English B2 German A1', [('İngilizce','B2'),('Almanca','A1')]),
    ('İspanyolca', [('İspanyolca','Belirtilmemiş')]),
    ('English upper intermediate', [('İngilizce','Orta üstü')]),
    ('French fluent', [('Fransızca','Akıcı')]),
    ('Polish A2', [('Lehçe','A2')]),
    ('İngilizce öğrenmek istiyorum', []),
    ('I do not know English', []),
    ('German learning', []),
    ('Python SQL', []),
    ('English B2\nİngilizce B2', [('İngilizce','B2')]),
    ('English B2\nEnglish C1', [('İngilizce','Çelişkili beyan')]),
    ('English B2; German learning', [('İngilizce','B2')]),
])
def test_languages(text, expected):
    assert [(r['dil'],r['seviye']) for r in detect_languages(text)] == expected


@pytest.mark.parametrize('text, name, score', [('IELTS 6.5','İngilizce',6.5),('IELTS 6,5','İngilizce',6.5),('TOEFL iBT 95','İngilizce',95),('Almanca YDS 80','Almanca',80),('YDS 75','Belirtilmemiş',75)])
def test_exam(text,name,score):
    record = extract_language_records(text)[0]
    assert record['dil'] == name
    assert record['sinavlar'][0]['puan'] == score
    assert record['seviye'] == 'Belirtilmemiş'
    assert record['kanitlar'] == [text]


def test_invalid_ielts():
    assert extract_language_records('IELTS 12') == []

