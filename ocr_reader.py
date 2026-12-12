import subprocess


OCR_TIMEOUT = 15


def get_available_languages() -> set[str]:
    try:
        result = subprocess.run(
            ["tesseract", "--list-langs"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
            timeout=OCR_TIMEOUT,
        )

    except FileNotFoundError as error:
        raise RuntimeError(
            "Tesseract OCR bulunamadı."
        ) from error

    except subprocess.TimeoutExpired as error:
        raise RuntimeError(
            "OCR dil kontrolü zaman aşımına uğradı."
        ) from error

    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            "OCR dil paketleri kontrol edilemedi."
        ) from error

    return {
        line.strip()
        for line in result.stdout.splitlines()
        if line.strip()
        and not line.startswith("List of available")
    }


def select_ocr_languages(
    available_languages: set[str],
) -> str:
    preferred_languages = ("tur", "eng")

    selected_languages = [
        language
        for language in preferred_languages
        if language in available_languages
    ]

    if not selected_languages:
        raise RuntimeError(
            "Türkçe veya İngilizce OCR dil paketi bulunamadı."
        )

    return "+".join(selected_languages)

def extract_image_text(
    image_data: bytes,
    languages: str,
) -> str:
    if not image_data:
        raise ValueError("Görüntü verisi boş.")

    if not languages.strip():
        raise ValueError("OCR dili belirtilmedi.")

    try:
        result = subprocess.run(
            [
                "tesseract",
                "stdin",
                "stdout",
                "-l",
                languages,
                "--psm",
                "3",
            ],
            input=image_data,
            capture_output=True,
            check=True,
            timeout=OCR_TIMEOUT,
        )

    except FileNotFoundError as error:
        raise RuntimeError(
            "Tesseract OCR bulunamadı."
        ) from error

    except subprocess.TimeoutExpired as error:
        raise RuntimeError(
            "Görüntü okuma işlemi zaman aşımına uğradı."
        ) from error

    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            "Görüntü OCR ile okunamadı."
        ) from error

    output = result.stdout

    if isinstance(output, bytes):
        output = output.decode(
            "utf-8",
            errors="replace",
        )

    return output.strip()