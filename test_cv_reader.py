"""CV dosyası okuma modülünün otomatik testleri."""

from io import BytesIO

import pymupdf
import pytest
from docx import Document

from cv_reader import read_cv


def test_pdf_reading():
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((50, 50), "Medical Experience")
        file_data = document.tobytes()

    result = read_cv("cv.pdf", file_data)

    assert "Medical Experience" in result


def test_multipage_pdf():
    with pymupdf.open() as document:
        first_page = document.new_page()
        first_page.insert_text((50, 50), "Education")

        second_page = document.new_page()
        second_page.insert_text((50, 50), "Work Experience")

        file_data = document.tobytes()

    result = read_cv("cv.pdf", file_data)

    assert "Education" in result
    assert "Work Experience" in result


def test_word_reading():
    document = Document()
    document.add_paragraph("Mesleki deneyim")
    document.add_paragraph("Hasta bakımı")

    buffer = BytesIO()
    document.save(buffer)

    result = read_cv("cv.docx", buffer.getvalue())

    assert "Mesleki deneyim" in result
    assert "Hasta bakımı" in result


def test_word_table_reading():
    document = Document()

    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Eğitim"
    table.cell(0, 1).text = "Mimarlık"
    table.cell(1, 0).text = "Beceriler"
    table.cell(1, 1).text = "Teknik çizim"

    buffer = BytesIO()
    document.save(buffer)

    result = read_cv("cv.docx", buffer.getvalue())

    assert "Mimarlık" in result
    assert "Teknik çizim" in result


def test_empty_file():
    with pytest.raises(ValueError):
        read_cv("cv.pdf", b"")


def test_invalid_extension():
    with pytest.raises(ValueError):
        read_cv("cv.exe", b"invalid")


@pytest.mark.parametrize("extension", ["pdf", "docx"])
def test_corrupted_file(extension):
    with pytest.raises(ValueError):
        read_cv(f"cv.{extension}", b"corrupted file")


def test_oversized_file():
    file_data = b"x" * (10 * 1024 * 1024 + 1)

    with pytest.raises(ValueError):
        read_cv("cv.pdf", file_data)


def test_password_protected_pdf():
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((50, 50), "Protected CV")

        file_data = document.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw="owner-password",
            user_pw="test-password",
        )

    with pytest.raises(ValueError):
        read_cv("cv.pdf", file_data)

def test_merged_word_cells():
    document = Document()
    table = document.add_table(rows=1, cols=2)

    merged_cell = table.cell(0, 0).merge(
        table.cell(0, 1)
    )
    merged_cell.text = "Mesleki Yeterlilik"

    buffer = BytesIO()
    document.save(buffer)

    result = read_cv("cv.docx", buffer.getvalue())

    assert result.count("Mesleki Yeterlilik") == 1


def test_nested_word_table():
    document = Document()
    table = document.add_table(rows=1, cols=1)

    nested_table = table.cell(0, 0).add_table(
        rows=1, cols=1
    )
    nested_table.cell(0, 0).text = "Hasta bakımı"

    buffer = BytesIO()
    document.save(buffer)

    result = read_cv("cv.docx", buffer.getvalue())

    assert "Hasta bakımı" in result


def test_word_document_order():
    document = Document()
    document.add_paragraph("Eğitim")

    table = document.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Mimarlık"

    document.add_paragraph("İş Deneyimi")

    buffer = BytesIO()
    document.save(buffer)

    result = read_cv("cv.docx", buffer.getvalue())

    assert result.splitlines() == [
        "Eğitim",
        "Mimarlık",
        "İş Deneyimi",
    ]

def test_two_column_pdf():
    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text((50, 50), "Skills")
        page.insert_text((50, 80), "Patient Care")
        page.insert_text((50, 110), "Communication")

        page.insert_text((320, 50), "Education")
        page.insert_text((320, 80), "Nursing Degree")
        page.insert_text((320, 110), "University")

        file_data = document.tobytes()

    result = read_cv("cv.pdf", file_data)

    assert result.splitlines() == [
        "Skills",
        "Patient Care",
        "Communication",
        "Education",
        "Nursing Degree",
        "University",
    ]

def test_two_columns_with_full_width_header():
    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text(
            (50, 40),
            "Professional Profile and Career Information",
            fontsize=18,
        )

        page.insert_text((50, 100), "Skills")
        page.insert_text((50, 130), "Patient Care")
        page.insert_text((50, 160), "Communication")

        page.insert_text((320, 100), "Education")
        page.insert_text((320, 130), "Nursing Degree")
        page.insert_text((320, 160), "University")

        file_data = document.tobytes()

    result = read_cv("cv.pdf", file_data)

    assert result.splitlines() == [
        "Professional Profile and Career Information",
        "Skills",
        "Patient Care",
        "Communication",
        "Education",
        "Nursing Degree",
        "University",
    ]

def test_scanned_pdf_reading():
    with pymupdf.open() as source_document:
        source_page = source_document.new_page()

        source_page.insert_text(
            (50, 80),
            "Mesleki Deneyim",
            fontsize=24,
        )

        source_page.insert_text(
            (50, 130),
            "Hasta Takibi",
            fontsize=24,
        )

        image_data = source_page.get_pixmap(
            dpi=300
        ).tobytes("png")

        page_rect = source_page.rect

    with pymupdf.open() as scanned_document:
        scanned_page = scanned_document.new_page(
            width=page_rect.width,
            height=page_rect.height,
        )

        scanned_page.insert_image(
            scanned_page.rect,
            stream=image_data,
        )

        file_data = scanned_document.tobytes(deflate=True)

    result = read_cv("scanned_cv.pdf", file_data)

    assert "Mesleki Deneyim" in result
    assert "Hasta Takibi" in result

