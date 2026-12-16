import pytest
import numpy as np
import semantic_analyzer as sa
from skill_analyzer import skill_focus_phrases


@pytest.mark.parametrize('text,phrase', [
    ('Verileri inceleyerek raporlar hazırladım', 'Verileri incelemek'),
    ('Belgeleri düzenleyerek arşiv oluşturdum', 'Belgeleri düzenlemek'),
    ('Worked effectively with team members', 'Working with team members'),
    ('Collaborated with designers', 'Collaborating with designers'),
])
def test_contextual_action_phrase(text, phrase):
    assert phrase in skill_focus_phrases(text)


@pytest.mark.parametrize('text,skill,phrase', [
    ('Verileri inceleyerek raporlar hazırladım', 'Veri analizi', 'Verileri incelemek'),
    ('Worked effectively with team members', 'Takım çalışması', 'Working with team members'),
])
def test_action_phrase_preserves_evidence(monkeypatch, text, skill, phrase):
    class Model:
        def encode(self, texts, normalize_embeddings=True):
            return np.array([[1., 0.] if t in (phrase, skill) else [0., 1.] for t in texts])
    monkeypatch.setattr(sa, 'get_model', lambda: Model())
    result = sa.semantic_skill_analysis(text, [skill])[0]
    assert result['durum'] == 'Olasi eslesme'
    assert result['ilgili_cv_metni'] == text
    assert result['analiz_edilen_ifade'] == phrase
    assert result['inceleme_gerekli'] is True


@pytest.mark.parametrize('text', ['Verileri inceleyerek rapor hazırlamak istiyorum', 'I never worked with team members'])
def test_rejected_action_evidence(monkeypatch, text):
    monkeypatch.setattr(sa, 'get_model', lambda: pytest.fail('Model should not load'))
    assert sa.semantic_skill_analysis(text, ['Veri analizi'])[0]['durum'] == 'Yetersiz kanit'
