from io import BytesIO
from zipfile import ZipFile
import pytest
from docx import Document
from cv_reader import read_cv
from privacy_analyzer import mask_personal_data, safe_file_name


@pytest.mark.parametrize('text, secret', [
    ('E-posta: aday@example.com', 'aday@example.com'),
    ('Telefon: +90 555 123 45 67', '+90 555 123 45 67'),
    ('Telefon: 05551234567', '05551234567'),
    ('TC Kimlik No: 12345678901', '12345678901'),
    ('Ad Soyad: Örnek Aday', 'Örnek Aday'),
    ('Adres: Örnek Sokak 1', 'Örnek Sokak 1'),
    ('Date of birth: 01/01/2000', '01/01/2000'),
])
def test_mask_personal_data(text, secret):
    assert secret not in mask_personal_data(text)


def test_preserve_professional_information():
    text = 'Python, SQL\n01/2020 - 01/2024\nİngilizce B2'
    assert mask_personal_data(text) == text


def test_file_name_path():
    assert safe_file_name(r'C:\private\cv.docx') == 'cv.docx'


def make_zip(entries):
    buffer = BytesIO()
    with ZipFile(buffer, 'w') as archive:
        for name, data in entries:
            archive.writestr(name, data)
    return buffer.getvalue()


def test_fake_pdf():
    with pytest.raises(ValueError, match='PDF format'):
        read_cv('cv.pdf', b'not pdf')


def test_fake_word():
    with pytest.raises(ValueError, match='Word belgesi'):
        read_cv('cv.docx', make_zip([('random.txt', 'hello')]))


def test_unsafe_zip_path():
    with pytest.raises(ValueError, match='güvenli olmayan'):
        read_cv('cv.docx', make_zip([('../example.txt', 'hello')]))


def test_zip_member_limit(monkeypatch):
    monkeypatch.setattr('cv_reader.MAX_WORD_MEMBER', 4)
    with pytest.raises(ValueError, match='boyutu'):
        read_cv('cv.docx', make_zip([('test.txt', '12345')]))


def test_zip_entry_limit(monkeypatch):
    monkeypatch.setattr('cv_reader.MAX_WORD_ENTRIES', 1)
    with pytest.raises(ValueError, match='içerik sınırını'):
        read_cv('cv.docx', make_zip([('a', '1'), ('b', '2')]))


def test_zip_total_limit(monkeypatch):
    monkeypatch.setattr('cv_reader.MAX_WORD_UNCOMPRESSED', 5)
    with pytest.raises(ValueError, match='boyutu'):
        read_cv('cv.docx', make_zip([('a', '123'), ('b', '456')]))


def test_text_limit(monkeypatch):
    monkeypatch.setattr('cv_reader.MAX_TEXT_LENGTH', 4)
    document = Document()
    document.add_paragraph('Python')
    buffer = BytesIO()
    document.save(buffer)
    with pytest.raises(ValueError, match='metin uzunluğu'):
        read_cv('cv.docx', buffer.getvalue())


def test_analysis_masks_output():
    from cv_analyzer import analyze_cv
    document = Document()
    document.add_paragraph('E-posta: aday@example.com')
    document.add_paragraph('Telefon: 05551234567')
    document.add_paragraph('BECERİLER')
    document.add_paragraph('Python')
    buffer = BytesIO()
    document.save(buffer)
    result = analyze_cv('cv.docx', buffer.getvalue(), ['Python'])
    assert 'aday@example.com' not in str(result)
    assert '05551234567' not in str(result)
    assert result['tespit_edilen_beceriler'] == ['Python']


def test_unexpected_error_is_generic(monkeypatch):
    def fail(data):
        raise ValueError('private@example.com')
    monkeypatch.setattr('cv_reader.extract_pdf_text', fail)
    with pytest.raises(ValueError, match='Dosya okunamadı') as error:
        read_cv('cv.pdf', b'%PDF-1.7')
    assert 'private@example.com' not in str(error.value)
    assert error.value.__suppress_context__
