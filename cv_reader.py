"""PDF ve Word formatındaki CV dosyalarını güvenli şekilde okur."""

from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, BadZipFile

import pymupdf
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from ocr_reader import (
    get_available_languages,
    select_ocr_languages,
    extract_image_text,
)


SUPPORTED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PDF_PAGES = 50
MAX_OCR_PIXELS = 20_000_000
MAX_OCR_REGIONS = 20
OCR_DPI = 300
MAX_WORD_ENTRIES = 1000
MAX_WORD_UNCOMPRESSED = 64 * 1024 * 1024
MAX_WORD_MEMBER = 16 * 1024 * 1024
MAX_TEXT_LENGTH = 500_000


class CVReadError(ValueError):
    pass


def validate_word_package(file_data):
    try:
        with ZipFile(BytesIO(file_data)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_WORD_ENTRIES:
                raise CVReadError("Word dosyası güvenli içerik sınırını aşıyor.")
            names = set()
            total = 0
            for entry in entries:
                name = entry.filename
                path = PurePosixPath(name)
                if (name in names or path.is_absolute() or ".." in path.parts
                        or "\\" in name or ":" in name or entry.flag_bits & 1):
                    raise CVReadError("Word dosyası güvenli olmayan içerik taşıyor.")
                names.add(name)
                total += entry.file_size
                if entry.file_size > MAX_WORD_MEMBER or total > MAX_WORD_UNCOMPRESSED:
                    raise CVReadError("Word dosyası açılmış içerik boyutu sınırını aşıyor.")
            if not {"[Content_Types].xml", "word/document.xml", "_rels/.rels"} <= names:
                raise CVReadError("Geçerli Word belgesi bulunamadı.")
    except BadZipFile:
        raise CVReadError("Word dosyası bozuk veya geçersiz.") from None


def validate_text_length(text):
    if len(text) > MAX_TEXT_LENGTH:
        raise CVReadError("Belge metin uzunluğu sınırını aşıyor.")
    return text


def validate_file(file_name: str, file_data: bytes) -> str:
    """Dosya formatını, içeriğini ve boyutunu kontrol eder."""

    if not isinstance(file_name, str) or not isinstance(file_data, bytes):
        raise CVReadError("Geçersiz dosya verisi.")
    extension = Path(file_name).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise CVReadError(
            "Lütfen PDF veya Word dosyası yükleyiniz."
        )

    if not file_data:
        raise CVReadError("Yüklenen dosya boş.")

    if len(file_data) > MAX_FILE_SIZE:
        raise CVReadError(
            "Dosya boyutu 10 MB sınırını aşamaz."
        )

    if extension == ".pdf" and not file_data.startswith(b"%PDF-"):
        raise CVReadError("Dosya içeriği PDF formatıyla uyuşmuyor.")
    if extension == ".docx":
        validate_word_package(file_data)
    return extension

def extract_page_text(
    page: pymupdf.Page,
    additional_blocks: list[tuple] | None = None,
) -> str:
    blocks = [
        block
        for block in page.get_text("blocks")
        if block[6] == 0 and block[4].strip()
    ]

    if additional_blocks:
        blocks.extend(additional_blocks)
    if not blocks:
        return ""

    page_width = page.rect.width

    column_candidates = [
        block for block in blocks
        if block[2] - block[0] < page_width * 0.55
    ]

    if len(column_candidates) < 4:
        return "\n".join(block[4].strip() for block in sorted(blocks, key=lambda block: (block[1], block[0])))

    ordered_blocks = sorted(
        column_candidates,
        key=lambda block: block[0],
    )

    best_gap = 0
    split_position = None
    right_edge = ordered_blocks[0][2]

    for block in ordered_blocks[1:]:
        gap = block[0] - right_edge

        if gap > best_gap:
            best_gap = gap
            split_position = right_edge + gap / 2

        right_edge = max(right_edge, block[2])

    if split_position is None or best_gap < page_width * 0.05:
        return "\n".join(block[4].strip() for block in sorted(blocks, key=lambda block: (block[1], block[0])))

    left_column = []
    right_column = []
    spanning_blocks = []

    for block in blocks:
        if block[2] <= split_position:
            left_column.append(block)
        elif block[0] >= split_position:
            right_column.append(block)
        else:
            spanning_blocks.append(block)

    if len(left_column) < 2 or len(right_column) < 2:
        return "\n".join(block[4].strip() for block in sorted(blocks, key=lambda block: (block[1], block[0])))

    result = []
    remaining = left_column + right_column

    for spanning in sorted(
        spanning_blocks, key=lambda block: block[1]
    ):
        preceding = [
            block for block in remaining
            if block[1] < spanning[1]
        ]

        preceding.sort(
            key=lambda block: (
                block[0] >= split_position,
                block[1],
            )
        )

        result.extend(preceding)
        result.append(spanning)

        remaining = [
            block for block in remaining
            if block not in preceding
        ]

    remaining.sort(
        key=lambda block: (
            block[0] >= split_position,
            block[1],
        )
    )

    result.extend(remaining)

    return "\n".join(
        block[4].strip()
        for block in result
    )

def get_image_regions(
    page: pymupdf.Page,
) -> list[pymupdf.Rect]:
    regions = []
    seen_regions = set()

    for image in page.get_image_info():
        region = pymupdf.Rect(image["bbox"])
        region = region & page.rect

        if region.is_empty:
            continue

        if region.width < 40 or region.height < 20:
            continue

        region_key = tuple(
            round(value, 2)
            for value in region
        )

        if region_key in seen_regions:
            continue

        seen_regions.add(region_key)
        regions.append(region)

    return sorted(
        regions,
        key=lambda region: (region.y0, region.x0),
    )

def render_ocr_image(
    page: pymupdf.Page,
    region: pymupdf.Rect | None = None,
) -> bytes:
    target_region = page.rect if region is None else region & page.rect

    if target_region.is_empty:
        raise CVReadError("Geçersiz OCR görüntü bölgesi.")

    scale = OCR_DPI / 72

    pixel_rect = (
        target_region * pymupdf.Matrix(scale, scale)
    ).irect

    pixel_count = pixel_rect.width * pixel_rect.height

    if pixel_count > MAX_OCR_PIXELS:
        raise CVReadError(
            "OCR görüntüsü güvenli piksel sınırını aşıyor."
        )

    image = page.get_pixmap(
        dpi=OCR_DPI,
        clip=target_region,
        alpha=False,
    )

    return image.tobytes("png")

def extract_image_regions_text(
    page: pymupdf.Page,
    languages: str,
    existing_text: str,
) -> list[tuple]:
    extracted_blocks = []

    known_lines = {
        line.strip().casefold()
        for line in existing_text.splitlines()
        if line.strip()
    }

    for region in get_image_regions(page):
        image_data = render_ocr_image(page, region)

        image_text = extract_image_text(
            image_data,
            languages,
        )

        new_lines = []

        for line in image_text.splitlines():
            cleaned_line = line.strip()

            if not cleaned_line:
                continue

            normalized_line = cleaned_line.casefold()

            if normalized_line in known_lines:
                continue

            known_lines.add(normalized_line)
            new_lines.append(cleaned_line)

        if new_lines:
            extracted_blocks.append(
                (
                    region.x0,
                    region.y0,
                    region.x1,
                    region.y1,
                    "\n".join(new_lines),
                    len(extracted_blocks),
                    0,
                )
            )

    return extracted_blocks

def extract_pdf_text(file_data: bytes) -> str:
    pages = []
    ocr_languages = None
    ocr_operations = 0
    text_length = 0

    with pymupdf.open(
        stream=file_data,
        filetype="pdf",
    ) as document:

        if document.needs_pass:
            raise CVReadError(
                "Şifreli PDF dosyaları desteklenmiyor."
            )

        if document.page_count > MAX_PDF_PAGES:
            raise CVReadError(
                f"PDF en fazla {MAX_PDF_PAGES} sayfa içerebilir."
            )

        for page in document:
            text = extract_page_text(page)
            image_regions = get_image_regions(page)

            required_operations = (
                1 if not text.strip()
                else len(image_regions)
            )

            if ocr_operations + required_operations > MAX_OCR_REGIONS:
                raise CVReadError(
                    "Belge OCR işlem sınırını aşıyor."
                )

            ocr_operations += required_operations

            if required_operations:
                if ocr_languages is None:
                    ocr_languages = select_ocr_languages(
                        get_available_languages()
                    )

                if not text.strip():
                    image_data = render_ocr_image(page)

                    text = extract_image_text(
                        image_data,
                        ocr_languages,
                    )

                else:
                    additional_text = extract_image_regions_text(
                        page,
                        ocr_languages,
                        text,
                    )

                    if additional_text:
                        text = extract_page_text(
                            page,
                            additional_text,
                        )

            if text.strip():
                text_length += len(text.strip()) + 1
                if text_length > MAX_TEXT_LENGTH:
                    raise CVReadError("Belge metin uzunluğu sınırını aşıyor.")
                pages.append(text.strip())

    return "\n".join(pages)

def extract_table_text(table: Table) -> list[str]:
    """Word tablolarındaki metinleri çıkarır."""

    lines = []
    processed_cells = set()

    for row in table.rows:
        for cell in row.cells:

            if cell._tc in processed_cells:
                continue

            processed_cells.add(cell._tc)

            if cell.text.strip():
                lines.append(cell.text.strip())

            for nested_table in cell.tables:
                lines.extend(
                    extract_table_text(nested_table)
                )

    return lines


def extract_word_text(file_data: bytes) -> str:
    """Word içeriğini belge sırasına göre okur."""

    document = Document(BytesIO(file_data))
    lines = []

    for element in document.element.body:

        if element.tag.endswith("}p"):
            paragraph = Paragraph(element, document)

            if paragraph.text.strip():
                lines.append(paragraph.text.strip())

        elif element.tag.endswith("}tbl"):
            table = Table(element, document)

            lines.extend(extract_table_text(table))

    return "\n".join(lines).strip()


def read_cv(file_name: str, file_data: bytes) -> str:
    """CV dosyasını doğrular ve okunabilir metne dönüştürür."""

    extension = validate_file(file_name, file_data)

    try:
        if extension == ".pdf":
            text = extract_pdf_text(file_data)
        else:
            text = extract_word_text(file_data)

    except CVReadError:
        raise

    except Exception:
        raise CVReadError(
            "Dosya okunamadı veya dosya bozuk."
        ) from None

    if not text.strip():
        raise CVReadError(
            "Dosyada okunabilir metin bulunamadı. "
            "Belge taranmış bir görüntü olabilir."
        )

    return validate_text_length(text)
