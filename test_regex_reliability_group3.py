import pytest

from semantic_analyzer import evidence_lines
from skill_analyzer import skill_focus_phrases


@pytest.mark.parametrize('text', ['a' * 20000, 'a' * 20000 + '@', '@' + 'a' * 20000])
def test_non_email_evidence(text):
    assert evidence_lines('Skills\n' + text) == [text]


@pytest.mark.parametrize('text', ['aday@example.com', 'a' * 20000 + '@example.com', 'https://example.com'])
def test_contact_evidence_excluded(text):
    assert evidence_lines('Skills\n' + text) == []


@pytest.mark.parametrize('text, phrase', [
    ('Verileri inceleyerek raporlar hazırladım', 'Verileri incelemek'),
    ('Belgeleri düzenleyerek arşiv oluşturdum', 'Belgeleri düzenlemek'),
    ('Verileri\tinceleyerek   rapor hazırladım', 'Verileri incelemek'),
    ('Worked' + ' ' * 20000 + 'effectively with team members', 'Working with team members'),
    ('Collaborated with designers', 'Collaborating with designers'),
])
def test_action_phrase_preserved(text, phrase):
    assert phrase in skill_focus_phrases(text)


def test_long_nonmatching_gerund():
    assert skill_focus_phrases('Belgeleri ' + 'a' * 20000 + ' rapor') == []


def test_long_nonmatching_collaboration():
    assert skill_focus_phrases('Worked ' + 'a' * 20000) == []


def test_future_planning_still_excluded():
    assert evidence_lines('Skills\nPlanning to learn Python') == []
    assert evidence_lines('Skills\nBudget planning') == ['Budget planning']