def test_mixed_pdf_reading():
    with pymupdf.open() as source_document:
        source_page = source_document.new_page()

        source_page.insert_text(
            (50, 80),
            "Technical Drawing",
            fontsize=24,
        )

        image_data = source_page.get_pixmap(
            dpi=300,
            alpha=False,
        ).tobytes("png")

    with pymupdf.open() as document:
        first_page = document.new_page()

        first_page.insert_text(
            (50, 80),
            "Professional Experience",
            fontsize=24,
        )

        second_page = document.new_page()

        second_page.insert_image(
            second_page.rect,
            stream=image_data,
        )

        file_data = document.tobytes(deflate=True)

    result = read_cv("mixed_cv.pdf", file_data)

    assert "Professional Experience" in result
    assert "Technical Drawing" in result

    assert result.index(
        "Professional Experience"
    ) < result.index("Technical Drawing")

    assert result.count("Professional Experience") == 1
    assert result.count("Technical Drawing") == 1

def test_mixed_content_on_same_page():
    with pymupdf.open() as source_document:
        source_page = source_document.new_page(
            width=450,
            height=180,
        )

        source_page.insert_text(
            (30, 80),
            "Patient Care Experience",
            fontsize=22,
        )

        image_data = source_page.get_pixmap(
            dpi=300,
            alpha=False,
        ).tobytes("png")

    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text(
            (50, 80),
            "Professional Profile",
            fontsize=20,
        )

        page.insert_image(
            pymupdf.Rect(50, 150, 500, 330),
            stream=image_data,
        )

        file_data = document.tobytes(deflate=True)

    result = read_cv("mixed_content_cv.pdf", file_data)

    assert "Professional Profile" in result
    assert "Patient Care Experience" in result

    assert result.count("Professional Profile") == 1
    assert result.count("Patient Care Experience") == 1

def test_pdf_page_limit(monkeypatch):
    monkeypatch.setattr("cv_reader.MAX_PDF_PAGES", 2)

    with pymupdf.open() as document:
        for _ in range(3):
            page = document.new_page()
            page.insert_text((50, 50), "CV Information")

        file_data = document.tobytes()

    with pytest.raises(ValueError, match="sayfa"):
        read_cv("cv.pdf", file_data)


def test_ocr_pixel_limit(monkeypatch):
    from cv_reader import render_ocr_image

    monkeypatch.setattr("cv_reader.MAX_OCR_PIXELS", 100)

    with pymupdf.open() as document:
        page = document.new_page()

        with pytest.raises(ValueError, match="piksel"):
            render_ocr_image(page)


def test_ocr_operation_limit(monkeypatch):
    monkeypatch.setattr("cv_reader.MAX_OCR_REGIONS", 0)

    with pymupdf.open() as document:
        document.new_page()
        file_data = document.tobytes()

    with pytest.raises(ValueError, match="OCR işlem sınırı"):
        read_cv("cv.pdf", file_data)

def test_text_pdf_does_not_require_ocr(monkeypatch):
    def unexpected_ocr(*args, **kwargs):
        pytest.fail("Normal PDF için OCR çalıştırıldı.")

    monkeypatch.setattr(
        "cv_reader.get_available_languages",
        unexpected_ocr,
    )

    monkeypatch.setattr(
        "cv_reader.extract_image_text",
        unexpected_ocr,
    )

    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text(
            (50, 80),
            "Professional Experience",
        )

        file_data = document.tobytes()

    result = read_cv("cv.pdf", file_data)

    assert result == "Professional Experience"

def test_mixed_content_reading_order():
    with pymupdf.open() as source:
        source_page = source.new_page(
            width=450,
            height=100,
        )

        source_page.insert_text(
            (30, 60),
            "Nursing Degree",
            fontsize=22,
        )

        image_data = source_page.get_pixmap(
            dpi=300,
            alpha=False,
        ).tobytes("png")

    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text((50, 50), "Education")

        page.insert_image(
            pymupdf.Rect(50, 80, 500, 180),
            stream=image_data,
        )

        page.insert_text((50, 220), "Skills")
        page.insert_text((50, 250), "Patient Care")

        file_data = document.tobytes(deflate=True)

    result = read_cv("cv.pdf", file_data)

    assert result.splitlines() == [
        "Education",
        "Nursing Degree",
        "Skills",
        "Patient Care",
    ]

def test_decorative_image_does_not_change_text():
    with pymupdf.open() as source:
        source_page = source.new_page(
            width=100,
            height=100,
        )

        source_page.draw_circle(
            pymupdf.Point(50, 50),
            30,
            fill=(0.2, 0.4, 0.6),
        )

        image_data = source_page.get_pixmap(
            alpha=False
        ).tobytes("png")

    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text((50, 50), "Education")
        page.insert_text((50, 80), "Architecture")

        page.insert_image(
            pymupdf.Rect(400, 50, 500, 150),
            stream=image_data,
        )

        file_data = document.tobytes(deflate=True)

    result = read_cv("cv.pdf", file_data)

    assert result.splitlines() == [
        "Education",
        "Architecture",
    ]