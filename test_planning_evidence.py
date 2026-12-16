import pytest

from semantic_analyzer import evidence_lines, exact_skill_evidence


@pytest.mark.parametrize('skill', ['Budget planning', 'Lesson planning', 'Strategic planning', 'Production planning', 'Bütçe planlama'])
def test_planning_skill_is_retained(skill):
    lines = evidence_lines('Beceriler:\n' + skill)
    assert exact_skill_evidence(lines, skill) == skill


@pytest.mark.parametrize('text', ['Planning to learn Python', 'Planning to obtain SQL certification', 'I am planning to study Java', 'I will learn Python', 'Python öğrenmeyi planlıyorum', 'No experience in budget planning'])
def test_unacquired_skill_is_excluded(text):
    assert evidence_lines('Beceriler:\n' + text) == []


def test_planning_skill_and_future_intention_are_separated():
    lines = evidence_lines('Beceriler:\nBudget planning; Planning to learn Python')
    assert lines == ['Budget planning']
    assert exact_skill_evidence(lines, 'Python') is None
