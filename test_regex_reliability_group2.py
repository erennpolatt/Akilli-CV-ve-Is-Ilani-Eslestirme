import pytest
from cv_sections import is_contact_information, split_cv_sections
from education_analyzer import detect_institutions, detect_departments
from experience_analyzer import detect_employment_identity, extract_experience_records
from datetime import date


@pytest.mark.parametrize('value, expected', [
    ('email:  example@sample.org', True),
    ('example@sub.sample.org', True),
    ('example@sample', False),
    ('example@.org', False),
    ('example@sample.org extra', False),
    ('Phone: +90 (555) 123 45 67', True),
    ('Tel: 123', False),
    ('Telefon: ' + ' ' * 20000 + 'x', False),
    ('x@' + 'a' * 20000, False),
    ('x@' + '.' * 20000, False),
])
def test_contact_detection(value, expected):
    assert is_contact_information(value) == expected


@pytest.mark.parametrize('separator', [' - ', '\t–\t', ' — ', ' | ', ';'])
def test_institution_separators(separator):
    assert detect_institutions('Example University' + separator + 'Bachelor') == ['Example University']


def test_department_label():
    assert detect_departments('Education\nDepartment  :  Computer Science') == ['Computer Science']


def test_long_department_label():
    assert detect_departments('Education\nDepartment' + ' ' * 20000 + ':  Computer Science') == ['Computer Science']


@pytest.mark.parametrize('separator', [' - ', '\t–\t', ' — ', ' | '])
def test_employment_separators(separator):
    assert detect_employment_identity('Example Hospital' + separator + 'Nurse') == {'kurum': 'Example Hospital', 'pozisyon': 'Nurse'}


def test_employment_labels():
    assert detect_employment_identity('Company  :  Example | Position  :  Nurse') == {'kurum': 'Example', 'pozisyon': 'Nurse'}


def test_long_nonmatching_separator():
    text = 'Company' + ' ' * 20000 + 'unknown'
    assert detect_employment_identity(text) == {'kurum': None, 'pozisyon': None}
    assert detect_institutions(text) == []


def test_experience_record():
    text = 'Is Deneyimi\nPozisyon: Veri Analisti\nKurum: Ornek Teknoloji\n01/2023 - 01/2025'
    records = extract_experience_records(text, reference_date=date(2026, 12, 15))
    assert len(records) == 1
    assert records[0]['sure_ay'] == 24
    assert records[0]['pozisyon'] == 'Veri Analisti'


def test_contact_section():
    assert split_cv_sections('Contact\nemail: example@sample.org')['contact'] == ['email: example@sample.org']
