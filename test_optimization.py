from io import BytesIO
from docx import Document
import cv_analyzer as ca
import skill_analyzer as sk
import semantic_analyzer as sa
import numpy as np


def test_cv_profile_built_once(monkeypatch):
    original = ca.enrich_skill_profile
    calls = []
    def counted(text):
        calls.append(text)
        return original(text)
    monkeypatch.setattr(ca, 'enrich_skill_profile', counted)
    doc = Document()
    doc.add_paragraph('BECERİLER')
    doc.add_paragraph('Python, SQL')
    buffer = BytesIO()
    doc.save(buffer)
    result = ca.analyze_cv('test.docx', buffer.getvalue(), ['Python'])
    assert len(calls) == 1
    assert result['tespit_edilen_beceriler'] == ['Python']


def test_profile_sections_parsed_once(monkeypatch):
    original = sk.split_cv_sections
    calls = []
    def counted(text):
        calls.append(text)
        return original(text)
    monkeypatch.setattr(sk, 'split_cv_sections', counted)
    result = sk.enrich_skill_profile('BECERİLER\nPython, SQL')
    assert len(calls) == 1
    assert [item['beceri'] for item in result] == ['Python', 'SQL']


def test_candidate_canonicalization_once(monkeypatch):
    original = sa.canonical_skill
    calls = []
    def counted(text):
        calls.append(text)
        return original(text)
    class Model:
        def encode(self, texts, normalize_embeddings=True):
            return np.array([[1., 0.] for _ in texts])
    monkeypatch.setattr(sa, 'canonical_skill', counted)
    monkeypatch.setattr(sa, 'get_model', lambda: Model())
    result = sa.semantic_skill_analysis('Seramik onarımı', ['Restorasyon', 'Arkeoloji', 'Tasarım'])
    assert calls.count('Seramik onarımı') == 1
    assert len(result) == 3
