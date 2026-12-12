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


@pytest.mark.parametrize('text,expected', [
    ('Hastaların günlük bakımını gerçekleştirdim', 'Hastaların günlük bakımını'),
    ('Şirketin mali tablolarını analiz ettim', 'Şirketin mali tablolarını analiz'),
    ('Excel kullanarak rapor hazırladım', 'Excel'),
    ('Managed inventory records', 'inventory records'),
    ('Worked effectively with team members', 'team members'),
])
def test_skill_focus_phrases(text, expected):
    from skill_analyzer import skill_focus_phrases
    assert expected in skill_focus_phrases(text)


def test_focus_preserves_original_evidence(monkeypatch):
    class Model:
        def encode(self, texts, normalize_embeddings=True):
            return np.array([[0., 1.] if t == 'Managed inventory records' else [1., 0.] for t in texts])
    monkeypatch.setattr(sa, 'get_model', lambda: Model())
    result = sa.semantic_skill_analysis('Managed inventory records', ['Stok kaydı'])[0]
    assert result['durum'] == 'Olasi eslesme'
    assert result['ilgili_cv_metni'] == 'Managed inventory records'
    assert result['analiz_edilen_ifade'] == 'inventory records'


def test_batch_encoding_once(monkeypatch):
    calls = []
    class Model:
        def encode(self, texts, normalize_embeddings=True):
            calls.append(texts)
            return np.array([[1., 0.] for t in texts])
    monkeypatch.setattr(sa, 'get_model', lambda: Model())
    sa.semantic_skill_analysis('Managed inventory records', ['Stok kaydı', 'Stok kaydı', 'Excel'])
    assert len(calls) == 1
    assert len(calls[0]) == len(set(calls[0]))


@pytest.mark.parametrize('text', ['SQL bilmiyorum', 'AutoCAD öğrenmek istiyorum'])
def test_no_focus_for_rejected_evidence(monkeypatch, text):
    def fail():
        raise AssertionError('Model should not load')
    monkeypatch.setattr(sa, 'get_model', fail)
    assert sa.semantic_skill_analysis(text, ['SQL'])[0]['durum'] == 'Yetersiz kanit'

@pytest.mark.parametrize('text,skill', [('Stok yönetimi','Inventory management'), ('Kalite kontrol','Quality control'), ('Quality control','Kalite kontrol')])
def test_extended_alias_without_model(monkeypatch, text, skill):
    monkeypatch.setattr(sa, 'get_model', lambda: pytest.fail('Model should not load'))
    result = hybrid_skill_analysis(text, [skill])[0]
    assert result['durum'] == 'Olasi eslesme'
    assert result['ilgili_cv_metni'] == text


@pytest.mark.parametrize('text,skill', [('Hasta bakımı','Hasta teşhisi'), ('HTML','CSS'), ('Patient care','Patient diagnosis'), ('Veri analizi','Veri mühendisliği')])
def test_distinct_skills_without_model(monkeypatch, text, skill):
    monkeypatch.setattr(sa, 'get_model', lambda: pytest.fail('Model should not load'))
    assert hybrid_skill_analysis(text, [skill])[0]['durum'] == 'Yetersiz kanit'


def test_distinct_skill_does_not_hide_other_evidence(monkeypatch):
    class Model:
        def encode(self, texts, normalize_embeddings=True):
            return np.array([[1., 0.] for t in texts])
    monkeypatch.setattr(sa, 'get_model', lambda: Model())
    result = sa.semantic_skill_analysis('Hasta bakımı\nKlinik bulguları değerlendirdim', ['Hasta teşhisi'])[0]
    assert result['ilgili_cv_metni'] == 'Klinik bulguları değerlendirdim'
    assert result['inceleme_gerekli'] is True


def test_unknown_skill_retains_semantic_path(monkeypatch):
    class Model:
        def encode(self, texts, normalize_embeddings=True):
            return np.array([[1., 0.] for t in texts])
    monkeypatch.setattr(sa, 'get_model', lambda: Model())
    result = sa.semantic_skill_analysis('Seramik onarımı', ['Seramik restorasyonu'])[0]
    assert result['durum'] == 'Olasi eslesme'
    assert result['inceleme_gerekli'] is True
