from unittest.mock import patch

import pytest

from ocr_reader import (
    get_available_languages,
    select_ocr_languages,
)


@patch("ocr_reader.subprocess.run")
def test_available_languages(mock_run):
    mock_run.return_value.stdout = (
        "List of available languages (3):\n"
        "eng\n"
        "osd\n"
        "tur\n"
    )

    assert get_available_languages() == {
        "eng", "osd", "tur"
    }


def test_turkish_and_english():
    assert select_ocr_languages(
        {"tur", "eng", "osd"}
    ) == "tur+eng"


def test_only_turkish():
    assert select_ocr_languages({"tur"}) == "tur"


def test_only_english():
    assert select_ocr_languages({"eng"}) == "eng"


def test_no_supported_language():
    with pytest.raises(RuntimeError):
        select_ocr_languages({"osd"})


@patch("ocr_reader.subprocess.run")
def test_missing_tesseract(mock_run):
    mock_run.side_effect = FileNotFoundError

    with pytest.raises(RuntimeError):
        get_available_languages()

@patch("ocr_reader.subprocess.run")
def test_extract_image_text(mock_run):
    from ocr_reader import extract_image_text

    mock_run.return_value.stdout = (
        "Mesleki Deneyim\nHasta Bakımı\n"
    )

    result = extract_image_text(
        b"test_image",
        "tur+eng",
    )

    assert result == "Mesleki Deneyim\nHasta Bakımı"


def test_empty_image():
    from ocr_reader import extract_image_text

    with pytest.raises(ValueError):
        extract_image_text(b"", "tur+eng")


@patch("ocr_reader.subprocess.run")
def test_ocr_timeout(mock_run):
    import subprocess
    from ocr_reader import extract_image_text

    mock_run.side_effect = subprocess.TimeoutExpired(
        cmd="tesseract",
        timeout=15,
    )

    with pytest.raises(RuntimeError):
        extract_image_text(
            b"test_image",
            "tur+eng",
        )


@patch("ocr_reader.subprocess.run")
def test_image_without_text(mock_run):
    from ocr_reader import extract_image_text

    mock_run.return_value.stdout = "   \n"

    result = extract_image_text(
        b"test_image",
        "tur+eng",
    )

    assert result == ""

def test_real_turkish_ocr():
    import pymupdf

    from ocr_reader import extract_image_text

    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text(
            (50, 80),
            "Mesleki Deneyim",
            fontsize=24,
        )

        page.insert_text(
            (50, 130),
            "Hasta Takibi",
            fontsize=24,
        )

        image_data = page.get_pixmap(
            dpi=300
        ).tobytes("png")

    result = extract_image_text(
        image_data,
        "tur+eng",
    )

    assert "Mesleki Deneyim" in result
    assert "Hasta Takibi" in result

def test_turkish_character_ocr():
    import pymupdf

    from ocr_reader import extract_image_text

    expected_text = "Sağlık, iletişim, ölçüm, üretim, çalışma"

    with pymupdf.open() as document:
        page = document.new_page()

        font = pymupdf.Font("cjk")
        
        writer = pymupdf.TextWriter(page.rect)

        writer.append(
            (50, 100),
            expected_text,
            font=font,
            fontsize=20,
        )

        writer.write_text(page)

        image_data = page.get_pixmap(
            dpi=300
        ).tobytes("png")

    result = extract_image_text(
        image_data,
        "tur+eng",
    )

    assert expected_text in result
