from io import BytesIO

import numpy as np
import pytest
from docx import Document

import matching_engine as me
import semantic_analyzer as sa
from cv_analyzer import analyze_cv


def document_bytes(text):
    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def job(required=None, preferred=None, **extra):
    return {'baslik': 'Örnek ilan', 'gereken_yetenekler': required, 'tercih_edilen_yetenekler': preferred, **extra}


def no_model():
    pytest.fail('Bu senaryoda model yüklenmemeli.')


@pytest.mark.parametrize('skills', ['Python, SQL', 'Hasta bakımı, Triyaj', 'Teknik çizim, AutoCAD', 'Genel muhasebe, Excel', 'Seramik restorasyonu, Arkeolojik kazı', 'C++, C#, .NET'])
def test_profession_independent_exact_matches(monkeypatch, skills):
    monkeypatch.setattr(sa, 'get_model', no_model)
    result = me.match_cv_to_job('cv.docx', document_bytes('BECERİLER\n' + skills), job(skills))
    assert result['zorunlu_beceriler']['eslesen'] == skills.split(', ')
    assert result['zorunlu_beceriler']['toplam'] == len(skills.split(', '))
    assert result['tercih_edilen_beceriler']['toplam'] == 0


def test_required_and_preferred_separate(monkeypatch):
    monkeypatch.setattr(sa, 'get_model', no_model)
    result = me.match_cv_to_job('cv.docx', document_bytes('BECERİLER\nPython, SQL, Excel'), job('Python, SQL', 'Excel, python'))
    assert result['zorunlu_beceriler']['eslesen'] == ['Python', 'SQL']
    assert result['tercih_edilen_beceriler']['eslesen'] == ['Excel']


def test_alias_requires_review(monkeypatch):
    monkeypatch.setattr(sa, 'get_model', no_model)
    result = me.match_cv_to_job('cv.docx', document_bytes('BECERİLER\nTeamwork'), job('Takım çalışması'))
    group = result['zorunlu_beceriler']
    assert group['eslesen'] == []
    assert group['olasi'] == ['Takım çalışması']
    assert group['detaylar'][0]['inceleme_gerekli'] is True
    assert group['detaylar'][0]['ilgili_cv_metni'] == 'Teamwork'


def test_alias_not_counted_twice(monkeypatch):
    monkeypatch.setattr(sa, 'get_model', no_model)
    result = me.match_cv_to_job('cv.docx', document_bytes('BECERİLER\nTeamwork'), job('Teamwork, Takım çalışması', 'ekip çalışması'))
    assert result['zorunlu_beceriler']['toplam'] == 1
    assert result['tercih_edilen_beceriler']['toplam'] == 0


@pytest.mark.parametrize('text,skill', [('SQL bilmiyorum', 'SQL'), ('SQL öğrenmek istiyorum', 'SQL'), ('REFERANSLAR\nSQL', 'SQL'), ('Hasta bakımı', 'Hasta teşhisi'), ('JavaScript', 'Java')])
def test_insufficient_evidence(monkeypatch, text, skill):
    monkeypatch.setattr(sa, 'get_model', no_model)
    result = me.match_cv_to_job('cv.docx', document_bytes(text), job(skill))
    assert result['zorunlu_beceriler']['yetersiz_kanit'] == [skill]
    assert result['zorunlu_beceriler']['eslesen'] == []


@pytest.mark.parametrize('score,status', [(0.8, 'olasi'), (0.3, 'yetersiz_kanit')])
def test_semantic_model_path(monkeypatch, score, status):
    class Model:
        def encode(self, texts, normalize_embeddings=True):
            return np.array([[1., 0.] if t == 'Seramik onarımı' else [score, (1-score**2)**0.5] for t in texts])
    monkeypatch.setattr(sa, 'get_model', lambda: Model())
    result = me.match_cv_to_job('cv.docx', document_bytes('Seramik onarımı'), job(None, 'Seramik restorasyonu'))
    group = result['tercih_edilen_beceriler']
    assert group[status] == ['Seramik restorasyonu']
    assert group['detaylar'][0]['benzerlik'] == score
    assert group['detaylar'][0]['ilgili_cv_metni'] == 'Seramik onarımı'


def test_passive_job_rejected_before_reading(monkeypatch):
    monkeypatch.setattr(me, 'analyze_cv', lambda *a: pytest.fail('CV okunmamalı.'))
    with pytest.raises(ValueError, match='Pasif'):
        me.match_cv_to_job('cv.docx', b'', job('Python', aktif_mi=0))


def test_empty_requirements(monkeypatch):
    monkeypatch.setattr(sa, 'get_model', no_model)
    result = me.match_cv_to_job('cv.docx', document_bytes('BECERİLER\nPython'), job())
    assert result['zorunlu_beceriler']['toplam'] == result['tercih_edilen_beceriler']['toplam'] == 0


def test_reuse_analyzed_cv(monkeypatch):
    monkeypatch.setattr(sa, 'get_model', no_model)
    candidate = analyze_cv('cv.docx', document_bytes('BECERİLER\nPython, SQL'), [])
    monkeypatch.setattr(me, 'analyze_cv', lambda *a: pytest.fail('CV tekrar okunmamalı.'))
    assert me.match_analyzed_cv(candidate, job('Python'))['zorunlu_beceriler']['eslesen'] == ['Python']
    assert me.match_analyzed_cv(candidate, job('SQL'))['zorunlu_beceriler']['eslesen'] == ['SQL']


def test_missing_analysis_rejected():
    with pytest.raises(ValueError):
        me.match_analyzed_cv({}, job('Python'))


def test_missing_result_not_silently_classified():
    with pytest.raises(ValueError, match='eksik'):
        me.build_match_result(me.prepare_job(job('Python')), [])


def test_single_analysis_call(monkeypatch):
    calls = []
    original = me.analyze_cv
    def traced(name, data, requirements):
        calls.append(requirements)
        return original(name, data, requirements)
    monkeypatch.setattr(me, 'analyze_cv', traced)
    monkeypatch.setattr(sa, 'get_model', no_model)
    me.match_cv_to_job('cv.docx', document_bytes('BECERİLER\nPython, SQL'), job('Python', 'SQL'))
    assert calls == [['Python', 'SQL']]
