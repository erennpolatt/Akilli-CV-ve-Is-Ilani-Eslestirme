import pytest
import numpy as np
import semantic_analyzer as sa
from cv_analyzer import detect_skills, hybrid_skill_analysis


@pytest.mark.parametrize('text', ['SQL bilmiyorum', 'SQL öğrenmek istiyorum', 'I do not know SQL', 'SQL required', 'SQL kullanmadım', 'SQL öğreniyorum', 'REFERANSLAR\nSQL', 'İLETİŞİM BİLGİLERİ\nSQL'])
def test_rejected_evidence(text):
    assert detect_skills(text, ['SQL']) == []
    assert hybrid_skill_analysis(text, ['SQL'])[0]['durum'] == 'Yetersiz kanit'


def test_exact_evidence():
    result = hybrid_skill_analysis('BECERİLER\nPython, SQL', ['SQL'])[0]
    assert result['ilgili_cv_metni'] == 'Python, SQL'
    assert result['durum'] == 'Birebir eslesme'


def test_mixed_statements():
    assert detect_skills('Python biliyorum; SQL bilmiyorum', ['Python', 'SQL']) == ['Python']


def test_special_symbols():
    assert detect_skills('C++, C#, .NET', ['C', 'C++', 'C#', '.NET']) == ['C++', 'C#', '.NET']


def test_alias():
    result = hybrid_skill_analysis('BECERİLER\nTeamwork', ['Takım çalışması'])[0]
    assert result['durum'] == 'Olasi eslesme'
    assert result['yontem'] == 'Beceri profili'


@pytest.mark.parametrize('score,expected', [(0.8,'Olasi eslesme'), (0.3,'Yetersiz kanit')])
def test_semantic_threshold(monkeypatch, score, expected):
    class Model:
        def encode(self, texts, normalize_embeddings=True):
            return np.array([[1., 0.] if t == 'Hasta takibi' else [score, (1-score**2)**0.5] for t in texts])
    monkeypatch.setattr(sa, 'get_model', lambda: Model())
    result = sa.semantic_skill_analysis('Hasta takibi', ['Klinik izleme'])[0]
    assert result['durum'] == expected
    assert result['ilgili_cv_metni'] == 'Hasta takibi'


def test_no_model_when_empty(monkeypatch):
    def fail():
        raise AssertionError('Model should not load')
    monkeypatch.setattr(sa, 'get_model', fail)
    assert sa.semantic_skill_analysis('SQL bilmiyorum', ['SQL'])[0]['benzerlik'] is None
    assert sa.semantic_skill_analysis('Python', []) == []
